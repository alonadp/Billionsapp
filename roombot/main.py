"""Telegram-бот: генерация вариантов дизайна пустой комнаты с зафиксированной геометрией.
Запуск: python -m roombot.main  (из корня репозитория)."""
from __future__ import annotations

import asyncio
import logging

from aiogram import Bot, Dispatcher, F, Router
from aiogram.filters import Command, CommandObject
from aiogram.types import BufferedInputFile, CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, FSInputFile, Message

from . import catalog, collection, news
from .config import Settings
from .items import ItemRejected
from .pipeline import GeometryRejected, RoomPipeline, preview_jpeg
from .providers import ProviderError, make_provider
from .storage import Quota, QuotaExceeded, Store, valid_id
from .styles import BY_ID, COLLECTION, PRESETS, resolve

log = logging.getLogger("roombot")

HELP = (
    "Генератор комнаты. Геометрия зафиксирована. Всё сначала делается ЧЕРНОВИКОМ (дёшево), финал — после твоего одобрения.\n\n"
    "Основа — пустая комната или вариант, который ты выбрала (/use ID, вернуться: /base).\n"
    "/room [стиль|random] — новый дизайн стен/пола/света на пустой комнате\n"
    "/set — сделать недостающие интерьеры коллекции\n/sheet — вся коллекция одной картинкой\n"
    "/export — ZIP для игры: интерьеры и слои утверждённых видов из окна\n\n"
    "/rooms — готовые комнаты\n/plan — весь план коллекции и что готово\n/pack партия — нарисовать недостающее: base, rare, legendary, table, props, wall, windows\n"
    "/item описание — своя мебель ОТДЕЛЬНЫМ слоем (прозрачный PNG)\n/items — вся утверждённая мебель\n\n"
    "/window описание — вид из окна\n/decor описание — украшения\n/furniture описание — вещь прямо в комнате (только посмотреть)\n"
    "/final ID — довести черновик до высокого качества (дороже)\n"
    "/batch N [стиль] — серия черновиков (до {mb})\n/styles — стили\n/gallery — последние варианты\n"
    "/get ID — файл PNG\n/approve ID — утвердить\n/publish ID — положить в игру (если настроено)"
)


class App:
    def __init__(self, s: Settings):
        self.s = s
        self.store = Store(s.data_dir)
        self.quota = Quota(s.data_dir / "quota.db", s.daily_limit_per_user, s.daily_limit_global)
        self.pipe = RoomPipeline(make_provider(s), s, self.store)
        self.sem = asyncio.Semaphore(s.concurrency)
        self.busy: set[int] = set()   # один активный запрос на пользователя
        self.source: dict[int, str] = {}   # текущая основа пользователя (id варианта); нет записи = пустая комната


