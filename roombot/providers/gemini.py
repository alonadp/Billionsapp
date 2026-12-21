from __future__ import annotations

import base64
import re

import httpx

from .base import ProviderError, TransientProviderError

URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"


class GeminiProvider:
    name = "gemini"

    def __init__(self, api_key: str, model: str, timeout: float = 150.0, client: httpx.AsyncClient | None = None, model_final: str | None = None):
        self._key, self._model, self._model_final = api_key, model, model_final or model
        self._client = client or httpx.AsyncClient(timeout=timeout)

    async def aclose(self) -> None:
        await self._client.aclose()

    async def edit(self, image_png: bytes, prompt: str, seed: int | None = None, quality: str = "draft") -> bytes:
        body = {
            "contents": [{"parts": [
                {"text": prompt},
                {"inline_data": {"mime_type": "image/png", "data": base64.b64encode(image_png).decode()}},
            ]}],
            "generationConfig": {"responseModalities": ["IMAGE"], "temperature": 0.7,
                                 "imageConfig": {"aspectRatio": "9:16"}},   # сверьте имя поля с актуальной документацией
        }
        if seed is not None:
            body["generationConfig"]["seed"] = seed  # лучшая попытка: не все модели учитывают
        try:
            r = await self._client.post(URL.format(model=self._model_final if quality == "final" else self._model), json=body, headers={"x-goog-api-key": self._key})
        except httpx.TimeoutException as e:
            raise TransientProviderError("таймаут Gemini") from e
        except httpx.HTTPError as e:
            raise TransientProviderError(f"сетевая ошибка Gemini: {type(e).__name__}") from e
        if r.status_code == 429 and re.search(r"limit:\s*0\b", r.text):
            # квота модели равна нулю (обычно не включён биллинг) — повторы не помогут
            raise ProviderError("Gemini HTTP 429: у проекта нулевой лимит на эту модель. Включите оплату (Billing) в Google AI Studio")
        if r.status_code in (429, 500, 502, 503, 504):
            raise TransientProviderError(f"Gemini HTTP {r.status_code}")
        if r.status_code != 200:
            # тело ответа не пробрасываем пользователю (может содержать лишнее) — только код
            raise ProviderError(f"Gemini HTTP {r.status_code}")
        data = r.json()
        if (fb := data.get("promptFeedback", {}).get("blockReason")):
            raise ProviderError(f"запрос заблокирован фильтром: {fb}")
        for cand in data.get("candidates", []):
            for part in cand.get("content", {}).get("parts", []):
                blob = part.get("inlineData") or part.get("inline_data")
                if blob and blob.get("data"):
                    return base64.b64decode(blob["data"])
        raise ProviderError("в ответе Gemini нет изображения")
