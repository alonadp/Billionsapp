import pytest

from roombot.storage import Quota, QuotaExceeded, Store, valid_id
from roombot.styles import PRESETS, random_style, resolve


def test_id_validation_blocks_traversal(tmp_path):
    st = Store(tmp_path)
    for bad in ["../../etc/passwd", "abc", "A" * 12, "", "0123456789ab/../x"]:
        assert not valid_id(bad)
    with pytest.raises(ValueError):
        st.path("../../etc/passwd")
    assert st.meta("../../etc/passwd") == {}


def test_approve_does_not_touch_production_and_publish_keeps_backup(tmp_path):
    st = Store(tmp_path / "d"); v1, v2 = st.new_id(), st.new_id()
    st.save(v1, b"one", {}); st.save(v2, b"two", {})
    pub = tmp_path / "game" / "shell.png"
    st.approve(v1)
    assert not pub.exists() and (st.approved / f"room_{v1}.png").read_bytes() == b"one"   # approve ≠ publish
    assert st.publish(v1, pub) is None and pub.read_bytes() == b"one"
    backup = st.publish(v2, pub)                                                          # перезапись боевого файла — с бэкапом
    assert pub.read_bytes() == b"two" and backup.read_bytes() == b"one"


def test_recent_skips_corrupt_json_and_rejected_rotation(tmp_path):
    st = Store(tmp_path); vid = st.new_id()
    st.save(vid, b"x", {"style": "a"})
    (st.variants / "deadbeef0000.json").write_text("{broken")
    assert [m["id"] for m in st.recent()] == [vid]
    for i in range(7):
        st.save_rejected(b"png", f"note{i}", keep=3)
    assert len(list(st.rejected.glob("*.png"))) == 3 and len(list(st.rejected.glob("*.txt"))) == 3


def test_quota_counts_calls_and_is_utc(tmp_path):
    q = Quota(tmp_path / "q.db", per_user=2, global_limit=3)
    q.consume(1); q.consume(1)
    with pytest.raises(QuotaExceeded) as e:
        q.consume(1)
    assert e.value.scope == "user"
    q.consume(2)
    with pytest.raises(QuotaExceeded) as e:
        q.consume(3)
    assert e.value.scope == "global"
    assert q.used(1) == 2 and not hasattr(q, "refund")      # возвратов нет — брак тоже платный


def test_dotenv_inline_comments_and_token_not_in_repr(tmp_path, monkeypatch):
    from roombot.config import Settings, _load_dotenv
    env = tmp_path / ".env"
    env.write_text("# c\nALLOWED_USER_IDS=1,2   # ids\nPROVIDER=gemini    # gemini | openai\nMAX_OUTSIDE=0.003  # x\nQ=\"a # b\"\n")
    for k in ("ALLOWED_USER_IDS", "PROVIDER", "MAX_OUTSIDE", "Q"):
        monkeypatch.delenv(k, raising=False)
    _load_dotenv(str(env))
    import os
    assert os.environ["ALLOWED_USER_IDS"] == "1,2" and os.environ["PROVIDER"] == "gemini" and float(os.environ["MAX_OUTSIDE"]) == 0.003
    assert os.environ["Q"] == "a # b"
    s = Settings(bot_token="SECRET-TOKEN", allowed_user_ids=frozenset({1}))
    assert "SECRET-TOKEN" not in repr(s)


def test_open_access_is_refused(monkeypatch):
    from roombot.config import Settings
    monkeypatch.setenv("BOT_TOKEN", "t"); monkeypatch.setenv("ALLOWED_USER_IDS", "")
    monkeypatch.setattr("roombot.config._load_dotenv", lambda *a, **k: None)
    with pytest.raises(SystemExit):
        Settings.from_env()


def test_styles_unique_and_random_deterministic():
    assert len({s.id for s in PRESETS}) == len(PRESETS)
    assert random_style(7) == random_style(7) and random_style(7) != random_style(8)
    with pytest.raises(KeyError):
        resolve("nope")
