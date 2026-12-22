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
    cat: str = ""           # семейство, если его не видно из slug


def _family(slug, width, *variants, key="green", own_shape=False):
    out = []
    for rarity, (name, prompt) in zip((COMMON, RARE, LEGENDARY), variants):
        s = f"{slug}_{rarity}"
        out.append(Entry(s, name, "floor", rarity, prompt, width, key, "" if rarity == COMMON or own_shape else f"{slug}_{COMMON}"))
    return out


FLOOR = [
    *_family("bed", 338, ("Деревянная кровать", "a simple single wooden bed with a beige blanket and two white pillows"),
             ("Неоновая кровать", "a futuristic matte black single bed with a dark violet quilted blanket, black pillows and glowing violet and cyan light strips along the frame"),
             ("Золотая кровать", "a luxurious black bed with a tufted black velvet headboard in a polished golden frame, black satin blanket with golden trim, black and gold pillows")),
    *_family("desk", 296, ("Стол с ПК", "a simple brown wooden computer desk with four legs, on it one old dark grey plastic CRT monitor with a brightly glowing light cyan screen that is switched on and a few yellow sticky notes on its frame, a black keyboard with soft colorful backlight, a mouse and a black PC tower with colorful glowing fans"),
             ("Неоновый стол с ПК", "a black gaming desk with two modern flat monitors showing glowing violet code, a black backlit keyboard, a mouse and a black PC tower with violet fans, violet and cyan light strips along the desk edges"),
             ("Золотой стол с ПК", "a luxurious dark glass desk with golden legs, three curved monitors with abstract charts and a premium PC with golden lights")),
    *_family("miner", 136, ("Майнинг-ферма", "a compact cube-shaped open metal frame crypto mining rig, as tall as it is wide, with two graphics cards on top, black fans and cables, grey metal"),
             ("Неоновая ферма", "a tall crypto mining rack with six graphics cards, violet and cyan glowing fans"),
             ("Золотой сервер", "a premium golden server cabinet with a glass door and warm glowing server blades")),
    *_family("chair", 134, ("Офисное кресло", "a worn grey office chair on five wheels"),
             ("Геймерское кресло", "a black and violet gaming chair with thin neon light piping, on five wheels"),
             ("Кресло-трон", "a black leather executive armchair throne with ornate golden frame details")),
    *_family("sofa", 335, ("Старый диван", "a slightly worn beige fabric two-seat sofa"), ("Бархатный диван", "a purple velvet two-seat sofa with tufted back"),
             ("Диван люкс", "a white leather two-seat sofa with golden legs and golden trim")),
    *_family("coffee_table", 179, ("Деревянный столик", "a small low wooden coffee table, empty top"),
             ("Неоновый столик", "a small low coffee table with a fully opaque milky frosted violet glowing top, polished silver chrome legs, empty top, nothing transparent"),
             ("Мраморный столик", "a small low black marble coffee table with golden veins and golden legs, empty top")),
    *_family("shelf", 218, ("Стеллаж из ящиков", "an open shelf rack made of wooden crates with a few small boxes"),
             ("Неоновый стеллаж", "an open shelf rack of matte black metal with solid black shelves, glowing violet and cyan light strips along every shelf edge, a few black boxes and gadgets with violet lights, no wood"),
             ("Золотой стеллаж", "a futuristic open shelf rack with fully opaque glossy white shelves, golden supports, warm light strips under each shelf, a few golden trophies, nothing transparent")),
    *_family("stand", 101, ("Коробка", "one closed cardboard moving box with a wide strip of brown packing tape across the top and down the front"), ("Неоновая тумба", "a matte black futuristic nightstand with two drawers and thin glowing violet light strips along the drawer edges"),
             ("Сейф с золотом", "a heavy dark steel safe, its closed thick door with a golden wheel handle and golden hinges on the lower right face, a few gold bars lying on top")),
    *_family("rug", 377, ("Плетёный ковёр", "a flat round woven beige rug lying on the floor"), ("Неоновый ковёр", "a flat round black rug with a glowing cyan and violet circuit board pattern lying on the floor"),
             ("Золотой ковёр", "a flat round black velvet rug with an elegant golden art deco ornament and a golden border lying on the floor")),
    *_family("lamp", 63, ("Торшер", "a very tall floor-standing lamp as high as a person: a long thin black metal pole, a round base and a small beige fabric shade on top, switched on"), ("Лава-лампа", "a tall floor-standing lava lamp: violet liquid with glowing hot pink blobs, matte black metal stand"),
             ("Лампа-луна", "a glowing realistic moon sphere lamp levitating above a thin golden floor stand")),
    *_family("plant", 110, ("Фикус", "a leafy ficus plant in a terracotta pot"), ("Монстера", "a large monstera plant with big deeply split leaves with holes, in a white ceramic pot"),
             ("Светящийся бонсай", "a magical bonsai tree with a thick twisted brown trunk and cloud-shaped crowns of tiny softly glowing turquoise leaves, in a wide low black pot with golden trim"), key="magenta", own_shape=True),
    *_family("speaker", 82, ("Колонка", "a tall black floor-standing speaker"), ("Неоновая колонка", "a tall black floor-standing speaker with glowing violet rings around the drivers"),
             ("Золотая колонка", "a tall polished golden floor-standing speaker")),
    *_family("arcade", 152, ("Старый автомат", "a retro wooden arcade cabinet with a glowing blue screen"), ("Неоновый автомат", "a black arcade cabinet with violet and cyan neon edges and a glowing screen"),
             ("Золотой автомат", "a golden arcade cabinet with ornate trim and a glowing screen")),
    Entry("bed_purple", "Фиолетовая кровать", "floor", RARE, "a single wooden bed with a deep purple velvet blanket and lilac pillows", 338, cat="bed"),
    Entry("shelf_loft", "Лофт-стеллаж", "floor", RARE, "an open shelf rack of black metal and dark wood with a few books and gadgets", 218, cat="shelf"),
    Entry("stand_wood", "Деревянная тумба", "floor", COMMON, "a small wooden nightstand with two drawers", 112, cat="stand"),
    Entry("rug_geo", "Геометрический ковёр", "floor", RARE, "a flat round rug with a violet and navy geometric pattern lying on the floor", 377, cat="rug"),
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
    _t("books", "Стопка книг", 70, "a stack of four thick old books with blank covers: dark blue, burgundy, brown and mustard"),
    _t("backpack", "Рюкзак", 90, "a brown canvas backpack standing upright"),
]


