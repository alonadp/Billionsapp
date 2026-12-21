"""Файловое хранилище вариантов и суточные квоты (SQLite)."""
from __future__ import annotations

import json
import re
import shutil
import sqlite3
import threading
import time
import uuid
from datetime import date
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

    def path(self, vid: str) -> Path | None:
        p = self._png(vid)
        return p if p.is_file() else None

    def meta(self, vid: str) -> dict:
        p = self.variants / f"{vid}.json"
        return json.loads(p.read_text("utf-8")) if valid_id(vid) and p.is_file() else {}

    def recent(self, n: int = 10) -> list[dict]:
        files = sorted(self.variants.glob("*.json"), key=lambda f: f.stat().st_mtime, reverse=True)[:n]
        return [json.loads(f.read_text("utf-8")) for f in files]

    def approve(self, vid: str, publish_to: Path | None = None) -> Path:
        src = self.path(vid)
        if not src:
            raise FileNotFoundError(vid)
        dst = self.approved / f"room_{vid}.png"
        shutil.copyfile(src, dst)
        if publish_to:
            publish_to.parent.mkdir(parents=True, exist_ok=True)
            tmp = publish_to.with_suffix(".tmp")
            shutil.copyfile(src, tmp); tmp.replace(publish_to)
        return dst

    def save_rejected(self, png: bytes, note: str) -> None:
        (self.rejected / f"{int(time.time())}_{uuid.uuid4().hex[:6]}.png").write_bytes(png)


class QuotaExceeded(Exception):
    def __init__(self, scope: str):
        super().__init__(scope); self.scope = scope


class Quota:
    """Счётчик запросов по суткам (UTC). Потокобезопасный; операции мгновенные, блокировка event loop незаметна."""

    def __init__(self, db: Path, per_user: int, global_limit: int):
        self._db = sqlite3.connect(str(db), check_same_thread=False, isolation_level=None)
        self._lock = threading.Lock()
        self._per_user, self._global = per_user, global_limit
        self._db.execute("CREATE TABLE IF NOT EXISTS usage(day TEXT, user INTEGER, n INTEGER, PRIMARY KEY(day, user))")

    @staticmethod
    def _today() -> str:
        return date.today().isoformat()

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

    def refund(self, user: int, n: int = 1) -> None:
        with self._lock:
            self._db.execute("UPDATE usage SET n=MAX(0,n-?) WHERE day=? AND user=?", (n, self._today(), user))
