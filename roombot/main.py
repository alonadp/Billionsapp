"""Telegram-бот: генерация вариантов дизайна пустой комнаты с зафиксированной геометрией.
Запуск: python -m roombot.main  (из корня репозитория)."""
from __future__ import annotations

import asyncio
import logging

from aiogram import Bot, Dispatcher, F, Router
from aiogram.filters import Command, CommandObject
from aiogram.types import BufferedInputFile, CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message

from .config import Settings
from .pipeline import GeometryRejected, RoomPipeline, preview_jpeg
from .providers import ProviderError, make_provider
from .storage import Quota, QuotaExceeded, Store, valid_id
from .styles import BY_ID, EDIT_KINDS, PRESETS, resolve

log = logging.getLogger("roombot")

HELP = (
    "Генератор комнаты. Геометрия зафиксирована. Всё сначала делается ЧЕРНОВИКОМ (дёшево), финал — после твоего одобрения.\n\n"
    "Основа — пустая комната или вариант, который ты выбрала (/use ID, вернуться: /base).\n"
    "/room [стиль|random] — новый дизайн стен/пола/света на пустой комнате\n"
    "/window описание — вид из окна\n/decor описание — украшения\n/furniture описание — ОДНА вещь мебели\n"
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


def kb(vid: str, style_id: str | None, final: bool) -> InlineKeyboardMarkup:
    row1 = [InlineKeyboardButton(text="✅ Утвердить", callback_data=f"ok:{vid}")]
    if not final:
        row1.append(InlineKeyboardButton(text="✨ В финал", callback_data=f"fin:{vid}"))
    row2 = [InlineKeyboardButton(text="➡️ Взять как основу", callback_data=f"use:{vid}")]
    if style_id:
        row2.append(InlineKeyboardButton(text="🔁 Ещё в этом стиле", callback_data=f"more:{style_id}"))
    return InlineKeyboardMarkup(inline_keyboard=[row1, row2])


async def run_job(app: App, msg: Message, uid: int, job) -> bool:
    """job(charge, quality) -> Result. Единая обработка ошибок и квоты для всех видов генерации."""
    try:
        res = await job()
        meta = app.store.meta(res.id)
        final = meta.get("quality") == "final"
        cap = (f"{'ФИНАЛ' if final else 'Черновик'} · {res.style.title} · id {res.id}\nпопыток: {res.attempts} · {res.verdict.short()}"
               f"\nоснова: {meta.get('source') or 'пустая комната'}")
        sid = (res.style.id if res.style.id in BY_ID else "random") if meta.get("kind") == "style" else None
        await msg.answer_photo(BufferedInputFile(preview_jpeg(res.png), "room.jpg"), caption=cap, reply_markup=kb(res.id, sid, final))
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

    @r.message(Command("styles"))
    async def _styles(m: Message):
        await m.answer("\n".join(f"`{s.id}` — {s.title}" for s in PRESETS) + "\n`random` — случайный микс", parse_mode="Markdown")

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
    try:
        await dp.start_polling(bot)
    finally:
        await app.pipe.provider.aclose()
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(amain())
