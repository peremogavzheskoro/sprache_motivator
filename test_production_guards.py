"""Production blockers: exposed ports, video lookup cost guards, saved words, error reporting."""
import asyncio
import datetime
from pathlib import Path
from types import SimpleNamespace

import pytest

from bot.config import settings
from bot.services import usage_limits
from bot.webapp import server


def test_redis_and_languagetool_are_not_published_to_the_internet():
    compose = Path("docker-compose.yml").read_text(encoding="utf-8")
    assert '"127.0.0.1:6381:6379"' in compose
    assert '"127.0.0.1:8010:8010"' in compose
    assert '- "6381:6379"' not in compose and '- "8010:8010"' not in compose


def test_lookup_payload_is_bounded_and_whitelisted():
    clean = server.sanitize_lookup_payload({
        "surfaceForm": "x" * 5000,
        "cueText": "y" * 5000,
        "videoLang": "zz",
        "targetLang": "ru",
        "extra": "ignored",
        "nextCue": 123,
    })
    assert len(clean["surfaceForm"]) == server.LOOKUP_WORD_MAX_CHARS
    assert len(clean["cueText"]) == server.LOOKUP_CUE_MAX_CHARS
    assert clean["videoLang"] == "de" and clean["targetLang"] == "ru"
    assert clean["nextCue"] == "" and "extra" not in clean
    assert server.sanitize_lookup_payload(["not", "a", "dict"]) == {}


def test_lookup_cache_key_depends_on_word_and_context():
    base = server.sanitize_lookup_payload({"surfaceForm": "Haus", "cueText": "Das Haus ist groß."})
    other = server.sanitize_lookup_payload({"surfaceForm": "Haus", "cueText": "Ein neues Haus."})
    assert server.lookup_cache_key(base) == server.lookup_cache_key(dict(base))
    assert server.lookup_cache_key(base) != server.lookup_cache_key(other)


class _FakeRedis:
    def __init__(self):
        self.data = {}

    async def incr(self, key):
        self.data[key] = int(self.data.get(key, 0)) + 1
        return self.data[key]

    async def decr(self, key):
        self.data[key] = int(self.data.get(key, 0)) - 1
        return self.data[key]

    async def expire(self, key, seconds):
        return True

    async def get(self, key):
        return self.data.get(key)

    async def setex(self, key, ttl, value):
        self.data[key] = value

    async def set(self, key, value, ex=None):
        self.data[key] = value


class _Users:
    def __init__(self, docs):
        self.docs = docs

    async def find_one(self, query, projection=None):
        return next((d for d in self.docs if d["telegram_id"] == query["telegram_id"]), None)


class _Request:
    def __init__(self, body):
        self.body = body
        self.headers = {}

    async def json(self):
        return self.body


@pytest.fixture
def lookup_env(monkeypatch):
    redis = _FakeRedis()
    calls = []

    async def fake_lookup(payload, explain=True):
        calls.append(dict(payload, explain=explain))
        return {"translation": "дім", "explanation": "noun" if explain else "",
                "surfaceForm": payload["surfaceForm"]}

    users = _Users([
        {"telegram_id": 1, "status": "approved", "interface_language": "uk"},
        {"telegram_id": 2, "status": "rejected"},
    ])
    from bot.services.redis_service import redis_service
    monkeypatch.setattr(redis_service, "redis", redis)
    monkeypatch.setattr(server.mongo_service, "is_ready", lambda: True)
    monkeypatch.setattr(server.mongo_service, "db", lambda: SimpleNamespace(users=users))
    monkeypatch.setattr(server.subtitle_service, "lookup_word", fake_lookup)
    monkeypatch.setattr(settings, "ADMIN_IDS", "")
    monkeypatch.setattr(settings, "VIDEO_LOOKUP_DAILY_LIMIT", 2)
    return SimpleNamespace(calls=calls, redis=redis, monkeypatch=monkeypatch)


def _lookup(env, user_id, word, cue="Ein Satz."):
    env.monkeypatch.setattr(server, "get_user_id_from_request", lambda request: user_id)
    request = _Request({"surfaceForm": word, "cueText": cue})
    return asyncio.run(server.subtitle_lookup(request))


