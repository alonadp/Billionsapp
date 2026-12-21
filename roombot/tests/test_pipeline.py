import asyncio
from dataclasses import replace
from pathlib import Path

import pytest

from roombot import imaging
from roombot.config import Settings
from roombot.pipeline import GeometryRejected, RoomPipeline
from roombot.providers.base import ProviderError, TransientProviderError
from roombot.storage import Store
from roombot.styles import PRESETS, build_prompt
from .conftest import BASE, png, restyle, shifted


class Fake:
    name = "fake"

    def __init__(self, outputs):
        self.outputs, self.calls, self.prompts, self.qualities = list(outputs), 0, [], []

    async def edit(self, image_png, prompt, seed=None, quality="draft"):
        self.calls += 1; self.prompts.append(prompt); self.qualities.append(quality)
        o = self.outputs[min(self.calls - 1, len(self.outputs) - 1)]
        if isinstance(o, Exception):
            raise o
        return o


def mk(tmp_path, provider, **kw):
    s = Settings(bot_token="x", allowed_user_ids=frozenset({1}), base_image=BASE, data_dir=tmp_path, **kw)
    return RoomPipeline(provider, s, Store(tmp_path), retry_delay=0), s


def run(c):
    return asyncio.run(c)


def test_success_saves_exact_canvas(tmp_path, base):
    p, _ = mk(tmp_path, Fake([png(restyle(base))]))
    res = run(p.generate(PRESETS[0]))
    assert res.attempts == 1 and imaging.load_rgb(str(res.path)).size == imaging.CANVAS
    assert p.store.meta(res.id)["style"] == PRESETS[0].id


def test_retry_until_geometry_ok(tmp_path, base):
    bad, good = png(shifted(restyle(base), 20, 0)), png(restyle(base))
    p, _ = mk(tmp_path, Fake([bad, good]))
    assert run(p.generate(PRESETS[1])).attempts == 2


def test_all_attempts_bad_rejected(tmp_path, base):
    fake = Fake([png(shifted(restyle(base), 20, 0))])
    p, s = mk(tmp_path, fake)
    with pytest.raises(GeometryRejected):
        run(p.generate(PRESETS[1]))
    assert fake.calls == s.max_attempts           # платных вызовов не больше лимита
    assert not list(p.store.variants.glob("*.png"))  # забракованное не сохраняется как вариант


def test_wrong_aspect_aborts_without_more_paid_calls(tmp_path, base):
    # регрессия ревью: модель вернула 1:1 — это не случайность, повторные платные попытки бессмысленны
    from PIL import Image
    fake = Fake([png(Image.new("RGB", (1024, 1024))), png(restyle(base))])
    p, _ = mk(tmp_path, fake)
    with pytest.raises(ProviderError, match="9:16"):
        run(p.generate(PRESETS[0]))
    assert fake.calls == 1


def test_every_paid_call_is_charged_including_failures_and_retries(tmp_path, base):
    # регрессия ревью: брак и повторы не должны обходить квоту
    charges = []
    bad = png(shifted(restyle(base), 20, 0))
    fake = Fake([TransientProviderError("503"), bad, bad, bad])
    p, s = mk(tmp_path, fake)
    with pytest.raises(GeometryRejected):
        run(p.generate(PRESETS[1], charge=lambda: charges.append(1)))
    assert len(charges) == fake.calls == s.max_attempts + 1


def test_quota_exceeded_stops_before_api_call(tmp_path, base):
    from roombot.storage import QuotaExceeded
    fake = Fake([png(restyle(base))])
    p, _ = mk(tmp_path, fake)

    def deny():
        raise QuotaExceeded("user")
    with pytest.raises(QuotaExceeded):
        run(p.generate(PRESETS[0], charge=deny))
    assert fake.calls == 0


def test_prompts_differ_between_requests_without_seed(tmp_path, base):
    # регрессия ревью: без seed все запросы стиля были бы одинаковыми
    fake = Fake([png(restyle(base))])
    p, _ = mk(tmp_path, fake)
    run(p.generate(PRESETS[0])); run(p.generate(PRESETS[0]))
    assert fake.prompts[0] != fake.prompts[1]


