"""Готовые комнаты из репозитория (art/rooms): бот сам присылает новые после обновления, /rooms — прислать ещё раз."""
from __future__ import annotations

import hashlib
import json
import logging
from pathlib import Path

ROOMS = Path(__file__).resolve().parent.parent / "art" / "rooms"
log = logging.getLogger("roombot")


def pictures(folder: Path = ROOMS) -> list[tuple[Path, str]]:
    """[(файл, подпись)] по списку rooms.json; чего нет на диске — пропускаем."""
    try:
        rows = json.loads((folder / "rooms.json").read_text("utf-8"))
    except (OSError, ValueError):
        return []
    return [(folder / Path(r["file"]).name, r["caption"]) for r in rows if (folder / Path(r["file"]).name).is_file()]


async def deliver(send, users, data_dir: Path, folder: Path = ROOMS) -> int:
    """Прислать каждому пользователю картинки, которых он ещё не видел. send(uid, путь, подпись). Возвращает, сколько отправлено."""
    memo = data_dir / "rooms_sent.json"
    try:
        seen = json.loads(memo.read_text("utf-8"))
    except (OSError, ValueError):
        seen = {}
    n = 0
    for path, caption in pictures(folder):
        h = hashlib.sha256(path.read_bytes()).hexdigest()[:16]
        for uid in sorted(users):
            mine = seen.setdefault(str(uid), [])
            if h in mine:
                continue
            try:
                await send(uid, path, caption)
            except Exception as e:      # бот не должен падать из-за одной картинки; пришлёт при следующем запуске
                log.warning("комната не отправлена: %s", type(e).__name__); continue
            mine.append(h); n += 1; data_dir.mkdir(parents=True, exist_ok=True); memo.write_text(json.dumps(seen), "utf-8")
    return n
