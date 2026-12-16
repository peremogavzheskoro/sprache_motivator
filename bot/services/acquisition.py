"""Where new users come from: the deep-link payload of /start.

Links in posts and profiles carry a label, e.g. t.me/anaitmotivator_bot?start=threads.
The first label a not-yet-onboarded user arrives with is stored on the user (first touch),
so the admin can see which channel actually brings people who finish onboarding.
"""
from __future__ import annotations

import html
import logging
import re
from datetime import datetime, timedelta, timezone
from typing import Optional

logger = logging.getLogger(__name__)

# Telegram allows A-Z, a-z, 0-9, _ and - in the start payload, up to 64 chars.
_SOURCE_RE = re.compile(r"^[a-z0-9_-]{1,40}$")

# Human labels for the links we hand out; anything else is shown as is.
SOURCE_LABELS = {
    "threads": ("Threads · профіль", "Threads · профиль"),
    "threads_post": ("Threads · допис", "Threads · пост"),
    "threads_reply": ("Threads · відповідь", "Threads · ответ"),
    "ig": ("Instagram · профіль", "Instagram · профиль"),
    "ig_post": ("Instagram · допис", "Instagram · пост"),
    "ig_story": ("Instagram · сторіс", "Instagram · сторис"),
}
NO_SOURCE = "—"


def normalize_source(payload: Optional[str]) -> Optional[str]:
    """Return a safe lowercase label from a /start payload, or None."""
    if not payload:
        return None
    value = payload.strip().lower()
    return value if _SOURCE_RE.match(value) else None


def source_label(source: Optional[str], lang: str = "uk") -> str:
    index = 1 if lang == "ru" else 0
    if not source:
        return ("без мітки", "без метки")[index]
    labels = SOURCE_LABELS.get(source)
    return labels[index] if labels else source


def _db():
    from bot.services import mongo_service
    return mongo_service.db() if mongo_service.is_ready() else None


async def record_source(telegram_id: int, source: Optional[str]) -> bool:
    """Store the first source of a user. Never overwrites an existing one."""
    if not source:
        return False
    db = _db()
    if db is None:
        return False
    try:
        result = await db.users.update_one(
            {"telegram_id": telegram_id, "source": {"$exists": False}},
            {"$set": {"source": source, "source_at": datetime.now(timezone.utc)}},
        )
        return bool(result.modified_count)
    except Exception as exc:
        logger.warning("Could not store source for %s: %s", telegram_id, exc)
        return False


async def build_sources_report(lang: str = "uk", days: int = 30) -> str:
    """Admin summary: new users per source and how many finished onboarding."""
    uk = lang != "ru"
    db = _db()
    if db is None:
        return "MongoDB недоступна."

    since = (datetime.now(timezone.utc) - timedelta(days=days)).replace(tzinfo=None)
    docs = await db.users.find(
        {"created_at": {"$gte": since}},
        {"source": 1, "status": 1, "created_at": 1},
    ).to_list(length=50000)

    week_ago = (datetime.now(timezone.utc) - timedelta(days=7)).replace(tzinfo=None)
    rows: dict[str, list[int]] = {}
    for doc in docs:
        key = doc.get("source") or ""
        row = rows.setdefault(key, [0, 0, 0])
        row[0] += 1
        if doc.get("status") == "approved":
            row[1] += 1
        created = doc.get("created_at")
        if isinstance(created, datetime) and created.replace(tzinfo=None) >= week_ago:
            row[2] += 1

    title = "📣 <b>Звідки прийшли</b>" if uk else "📣 <b>Откуда пришли</b>"
    period = (f"Нові користувачі за {days} днів" if uk else f"Новые пользователи за {days} дней")
    lines = [title, period, ""]
    if not rows:
        lines.append("Поки нікого." if uk else "Пока никого.")
        return "\n".join(lines)

    header = "джерело: прийшли / пройшли старт / за 7 днів" if uk else "источник: пришли / прошли старт / за 7 дней"
    lines.append(f"<i>{header}</i>")
    ordered = sorted(rows.items(), key=lambda item: (item[0] == "", -item[1][0]))
    for key, (came, onboarded, last_week) in ordered:
        lines.append(f"• {html.escape(source_label(key or None, lang))}: <b>{came}</b> / {onboarded} / {last_week}")

    total = sum(r[0] for r in rows.values())
    tagged = sum(r[0] for k, r in rows.items() if k)
    lines += ["", (f"Разом: {total}, з міткою: {tagged}" if uk else f"Всего: {total}, с меткой: {tagged}")]
    lines += [
        "",
        ("Посилання з міткою: t.me/&lt;бот&gt;?start=threads (threads_post, threads_reply, ig, ig_post…)"
         if uk else
         "Ссылка с меткой: t.me/&lt;бот&gt;?start=threads (threads_post, threads_reply, ig, ig_post…)"),
    ]
    return "\n".join(lines)
