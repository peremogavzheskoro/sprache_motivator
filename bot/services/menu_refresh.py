"""Deliver a changed main menu to everyone without asking them to press /start.

Telegram updates the reply keyboard only together with a message, so after a menu
change every existing user gets one silent message with the new keyboard.

For the next menu change: set a new MENU_VERSION and RELEASED_AT and rewrite the
"menu_refresh" text.
"""
import asyncio
import logging
from datetime import datetime, timezone

from aiogram.exceptions import TelegramBadRequest, TelegramForbiddenError, TelegramRetryAfter

from bot.locales.texts import get_text
from bot.models.database import UserStatus
from bot.services import mongo_service
from bot.services.database_service import UserModel
from bot.utils.keyboards import get_main_menu_keyboard

logger = logging.getLogger(__name__)

MENU_VERSION = "stylistics"
# Whoever joined later got the new menu during onboarding.
RELEASED_AT = datetime(2026, 12, 18, 14, 43, tzinfo=timezone.utc)
PAUSE_SECONDS = 0.1  # well below Telegram's limit of 30 messages per second

_task = None


async def _send(bot, user: UserModel) -> None:
    while True:
        try:
            await bot.send_message(
                user.telegram_id,
                get_text(user.interface_language.value, "menu_refresh"),
                parse_mode="HTML",
                reply_markup=get_main_menu_keyboard(user),
                disable_notification=True,
            )
            return
        except TelegramRetryAfter as error:
            await asyncio.sleep(error.retry_after)


async def refresh_menus(bot) -> tuple[int, int]:
    """Send the new menu once per user; a restart continues where it stopped."""
    users = mongo_service.db().users
    query = {
        "status": UserStatus.APPROVED.value,
        "allow_broadcasts": {"$ne": False},
        "menu_version": {"$ne": MENU_VERSION},
        "created_at": {"$not": {"$gte": RELEASED_AT}},
    }
    sent = failed = 0
    for doc in [doc async for doc in users.find(query)]:
        key = {"telegram_id": doc["telegram_id"]}
        # Marked before sending: a crash may skip one user but never messages anyone twice.
        await users.update_one(key, {"$set": {"menu_version": MENU_VERSION}})
        try:
            await _send(bot, UserModel(doc))
            sent += 1
        except (TelegramForbiddenError, TelegramBadRequest):
            failed += 1  # the user blocked the bot or deleted the account
        except Exception as error:
            failed += 1
            logger.warning("Menu refresh failed, will retry after a restart: %s", error)
            await users.update_one(key, {"$unset": {"menu_version": ""}})
        await asyncio.sleep(PAUSE_SECONDS)
    logger.info("Menu refresh %s: sent=%s failed=%s", MENU_VERSION, sent, failed)
    return sent, failed


async def _run(bot) -> None:
    try:
        await refresh_menus(bot)
    except Exception:
        logger.exception("Menu refresh stopped")


def schedule_menu_refresh(bot) -> None:
    """Run in the background so that the bot answers right away."""
    global _task
    if mongo_service.is_ready():
        _task = asyncio.create_task(_run(bot))
