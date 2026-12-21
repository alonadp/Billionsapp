"""Зоны эталонной комнаты. Всё, что не входит в зону правки, берётся из исходника пиксель в пиксель, поэтому варианты
совпадают по контуру, цоколю и окну, а вид из окна — самостоятельный слой, который подходит к любому интерьеру.
Разметка лежит в base/<эталон>.json (координаты в кадре 1080x1920)."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from .imaging import CANVAS

SS = 4   # сглаживание краёв


def _mask(polygons) -> np.ndarray:
    """Маска 0..1 со сглаженным краем (рисуем только нужный прямоугольник: полный кадр x4 занял бы слишком много памяти)."""
    pts = np.concatenate([np.asarray(p) for p in polygons])
    x0, y0 = np.maximum(pts.min(0).astype(int) - 2, 0)
    x1, y1 = np.minimum(pts.max(0).astype(int) + 3, CANVAS)
    img = Image.new("L", ((x1 - x0) * SS, (y1 - y0) * SS), 0)
    d = ImageDraw.Draw(img)
    for p in polygons:
        d.polygon([((x - x0) * SS, (y - y0) * SS) for x, y in p], fill=255)
    out = np.zeros((CANVAS[1], CANVAS[0]), np.float32)
    out[y0:y1, x0:x1] = np.asarray(img.resize((x1 - x0, y1 - y0), Image.BOX), np.float32) / 255
    return out


class Zones:
    def __init__(self, interior, window, glass):
        self.inside = _mask([interior])
        self.window = _mask([window])
        self.glass = _mask(glass)
        xs, ys = zip(*window)
        self.window_box = (min(xs) - 10, min(ys) - 10, max(xs) + 10, max(ys) + 10)
        self.surfaces = self.inside * (1 - self.window)      # стены и пол без окна

    @classmethod
    def load(cls, base_image: Path) -> "Zones":
        p = Path(base_image).with_suffix(".json")
        if not p.is_file():
            raise SystemExit(f"нет разметки эталона {p}: нужны зоны interior, window, glass")
        d = json.loads(p.read_text("utf-8"))
        return cls(d["interior"], d["window"], d["glass"])

    def for_kind(self, kind: str) -> np.ndarray:
        return {"style": self.surfaces, "refine": self.surfaces, "window": self.glass}.get(kind, self.inside)


def blend(under: Image.Image, over: Image.Image, mask: np.ndarray) -> Image.Image:
    m = mask[..., None]
    out = np.asarray(over, np.float32) * m + np.asarray(under, np.float32) * (1 - m)
    return Image.fromarray(np.clip(out + 0.5, 0, 255).astype(np.uint8))


def glass_layer(view: Image.Image, glass: np.ndarray) -> Image.Image:
    """Вид из окна отдельным прозрачным PNG полного кадра: кладётся поверх любого интерьера без подгонки."""
    rgba = np.dstack([np.asarray(view.convert("RGB")), (glass * 255 + 0.5).astype(np.uint8)])
    rgba[glass == 0] = 0
    return Image.fromarray(rgba, "RGBA")
