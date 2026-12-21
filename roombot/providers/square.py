"""Комната целиком лежит в центральном квадрате кадра. Генерируем только его: весь мегапиксель уходит на комнату, а не на пустой фон."""
from __future__ import annotations

import io

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter1d

from .base import ProviderError


def crop_box(size: tuple[int, int]) -> tuple[int, int, int, int]:
    w, h = size
    top = (h - w) // 2
    return 0, top, w, top + w


def crop_square(png: bytes, side: int) -> tuple[bytes, tuple[int, int]]:
    """Возвращает (png квадрата side x side, размер исходного кадра)."""
    src = Image.open(io.BytesIO(png)).convert("RGB")
    buf = io.BytesIO()
    src.crop(crop_box(src.size)).resize((side, side), Image.LANCZOS).save(buf, "PNG")
    return buf.getvalue(), src.size


def restore(img: Image.Image, size: tuple[int, int]) -> bytes:
    """Квадрат -> полный кадр, верх и низ достраиваются его же краевым фоном. Вклейка в исходник дала бы шов (фон у модели
    другого оттенка), который проверка приняла бы за сдвиг комнаты. Пайплайн всё равно заменит фон эталонным."""
    if abs(img.width - img.height) > 0.02 * img.height:
        raise ProviderError(f"модель вернула кадр {img.width}x{img.height} вместо квадрата")
    left, top, right, bottom = crop_box(size)
    sq = np.asarray(img.convert("RGB").resize((right - left, bottom - top), Image.LANCZOS))

    def row(rows):
        return gaussian_filter1d(rows.astype(np.float32).mean(axis=0), 12, axis=0, mode="nearest").round().astype(np.uint8)
    full = np.concatenate([np.repeat(row(sq[:8])[None], top, 0), sq, np.repeat(row(sq[-8:])[None], size[1] - bottom, 0)])
    out = io.BytesIO(); Image.fromarray(full).save(out, "PNG")
    return out.getvalue()


def square_prompt(prompt: str) -> str:
    return prompt.replace("9:16 canvas", "square canvas")
