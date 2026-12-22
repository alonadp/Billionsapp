"""План коллекции: мебель, вещи на стол, декор стен и виды из окна. Каждая строка — один будущий слой (NFT)."""
from __future__ import annotations

from dataclasses import dataclass

COMMON, RARE, LEGENDARY = "common", "rare", "legendary"
RARITY_RU = {COMMON: "обычная", RARE: "редкая", LEGENDARY: "легендарная"}


@dataclass(frozen=True)
class Entry:
    slug: str
    name: str
    slot: str               # floor | table | wall | window
    rarity: str
    prompt: str
    width: int = 0          # ширина в комнате, px
    key: str = "green"      # цвет фона при рисовании: не должен совпадать с цветом вещи
    base: str = ""          # из какой обычной вещи делается вариант
    flat: bool = False      # плоский декор: рисуется прямо, наклон стены накладывается расчётом
    text: str = ""          # единственная разрешённая надпись


def _family(slug, width, *variants, key="green"):
    out = []
    for rarity, (name, prompt) in zip((COMMON, RARE, LEGENDARY), variants):
        s = f"{slug}_{rarity}"
        out.append(Entry(s, name, "floor", rarity, prompt, width, key, "" if rarity == COMMON else f"{slug}_{COMMON}"))
    return out


FLOOR = [
    *_family("bed", 450, ("Деревянная кровать", "a simple single wooden bed with a beige blanket and two white pillows"),
             ("Фиолетовая кровать", "a single wooden bed with a deep purple velvet blanket and lilac pillows"),
             ("Неоновая кровать", "a futuristic black single bed with a dark quilted blanket and glowing cyan light strips along the frame")),
    *_family("desk", 340, ("Стол с ПК", "a simple wooden computer desk with one old monitor, a keyboard, a mouse and a small PC tower"),
             ("Неоновый стол с ПК", "a black gaming desk with two monitors, a keyboard and a PC tower, violet and cyan light strips along the edges"),
             ("Золотой стол с ПК", "a luxurious dark glass desk with golden legs, three curved monitors with abstract charts and a premium PC with golden lights")),
    *_family("miner", 270, ("Майнинг-ферма", "an open metal frame crypto mining rig with two graphics cards, fans and cables"),
             ("Неоновая ферма", "a tall crypto mining rack with six graphics cards, violet and cyan glowing fans"),
             ("Золотой сервер", "a premium golden server cabinet with a glass door and warm glowing server blades")),
    *_family("chair", 210, ("Офисное кресло", "a worn grey office chair on five wheels"),
             ("Геймерское кресло", "a black and violet gaming chair with thin neon light piping, on five wheels"),
             ("Кресло-трон", "a black leather executive armchair throne with ornate golden frame details")),
    *_family("sofa", 430, ("Старый диван", "a slightly worn beige fabric two-seat sofa"), ("Бархатный диван", "a purple velvet two-seat sofa with tufted back"),
             ("Диван люкс", "a white leather two-seat sofa with golden legs and golden trim")),
    *_family("coffee_table", 230, ("Деревянный столик", "a small low wooden coffee table, empty top"),
             ("Стеклянный столик", "a small low glass coffee table with violet light glowing inside the glass, empty top"),
             ("Мраморный столик", "a small low black marble coffee table with golden veins and golden legs, empty top")),
    *_family("shelf", 230, ("Стеллаж из ящиков", "an open shelf rack made of wooden crates with a few small boxes"),
             ("Лофт-стеллаж", "an open shelf rack of black metal and dark wood with a few books and gadgets"),
             ("Парящие полки", "a futuristic shelf rack with levitating glass shelves, golden supports and soft light")),
    *_family("stand", 140, ("Коробка", "one closed cardboard moving box"), ("Деревянная тумба", "a small wooden nightstand with two drawers"),
             ("Сейф с золотом", "a small open steel safe filled with golden bars")),
    *_family("rug", 460, ("Плетёный ковёр", "a flat round woven beige rug lying on the floor"), ("Геометрический ковёр", "a flat round rug with a violet and navy geometric pattern lying on the floor"),
             ("Неоновый ковёр", "a flat round black rug with a glowing cyan and violet circuit board pattern lying on the floor")),
    *_family("lamp", 120, ("Торшер", "a simple floor lamp with a beige fabric shade, switched on"), ("Лава-лампа", "a tall floor-standing violet lava lamp with floating blobs"),
             ("Лампа-луна", "a glowing realistic moon sphere lamp levitating above a thin golden floor stand")),
    *_family("plant", 170, ("Фикус", "a leafy ficus plant in a terracotta pot"), ("Монстера", "a large monstera plant in a white ceramic pot"),
             ("Светящийся бонсай", "a magical bonsai tree with softly glowing turquoise leaves in a black pot with golden trim"), key="magenta"),
    *_family("speaker", 110, ("Колонка", "a tall black floor-standing speaker"), ("Неоновая колонка", "a tall black floor-standing speaker with glowing violet rings around the drivers"),
             ("Золотая колонка", "a tall polished golden floor-standing speaker")),
    *_family("arcade", 190, ("Старый автомат", "a retro wooden arcade cabinet with a glowing blue screen"), ("Неоновый автомат", "a black arcade cabinet with violet and cyan neon edges and a glowing screen"),
             ("Золотой автомат", "a golden arcade cabinet with ornate trim and a glowing screen")),
]