def _w(slug, name, rarity, width, prompt, **kw):
    return Entry(slug, name, "wall", rarity, prompt, width, flat=kw.pop("flat", True), **kw)


WALL = [
    _w("neon_bitcoin", "Неоновый биткоин", LEGENDARY, 130, "a round golden orange neon tube sign shaped as a bitcoin coin symbol"),
    _w("neon_cat", "Неоновый кот", RARE, 130, "a violet pink neon tube sign of a cute cat face mounted on a solid black cat-head-shaped backing board"),
    _w("hex_panels", "Шестиугольные панели", RARE, 190, "a tightly connected cluster of six glowing violet hexagon light panels touching each other"),
    _w("garland", "Гирлянда", COMMON, 300, "exactly one single hanging string of ten big warm glowing light bulbs on a thick dark cord, drooping in one gentle curve"),
    _w("ivy", "Плющ", COMMON, 170, "one dense hanging bunch of ivy vines with green leaves", key="magenta"),
    _w("poster", "Постер From $0 to Billions", COMMON, 120, "an old beige paper poster with bold black block lettering", text="FROM $0 TO BILLIONS"),
    _w("chart_poster", "Постер с графиком", COMMON, 105, "an old beige paper poster with a hand-drawn orange rising chart line and an arrow going up"),
    _w("hustle_poster", "Постер Hustle", COMMON, 95, "a dark worn black paper poster with beige block lettering", text="HUSTLE"),
    _w("code_poster", "Постер Code 24/7", COMMON, 78, "a dark grey worn paper poster with beige block lettering", text="CODE 24/7"),
    _w("sticky_notes", "Стикеры", COMMON, 62, "one cluster of overlapping yellow, pink and orange blank sticky notes with tiny scribbles"),
    _w("wall_socket", "Розетка", COMMON, 34, "one white plastic double wall power socket plate with one thick black plug plugged into it, no cable"),
    _w("neon_chart", "Неоновый график", RARE, 150, "a cyan and violet neon tube sign of a rising chart line with an arrow, mounted on a solid black rectangular backing board"),
    _w("gold_bull", "Золотой бык", LEGENDARY, 130, "a square framed picture: a golden bull head relief on black marble in an ornate golden frame"),
    _w("gold_clock", "Золотые часы", LEGENDARY, 110, "a round luxury wall clock with a black marble face, golden hands and a wide golden rim, no digits"),
    _w("whiteboard", "Доска со схемами", COMMON, 180, "a plain rectangular bright white whiteboard with a thin straight dark grey metal frame and sharp square corners, no tray, no outer white border; on it a neat startup plan sketched with thin colored markers: an orange coin symbol, small blue outlined boxes connected by thin black arrows, a small red rising line chart with axes, short violet and blue handwritten-like scribble lines as a list, the drawings are large, drawn with thick marker lines and spread over the whole board, on the right half a big checklist column of blue and violet scribble lines with red check marks and a yellow star, no letters"),
    _w("wall_shelf", "Полка", COMMON, 200, "one wooden wall shelf with a few books and a small jar on it", flat=False),
]