def test_garbage_bytes_do_not_crash(tmp_path, base):
    p, _ = mk(tmp_path, Fake([b"not an image", png(restyle(base))]))
    assert run(p.generate(PRESETS[0])).attempts == 2


def test_transient_retried_then_ok(tmp_path, base):
    fake = Fake([TransientProviderError("429"), png(restyle(base))])
    p, _ = mk(tmp_path, fake)
    assert run(p.generate(PRESETS[0])).attempts == 1 and fake.calls == 2


def test_permanent_error_not_retried(tmp_path):
    fake = Fake([ProviderError("blocked")])
    p, _ = mk(tmp_path, fake)
    with pytest.raises(ProviderError):
        run(p.generate(PRESETS[0]))
    assert fake.calls == 1


def test_prompt_always_locks_geometry():
    for s in PRESETS:
        pr = build_prompt(s)
        assert "PIXEL-IDENTICAL" in pr and "EMPTY" in pr and s.prompt in pr


def add_object(img, x=400, y=1100, w=180, h=170):
    """Имитация «поставили одну вещь»: тёмный блок с текстурой внутри комнаты."""
    import numpy as np
    from PIL import Image
    a = np.asarray(img).copy()
    rng = np.random.default_rng(1)
    a[y:y + h, x:x + w] = (40 + rng.integers(0, 60, (h, w, 1))).astype(np.uint8)
    return Image.fromarray(a)


def test_draft_by_default_and_final_uses_final_quality(tmp_path, base):
    fake = Fake([png(restyle(base))])
    p, _ = mk(tmp_path, fake)
    draft = run(p.generate(PRESETS[0]))
    assert fake.qualities == ["draft"] and p.store.meta(draft.id)["quality"] == "draft"
    fin = run(p.finalize(draft.id))
    assert fake.qualities == ["draft", "final"]
    m = p.store.meta(fin.id)
    assert m["quality"] == "final" and m["kind"] == "refine" and m["source"] == draft.id
    assert "final high-quality" in fake.prompts[1]
    with pytest.raises(ProviderError, match="финальн"):
        run(p.finalize(fin.id))


def test_furniture_edit_allowed_but_silhouette_still_enforced(tmp_path, base):
    ok = png(add_object(restyle(base)))
    p, _ = mk(tmp_path, Fake([ok]))
    res = run(p.edit("furniture", "gaming chair"))
    assert p.store.meta(res.id)["kind"] == "furniture"
    # а сдвиг всей комнаты по-прежнему бракуется
    p2, s = mk(tmp_path / "b", Fake([png(shifted(add_object(restyle(base)), 20, 0))]))
    with pytest.raises(GeometryRejected):
        run(p2.edit("furniture", "gaming chair"))


def test_edit_chains_from_source_and_sends_it_to_provider(tmp_path, base):
    sent = []

    class F2(Fake):
        async def edit(self, image_png, prompt, seed=None, quality="draft"):
            sent.append(image_png); return await super().edit(image_png, prompt, seed, quality)

    p, _ = mk(tmp_path, F2([png(restyle(base)), png(add_object(restyle(base)))]))
    first = run(p.generate(PRESETS[0]))
    run(p.edit("furniture", "desk", source_id=first.id))
    assert sent[1] != sent[0] and sent[1] == imaging.to_png(imaging.load_rgb(str(first.path)))
    assert p.store.meta(p.store.recent(1)[0]["id"])["source"] == first.id


def test_edit_validation_and_bad_source(tmp_path, base):
    p, _ = mk(tmp_path, Fake([png(restyle(base))]))
    with pytest.raises(ProviderError):
        run(p.edit("decor", "   "))
    with pytest.raises(ProviderError):
        run(p.edit("decor", "x", source_id="../../etc"))
    with pytest.raises(ProviderError):
        run(p.edit("decor", "x", source_id="0" * 12))
    with pytest.raises(KeyError):
        run(p.edit("style", "x"))
