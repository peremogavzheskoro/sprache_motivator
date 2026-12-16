"""AI cost accounting, global daily budget and the admin report."""
import asyncio
from types import SimpleNamespace

import pytest

from bot.config import settings
from bot.services import usage_limits, usage_tracker


class _Redis:
    def __init__(self):
        self.data = {}

    async def incrbyfloat(self, key, amount):
        self.data[key] = float(self.data.get(key, 0)) + amount
        return self.data[key]

    async def expire(self, key, seconds):
        return True

    async def get(self, key):
        return self.data.get(key)

    async def set(self, key, value, ex=None, nx=False):
        if nx and key in self.data:
            return None
        self.data[key] = value
        return True


class _Cursor:
    def __init__(self, docs):
        self.docs = docs

    async def to_list(self, length):
        return list(self.docs)

    def __aiter__(self):
        self._it = iter(self.docs)
        return self

    async def __anext__(self):
        try:
            return next(self._it)
        except StopIteration:
            raise StopAsyncIteration


class _Usage:
    def __init__(self):
        self.docs = {}

    async def update_one(self, query, update, upsert=False):
        doc = self.docs.setdefault(query["_id"], {"_id": query["_id"], **update["$setOnInsert"]})
        for path, amount in update["$inc"].items():
            target = doc
            *parents, leaf = path.split(".")
            for part in parents:
                target = target.setdefault(part, {})
            target[leaf] = target.get(leaf, 0) + amount

    def find(self, query):
        since = query["date"]["$gte"]
        return _Cursor([d for d in self.docs.values() if d["date"] >= since])


class _Users:
    async def count_documents(self, query):
        return 3

    def find(self, query, projection=None):
        return _Cursor([{"telegram_id": 1, "username": "anna"}, {"telegram_id": 2, "first_name": "Bo<b>"}])


class _Db(dict):
    def __init__(self):
        super().__init__(ai_usage_daily=_Usage())
        self.users = _Users()


@pytest.fixture
def env(monkeypatch):
    redis, db, sent = _Redis(), _Db(), []

    class Bot:
        async def send_message(self, chat_id, text, **kwargs):
            sent.append((chat_id, text))

    monkeypatch.setattr(usage_tracker, "_redis", lambda: redis)
    monkeypatch.setattr(usage_tracker, "_db", lambda: db)
    monkeypatch.setattr(usage_tracker, "_bot", Bot())
    monkeypatch.setattr(settings, "ADMIN_IDS", "900")
    monkeypatch.setattr(settings, "AI_DAILY_BUDGET_USD", 0.01)
    return SimpleNamespace(redis=redis, db=db, sent=sent)


def _usage(prompt, completion):
    return SimpleNamespace(prompt_tokens=prompt, completion_tokens=completion)


def test_cost_estimate_uses_model_prices():
    assert usage_tracker.estimate_cost("gpt-4o", 1_000_000, 0) == pytest.approx(2.50)
    assert usage_tracker.estimate_cost("gpt-4o-mini", 0, 1_000_000) == pytest.approx(0.60)


def test_calls_are_attributed_to_the_current_user(env):
    async def run():
        token = usage_tracker.current_actor.set(1)
        await usage_tracker.record("trainer_check", "gpt-4o", _usage(1000, 200))
        usage_tracker.current_actor.reset(token)
        await usage_tracker.record("video_explain", "gpt-4o-mini", _usage(100, 50), telegram_id=2)
        await usage_tracker.record("trainer_generate", "gpt-4o", None)  # no usage info, no actor

    asyncio.run(run())
    docs = {d["telegram_id"]: d for d in env.db["ai_usage_daily"].docs.values()}
    assert docs[1]["features"]["trainer_check"]["calls"] == 1
    assert docs[1]["cost_usd"] == pytest.approx(0.0045)
    assert docs[2]["features"]["video_explain"]["calls"] == 1
    assert docs[None]["calls"] == 1


def test_budget_alerts_once_and_pauses_users_but_not_admins(env):
    async def run():
        for _ in range(3):
            await usage_tracker.record("trainer_check", "gpt-4o", _usage(2000, 400), telegram_id=1)
        return (
            await usage_tracker.budget_exceeded(),
            await usage_limits.ai_paused(SimpleNamespace(telegram_id=1)),
            await usage_limits.ai_paused(SimpleNamespace(telegram_id=900)),
        )

    exceeded, user_paused, admin_paused = asyncio.run(run())
    assert exceeded and user_paused and not admin_paused
    alerts = [text for _, text in env.sent]
    assert sum("80%" in t for t in alerts) == 1
    assert sum("budget reached" in t for t in alerts) == 1


def test_zero_budget_means_no_cap(env, monkeypatch):
    monkeypatch.setattr(settings, "AI_DAILY_BUDGET_USD", 0)

    async def run():
        await usage_tracker.record("trainer_check", "gpt-4o", _usage(10_000_000, 0), telegram_id=1)
        return await usage_tracker.budget_exceeded()

    assert asyncio.run(run()) is False
    assert env.sent == []


def test_admin_report_lists_spend_features_and_top_users(env, monkeypatch):
    monkeypatch.setattr(settings, "AI_DAILY_BUDGET_USD", 3)

    async def run():
        await usage_tracker.record("trainer_check", "gpt-4o", _usage(1000, 200), telegram_id=1)
        await usage_tracker.record("video_explain", "gpt-4o-mini", _usage(100, 50), telegram_id=2)
        return await usage_tracker.build_report("uk")

    report = asyncio.run(run())
    assert "Сьогодні:</b> $0.00 з $3.00" in report
    assert "Тренажери: перевірка відповідей: 1" in report
    assert "1. @anna" in report and "Bo&lt;b&gt;" in report
    assert "Користувачів: 3 · нових сьогодні: 3" in report
