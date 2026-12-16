"""Last-resort error handler: log the failure and tell the user instead of staying silent."""
import logging

from aiogram import Bot
from aiogram.types import ErrorEvent

from bot.locales.texts import get_text

logger = logging.getLogger(__name__)


def _target(update):
    """(telegram user id, chat id, callback query or None) for the update that failed."""
    if update.message:
        return update.message.from_user.id, update.message.chat.id, None
    if update.callback_query:
        query = update.callback_query
        chat_id = query.message.chat.id if query.message else query.from_user.id
        return query.from_user.id, chat_id, query
    return None, None, None


async def _user_lang(telegram_id: int) -> str:
    try:
        from bot.services import mongo_service
        if mongo_service.is_ready():
            doc = await mongo_service.db().users.find_one({"telegram_id": telegram_id}, {"interface_language": 1})
            if doc and doc.get("interface_language") in ("uk", "ru"):
                return doc["interface_language"]
    except Exception:
        pass
    return "uk"


async def handle_error(event: ErrorEvent, bot: Bot) -> bool:
    logger.exception("Unhandled error in update %s", event.update.update_id, exc_info=event.exception)

    user_id, chat_id, query = _target(event.update)
    if user_id is None:
        return True

    lang = await _user_lang(user_id)
    text = get_text(lang, "service_unavailable")
    try:
        if query is not None:
            try:
                await query.answer()
            except Exception:
                pass  # already answered by the handler
        await bot.send_message(chat_id, text)
    except Exception as exc:
        logger.warning("Could not report error to user %s: %s", user_id, exc)
    return True
