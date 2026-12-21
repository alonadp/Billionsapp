from __future__ import annotations

import base64
import io

import httpx
import numpy as np
from PIL import Image

from .base import ProviderError, TransientProviderError

URL = "https://api.openai.com/v1/images/edits"
WORK = (1024, 1536)  # портрет 2:3 — единственный вертикальный размер API; кадр 9:16 вписываем без искажений


def letterbox(png: bytes) -> tuple[bytes, int]:
    """9:16 -> 2:3: масштаб по высоте, по бокам достраиваем фон повтором крайних колонок. Возвращает (png, ширина_вставки)."""
    img = Image.open(io.BytesIO(png)).convert("RGB")
    w = round(img.width * WORK[1] / img.height)
    img = img.resize((w, WORK[1]), Image.LANCZOS)
    arr = np.asarray(img)
    left = (WORK[0] - w) // 2
    canvas = np.empty((WORK[1], WORK[0], 3), np.uint8)
    canvas[:, :left] = arr[:, :1]; canvas[:, left:left + w] = arr; canvas[:, left + w:] = arr[:, -1:]
    buf = io.BytesIO(); Image.fromarray(canvas).save(buf, "PNG")
    return buf.getvalue(), w


def unletterbox(data: bytes, inner_w: int) -> bytes:
    img = Image.open(io.BytesIO(data)).convert("RGB")
    k = img.height / WORK[1]
    iw = round(inner_w * k); left = (img.width - iw) // 2
    buf = io.BytesIO(); img.crop((left, 0, left + iw, img.height)).save(buf, "PNG")
    return buf.getvalue()


class OpenAIProvider:
    name = "openai"

    def __init__(self, api_key: str, model: str, quality: str = "high", timeout: float = 150.0, client: httpx.AsyncClient | None = None, quality_draft: str = "low"):
        self._key, self._model, self._quality, self._quality_draft = api_key, model, quality, quality_draft
        self._client = client or httpx.AsyncClient(timeout=timeout)

    async def aclose(self) -> None:
        await self._client.aclose()

    async def edit(self, image_png: bytes, prompt: str, seed: int | None = None, quality: str = "draft") -> bytes:
        boxed, inner_w = letterbox(image_png)
        try:
            r = await self._client.post(
                URL, headers={"Authorization": f"Bearer {self._key}"},
                data={"model": self._model, "prompt": prompt, "size": f"{WORK[0]}x{WORK[1]}", "quality": self._quality if quality == "final" else self._quality_draft, "n": "1"},
                files={"image": ("room.png", boxed, "image/png")})
        except httpx.TimeoutException as e:
            raise TransientProviderError("таймаут OpenAI") from e
        except httpx.HTTPError as e:
            raise TransientProviderError(f"сетевая ошибка OpenAI: {type(e).__name__}") from e
        if r.status_code in (429, 500, 502, 503, 504):
            raise TransientProviderError(f"OpenAI HTTP {r.status_code}")
        if r.status_code != 200:
            raise ProviderError(f"OpenAI HTTP {r.status_code}")
        items = r.json().get("data") or []
        if not items or not items[0].get("b64_json"):
            raise ProviderError("в ответе OpenAI нет изображения")
        return unletterbox(base64.b64decode(items[0]["b64_json"]), inner_w)
