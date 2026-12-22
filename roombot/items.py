"""Мебель отдельными слоями: одна вещь под углом комнаты на прозрачном фоне.

Вещь рисуется на однотонном «ключевом» фоне, который потом вырезается. На фон нанесена разметка пола того же цвета, но темнее:
модель видит по ней наклон комнаты, а при вырезании разметка исчезает вместе с фоном."""
from __future__ import annotations

import re
from dataclasses import dataclass

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage as ndi

from . import ground
from .imaging import CANVAS

SLOPE = 264 / 434                       # наклон линий пола эталонной комнаты
FLOOR_CENTER = (540, 1178)
SIDE = CANVAS[0]
TOP = (CANVAS[1] - SIDE) // 2
WALL_CENTER = {"left": (322, 830), "right": (870, 830)}
MIN_W, MAX_W = 20, 700

# (что искать в описании, ширина в комнате px, категория). Порядок важен: «журнальный столик» раньше «стол».
SIZES = (
    (r"диван|софа|sofa|couch", 430, "sofa"), (r"кроват|матрас|bed\b", 450, "bed"), (r"столик|тумб|coffee table|nightstand", 230, "small_table"),
    (r"стол|desk|table", 340, "table"), (r"кресл|armchair", 240, "armchair"), (r"стул|табурет|пуф|chair|stool", 170, "chair"),
    (r"шкаф|стеллаж|полк|wardrobe|shelf", 270, "storage"), (r"кухн|холодильник|kitchen|fridge", 330, "kitchen"),
    (r"ферм|майнер|сервер|miner|server", 270, "miner"), (r"ламп|торшер|светильник|lamp", 120, "lamp"),
    (r"растен|цвет(ок|ы)|кактус|пальм|фикус|plant", 150, "plant"), (r"ков[её]?р|rug|carpet", 460, "rug"))
_GREEN = r"зел[её]н|салатов|растен|цвет(ок|ы)|кактус|пальм|фикус|трав|лист|green|plant|leaf|cactus|lime"
_PINK = r"розов|пурпур|фиолет|сирен|маджент|неон|pink|purple|magenta|violet|neon"

PROMPT = """\
The attached image is a flat {key} chroma-key canvas with faint floor guide lines of an isometric room.
Draw EXACTLY ONE object: {t}.
Isometric 3/4 view from above, standing on the guide diamond, its edges parallel to the guide lines, centered, whole object visible,
filling about two thirds of the canvas, with empty margins on every side. Stylized semi-realistic 3D game asset, clean silhouette,
soft light from the upper left, high detail. Everything around and behind the object stays a perfectly flat solid {key} background.
No room, no walls, no floor, no other objects, no shadow on the background, no glow spilling onto the background,
no {word} color, tint or reflected {word} light on the object itself (neutral white studio light), {txt}, no logo, no people, no watermark."""

WALL_PROMPT = PROMPT.replace("standing on the guide diamond, its edges parallel to the guide lines", "mounted on the left wall marked by the guide lines, its edges parallel to them")

FLAT_PROMPT = """\
The attached image is a flat {key} chroma-key canvas. Draw EXACTLY ONE object on it: {t}.
Strictly straight-on front view, flat like a sticker, no perspective, no tilt, centered, whole object visible, filling about two thirds
of the canvas with empty margins on every side. Stylized semi-realistic 3D game asset, clean silhouette, high detail.
Everything around the object and in its gaps stays a perfectly flat solid {key} background: no wall, no shadow, no glow spilling onto it.
No {word} color, tint or reflected {word} light on the object itself (neutral white studio light), {txt}, no logo, no people, no watermark."""

VARIANT = """\
The attached image is one game object on a flat {key} chroma-key background. Redesign it into: {t}.
It replaces the original in the game, so keep EXACTLY the same position on the canvas, scale, footprint, isometric angle and facing direction.
Stylized semi-realistic 3D game asset, clean silhouette, high detail. EXACTLY ONE object.
The background stays a perfectly flat solid {key} color, no floor, no shadow, no glow spilling onto it, no {word} color, tint or reflected {word} light on the object itself (neutral white studio light),
{txt}, no logo, no people, no watermark."""

