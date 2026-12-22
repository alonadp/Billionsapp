"""Провода: лежат в объёме комнаты (u, v — метры по полу, z — высота), поэтому гнутся по перспективе и честно прячутся за вещами."""
from __future__ import annotations

import math

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

from . import ground as G

STEP = .02      # шаг точек вдоль провода, м
Z = 3           # сглаживание


def unproject(x: float, y: float, z: float = 0.0) -> tuple[float, float]:
    """Точка экрана на высоте z -> координаты пола."""
    s = (y - G.CORNER[1]) / (G.AY * G.M) + z * G.AZ / G.AY; d = (x - G.CORNER[0]) / (G.AX * G.M)
    return (s + d) / 2, (s - d) / 2


def route(points) -> np.ndarray:
    """Плавная линия через точки (центростремительный Кэтмулл — Ром: без петель и перелётов), равный шаг, не ниже пола."""
    P = [np.array(p, float) for p in points]; P = [2 * P[0] - P[1], *P, 2 * P[-1] - P[-2]]; out = []
    for a, b, c, d in zip(P, P[1:], P[2:], P[3:]):
        t0 = 0.0; t1 = t0 + max(np.linalg.norm(b - a), 1e-6) ** .5; t2 = t1 + max(np.linalg.norm(c - b), 1e-6) ** .5; t3 = t2 + max(np.linalg.norm(d - c), 1e-6) ** .5
        for t in np.linspace(t1, t2, max(3, math.ceil(np.linalg.norm(c - b) / STEP)), endpoint=False):
            A1 = (t1 - t) / (t1 - t0) * a + (t - t0) / (t1 - t0) * b; A2 = (t2 - t) / (t2 - t1) * b + (t - t1) / (t2 - t1) * c; A3 = (t3 - t) / (t3 - t2) * c + (t - t2) / (t3 - t2) * d
            B1 = (t2 - t) / (t2 - t0) * A1 + (t - t0) / (t2 - t0) * A2; B2 = (t3 - t) / (t3 - t1) * A2 + (t - t1) / (t3 - t1) * A3
            out.append((t2 - t) / (t2 - t1) * B1 + (t - t1) / (t2 - t1) * B2)
    out.append(P[-2]); o = np.array(out); o[:, 2] = np.maximum(o[:, 2], 0)
    return o


def hidden(p, box) -> bool:
    """Точка провода за вещью или под ней? box = (u1, v1, z1): ближняя к зрителю граница вещи и её верх."""
    return p[0] < box[0] - .005 and p[1] < box[1] - .005 and p[2] < box[2] - .005


def inside(route_: np.ndarray, margin: float = 6) -> bool:
    """Лежащая на полу часть провода целиком на полу."""
    pts = [G.project(*p) for p in route_ if p[2] < .01]
    return not pts or max(map(abs, G.keep_inside(pts, margin, 0))) < .5


def draw(img: Image.Image, line: np.ndarray, color, things, width: float = 4, glow: float = 0, own=((), ()), plugs=(True, True), jacks=(False, False), top: int = 420) -> Image.Image:
    """things: [(ключ, box, слой L размером с кадр)]; own — ключи вещей, в которые воткнуты начало и конец; jacks — нарисовать под вилкой разъём."""
    size = (img.width, img.width); at = [G.project(*p) for p in line]; at = [((x) * Z, (y - top) * Z) for x, y in at]; n = len(line)
    full = lambda pts, w, off=(0, 0): _stroke(size, pts, w, off)
    end = lambda i, who: (who in own[0] and i < 13) or (who in own[1] and i >= n - 13)     # у самой вилки вещь провод не закрывает
    cover = [frozenset(k for k, b, _ in things if hidden(p, b) and not end(i, k)) for i, p in enumerate(line)]
    layers = {k: m for k, _, m in things}; runs = []; i = 0
    while i < n - 1:
        j = i
        while j < n - 1 and cover[j] == cover[i]:
            j += 1
        runs.append((at[max(0, i - 1):j + 1], cover[i], line[i:j + 1])); i = j
    def paint(w, off=(0, 0), only=None):
        m = Image.new("L", size)
        for pts, c, l in runs:
            if only is not None and not only(l):
                continue
            s = full(pts, w, off)
            for k in c:
                s = ImageChops.multiply(s, ImageChops.invert(layers[k]))
            m = ImageChops.lighter(m, s)
        return m
    c = img.convert("RGB"); lying = lambda l: float(l[:, 2].min()) < .03
    sh = ImageChops.lighter(paint(width + 1.5, (1.2, 2.2), lying).filter(ImageFilter.GaussianBlur(1.6)), paint(width + 5, (1.5, 3), lying).filter(ImageFilter.GaussianBlur(4)).point(lambda v: int(v * .55)))
    c.paste((8, 5, 10), (0, 0), sh.point(lambda v: int(v * .8)))
    body = paint(width)
    if glow:
        l = Image.composite(Image.new("RGB", size, tuple(color)), Image.new("RGB", size), paint(width + 1)).filter(ImageFilter.GaussianBlur(7))
        c = ImageChops.screen(c, l.point(lambda v: min(255, int(v * glow))))
    c.paste(tuple(int(v * .32) for v in color), (0, 0), body); c.paste(tuple(color), (0, 0), ImageChops.multiply(body, paint(width - 1.5, (-.2, -.3))))
    c.paste(tuple(int(v + (255 - v) * .45) for v in color), (0, 0), ImageChops.multiply(body, paint(.9, (-.4, -width * .2))).point(lambda v: int(v * .8)))
    for i, on in enumerate(jacks):      # разъём на корпусе: видно, что вилка вставлена в технику
        if on:
            x, y = at[0 if i == 0 else -1]; x /= Z; y /= Z; k = G.SLOPE if jacks[i] == "L" else -G.SLOPE
            for r, col in ((5.8, (12, 11, 15)), (4.7, (150, 146, 142)), (3.7, (30, 29, 36))):
                m = Image.new("L", (size[0] * Z, size[1] * Z)); ImageDraw.Draw(m).polygon([((x + a * r) * Z, (y + b * r + a * r * k) * Z) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], fill=255); c.paste(col, (0, 0), m.resize(size, Image.LANCZOS))
    for i, on in enumerate(plugs):      # вилка: последние сантиметры толще и темнее
        if on:
            q = at[:3] if i == 0 else at[-3:]; c.paste((10, 9, 13), (0, 0), _stroke(size, q, width + 3.2)); c.paste((44, 43, 50), (0, 0), _stroke(size, q, width + 1.4))
    return c


def _stroke(size, pts, w, off=(0, 0)) -> Image.Image:
    m = Image.new("L", (size[0] * Z, size[1] * Z)); d = ImageDraw.Draw(m); q = [(x + off[0] * Z, y + off[1] * Z) for x, y in pts]; e = w * Z / 2
    if len(q) > 1:
        d.line(q, fill=255, width=max(1, round(w * Z)), joint="curve")
    for x, y in (q[0], q[-1]):
        d.ellipse((x - e, y - e, x + e, y + e), fill=255)
    return m.resize(size, Image.LANCZOS)
