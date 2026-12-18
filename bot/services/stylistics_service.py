"""Stylistics mode: choose the words that fit a sentence. Curated content, no AI."""
from __future__ import annotations

import random
from datetime import datetime, timedelta, timezone

from bot.services import mongo_service
from bot.services.stylistics_content import ITEMS, ITEMS_BY_ID, LEVELS

SESSION_SIZE = 6
REPEATS = 2
# Days until a sentence returns after the 1st, 2nd and 3rd correct answer in a row.
# One more correct answer and it is learned.
INTERVALS = (3, 10, 30)
DEFAULT_LEVEL = "B1"


def normalize_level(*candidates) -> str:
    """First valid level; the profile value "A2-B2" (mixed) falls back to B1."""
    return next((c for c in candidates if isinstance(c, str) and c in LEVELS), DEFAULT_LEVEL)


def _utc(value: datetime) -> datetime:
    """Mongo returns naive UTC datetimes."""
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


def is_correct(item: dict, words) -> bool:
    return words == item["right"]


def serialize_item(item: dict, lang: str) -> dict:
    """Item in one interface language; words are shuffled so order gives no hint."""
    words = [
        {"word": word, "translation": values[lang][0], "note": values[lang][1]}
        for word, values in item["words"].items()
    ]
    random.shuffle(words)
    return {
        "id": item["id"], "scene": item["scene"], "text": item["text"].split("___"),
        "right": item["right"], "translation": item["translation"][lang], "words": words,
    }


def choose_items(level: str, progress: dict[str, dict], now: datetime) -> list[dict]:
    """A round: every mistake, up to REPEATS due sentences, the rest new.

    Without new sentences the round is filled with repeats, the earliest due first;
    learned ones come back only when nothing else is left.
    """
    mistakes, due, new, waiting, learned = [], [], [], [], []
    for item in ITEMS:
        if item["level"] != level:
            continue
        seen = progress.get(item["id"])
        if seen is None:
            new.append(item)
        elif not seen["streak"]:
            mistakes.append(item)
        elif seen["streak"] > len(INTERVALS):
            learned.append(item)
        else:
            (due if _utc(seen["due_at"]) <= now else waiting).append(item)

    for group in (mistakes, due, waiting, learned):
        group.sort(key=lambda item: _utc(progress[item["id"]]["due_at"]))
    repeats = max(0, REPEATS - len(mistakes))
    first = mistakes + due[:repeats]
    # Prefer pictures that are not in the round yet.
    scenes = {item["scene"] for item in first}
    new.sort(key=lambda item: item["scene"] in scenes)
    return (first + new + due[repeats:] + waiting + learned)[:SESSION_SIZE]


def level_stats(progress: dict[str, dict]) -> dict[str, dict]:
    return {
        level: {
            "total": sum(item["level"] == level for item in ITEMS),
            "known": sum(item["level"] == level and progress.get(item["id"], {}).get("streak", 0) > 0 for item in ITEMS),
        }
        for level in LEVELS
    }


async def load_progress(user_id: int) -> dict[str, dict]:
    cursor = mongo_service.db().stylistics_progress.find({"user_id": user_id})
    return {doc["item_id"]: doc async for doc in cursor}


async def get_session(user_id: int, requested_level) -> dict:
    """Cards for the level; an explicitly chosen level is remembered for next time."""
    users = mongo_service.db().users
    user = await users.find_one(
        {"telegram_id": user_id},
        {"interface_language": 1, "difficulty_level": 1, "stylistics_level": 1},
    ) or {}
    level = normalize_level(requested_level, user.get("stylistics_level"), user.get("difficulty_level"))
    if requested_level == level and user.get("stylistics_level") != level:
        await users.update_one({"telegram_id": user_id}, {"$set": {"stylistics_level": level}})
    lang = "ru" if user.get("interface_language") == "ru" else "uk"
    progress = await load_progress(user_id)
    return {
        "lang": lang, "level": level, "levels": level_stats(progress),
        "items": [serialize_item(item, lang) for item in choose_items(level, progress, datetime.now(timezone.utc))],
    }


async def save_answer(user_id: int, item_id, words) -> bool | None:
    """Store the first attempt of a round. None means an unknown sentence."""
    item = ITEMS_BY_ID.get(item_id) if isinstance(item_id, str) else None
    if item is None:
        return None
    correct = is_correct(item, words)
    key = {"user_id": user_id, "item_id": item["id"]}
    now = datetime.now(timezone.utc)
    collection = mongo_service.db().stylistics_progress
    seen = await collection.find_one(key)
    change = {}
    if not correct:
        change = {"streak": 0, "due_at": now}
    # A correct answer ahead of schedule is extra practice and changes nothing.
    elif seen is None or _utc(seen["due_at"]) <= now:
        streak = (seen["streak"] if seen else 0) + 1
        change = {"streak": streak, "due_at": now + timedelta(days=INTERVALS[min(streak, len(INTERVALS)) - 1])}
    await collection.update_one(
        key,
        {"$set": {**change, "answered_at": now}, "$inc": {"attempts": 1, "mistakes": 0 if correct else 1}},
        upsert=True,
    )
    return correct
