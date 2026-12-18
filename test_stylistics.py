"""Stylistics mode: curated sentences, round selection, Mini App API."""
import asyncio
import hashlib
import hmac
import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import urlencode

import pytest
from aiohttp.test_utils import TestClient, TestServer

from bot.config import settings
from bot.services import mongo_service, stylistics_service as service
from bot.services.stylistics_content import ITEMS, LEVELS
from bot.webapp.server import create_webapp_routes

USER_ID = 5
STATIC = Path("bot/webapp/static")


def _items(level):
    return [item for item in ITEMS if item["level"] == level]


def test_content_is_complete():
    assert len({item["id"] for item in ITEMS}) == len(ITEMS)
    for item in ITEMS:
        assert item["text"].count("___") == len(item["right"]), item["id"]
        assert set(item["right"]) < set(item["words"]), item["id"]
        assert len(item["words"]) >= len(item["right"]) + 3, item["id"]
        assert item["translation"]["uk"] and item["translation"]["ru"]
        for word, values in item["words"].items():
            assert word.strip() == word and values["uk"][0] and values["ru"][0], (item["id"], word)
            assert bool(values["uk"][1]) == bool(values["ru"][1]), (item["id"], word)
        assert not re.search("[ыэъё]", str([item["translation"]["uk"], [v["uk"] for v in item["words"].values()]])), item["id"]
        assert not re.search("[іїєґ]", str([item["translation"]["ru"], [v["ru"] for v in item["words"].values()]])), item["id"]


def test_levels_have_enough_sentences_and_use_every_scene():
    assert {level: len(_items(level)) for level in LEVELS} == {"A2": 80, "B1": 100, "B2": 120}
    for level in LEVELS:
        script = (STATIC / f"js/stylistics_scenes_{level.lower()}.js").read_text(encoding="utf-8")
        exported = script.split(f"window.STYLISTICS_SCENES.{level} = {{")[1].split("}")[0]
        assert {item["scene"] for item in _items(level)} == {name.strip() for name in exported.split(",")}
        assert len({item["text"] for item in _items(level)}) == len(_items(level))


def test_level_falls_back_to_profile_then_b1():
    assert service.normalize_level("B2", "A2") == "B2"
    assert service.normalize_level("C9", None, "A2") == "A2"
    assert service.normalize_level(None, None, "A2-B2") == "B1"


NOW = datetime(2026, 12, 18, tzinfo=timezone.utc)


def _seen(streak, days):
    # Mongo returns naive datetimes.
    return {"streak": streak, "due_at": (NOW + timedelta(days=days)).replace(tzinfo=None)}


def _chosen(progress, level="B2"):
    return [item["id"] for item in service.choose_items(level, progress, NOW)]


def test_round_mixes_mistakes_due_repeats_and_new():
    ids = [item["id"] for item in _items("B2")]
    due = {ids[0]: _seen(1, -1), ids[1]: _seen(2, -3), ids[2]: _seen(1, -2), ids[3]: _seen(1, 1), ids[4]: _seen(4, -9)}
    assert _chosen(due) == [ids[1], ids[2], *ids[5:9]]
    assert _chosen({**due, ids[5]: _seen(0, 0)}) == [ids[5], ids[1], *ids[6:10]]
    mistakes = {i: _seen(0, 0) for i in ids[5:9]}
    assert _chosen({**due, **mistakes}) == [*ids[5:11]]


def test_round_without_new_sentences_is_filled_with_repeats():
    ids = [item["id"] for item in _items("B2")]
    progress = {i: _seen(4, 0) for i in ids}
    progress |= {ids[7]: _seen(1, 5), ids[8]: _seen(1, 2), ids[9]: _seen(3, -1)}
    assert _chosen(progress) == [ids[9], ids[8], ids[7], *ids[:3]]


def test_first_rounds_never_repeat_a_picture():
    for level in LEVELS:
        progress = {}
        for _ in range(3):
            chosen = service.choose_items(level, progress, NOW)
            assert len({item["scene"] for item in chosen}) == service.SESSION_SIZE
            progress |= {item["id"]: _seen(1, 3) for item in chosen}


class _Cursor:
    def __init__(self, docs):
        self.docs = docs

    async def __aiter__(self):
        for doc in self.docs:
            yield doc


class _Collection:
    def __init__(self, docs=()):
        self.docs = list(docs)

    def _match(self, query):
        return [d for d in self.docs if all(d.get(k) == v for k, v in query.items())]

    def find(self, query):
        return _Cursor(self._match(query))

    async def find_one(self, query, projection=None):
        return next(iter(self._match(query)), None)

    async def update_one(self, query, update, upsert=False):
        found = self._match(query)
        if not found and upsert:
            found = [dict(query)]
            self.docs += found
        for doc in found:
            doc.update(update.get("$set", {}))
            for key, value in update.get("$inc", {}).items():
                doc[key] = doc.get(key, 0) + value


