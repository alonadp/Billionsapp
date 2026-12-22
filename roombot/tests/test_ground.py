import numpy as np
import pytest
from PIL import Image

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
