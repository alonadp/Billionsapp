import asyncio
import io
import zipfile

import numpy as np
import pytest
from PIL import Image

from roombot import geometry, imaging
from roombot.config import Settings
from roombot.pipeline import RoomPipeline
from roombot.providers.base import ProviderError
from roombot.storage import Store
from roombot.styles import BY_ID, COLLECTION, PRESETS, build_prompt
from .conftest import BASE, png, restyle


class Fake:
    name = "fake"

    def __init__(self, base): self.base, self.n = base, 0

    async def edit(self, image_png, prompt, seed=None, quality="draft"):
        self.n += 1
        return png(restyle(self.base, self.n))


@pytest.fixture
def pipe(tmp_path, base):
    s = Settings(bot_token="x", allowed_user_ids=frozenset({1}), base_image=BASE, data_dir=tmp_path)
    return RoomPipeline(Fake(base), s, Store(tmp_path), retry_delay=0)


def run(c): return asyncio.run(c)


def arr(x): return np.asarray(imaging.load_rgb(x) if isinstance(x, bytes) else x).astype(int)


def test_interior_changes_only_walls_and_floor(pipe, base):
    out, b, z = arr(run(pipe.generate(COLLECTION[0])).png), arr(base), pipe.zones
    assert (out[z.surfaces == 0] == b[z.surfaces == 0]).all()          # контур, цоколь, фон и окно — пиксель в пиксель
    assert np.abs(out - b)[z.surfaces == 1].mean() > 5
    assert (z.window[z.glass == 1] == 1).all() and (z.inside[z.window == 1] == 1).all()   # стекло внутри окна, окно внутри стены


def test_window_edit_touches_only_glass_and_fits_every_interior(pipe):
    room = run(pipe.generate(COLLECTION[1])); view = run(pipe.edit("window", "снежный город", source_id=room.id))
    a, v, g = arr(room.png), arr(view.png), pipe.zones.glass
    assert (a[g == 0] == v[g == 0]).all() and np.abs(a - v)[g == 1].mean() > 3
    layer = geometry.glass_layer(imaging.load_rgb(view.png), g)
    over = Image.alpha_composite(imaging.load_rgb(room.png).convert("RGBA"), layer).convert("RGB")
    assert np.abs(arr(over) - v)[g == 1].max() == 0                      # слой поверх комнаты = та же картинка
    assert np.asarray(layer)[g == 0].max() == 0


def test_sheet_and_export(pipe):
    room = run(pipe.generate(COLLECTION[0])); view = run(pipe.edit("window", "море"))
    empty = Image.open(io.BytesIO(pipe.sheet())); shown = Image.open(io.BytesIO(pipe.sheet(view.id)))
    assert empty.size == shown.size
    with pytest.raises(ProviderError):
        pipe.sheet("0" * 12)
    data, rooms, views, things = pipe.export()
    assert (rooms, views, things) == (2, 0, 0)                                      # неутверждённый вид в игру не попадает
    pipe.store.approve(view.id)
    data, *_ = pipe.export()
    names = zipfile.ZipFile(io.BytesIO(data)).namelist()
    assert "catalog.json" in names; names.remove("catalog.json")
    assert set(names) == {"rooms/base.png", "rooms/modern.png", f"windows/{view.id}.png"}
    assert Image.open(io.BytesIO(zipfile.ZipFile(io.BytesIO(data)).read(names[-1]))).mode == "RGBA"
    assert room.id == pipe.store.best_for_style("modern")


def test_best_for_style_prefers_approved_then_final(tmp_path):
    st = Store(tmp_path); ids = [st.new_id() for _ in range(3)]
    st.save(ids[0], b"a", {"style": "loft", "kind": "style"}); st.save(ids[1], b"b", {"style": "loft", "kind": "refine", "quality": "final"})
    st.save(ids[2], b"c", {"style": "loft", "kind": "style"}); st.save(st.new_id(), b"d", {"style": "window", "kind": "window"})
    assert st.best_for_style("loft") == ids[1] and st.best_for_style("cozy") is None
    st.approve(ids[0]); assert st.best_for_style("loft") == ids[0]


def test_collection_ids_and_prompt():
    assert len(COLLECTION) == 8 and len(BY_ID) == len(PRESETS) + len(COLLECTION)
    p = build_prompt(BY_ID["cozy"])
    assert "ivy" in p and "no plants" not in p                           # запрет не должен спорить с декором стиля


def test_set_skips_done_and_survives_one_failure(tmp_path, base, monkeypatch):
    from roombot import main
    from roombot.pipeline import GeometryRejected
    s = Settings(bot_token="x", allowed_user_ids=frozenset({1}), fal_key="k", provider="fal", base_image=BASE, data_dir=tmp_path)
    app = main.App(s); done, sent = [], []
    app.store.save(app.store.new_id(), png(base), {"style": "modern", "kind": "style"})

    class R: id = "a" * 12; png = b""; verdict = imaging.Verdict(True, 0, 1)

    async def gen(style, charge=None):
        done.append(style.id); charge()
        if style.id == "loft": raise GeometryRejected(3, "x")
        return R

    class Msg:
        async def answer(self, t, **k): sent.append(t)
        async def answer_photo(self, f, **k): sent.append(k["caption"])
    monkeypatch.setattr(app.pipe, "generate", gen); monkeypatch.setattr(main, "preview_jpeg", lambda b: b"x")
    run(main.run_set(app, Msg(), 1))
    assert done == [c.id for c in COLLECTION if c.id != "modern"]
    assert any("Лофт" in t and "/set" in t for t in sent) and sent[-1].startswith("Коллекция интерьеров") and app.quota.used(1) == 7
