"""Варианты дизайна комнаты и шаблон промпта.

Меняется ТОЛЬКО то, что перечислено в стиле. Геометрия жёстко зафиксирована блоком LOCK.
"""
from __future__ import annotations

import random
from dataclasses import dataclass

LOCK = """\
The attached image is the EXACT geometry reference of an empty isometric game room (9:16 canvas).
Re-skin it. Keep PIXEL-IDENTICAL: the camera angle, the canvas size and framing, the room silhouette and outer outline,
the thickness and height of both walls, the floor diamond and its corners, the base slab, the baseboards, the window
(same position, size and frame shape) and the radiator position, and the flat dark-blue background outside the room.
Do NOT add, remove or move any object. The room must stay completely EMPTY: no furniture, no props, no people, no pets,
no plants, no posters, no text, no logos, no UI, no watermark. No new light sources that change the shape. Do not zoom,
crop, rotate or re-frame. Only surfaces may change."""

CHANGE = "CHANGE ONLY these surface properties (materials, colors, wear, lighting mood, view through the window):\n{style}"
FOOT = "Output the full frame, same aspect ratio. Consistent soft stylized semi-realistic 3D render look, soft ambient occlusion."


@dataclass(frozen=True)
class Style:
    id: str
    title: str
    prompt: str


PRESETS: tuple[Style, ...] = (
    Style("grunge", "Облупленная штукатурка", "walls: peeling beige plaster with cracks; floor: worn walnut parquet; mood: warm dim evening light, faint violet neon glow from the window."),
    Style("clean_loft", "Светлый лофт", "walls: smooth off-white painted plaster with a subtle grey baseboard; floor: pale oak planks; mood: soft cool daylight; window view: calm city skyline at dusk."),
    Style("brick", "Кирпич и бетон", "walls: exposed red-brown brick on the left wall and raw concrete on the right wall; floor: dark polished concrete; mood: moody warm tungsten light."),
    Style("neon_dark", "Тёмный неон", "walls: dark charcoal matte panels with thin magenta and cyan LED trim along the edges; floor: black glossy tiles with soft reflections; window view: rainy cyberpunk city at night."),
    Style("wallpaper", "Винтажные обои", "walls: muted green vintage striped wallpaper with slight stains; floor: dark herringbone parquet; mood: cozy warm lamp light."),
    Style("scandi", "Скандинавский", "walls: soft sage-green painted walls; floor: light birch planks; mood: bright airy morning light; window view: snowy rooftops."),
    Style("concrete", "Брутализм", "walls: board-formed grey concrete with tie holes; floor: smooth micro-cement; mood: cold grey overcast light; window view: foggy grey city."),
    Style("pastel", "Пастель", "walls: dusty pink painted walls with soft shading; floor: whitewashed wood; mood: gentle warm pastel light; window view: pastel sunset sky."),
    Style("midnight", "Полночь", "walls: deep navy blue painted walls with subtle texture; floor: dark ebony wood; mood: moonlit, cool blue with a warm window glow."),
    Style("terracotta", "Терракота", "walls: warm terracotta lime plaster; floor: handmade terracotta tiles; mood: golden hour sun beams through the window."),
    Style("industrial", "Индустриал", "walls: grey-green metal wall panels with rivets and worn paint; floor: steel diamond-plate; mood: cold fluorescent light with orange accents."),
    Style("wood_cabin", "Деревянный дом", "walls: horizontal dark pine log planks; floor: wide rustic boards; mood: firelit warm amber glow; window view: pine forest at dusk."),
)
BY_ID = {s.id: s for s in PRESETS}

_WALL = ["peeling beige plaster", "smooth matte white paint", "dark teal paint", "mustard yellow paint", "grey venetian plaster", "faded blue wallpaper", "raw plywood panels", "black matte paint"]
_FLOOR = ["walnut parquet", "pale oak planks", "dark ebony boards", "grey vinyl tiles", "terracotta tiles", "polished concrete", "checkerboard black-and-white tiles"]
_LIGHT = ["warm tungsten evening light", "cool blue night light", "soft overcast daylight", "golden hour sunlight", "purple neon glow", "green-tinted fluorescent light"]
_VIEW = ["rainy neon city", "quiet suburban street at dusk", "snowy rooftops", "starry night sky", "foggy harbor", "sunset over a city skyline"]


def random_style(seed: int | None = None) -> Style:
    r = random.Random(seed)
    sid = f"rnd{r.randrange(10**6):06d}"
    return Style(sid, "Случайный микс",
                 f"walls: {r.choice(_WALL)}; floor: {r.choice(_FLOOR)}; mood: {r.choice(_LIGHT)}; window view: {r.choice(_VIEW)}.")


def resolve(name: str | None, seed: int | None = None) -> Style:
    if not name or name == "random":
        return random_style(seed)
    if name not in BY_ID:
        raise KeyError(name)
    return BY_ID[name]


def build_prompt(style: Style, nonce: int = 0) -> str:
    return "\n\n".join([LOCK, CHANGE.format(style=style.prompt), FOOT, f"Variation token: {nonce}"])


# --- правки поверх готовой комнаты: вид из окна, декор, мебель по одной штуке, доводка в финал ---
LOCK_EDIT = """\
The attached image is an isometric game room (9:16 canvas) and the EXACT reference.
Keep PIXEL-IDENTICAL everything not named below: camera angle, canvas size and framing, room silhouette and outline,
wall thickness, floor diamond, base slab, the flat background outside the room, and ALL existing objects, their
positions, sizes and colors. Do not zoom, crop, rotate or re-frame. No text, logos, UI, people or watermark."""

EDIT_KINDS = {
    "window": ("Вид из окна", "Change ONLY what is visible through the window glass (keep the frame, its position and size): {t}."),
    "decor": ("Декор", "Add small decorations only (do not move or change anything existing; keep the floor mostly free): {t}."),
    "furniture": ("Мебель", "Add EXACTLY ONE piece of furniture, standing on the floor fully inside the room, in correct isometric "
                  "perspective and scale, not blocking the window, soft contact shadow, same render style as the room: {t}."),
    "refine": ("Финал", "Produce the final high-quality version of this exact image: sharper detail, cleaner textures, consistent lighting and soft "
               "shadows. Change NOTHING in composition, shapes, colors or positions of anything. {t}"),
}


def build_edit_prompt(kind: str, text: str, nonce: int = 0) -> str:
    if kind not in EDIT_KINDS:
        raise KeyError(kind)
    return "\n\n".join([LOCK_EDIT, EDIT_KINDS[kind][1].format(t=text.strip()), FOOT, f"Variation token: {nonce}"])
