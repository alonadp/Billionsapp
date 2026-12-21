import asyncio
import base64
import io

import httpx
import numpy as np
import pytest
from PIL import Image

from roombot import imaging
from roombot.config import Settings
from roombot.pipeline import RoomPipeline
from roombot.providers import cloudflare as C
from roombot.providers import make_provider
from roombot.providers.square import crop_box
from roombot.providers.base import ProviderError, TransientProviderError
from roombot.storage import Store
from roombot.styles import PRESETS
from .conftest import BASE, png, restyle


def client(h):
    return httpx.AsyncClient(transport=httpx.MockTransport(h))


def reply(img):
    return httpx.Response(200, json={"success": True, "result": {"image": base64.b64encode(png(img)).decode()}})


def test_room_fits_into_sent_square(base_mask):
    _, top, _, bottom = crop_box(imaging.CANVAS)
    ys = np.where(base_mask.any(axis=1))[0]
    assert top + 14 < ys.min() and ys.max() < bottom - 14     # с запасом на проверку краёв снаружи


def test_end_to_end_low_res_reference_passes_validation(tmp_path, base):
    """Модель видит референс 504px и отвечает 1024px: потеря чёткости не должна считаться сдвигом геометрии."""
    seen = {}

    def h(req):
        body = req.content; seen.update(url=str(req.url), auth=req.headers["authorization"], body=body)
        i = body.index(b"\x89PNG"); ref = Image.open(io.BytesIO(body[i:])).convert("RGB")
        seen["ref"] = ref.size
        return reply(restyle(ref.resize((1024, 1024), Image.LANCZOS)))

    s = Settings(bot_token="x", allowed_user_ids=frozenset({1}), base_image=BASE, data_dir=tmp_path)
    p = RoomPipeline(C.CloudflareProvider("ACC", "TOK", "@cf/m4", client=client(h), model_final="@cf/m9"), s, Store(tmp_path), retry_delay=0)
    res = asyncio.run(p.generate(PRESETS[0]))
    assert res.attempts == 1 and imaging.load_rgb(res.png).size == imaging.CANVAS
    assert max(seen["ref"]) < 512 and seen["url"].endswith("/accounts/ACC/ai/run/@cf/m4") and "TOK" not in seen["url"]
    assert seen["auth"] == "Bearer TOK" and b"square canvas" in seen["body"] and b'name="width"' in seen["body"]
    asyncio.run(p.finalize(res.id))
    assert seen["url"].endswith("@cf/m9")


@pytest.mark.parametrize("status,code,transient,text", [
    (429, 4006, False, "дневной лимит"), (429, 3040, True, "429"), (400, 3030, False, "фильтр"),
    (403, 10000, False, "CF_API_TOKEN"), (500, None, True, "500"), (400, 5006, False, "5006")])
def test_errors(base, status, code, transient, text):
    r = httpx.Response(status, json={"errors": [{"code": code, "message": "secret"}] if code else []})
    p = C.CloudflareProvider("a", "t", "m", client=client(lambda _: r))
    with pytest.raises(ProviderError, match=text) as e:
        asyncio.run(p.edit(png(base), "x"))
    assert isinstance(e.value, TransientProviderError) is transient and "secret" not in str(e.value)


@pytest.mark.parametrize("body", [{}, {"result": {}}, {"result": {"image": "###"}}, []])
def test_bad_body(base, body):
    p = C.CloudflareProvider("a", "t", "m", client=client(lambda _: httpx.Response(200, json=body)))
    with pytest.raises(ProviderError, match="нет изображения"):
        asyncio.run(p.edit(png(base), "x"))


def test_env_wiring(monkeypatch):
    monkeypatch.setattr("roombot.config._load_dotenv", lambda *a, **k: None)
    for k, v in {"BOT_TOKEN": "t", "ALLOWED_USER_IDS": "1", "PROVIDER": "cloudflare", "CF_API_TOKEN": "z"}.items():
        monkeypatch.setenv(k, v)
    monkeypatch.delenv("CF_ACCOUNT_ID", raising=False)
    with pytest.raises(SystemExit, match="CF_ACCOUNT_ID"):
        Settings.from_env()
    monkeypatch.setenv("CF_ACCOUNT_ID", "a")
    s = Settings.from_env()
    assert make_provider(s).name == "cloudflare" and "'z'" not in repr(s)


def test_low_res_path_still_rejects_shift(tmp_path, base):
    from roombot.pipeline import GeometryRejected
    from .conftest import shifted

    def h(req):
        i = req.content.index(b"\x89PNG"); ref = Image.open(io.BytesIO(req.content[i:])).convert("RGB")
        return reply(shifted(ref.resize((1024, 1024), Image.LANCZOS), 14, 0))
    s = Settings(bot_token="x", allowed_user_ids=frozenset({1}), base_image=BASE, data_dir=tmp_path, max_attempts=1)
    p = RoomPipeline(C.CloudflareProvider("a", "t", "m", client=client(h)), s, Store(tmp_path), retry_delay=0)
    with pytest.raises(GeometryRejected):
        asyncio.run(p.generate(PRESETS[0]))
