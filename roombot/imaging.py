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


def mask_iou(a: np.ndarray, b: np.ndarray) -> float:
    inter = np.logical_and(a, b).sum()
    union = np.logical_or(a, b).sum()
    return float(inter / union) if union else 0.0


def centroid_drift(a: np.ndarray, b: np.ndarray) -> float:
    ca = np.array(ndi.center_of_mass(a)); cb = np.array(ndi.center_of_mass(b))
    return float(np.linalg.norm(ca - cb))


def structure_map(img: Image.Image, block: int = 8) -> np.ndarray:
    """Грубая карта границ: размытие -> градиент -> усреднение блоками. Текстура гаснет, крупные линии
    (углы стен, кромки пола, окно) остаются."""
    g = np.asarray(img.convert("L"), dtype=np.float32)
    g = ndi.gaussian_filter(g, 3.0)
    mag = np.hypot(ndi.sobel(g, axis=0), ndi.sobel(g, axis=1))
    h, w = (mag.shape[0] // block) * block, (mag.shape[1] // block) * block
    return mag[:h, :w].reshape(h // block, block, w // block, block).mean(axis=(1, 3))


def structure_corr(a: Image.Image, b: Image.Image, mask: np.ndarray | None = None) -> float:
    ma, mb = structure_map(a), structure_map(b)
    if mask is not None:
        m = ndi.binary_dilation(mask, iterations=12)[: ma.shape[0] * 8 : 8, : ma.shape[1] * 8 : 8][: ma.shape[0], : ma.shape[1]]
        ma, mb = ma[m], mb[m]
    ma = ma.ravel() - ma.mean(); mb = mb.ravel() - mb.mean()
    den = np.linalg.norm(ma) * np.linalg.norm(mb)
    return float(ma @ mb / den) if den else 0.0


@dataclass
class Verdict:
    ok: bool
    iou: float
    drift: float
    corr: float
    reason: str = ""

    def short(self) -> str:
        return f"iou={self.iou:.3f} drift={self.drift:.1f}px corr={self.corr:.2f}"


def validate(base: Image.Image, base_mask: np.ndarray, gen: Image.Image, *,
             min_iou: float, max_drift: float, min_corr: float) -> tuple[Verdict, np.ndarray]:
    gm = room_mask(gen)
    iou, drift, corr = mask_iou(base_mask, gm), centroid_drift(base_mask, gm), structure_corr(base, gen, base_mask)
    reasons = []
    if iou < min_iou: reasons.append(f"силуэт отличается (IoU {iou:.3f} < {min_iou})")
    if drift > max_drift: reasons.append(f"сдвиг {drift:.1f}px > {max_drift}")
    if corr < min_corr: reasons.append(f"структура не совпала ({corr:.2f} < {min_corr})")
    return Verdict(not reasons, iou, drift, corr, "; ".join(reasons)), gm


def composite(base: Image.Image, gen: Image.Image, base_mask: np.ndarray, feather: float = 2.0) -> Image.Image:
    """Внутри силуэта — результат генератора, снаружи — эталонный фон. Мягкий край 2px."""
    m = ndi.binary_dilation(base_mask, iterations=1).astype(np.float32)
    m = ndi.gaussian_filter(m, feather, truncate=3.0)
    m = np.where(m < 0.004, 0.0, np.where(m > 0.996, 1.0, m))[..., None]   # хвосты гаусса не должны трогать фон
    out = np.asarray(gen, np.float32) * m + np.asarray(base, np.float32) * (1 - m)
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))