def _t(slug, name, width, prompt):
    return Entry(slug, name, "table", COMMON, prompt, width)


TABLE = [
    _t("pc_tower", "Системный блок", 80, "a compact black PC tower with a glass side panel and glowing colorful fans"),
    _t("keyboard", "Клавиатура и мышь", 120, "a black mechanical keyboard with colorful backlight and a computer mouse next to it, together as one set"),
    _t("router", "Роутер", 55, "a black wifi router with three antennas"),
    _t("kettle", "Чайник", 50, "a stainless steel electric kettle"),
    _t("mug", "Кружка кофе", 34, "a white mug of hot coffee"),
    _t("noodles", "Стопка лапши", 42, "a stack of two instant noodle paper cups with plain red labels"),
    _t("books", "Стопка книг", 70, "a stack of four thick old books with blank covers"),
    _t("backpack", "Рюкзак", 90, "a brown canvas backpack standing upright"),
]


def _w(slug, name, rarity, width, prompt, **kw):
    return Entry(slug, name, "wall", rarity, prompt, width, flat=kw.pop("flat", True), **kw)


WALL = [
    _w("neon_bitcoin", "Неоновый биткоин", LEGENDARY, 130, "a round golden orange neon tube sign shaped as a bitcoin coin symbol"),
    _w("neon_cat", "Неоновый кот", RARE, 130, "a violet pink neon tube sign of a cute cat face"),
    _w("hex_panels", "Шестиугольные панели", RARE, 190, "a tightly connected cluster of six glowing violet hexagon light panels touching each other"),
    _w("garland", "Гирлянда", COMMON, 300, "one hanging string of tiny warm light bulbs on a dark cord, drooping in a gentle curve"),
    _w("ivy", "Плющ", COMMON, 170, "one dense hanging bunch of ivy vines with green leaves", key="magenta"),
    _w("poster", "Постер From $0 to Billions", COMMON, 120, "an old beige paper poster with bold black block lettering", text="FROM $0 TO BILLIONS"),
    _w("whiteboard", "Доска со схемами", COMMON, 180, "a whiteboard with a thin metal frame, covered with hand-drawn arrows, boxes and chart sketches without any letters"),
    _w("wall_shelf", "Полка", COMMON, 200, "one wooden wall shelf with a few books and a small jar on it", flat=False),
]


def _v(slug, name, rarity, prompt):
    return Entry(slug, name, "window", rarity, prompt)


WINDOWS = [
    _v("neon_city", "Неоновый город", COMMON, "a night cyberpunk city street with blue and violet neon lights"),
    _v("city_sunset", "Закат над городом", COMMON, "a city skyline at orange and pink sunset"),
    _v("rain_lights", "Дождь и огни", COMMON, "a rainy night city with blurred warm lights and raindrops on the glass"),
    _v("misty_morning", "Туманное утро", COMMON, "quiet rooftops in a pale foggy morning"),
    _v("rain_tokyo", "Дождливый Токио", RARE, "a narrow rainy Tokyo alley at night with lanterns and wet reflections"),
    _v("snow_forest", "Заснеженный лес", RARE, "a snowy pine forest in blue dusk with falling snow"),
    _v("ocean_dawn", "Океан на рассвете", RARE, "a calm ocean at dawn with a pink and golden sky"),
    _v("starry_mountains", "Горы под звёздами", RARE, "snowy mountains under a bright starry sky"),
    _v("space_earth", "Космос и Земля", LEGENDARY, "outer space with the planet Earth and stars seen from orbit"),
    _v("aurora", "Северное сияние", LEGENDARY, "green and violet northern lights above a snowy landscape"),
    _v("underwater", "Подводный мир", LEGENDARY, "a deep blue underwater world with coral reef and light rays"),
    _v("future_city", "Город будущего", LEGENDARY, "a bright futuristic city with flying cars between glass towers"),
]

ALL = (*FLOOR, *TABLE, *WALL, *WINDOWS)
BY_SLUG = {e.slug: e for e in ALL}

# партии для команды /pack
PACKS = {
    "base": ("Обычная мебель", [e for e in FLOOR if e.rarity == COMMON]),
    "rare": ("Редкая мебель", [e for e in FLOOR if e.rarity == RARE]),
    "legendary": ("Легендарная мебель", [e for e in FLOOR if e.rarity == LEGENDARY]),
    "table": ("Вещи на стол", TABLE),
    "wall": ("Декор на стену", WALL),
    "windows": ("Виды из окна", WINDOWS),
}
