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


def test_approve_and_publish(tmp_path):
    st = Store(tmp_path / "d"); vid = st.new_id()
    st.save(vid, b"\x89PNGfake", {"style": "x"})
    pub = tmp_path / "game" / "shell.png"
    st.approve(vid, pub)
    assert pub.read_bytes() == b"\x89PNGfake" and (st.approved / f"room_{vid}.png").exists()


def test_quota_limits_and_refund(tmp_path):
    q = Quota(tmp_path / "q.db", per_user=2, global_limit=3)
    q.consume(1); q.consume(1)
    with pytest.raises(QuotaExceeded) as e:
        q.consume(1)
    assert e.value.scope == "user"
    q.consume(2)
    with pytest.raises(QuotaExceeded) as e:
        q.consume(3)
    assert e.value.scope == "global"
    q.refund(1); q.consume(1)           # возврат освобождает слот
    assert q.used(1) == 2


def test_styles_unique_and_random_deterministic():
    assert len({s.id for s in PRESETS}) == len(PRESETS)
    assert random_style(7) == random_style(7) and random_style(7) != random_style(8)
    with pytest.raises(KeyError):
        resolve("nope")
