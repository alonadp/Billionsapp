import json
from pathlib import Path

import numpy as np
import pytest
from PIL import Image, ImageChops, ImageDraw

from roombot import cables as K, ground as G

ROOMS = Path(__file__).resolve().parents[2] / "art" / "rooms"
DATA = json.loads((ROOMS / "layouts.json").read_text("utf-8")); ITEMS = {i["id"]: i for i in DATA["items"]}
wide = lambda it, st: it["width"] * (2 / 3 if it.get("kind") else st.get("scale", 1))      # как в js/isoroom.js


def test_unproject_is_inverse_of_project():
    for p in ((0, 0, 0), (1.3, 2.4, 0), (3, .5, .77)):
        assert K.unproject(*G.project(*p), p[2]) == pytest.approx(p[:2])


def test_route_goes_through_points_without_kinks_or_sinking():
    pts = [(.5, 1, .78), (.88, 1, .77), (.9, 1, .3), (1, 1.1, 0), (1.6, 1.4, 0)]; r = K.route(pts)
    assert r[:, 2].min() >= 0 and all(np.linalg.norm(r - np.array(p), axis=1).min() < 1e-6 for p in pts)
    assert np.linalg.norm(np.diff(r, axis=0), axis=1).max() < .05


def test_nearer_thing_covers_cable_and_farther_does_not():
    img = Image.new("RGB", (1080, 1080), (90, 90, 90)); line = K.route([(1, 2, 0), (2, 2, 0), (3, 2, 0)])
    x, y = G.project(2, 2); m = Image.new("L", (1080, 1080)); ImageDraw.Draw(m).rectangle((x - 25, y - 420 - 25, x + 25, y - 420 + 25), fill=255)
    at = (round(x), round(y - 420)); see = lambda box: K.draw(img, line, (250, 0, 0), [("box", box, m)], plugs=(False, False)).getpixel(at)[0] > 200
    assert see((1.9, 1.9, 1)) and not see((2.3, 2.3, 1)) and see((2.3, 2.3, -.1))


@pytest.mark.parametrize("room", list(DATA["rooms"]))
def test_cables_connect_two_things_and_lie_on_the_floor(room):
    st = DATA["rooms"][room]; things = {f["key"] for f in st["floor"]} | {t["id"] for t in st["top"]} | {w["id"] for w in st["wall"]}
    assert st["cables"]
    for c in st["cables"]:
        assert {c["from"], c["to"]} <= things and c["from"] != c["to"] and K.inside(K.route(c["line"]))


@pytest.mark.parametrize("room", list(DATA["rooms"]))
def test_no_thing_sticks_out_of_the_room(room):
    st = DATA["rooms"][room]; out = Image.new("L", (1080, 1500), 255)
    ImageDraw.Draw(out).polygon([(540, 468), (978, 738), (978, 1175), (541, 1428), (102, 1175), (102, 738)] if "outline" not in st else [(540, 635), (974, 899), *map(tuple, st["outline"][1:]), (106, 899)], fill=0)
    spots = {f["key"]: f for f in st["floor"]}
    for f in st["floor"]:
        it = ITEMS[f["id"]]; im = Image.open(ROOMS / it["image"]).convert("RGBA"); im = im.transpose(Image.FLIP_LEFT_RIGHT) if f["flip"] else im
        w = round(wide(it, st)); im = im.resize((w, round(im.height * w / im.width))); ft = G.feet(im, "prop" if it["slot"] == "table" else it["category"])["foot"]; x, y = G.project(f["u"], f["v"])
        m = Image.new("L", out.size); m.paste(im.getchannel("A"), (round(x - ft[0] * w), round(y - ft[1] * im.height)))
        assert (np.asarray(ImageChops.multiply(m, out)) > 128).sum() == 0, f["key"]
    assert all(t["on"] in spots for t in st["top"])


def test_two_same_things_both_cover_cable():
    img = Image.new("RGB", (1080, 1080), (90, 90, 90)); line = K.route([(1, 2, 0), (2, 2, 0), (3, 2, 0)]); things = []
    spots = [G.project(1.5, 2), G.project(2.5, 2)]
    for x, y in spots:
        m = Image.new("L", (1080, 1080)); ImageDraw.Draw(m).rectangle((x - 12, y - 432, x + 12, y - 408), fill=255); things.append(("can", (3.5, 3.5, 1), m))
    out = K.draw(img, line, (250, 0, 0), things, plugs=(False, False))
    assert all(out.getpixel((round(x), round(y - 420)))[0] < 200 for x, y in spots)


@pytest.mark.parametrize("room", list(DATA["rooms"]))
def test_only_cables_of_glowing_rigs_glow(room):
    for c in DATA["rooms"][room]["cables"]:
        assert not c["glow"] or c["to"] in ("rig_red", "miner_rare")
