import asyncio
import base64
import io
import json

import httpx
import pytest
from PIL import Image

from roombot import imaging
from roombot.config import Settings
from roombot.pipeline import RoomPipeline
from roombot.providers import make_provider
from roombot.providers import fal as Fal
from roombot.providers.base import ProviderError, TransientProviderError
from roombot.storage import Store
from roombot.styles import PRESETS
from .conftest import BASE, png, restyle


def client(h):
    return httpx.AsyncClient(transport=httpx.MockTransport(h))


def uri(img):
    return "data:image/png;base64," + base64.b64encode(png(img)).decode()


def test_end_to_end_draft_and_final(tmp_path):
    seen = []

    def h(req):
        b = json.loads(req.content); seen.append((str(req.url), req.headers["authorization"], b))
        ref = Image.open(io.BytesIO(base64.b64decode(b["image_urls"][0].split(",")[1])))
        return httpx.Response(200, json={"images": [{"url": uri(restyle(ref))}]})
    s = Settings(bot_token="x", allowed_user_ids=frozenset({1}), base_image=BASE, data_dir=tmp_path)
    p = RoomPipeline(Fal.FalProvider("K", "fal-ai/cheap", client=client(h), model_final="fal-ai/pro"), s, Store(tmp_path), retry_delay=0)
    res = asyncio.run(p.generate(PRESETS[0])); asyncio.run(p.finalize(res.id))
    assert imaging.load_rgb(res.png).size == imaging.CANVAS and res.attempts == 1
    assert [x[0] for x in seen] == ["https://fal.run/fal-ai/cheap", "https://fal.run/fal-ai/pro"]
    assert seen[0][1] == "Key K" and seen[0][2]["image_size"] == {"width": 1024, "height": 1024}


def test_download_without_key_and_only_from_fal(base):
    sq = png(Image.new("RGB", (64, 64)))
    gets = []

    def mk(url, status=200):
        def h(req):
            if req.method == "POST":
                return httpx.Response(200, json={"images": [{"url": url}]})
            gets.append(req); return httpx.Response(status, content=sq)
        return Fal.FalProvider("K", "m", client=client(h))
    asyncio.run(mk("https://v3.fal.media/files/a.png").edit(png(base), "x"))
    assert len(gets) == 1 and "authorization" not in gets[0].headers
    for bad in ("http://v3.fal.media/a", "https://evilfal.media/a", "https://169.254.169.254/a"):
        with pytest.raises(ProviderError, match="адрес"):
            asyncio.run(mk(bad).edit(png(base), "x"))
    assert len(gets) == 1
    with pytest.raises(ProviderError) as e:
        asyncio.run(mk("https://fal.media/a", 503).edit(png(base), "x"))
    assert not isinstance(e.value, TransientProviderError)      # иначе повтор снова оплатил бы генерацию


@pytest.mark.parametrize("status,detail,transient,text", [
    (403, "User is locked. Reason: Exhausted balance.", False, "баланс"), (401, "no", False, "FAL_KEY"), (404, "", False, "FAL_MODEL"),
    (422, "bad", False, "отклонён"), (429, "", True, "429"), (503, "", True, "503")])
def test_errors(base, status, detail, transient, text):
    p = Fal.FalProvider("K", "m", client=client(lambda _: httpx.Response(status, json={"detail": detail})))
    with pytest.raises(ProviderError, match=text) as e:
        asyncio.run(p.edit(png(base), "x"))
    assert isinstance(e.value, TransientProviderError) is transient


@pytest.mark.parametrize("body", [{}, {"images": []}, {"images": [{"url": None}]}, []])
def test_bad_body(base, body):
    with pytest.raises(ProviderError, match="нет изображения"):
        asyncio.run(Fal.FalProvider("K", "m", client=client(lambda _: httpx.Response(200, json=body))).edit(png(base), "x"))


def test_env(monkeypatch):
    monkeypatch.setattr("roombot.config._load_dotenv", lambda *a, **k: None)
    for k, v in {"BOT_TOKEN": "t", "ALLOWED_USER_IDS": "1", "PROVIDER": "fal", "FAL_KEY": "sekret"}.items():
        monkeypatch.setenv(k, v)
    s = Settings.from_env()
    assert make_provider(s).name == "fal" and "sekret" not in repr(s)
