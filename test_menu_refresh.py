"""Existing users get the changed main menu once, without pressing /start."""
import asyncio
from types import SimpleNamespace

import pytest
from aiogram.exceptions import TelegramForbiddenError, TelegramNetworkError, TelegramRetryAfter

from bot.locales.texts import get_text
from bot.services import menu_refresh, mongo_service


class _Users:
    def __init__(self, docs):
        self.docs = docs
        self.query = None

    async def _iterate(self, docs):
        for doc in docs:
            yield doc

    def find(self, query):
        self.query = query
        return self._iterate([dict(d) for d in self.docs if d.get("menu_version") != menu_refresh.MENU_VERSION])

    async def update_one(self, key, update):
        doc = next(d for d in self.docs if d["telegram_id"] == key["telegram_id"])
        doc.update(update.get("$set", {}))
        for field in update.get("$unset", {}):
            doc.pop(field, None)


class _Bot:
    def __init__(self, errors=None):
        self.errors = errors or {}
        self.sent = []

    async def send_message(self, chat_id, text, **options):
        if self.errors.get(chat_id):
            raise self.errors[chat_id].pop(0)
        self.sent.append((chat_id, text, options))


@pytest.fixture
def users(monkeypatch):
    collection = _Users([
        {"telegram_id": i, "status": "approved", "interface_language": lang}
        for i, lang in ((1, "uk"), (2, "ru"), (3, "uk"), (4, "ru"))
    ])
    monkeypatch.setattr(mongo_service, "db", lambda: SimpleNamespace(users=collection))
    monkeypatch.setattr(menu_refresh, "PAUSE_SECONDS", 0)
    return collection


def test_everyone_gets_the_new_menu_once(users):
    bot = _Bot()
    assert asyncio.run(menu_refresh.refresh_menus(bot)) == (4, 0)
    chat_id, text, options = bot.sent[0]
    assert (chat_id, text) == (1, get_text("uk", "menu_refresh"))
    labels = [button.text for row in options["reply_markup"].keyboard for button in row]
    assert get_text("uk", "btn_stylistics") in labels
    assert options["disable_notification"] is True
    assert bot.sent[1][1] == get_text("ru", "menu_refresh")

    assert asyncio.run(menu_refresh.refresh_menus(bot)) == (0, 0)
    assert len(bot.sent) == 4


def test_errors_do_not_stop_the_others(users):
    bot = _Bot({
        1: [TelegramForbiddenError(None, "blocked")],
        2: [TelegramRetryAfter(None, "slow down", 0)],
        3: [TelegramNetworkError(None, "timeout")],
    })
    assert asyncio.run(menu_refresh.refresh_menus(bot)) == (2, 2)
    assert [chat_id for chat_id, *_ in bot.sent] == [2, 4]
    # Only the network failure is tried again after a restart.
    assert asyncio.run(menu_refresh.refresh_menus(bot)) == (1, 0)
    assert bot.sent[-1][0] == 3


def test_only_existing_approved_users_are_selected(users):
    asyncio.run(menu_refresh.refresh_menus(_Bot()))
    assert users.query["status"] == "approved"
    assert users.query["allow_broadcasts"] == {"$ne": False}
    assert users.query["created_at"] == {"$not": {"$gte": menu_refresh.RELEASED_AT}}
