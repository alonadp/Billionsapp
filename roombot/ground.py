"""Чтобы мебель стояла на полу, а не висела: точные болванки под угол комнаты, выравнивание низа по линиям пола и тень на полу.

Оси пола: u — вправо-вниз (вдоль правой стены), v — влево-вниз (вдоль левой), z — вверх. Единица — метр, пол комнаты примерно 4×4 м."""
from __future__ import annotations

import math

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

SLOPE = 264 / 434
M = 150                                  # пикселей комнаты в метре
AX, AY, AZ = math.sqrt(.5), math.sqrt(.5) * SLOPE, math.sqrt(1 - SLOPE ** 2)
CORNER = (540, 928)                      # задний угол пола


def project(u: float, v: float, z: float = 0, scale: float = M, origin=CORNER) -> tuple[float, float]:
    return origin[0] + (u - v) * AX * scale, origin[1] + (u + v) * AY * scale - z * AZ * scale


def _legs(du, dv, h, t=.07):
    return [(u, v, 0, t, t, h) for u, v in ((0, 0), (du - t, 0), (0, dv - t), (du - t, dv - t))]


# (u, v, z, размер u, размер v, размер z); порядок — от дальних к ближним
BLOCKS = {
    "bed": [*_legs(2.0, 1.1, .3, .08), (0, 0, .14, .08, 1.1, .82), (.08, .03, .2, 1.84, 1.04, .3), (.14, .12, .5, .34, .38, .1), (.14, .6, .5, .34, .38, .1), (1.92, 0, .14, .08, 1.1, .4)],
    "desk": [*_legs(.8, 1.6, .72), (0, 0, .72, .8, 1.6, .05), (.12, .12, .77, .42, .2, .44), (.14, .62, .77, .16, .12, .1), (.14, .42, .87, .06, .85, .36), (.48, .5, .77, .18, .5, .03), (.5, .32, .77, .1, .07, .03)],
    "desk_common": [*_legs(.8, 1.6, .72), (0, 0, .72, .8, 1.6, .05), (.1, .12, .77, .42, .2, .42), (.06, .55, .77, .4, .5, .08), (.02, .57, .85, .42, .46, .4), (.55, .52, .77, .17, .48, .03), (.57, .34, .77, .1, .07, .03)],
    "coffee_table": [*_legs(.65, 1.05, .36), (0, 0, .36, .65, 1.05, .06)],
    "stand": [(0, 0, 0, .5, .55, .55)],
}
BLOCK_NOTE = {
    "bed": "The tall slab at the upper left is the headboard, the low slab at the lower right is the footboard, two pillows lie next to the headboard.",
    "desk": "The upright slab on the desk is the monitor area, its screens face the lower right. The box behind it is the PC tower, the thin plate in front is the keyboard, the tiny one is the mouse.",
    "desk_common": "The big cube on the desk is one old CRT monitor, its screen faces the lower right. The tall box behind it is the PC tower, the thin plate in front is the keyboard, the tiny one is the mouse.",
    "coffee_table": "It is a low table with four legs, nothing stands on it.",
    "stand": "The front of the object is the face that looks to the lower right.",
}


def span(cat: str) -> tuple[float, float, float]:
    b = BLOCKS[cat]
    return tuple(max(x[i] + x[i + 3] for x in b) for i in range(3))


def blockout(cat: str, size: tuple[int, int], fill: float, bg) -> tuple[Image.Image, float]:
    """Серая болванка по центру холста; возвращает её и масштаб (пикселей холста в метре)."""
    du, dv, dz = span(cat)
    pts = [project(u, v, z, 1, (0, 0)) for u in (0, du) for v in (0, dv) for z in (0, dz)]
    x0, x1 = min(p[0] for p in pts), max(p[0] for p in pts); y0, y1 = min(p[1] for p in pts), max(p[1] for p in pts)
    k = size[0] * fill / max(x1 - x0, y1 - y0)
    o = (size[0] / 2 - (x0 + x1) / 2 * k, size[1] / 2 - (y0 + y1) / 2 * k)
    img = Image.new("RGB", size, bg); d = ImageDraw.Draw(img)
    for u, v, z, a, b, c in BLOCKS[cat]:
        P = lambda i, j, l: project(u + a * i, v + b * j, z + c * l, k, o)
        for face, col in (((P(0, 1, 0), P(1, 1, 0), P(1, 1, 1), P(0, 1, 1)), 120), ((P(1, 0, 0), P(1, 1, 0), P(1, 1, 1), P(1, 0, 1)), 160), ((P(0, 0, 1), P(1, 0, 1), P(1, 1, 1), P(0, 1, 1)), 205)):
            d.polygon(face, fill=(col,) * 3, outline=(70, 70, 70), width=3)
    return img, k