def test_unregistered_or_blocked_users_cannot_spend_lookups(lookup_env):
    with pytest.raises(server.web.HTTPForbidden):
        _lookup(lookup_env, 999, "Haus")
    with pytest.raises(server.web.HTTPForbidden):
        _lookup(lookup_env, 2, "Haus")
    assert lookup_env.calls == []


def test_lookups_are_limited_but_cached_words_are_free(lookup_env):
    _lookup(lookup_env, 1, "Haus")
    _lookup(lookup_env, 1, "Haus")  # cache hit: no paid call, no quota
    _lookup(lookup_env, 1, "Auto")
    with pytest.raises(server.web.HTTPTooManyRequests) as limit:
        _lookup(lookup_env, 1, "Baum")
    assert "2" in limit.value.text
    assert [c["surfaceForm"] for c in lookup_env.calls] == ["Haus", "Auto"]


def test_budget_pause_skips_paid_explanation_and_does_not_cache_it(lookup_env):
    from bot.services import usage_tracker

    async def spent():
        return True

    lookup_env.monkeypatch.setattr(usage_tracker, "budget_exceeded", spent)
    _lookup(lookup_env, 1, "Haus")
    _lookup(lookup_env, 1, "Haus")
    assert [c["explain"] for c in lookup_env.calls] == [False, False]


class _Cursor:
    def __init__(self, docs):
        self.docs = docs

    def sort(self, *args):
        return self

    def limit(self, n):
        self.docs = self.docs[:n]
        return self

    def __aiter__(self):
        self._it = iter(self.docs)
        return self

    async def __anext__(self):
        try:
            return next(self._it)
        except StopIteration:
            raise StopAsyncIteration


class _VideoWords:
    def __init__(self, docs):
        self.docs = docs

    async def count_documents(self, query):
        return sum(1 for d in self.docs if d["user_id"] == query["user_id"])

    def find(self, query):
        return _Cursor([d for d in self.docs if d["user_id"] == query["user_id"]])


def test_saved_words_include_video_trainer_words(monkeypatch):
    from bot.handlers import translator
    from bot.services import mongo_service

    video = _VideoWords([
        {"user_id": 5, "normalizedForm": "das Haus", "translation": "будинок"},
        {"user_id": 5, "surfaceForm": "läuft", "translation": "біжить"},
        {"user_id": 6, "normalizedForm": "fremd", "translation": "чужий"},
    ])
    monkeypatch.setattr(mongo_service, "is_ready", lambda: True)
    monkeypatch.setattr(mongo_service, "db", lambda: SimpleNamespace(subtitle_words=video))

    async def translator_words(session, user_id, offset, limit):
        return [{"original_text": "hello", "translated_text": "привіт"}][:limit], 1

    monkeypatch.setattr(translator.WordService, "get_user_words", staticmethod(translator_words))

    entries, total = asyncio.run(translator.collect_saved_words(SimpleNamespace(id="oid"), 5))
    assert entries == [("das Haus", "будинок"), ("läuft", "біжить"), ("hello", "привіт")]
    assert total == 3


def test_unhandled_errors_are_reported_to_the_user(monkeypatch):
    from aiogram.types import CallbackQuery, Chat, ErrorEvent, Message, Update, User
    from bot.handlers import errors

    sent = []

    class FakeBot:
        async def send_message(self, chat_id, text):
            sent.append((chat_id, text))

    async def lang(_):
        return "ru"

    monkeypatch.setattr(errors, "_user_lang", lang)
    user = User(id=7, is_bot=False, first_name="A")
    message = Message(message_id=1, date=datetime.datetime.now(), chat=Chat(id=70, type="private"), from_user=user, text="x")
    query = CallbackQuery(id="1", from_user=user, chat_instance="c", message=message, data="express_start")
    event = ErrorEvent(update=Update(update_id=1, callback_query=query), exception=RuntimeError("OpenAI down"))

    async def no_answer(*args, **kwargs):
        raise RuntimeError("query already answered")

    monkeypatch.setattr(CallbackQuery, "answer", no_answer)
    assert asyncio.run(errors.handle_error(event, FakeBot())) is True
    assert sent and sent[0][0] == 70 and "недоступен" in sent[0][1]
