"""AI usage accounting: who used which paid feature, how many tokens, what it cost.

Every OpenAI call is recorded per (local day, user) in Mongo `ai_usage_daily`,
and the running total for the day is kept in Redis for a fast global budget check.
Costs are estimates from the public per-token price list below.
"""
from __future__ import annotations

import contextvars
import logging
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from bot.config import settings

logger = logging.getLogger(__name__)

REPORT_TIMEZONE = ZoneInfo("Europe/Berlin")
COLLECTION = "ai_usage_daily"
REDIS_TTL_SECONDS = 3 * 24 * 60 * 60

# USD per 1M tokens (input, output). Update if OpenAI changes prices.
MODEL_PRICES = {
    "gpt-6-luna": (0.10, 0.50),
    "gpt-4o": (2.50, 10.00),
    "gpt-4o-mini": (0.15, 0.60),
}
DEFAULT_PRICE = MODEL_PRICES["gpt-4o"]

FEATURE_LABELS = {
    "uk": {
        "trainer_generate": "Тренажери: генерація речень",
        "trainer_translate": "Тренажери: еталонний переклад",
        "trainer_check": "Тренажери: перевірка відповідей",
        "translator": "Перекладач (адмін)",
        "video_explain": "Відео: пояснення слів",
    },
    "ru": {
        "trainer_generate": "Тренажёры: генерация предложений",
        "trainer_translate": "Тренажёры: эталонный перевод",
        "trainer_check": "Тренажёры: проверка ответов",
        "translator": "Переводчик (админ)",
        "video_explain": "Видео: объяснения слов",
    },
}

# Telegram id of the person the current work is done for (set per update / task).
current_actor: contextvars.ContextVar[int | None] = contextvars.ContextVar("ai_usage_actor", default=None)

_bot = None


def set_bot(bot) -> None:
    """Bot used for budget alerts to admins."""
    global _bot
    _bot = bot


def local_date(now: datetime | None = None) -> str:
    return (now or datetime.now(REPORT_TIMEZONE)).astimezone(REPORT_TIMEZONE).date().isoformat()


def estimate_cost(model: str, prompt_tokens: int, completion_tokens: int) -> float:
    price_in, price_out = MODEL_PRICES.get(model, DEFAULT_PRICE)
    return (prompt_tokens * price_in + completion_tokens * price_out) / 1_000_000


def daily_budget() -> float:
    return max(0.0, float(settings.AI_DAILY_BUDGET_USD))


def _redis():
    from bot.services.redis_service import redis_service
    return redis_service.redis


def _db():
    from bot.services import mongo_service
    return mongo_service.db() if mongo_service.is_ready() else None


async def record(feature: str, model: str, usage, telegram_id: int | None = None) -> float:
    """Store one OpenAI call. Never raises: accounting must not break learning."""
    prompt_tokens = int(getattr(usage, "prompt_tokens", 0) or 0)
    completion_tokens = int(getattr(usage, "completion_tokens", 0) or 0)
    cost = estimate_cost(model, prompt_tokens, completion_tokens)
    actor = telegram_id if telegram_id is not None else current_actor.get()
    day = local_date()

    try:
        db = _db()
        if db is not None:
            prefix = f"features.{feature}"
            await db[COLLECTION].update_one(
                {"_id": f"{day}:{actor if actor is not None else 'system'}"},
                {
                    "$setOnInsert": {"date": day, "telegram_id": actor},
                    "$inc": {
                        "calls": 1,
                        "cost_usd": cost,
                        "prompt_tokens": prompt_tokens,
                        "completion_tokens": completion_tokens,
                        f"{prefix}.calls": 1,
                        f"{prefix}.cost_usd": cost,
                    },
                },
                upsert=True,
            )
    except Exception as exc:
        logger.warning("AI usage write failed: %s", exc)

    try:
        key = f"ai_cost:{day}"
        total = float(await _redis().incrbyfloat(key, cost))
        await _redis().expire(key, REDIS_TTL_SECONDS)
        await _maybe_alert(day, total)
    except Exception as exc:
        logger.warning("AI budget counter failed: %s", exc)
    return cost


async def spent_today() -> float:
    try:
        return float(await _redis().get(f"ai_cost:{local_date()}") or 0)
    except Exception:
        return 0.0


async def budget_exceeded() -> bool:
    budget = daily_budget()
    return budget > 0 and await spent_today() >= budget


async def _maybe_alert(day: str, total: float) -> None:
    budget = daily_budget()
    if budget <= 0 or _bot is None:
        return
    for level in (0.8, 1.0):
        if total < budget * level:
            continue
        # Alert once per level per day.
        if not await _redis().set(f"ai_budget_alert:{day}:{level}", 1, ex=REDIS_TTL_SECONDS, nx=True):
            continue
        if level >= 1.0:
            text = (f"⛔ AI budget reached: ${total:.2f} of ${budget:.2f} today.\n"
                    "Trainers and word explanations are paused for users until tomorrow. "
                    "Raise AI_DAILY_BUDGET_USD to resume.")
        else:
            text = f"⚠️ AI spending is at ${total:.2f} of the ${budget:.2f} daily budget (80%)."
        for admin_id in settings.admin_id_list:
            try:
                await _bot.send_message(admin_id, text)
            except Exception as exc:
                logger.warning("Budget alert to %s failed: %s", admin_id, exc)


