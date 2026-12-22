import asyncio
import io
import json
import zipfile

import numpy as np
import pytest
from PIL import Image, ImageDraw

from roombot import items
from roombot.config import Settings
from roombot.pipeline import RoomPipeline
from roombot.providers.base import ProviderError
from roombot.storage import Store
from .conftest import BASE, png


def drawn(key="green", boxes=((340, 760, 740, 1160),), color=(150, 90, 50), noise=6):
    """Ответ модели: вещь на почти ровном ключевом фоне, поверх остатков разметки."""
    a = np.asarray(items.guide(key)).astype(int) + np.random.default_rng(0).integers(-noise, noise + 1, (1920, 1080, 3))
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    for b in boxes: d.ellipse(b, fill=color)
    return im


class Fake:
    name = "fake"

    def __init__(self, *outs): self.outs, self.calls, self.q, self.sent = outs, 0, [], []

    async def edit(self, image_png, prompt, seed=None, quality="draft"):
        self.q.append(quality); self.sent.append((image_png, prompt)); self.calls += 1
        return png(self.outs[min(self.calls, len(self.outs)) - 1])


def pipe(tmp_path, *outs):
    s = Settings(bot_token="x", allowed_user_ids=frozenset({1}), base_image=BASE, data_dir=tmp_path)
    f = Fake(*outs); return RoomPipeline(f, s, Store(tmp_path), retry_delay=0), f


def run(c): return asyncio.run(c)


@pytest.mark.parametrize("key,color", [("green", (150, 90, 50)), ("green", (170, 60, 230)), ("magenta", (40, 150, 60))])
def test_cut_out_is_clean(key, color):
    im = items.cut_out(drawn(key, color=color), key); a = np.asarray(im).astype(int)
    assert abs(im.width - 401) <= 4 and abs(im.height - 401) <= 4          # обрезано ровно по вещи, разметка пола исчезла
    assert a[0, 0, 3] == 0 and (a[200, 200] == [*color, 255]).all()          # угол прозрачный, цвет вещи не тронут
    edge = a[a[..., 3] > 20]
    spill = edge[:, 1] - edge[:, [0, 2]].max(1) if key == "green" else edge[:, [0, 2]].min(1) - edge[:, 1]
    assert spill.max() <= 30                                                 # нет цветной каймы


@pytest.mark.parametrize("img,why", [
    (lambda: Image.new("RGB", (1080, 1920), (90, 90, 90)), "фон"), (lambda: items.guide("green"), "не нарисована"),
    (lambda: drawn(boxes=((100, 700, 400, 1000), (600, 700, 900, 1000))), "несколько"), (lambda: drawn(boxes=((500, 900, 540, 940),)), "маленькая"),
    (lambda: drawn(boxes=((-200, 500, 500, 1400),)), "край")])
def test_bad_drawings_rejected(img, why):
    with pytest.raises(items.ItemRejected, match=why):
        items.cut_out(img(), "green")


def test_key_and_size_from_description():
    assert items.key_for("зелёный диван") == "magenta" and items.key_for("неоновый зелёный стол") == "green" and items.key_for("стул") == "green"
    assert items.size_for("Журнальный столик")[1] == "small_table" and items.size_for("Письменный стол")[1] == "table"
    assert items.size_for("диван")[0] > items.size_for("стул")[0] and items.size_for("нечто")[1] == "other"


def test_make_retry_resize_final_export(tmp_path):
    bad, good = Image.new("RGB", (1080, 1920), (9, 9, 9)), drawn()
    p, f = pipe(tmp_path, bad, good, good); charges = []
    it = run(p.make_item("  старый   диван ", charge=lambda: charges.append(1)))
    assert it.attempts == 2 and len(charges) == 2 and it.width == 430 and it.text == "старый диван"
    assert p.store.recent() == []                                            # мебель не смешивается с комнатами
    assert p.resize_item(it.id, 1.15) > 430 and p.resize_item(it.id, 100) == items.MAX_W and p.resize_item(it.id, 0.001) == items.MIN_W
    fin = run(p.finalize_item(it.id))
    assert fin.final and f.q[-1] == "final"
    with pytest.raises(ProviderError):
        run(p.finalize_item(fin.id))
    assert p.export()[3] == 0
    p.items.approve(fin.id)
    data, *_, n = p.export(); z = zipfile.ZipFile(io.BytesIO(data)); cat = json.loads(z.read("catalog.json"))
    assert n == 1 and cat[0]["id"] == fin.id and cat[0]["category"] == "sofa" and cat[0]["room_width"] == items.MIN_W
    assert Image.open(io.BytesIO(z.read(f"items/{cat[0]['image']}"))).mode == "RGBA"


def test_final_with_other_shape_rejected(tmp_path):
    p, _ = pipe(tmp_path, drawn(), drawn(boxes=((200, 900, 880, 1100),)))
    it = run(p.make_item("стол"))
    with pytest.raises(items.ItemRejected, match="форму"):
        run(p.finalize_item(it.id))


