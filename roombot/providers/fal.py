"""fal.ai: один ключ и баланс на много моделей. Подходят модели с полями image_urls и image_size (FLUX.2 .../edit)."""
from __future__ import annotations

import base64
import binascii
import io
from urllib.parse import urlsplit

import httpx
from PIL import Image

from .base import ProviderError, TransientProviderError
from .square import crop_square, restore, square_prompt

URL = "https://fal.run/{model}"
SIDE = 1024      # ровно 1 мегапиксель — минимальный шаг тарифа


class FalProvider:
    name = "fal"

    def __init__(self, key: str, model: str, timeout: float = 150.0, client: httpx.AsyncClient | None = None, model_final: str | None = None):
        self._key, self._model, self._model_final = key, model, model_final or model
        self._client = client or httpx.AsyncClient(timeout=timeout)

    async def aclose(self) -> None:
        await self._client.aclose()

    async def edit(self, image_png: bytes, prompt: str, seed: int | None = None, quality: str = "draft") -> bytes:
        square, size = crop_square(image_png, SIDE)
        body = {"prompt": square_prompt(prompt), "image_urls": ["data:image/png;base64," + base64.b64encode(square).decode()],
                "image_size": {"width": SIDE, "height": SIDE}, "output_format": "png", "sync_mode": True}
        if seed is not None:
            body["seed"] = seed
        model = self._model_final if quality == "final" else self._model
        r = await self._send("POST", URL.format(model=model), json=body, headers={"Authorization": f"Key {self._key}"})
        if r.status_code != 200:
            raise self._error(r)
        try:
            url = r.json()["images"][0]["url"]
            raw = base64.b64decode(url.split(",", 1)[1]) if url.startswith("data:") else await self._download(url)
            img = Image.open(io.BytesIO(raw)).convert("RGB")
        except (ValueError, KeyError, IndexError, TypeError, AttributeError, OSError, binascii.Error) as e:
            raise ProviderError("в ответе fal.ai нет изображения") from e
        return restore(img, size)

    async def _send(self, method: str, url: str, **kw) -> httpx.Response:
        try:
            return await self._client.request(method, url, **kw)
        except httpx.TimeoutException as e:
            raise TransientProviderError("таймаут fal.ai") from e
        except httpx.HTTPError as e:
            raise TransientProviderError(f"сетевая ошибка fal.ai: {type(e).__name__}") from e

    async def _download(self, url: str) -> bytes:
        """Файл результата; ключ туда не отправляем, чужие адреса не открываем."""
        u = urlsplit(url)
        if u.scheme != "https" or not (u.hostname or "").endswith((".fal.media", ".fal.ai", ".fal.run")) and u.hostname != "fal.media":
            raise ProviderError("fal.ai вернул неожиданный адрес файла")
        for _ in range(3):      # картинка уже оплачена: повторяем скачивание, а не генерацию
            r = await self._send("GET", url)
            if r.status_code == 200:
                return r.content
        raise ProviderError(f"не удалось скачать результат fal.ai (HTTP {r.status_code})")

    @staticmethod
    def _error(r: httpx.Response) -> ProviderError:
        tail, text = f"fal.ai HTTP {r.status_code}", r.text.lower()
        if r.status_code in (402, 403) and ("balance" in text or "locked" in text):
            return ProviderError(f"{tail}: закончился баланс, пополните на fal.ai/dashboard/billing")
        if r.status_code in (401, 403):
            return ProviderError(f"{tail}: проверьте FAL_KEY")
        if r.status_code == 404:
            return ProviderError(f"{tail}: модель не найдена, проверьте FAL_MODEL / FAL_MODEL_FINAL")
        if r.status_code == 422:
            return ProviderError(f"{tail}: запрос отклонён (фильтр контента или параметры модели)")
        if r.status_code == 429 or r.status_code >= 500:
            return TransientProviderError(tail)
        return ProviderError(tail)
