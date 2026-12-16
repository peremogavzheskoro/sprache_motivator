"""Ready-made beginner flashcard decks."""
import asyncio
import itertools

import pytest

from bot.services import starter_decks


@pytest.mark.parametrize("learning,interface", itertools.product(("de", "en"), ("uk", "ru")))
def test_every_language_pair_gets_five_full_decks(learning, interface):
    decks = starter_decks.build_starter_decks(learning, interface)
    assert len(decks) == 5
    fronts = []
    for deck in decks:
        assert 0 < len(deck["name"]) <= 50
        assert len(deck["cards"]) == 12
        for card in deck["cards"]:
            for field in ("front", "back", "example"):
                assert card[field].strip() and len(card[field]) <= 200
            fronts.append(card["front"].lower())
    assert len(fronts) == len(set(fronts)), "duplicate words across starter decks"


def test_front_is_learning_language_and_back_is_interface_language():
    de_uk = starter_decks.build_starter_decks("de", "uk")[0]["cards"][0]
    en_ru = starter_decks.build_starter_decks("en", "ru")[0]["cards"][0]
    assert de_uk == {"front": "Hallo", "back": "привіт", "example": "Hallo, wie geht's?"}
    assert en_ru == {"front": "hello", "back": "привет", "example": "Hello, how are you?"}


class _Result:
    def __init__(self, inserted_id):
        self.inserted_id = inserted_id


class _Collection:
    def __init__(self):
        self.docs = []

    async def find_one(self, query, projection=None):
        for doc in self.docs:
            if all(doc.get(k) == v for k, v in query.items()):
                return doc
        return None

    async def insert_one(self, doc):
        doc = dict(doc, _id=f"id{len(self.docs)}")
        self.docs.append(doc)
        return _Result(doc["_id"])

    async def insert_many(self, docs):
        for doc in docs:
            await self.insert_one(doc)


class _Db:
    def __init__(self):
        self.flashcard_sets = _Collection()
        self.flashcards = _Collection()


@pytest.fixture
def fake_db(monkeypatch):
    db = _Db()
    monkeypatch.setattr(starter_decks.mongo_service, "is_ready", lambda: True)
    monkeypatch.setattr(starter_decks.mongo_service, "db", lambda: db)
    return db


def test_decks_are_added_once_per_learning_language(fake_db):
    async def run():
        first = await starter_decks.add_starter_decks(42, "de", "uk")
        again = await starter_decks.add_starter_decks(42, "de", "uk")
        english = await starter_decks.add_starter_decks(42, "en", "uk")
        return first, again, english

    assert asyncio.run(run()) == (5, 0, 5)
    assert len(fake_db.flashcard_sets.docs) == 10
    assert len(fake_db.flashcards.docs) == 120


def test_concurrent_taps_create_one_copy(fake_db):
    async def run():
        return await asyncio.gather(*(starter_decks.add_starter_decks(7, "en", "ru") for _ in range(3)))

    assert sorted(asyncio.run(run())) == [0, 0, 5]
    assert len(fake_db.flashcard_sets.docs) == 5


def test_inserted_cards_are_new_and_keep_deck_order(fake_db):
    asyncio.run(starter_decks.add_starter_decks(9, "de", "ru"))
    sets = fake_db.flashcard_sets.docs
    assert [s["starter_deck"] for s in sets] == ["greetings", "people", "food", "home", "city"]
    assert all(a["created_at"] < b["created_at"] for a, b in zip(sets, sets[1:]))
    first_set_cards = [c for c in fake_db.flashcards.docs if c["set_id"] == sets[0]["_id"]]
    assert first_set_cards[0]["front"] == "Hallo"
    assert all(c["srs_status"] == "new" and c["user_id"] == 9 for c in fake_db.flashcards.docs)
