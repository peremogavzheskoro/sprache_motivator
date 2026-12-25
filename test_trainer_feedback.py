"""Answer checking, explanations and the single retry in both trainers."""
import asyncio
import json
from types import SimpleNamespace

import pytest

from bot.config import settings
from bot.services import mongo_service, trainer_feedback
from bot.services.ai_models import chat_params
from bot.services.translation_service import TranslationService


def _service(monkeypatch, reply):
    service = TranslationService()
    calls = []

    async def chat(feature, **kwargs):
        calls.append(kwargs)
        content = reply if isinstance(reply, str) else json.dumps(reply)
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=content))])

    monkeypatch.setattr(service, "_chat", chat)
    return service, calls


def _check(service, answer, lang="uk"):
    return asyncio.run(service.check_translation("Речення.", answer, "de", lang))


@pytest.mark.parametrize("answer", [
    "Mein Opa ist noch sehr gesund.",
    "Ich spreche laut, damit man mich auch im Zimmer zu meiner Linken hört.",
])
def test_correct_answers_get_no_penalty(monkeypatch, answer):
    service, _ = _service(monkeypatch, {"corrected": answer, "errors": [], "quality": 100})
    assert _check(service, answer) == (True, answer, "", 100)


def test_invented_mistake_is_dropped_when_nothing_was_corrected(monkeypatch):
    answer = "Im Herbst rascheln die Blätter."
    service, _ = _service(monkeypatch, {
        "corrected": answer, "quality": 70,
        "errors": [{"wrong": "die Blätter", "right": "das Laub", "rule": "Артикль."}],
    })
    assert _check(service, answer)[0] is True


def test_explanation_has_change_and_reason(monkeypatch):
    service, _ = _service(monkeypatch, {
        "corrected": "Ich helfe meiner Mutter.", "quality": 100,
        "errors": [{"wrong": "meine Mutter", "right": "meiner Mutter", "rule": "Після helfen — Dativ."}],
    })
    ok, _, explanation, quality = _check(service, "Ich helfe meine Mutter.")
    assert not ok and quality == 94
    assert explanation == "1. meine Mutter → meiner Mutter\nПісля helfen — Dativ."


def test_missed_noun_capitals_are_added_once(monkeypatch):
    service, _ = _service(monkeypatch, {
        "corrected": "Am Strand raschelt der Wind mit den Plastikflaschen.", "quality": 70,
        "errors": [{"wrong": "mit die plastikflaschen", "right": "mit den Plastikflaschen", "rule": "mit + Dativ."}],
    })
    explanation = _check(service, "am strand raschelt der wind mit die plastikflaschen")[2]
    assert "2. am, strand, wind → Am, Strand, Wind\nІменники" in explanation


def test_moving_a_word_to_the_front_is_not_a_capitals_mistake(monkeypatch):
    service, _ = _service(monkeypatch, {
        "corrected": "Heute gehe ich zum Arzt.", "quality": 85,
        "errors": [{"wrong": "Ich heute gehe", "right": "gehe ich", "rule": "Дієслово друге."}],
    })
    assert "2." not in _check(service, "Ich heute gehe zum Arzt.")[2]


def test_broken_model_reply_is_an_error_not_a_grade(monkeypatch):
    service, _ = _service(monkeypatch, '{"corrected": "Ich')
    with pytest.raises(ValueError):
        _check(service, "Ich gehe.")


def test_params_match_model_generation(monkeypatch):
    monkeypatch.setattr(settings, "AI_REASONING_EFFORT", "none")
    assert chat_params("gpt-4o", 10, 0.1) == {"model": "gpt-4o", "max_tokens": 10, "temperature": 0.1}
    assert chat_params("gpt-6-luna", 10, 0.1) == {
        "model": "gpt-6-luna", "max_completion_tokens": 10, "reasoning_effort": "none",
    }


def test_repeating_the_correction_is_free(monkeypatch):
    from bot.services import translation_service as module

    async def fail(*args):
        raise AssertionError("paid check was not needed")

    monkeypatch.setattr(module.translation_service, "check_translation", fail)
    training = {"sentence": "x", "corrected_answer": "Ich helfe meiner Mutter."}
    text = asyncio.run(trainer_feedback.check_retry(training, "Ich helfe  meiner Mutter", "de", "uk"))
    assert text == "✅ Тепер правильно!"


@pytest.mark.parametrize("doc,expected", [
    (None, False),
    ({"completed_tasks": 1, "expected_tasks": 3, "quality_sum": 100}, False),
    ({"completed_tasks": 3, "expected_tasks": 3, "quality_sum": 270}, False),
    ({"completed_tasks": 3, "expected_tasks": 3, "quality_sum": 300}, True),
])
def test_perfect_day_needs_every_task_at_100(monkeypatch, doc, expected):
    class Stats:
        async def find_one(self, query):
            return doc

    monkeypatch.setattr(mongo_service, "is_ready", lambda: True)
    monkeypatch.setattr(mongo_service, "db", lambda: SimpleNamespace(daily_stats=Stats()))
    assert asyncio.run(mongo_service.is_perfect_day(1)) is expected


def test_hint_translates_once_on_demand(monkeypatch):
    from bot.services import translation_service as module
    saved = []

    class Sessions:
        async def update_one(self, query, update):
            saved.append(update["$set"]["expected_translation"])

    async def translate(*args):
        return "Hallo.", 5

    monkeypatch.setattr(module.translation_service, "translate", translate)
    monkeypatch.setattr(mongo_service, "db", lambda: SimpleNamespace(training_sessions=Sessions()))
    training = {"_id": 1, "sentence": "Привіт.", "expected_translation": ""}
    assert asyncio.run(trainer_feedback.reference_translation(training, "uk", "de")) == "Hallo."
    assert saved == ["Hallo."]
    training["expected_translation"] = "Hallo."
    asyncio.run(trainer_feedback.reference_translation(training, "uk", "de"))
    assert saved == ["Hallo."]


