"""Cloudflare Workers AI, FLUX.2 [klein]: бесплатный дневной лимит, но референс не больше 512x512.

Чтобы не терять чёткость, отправляем не весь кадр 9:16, а центральный квадрат (в нём вся комната),
а результат достраиваем фоном обратно до 9:16.
"""
from __future__ import annotations

import base64
import binascii
import io

import httpx
from PIL import Image

from .base import ProviderError, TransientProviderError
from .square import crop_square, restore, square_prompt

URL = "https://api.cloudflare.com/client/v4/accounts/{account}/ai/run/{model}"
REF = 504    # строго меньше 512
OUT = 1024


class CloudflareProvider:
    name = "cloudflare"

    def __init__(self, account_id: str, token: str, model: str, timeout: float = 150.0,
                 client: httpx.AsyncClient | None = None, model_final: str | None = None):
        self._account, self._token = account_id, token
        self._model, self._model_final = model, model_final or model
        self._client = client or httpx.AsyncClient(timeout=timeout)

    async def aclose(self) -> None:
        await self._client.aclose()

    async def edit(self, image_png: bytes, prompt: str, seed: int | None = None, quality: str = "draft") -> bytes:
        # seed не передаём: вариативность даёт токен в промпте
        square, size = crop_square(image_png, REF)
        model = self._model_final if quality == "final" else self._model
        try:
            r = await self._client.post(
                URL.format(account=self._account, model=model), headers={"Authorization": f"Bearer {self._token}"},
                data={"prompt": square_prompt(prompt), "width": str(OUT), "height": str(OUT)},
                files={"input_image_0": ("room.png", square, "image/png")})
        except httpx.TimeoutException as e:
            raise TransientProviderError("таймаут Cloudflare") from e
        except httpx.HTTPError as e:
            raise TransientProviderError(f"сетевая ошибка Cloudflare: {type(e).__name__}") from e
        if r.status_code != 200:
            raise self._error(r)
        return restore(self._image(r), size)

    @staticmethod
    def _error(r: httpx.Response) -> ProviderError:
        try:
            code = (r.json().get("errors") or [{}])[0].get("code")
        except (ValueError, AttributeError, IndexError, KeyError):
            code = None
        tail = f"Cloudflare HTTP {r.status_code}" + (f", код {code}" if isinstance(code, int) else "")
        if code == 4006:
            return ProviderError(f"{tail}: бесплатный дневной лимит исчерпан, он обновится в 00:00 UTC")
        if code == 3030:
            return ProviderError(f"{tail}: сработал фильтр модели, попробуйте другое описание")
        if r.status_code in (401, 403):
            return ProviderError(f"{tail}: проверьте CF_API_TOKEN (право Workers AI) и CF_ACCOUNT_ID")
        if r.status_code == 429 or r.status_code >= 500:
            return TransientProviderError(tail)
        return ProviderError(tail)

    @staticmethod
    def _image(r: httpx.Response) -> Image.Image:
        try:
            if r.headers.get("content-type", "").startswith("image/"):
                raw = r.content
            else:
                data = r.json()
                raw = base64.b64decode((data.get("result") or data)["image"])
            return Image.open(io.BytesIO(raw)).convert("RGB")
        except (ValueError, KeyError, TypeError, AttributeError, OSError, binascii.Error) as e:
            raise ProviderError("в ответе Cloudflare нет изображения") from e
