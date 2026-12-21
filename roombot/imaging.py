"""Работа с изображениями: маска силуэта комнаты, проверка геометрии, склейка с эталонным фоном.

Идея: генератор может перерисовать стиль (цвета, материалы, свет), но НЕ геометрию.
Поэтому каждый результат проверяется по эталону (маска силуэта + грубая карта границ),
а склейка по зонам (geometry.py) берёт из него только то, что разрешено менять.
"""
from __future__ import annotations

import io
from dataclasses import dataclass

import numpy as np
from PIL import Image
from scipy import ndimage as ndi
from scipy.signal import fftconvolve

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


def _edges_half(img: Image.Image) -> np.ndarray:
    g = np.log(np.asarray(img.convert("L").resize((CANVAS[0] // 2, CANVAS[1] // 2), Image.BOX), np.float32) + 10.0)
    g = ndi.gaussian_filter(g, 1.0)
    return np.minimum(np.hypot(ndi.sobel(g, 0), ndi.sobel(g, 1)), 1.0)


def _match(ea: np.ndarray, eb: np.ndarray, box, reach: int) -> np.ndarray:
    """Совпадение участка box (x0, y0, x1, y1) при сдвигах до ±reach; eb расширена на reach с каждой стороны."""
    x0, y0, x1, y1 = box
    t, s = ea[y0:y1, x0:x1], eb[y0:y1 + 2 * reach, x0:x1 + 2 * reach]
    tz, one = t - t.mean(), np.ones_like(t)
    var = fftconvolve(s * s, one, "valid") - fftconvolve(s, one, "valid") ** 2 / t.size
    return fftconvolve(s, tz[::-1, ::-1], "valid") / np.sqrt(np.maximum(var, 1e-2) * max((tz ** 2).sum(), 1e-6))


def _shift(ncc: np.ndarray) -> int:
    r = ncc.shape[0] // 2
    dy, dx = np.unravel_index(ncc.argmax(), ncc.shape)
    return int(max(abs(dx - r), abs(dy - r)) * 2)


def window_shift(a: Image.Image, b: Image.Image, box: tuple[int, int, int, int], reach: int = 24) -> int:
    """Сдвиг окна в px (до 48). Окно при склейке берётся из эталона: уехавшее у модели осталось бы рядом вторым."""
    return _shift(_match(_edges_half(a), np.pad(_edges_half(b), reach, mode="edge"), [v // 2 for v in box], reach))


def drift_map(a: Image.Image, b: Image.Image, mask: np.ndarray, reach: int = 16) -> tuple[list[int], int]:
    """Насколько сместилась комната. Делим её на 3x3 участка и для каждого строим карту «совпадение при сдвиге на (dx, dy)».
    Один участок ненадёжен (новый рисунок стен сбивает), поэтому карты складываются по сторонам комнаты.
    Возвращает ([сдвиг всей комнаты, левой, правой, верхней, нижней стороны] в px, число точно уехавших участков)."""
    ea, eb = _edges_half(a), np.pad(_edges_half(b), reach, mode="edge")
    ys, xs = np.where(mask[::2, ::2])
    gx = np.linspace(max(xs.min() - 4, 0), min(xs.max() + 5, ea.shape[1]), 4).astype(int)
    gy = np.linspace(max(ys.min() - 4, 0), min(ys.max() + 5, ea.shape[0]), 4).astype(int)
    maps, moved = np.empty((3, 3, 2 * reach + 1, 2 * reach + 1)), 0

    for j in range(3):
        for i in range(3):
            ncc = maps[j, i] = _match(ea, eb, (gx[i], gy[j], gx[i + 1], gy[j + 1]), reach)
            # уехал, только если на исходном месте совпадение заметно хуже; иначе участок просто сменил рисунок
            moved += _shift(ncc) > MAX_LOCAL and ncc[reach - 2:reach + 3, reach - 2:reach + 3].max() < SURE * ncc.max()
    groups = [maps.mean((0, 1)), maps[:, 0].mean(0), maps[:, 2].mean(0), maps[0].mean(0), maps[2].mean(0)]
    return [_shift(g) for g in groups], int(moved)


@dataclass
class Verdict:
    ok: bool
    outside: float
    corr: float
    drift: float = 0.0        # сдвиг всей комнаты, px
    moved: int = 0            # участков из 9, уехавших дальше допуска
    reason: str = ""

    def short(self) -> str:
        return f"сдвиг={self.drift:.0f}px участков={self.moved}/9 corr={self.corr:.2f} outside={self.outside:.4f}"


SURE = 0.85        # на исходном месте совпадение хуже этой доли лучшего -> участок действительно уехал
MAX_DRIFT = 4      # px, вся комната
MAX_LOCAL = 6      # px, одна сторона или участок
MAX_MOVED = 2      # участков из 9


def validate(base: Image.Image, base_mask: np.ndarray, gen: Image.Image, *, max_outside: float, min_corr: float,
             window: tuple[int, int, int, int] | None = None) -> Verdict:
    outside, corr = outside_edge_fraction(gen, base_mask), structure_corr(base, gen, base_mask)
    sides, moved = drift_map(base, gen, base_mask)
    drift = float(sides[0])
    reasons = []
    if drift > MAX_DRIFT: reasons.append(f"комната сдвинулась на {drift:.0f} px")
    if sum(d > MAX_LOCAL for d in sides[1:]) > 1: reasons.append(f"комната изменила размер (сдвиг сторон {sides[1:]} px)")
    if window and (w := window_shift(base, gen, window)) > MAX_LOCAL: reasons.append(f"окно сместилось на {w} px")
    if moved > MAX_MOVED: reasons.append(f"часть комнаты уехала ({moved} из 9 участков)")
    if outside > max_outside: reasons.append(f"лишнее вокруг комнаты ({outside:.4f} > {max_outside})")
    if corr < min_corr: reasons.append(f"это другая комната ({corr:.2f} < {min_corr})")
    return Verdict(not reasons, outside, corr, drift, moved, "; ".join(reasons))