@pytest.fixture
def chat(monkeypatch):
    """Express/daily handlers with an in-memory user state and one training session."""
    from bson import ObjectId
    from bot.handlers import express_trainer as express, trainer as daily
    from bot.services import usage_limits

    training_id = ObjectId()
    user = SimpleNamespace(
        id="u1", telegram_id=7, total_answers=0, correct_answers=0, trainer_messages_per_day=3,
        interface_language=SimpleNamespace(value="uk"), learning_language=SimpleNamespace(value="de"),
    )
    env = SimpleNamespace(state=None, sent=[], alerts=[], id=str(training_id), express=express, daily=daily)
    env.training = {"_id": training_id, "user_id": "u1", "sentence": "Я допомагаю мамі.", "is_correct": False,
                    "corrected_answer": "Ich helfe meiner Mutter."}

    class Session:
        async def __aenter__(self): return self
        async def __aexit__(self, *args): return False

    class Sessions:
        async def find_one(self, query): return env.training
        async def find_one_and_update(self, query, update):
            free = query["user_id"] == env.training["user_id"] and not env.training.get("retry_used")
            if not free:
                return None
            env.training.update(update["$set"])
            return env.training

    async def get_user(*args): return user
    async def not_paused(*args): return False
    async def get_state(user_id): return env.state
    async def set_state(user_id, state, data): env.state = {"state": state, "data": data}
    async def clear(user_id): env.state = None

    from bot.services.redis_service import redis_service
    monkeypatch.setattr(mongo_service, "db", lambda: SimpleNamespace(training_sessions=Sessions()))
    monkeypatch.setattr(usage_limits, "ai_paused", not_paused)
    for name, fake in (("get_user_state", get_state), ("set_user_state", set_state), ("clear_user_state", clear)):
        monkeypatch.setattr(redis_service, name, fake)
    for module in (express, daily):
        monkeypatch.setattr(module, "async_session_maker", Session)
        monkeypatch.setattr(module.UserService, "get_or_create_user", get_user)

    async def answer(text, reply_markup=None): env.sent.append(text)
    async def alert(text=None, show_alert=False): env.alerts.append(text)
    async def typing(**kwargs): pass

    def press(kind):
        return asyncio.run(express.retry_sentence(SimpleNamespace(
            data=f"retry_{kind}_{env.id}", from_user=SimpleNamespace(id=7),
            message=SimpleNamespace(answer=answer), answer=alert)))

    def write(kind, text):
        handler = express.check_express_answer if kind == "express" else daily.check_training_answer
        return asyncio.run(handler(SimpleNamespace(
            text=text, from_user=SimpleNamespace(id=7), chat=SimpleNamespace(id=7),
            bot=SimpleNamespace(send_chat_action=typing), answer=answer), None))

    env.press, env.write = press, write
    return env


@pytest.mark.parametrize("kind", ["express", "daily"])
def test_retry_works_once_and_leaves_statistics_alone(chat, kind):
    chat.press(kind)
    assert chat.state["data"]["retry"] is True and "Я допомагаю мамі." in chat.sent[-1]
    chat.write(kind, "Ich helfe meiner Mutter.")  # statistics are not faked: touching them would fail
    assert chat.sent[-1] == "✅ Тепер правильно!" and chat.state is None
    chat.press(kind)
    assert "вже використано" in chat.alerts[-1] and chat.state is None


def test_retry_does_not_replace_a_waiting_task(chat):
    chat.state = {"state": "awaiting_training_answer", "data": {"training_id": "other"}}
    chat.press("express")
    assert chat.state["data"]["training_id"] == "other"
    assert "retry_used" not in chat.training


@pytest.mark.parametrize("kind", ["express", "daily"])
def test_failed_check_keeps_the_task_open(chat, monkeypatch, kind):
    async def fail(*args): raise TimeoutError
    module = chat.express if kind == "express" else chat.daily
    monkeypatch.setattr(module.translation_service, "check_translation", fail)
    chat.state = {"state": "x", "data": {"training_id": chat.id}}
    chat.write(kind, "Ich helfe.")
    assert chat.state is not None and "Помилка" in chat.sent[-1]


@pytest.mark.parametrize("lang", ["uk", "ru"])
@pytest.mark.parametrize("key", ["ai_paused", "retry_unavailable", "retry_other_task", "translation_error"])
def test_popup_texts_fit_telegram_limit(lang, key):
    from bot.locales.texts import get_text
    assert get_text(lang, key) != key and len(get_text(lang, key)) <= 200


def test_capitals_split_by_the_model_become_one_item(monkeypatch):
    service, _ = _service(monkeypatch, {
        "corrected": "Meine Schwester hat ein neues Kleid.", "quality": 85,
        "errors": [{"wrong": "meine schwester", "right": "Meine Schwester", "rule": "a"},
                   {"wrong": "Neues", "right": "neues", "rule": "b"}],
    })
    explanation = _check(service, "meine schwester hat ein Neues kleid.")[2]
    assert explanation.startswith("1. Neues → neues\nb")
    assert "2. meine, schwester, kleid → Meine, Schwester, Kleid" in explanation and "3." not in explanation