BLOCK = """\
The attached image is a grey 3D blockout of ONE piece of furniture on a flat {key} chroma-key background. Turn it into a finished game asset: {t}.
{note}
Keep the geometry of the blockout EXACTLY: the same position, size, outline, orthographic isometric projection, parallel edges and the exact points
where the legs or the bottom touch the ground. Parallel edges stay parallel, no perspective convergence. Replace grey with real materials.
Stylized semi-realistic 3D game asset, clean silhouette, soft light from the upper left, high detail. EXACTLY ONE object.
The background stays a perfectly flat solid {key} color, also between the legs and under the object: no floor, no shadow, no glow spilling onto it,
no {word} color, tint or reflected {word} light on the object itself (neutral white studio light), {txt}, no logo, no people, no watermark."""

REFINE = """\
The attached image is one game object on a flat {key} chroma-key background. Produce its final high-quality version: sharper detail,
cleaner materials, consistent light. Keep the SAME object, shape, colors, size, position and angle.
Keep any lettering exactly as it is, add none. Neutral white light, no tint from the background. The background stays a perfectly flat solid {key} color, no shadow."""


class ItemRejected(Exception):
    pass


def size_for(text: str) -> tuple[int, str]:
    t = text.lower()
    return next(((w, cat) for rx, w, cat in SIZES if re.search(rx, t)), (260, "other"))


def key_for(text: str) -> str:
    """Фон не должен совпадать с цветом вещи: зелёному нужен пурпурный фон, остальному — зелёный."""
    t = text.lower()
    return "magenta" if re.search(_GREEN, t) and not re.search(_PINK, t) else "green"


COLORS = {"green": ((0, 255, 0), (0, 215, 0), "pure green (#00FF00)"), "magenta": ((255, 0, 255), (215, 0, 215), "pure magenta (#FF00FF)")}


def prompt(text: str, key: str, nonce: int, template: str = PROMPT, lettering: str = "") -> str:
    txt = f'the only lettering on it is "{lettering}", spelled exactly' if lettering else "no text"
    return template.format(key=COLORS[key][2], word=key, t=text, txt=txt) + f"\n\nVariation token: {nonce}"


def refine_prompt(key: str, nonce: int) -> str:
    return REFINE.format(key=COLORS[key][2]) + f"\n\nVariation token: {nonce}"


def guide(key: str) -> Image.Image:
    bg, line, _ = COLORS[key]
    img = Image.new("RGB", CANVAS, bg); d = ImageDraw.Draw(img)
    cx, cy, half = CANVAS[0] // 2, TOP + 700, 420

    def pt(u, v):                       # u, v — координаты по полу вдоль двух стен, -1..1
        return cx + (u - v) * half / 2, cy + (u + v) * half / 2 * SLOPE
    for i in (-1, -.5, 0, .5, 1):
        d.line([pt(i, -1), pt(i, 1)], fill=line, width=4)
        d.line([pt(-1, i), pt(1, i)], fill=line, width=4)
    return img


def wall_guide(key: str) -> Image.Image:
    """То же для левой стены: вертикали и линии с её наклоном."""
    bg, line, _ = COLORS[key]
    img = Image.new("RGB", CANVAS, bg); d = ImageDraw.Draw(img)
    x0, x1, h = 200, 880, 500
    base = CANVAS[1] // 2 + h // 2 + (x1 - x0) * SLOPE / 2
    for i in range(5):
        x = x0 + (x1 - x0) * i / 4; y = base - (x - x0) * SLOPE
        d.line([(x, y), (x, y - h)], fill=line, width=4)
        d.line([(x0, base - h * i / 4), (x1, base - h * i / 4 - (x1 - x0) * SLOPE)], fill=line, width=4)
    return img


def key_scale(item: Image.Image) -> float:
    return min(SIDE * 0.7 / item.width, SIDE * 0.7 / item.height)


