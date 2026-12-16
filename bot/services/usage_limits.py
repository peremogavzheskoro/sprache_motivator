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


def _quota_key(user, feature: str = "trainer") -> str:
    return f"{feature}_quota:{user.telegram_id}:{_local_date(user)}"


def trainer_daily_limit() -> int:
    return max(0, int(settings.TRAINER_DAILY_LIMIT))


def is_exempt(user) -> bool:
    return getattr(user, "telegram_id", None) in settings.admin_id_list


async def ai_paused(user) -> bool:
    """True when the global daily AI budget is spent (admins are never paused)."""
    if is_exempt(user):
        return False
    from bot.services import usage_tracker
    return await usage_tracker.budget_exceeded()


def video_lookup_daily_limit() -> int:
    return max(0, int(settings.VIDEO_LOOKUP_DAILY_LIMIT))


async def try_consume_video_lookup(user) -> bool:
    """Reserve one word lookup in the video trainer for today."""
    return await _try_consume(user, "video_lookup", video_lookup_daily_limit())


async def try_consume_trainer_sentence(user) -> bool:
    """Reserve one trainer sentence for today. Returns False when the limit is reached.

    Fails open if Redis is unavailable so a cache outage never blocks learning.
    """
    return await _try_consume(user, "trainer", trainer_daily_limit())


async def _try_consume(user, feature: str, limit: int) -> bool:
    if is_exempt(user):
        return True
    key = _quota_key(user, feature)
    try:
        used = await redis_service.redis.incr(key)
        if used == 1:
            await redis_service.redis.expire(key, KEY_TTL_SECONDS)
        if used > limit:
            await redis_service.redis.decr(key)
            return False
        return True
    except Exception as exc:  # pragma: no cover - defensive
        logger.warning("%s quota check failed for %s: %s", feature, getattr(user, "telegram_id", "?"), exc)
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
