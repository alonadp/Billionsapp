"""Файловое хранилище вариантов и суточные квоты (SQLite)."""
from __future__ import annotations

import json
import re
import shutil
import sqlite3
import threading
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

_ID = re.compile(r"^[0-9a-f]{12}$")


def valid_id(v: str) -> bool:
    return bool(_ID.fullmatch(v or ""))


class Store:
    def __init__(self, root: Path):
        self.root = Path(root)
        self.variants = self.root / "variants"
        self.approved = self.root / "approved"
        self.rejected = self.root / "rejected"
        self.backups = self.root / "backups"
        for d in (self.variants, self.approved, self.rejected):
            d.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def new_id() -> str:
        return uuid.uuid4().hex[:12]

    def _png(self, vid: str) -> Path:
        if not valid_id(vid):
            raise ValueError("некорректный id")
        return self.variants / f"{vid}.png"

    def save(self, vid: str, png: bytes, meta: dict) -> Path:
        p = self._png(vid)
        tmp = p.with_suffix(".tmp")
        tmp.write_bytes(png); tmp.replace(p)                      # атомарная запись
        (self.variants / f"{vid}.json").write_text(json.dumps({**meta, "id": vid, "ts": time.time()}, ensure_ascii=False, indent=1), "utf-8")
        return p

    def save_meta(self, vid: str, meta: dict) -> None:
        if not valid_id(vid):
            raise ValueError("некорректный id")
        p = self.variants / f"{vid}.json"; tmp = p.with_suffix(".jtmp")
        tmp.write_text(json.dumps(meta, ensure_ascii=False, indent=1), "utf-8"); tmp.replace(p)

    def path(self, vid: str) -> Path | None:
        p = self._png(vid)
        return p if p.is_file() else None

    def meta(self, vid: str) -> dict:
        p = self.variants / f"{vid}.json"
        return json.loads(p.read_text("utf-8")) if valid_id(vid) and p.is_file() else {}

    def recent(self, n: int = 10) -> list[dict]:
        out = []
        for f in sorted(self.variants.glob("*.json"), key=lambda f: f.stat().st_mtime, reverse=True):
            try:
                out.append(json.loads(f.read_text("utf-8")))
            except (OSError, ValueError):
                continue                      # битый/недописанный json не ломает галерею
            if len(out) >= n:
                break
        return out

    def is_approved(self, vid: str) -> bool:
        return (self.approved / f"room_{vid}.png").is_file()

    def best_for_style(self, style_id: str) -> str | None:
        """Какой вариант представляет интерьер в коллекции: утверждённый важнее, потом финал, потом свежий."""
        found = [m for m in self.recent(10 ** 6) if m.get("style") == style_id and m.get("kind", "style") in ("style", "refine")
                 and valid_id(str(m.get("id"))) and self.path(m["id"])]
        return max(found, key=lambda m: (self.is_approved(m["id"]), m.get("quality") == "final", m.get("ts", 0)))["id"] if found else None

    def best_by_slug(self) -> dict[str, dict]:
        """Лучший вариант каждой позиции каталога: утверждённый, потом финал, потом свежий."""
        out: dict[str, tuple] = {}
        for m in self.recent(10 ** 6):
            slug, vid = m.get("slug"), str(m.get("id"))
            if slug and valid_id(vid) and self.path(vid):
                rank = (self.is_approved(vid), m.get("quality") == "final", m.get("ts", 0))
                if slug not in out or rank > out[slug][0]:
                    out[slug] = (rank, m)
        return {k: v[1] for k, v in out.items()}

    def approved_windows(self) -> list[dict]:
        return [m for m in self.recent(10 ** 6) if m.get("kind") == "window" and valid_id(str(m.get("id"))) and self.is_approved(m["id"])]

    def approve(self, vid: str) -> Path:
        """Безопасно: копия в approved/. Боевые файлы игры не трогает."""
        src = self.path(vid)
        if not src:
            raise FileNotFoundError(vid)
        dst = self.approved / f"room_{vid}.png"
        shutil.copyfile(src, dst)
        return dst

    def publish(self, vid: str, target: Path) -> Path | None:
        """Копирует вариант в боевой путь. Прежний файл сохраняется в backups/. Возвращает путь бэкапа."""
        src = self.path(vid)
        if not src:
            raise FileNotFoundError(vid)
        backup = None
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists():
            self.backups.mkdir(parents=True, exist_ok=True)
            backup = self.backups / f"{int(time.time())}_{target.name}"
            shutil.copyfile(target, backup)
        tmp = target.with_suffix(".tmp")
        shutil.copyfile(src, tmp); tmp.replace(target)
        return backup

    def save_rejected(self, png: bytes, note: str, keep: int = 50) -> None:
        stem = f"{int(time.time())}_{uuid.uuid4().hex[:6]}"
        (self.rejected / f"{stem}.png").write_bytes(png)
        (self.rejected / f"{stem}.txt").write_text(note, "utf-8")
        files = sorted(self.rejected.glob("*.png"), key=lambda f: f.stat().st_mtime)
        for old in files[:-keep]:             # ротация: храним последние `keep`
            old.unlink(missing_ok=True); old.with_suffix(".txt").unlink(missing_ok=True)


class QuotaExceeded(Exception):
    def __init__(self, scope: str):
        super().__init__(scope); self.scope = scope


class Quota:
    """Счётчик платных вызовов API по суткам (UTC). Возврата нет: провайдер списывает деньги и за брак.
    Потокобезопасный; операции мгновенные, блокировка event loop незаметна."""

    def __init__(self, db: Path, per_user: int, global_limit: int):
        self._db = sqlite3.connect(str(db), check_same_thread=False, isolation_level=None)
        self._lock = threading.Lock()
        self._per_user, self._global = per_user, global_limit
        self._db.execute("CREATE TABLE IF NOT EXISTS usage(day TEXT, user INTEGER, n INTEGER, PRIMARY KEY(day, user))")

    @staticmethod
    def _today() -> str:
        return datetime.now(timezone.utc).date().isoformat()

    def used(self, user: int) -> int:
        with self._lock:
            r = self._db.execute("SELECT n FROM usage WHERE day=? AND user=?", (self._today(), user)).fetchone()
        return r[0] if r else 0

    def consume(self, user: int, n: int = 1) -> None:
        day = self._today()
        with self._lock:
            self._db.execute("BEGIN IMMEDIATE")
            try:
                total = self._db.execute("SELECT COALESCE(SUM(n),0) FROM usage WHERE day=?", (day,)).fetchone()[0]
                mine = (self._db.execute("SELECT n FROM usage WHERE day=? AND user=?", (day, user)).fetchone() or (0,))[0]
                if mine + n > self._per_user:
                    raise QuotaExceeded("user")
                if total + n > self._global:
                    raise QuotaExceeded("global")
                self._db.execute("INSERT INTO usage(day,user,n) VALUES(?,?,?) ON CONFLICT(day,user) DO UPDATE SET n=n+excluded.n", (day, user, n))
                self._db.execute("COMMIT")
            except BaseException:
                self._db.execute("ROLLBACK"); raise
