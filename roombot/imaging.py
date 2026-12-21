"""Работа с изображениями: маска силуэта комнаты, проверка геометрии, склейка с эталонным фоном.

Идея: генератор может перерисовать стиль (цвета, материалы, свет), но НЕ геометрию.
Поэтому каждый результат проверяется по эталону (маска силуэта + грубая карта границ),
а при склейке всё за пределами силуэта берётся из эталона — фон и размер всегда одинаковые.
"""
from __future__ import annotations

import io
from dataclasses import dataclass

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

CANVAS = (1080, 1920)  # (w, h) — единый кадр для всех вариантов и слоёв


def load_rgb(data: bytes | str) -> Image.Image:
    img = Image.open(io.BytesIO(data) if isinstance(data, (bytes, bytearray)) else data)
    return img.convert("RGB")


def to_png(img: Image.Image) -> bytes:
    buf = io.BytesIO()
    img.save(buf, format="PNG", optimize=True)
    return buf.getvalue()


def fit_to_canvas(img: Image.Image, tol: float = 0.02) -> Image.Image:
    """Приводит результат генератора к кадру CANVAS. Другой формат кадра (> tol) — ошибка:
    растягивать нельзя, иначе геометрия поедет."""
    w, h = img.size
    if abs(w / h - CANVAS[0] / CANVAS[1]) > tol * (CANVAS[0] / CANVAS[1]):
        raise ValueError(f"неверное соотношение сторон {w}x{h}, ожидалось 9:16")
    return img if img.size == CANVAS else img.resize(CANVAS, Image.LANCZOS)


def _gauss(arr: np.ndarray, sigma: float) -> np.ndarray:
    return ndi.gaussian_filter(arr.astype(np.float32), sigma=(sigma, sigma, 0) if arr.ndim == 3 else sigma)


def room_mask(img: Image.Image, edge_thr: float = 5.0) -> np.ndarray:
    """Силуэт комнаты: всё, что не отделено от краёв кадра гладким фоном.
    Фон — плавный градиент (малая производная), у комнаты по контуру сильный перепад."""
    a = _gauss(np.asarray(img), 4.0)
    gy = ndi.sobel(a, axis=0) / 8.0
    gx = ndi.sobel(a, axis=1) / 8.0
    grad = np.sqrt((gx ** 2 + gy ** 2).sum(axis=2))
    smooth = grad < edge_thr
    lab, _ = ndi.label(smooth)
    border = np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))
    bg = np.isin(lab, border[border > 0])
    room = ~bg
    room = ndi.binary_closing(room, iterations=3)
    room = ndi.binary_fill_holes(room)
    # самая большая связная область (отсекаем шум)
    lab2, n = ndi.label(room)
    if n > 1:
        sizes = ndi.sum(room, lab2, range(1, n + 1))
        room = lab2 == (1 + int(np.argmax(sizes)))
    return room


def _grad_mag(img: Image.Image, sigma: float = 4.0) -> np.ndarray:
    a = _gauss(np.asarray(img), sigma)
    gy, gx = ndi.sobel(a, axis=0) / 8.0, ndi.sobel(a, axis=1) / 8.0
    return np.sqrt((gx ** 2 + gy ** 2).sum(axis=2))


def outside_edge_fraction(gen: Image.Image, base_mask: np.ndarray, thr: float = 5.0, margin: int = 14) -> float:
    """Доля «рёбер» ВНЕ эталонного силуэта. Фон должен остаться гладким; если комната выросла/сдвинулась/
    масштабировалась, её контур появится снаружи. Не зависит от оттенка и яркости фона."""
    far = ~ndi.binary_dilation(base_mask, iterations=margin)
    return float((_grad_mag(gen)[far] > thr).mean())


def structure_map(img: Image.Image, block: int = 8) -> np.ndarray:
    """Грубая карта границ по лог-яркости: текстура гаснет, крупные линии (углы стен, кромка пола, окно) остаются;
    логарифм делает карту устойчивой к общей яркости (тёмные стили не бракуются)."""
    g = np.log(np.asarray(img.convert("L"), dtype=np.float32) + 10.0)
    g = ndi.gaussian_filter(g, 3.0)
    mag = np.hypot(ndi.sobel(g, axis=0), ndi.sobel(g, axis=1))
    h, w = (mag.shape[0] // block) * block, (mag.shape[1] // block) * block
    return mag[:h, :w].reshape(h // block, block, w // block, block).mean(axis=(1, 3))


def structure_corr(a: Image.Image, b: Image.Image, mask: np.ndarray, block: int = 8, erode: int = 24) -> float:
    """Корреляция карт границ ВНУТРИ комнаты (контур по периметру исключён: у тёмной комнаты он легитимно слабеет)."""
    ma, mb = structure_map(a, block), structure_map(b, block)
    inner = ndi.binary_erosion(mask, iterations=erode)[: ma.shape[0] * block : block, : ma.shape[1] * block : block][: ma.shape[0], : ma.shape[1]]
    ma, mb = ma[inner], mb[inner]
    ma = ma - ma.mean(); mb = mb - mb.mean()
    den = np.linalg.norm(ma) * np.linalg.norm(mb)
    return float(ma @ mb / den) if den else 0.0


@dataclass
class Verdict:
    ok: bool
    outside: float
    corr: float
    reason: str = ""

    def short(self) -> str:
        return f"outside={self.outside:.4f} corr={self.corr:.2f}"


def validate(base: Image.Image, base_mask: np.ndarray, gen: Image.Image, *, max_outside: float, min_corr: float) -> Verdict:
    outside, corr = outside_edge_fraction(gen, base_mask), structure_corr(base, gen, base_mask)
    reasons = []
    if outside > max_outside: reasons.append(f"комната вышла за эталонный контур (рёбер вне контура {outside:.4f} > {max_outside})")
    if corr < min_corr: reasons.append(f"структура не совпала ({corr:.2f} < {min_corr})")
    return Verdict(not reasons, outside, corr, "; ".join(reasons))


def composite(base: Image.Image, gen: Image.Image, base_mask: np.ndarray, feather: float = 2.0) -> Image.Image:
    """Внутри силуэта — результат генератора, снаружи — эталонный фон. Мягкий край 2px."""
    m = ndi.binary_dilation(base_mask, iterations=1).astype(np.float32)
    m = ndi.gaussian_filter(m, feather, truncate=3.0)
    m = np.where(m < 0.004, 0.0, np.where(m > 0.996, 1.0, m))[..., None]   # хвосты гаусса не должны трогать фон
    out = np.asarray(gen, np.float32) * m + np.asarray(base, np.float32) * (1 - m)
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))
