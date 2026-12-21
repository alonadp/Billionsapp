"""Генерация варианта комнаты: промпт -> провайдер -> проверка геометрии -> склейка с эталонным фоном."""
from __future__ import annotations

import asyncio
import io
import logging
import random
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from PIL import Image

from . import imaging
from .config import Settings
from .providers.base import ImageProvider, ProviderError, TransientProviderError
from .storage import Store
from .styles import EDIT_KINDS, Style, build_edit_prompt, build_prompt

log = logging.getLogger("roombot.pipeline")


class GeometryRejected(Exception):
    def __init__(self, attempts: int, last: str):
        super().__init__(f"геометрия не прошла проверку за {attempts} поп.: {last}")
        self.attempts, self.last = attempts, last


@dataclass
class Result:
    id: str
    path: Path
    png: bytes
    style: Style
    verdict: imaging.Verdict
    attempts: int


class RoomPipeline:
    def __init__(self, provider: ImageProvider, settings: Settings, store: Store, *, retry_delay: float = 3.0):
        self.provider, self.cfg, self.store, self.retry_delay = provider, settings, store, retry_delay
        self.base = imaging.load_rgb(str(settings.base_image))
        if self.base.size != imaging.CANVAS:
            raise SystemExit(f"эталон должен быть {imaging.CANVAS[0]}x{imaging.CANVAS[1]}, а не {self.base.size}")
        self.base_png = imaging.to_png(self.base)
        cache = settings.data_dir / "base_mask.npy"
        import numpy as np
        if cache.is_file() and cache.stat().st_mtime >= Path(settings.base_image).stat().st_mtime:
            self.mask = np.load(cache)
        else:
            self.mask = imaging.room_mask(self.base); settings.data_dir.mkdir(parents=True, exist_ok=True); np.save(cache, self.mask)

    async def _call(self, image: bytes, prompt: str, seed: int | None, charge: Callable[[], None] | None, quality: str) -> bytes:
        """Вызов провайдера с повтором только временных ошибок. КАЖДЫЙ платный вызов проходит через charge() (квота)."""
        for i in range(3):
            if charge:
                charge()                      # может бросить QuotaExceeded — до обращения к API
            try:
                return await self.provider.edit(image, prompt, seed, quality)
            except TransientProviderError as e:
                if i == 2:
                    raise
                log.warning("временная ошибка провайдера (%s), повтор %d", e, i + 1)
                await asyncio.sleep(self.retry_delay * (2 ** i))
        raise AssertionError("unreachable")

    def _source(self, source_id: str | None):
        """Исходник правки: пустая комната или ранее сохранённый вариант (того же холста)."""
        if source_id is None:
            return self.base, self.base_png
        try:
            p = self.store.path(source_id)
        except ValueError:
            p = None
        if not p:
            raise ProviderError(f"вариант {source_id} не найден")
        img = imaging.load_rgb(str(p))
        if img.size != imaging.CANVAS:
            raise ProviderError("вариант другого размера")
        return img, imaging.to_png(img)

    async def _run(self, *, ref, ref_png: bytes, make_prompt, quality: str, min_corr: float, meta: dict, style: Style,
                   seed: int | None, charge) -> Result:
        loop = asyncio.get_running_loop()
        seed = random.getrandbits(31) if seed is None else seed      # у каждого запроса свой токен вариации — иначе дубликаты
        last_reason = "нет попыток"
        for attempt in range(1, self.cfg.max_attempts + 1):
            raw = await self._call(ref_png, make_prompt(seed * 10 + attempt), seed + attempt, charge, quality)
            try:
                img = imaging.load_rgb(raw)
            except Exception as e:  # битый файл
                last_reason = f"провайдер вернул не изображение: {type(e).__name__}"; log.info("попытка %d: %s", attempt, last_reason); continue
            try:
                gen = imaging.fit_to_canvas(img)
            except ValueError as e:
                # формат кадра — настройка/возможности модели, а не случайность: платные повторы не помогут
                raise ProviderError(f"модель вернула кадр {img.size[0]}x{img.size[1]}, а нужен 9:16 ({e})") from e
            verdict = await loop.run_in_executor(None, lambda: imaging.validate(
                ref, self.mask, gen, max_outside=self.cfg.max_outside, min_corr=min_corr))
            log.info("попытка %d: %s ok=%s", attempt, verdict.short(), verdict.ok)
            if not verdict.ok:
                last_reason = verdict.reason
                if self.cfg.keep_rejected:
                    self.store.save_rejected(imaging.to_png(gen), f"{style.id}: {verdict.short()} | {verdict.reason}")
                continue
            final = await loop.run_in_executor(None, lambda: imaging.composite(self.base, gen, self.mask))
            png = imaging.to_png(final)
            vid = Store.new_id()
            self.store.save(vid, png, {"style": style.id, "title": style.title, "prompt": style.prompt, "quality": quality,
                                       "provider": self.provider.name, "attempts": attempt, "scores": verdict.short(), **meta})
            return Result(vid, self.store.path(vid), png, style, verdict, attempt)
        raise GeometryRejected(self.cfg.max_attempts, last_reason)

    async def generate(self, style: Style, seed: int | None = None, charge: Callable[[], None] | None = None,
                       quality: str = "draft") -> Result:
        """Новый дизайн поверхностей на ПУСТОЙ комнате (всегда от эталона)."""
        return await self._run(ref=self.base, ref_png=self.base_png, make_prompt=lambda n: build_prompt(style, nonce=n),
                               quality=quality, min_corr=self.cfg.min_corr, meta={"kind": "style", "source": None},
                               style=style, seed=seed, charge=charge)

    async def edit(self, kind: str, text: str, source_id: str | None = None, seed: int | None = None,
                   charge: Callable[[], None] | None = None, quality: str = "draft") -> Result:
        """Правка поверх основы: window | decor | furniture (одна штука за раз)."""
        if kind not in ("window", "decor", "furniture"):
            raise KeyError(kind)
        text = " ".join(text.split())[:300]
        if not text:
            raise ProviderError("пустое описание")
        ref, ref_png = self._source(source_id)
        style = Style(kind, EDIT_KINDS[kind][0], text)
        return await self._run(ref=ref, ref_png=ref_png, make_prompt=lambda n: build_edit_prompt(kind, text, n),
                               quality=quality, min_corr=self.cfg.min_corr_edit, meta={"kind": kind, "source": source_id},
                               style=style, seed=seed, charge=charge)

    async def finalize(self, vid: str, seed: int | None = None, charge: Callable[[], None] | None = None) -> Result:
        """Принятый черновик -> финал в высоком качестве. Композиция проверяется строго против самого черновика."""
        ref, ref_png = self._source(vid)
        m = self.store.meta(vid)
        if m.get("quality") == "final":
            raise ProviderError("этот вариант уже финальный")
        style = Style(m.get("style", "refine"), (m.get("title") or "Вариант") + " · финал", m.get("prompt", ""))
        return await self._run(ref=ref, ref_png=ref_png, make_prompt=lambda n: build_edit_prompt("refine", "", n),
                               quality="final", min_corr=self.cfg.min_corr, meta={"kind": "refine", "source": vid},
                               style=style, seed=seed, charge=charge)


def preview_jpeg(png: bytes, quality: int = 88) -> bytes:
    buf = io.BytesIO(); Image.open(io.BytesIO(png)).convert("RGB").save(buf, "JPEG", quality=quality)
    return buf.getvalue()
