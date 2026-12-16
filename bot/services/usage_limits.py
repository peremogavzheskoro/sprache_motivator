"""Per-user daily limits for GPT-backed features (free public launch)."""
from __future__ import annotations

import logging
from datetime import datetime
from zoneinfo import ZoneInfo

from bot.config import settings
from bot.services.redis_service import redis_service

logger = logging.getLogger(__name__)

DEFAULT_TIMEZONE = "Europe/Berlin"
KEY_TTL_SECONDS = 2 * 24 * 60 * 60


def _local_date(user) -> str:
    tz_name = getattr(user, "trainer_timezone", None) or DEFAULT_TIMEZONE
    try:
        zone = ZoneInfo(tz_name)
    except Exception:
        zone = ZoneInfo(DEFAULT_TIMEZONE)
    return datetime.now(zone).date().isoformat()


def _quota_key(user) -> str:
    return f"trainer_quota:{user.telegram_id}:{_local_date(user)}"


def trainer_daily_limit() -> int:
    return max(0, int(settings.TRAINER_DAILY_LIMIT))


def is_exempt(user) -> bool:
    return getattr(user, "telegram_id", None) in settings.admin_id_list


async def try_consume_trainer_sentence(user) -> bool:
    """Reserve one trainer sentence for today. Returns False when the limit is reached.

    Fails open if Redis is unavailable so a cache outage never blocks learning.
    """
    if is_exempt(user):
        return True
    limit = trainer_daily_limit()
    key = _quota_key(user)
    try:
        used = await redis_service.redis.incr(key)
        if used == 1:
            await redis_service.redis.expire(key, KEY_TTL_SECONDS)
        if used > limit:
            await redis_service.redis.decr(key)
            return False
        return True
    except Exception as exc:  # pragma: no cover - defensive
        logger.warning("Trainer quota check failed for %s: %s", getattr(user, "telegram_id", "?"), exc)
        return True


async def release_trainer_sentence(user) -> None:
    """Give back a reserved sentence when generation failed."""
    if is_exempt(user):
        return
    try:
        key = _quota_key(user)
        used = await redis_service.redis.decr(key)
        if used < 0:
            await redis_service.redis.set(key, 0, ex=KEY_TTL_SECONDS)
    except Exception as exc:  # pragma: no cover - defensive
        logger.warning("Trainer quota release failed: %s", exc)


async def remaining_trainer_sentences(user) -> int:
    """How many trainer sentences the user can still get today."""
    limit = trainer_daily_limit()
    if is_exempt(user):
        return limit
    try:
        used = int(await redis_service.redis.get(_quota_key(user)) or 0)
    except Exception:  # pragma: no cover - defensive
        return limit
    return max(0, limit - used)
