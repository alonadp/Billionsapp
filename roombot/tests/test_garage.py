import json
from pathlib import Path

from roombot import news

ROOMS = Path(__file__).resolve().parents[2] / "art" / "rooms"
DATA = json.loads((ROOMS / "layouts.json").read_text("utf-8")); ITEMS = {i["id"]: i for i in DATA["items"]}


def test_slots_five_in_garage_three_in_rooms():
    for name, room in DATA["rooms"].items():
        bays = [f for f in room["floor"] if f["id"].startswith("bay")]; rigs = [f for f in room["floor"] if f["id"].startswith(("rig_", "miner_"))]
        assert len(bays) + len(rigs) == (5 if name == "garage" else 3), name
        assert all(r in ITEMS for r in room["rig"])


def test_every_file_of_every_room_exists():
    for room in DATA["rooms"].values():
        used = {q["id"] for k in ("wall", "floor", "top") for q in room[k]} | set(room["rig"])
        files = [room["empty"], *([room["front"]] if "front" in room else []), *(ITEMS[i]["image"] for i in used), *(ITEMS[i]["shadow"]["image"] for i in used if "shadow" in ITEMS[i])]
        assert all((ROOMS / f).is_file() for f in files)


def test_bot_sends_garage_pictures():
    assert {"garage.jpg", "garage_sport.jpg"} <= {p.name for p, _ in news.pictures()}
