"""Настройки из переменных окружения (или файла .env рядом с запуском)."""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path


def _load_dotenv(path: str = ".env") -> None:
    p = Path(path)
    if not p.is_file():
        return
    for line in p.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        v = v.strip()
        if v[:1] not in "\"'" and " #" in v:
            v = v.split(" #", 1)[0].strip()        # инлайн-комментарий
        os.environ.setdefault(k.strip(), v.strip('"').strip("'"))


def _ids(raw: str) -> frozenset[int]:
    out = set()
    for part in raw.replace(";", ",").split(","):
        part = part.strip()
        if part:
            out.add(int(part))  # ValueError при мусоре — лучше упасть на старте
    return frozenset(out)


@dataclass(frozen=True)
class Settings:
    bot_token: str = field(repr=False)
    allowed_user_ids: frozenset[int]
    provider: str = "gemini"                      # fal | gemini | openai | cloudflare
    gemini_api_key: str = field(default="", repr=False)
    gemini_model: str = "gemini-2.5-flash-image"  # ПРОВЕРЬТЕ актуальное имя модели в документации провайдера
    gemini_model_final: str = ""                  # модель для финала; пусто = та же, что для черновиков
    openai_api_key: str = field(default="", repr=False)
    openai_model: str = "gpt-image-1"
    openai_quality: str = "high"                  # качество ФИНАЛА
    openai_quality_draft: str = "low"             # качество черновика (самое дешёвое)
    fal_key: str = field(default="", repr=False)
    fal_model: str = "blackforestlabs/flux-3/klein/edit-image"      # черновик
    fal_model_final: str = "blackforestlabs/flux-3/edit-image"     # финал
    cf_account_id: str = field(default="", repr=False)
    cf_api_token: str = field(default="", repr=False)
    cf_model: str = "@cf/black-forest-labs/flux-2-klein-4b"
    cf_model_final: str = "@cf/black-forest-labs/flux-2-klein-9b"   # сильнее, но съедает заметно больше дневного лимита
    base_image: Path = Path("roombot/base/room_base.png")
    data_dir: Path = Path("roombot_data")
    publish_path: Path | None = None              # если задан — /approve копирует сюда (напр. assets/layers/shell.png)
    max_attempts: int = 3                         # попыток на один вариант (каждая = платный вызов API)
    daily_limit_per_user: int = 40                # ПЛАТНЫХ вызовов API в сутки на пользователя (каждая попытка и повтор считаются)
    daily_limit_global: int = 200                 # предохранитель по общему расходу
    max_batch: int = 6
    concurrency: int = 2                          # одновременных обращений к API
    request_timeout: float = 150.0
    # пороги проверки геометрии (калибруются на реальных результатах — см. README)
    max_outside: float = 0.02                     # доля «рёбер» вне комнаты (отсветы неона на фоне допустимы)
    min_corr: float = 0.35                        # общее сходство: отсекает «другую комнату»; сдвиг меряется отдельно
    min_corr_edit: float = 0.3                    # то же для правок «мебель/декор/вид из окна»
    final_cost: int = 3                           # во сколько вызовов квоты оценивается финальный (дорогой) запрос
    keep_rejected: bool = False                   # сохранять забракованные кадры для отладки

    @classmethod
    def from_env(cls) -> "Settings":
        _load_dotenv()
        g = os.environ.get
        token = g("BOT_TOKEN", "")
        ids = _ids(g("ALLOWED_USER_IDS", ""))
        if not token:
            raise SystemExit("BOT_TOKEN не задан")
        if not ids:
            raise SystemExit("ALLOWED_USER_IDS пуст: бот тратит деньги на API, открытый доступ запрещён")
        s = cls(
            bot_token=token, allowed_user_ids=ids, provider=g("PROVIDER", "gemini").lower(),
            gemini_api_key=g("GEMINI_API_KEY", ""), gemini_model=g("GEMINI_MODEL", cls.gemini_model), gemini_model_final=g("GEMINI_MODEL_FINAL", ""),
            openai_api_key=g("OPENAI_API_KEY", ""), openai_model=g("OPENAI_MODEL", cls.openai_model),
            openai_quality=g("OPENAI_QUALITY", cls.openai_quality), openai_quality_draft=g("OPENAI_QUALITY_DRAFT", cls.openai_quality_draft),
            fal_key=g("FAL_KEY", "").strip(), fal_model=g("FAL_MODEL", cls.fal_model), fal_model_final=g("FAL_MODEL_FINAL", cls.fal_model_final),
            cf_account_id=g("CF_ACCOUNT_ID", "").strip(), cf_api_token=g("CF_API_TOKEN", "").strip(),
            cf_model=g("CF_MODEL", cls.cf_model), cf_model_final=g("CF_MODEL_FINAL", cls.cf_model_final),
            base_image=Path(g("BASE_IMAGE", str(cls.base_image))), data_dir=Path(g("DATA_DIR", str(cls.data_dir))),
            publish_path=Path(g("PUBLISH_PATH")) if g("PUBLISH_PATH") else None,
            max_attempts=int(g("MAX_ATTEMPTS", cls.max_attempts)), daily_limit_per_user=int(g("DAILY_LIMIT_PER_USER", cls.daily_limit_per_user)),
            daily_limit_global=int(g("DAILY_LIMIT_GLOBAL", cls.daily_limit_global)), max_batch=int(g("MAX_BATCH", cls.max_batch)),
            concurrency=int(g("CONCURRENCY", cls.concurrency)), request_timeout=float(g("REQUEST_TIMEOUT", cls.request_timeout)),
            max_outside=float(g("MAX_OUTSIDE", cls.max_outside)),
            min_corr=float(g("MIN_CORR", cls.min_corr)), min_corr_edit=float(g("MIN_CORR_EDIT", cls.min_corr_edit)), final_cost=int(g("FINAL_COST", cls.final_cost)), keep_rejected=g("KEEP_REJECTED", "0") == "1",
        )
        key = {"gemini": s.gemini_api_key, "openai": s.openai_api_key, "fal": s.fal_key, "cloudflare": s.cf_api_token and s.cf_account_id}.get(s.provider)
        if key is None:
            raise SystemExit(f"неизвестный PROVIDER={s.provider!r} (fal | gemini | openai | cloudflare)")
        if not key:
            raise SystemExit(f"ключ API для провайдера {s.provider} не задан" + (" (нужны CF_API_TOKEN и CF_ACCOUNT_ID)" if s.provider == "cloudflare" else ""))
        return s