def _v(slug, name, rarity, prompt):
    return Entry(slug, name, "window", rarity, prompt)


WINDOWS = [
    _v("neon_city", "Неоновый город", COMMON, "a night cyberpunk city street with blue and violet neon lights"),
    _v("city_sunset", "Закат над городом", COMMON, "a city skyline at orange and pink sunset"),
    _v("rain_lights", "Дождь и огни", COMMON, "a rainy night city with blurred warm lights and raindrops on the glass"),
    _v("misty_morning", "Туманное утро", COMMON, "quiet rooftops in a pale foggy morning"),
    _v("rain_tokyo", "Дождливый Токио", RARE, "a rainy old Japanese street at night: wooden houses, rows of warm red paper lanterns, a distant pagoda, wet reflections, no neon signs, nothing from the previous view"),
    _v("snow_forest", "Заснеженный лес", RARE, "a snowy pine forest in blue dusk with falling snow"),
    _v("ocean_dawn", "Океан на рассвете", RARE, "a calm ocean at dawn with a pink and golden sky"),
    _v("starry_mountains", "Горы под звёздами", RARE, "snowy mountains under a bright starry sky"),
    _v("space_earth", "Космос и Земля", LEGENDARY, "outer space with the planet Earth and stars seen from orbit"),
    _v("aurora", "Северное сияние", LEGENDARY, "green and violet northern lights above a snowy landscape"),
    _v("underwater", "Подводный мир", LEGENDARY, "a deep blue underwater world with coral reef and light rays"),
    _v("future_city", "Город будущего", LEGENDARY, "a bright futuristic city with flying cars between glass towers"),
]

def _p(slug, name, width, prompt, rarity=COMMON, key="green", cat="prop"):
    return Entry(slug, name, "floor", rarity, prompt, width, key, cat=cat)


