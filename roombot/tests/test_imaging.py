import numpy as np
import pytest
from PIL import Image
from scipy import ndimage as ndi

from roombot import imaging
from .conftest import restyle, scaled, shifted

KW = dict(max_outside=0.002, min_corr=0.88)


def darken(img, mask, k):
    """Тёмный стиль: та же геометрия, комната темнее (вплоть до цвета фона)."""
    a = np.asarray(img, np.float32); m = ndi.binary_erosion(mask, iterations=2)[..., None]
    return Image.fromarray(np.clip(np.where(m, a * k, a), 0, 255).astype(np.uint8))


def test_identical_ok(base, base_mask):
    assert imaging.validate(base, base_mask, base, **KW).ok


@pytest.mark.parametrize("seed", [0, 1, 2])
def test_restyle_accepted(base, base_mask, seed):
    v = imaging.validate(base, base_mask, restyle(base, seed), **KW)
    assert v.ok, v.reason


@pytest.mark.parametrize("k", [0.3, 0.15])
def test_dark_styles_not_rejected(base, base_mask, k):
    # регрессия ревью: тёмная комната на тёмном фоне не должна браковаться (контур легитимно сливается с фоном)
    v = imaging.validate(base, base_mask, darken(restyle(base), base_mask, k), **KW)
    assert v.ok, v.reason


@pytest.mark.parametrize("name,img", [
    ("shift6", lambda b: shifted(restyle(b), 6, 0)),
    ("shift14", lambda b: shifted(restyle(b), 14, 0)),
    ("shift30y", lambda b: shifted(restyle(b), 0, 30)),
    ("scale1.01", lambda b: scaled(restyle(b), 1.01)),
    ("scale1.03", lambda b: scaled(restyle(b), 1.03)),
    ("scale1.06", lambda b: scaled(restyle(b), 1.06)),
])
def test_geometry_drift_rejected(base, base_mask, name, img):
    assert not imaging.validate(base, base_mask, img(base), **KW).ok, name


def test_shifted_dark_room_still_rejected(base, base_mask):
    assert not imaging.validate(base, base_mask, shifted(darken(restyle(base), base_mask, 0.3), 14, 0), **KW).ok


def test_background_tint_is_ignored(base, base_mask):
    # фон другого оттенка — не повод для брака (при склейке он всё равно заменяется эталонным)
    a = np.asarray(base, np.float32).copy(); far = ~ndi.binary_dilation(base_mask, iterations=10)
    a[far] = a[far] * 0.8 + 10
    assert imaging.validate(base, base_mask, Image.fromarray(a.astype(np.uint8)), **KW).ok


def test_composite_keeps_background_exact(base, base_mask):
    gen = restyle(base)
    out = np.asarray(imaging.composite(base, gen, base_mask)).astype(int)
    far = ~ndi.binary_dilation(base_mask, iterations=8)
    assert np.abs(out[far] - np.asarray(base).astype(int)[far]).max() == 0      # вне комнаты — пиксель в пиксель эталон
    inside = ndi.binary_erosion(base_mask, iterations=8)
    assert np.abs(out[inside] - np.asarray(gen).astype(int)[inside]).max() == 0  # внутри — результат генератора


def test_fit_to_canvas():
    assert imaging.fit_to_canvas(Image.new("RGB", (540, 960))).size == imaging.CANVAS
    with pytest.raises(ValueError):
        imaging.fit_to_canvas(Image.new("RGB", (1024, 1024)))
