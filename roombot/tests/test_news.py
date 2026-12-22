import asyncio
import json

from roombot import news


def _folder(tmp_path):
    d = tmp_path / "rooms"; d.mkdir(); (d / "a.jpg").write_bytes(b"1"); (d / "b.jpg").write_bytes(b"2")
    (d / "rooms.json").write_text(json.dumps([{"file": "a.jpg", "caption": "A"}, {"file": "../b.jpg", "caption": "B"}, {"file": "no.jpg", "caption": "-"}]))
    return d


def test_new_rooms_are_sent_once_and_failures_are_retried(tmp_path):
    d = _folder(tmp_path); got = []; broken = {2}

    async def send(uid, path, caption):
        if uid in broken:
            raise RuntimeError("нет связи")
        got.append((uid, path.name, caption))

    run = lambda: asyncio.run(news.deliver(send, {1, 2}, tmp_path / "data", d))
    assert run() == 2 and got == [(1, "a.jpg", "A"), (1, "b.jpg", "B")]
    broken.clear(); assert run() == 2 and run() == 0
    (d / "a.jpg").write_bytes(b"new"); assert run() == 2


def test_nothing_to_send_is_fine(tmp_path):
    assert news.pictures(tmp_path) == []


def test_repository_rooms_are_complete():
    rows = json.loads((news.ROOMS / "rooms.json").read_text("utf-8"))
    assert len(news.pictures()) == len(rows) >= 3 and all(p.stat().st_size < 9_000_000 and len(c) < 1000 for p, c in news.pictures())
