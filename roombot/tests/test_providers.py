import asyncio
import base64
import io
import json

import httpx
import pytest
from PIL import Image

from roombot.providers import gemini as G
from roombot.providers import openai_images as O
from roombot.providers.base import ProviderError, TransientProviderError
from .conftest import png

SRC = png(Image.new("RGB", (1080, 1920), (30, 40, 90)))
OUT = png(Image.new("RGB", (1080, 1920), (200, 100, 50)))


def client(handler):
    return httpx.AsyncClient(transport=httpx.MockTransport(handler))


def test_gemini_request_and_parse():
    seen = {}

    def h(req: httpx.Request):
        seen["url"], seen["key"], seen["body"] = str(req.url), req.headers.get("x-goog-api-key"), json.loads(req.content)
        return httpx.Response(200, json={"candidates": [{"content": {"parts": [{"text": "ok"}, {"inlineData": {"mime_type": "image/png", "data": base64.b64encode(OUT).decode()}}]}}]})

    p = G.GeminiProvider("KEY", "m1", client=client(h))
    assert asyncio.run(p.edit(SRC, "prompt", seed=5)) == OUT
    assert "KEY" not in seen["url"] and seen["key"] == "KEY"          # ключ только в заголовке
    parts = seen["body"]["contents"][0]["parts"]
    assert parts[0]["text"] == "prompt" and parts[1]["inline_data"]["data"] == base64.b64encode(SRC).decode()


@pytest.mark.parametrize("status,exc", [(429, TransientProviderError), (503, TransientProviderError), (400, ProviderError), (403, ProviderError)])
def test_gemini_errors(status, exc):
    p = G.GeminiProvider("k", "m", client=client(lambda r: httpx.Response(status, text="secret body")))
    with pytest.raises(exc) as e:
        asyncio.run(p.edit(SRC, "x"))
    assert "secret body" not in str(e.value)


def test_gemini_blocked_and_empty():
    p = G.GeminiProvider("k", "m", client=client(lambda r: httpx.Response(200, json={"promptFeedback": {"blockReason": "SAFETY"}})))
    with pytest.raises(ProviderError, match="SAFETY"):
        asyncio.run(p.edit(SRC, "x"))
    p = G.GeminiProvider("k", "m", client=client(lambda r: httpx.Response(200, json={"candidates": [{"content": {"parts": [{"text": "no image"}]}}]})))
    with pytest.raises(ProviderError):
        asyncio.run(p.edit(SRC, "x"))


def test_gemini_timeout_is_transient():
    def h(r): raise httpx.ReadTimeout("t")
    with pytest.raises(TransientProviderError):
        asyncio.run(G.GeminiProvider("k", "m", client=client(h)).edit(SRC, "x"))


def test_openai_letterbox_roundtrip_is_lossless_geometry():
    boxed, inner = O.letterbox(SRC)
    assert Image.open(io.BytesIO(boxed)).size == O.WORK
    back = Image.open(io.BytesIO(O.unletterbox(boxed, inner)))
    assert abs(back.width / back.height - 1080 / 1920) < 0.005


def test_openai_request_and_parse():
    seen = {}

    def h(req: httpx.Request):
        seen["auth"], seen["ct"], seen["body"] = req.headers["authorization"], req.headers["content-type"], req.content
        boxed, _ = O.letterbox(OUT)
        return httpx.Response(200, json={"data": [{"b64_json": base64.b64encode(boxed).decode()}]})

    res = asyncio.run(O.OpenAIProvider("K", "gpt-image-1", client=client(h)).edit(SRC, "p"))
    assert seen["auth"] == "Bearer K" and seen["ct"].startswith("multipart/form-data")
    assert b"1024x1536" in seen["body"] and Image.open(io.BytesIO(res)).size[1] == 1536


def test_quality_tiers():
    models, quals = [], []

    def hg(req):
        models.append(str(req.url)); return httpx.Response(200, json={"candidates": [{"content": {"parts": [{"inlineData": {"data": base64.b64encode(OUT).decode()}}]}}]})
    g = G.GeminiProvider("k", "cheap", client=client(hg), model_final="pro")
    asyncio.run(g.edit(SRC, "p")); asyncio.run(g.edit(SRC, "p", quality="final"))
    assert "cheap:" in models[0] and "pro:" in models[1]

    def ho(req):
        quals.append(b'low' in req.content and b'high' not in req.content)
        boxed, _ = O.letterbox(OUT)
        return httpx.Response(200, json={"data": [{"b64_json": base64.b64encode(boxed).decode()}]})
    o = O.OpenAIProvider("K", "m", quality="high", quality_draft="low", client=client(ho))
    asyncio.run(o.edit(SRC, "p")); asyncio.run(o.edit(SRC, "p", quality="final"))
    assert quals == [True, False]


@pytest.mark.parametrize("text,permanent", [("Quota exceeded, limit: 0, model: x", True), ("Quota exceeded, limit: 10, model: x", False)])
def test_gemini_zero_quota_is_not_retried(text, permanent):
    p = G.GeminiProvider("k", "m", client=client(lambda r: httpx.Response(429, json={"error": {"message": text}})))
    with pytest.raises(ProviderError) as e:
        asyncio.run(p.edit(SRC, "x"))
    assert isinstance(e.value, TransientProviderError) is not permanent
