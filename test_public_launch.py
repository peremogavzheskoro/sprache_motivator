"""Free public launch: onboarding texts, menu without translator, trainer daily limit."""
import asyncio
from html.parser import HTMLParser
from types import SimpleNamespace

import pytest

from bot.config import settings
from bot.locales.public_texts import PUBLIC_TEXTS
from bot.locales.texts import LOCALES, get_text
from bot.services import usage_limits
from bot.services.bot_profile import BOT_NAME, PROFILE, setup_bot_profile
from bot.utils.keyboards import (
    HELP_SECTIONS,
    get_help_keyboard,
    get_main_menu_button_texts,
    get_main_menu_keyboard,
)

LANGS = ("uk", "ru")
ADMIN_ID = 111
USER_ID = 222


def _user(telegram_id, lang="uk"):
    return SimpleNamespace(
        telegram_id=telegram_id,
        interface_language=SimpleNamespace(value=lang),
        trainer_timezone="Europe/Berlin",
    )


def _labels(markup):
    return [button.text for row in markup.keyboard for button in row]


class _TagBalance(HTMLParser):
    def __init__(self):
        super().__init__()
        self.stack = []

    def handle_starttag(self, tag, attrs):
        self.stack.append(tag)

    def handle_endtag(self, tag):
        assert self.stack and self.stack[-1] == tag, f"unbalanced </{tag}>"
        self.stack.pop()


@pytest.fixture
def admin_ids(monkeypatch):
    monkeypatch.setattr(settings, "ADMIN_IDS", str(ADMIN_ID))


def test_public_texts_exist_in_both_languages():
    assert set(PUBLIC_TEXTS["uk"]) == set(PUBLIC_TEXTS["ru"])
    for lang in LANGS:
        for key in PUBLIC_TEXTS[lang]:
            assert LOCALES[lang][key] == PUBLIC_TEXTS[lang][key]


def test_texts_render_and_html_is_balanced():
    kwargs = dict(limit=30, remaining=12, learning_lang="німецьку", name="@test", decks=5, shown=30, total=42)
    for lang in LANGS:
        for key in PUBLIC_TEXTS[lang]:
            text = get_text(lang, key, **kwargs)
            parser = _TagBalance()
            parser.feed(text)
            assert not parser.stack, (lang, key)


def test_no_prices_or_subscription_left_for_users():
    for lang in LANGS:
        for key, text in LOCALES[lang].items():
            if key.startswith("admin_"):
                continue
            assert "€" not in text, key
            assert "підписк" not in text.lower() and "подписк" not in text.lower(), key


def test_regular_user_menu_has_no_translator_but_has_help(admin_ids):
    for lang in LANGS:
        labels = _labels(get_main_menu_keyboard(_user(USER_ID, lang)))
        assert get_text(lang, "btn_translator") not in labels
        assert get_text(lang, "btn_admin") not in labels
        for key in ("btn_flashcards", "btn_express_trainer", "btn_daily_trainer", "btn_help",
                    "btn_my_progress", "btn_friends", "btn_subtitle_trainer", "btn_saved_words"):
            assert get_text(lang, key) in labels


def test_admin_menu_keeps_translator(admin_ids):
    labels = _labels(get_main_menu_keyboard(_user(ADMIN_ID)))
    assert get_text("uk", "btn_translator") in labels
    assert get_text("uk", "btn_admin") in labels


def test_help_button_is_navigation_not_an_answer():
    for lang in LANGS:
        assert get_text(lang, "btn_help") in get_main_menu_button_texts()


def test_help_keyboard_links_every_section():
    for lang in LANGS:
        data = [b.callback_data for row in get_help_keyboard(lang).inline_keyboard for b in row]
        assert data == [f"help_{section}" for section in HELP_SECTIONS]
        for section in HELP_SECTIONS:
            assert get_text(lang, f"help_{section}", limit=30) != f"help_{section}"


def test_bot_profile_fits_telegram_limits():
    for profile in PROFILE.values():
        assert len(profile["short_description"]) <= 120
        assert len(profile["description"]) <= 512


class _FakeProfileBot:
    def __init__(self, name):
        self.name = name
        self.renamed = []

    async def get_my_name(self, language_code=None):
        return SimpleNamespace(name=self.name)

    async def set_my_name(self, name=None, language_code=None):
        self.renamed.append(name)
        self.name = name

    async def set_my_commands(self, *args, **kwargs):
        return True

    async def set_my_short_description(self, *args, **kwargs):
        return True

    async def set_my_description(self, *args, **kwargs):
        return True


def test_bot_profile_sets_public_name_once():
    bot = _FakeProfileBot("Anait Motivator 1.0")
    asyncio.run(setup_bot_profile(bot))
    assert bot.renamed == [BOT_NAME]
    # setMyName is rate-limited: a restart with the right name must not call it again.
    asyncio.run(setup_bot_profile(bot))
    assert bot.renamed == [BOT_NAME]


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

    async def set(self, key, value, ex=None):
        self.data[key] = value


@pytest.fixture
def fake_redis(monkeypatch, admin_ids):
    fake = _FakeRedis()
    monkeypatch.setattr(usage_limits.redis_service, "redis", fake)
    monkeypatch.setattr(settings, "TRAINER_DAILY_LIMIT", 3)
    return fake


def test_trainer_limit_blocks_after_quota(fake_redis):
    user = _user(USER_ID)

    async def run():
        results = [await usage_limits.try_consume_trainer_sentence(user) for _ in range(5)]
        return results, await usage_limits.remaining_trainer_sentences(user)

    results, remaining = asyncio.run(run())
    assert results == [True, True, True, False, False]
    assert remaining == 0


def test_failed_generation_returns_quota(fake_redis):
    user = _user(USER_ID)

    async def run():
        await usage_limits.try_consume_trainer_sentence(user)
        await usage_limits.release_trainer_sentence(user)
        return await usage_limits.remaining_trainer_sentences(user)

    assert asyncio.run(run()) == 3


def test_admin_is_exempt_from_trainer_limit(fake_redis):
    admin = _user(ADMIN_ID)

    async def run():
        return [await usage_limits.try_consume_trainer_sentence(admin) for _ in range(10)]

    assert all(asyncio.run(run()))
    assert fake_redis.data == {}