def test_preview_stands_on_floor(tmp_path, base):
    p, _ = pipe(tmp_path, drawn()); it = run(p.make_item("стул"))
    diff = np.abs(np.asarray(items.place(base, it.image, it.width)).astype(int) - np.asarray(base)).sum(2) > 60
    ys, xs = np.where(diff)
    assert abs(xs.mean() - 540) < 25 and 1150 < ys.max() < 1300
    assert Image.open(io.BytesIO(p.preview_item(it.id, None))).size == (1080, 1080)
    with pytest.raises(ProviderError):
        p.load_item("../../etc")


def entries(p, *slugs): return [run(p.make_entry(s)) for s in slugs]


def test_variant_keeps_scale_of_common(tmp_path):
    from roombot import catalog
    p, f = pipe(tmp_path, drawn(), drawn())
    with pytest.raises(items.ItemRejected, match="обычная"):
        run(p.make_entry("chair_rare"))
    assert f.calls == 0                                                      # без обычной вещи деньги не тратим
    base = run(p.make_entry("chair_common")); p.resize_item(base.id, 2)
    k = items.key_scale(base.image)
    w = base.image.width * k                                                 # ширина вещи на холсте варианта
    f.outs = (drawn(boxes=((540 - w * .55, 960 - w * .55, 540 + w * .55, 960 + w * .55),)),)
    rare = run(p.make_entry("chair_rare"))
    assert abs(rare.width - catalog.BY_SLUG["chair_common"].width * 2 * 1.1) <= 6 and rare.meta["rarity"] == "rare" and rare.meta["source"] == base.id
    f.outs = (drawn(boxes=((400, 800, 680, 1080),)),)
    with pytest.raises(items.ItemRejected, match="размера"):
        run(p.make_entry("chair_legendary"))
    assert set(p.plan()) == {"chair_common", "chair_rare"} and len({e.slug for e in catalog.ALL}) == len(catalog.ALL) == 67


def test_flat_decor_follows_wall_slope():
    im = Image.new("RGBA", (400, 200), (200, 50, 50, 255))
    for side, s in (("left", -1), ("right", 1)):
        a = np.asarray(items.on_wall(im, 300, side))[..., 3] > 127
        top = a.argmax(0); slope = (top[280] - top[20]) / 260
        assert a.shape[1] == 300 and abs(slope - s * items.SLOPE) < 0.01      # ровно наклон стены


def test_poster_text_and_wall_export(tmp_path, base):
    p, f = pipe(tmp_path, drawn(boxes=((300, 700, 780, 1200),)))
    it, shelf = entries(p, "poster", "wall_shelf")
    assert "FROM $0 TO BILLIONS" in f.sent[0][1] and "no text" not in f.sent[0][1] and "front view" in f.sent[0][1]
    assert "left wall" in f.sent[1][1] and "no text" in f.sent[1][1] and "diamond" not in f.sent[1][1]
    assert Image.open(io.BytesIO(p.preview_item(it.id, None))).size == (1080, 1080)
    again = run(p.make_entry("poster"))
    for x in (it, again, shelf): p.items.approve(x.id)
    data, *_, n = p.export(); z = zipfile.ZipFile(io.BytesIO(data)); cat = {c["id"]: c for c in json.loads(z.read("catalog.json"))}
    names = set(z.namelist())
    assert n == 2 and {"items/poster_left.png", "items/poster_right.png", "items/wall_shelf.png"} <= names   # один слой на позицию
    assert cat["poster"]["slot"] == "wall" and cat["base"]["slot"] == "room"


def test_window_entry_and_pack_flow(tmp_path, base, monkeypatch):
    from roombot import catalog, main
    from .conftest import restyle
    s = Settings(bot_token="x", allowed_user_ids=frozenset({1}), provider="fal", fal_key="k", base_image=BASE, data_dir=tmp_path)
    app = main.App(s); app.pipe.provider = Fake(restyle(base)); app.pipe.retry_delay = 0; sent = []

    class Msg:
        async def answer(self, t, **k): sent.append(t)
        async def answer_photo(self, f, **k): sent.append(k["caption"])
    monkeypatch.setitem(catalog.PACKS, "windows", ("Окна", catalog.WINDOWS[:1]))
    run(main.run_pack(app, Msg(), 1, "windows"))
    vid = app.pipe.plan()["neon_city"]["id"]; app.store.approve(vid)
    assert "windows/neon_city.png" in zipfile.ZipFile(io.BytesIO(app.pipe.export()[0])).namelist()
    calls = app.pipe.provider.calls
    monkeypatch.setitem(catalog.PACKS, "rare", ("Редкое", [catalog.BY_SLUG["chair_rare"]]))
    run(main.run_pack(app, Msg(), 1, "windows")); run(main.run_pack(app, Msg(), 1, "rare"))
    assert app.pipe.provider.calls == calls and any("/pack base" in t for t in sent)      # готовое и невозможное не оплачиваем
    text = main.plan_text(app); assert "✅Неоновый город" in text and len(text) < 4096
