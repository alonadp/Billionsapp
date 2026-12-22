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

from . import catalog, collection, geometry, ground, imaging, items
from .config import Settings
from .providers.base import ImageProvider, ProviderError, TransientProviderError
from .storage import Store, valid_id
from .styles import BASE_STYLE, COLLECTION, EDIT_KINDS, Style, build_edit_prompt, build_prompt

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
        self.items = Store(settings.data_dir / "items")            # мебель хранится отдельно от комнат
        self.zones = geometry.Zones.load(Path(settings.base_image))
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
                ref, self.mask, gen, max_outside=self.cfg.max_outside, min_corr=min_corr,
                window=self.zones.window_box if meta["kind"] in ("style", "refine", "window") else None))
            log.info("попытка %d: %s ok=%s", attempt, verdict.short(), verdict.ok)
            if not verdict.ok:
                last_reason = verdict.reason
                if self.cfg.keep_rejected:
                    self.store.save_rejected(imaging.to_png(gen), f"{style.id}: {verdict.short()} | {verdict.reason}")
                continue
            final = await loop.run_in_executor(None, lambda: geometry.blend(ref, gen, self.zones.for_kind(meta["kind"])))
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
                   charge: Callable[[], None] | None = None, quality: str = "draft", extra: dict | None = None) -> Result:
        """Правка поверх основы: window | decor | furniture (одна штука за раз)."""
        if kind not in ("window", "decor", "furniture"):
            raise KeyError(kind)
        text = " ".join(text.split())[:300]
        if not text:
            raise ProviderError("пустое описание")
        ref, ref_png = self._source(source_id)
        style = Style(kind, EDIT_KINDS[kind][0], text)
        return await self._run(ref=ref, ref_png=ref_png, make_prompt=lambda n: build_edit_prompt(kind, text, n),
                               quality=quality, min_corr=self.cfg.min_corr_edit, meta={"kind": kind, "source": source_id, **(extra or {})},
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


    # ---------- мебель отдельными слоями ----------
    async def make_item(self, text: str, charge=None) -> items.Item:
        text = " ".join(text.split())[:300]
        if not text:
            raise ProviderError("пустое описание")
        key = items.key_for(text); width, cat = items.size_for(text)
        meta = {"text": text, "key": key, "width": width, "category": cat, "quality": "draft"}
        return await self._draw_item(items.guide(key), lambda n: items.prompt(text, key, n), meta, charge)

    async def make_entry(self, slug: str, charge=None) -> items.Item | Result:
        """Позиция каталога. Редкие и легендарные варианты рисуются поверх обычной вещи: тот же угол, место и масштаб."""
        e = catalog.BY_SLUG[slug]
        tags = {"slug": e.slug, "name": e.name, "slot": e.slot, "rarity": e.rarity}
        if e.slot == "window":
            return await self.edit("window", e.prompt, charge=charge, extra=tags)
        meta = {**tags, "text": e.name, "key": e.key, "width": e.width, "category": e.cat or e.slug.removesuffix("_" + e.rarity), "flat": e.flat, "quality": "draft"}
        cat = meta["category"]
        cat = e.slug if e.slug in ground.BLOCKS else cat
        if e.slot == "floor" and cat in ground.BLOCKS:      # точная болванка: угол, размер и опора заданы расчётом
            sq, k = ground.blockout(cat, (items.SIDE, items.SIDE), .72, items.COLORS[e.key][0])
            canvas = Image.new("RGB", imaging.CANVAS, items.COLORS[e.key][0]); canvas.paste(sq, (0, items.TOP))
            tpl = items.BLOCK.replace("{note}", ground.BLOCK_NOTE[cat])
            return await self._draw_item(canvas, lambda n: items.prompt(e.prompt, e.key, n, tpl), meta, charge, block_scale=k)
        if e.base:
            m = self.items.best_by_slug().get(e.base)
            if not m:
                raise items.ItemRejected(f"сначала нужна обычная вещь «{catalog.BY_SLUG[e.base].name}»")
            src = self.load_item(m["id"])
            return await self._draw_item(items.on_key(src.image, e.key), lambda n: items.prompt(e.prompt, e.key, n, items.VARIANT), {**meta, "source": src.id}, charge, variant_of=src)
        if e.flat:
            canvas, tpl = Image.new("RGB", imaging.CANVAS, items.COLORS[e.key][0]), items.FLAT_PROMPT
        elif e.slot == "wall":
            canvas, tpl = items.wall_guide(e.key), items.WALL_PROMPT
        else:
            canvas, tpl = items.guide(e.key), items.PROMPT
        return await self._draw_item(canvas, lambda n: items.prompt(e.prompt, e.key, n, tpl, e.text), meta, charge)

    def plan(self) -> dict[str, dict]:
        """Что из каталога уже есть: slug -> метаданные лучшего варианта (+approved)."""
        out = {}
        for st in (self.items, self.store):
            for slug, m in st.best_by_slug().items():
                if slug in catalog.BY_SLUG:
                    out[slug] = {**m, "approved": st.is_approved(m["id"])}
        return out

    async def finalize_item(self, iid: str, charge=None) -> items.Item:
        src = self.load_item(iid); m = self.items.meta(iid)
        if src.final:
            raise ProviderError("эта вещь уже финальная")
        meta = {**m, "quality": "final", "source": iid}
        return await self._draw_item(items.on_key(src.image, m["key"]), lambda n: items.refine_prompt(m["key"], n), meta, charge, like=src.image)

    async def _draw_item(self, canvas, make_prompt, meta: dict, charge, like=None, variant_of: items.Item | None = None, block_scale: float | None = None) -> items.Item:
        loop, seed = asyncio.get_running_loop(), random.getrandbits(31)
        png, last = imaging.to_png(canvas), "нет попыток"
        for attempt in range(1, self.cfg.max_attempts + 1):
            raw = await self._call(png, make_prompt(seed * 10 + attempt), seed + attempt, charge, meta["quality"])
            gen = None
            try:
                gen = imaging.fit_to_canvas(imaging.load_rgb(raw))
                cut = await loop.run_in_executor(None, items.cut_out, gen, meta["key"])
                if like is not None and not items.same_shape(like, cut):
                    raise items.ItemRejected("вещь изменила форму")
                if block_scale is not None:      # опора обязана лечь на линии пола
                    level = ground.rectify(cut)
                    if level is None:
                        raise items.ItemRejected("вещь стоит не по линиям пола")
                    meta["width"] = max(items.MIN_W, round(cut.width * ground.M / block_scale)); cut = level
                if variant_of is not None:       # масштаб холста общий, поэтому размер варианта в комнате считается точно
                    k, src = items.key_scale(variant_of.image), variant_of.image
                    if not (0.7 < cut.width / (src.width * k) < 1.35 and 0.6 < cut.height / (src.height * k) < 1.7):
                        raise items.ItemRejected("вариант другого размера")
                    meta["width"] = max(items.MIN_W, round(cut.width * variant_of.width / (src.width * k)))
            except (items.ItemRejected, ValueError, OSError) as e:
                last = str(e) if isinstance(e, items.ItemRejected) else f"негодная картинка ({type(e).__name__})"
                log.info("вещь, попытка %d: %s", attempt, last)
                if gen is not None and self.cfg.keep_rejected:
                    self.store.save_rejected(imaging.to_png(gen), f"вещь «{meta['text']}»: {last}")
                continue
            iid = Store.new_id()
            self.items.save(iid, imaging.to_png(cut), {**meta, "attempts": attempt, "provider": self.provider.name})
            return self.load_item(iid)
        raise items.ItemRejected(last)

    def load_item(self, iid: str) -> items.Item:
        p = self.items.path(iid) if valid_id(iid) else None
        if not p:
            raise ProviderError("вещь не найдена")
        m = self.items.meta(iid)
        return items.Item(iid, m.get("text", ""), int(m.get("width", 260)), Image.open(p).convert("RGBA"), m.get("quality") == "final", m.get("attempts", 1), m)

    def resize_item(self, iid: str, k: float) -> int:
        it = self.load_item(iid); m = self.items.meta(iid)
        m["width"] = min(items.MAX_W, max(items.MIN_W, round(it.width * k)))
        self.items.save_meta(iid, m)
        return m["width"]

    def preview_item(self, iid: str, room_id: str | None) -> bytes:
        it = self.load_item(iid); room, _ = self._source(room_id)
        if it.meta.get("slot") == "wall":
            im = items.on_wall(it.image, it.width, "left") if it.meta.get("flat") else it.image.resize((it.width, max(1, round(it.image.height * it.width / it.image.width))), Image.LANCZOS)
            return preview_jpeg(imaging.to_png(items.hang(room, im).crop((0, items.TOP, items.SIDE, items.TOP + items.SIDE))))
        return preview_jpeg(imaging.to_png(items.place(room, it.image, it.width, category=it.meta.get("category", "other")).crop((0, items.TOP, items.SIDE, items.TOP + items.SIDE))))

    def approved_items(self) -> list[dict]:
        """Утверждённая мебель; у позиции каталога — только один, лучший вариант."""
        best = self.items.best_by_slug()
        return [m for m in reversed(self.items.recent(10 ** 6)) if valid_id(str(m.get("id"))) and self.items.is_approved(m["id"])
                and (not m.get("slug") or best.get(m["slug"], {}).get("id") == m["id"])]

    def items_export(self):
        """[(имя файла, картинка)], каталог для игры. Поля name/description/image/attributes — те, что обычно ждут NFT-метаданные."""
        out, cat = [], []
        for m in self.approved_items():
            it = self.load_item(m["id"]); name = m.get("slug") or it.id
            attrs = {"slot": m.get("slot", "floor"), "category": m.get("category", "other"), "rarity": m.get("rarity", catalog.COMMON)}
            row = {"id": name, "name": m.get("name") or it.text[:60], "description": it.text, "image": f"{name}.png", "room_width": it.width,
                   **attrs, "attributes": [{"trait_type": k, "value": v} for k, v in attrs.items()]}
            if m.get("flat"):                      # плоский декор кладём уже под наклоном каждой стены
                scale = max(it.width, min(it.image.width, 600))
                for side in ("left", "right"):
                    out.append((f"{name}_{side}", items.on_wall(it.image, scale, side)))
                row["image"] = f"{name}_left.png"; row["image_right"] = f"{name}_right.png"
            else:
                out.append((name, it.image))
                if attrs["slot"] == "floor":        # опора и тень: в игре вещь стоит на полу и сортируется по глубине
                    ft = ground.feet(it.image, attrs["category"]); sh, pad = ground.shadow(it.image.size, ft)
                    layer = Image.new("RGBA", sh.size, (10, 7, 14, 0)); layer.putalpha(sh); out.append((f"{name}_shadow", layer))
                    row["ground"] = ft; row["shadow"] = {"image": f"{name}_shadow.png", "pad": round(pad / it.image.width, 4)}
            cat.append(row)
        return out, cat

    def rooms(self) -> list[tuple[str, str, Image.Image | None]]:
        """Коллекция по порядку: (id стиля, название, картинка или None, если ещё не сделан)."""
        out = [(BASE_STYLE.id, BASE_STYLE.title, self.base)]
        for s in COLLECTION:
            vid = self.store.best_for_style(s.id)
            out.append((s.id, s.title, imaging.load_rgb(str(self.store.path(vid))) if vid else None))
        return out

    def sheet(self, view_id: str | None = None) -> bytes:
        """Обзор коллекции; view_id — показать все интерьеры с этим видом из окна (бесплатно, без генерации)."""
        rooms = self.rooms()
        if view_id:
            view, _ = self._source(view_id)
            rooms = [(i, t, im and geometry.blend(im, view, self.zones.glass)) for i, t, im in rooms]
        return collection.contact_sheet(rooms)

    def export(self) -> tuple[bytes, int, int, int]:
        """ZIP для игры: rooms/ — интерьеры, windows/ — прозрачные слои видов, items/ — мебель и catalog.json."""
        rooms = [(i, im) for i, _, im in self.rooms() if im is not None]
        best = self.store.best_by_slug()
        wins = [m for m in self.store.approved_windows() if not m.get("slug") or best[m["slug"]]["id"] == m["id"]]
        views = [(m.get("slug") or m["id"], geometry.glass_layer(imaging.load_rgb(str(self.store.path(m["id"]))), self.zones.glass)) for m in wins]
        things, cat = self.items_export()
        cat += [{"id": m.get("slug") or m["id"], "name": m.get("name") or m.get("prompt", "")[:60], "slot": "window", "rarity": m.get("rarity", catalog.COMMON),
                 "image": f"{m.get('slug') or m['id']}.png"} for m in wins]
        cat += [{"id": i, "name": t, "slot": "room", "image": f"{i}.png"} for i, t, im in self.rooms() if im is not None]
        return collection.pack(rooms, views, things, cat), len(rooms), len(views), len(self.approved_items())


def preview_jpeg(png: bytes, quality: int = 88) -> bytes:
    buf = io.BytesIO(); Image.open(io.BytesIO(png)).convert("RGB").save(buf, "JPEG", quality=quality)
    return buf.getvalue()