def kb(vid: str, style_id: str | None, final: bool, window: bool = False) -> InlineKeyboardMarkup:
    row1 = [InlineKeyboardButton(text="✅ Утвердить", callback_data=f"ok:{vid}")]
    if not final:
        row1.append(InlineKeyboardButton(text="✨ В финал", callback_data=f"fin:{vid}"))
    row2 = [InlineKeyboardButton(text="➡️ Взять как основу", callback_data=f"use:{vid}")]
    if style_id:
        row2.append(InlineKeyboardButton(text="🔁 Ещё в этом стиле", callback_data=f"more:{style_id}"))
    rows = [row1, row2]
    if window:
        rows.append([InlineKeyboardButton(text="🖼 Примерить во все интерьеры", callback_data=f"view:{vid}")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


async def run_job(app: App, msg: Message, uid: int, job) -> bool:
    """job(charge, quality) -> Result. Единая обработка ошибок и квоты для всех видов генерации."""
    try:
        res = await job()
        meta = app.store.meta(res.id)
        final = meta.get("quality") == "final"
        cap = (f"{'ФИНАЛ' if final else 'Черновик'} · {res.style.title} · id {res.id}\nпопыток: {res.attempts} · {res.verdict.short()}"
               f"\nоснова: {meta.get('source') or 'пустая комната'}")
        sid = (res.style.id if res.style.id in BY_ID else "random") if meta.get("kind") == "style" else None
        await msg.answer_photo(BufferedInputFile(preview_jpeg(res.png), "room.jpg"), caption=cap, reply_markup=kb(res.id, sid, final, meta.get("kind") == "window"))
        return True
    except QuotaExceeded as e:
        await msg.answer("Суточный лимит вызовов исчерпан." if e.scope == "user" else "Общий суточный лимит бота исчерпан.")
    except GeometryRejected as e:
        await msg.answer(f"Генератор не удержал геометрию за {e.attempts} поп. Попробуйте ещё раз или другое описание.\n({e.last})")
    except ProviderError as e:
        log.warning("ошибка провайдера: %s", e)
        await msg.answer(f"Ошибка генератора: {e}")
    except Exception:
        log.exception("сбой генерации")
        await msg.answer("Внутренняя ошибка, подробности в логе сервера.")
    return False


async def run_one(app: App, msg: Message, uid: int, style_name: str | None) -> bool:
    try:
        style = resolve(style_name)
    except KeyError:
        await msg.answer("Нет такого стиля. Список: /styles"); return False

    async def job():
        async with app.sem:
            return await app.pipe.generate(style, charge=lambda: app.quota.consume(uid))   # квота — за каждый платный вызов
    return await run_job(app, msg, uid, job)


def item_kb(iid: str, final: bool) -> InlineKeyboardMarkup:
    b = lambda text, act: InlineKeyboardButton(text=text, callback_data=f"it:{act}:{iid}")
    row = [b("✅ Утвердить", "ok")] + ([] if final else [b("✨ В финал", "fin")])
    return InlineKeyboardMarkup(inline_keyboard=[row, [b("➖ Меньше", "less"), b("➕ Больше", "more")], [b("📄 PNG", "png"), b("🔁 Ещё такую", "again")]])


async def show_item(app: App, msg: Message, uid: int, iid: str) -> None:
    it = app.pipe.load_item(iid)
    jpg = await asyncio.get_running_loop().run_in_executor(None, app.pipe.preview_item, iid, app.source.get(uid))
    await msg.answer_photo(BufferedInputFile(jpg, "item.jpg"), reply_markup=item_kb(iid, it.final),
                           caption=f"{'ФИНАЛ' if it.final else 'Черновик'} · {it.text[:200]}" + (f" ({catalog.RARITY_RU[it.meta['rarity']]})" if it.meta.get("rarity") else "") + f"\nid {iid} · ширина {it.width}px\nПримерка в комнате, сама вещь отдельным слоем")


async def run_item(app: App, msg: Message, uid: int, make) -> None:
    """make(charge) -> Item"""
    try:
        async with app.sem:
            it = await make()
        await show_item(app, msg, uid, it.id)
    except QuotaExceeded:
        await msg.answer("Суточный лимит вызовов исчерпан.")
    except ItemRejected as e:
        await msg.answer(f"Не получилось: {e}. Попробуй ещё раз или опиши вещь проще.")
    except ProviderError as e:
        await msg.answer(f"Ошибка генератора: {e}")
    except Exception:
        log.exception("item"); await msg.answer("Внутренняя ошибка, подробности в логе сервера.")


def plan_text(app: App) -> str:
    done = app.pipe.plan(); out = ["✅ утверждено · 🟡 черновик · ▫️ нет"]
    for key, (title, entries) in catalog.PACKS.items():
        ok = sum(1 for e in entries if done.get(e.slug, {}).get("approved"))
        marks = ", ".join(("✅" if done[e.slug]["approved"] else "🟡") + e.name if e.slug in done else "▫️" + e.name for e in entries)
        out.append(f"\n{title} ({ok}/{len(entries)}) — /pack {key}\n{marks}")
    return "\n".join(out)


async def run_pack(app: App, msg: Message, uid: int, key: str) -> None:
    title, entries = catalog.PACKS[key]
    done = app.pipe.plan(); todo = [e for e in entries if e.slug not in done]
    if not todo:
        await msg.answer(f"{title}: всё нарисовано. Переделать вещь: кнопка «🔁 Ещё такую». План: /plan"); return
    waiting = [e for e in todo if e.base and e.base not in done]
    todo = [e for e in todo if e not in waiting]
    if waiting:
        await msg.answer("Сначала нужны обычные версии (/pack base): " + ", ".join(catalog.BY_SLUG[e.base].name for e in waiting))
    if not todo:
        return
    await msg.answer(f"{title}: рисую {len(todo)}. Можно закрыть Telegram, я пришлю всё сюда.")
    failed = []
    for e in todo:
        try:
            async with app.sem:
                res = await app.pipe.make_entry(e.slug, charge=lambda: app.quota.consume(uid))
            if e.slot == "window":
                await msg.answer_photo(BufferedInputFile(preview_jpeg(res.png), "window.jpg"), caption=f"{e.name} ({catalog.RARITY_RU[e.rarity]}) · id {res.id}",
                                       reply_markup=kb(res.id, None, False, True))
            else:
                await show_item(app, msg, uid, res.id)
        except (GeometryRejected, ItemRejected) as err:
            failed.append(e); log.info("%s: %s", e.slug, err)            # одна неудача не останавливает партию
        except QuotaExceeded:
            await msg.answer(f"Суточный лимит вызовов исчерпан. Продолжить завтра: /pack {key}"); break
        except ProviderError as err:
            await msg.answer(f"Остановилась: {err}\nПродолжить: /pack {key}"); break
        except Exception:
            log.exception("pack"); await msg.answer(f"Внутренняя ошибка, подробности в логе. Продолжить: /pack {key}"); break
    if failed:
        await msg.answer("Не получились: " + ", ".join(e.name for e in failed) + f". Повторить только их: /pack {key}")
    await msg.answer("Готово. Утверди удачные, весь план: /plan")


async def send_sheet(app: App, msg: Message, view_id: str | None = None) -> None:
    try:
        jpg = await asyncio.get_running_loop().run_in_executor(None, app.pipe.sheet, view_id)
        await msg.answer_photo(BufferedInputFile(jpg, "collection.jpg"),
                               caption=f"Вид {view_id} во всех интерьерах. Нравится — /approve {view_id}" if view_id else "Коллекция интерьеров: 1. Базовый, " + ", ".join(f"{n}. {s.title}" for n, s in enumerate(COLLECTION, 2)))
    except ProviderError as e:
        await msg.answer(str(e))
    except Exception:
        log.exception("sheet"); await msg.answer("Не удалось собрать картинку, подробности в логе сервера.")


async def run_set(app: App, msg: Message, uid: int) -> None:
    todo = [s for s in COLLECTION if not app.store.best_for_style(s.id)]
    if not todo:
        await msg.answer("Все интерьеры уже есть. Переделать один: /room ID_стиля (список: /styles).")
    else:
        await msg.answer(f"Делаю {len(todo)}: " + ", ".join(s.title for s in todo) + ". Готовые пропускаю.")
        failed = []
        for s in todo:
            try:
                async with app.sem:
                    res = await app.pipe.generate(s, charge=lambda: app.quota.consume(uid))
                await msg.answer_photo(BufferedInputFile(preview_jpeg(res.png), "room.jpg"), caption=f"{s.title} · id {res.id}\n{res.verdict.short()}",
                                       reply_markup=kb(res.id, s.id, False))
            except GeometryRejected as e:
                failed.append(s); log.info("%s: %s", s.id, e)          # один неудачный интерьер не останавливает остальные
            except QuotaExceeded:
                await msg.answer("Суточный лимит вызовов исчерпан. Продолжить завтра: /set"); break
            except ProviderError as e:
                await msg.answer(f"Остановилась: {e}\nПотом продолжить: /set"); break
            except Exception:
                log.exception("set"); await msg.answer("Внутренняя ошибка, подробности в логе. Продолжить: /set"); break
        if failed:
            await msg.answer("Не прошли проверку формы: " + ", ".join(s.title for s in failed) + ". Повторить только их: /set")
    await send_sheet(app, msg)


async def run_edit(app: App, msg: Message, uid: int, kind: str, text: str) -> bool:
    if not text.strip():
        await msg.answer(f"Опиши, что нужно. Пример: /{kind} {EXAMPLES[kind]}"); return False

    async def job():
        async with app.sem:
            return await app.pipe.edit(kind, text, app.source.get(uid), charge=lambda: app.quota.consume(uid))
    return await run_job(app, msg, uid, job)


async def run_final(app: App, msg: Message, uid: int, vid: str) -> bool:
    if not valid_id(vid) or not app.store.path(vid):
        await msg.answer("Вариант не найден. Формат: /final ID"); return False

    async def job():
        async with app.sem:
            return await app.pipe.finalize(vid, charge=lambda: app.quota.consume(uid, app.s.final_cost))
    return await run_job(app, msg, uid, job)


EXAMPLES = {"window": "ночной неоновый город под дождём", "decor": "гирлянда над окном и пара постеров",
            "furniture": "игровое кресло с неоновой подсветкой"}


def build_router(app: App) -> Router:
    r = Router()
    allowed = F.from_user.id.in_(app.s.allowed_user_ids)
    r.message.filter(allowed); r.callback_query.filter(allowed)

    @r.message(Command("start", "help"))
    async def _help(m: Message):
        await m.answer(HELP.format(mb=app.s.max_batch))

    @r.message(Command("rooms"))
    async def _rooms(m: Message):
        pics = news.pictures()
        if not pics:
            await m.answer("Готовых комнат пока нет.")
        for path, caption in pics:
            await m.answer_photo(FSInputFile(path), caption=caption)

    @r.message(Command("styles"))
    async def _styles(m: Message):
        await m.answer("Коллекция:\n" + "\n".join(f"`{s.id}` — {s.title}" for s in COLLECTION) + "\n\nЕщё:\n" + "\n".join(f"`{s.id}` — {s.title}" for s in PRESETS) + "\n`random` — случайный микс", parse_mode="Markdown")

    @r.message(Command("room"))
    async def _room(m: Message, command: CommandObject):
        uid = m.from_user.id
        if uid in app.busy:
            await m.answer("Предыдущий запрос ещё выполняется."); return
        app.busy.add(uid)
        try:
            await m.answer("Генерирую…")
            await run_one(app, m, uid, (command.args or "").strip() or None)
        finally:
            app.busy.discard(uid)

    async def exclusive(uid: int, m_or_c, coro):
        if uid in app.busy:
            await m_or_c.answer("Предыдущий запрос ещё выполняется."); return
        app.busy.add(uid)
        try:
            await coro()
        finally:
            app.busy.discard(uid)

    for _kind in ("window", "decor", "furniture"):
        def _mk(kind=_kind):
            @r.message(Command(kind))
            async def _h(m: Message, command: CommandObject):
                uid = m.from_user.id

                async def go():
                    await m.answer("Рисую черновик…")
                    await run_edit(app, m, uid, kind, command.args or "")
                await exclusive(uid, m, go)
        _mk()

    @r.message(Command("item"))
    async def _item(m: Message, command: CommandObject):
        uid, text = m.from_user.id, (command.args or "").strip()
        if not text:
            await m.answer("Опиши одну вещь. Пример: /item деревянный журнальный столик на чёрных ножках"); return

        async def go():
            await m.answer("Рисую вещь…")
            await run_item(app, m, uid, lambda: app.pipe.make_item(text, charge=lambda: app.quota.consume(uid)))
        await exclusive(uid, m, go)

    @r.message(Command("plan"))
    async def _plan(m: Message):
        await m.answer(plan_text(app))

    @r.message(Command("pack"))
    async def _pack(m: Message, command: CommandObject):
        key = (command.args or "").strip().lower()
        if key not in catalog.PACKS:
            await m.answer("Какую партию рисовать?\n" + "\n".join(f"/pack {k} — {t} ({len(es)})" for k, (t, es) in catalog.PACKS.items())); return
        await exclusive(m.from_user.id, m, lambda: run_pack(app, m, m.from_user.id, key))

    @r.message(Command("items"))
    async def _items(m: Message):
        rows = list(enumerate(app.pipe.approved_items(), 1))
        if not rows:
            await m.answer("Утверждённой мебели пока нет. Создать: /pack base или /item описание"); return
        for i in range(0, len(rows), 24):
            part = rows[i:i + 24]
            jpg = await asyncio.get_running_loop().run_in_executor(
                None, lambda: collection.items_sheet([(f"{n}. {x['text'][:20]}", app.pipe.load_item(x["id"]).image) for n, x in part]))
            await m.answer_photo(BufferedInputFile(jpg, "items.jpg"), caption="\n".join(f"{n}. {x['text'][:28]}" for n, x in part))

    @r.callback_query(F.data.startswith("it:"))
    async def _item_cb(c: CallbackQuery):
        _, act, iid = (c.data.split(":") + ["", ""])[:3]
        uid, msg = c.from_user.id, c.message
        if msg is None or not valid_id(iid) or not app.pipe.items.path(iid):
            await c.answer("Вещь не найдена"); return
        await c.answer()
        if act in ("fin", "again"):
            async def go():
                await msg.answer("Делаю финал…" if act == "fin" else "Рисую ещё…")
                if act == "fin":
                    await run_item(app, msg, uid, lambda: app.pipe.finalize_item(iid, charge=lambda: app.quota.consume(uid, app.s.final_cost)))
                else:
                    old, charge = app.pipe.load_item(iid), lambda: app.quota.consume(uid)
                    slug = old.meta.get("slug")
                    await run_item(app, msg, uid, lambda: app.pipe.make_entry(slug, charge) if slug in catalog.BY_SLUG else app.pipe.make_item(old.text, charge))
            await exclusive(uid, msg, go); return
        try:
            if act == "ok":
                app.pipe.items.approve(iid); await msg.answer(f"Мебель утверждена: {iid}. Вся: /items, архив для игры: /export")
            elif act == "png":
                await msg.answer_document(BufferedInputFile(app.pipe.items.path(iid).read_bytes(), f"item_{iid}.png"))
            elif act in ("less", "more"):
                app.pipe.resize_item(iid, 1 / 1.15 if act == "less" else 1.15); await show_item(app, msg, uid, iid)
        except Exception:
            log.exception("item %s", act); await msg.answer("Не получилось, подробности в логе сервера.")

    @r.message(Command("set"))
    async def _set(m: Message):
        await exclusive(m.from_user.id, m, lambda: run_set(app, m, m.from_user.id))

    @r.message(Command("sheet"))
    async def _sheet(m: Message):
        await send_sheet(app, m)

    @r.message(Command("export"))
    async def _export(m: Message):
        await m.answer("Собираю архив…")
        try:
            data, rooms, views, things = await asyncio.get_running_loop().run_in_executor(None, app.pipe.export)
            if len(data) > 49 * 1024 * 1024:
                await m.answer(f"Архив {len(data) // 2 ** 20} МБ, Telegram принимает до 50. Заберите файлы с сервера."); return
            await m.answer_document(BufferedInputFile(data, "billions_layers.zip"), caption=f"Интерьеров: {rooms}, видов из окна: {views}, мебели: {things}"
                                    + ("" if views and things else " (виды и мебель попадают сюда после «✅ Утвердить»)"))
        except Exception:
            log.exception("export"); await m.answer("Не удалось собрать архив, подробности в логе сервера.")

    @r.message(Command("final"))
    async def _final(m: Message, command: CommandObject):
        uid = m.from_user.id

        async def go():
            await m.answer("Делаю финал (дороже и дольше)…")
            await run_final(app, m, uid, (command.args or "").strip())
        await exclusive(uid, m, go)

    @r.message(Command("use"))
    async def _use(m: Message, command: CommandObject):
        vid = (command.args or "").strip()
        if not valid_id(vid) or not app.store.path(vid):
            await m.answer("Формат: /use ID (вариант должен существовать)."); return
        app.source[m.from_user.id] = vid
        await m.answer(f"Основа: {vid}. Следующие /window /decor /furniture правят этот вариант. Вернуться к пустой комнате: /base")

    @r.message(Command("base"))
    async def _base(m: Message):
        app.source.pop(m.from_user.id, None)
        await m.answer("Основа: пустая комната.")

    @r.message(Command("batch"))
    async def _batch(m: Message, command: CommandObject):
        uid = m.from_user.id
        parts = (command.args or "").split()
        try:
            n = int(parts[0]) if parts else 0
        except ValueError:
            n = 0
        if not 1 <= n <= app.s.max_batch:
            await m.answer(f"Формат: /batch N [стиль] (N от 1 до {app.s.max_batch})"); return
        if uid in app.busy:
            await m.answer("Предыдущий запрос ещё выполняется."); return
        app.busy.add(uid)
        try:
            await m.answer(f"Генерирую {n} вариантов…")
            for _ in range(n):
                if not await run_one(app, m, uid, parts[1] if len(parts) > 1 else None):
                    break
        finally:
            app.busy.discard(uid)

    @r.message(Command("gallery"))
    async def _gallery(m: Message):
        rows = app.store.recent(10)
        await m.answer("\n".join(f"`{x['id']}` · {x.get('title', '?')} · {x.get('scores', '')}" for x in rows) or "Пока пусто.", parse_mode="Markdown")

    @r.message(Command("get"))
    async def _get(m: Message, command: CommandObject):
        vid = (command.args or "").strip()
        p = app.store.path(vid) if valid_id(vid) else None
        if not p:
            await m.answer("Не найден. Формат: /get ID"); return
        await m.answer_document(BufferedInputFile(p.read_bytes(), f"room_{vid}.png"))

    async def approve(vid: str, reply):
        if not valid_id(vid) or not app.store.path(vid):
            await reply("Вариант не найден."); return
        try:
            dst = app.store.approve(vid)
        except OSError:
            log.exception("approve"); await reply("Не удалось сохранить (ошибка диска), см. лог."); return
        await reply(f"Утверждено: {dst.name}" + ("\nВ игру: /publish " + vid if app.s.publish_path else ""))

    @r.message(Command("approve"))
    async def _approve(m: Message, command: CommandObject):
        await approve((command.args or "").strip(), m.answer)

    @r.message(Command("publish"))
    async def _publish(m: Message, command: CommandObject):
        vid = (command.args or "").strip()
        if not app.s.publish_path:
            await m.answer("PUBLISH_PATH не настроен."); return
        if not valid_id(vid) or not app.store.path(vid):
            await m.answer("Формат: /publish ID (вариант должен существовать)."); return
        try:
            backup = app.store.publish(vid, app.s.publish_path)
        except OSError:
            log.exception("publish"); await m.answer("Не удалось опубликовать (права/диск), см. лог."); return
        await m.answer(f"Опубликовано: {app.s.publish_path.name}" + (f"\nПрежний файл сохранён: {backup.name}" if backup else ""))

    @r.callback_query(F.data.startswith("ok:"))
    async def _ok(c: CallbackQuery):
        await c.answer("Утверждаю…")
        if c.message is None:
            return
        await approve(c.data[3:], c.message.answer)

    @r.callback_query(F.data.startswith("use:"))
    async def _use_cb(c: CallbackQuery):
        vid = c.data[4:]
        if not valid_id(vid) or not app.store.path(vid):
            await c.answer("Не найден"); return
        app.source[c.from_user.id] = vid
        await c.answer(f"Основа: {vid}", show_alert=False)
        if c.message:
            await c.message.answer(f"Основа: {vid}. Теперь /window, /decor, /furniture правят этот вариант. /base — сбросить.")

    @r.callback_query(F.data.startswith("view:"))
    async def _view_cb(c: CallbackQuery):
        await c.answer("Примеряю…")
        if c.message:
            await send_sheet(app, c.message, c.data[5:])

    @r.callback_query(F.data.startswith("fin:"))
    async def _fin_cb(c: CallbackQuery):
        uid = c.from_user.id
        await c.answer("Делаю финал…")
        if c.message:
            async def go():
                await run_final(app, c.message, uid, c.data[4:])
            await exclusive(uid, c.message, go)

    @r.callback_query(F.data.startswith("more:"))
    async def _more(c: CallbackQuery):
        uid = c.from_user.id
        await c.answer()
        if c.message is None:
            return
        if uid in app.busy:
            await c.message.answer("Предыдущий запрос ещё выполняется."); return
        app.busy.add(uid)
        try:
            await run_one(app, c.message, uid, c.data[5:])
        finally:
            app.busy.discard(uid)

    return r


async def amain() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    logging.getLogger("httpx").setLevel(logging.WARNING)   # httpx пишет URL запросов — не засоряем лог
    s = Settings.from_env()
    app = App(s)
    bot = Bot(s.bot_token)
    dp = Dispatcher()
    dp.include_router(build_router(app))
    log.info("бот запущен, провайдер=%s, пользователей в allowlist: %d", s.provider, len(s.allowed_user_ids))
    async def send(uid: int, path, caption: str):
        await bot.send_photo(uid, FSInputFile(path), caption=caption)

    fresh = asyncio.create_task(news.deliver(send, s.allowed_user_ids, s.data_dir))   # новые готовые комнаты приходят сами
    try:
        await dp.start_polling(bot)
    finally:
        fresh.cancel()
        await app.pipe.provider.aclose()
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(amain())