@pytest.fixture
def db(monkeypatch):
    fake = SimpleNamespace(
        users=_Collection([{"telegram_id": USER_ID, "status": "approved", "interface_language": "ru", "difficulty_level": "B2"}]),
        stylistics_progress=_Collection(),
    )
    monkeypatch.setattr(mongo_service, "is_ready", lambda: True)
    monkeypatch.setattr(mongo_service, "db", lambda: fake)
    monkeypatch.setattr(settings, "BOT_TOKEN", "1:test")
    monkeypatch.setattr(settings, "ADMIN_IDS", "999")
    return fake


def _auth(user_id=USER_ID):
    data = {"auth_date": "1", "user": json.dumps({"id": user_id})}
    secret = hmac.new(b"WebAppData", settings.BOT_TOKEN.encode(), hashlib.sha256).digest()
    check = "\n".join(f"{k}={v}" for k, v in sorted(data.items()))
    data["hash"] = hmac.new(secret, check.encode(), hashlib.sha256).hexdigest()
    return {"X-Telegram-Init-Data": urlencode(data)}


def _with_client(scenario):
    async def run():
        async with TestClient(TestServer(create_webapp_routes())) as client:
            await scenario(client)
    asyncio.run(run())


def test_round_trip_saves_answers_and_level(db):
    async def scenario(client):
        data = await (await client.get("/api/stylistics/session", headers=_auth())).json()
        assert (data["lang"], data["level"], len(data["items"])) == ("ru", "B2", service.SESSION_SIZE)
        assert data["levels"]["B2"] == {"total": 120, "known": 0}

        first, second = data["items"][:2]
        wrong = next(w["word"] for w in first["words"] if w["word"] not in first["right"])
        for item, words, expected in ((first, [wrong], False), (second, second["right"], True)):
            response = await client.post("/api/stylistics/answer", headers=_auth(), json={"id": item["id"], "words": words})
            assert await response.json() == {"correct": expected}

        data = await (await client.get("/api/stylistics/session", headers=_auth())).json()
        assert data["items"][0]["id"] == first["id"]
        assert second["id"] not in [item["id"] for item in data["items"]]
        assert data["levels"]["B2"]["known"] == 1

        await client.get("/api/stylistics/session?level=A2", headers=_auth())
        data = await (await client.get("/api/stylistics/session", headers=_auth())).json()
        assert data["level"] == "A2"
    _with_client(scenario)


def test_schedule_grows_and_resets(db):
    item = _items("B2")[0]
    docs = db.stylistics_progress.docs

    def answer(words):
        asyncio.run(service.save_answer(USER_ID, item["id"], words))
        days = round((docs[0]["due_at"] - datetime.now(timezone.utc)).total_seconds() / 86400)
        return docs[0]["streak"], days

    assert answer(item["right"]) == (1, 3)
    assert answer(item["right"]) == (1, 3)  # ahead of schedule
    for expected in ((2, 10), (3, 30), (4, 30)):
        docs[0]["due_at"] = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(minutes=1)
        assert answer(item["right"]) == expected
    assert answer(["falsch"]) == (0, 0)
    assert answer(item["right"]) == (1, 3)
    assert (docs[0]["attempts"], docs[0]["mistakes"]) == (7, 1)


def test_api_rejects_strangers_and_bad_input(db):
    async def scenario(client):
        assert (await client.get("/api/stylistics/session")).status == 401
        assert (await client.get("/api/stylistics/session", headers=_auth(77))).status == 403
        for body, status in (("nope", 400), ("[]", 400), ('{"id": "zzz"}', 404), ('{"id": {"$ne": 1}}', 404)):
            assert (await client.post("/api/stylistics/answer", headers=_auth(), data=body)).status == status
        assert db.stylistics_progress.docs == []
    _with_client(scenario)


def test_page_has_no_unfilled_placeholders(db):
    async def scenario(client):
        html = await (await client.get("/stylistics")).text()
        assert "__" not in html
        for url in re.findall(r'(?:src|href)="(/static/[^"]+)"', html):
            assert (await client.get(url)).status == 200, url
    _with_client(scenario)


def test_renamed_button_keeps_working_on_old_keyboards():
    from bot.utils.keyboards import get_main_menu_button_texts, get_stylistics_button_texts

    expected = {"🪤 Слова-пастки", "🪤 Слова-ловушки", "✍️ Стилістика", "✍️ Стилистика"}
    assert set(get_stylistics_button_texts()) == expected
    assert expected <= set(get_main_menu_button_texts())


def test_scene_ids_do_not_repeat_ids_of_the_page():
    """A scene that animates "#back" would move the back of the card together with its own clouds."""
    page = set(re.findall(r'id="([\w-]+)"', Path("bot/webapp/templates/stylistics.html").read_text(encoding="utf-8")))
    for level in LEVELS:
        script = (STATIC / f"js/stylistics_scenes_{level.lower()}.js").read_text(encoding="utf-8")
        assert not page & set(re.findall(r'id="([\w-]+)"', script)), level
