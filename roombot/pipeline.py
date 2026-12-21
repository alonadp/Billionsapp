"""Генерация варианта комнаты: промпт -> провайдер -> проверка геометрии -> склейка с эталонным фоном."""
from __future__ import annotations

import asyncio
import io
import logging
from dataclasses import dataclass
from pathlib import Path

from PIL import Image

from . import imaging
from .config import Settings
from .providers.base import ImageProvider, ProviderError, TransientProviderError
from .storage import Store
from .styles import Style, build_prompt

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

    async def _call(self, prompt: str, seed: int | None) -> bytes:
        """Вызов провайдера с повтором только временных ошибок (экспоненциальная пауза)."""
        for i in range(3):
            try:
                return await self.provider.edit(self.base_png, prompt, seed)
            except TransientProviderError as e:
                if i == 2:
                    raise
                log.warning("временная ошибка провайдера (%s), повтор %d", e, i + 1)
                await asyncio.sleep(self.retry_delay * (2 ** i))
        raise AssertionError("unreachable")

    async def generate(self, style: Style, seed: int | None = None) -> Result:
        loop = asyncio.get_running_loop()
        last_reason, best = "нет попыток", None
        for attempt in range(1, self.cfg.max_attempts + 1):
            prompt = build_prompt(style, nonce=(seed or 0) * 10 + attempt)
            raw = await self._call(prompt, None if seed is None else seed + attempt)
            try:
                gen = imaging.fit_to_canvas(imaging.load_rgb(raw))
            except Exception as e:  # битый файл / не тот формат кадра
                last_reason = f"некорректный кадр: {e}"; log.info("попытка %d: %s", attempt, last_reason); continue
            verdict, _ = await loop.run_in_executor(None, lambda: imaging.validate(
                self.base, self.mask, gen, min_iou=self.cfg.min_iou, max_drift=self.cfg.max_drift_px, min_corr=self.cfg.min_corr))
            log.info("попытка %d: %s ok=%s", attempt, verdict.short(), verdict.ok)
            if not verdict.ok:
                last_reason = verdict.reason
                if self.cfg.keep_rejected:
                    self.store.save_rejected(imaging.to_png(gen), verdict.short())
                continue
            final = await loop.run_in_executor(None, lambda: imaging.composite(self.base, gen, self.mask))
            png = imaging.to_png(final)
            vid = Store.new_id()
            self.store.save(vid, png, {"style": style.id, "title": style.title, "prompt": style.prompt,
                                       "provider": self.provider.name, "attempts": attempt, "scores": verdict.short()})
            return Result(vid, self.store.path(vid), png, style, verdict, attempt)
        raise GeometryRejected(self.cfg.max_attempts, last_reason)


def preview_jpeg(png: bytes, quality: int = 88) -> bytes:
    buf = io.BytesIO(); Image.open(io.BytesIO(png)).convert("RGB").save(buf, "JPEG", quality=quality)
    return buf.getvalue()
