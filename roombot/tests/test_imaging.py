import numpy as np
import pytest
from PIL import Image

from roombot import imaging
from .conftest import restyle, scaled, shifted

KW = dict(min_iou=0.98, max_drift=4.0, min_corr=0.88)


def test_identical_ok(base, base_mask):
    v, _ = imaging.validate(base, base_mask, base, **KW)
    assert v.ok and v.iou == 1.0


@pytest.mark.parametrize("seed", [0, 1, 2])
def test_restyle_accepted(base, base_mask, seed):
    v, _ = imaging.validate(base, base_mask, restyle(base, seed), **KW)
    assert v.ok, v.reason


@pytest.mark.parametrize("name,img", [
    ("shift14", lambda b: shifted(restyle(b), 14, 0)),
    ("shift30y", lambda b: shifted(restyle(b), 0, 30)),
    ("scale1.03", lambda b: scaled(restyle(b), 1.03)),
    ("scale1.06", lambda b: scaled(restyle(b), 1.06)),
])
def test_geometry_drift_rejected(base, base_mask, name, img):
    v, _ = imaging.validate(base, base_mask, img(base), **KW)
    assert not v.ok, name


def test_composite_keeps_background_exact(base, base_mask):
    gen = restyle(base)
    out = np.asarray(imaging.composite(base, gen, base_mask)).astype(int)
    far = ~np.asarray(__import__("scipy.ndimage", fromlist=["x"]).binary_dilation(base_mask, iterations=8))
    assert np.abs(out[far] - np.asarray(base).astype(int)[far]).max() == 0   # вне комнаты — пиксель в пиксель эталон
    inside = __import__("scipy.ndimage", fromlist=["x"]).binary_erosion(base_mask, iterations=8)
    assert np.abs(out[inside] - np.asarray(gen).astype(int)[inside]).max() == 0   # внутри — результат генератора


def test_fit_to_canvas():
    assert imaging.fit_to_canvas(Image.new("RGB", (540, 960))).size == imaging.CANVAS
    with pytest.raises(ValueError):
        imaging.fit_to_canvas(Image.new("RGB", (1024, 1024)))
