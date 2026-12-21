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
        self.outputs, self.calls, self.prompts = list(outputs), 0, []

    async def edit(self, image_png, prompt, seed=None):
        self.calls += 1; self.prompts.append(prompt)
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


def test_wrong_aspect_counts_as_failed_attempt(tmp_path, base):
    from PIL import Image
    sq = png(Image.new("RGB", (1024, 1024)))
    p, _ = mk(tmp_path, Fake([sq, png(restyle(base))]))
    assert run(p.generate(PRESETS[0])).attempts == 2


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