async def build_report(lang: str = "uk", days: int = 7) -> str:
    """Admin summary: today in detail, top users, and totals for the last days."""
    uk = lang != "ru"
    db = _db()
    if db is None:
        return "MongoDB недоступна." if uk else "MongoDB недоступна."

    today = local_date()
    first_day = (datetime.now(REPORT_TIMEZONE).date() - timedelta(days=days - 1)).isoformat()
    month_start = today[:8] + "01"
    docs = await db[COLLECTION].find({"date": {"$gte": min(first_day, month_start)}}).to_list(length=20000)

    today_docs = [d for d in docs if d.get("date") == today]
    today_cost = sum(d.get("cost_usd", 0) for d in today_docs)
    today_calls = sum(d.get("calls", 0) for d in today_docs)
    active = len({d.get("telegram_id") for d in today_docs if d.get("telegram_id") is not None})
    month_cost = sum(d.get("cost_usd", 0) for d in docs if d.get("date", "") >= month_start)
    budget = daily_budget()

    day_start_utc = datetime.combine(
        datetime.now(REPORT_TIMEZONE).date(), datetime.min.time(), tzinfo=REPORT_TIMEZONE
    ).astimezone(ZoneInfo("UTC"))
    try:
        total_users = await db.users.count_documents({"status": "approved"})
        new_users = await db.users.count_documents({"created_at": {"$gte": day_start_utc.replace(tzinfo=None)}})
    except Exception:
        total_users = new_users = 0

    lines = [
        "💰 <b>Витрати на ШІ</b> (оцінка)" if uk else "💰 <b>Расходы на ИИ</b> (оценка)",
        "",
        (f"👥 Користувачів: {total_users} · нових сьогодні: {new_users}" if uk
         else f"👥 Пользователей: {total_users} · новых сегодня: {new_users}"),
        (f"<b>Сьогодні:</b> ${today_cost:.2f}" if uk else f"<b>Сегодня:</b> ${today_cost:.2f}")
        + (f" з ${budget:.2f}" if uk and budget else f" из ${budget:.2f}" if budget else ""),
        (f"Запитів: {today_calls} · Користувачів: {active}" if uk
         else f"Запросов: {today_calls} · Пользователей: {active}"),
        (f"<b>З початку місяця:</b> ${month_cost:.2f}" if uk else f"<b>С начала месяца:</b> ${month_cost:.2f}"),
    ]

    by_feature: dict[str, list[float]] = {}
    for d in today_docs:
        for feature, stats in (d.get("features") or {}).items():
            agg = by_feature.setdefault(feature, [0, 0.0])
            agg[0] += stats.get("calls", 0)
            agg[1] += stats.get("cost_usd", 0)
    if by_feature:
        labels = FEATURE_LABELS["uk" if uk else "ru"]
        lines += ["", "<b>За функціями сьогодні:</b>" if uk else "<b>По функциям сегодня:</b>"]
        for feature, (calls, cost) in sorted(by_feature.items(), key=lambda item: -item[1][1]):
            lines.append(f"• {labels.get(feature, feature)}: {calls} · ${cost:.3f}")

    top = sorted((d for d in today_docs if d.get("telegram_id") is not None),
                 key=lambda d: -d.get("cost_usd", 0))[:10]
    if top:
        names = await _user_names(db, [d["telegram_id"] for d in top])
        lines += ["", "<b>Топ користувачів сьогодні:</b>" if uk else "<b>Топ пользователей сегодня:</b>"]
        for i, d in enumerate(top, 1):
            lines.append(f"{i}. {names.get(d['telegram_id'], d['telegram_id'])} — "
                         f"{d.get('calls', 0)} · ${d.get('cost_usd', 0):.3f}")

    lines += ["", f"<b>Останні {days} днів:</b>" if uk else f"<b>Последние {days} дней:</b>"]
    for offset in range(days):
        day = (datetime.now(REPORT_TIMEZONE).date() - timedelta(days=offset)).isoformat()
        day_docs = [d for d in docs if d.get("date") == day]
        cost = sum(d.get("cost_usd", 0) for d in day_docs)
        users = len({d.get("telegram_id") for d in day_docs if d.get("telegram_id") is not None})
        lines.append(f"{day}: ${cost:.2f} · {users} " + ("корист." if uk else "польз."))
    return "\n".join(lines)


async def _user_names(db, telegram_ids: list[int]) -> dict:
    from html import escape
    names = {}
    async for doc in db.users.find({"telegram_id": {"$in": telegram_ids}},
                                   {"telegram_id": 1, "username": 1, "first_name": 1}):
        label = f"@{doc['username']}" if doc.get("username") else (doc.get("first_name") or str(doc["telegram_id"]))
        names[doc["telegram_id"]] = escape(label)
    return names


async def send_daily_report() -> None:
    if _bot is None:
        return
    for admin_id in settings.admin_id_list:
        try:
            await _bot.send_message(admin_id, await build_report("uk", days=7), parse_mode="HTML")
        except Exception as exc:
            logger.warning("Daily AI report to %s failed: %s", admin_id, exc)
