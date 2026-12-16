"""Support: a user's message reaches the admin, and the admin's reply reaches the user."""
import asyncio
from contextlib import asynccontextmanager
from types import SimpleNamespace

from bot.config import settings
from bot.handlers import settings as support
from bot.locales.texts import get_text

ADMIN = 662790795
USER = 555


class _Bot:
    def __init__(self):
        self.sent = []

    async def send_message(self, chat_id, text, **kw):
        self.sent.append((chat_id, text))
        return SimpleNamespace(message_id=len(self.sent))


class _Msg:
    def __init__(self, bot, from_id, text=None, reply_to=None):
        self.bot = bot
        self.from_user = SimpleNamespace(id=from_id)
        self.text = text
        self.reply_to_message = reply_to
        self.answers, self.replies, self.copies = [], [], []

    async def answer(self, text, **kw):
        self.answers.append(text)

    async def reply(self, text, **kw):
        self.replies.append(text)

    async def copy_to(self, chat_id, **kw):
        self.copies.append((chat_id, kw.get("reply_to_message_id")))


class _State:
    async def clear(self):
        pass


class _Redis:
    async def get_user_state(self, _):
        return None


def _patch(monkeypatch):
    user = SimpleNamespace(
        telegram_id=USER, first_name="Olha", last_name="", username="olha",
        interface_language=SimpleNamespace(value="uk"),
    )

    @asynccontextmanager
    async def session():
        yield None

    async def get_user(_session, _id):
        return user

    monkeypatch.setattr(support, "async_session_maker", session)
    monkeypatch.setattr(support.UserService, "get_or_create_user", get_user)
    monkeypatch.setattr(support, "get_main_menu_keyboard", lambda u: None)
    monkeypatch.setattr(settings, "ADMIN_IDS", str(ADMIN))
    import bot.services.redis_service as rs
    monkeypatch.setattr(rs, "redis_service", _Redis())


def test_support_prompt_shows_direct_contact():
    text = get_text("uk", "support_prompt").format(contact=settings.ADMIN_CONTACT)
    assert settings.ADMIN_CONTACT in text
    assert "{contact}" not in get_text("ru", "support_prompt").format(contact="@x")


def test_text_message_reaches_admin_once_with_user_id(monkeypatch):
    _patch(monkeypatch)
    bot = _Bot()
    msg = _Msg(bot, USER, "Не відкривається відео")
    asyncio.run(support.receive_support_message(msg, _State()))
    assert len(bot.sent) == 1
    chat, card = bot.sent[0]
    assert chat == ADMIN and f"ID: {USER}" in card and "Не відкривається відео" in card
    assert msg.copies == []


def test_photo_is_copied_under_the_card_and_reply_to_copy_works(monkeypatch):
    _patch(monkeypatch)
    bot = _Bot()
    asyncio.run(support.receive_support_message(_Msg(bot, USER, None), _State()))
    card = SimpleNamespace(text=bot.sent[0][1], reply_to_message=None)
    copy = SimpleNamespace(text=None, reply_to_message=card)

    for target in (card, copy):
        admin_msg = _Msg(bot, ADMIN, "Вже виправили", reply_to=target)
        asyncio.run(support.handle_admin_reply(admin_msg))
        assert bot.sent[-1][0] == USER and "Вже виправили" in bot.sent[-1][1]
        assert admin_msg.replies
