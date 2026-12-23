import json
from pathlib import Path

from roombot import news

ROOMS = Path(__file__).resolve().parents[2] / "art" / "rooms"
DATA = json.loads((ROOMS / "layouts.json").read_text("utf-8")); ITEMS = {i["id"]: i for i in DATA["items"]}


def test_slots_five_in_garage_three_in_rooms():
    for name, room in DATA["rooms"].items():
        bays = [f for f in room["floor"] if f["id"].startswith("bay")]; rigs = [f for f in room["floor"] if f["id"].startswith(("rig_", "miner_"))]
        assert len(bays) + len(rigs) == (5 if name == "garage" else 3), name
        assert "starter" not in room or room["starter"] in {b["key"] for b in bays}
        assert all(r in ITEMS for r in room["rig"])


def test_every_file_of_every_room_exists():
    for room in DATA["rooms"].values():
        used = {q["id"] for k in ("wall", "floor", "top") for q in room[k]} | set(room["rig"])
        files = [*([room["empty"]] if "empty" in room else []), *([room["front"]] if "front" in room else []), *(ITEMS[i]["image"] for i in used), *(ITEMS[i]["shadow"]["image"] for i in used if "shadow" in ITEMS[i])]
        assert all((ROOMS / f).is_file() for f in files)


def test_studio_is_furnished_and_everything_has_variants():
    kinds = {k["id"] for k in DATA["kinds"]}; shop = [i for i in DATA["items"] if "kind" in i]; studio = DATA["rooms"]["studio"]
    assert set(DATA["rooms"]) == {"studio", "garage"} and all(i["kind"] in kinds and i["stars"] > 0 for i in shop)
    assert {ITEMS[f["id"]].get("kind") for f in studio["floor"]} >= {"sofa", "tv", "kitchen", "fridge", "bed", "desk"}
    for kind in ("sofa", "tv", "kitchen", "fridge", "bed", "desk", "rug", "window"):
        assert len([i for i in shop if i["kind"] == kind]) >= 3, kind
    for part in ("wall", "floor"):
        looks = DATA["looks"][part]; assert len(looks) >= 5 and studio["shell"][part] in {l["id"] for l in looks}
        assert all((ROOMS / l["image"]).is_file() for l in looks)
    assert all((ROOMS / i["image"]).is_file() and ("shadow" not in i or (ROOMS / i["shadow"]["image"]).is_file()) for i in shop)


def test_bot_sends_garage_pictures():
    assert {"garage.jpg", "garage_sport.jpg"} <= {p.name for p, _ in news.pictures()}


def test_garage_things_keep_their_size_when_they_are_in_the_shop():
    for f in DATA["rooms"]["garage"]["floor"]:
        it = ITEMS[f["id"]]
        if f["id"] == "desk_garage":
            assert "kind" in it and round(it["width"] * 2 / 3) == 178
        else:
            assert "kind" not in it, f["id"]