def _hull(alpha: np.ndarray) -> list[tuple[int, int]]:
    m = alpha > 127; ys = m.shape[0] - 1 - m[::-1].argmax(0); h: list = []
    for x in np.where(m.any(0))[0]:
        p = (int(x), int(ys[x]))
        while len(h) > 1 and (h[-1][0] - h[-2][0]) * (p[1] - h[-2][1]) - (h[-1][1] - h[-2][1]) * (p[0] - h[-2][0]) >= 0:
            h.pop()
        h.append(p)
    return h


def footprint(img: Image.Image):
    """Левый, ближний и правый углы, которыми вещь касается пола."""
    h = _hull(np.asarray(img.getchannel("A"))); f = max(range(len(h)), key=lambda i: h[i][1]); i = j = f
    steep = lambda a, b: abs(b[1] - a[1]) > 1.45 * abs(b[0] - a[0])
    while i > 0 and not steep(h[i - 1], h[i]):
        i -= 1
    while j < len(h) - 1 and not steep(h[j], h[j + 1]):
        j += 1
    return h[i], h[f], h[j]


def tilt(img: Image.Image) -> tuple[float, float]:
    """Наклон низа слева и справа; у ровно стоящей вещи оба равны SLOPE."""
    L, F, R = footprint(img)
    return (F[1] - L[1]) / max(F[0] - L[0], 1), (F[1] - R[1]) / max(R[0] - F[0], 1)


def rectify(img: Image.Image, limit: float = .16) -> Image.Image | None:
    """Выровнять низ точно по линиям пола (вертикали остаются вертикальными). None — перекос слишком большой, надо перерисовать."""
    a, b = tilt(img)
    if a + b < .5:
        return None
    d = 2 * SLOPE / (a + b); c = SLOPE - d * a
    if abs(c) > limit or not .8 < d < 1.25:
        return None
    w, h = img.size; lift = min(0, c * w); H = math.ceil(h * d + abs(c) * w)
    out = img.convert("RGBa").transform((w, H), Image.AFFINE, (1, 0, 0, -c / d, 1 / d, lift / d), resample=Image.BICUBIC).convert("RGBA")
    return out.crop(out.getchannel("A").point(lambda v: 255 * (v > 8)).getbbox())


ROUND = {"lamp": .1, "plant": .2, "chair": .25, "prop": .35}      # доля высоты снизу, по которой меряется круглое основание


def feet(img: Image.Image, cat: str) -> dict:
    """Опора вещи в долях картинки: многоугольник на полу и точка глубины."""
    w, h = img.size
    if cat == "rug":
        return {"shape": "flat", "foot": [.5, .5]}
    if cat in ROUND:
        a = np.asarray(img.getchannel("A")) > 127; xs = np.where(a[int(h * (1 - ROUND[cat])):].any(0))[0]
        bw = int(xs.max() - xs.min()); cx = int(xs.max() + xs.min()) / 2
        return {"shape": "round", "foot": [round(cx / w, 4), round(1 - bw * SLOPE / 2 / h, 4)], "base": round(bw / w, 4)}
    L, F, R = footprint(img); B = (L[0] + R[0] - F[0], L[1] + R[1] - F[1])
    n = lambda p: [round(p[0] / w, 4), round(p[1] / h, 4)]
    return {"shape": "box", "foot": n(((L[0] + R[0]) / 2, (L[1] + R[1]) / 2)), "corners": [n(B), n(R), n(F), n(L)]}


# видимый пол: задний угол, правый, ближний, левый
FLOOR = ((540, 928), (974, 1175), (541, 1428), (106, 1175))


def outline(ft: dict, width: float, height: float, at) -> list[tuple[float, float]]:
    """Точки, которыми вещь стоит на полу, если её точка опоры в at."""
    if ft["shape"] == "box":
        return [(at[0] + (x - ft["foot"][0]) * width, at[1] + (y - ft["foot"][1]) * height) for x, y in ft["corners"]]
    a, b = (width / 2, height / 2) if ft["shape"] == "flat" else (ft["base"] * width / 2, ft["base"] * width * SLOPE / 2)
    return [(at[0] + a * math.cos(t * math.pi / 8), at[1] + b * math.sin(t * math.pi / 8)) for t in range(16)]


