from __future__ import annotations

from typing import Protocol


class ProviderError(Exception):
    """Постоянная ошибка провайдера (блокировка контента, неверный ключ, плохой ответ). Повторять бессмысленно."""


class TransientProviderError(ProviderError):
    """Временная ошибка (429, 5xx, таймаут). Можно повторить с паузой."""


class ImageProvider(Protocol):
    name: str

    async def edit(self, image_png: bytes, prompt: str, seed: int | None = None, quality: str = "draft") -> bytes:
        """quality: draft (дёшево) | final. Принимает исходник (PNG, кадр 9:16) и промпт, возвращает PNG/JPEG-байты результата."""

    async def aclose(self) -> None: ...