# мелочи, которые оживляют комнату: можно ставить на пол, на стол или на полку
PROPS = [
    _p("cat_tabby", "Спящий кот", 78, "one cute grey-brown tabby cat sleeping curled up into a ball, eyes closed"),
    _p("trash_bin", "Полная мусорка", 74, "one tall narrow dark grey plastic trash bin, clearly taller than wide, heaped with crumpled paper, a pizza crust and an empty noodle cup sticking out above the rim", cat="box"),
    _p("paper_balls", "Скомканная бумага", 48, "one small heap of crumpled white paper balls touching each other"),
    _p("papers", "Листы бумаги", 66, "one loose messy pile of overlapping white paper sheets with tiny pencil sketches, lying flat on the ground"),
    _p("cans", "Энергетики", 34, "two energy drink cans standing close together and touching, one black, one blue, plain abstract design"),
    _p("noodle_open", "Открытая лапша", 36, "one open white and red paper instant noodle cup with noodles inside, two short wooden chopsticks resting inside the cup"),
    _p("pizza_box", "Коробка от пиццы", 92, "one open cardboard pizza box lying flat with one leftover pizza slice", cat="box"),
    _p("sneakers", "Кроссовки", 56, "one pair of worn white and grey sneakers, the shoes touching each other"),
    _p("power_strip", "Удлинитель", 66, "one low flat long white plastic power strip lying on the ground, on its top a small red switch, a small green switch and three round empty dark sockets in a row, no plugs, no cable", cat="box"),
    _p("rig_blue", "Ферма на синем ящике", 112, "one tall open silver aluminium mining rig frame with four large thick graphics cards standing upright in a row, big round fans clearly visible and glowing bright cyan and blue, the frame is firmly standing on top of a sturdy blue plastic milk crate", cat="box"),
    _p("rig_red", "Ферма на красном ящике", 112, "one tall open silver aluminium mining rig frame with four large thick graphics cards standing upright in a row, big round fans clearly visible and glowing bright violet and orange, the frame is firmly standing on top of a sturdy dark red plastic milk crate", cat="box"),
    _p("cat_neon", "Неоновый котик", 78, "one cute black cat sleeping curled up into a ball, eyes closed, wearing a glowing violet collar", RARE),
    _p("trash_neon", "Чёрная мусорка", 70, "one round matte black trash bin with a thin glowing violet ring, overflowing with crushed black and violet drink cans", RARE),
    _p("cans_neon", "Неоновая банка", 20, "one black energy drink can with glowing violet stripes", RARE),
    _p("headset", "Наушники", 48, "one black gaming headset with glowing violet rings hanging on a small black stand", RARE),
    _p("gamepad", "Геймпад", 44, "one black gamepad with violet lights lying flat", RARE),
    _p("robot_vacuum", "Робот-пылесос", 74, "one round flat matte black robot vacuum cleaner with a glowing cyan ring on top", RARE),
    _p("hoodie", "Брошенное худи", 82, "one crumpled black and violet hoodie lying in a heap on the ground", RARE),
    _p("strip_neon", "Чёрный удлинитель", 66, "one low flat long dark grey plastic power strip lying on the ground, on its top one small glowing violet switch and four round empty black sockets in a row, no plugs, no cable", RARE, cat="box"),
    _p("cat_gold", "Царский кот", 96, "one fluffy white persian cat with a golden collar sleeping curled up on a round black velvet cushion with golden trim", LEGENDARY),
    _p("cash", "Пачки денег", 74, "one messy pile of fictional banknote bundles with golden paper bands, abstract notes without portraits", LEGENDARY),
    _p("coins", "Горка монет", 60, "one small heap of shiny golden coins", LEGENDARY),
    _p("champagne", "Шампанское", 48, "one black champagne bottle with golden foil and blank label standing in a golden ice bucket", LEGENDARY),
    _p("briefcase", "Чемодан с деньгами", 100, "one open black leather briefcase with golden corners full of fictional banknote bundles, abstract notes without portraits", LEGENDARY, cat="box"),
    _p("trash_gold", "Золотая мусорка", 66, "one round golden waste basket overflowing with crumpled banknotes and golden ribbons", LEGENDARY),
    _p("slippers", "Бархатные тапочки", 54, "one pair of black velvet slippers with golden embroidery, touching each other", LEGENDARY),
]

ALL = (*FLOOR, *PROPS, *TABLE, *WALL, *WINDOWS)
BY_SLUG = {e.slug: e for e in ALL}

# партии для команды /pack
PACKS = {
    "base": ("Обычная мебель", [e for e in FLOOR if e.rarity == COMMON]),
    "rare": ("Редкая мебель", [e for e in FLOOR if e.rarity == RARE]),
    "legendary": ("Легендарная мебель", [e for e in FLOOR if e.rarity == LEGENDARY]),
    "table": ("Вещи на стол", TABLE),
    "props": ("Живые детали", PROPS),
    "wall": ("Декор на стену", WALL),
    "windows": ("Виды из окна", WINDOWS),
}

# цельные стили комнаты: стены и пол, вид из окна, мебель и декор одного характера. rarity выбирает вариант семейства
SETS = {
    "coder": {"title": "Кодер", "room": None, "window": "neon_city", "rarity": COMMON, "wall": ("poster", "chart_poster", "hustle_poster", "whiteboard")},
    "neon": {"title": "Неон", "room": "cyberpunk", "window": "neon_city", "rarity": RARE, "wall": ("neon_cat", "neon_chart", "hex_panels")},
    "gold": {"title": "Золото", "room": "premium", "window": "city_sunset", "rarity": LEGENDARY, "wall": ("gold_bull", "gold_clock")},
}