def keep_inside(points, margin: float = 24, back: float = 5, floor=FLOOR) -> tuple[float, float]:
    """Наименьший сдвиг (dx, dy), после которого вся опора лежит на полу. margin — отступ от открытых краёв, back — от стен."""
    dx = dy = 0.0
    for _ in range(60):
        moved = False
        for i in range(4):
            (x0, y0), (x1, y1) = floor[i], floor[(i + 1) % 4]; n = math.hypot(x1 - x0, y1 - y0)
            nx, ny = -(y1 - y0) / n, (x1 - x0) / n                 # нормаль внутрь пола
            gap = min((x + dx - x0) * nx + (y + dy - y0) * ny for x, y in points) - (margin if i in (1, 2) else back)
            if gap < -.05:
                dx -= gap * nx; dy -= gap * ny; moved = True
        if not moved:
            break
    return dx, dy


def fill_holes(img: Image.Image, color=(16, 15, 24), alpha: int = 225) -> Image.Image:
    """Сквозные дырки решётки (ящики) залить тёмным: внутри темно, пол сквозь вещь не просвечивает."""
    im = img.convert("RGBA"); a = im.getchannel("A"); w, h = im.size
    out = Image.new("L", (w + 2, h + 2)); out.paste(a.point(lambda v: 255 * (v > 100)), (1, 1)); ImageDraw.floodfill(out, (0, 0), 128)
    hole = out.crop((1, 1, w + 1, h + 1)).point(lambda v: alpha * (v == 0)).filter(ImageFilter.MaxFilter(3))
    dark = Image.new("RGBA", im.size, (*color, 0)); dark.putalpha(ImageChops.multiply(hole, out.crop((1, 1, w + 1, h + 1)).point(lambda v: 255 * (v != 128))))
    return Image.alpha_composite(dark, im)


def shadow(size: tuple[int, int], ft: dict) -> tuple[Image.Image, int]:
    """Тень отдельным слоем (L) и отступ вокруг вещи: мягкая под всем низом и плотная там, где вещь касается пола."""
    w, h = size; pad = round(w * (.12 + (.45 * ft["base"] if ft["shape"] == "round" else 0))) + (4 if ft["shape"] != "box" else round(min(w, 150) * .36))
    big = (w + 2 * pad, h + 2 * pad); soft, hard = Image.new("L", big), Image.new("L", big); ds, dh = ImageDraw.Draw(soft), ImageDraw.Draw(hard)
    P = lambda p: (p[0] * w + pad, p[1] * h + pad)
    if ft["shape"] == "flat":
        ds.ellipse((pad, pad + h * .02, pad + w, pad + h * 1.02), fill=150); r1, r2 = w * .008, 1
    elif ft["shape"] == "round":
        x, y = P(ft["foot"]); a = ft["base"] * w / 2; b = a * SLOPE
        ds.ellipse((x - a * 1.25, y - b * 1.15, x + a * 1.45, y + b * 1.25), fill=150); dh.ellipse((x - a, y - b * .9, x + a, y + b * 1.04), fill=150); r1, r2 = a * .22, a * .07
    else:
        c = [P(p) for p in ft["corners"]]; cast = w * .05
        ds.polygon([(x + (cast if i in (0, 1, 2) else 0), y + (cast * SLOPE if i in (1, 2) else 0)) for i, (x, y) in enumerate(c)], fill=205)
        wide = Image.new("L", big); m = min(w, 150); cx, cy = P(ft["foot"])       # широкая мягкая тень вокруг: без неё ящик кажется висящим
        ImageDraw.Draw(wide).polygon([(cx + (x - cx) * (1 + .42 * m / w), cy + (y - cy) * (1 + .42 * m / w)) for x, y in c], fill=215)
        soft = ImageChops.lighter(soft, wide.filter(ImageFilter.GaussianBlur(float(max(1, m * .1)))))
        r = w * .035
        for x, y in c:
            dh.ellipse((x - r, y - r * SLOPE - r * .3, x + r, y + r * SLOPE - r * .3), fill=190)
        dh.line([c[3], c[2], c[1]], fill=225, width=max(2, round(w * .02))); r1, r2 = w * .025, w * .009
    soft = soft.filter(ImageFilter.GaussianBlur(float(max(1, r1)))); hard = hard.filter(ImageFilter.GaussianBlur(float(max(.8, r2))))
    return Image.fromarray(np.maximum(np.asarray(soft), np.asarray(hard))), pad


def put(room: Image.Image, img: Image.Image, width: int, foot_at: tuple[float, float], cat: str) -> Image.Image:
    im = img.resize((width, max(1, round(img.height * width / img.width))), Image.LANCZOS); ft = feet(im, cat)
    x, y = round(foot_at[0] - ft["foot"][0] * im.width), round(foot_at[1] - ft["foot"][1] * im.height)
    sh, pad = shadow(im.size, ft); out = room.convert("RGB")
    out.paste((10, 7, 14), (x - pad, y - pad), sh); out.paste(im, (x, y), im)
    return out
