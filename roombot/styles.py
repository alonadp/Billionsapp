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
Do NOT remove or move anything. Keep the window and the view behind the glass exactly as they are.
The floor must stay completely EMPTY: no furniture, no props, no people, no pets. No text, no logos, no UI, no watermark.
Wall decor is allowed ONLY if it is requested below, attached flat to the wall. Do not zoom, crop, rotate or re-frame."""

CHANGE = "CHANGE ONLY these surface properties (materials, colors, wear, lighting mood, requested wall decor):\n{style}"
FOOT = "Output the full frame, same aspect ratio. Consistent soft stylized semi-realistic 3D render look, soft ambient occlusion."


@dataclass(frozen=True)
class Style:
    id: str
    title: str
    prompt: str


PRESETS: tuple[Style, ...] = (
    Style("grunge", "Облупленная штукатурка", "walls: peeling beige plaster with cracks; floor: worn walnut parquet; mood: warm dim evening light, faint violet neon glow from the window."),
    Style("clean_loft", "Светлый лофт", "walls: smooth off-white painted plaster with a subtle grey baseboard; floor: pale oak planks; mood: soft cool daylight."),
    Style("brick", "Кирпич и бетон", "walls: exposed red-brown brick on the left wall and raw concrete on the right wall; floor: dark polished concrete; mood: moody warm tungsten light."),
    Style("neon_dark", "Тёмный неон", "walls: dark charcoal matte panels with thin magenta and cyan LED trim along the edges; floor: black glossy tiles with soft reflections."),
    Style("wallpaper", "Винтажные обои", "walls: muted green vintage striped wallpaper with slight stains; floor: dark herringbone parquet; mood: cozy warm lamp light."),
    Style("scandi", "Скандинавский", "walls: soft sage-green painted walls; floor: light birch planks; mood: bright airy morning light."),
    Style("concrete", "Брутализм", "walls: board-formed grey concrete with tie holes; floor: smooth micro-cement; mood: cold grey overcast light."),
    Style("pastel", "Пастель", "walls: dusty pink painted walls with soft shading; floor: whitewashed wood; mood: gentle warm pastel light."),
    Style("midnight", "Полночь", "walls: deep navy blue painted walls with subtle texture; floor: dark ebony wood; mood: moonlit, cool blue with a warm window glow."),
    Style("terracotta", "Терракота", "walls: warm terracotta lime plaster; floor: handmade terracotta tiles; mood: golden hour sun beams through the window."),
    Style("industrial", "Индустриал", "walls: grey-green metal wall panels with rivets and worn paint; floor: steel diamond-plate; mood: cold fluorescent light with orange accents."),
    Style("wood_cabin", "Деревянный дом", "walls: horizontal dark pine log planks; floor: wide rustic boards; mood: firelit warm amber glow."),
)

# Коллекция для игры. Номер 1 — сам эталон: его генерировать не нужно.
BASE_STYLE = Style("base", "Базовый (старый)", "")
COLLECTION: tuple[Style, ...] = (
    Style("modern", "Современный", "walls: smooth matte light greige paint, slightly lilac in the shadows, one soft warm glow on the left wall; thin clean white baseboard; "
          "floor: light natural oak planks with a soft satin sheen; mood: calm warm evening light. No wall decor."),
    Style("cyberpunk", "Киберпанк", "walls: dark purple-blue concrete panels with fine seams; floor: dark violet wooden planks with a strong magenta glow reflection in the center; "
          "wall decor: one thin angular magenta neon tube line that starts at the top of the back corner, runs along the top edge of the left wall and zigzags down to its lower left; mood: deep violet neon night."),
    Style("loft", "Лофт", "left wall: exposed red-brown brick; right wall: worn raw grey concrete; floor: warm brown oak planks; "
          "wall decor: thin black metal electrical conduits on the left wall and one bare glowing Edison bulb in the middle of the left wall casting a warm light circle; mood: warm industrial evening."),
    Style("cozy", "Уютный", "left wall: vertical warm beige wooden slats; right wall: smooth warm beige paint; floor: honey oak planks; "
          "wall decor: green ivy hanging from the top left corner and the top back corner of the left wall, and two swags of tiny warm string lights between them; mood: cozy warm golden light."),
    Style("minimal", "Минимализм", "walls: smooth light grey architectural concrete panels with small round tie holes and thin seams; floor: large matte grey porcelain tiles; "
          "wall decor: one hidden warm white LED strip along the top edge of the left wall washing light down; mood: clean, quiet, neutral."),
    Style("gamer", "Геймерский", "walls: dark charcoal-violet matte panels with a faint hexagon relief; floor: dark graphite wooden planks with soft violet reflections; "
          "wall decor: a cluster of six glowing violet hexagon light panels on the left wall and one thin violet LED strip along the bottom of the left wall; mood: violet gaming room at night."),
    Style("nature", "Природный", "left wall: dark olive green wallpaper with large soft tropical leaf pattern; right wall: plain dark olive green paint; "
          "floor: honey oak herringbone parquet; mood: soft warm light, calm botanical feeling. No plants, no lamps."),
    Style("premium", "Премиум", "walls: polished black marble with thin golden veins; floor: polished black marble with golden veins and soft reflections; "
          "wall decor: five thin vertical warm gold LED lines at the left edge of the left wall and one thin gold LED strip along the bottom of both walls; mood: luxurious dark interior with gold light."),
)
BY_ID = {s.id: s for s in PRESETS + COLLECTION}

_WALL = ["peeling beige plaster", "smooth matte white paint", "dark teal paint", "mustard yellow paint", "grey venetian plaster", "faded blue wallpaper", "raw plywood panels", "black matte paint"]
_FLOOR = ["walnut parquet", "pale oak planks", "dark ebony boards", "grey vinyl tiles", "terracotta tiles", "polished concrete", "checkerboard black-and-white tiles"]
_LIGHT = ["warm tungsten evening light", "cool blue night light", "soft overcast daylight", "golden hour sunlight", "purple neon glow", "green-tinted fluorescent light"]


def random_style(seed: int | None = None) -> Style:
    r = random.Random(seed)
    sid = f"rnd{r.randrange(10**6):06d}"
    return Style(sid, "Случайный микс",
                 f"walls: {r.choice(_WALL)}; floor: {r.choice(_FLOOR)}; mood: {r.choice(_LIGHT)}.")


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
