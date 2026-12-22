import numpy as np
import pytest
from PIL import Image, ImageDraw

from roombot import ground as G, items


@pytest.mark.parametrize("cat", list(G.BLOCKS))
def test_blockout_stands_on_floor_lines(cat):
    img, k = G.blockout(cat, (1080, 1080), .72, (0, 255, 0))
    full = Image.new("RGB", (1080, 1920), (0, 255, 0)); full.paste(img, (0, items.TOP)); cut = items.cut_out(full, "green")
    assert all(abs(s - G.SLOPE) < .03 for s in G.tilt(cut))
    du, dv, _ = G.span(cat)
    assert abs(cut.width / k - (du + dv) * G.AX) < .03                       # размер в метрах сохраняется


def _skew(img, c, d):
    return img.transform((img.width, int(img.height * 1.3)), Image.AFFINE, (1, 0, 0, -c / d, 1 / d, 0), resample=Image.BICUBIC)


def _box():
    img, _ = G.blockout("stand", (800, 800), .6, (0, 255, 0)); a = np.asarray(img); m = ~((a[..., 1] == 255) & (a[..., 0] == 0))
    return Image.fromarray(np.dstack([a, m * 255]).astype(np.uint8), "RGBA")


def test_rectify_fixes_small_tilt_and_rejects_big():
    bent = _skew(_box(), .1, 1.05)
    assert abs(G.tilt(bent)[0] - G.SLOPE) > .08
    assert all(abs(s - G.SLOPE) < .02 for s in G.tilt(G.rectify(bent)))
    assert G.rectify(_skew(_box(), .35, 1.0)) is None


@pytest.mark.parametrize("cat", ["stand", "chair", "rug"])
def test_shadow_lies_at_foot_and_is_not_clipped(cat):
    im = _box().crop(_box().getbbox()); ft = G.feet(im, cat); sh, pad = G.shadow(im.size, ft); a = np.asarray(sh)
    assert max(a[0].max(), a[-1].max(), a[:, 0].max(), a[:, -1].max()) <= 6   # нет обрезанного края
    assert a[int(ft["foot"][1] * im.height) + pad, int(ft["foot"][0] * im.width) + pad] > 100


def test_style_sets_are_complete():
    from roombot import catalog as C
    from roombot.styles import BY_ID
    for s in C.SETS.values():
        assert s["room"] is None or s["room"] in BY_ID
        assert C.BY_SLUG[s["window"]].slot == "window" and all(C.BY_SLUG[w].slot == "wall" for w in s["wall"])


@pytest.mark.parametrize("at", [(860, 1330), (540, 900), (150, 1180), (560, 1420), (950, 1170), (540, 1180)])
@pytest.mark.parametrize("cat", ["stand", "chair"])
def test_item_never_leaves_floor(at, cat):
    im = _box().crop(_box().getbbox()); ft = G.feet(im, cat); w, h = 150, 150 * im.height / im.width
    pts = G.outline(ft, w, h, at); dx, dy = G.keep_inside(pts)
    for i in range(4):
        (x0, y0), (x1, y1) = G.FLOOR[i], G.FLOOR[(i + 1) % 4]
        assert all((x + dx - x0) * -(y1 - y0) + (y + dy - y0) * (x1 - x0) > 0 for x, y in pts)      # каждая точка опоры на полу
    if at == (540, 1180):
        assert (dx, dy) == (0, 0)                                              # вещь посреди комнаты не двигаем


def test_saved_layouts_stay_on_floor():
    import json
    from pathlib import Path
    d = Path(__file__).parents[2] / "art" / "collection_draft"; cat = {r["id"]: r for r in json.loads((d / "catalog.json").read_text("utf-8"))}
    for st in json.loads((d / "layouts.json").read_text("utf-8")).values():
        keys = {f["key"] for f in st["floor"]}
        assert all(t["on"] in keys and t["id"] in cat for t in st["top"])
        things = keys | {t["id"] for t in st["top"]} | {w["id"] for w in st["wall"]}
        for c in st["cables"]:       # провод обязан выходить из одной вещи и входить в другую
            a, b = c["points"][0], c["points"][-1]
            assert a.get("item") in things and b.get("item") in things and a["item"] != b["item"]
            assert all(0 <= v <= 1 for p in (a, b) for v in p["at"]) and set(c["after"]) <= keys
            assert all(0 <= v <= 4 for p in c["points"] if "floor" in p for v in p["floor"][:2])
        for f in st["floor"]:
            r = cat[f["id"]]; im = Image.open(d / r["image"]).convert("RGBA")
            fam = "prop" if r["slot"] == "table" else r["category"]
            if f["flip"]:
                im = im.transpose(Image.FLIP_LEFT_RIGHT)
            pts = G.outline(G.feet(im, fam), r["room_width"], im.height * r["room_width"] / im.width, G.project(f["u"], f["v"]))
            dx, dy = G.keep_inside(pts, 20, 2)
            assert abs(dx) + abs(dy) < 1.5, f["id"]


def test_square_things_get_square_shadow():
    from roombot import catalog
    im = Image.new("RGBA", (200, 260)); half = round(100 * G.SLOPE)
    ImageDraw.Draw(im).polygon([(0, 60), (100, 60 - 59), (199, 60), (199, 259 - half), (100, 259), (0, 259 - half)], fill=(90, 90, 200, 255))
    for slug in ("rig_blue", "rig_red", "trash_bin", "pizza_box", "power_strip", "strip_neon", "briefcase"):
        assert G.feet(im, catalog.BY_SLUG[slug].cat)["shape"] == "box"
    ft = G.feet(im, "box"); sh, pad = G.shadow(im.size, ft); a = np.asarray(sh); x, y = pad + 100, pad + 259
    assert a[y + 4, x] > 110 and a[0].max() < 12 and a[-1].max() < 12 and a[:, 0].max() < 12 and a[:, -1].max() < 12


def test_crate_holes_are_dark_but_outside_stays_clear():
    im = Image.new("RGBA", (60, 60)); d = ImageDraw.Draw(im); d.rectangle((10, 10, 50, 50), fill=(0, 0, 255, 255)); d.rectangle((25, 25, 35, 35), fill=(0, 0, 0, 0))
    out = G.fill_holes(im)
    assert out.getpixel((30, 30))[3] > 200 and max(out.getpixel((30, 30))[:3]) < 40 and out.getpixel((2, 2))[3] == 0 and out.getpixel((15, 15)) == (0, 0, 255, 255)
