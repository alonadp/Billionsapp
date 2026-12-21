import io
import sys
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from roombot import imaging  # noqa: E402

BASE = Path(__file__).resolve().parents[1] / "base" / "room_base.png"


def restyle(img: Image.Image, seed: int = 0) -> Image.Image:
    """Имитация корректного перекраса: тот же кадр, другие цвета + зерно."""
    hsv = np.asarray(img.convert("HSV")).astype(np.int16)
    hsv[..., 0] = (hsv[..., 0] + 40) % 256
    out = np.asarray(Image.fromarray(hsv.astype(np.uint8), "HSV").convert("RGB")).astype(np.float32)
    out += np.random.default_rng(seed).normal(0, 12, out.shape[:2])[..., None]
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))


def shifted(img, dx, dy):
    return img.transform(img.size, Image.AFFINE, (1, 0, -dx, 0, 1, -dy), fillcolor=(20, 30, 70))


def scaled(img, s):
    w, h = img.size
    return img.transform(img.size, Image.AFFINE, (1 / s, 0, w / 2 - w / 2 / s, 0, 1 / s, h / 2 - h / 2 / s), resample=Image.BILINEAR)


def png(img: Image.Image) -> bytes:
    b = io.BytesIO(); img.save(b, "PNG"); return b.getvalue()


@pytest.fixture(scope="session")
def base():
    return imaging.load_rgb(str(BASE))


@pytest.fixture(scope="session")
def base_mask(base):
    return imaging.room_mask(base)