def on_key(item: Image.Image, key: str) -> Image.Image:
    """Готовая вещь обратно на ключевой фон (для финала)."""
    k = key_scale(item)
    im = item.resize((round(item.width * k), round(item.height * k)), Image.LANCZOS)
    out = Image.new("RGB", CANVAS, COLORS[key][0])
    out.paste(im, ((CANVAS[0] - im.width) // 2, (CANVAS[1] - im.height) // 2), im)
    return out


def cut_out(gen: Image.Image, key: str) -> Image.Image:
    """Ключевой фон -> прозрачность, обрезка по вещи. ItemRejected, если фон не вышел или вещь не одна/не целиком."""
    a = np.asarray(gen.convert("RGB").crop((0, TOP, SIDE, TOP + SIDE)), np.float32)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    k = (g - np.maximum(r, b)) if key == "green" else (np.minimum(r, b) - g)
    edge = np.concatenate([k[:12].ravel(), k[-12:].ravel(), k[:, :12].ravel(), k[:, -12:].ravel()])
    if (edge > 110).mean() < 0.97:
        raise ItemRejected("фон не получился однотонным или вещь вышла за край")
    alpha = 1 - np.clip((k - 45) / 75, 0, 1)
    # тень и затемнённая разметка: цвет тёмный, но почти чисто фоновый — судим по доле, а не по яркости
    top = g if key == "green" else np.minimum(r, b)
    alpha = np.where(top > 24, np.minimum(alpha, 1 - np.clip((k / np.maximum(top, 1) - 0.5) / 0.2, 0, 1)), alpha)
    lab, n = ndi.label(alpha > 0.5)
    if not n:
        raise ItemRejected("вещь не нарисована")
    sizes = np.bincount(lab.ravel())[1:]
    if sizes.max() < 0.01 * k.size:
        raise ItemRejected("вещь слишком маленькая")
    if sizes.max() < 0.8 * sizes.sum():
        raise ItemRejected("нарисовано несколько вещей")
    keep = ndi.binary_dilation(np.isin(lab, np.where(sizes >= 0.002 * sizes.max())[0] + 1), iterations=3)      # мелкий мусор убираем
    alpha *= keep
    # убрать отсвет фона на краях вещи
    near = ndi.binary_dilation(alpha < 0.98, iterations=4)
    if key == "green":
        a[..., 1] = np.where(near, np.minimum(g, np.maximum(r, b)), g)
    else:
        spill = np.where(near, np.clip(k, 0, None), 0); a[..., 0] = r - spill; a[..., 2] = b - spill
    a[alpha <= 0] = 0
    out = Image.fromarray(np.dstack([np.clip(a, 0, 255), alpha * 255 + 0.5]).astype(np.uint8), "RGBA")
    ys, xs = np.where(alpha > 0.03)
    return out.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))


def same_shape(a: Image.Image, b: Image.Image) -> bool:
    if abs(a.width / a.height - b.width / b.height) > 0.08 * a.width / a.height:
        return False
    x, y = (np.asarray(i.getchannel("A").resize((256, 256))) > 127 for i in (a, b))
    return (x & y).sum() / max((x | y).sum(), 1) > 0.88


def on_wall(item: Image.Image, width: int, side: str) -> Image.Image:
    """Плоская вещь -> на стену: сжатие по горизонтали и сдвиг по наклону стены. Геометрия точная, надписи не искажаются генератором."""
    h = max(1, round(item.height * width / item.width / 0.866))
    im = item.resize((width, h), Image.LANCZOS)
    drop = round(width * SLOPE)
    data = (1, 0, 0, SLOPE, 1, -drop) if side == "left" else (1, 0, 0, -SLOPE, 1, 0)
    return im.transform((width, h + drop), Image.AFFINE, data, resample=Image.BICUBIC)


def hang(room: Image.Image, item: Image.Image) -> Image.Image:
    out = room.convert("RGB"); cx, cy = WALL_CENTER["left"]
    out.paste(item, (cx - item.width // 2, cy - item.height // 2), item)
    return out


def place(room: Image.Image, item: Image.Image, width: int, at=FLOOR_CENTER, category: str = "other") -> Image.Image:
    """Примерка: вещь стоит серединой основания в точке at, тень лежит на полу."""
    return ground.put(room, item, width, at, category)


@dataclass
class Item:
    id: str
    text: str
    width: int
    image: Image.Image
    final: bool
    attempts: int
    meta: dict
