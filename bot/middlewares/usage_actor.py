"""Remember which Telegram user an update belongs to, so AI costs are attributed to them."""
from typing import Any, Awaitable, Callable

from aiogram import BaseMiddleware
from aiogram.types import TelegramObject

from bot.services.usage_tracker import current_actor


class UsageActorMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        user = data.get("event_from_user")
        token = current_actor.set(user.id if user else None)
        try:
            return await handler(event, data)
        finally:
            current_actor.reset(token)
