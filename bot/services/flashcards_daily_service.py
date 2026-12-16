"""Calendar rotation and durable, bounded flashcard assignments.

All assignment/review mutations run in MongoDB transactions. The assignment's
stable ID and (card_id, attempt) pair are the idempotency key for a review.
"""
from __future__ import annotations

from copy import deepcopy
from datetime import date, datetime, timedelta, timezone
import logging

from bson import ObjectId

from bot.services import mongo_service
from bot.services import flashcards_service as srs

NEW_LIMIT = 10
REVIEW_LIMIT = 5
DAILY_LIMIT = 15
LEARNING_VERSION = 2
PHASED_VERSION = 3
PHASED_REVIEW_LIMIT = 30
logger = logging.getLogger(__name__)


class AssignmentConflict(ValueError):
    def __init__(self, code):
        self.code = code
        super().__init__(code)


def ordered_sets(sets):
    return sorted(sets, key=lambda s: (
        srs.ensure_utc_datetime(s.get("created_at")) or datetime.min.replace(tzinfo=timezone.utc),
        str(s["_id"]),
    ))


def seed_rotation(user_id, sets, user, now):
    sets = ordered_sets(sets)
    minimum = datetime.min.replace(tzinfo=timezone.utc)
    assigned = [s for s in sets if s.get("activated_at") or s.get("deck_status") == "active"]
    previous = max(assigned, key=lambda s: (
        max(srs.ensure_utc_datetime(s.get(field)) or minimum
            for field in ("activated_at", "last_studied_at", "completed_at")),
        str(s["_id"]),
    ), default=None)
    today = srs.get_user_local_date(user, now)
    return {
        "_id": user_id, "order": [str(s["_id"]) for s in sets],
        "enabled_date": (today + timedelta(days=1)).isoformat(),
        "last_date": today.isoformat(),
        "last_set_id": str(previous["_id"]) if previous else None,
    }


def select_calendar_deck(rotation, sets, cards_by_set, today, *, include_learning=False):
    """Advance one eligible slot per elapsed calendar day, including absences."""
    order = list(rotation["order"])
    order.extend(str(s["_id"]) for s in ordered_sets(sets) if str(s["_id"]) not in order)
    existing = {str(s["_id"]) for s in sets}
    eligible = {sid for sid in existing if any(
        (srs.get_srs_status(c) == "new" or include_learning and unfinished(c))
        for c in cards_by_set.get(sid, [])
    )}
    previous = rotation.get("last_set_id")
    start = order.index(previous) + 1 if previous in order else 0
    cyclic = order[start:] + order[:start]
    available = [sid for sid in cyclic if sid in eligible]
    elapsed = max(1, (today - date.fromisoformat(rotation["last_date"])).days)
    selected = available[(elapsed - 1) % len(available)] if available else None
    return selected, {**rotation, "order": order, "last_date": today.isoformat(),
                      "last_set_id": selected or previous}


def next_local_review(user, now, days=1):
    zone = srs.get_zoneinfo(srs.get_user_timezone_name(user))
    target = srs.get_user_local_date(user, now) + timedelta(days=days)
    return datetime.combine(target, datetime.min.time(), tzinfo=zone).astimezone(timezone.utc)


def review_due_today(card, user, now):
    if srs.get_srs_status(card) == "new" or card.get("flashcards_learning"):
        return False
    due = srs.ensure_utc_datetime(card.get("srs_next_review"))
    return due is None or srs.get_user_local_date(user, due) <= srs.get_user_local_date(user, now)


def make_entry(card, kind):
    learning = card.get("flashcards_learning") or {}
    return {
        "card_id": str(card["_id"]), "kind": kind, "answers": [], "completed": False,
        "requires_learning": kind in ("new", "carry") or srs.get_srs_status(card) == "learning",
        "success_streak": learning.get("success_streak", 0),
        "learning_started_at": learning.get("started_at"),
        "last_answer_at": learning.get("last_answer_at"), "ready_at": learning.get("ready_at"),
    }


def unfinished(card):
    return bool(card.get("flashcards_learning")) or srs.get_srs_status(card) == "learning"


def last_practice_date(card, user):
    timestamp = srs.ensure_utc_datetime(card.get("last_reviewed_at")) or srs.ensure_utc_datetime(
        (card.get("flashcards_learning") or {}).get("last_answer_at"))
    return srs.get_user_local_date(user, timestamp) if timestamp else date.min


def build_assignment(user_id, sets, cards, rotation, user, now):
    today = srs.get_user_local_date(user, now)
    enabled = rotation.get("phased_enabled_date")
    if not enabled or today.isoformat() < enabled:
        return build_legacy_assignment(user_id, sets, cards, rotation, user, now)
    by_set = srs.build_cards_by_set(cards)
    selected, updated_rotation = select_calendar_deck(rotation, sets, by_set, today, include_learning=True)
    existing = {str(s["_id"]) for s in sets}
    live = [c for c in cards if c.get("set_id") in existing]
    learning = sorted((c for c in by_set.get(selected, []) if srs.get_srs_status(c) == "new" or unfinished(c)),
                      key=lambda c: (srs.ensure_utc_datetime(c.get("created_at")) or
                                     datetime.min.replace(tzinfo=timezone.utc), str(c["_id"])))
    learning_ids = {c["_id"] for c in learning}
    reviews = [c for c in live if c["_id"] not in learning_ids
               and (unfinished(c) or review_due_today(c, user, now))
               and last_practice_date(c, user) < today]
    reviews.sort(key=lambda c: (
        -last_practice_date(c, user).toordinal(), 0 if unfinished(c) else 1,
        srs.ensure_utc_datetime(c.get("srs_next_review")) or datetime.min.replace(tzinfo=timezone.utc), str(c["_id"]),
    ))
    entries = []
    for phase, candidates in (("learning", learning), ("review", reviews[:PHASED_REVIEW_LIMIT])):
        for card in candidates:
            kind = "carry" if unfinished(card) else "new" if phase == "learning" else "due"
            entries.append({**make_entry(card, kind), "phase": phase})
    return {
        "_id": f"{user_id}:{today.isoformat()}", "user_id": user_id,
        "local_date": today.isoformat(), "timezone": srs.get_user_timezone_name(user),
        "set_id": selected, "created_at": now, "entries": entries,
        "schema_version": PHASED_VERSION, "queue": [e["card_id"] for e in entries],
    }, updated_rotation


def build_legacy_assignment(user_id, sets, cards, rotation, user, now):
    today = srs.get_user_local_date(user, now)
    by_set = srs.build_cards_by_set(cards)
    selected, updated_rotation = select_calendar_deck(rotation, sets, by_set, today)
    existing = {str(s["_id"]) for s in sets}
    live = [c for c in cards if c.get("set_id") in existing]
    carry = sorted((c for c in live if c.get("flashcards_learning")), key=lambda c: (
        srs.ensure_utc_datetime(c["flashcards_learning"].get("started_at")) or now, str(c["_id"]),
    ))[:DAILY_LIMIT]
    due = [c for c in live if review_due_today(c, user, now)]
    due.sort(key=lambda c: (
        srs.ensure_utc_datetime(c.get("srs_next_review")) or datetime.min.replace(tzinfo=timezone.utc),
        0 if srs.get_srs_status(c) == "learning" else 1,
        srs._card_sort_key(c),
    ))
    due = due[:min(REVIEW_LIMIT, DAILY_LIMIT - len(carry))]
    new = sorted((c for c in by_set.get(selected, []) if srs.get_srs_status(c) == "new" and not c.get("flashcards_learning")),
                 key=lambda c: (srs.ensure_utc_datetime(c.get("created_at")) or
                                datetime.min.replace(tzinfo=timezone.utc), str(c["_id"])))
    new = new[:min(NEW_LIMIT, DAILY_LIMIT - len(carry) - len(due))]
    entries = [make_entry(c, kind) for kind, candidates in (("carry", carry), ("due", due), ("new", new)) for c in candidates]
    return {
        "_id": f"{user_id}:{today.isoformat()}", "user_id": user_id,
        "local_date": today.isoformat(), "timezone": srs.get_user_timezone_name(user),
        "set_id": selected, "created_at": now, "entries": entries,
        "schema_version": LEARNING_VERSION,
        "queue": [e["card_id"] for e in entries],
    }, updated_rotation


def available_queue(assignment, now):
    # Legacy ready_at values represented the removed mandatory pause. Ignore them
    # so already-open assignments resume immediately without resetting progress.
    queue = list(assignment["queue"])
    if assignment.get("schema_version", 2) >= PHASED_VERSION:
        learning = {e["card_id"] for e in assignment["entries"] if e["phase"] == "learning"}
        pending_learning = [cid for cid in queue if cid in learning]
        return pending_learning or queue, None
    return queue, None


def apply_answer(assignment, card_id, attempt, result, *, now=None):
    """A retry is completed by successful recall, never by an attempt limit."""
    now = srs.ensure_utc_datetime(now) or datetime.now(timezone.utc)
    updated = deepcopy(assignment)
    entry = next((e for e in updated["entries"] if e["card_id"] == card_id), None)
    if entry is None:
        raise AssignmentConflict("card_not_assigned")
    if type(attempt) is not int or attempt < 1:
        raise AssignmentConflict("invalid_attempt")
    if result not in ("know", "dontknow"):
        raise ValueError("Unsupported flashcard review result")
    if len(entry["answers"]) >= attempt:
        if entry["answers"][attempt - 1] != result:
            raise AssignmentConflict("answer_conflict")
        return updated, False
    if card_id not in updated["queue"] or attempt != len(entry["answers"]) + 1:
        raise AssignmentConflict("invalid_attempt")
    ready, _ = available_queue(updated, now)
    if not ready or ready[0] != card_id:
        raise AssignmentConflict("assignment_changed")
    entry["answers"].append(result)
    entry["last_answer_at"] = now
    updated["queue"].remove(card_id)
    if result == "dontknow":
        entry["requires_learning"] = True
        entry["success_streak"] = 0
    elif entry["requires_learning"]:
        entry["success_streak"] += 1
    entry["completed"] = result == "know" and (
        not entry["requires_learning"] or entry["success_streak"] >= 2
    )
    if entry["requires_learning"]:
        entry["learning_started_at"] = entry.get("learning_started_at") or now
    entry["ready_at"] = now
    if not entry["completed"]:
        # The last words of the deck must be relearned before any optional review.
        same_phase = sum(e["card_id"] in updated["queue"] and e.get("phase") == entry.get("phase")
                         for e in updated["entries"])
        updated["queue"].insert(min(3, same_phase), card_id)
    return updated, True


def learning_state(entry):
    return {"success_streak": entry["success_streak"], "started_at": entry["learning_started_at"],
            "last_answer_at": entry.get("last_answer_at"), "ready_at": entry.get("ready_at")}


def review_update(card, entry, result, user, now):
    if entry["completed"]:
        update = srs.build_srs_review_update({"srs_interval": 0} if entry["requires_learning"] else card, result, now=now)
        update["$set"]["srs_next_review"] = next_local_review(user, now, update["$set"]["srs_interval"])
        update["$unset"] = {"flashcards_learning": ""}
        return update
    return {"$set": {
        "srs_status": "learning", "srs_next_review": next_local_review(user, now),
        "last_reviewed_at": now, "last_review_result": result,
        "flashcards_learning": learning_state(entry),
    }, "$inc": {"srs_correct" if result == "know" else "srs_incorrect": 1}}


def upgrade_assignment(assignment, cards, now):
    """Recover only this assignment's unfinished attempts; retain successful work.

    The caller selects the latest relevant assignment, not all historical failures.
    Card patches contain only the new learning metadata, never SRS or counters.
    """
    if assignment.get("schema_version", 1) >= LEARNING_VERSION:
        return assignment, []
    updated = deepcopy(assignment)
    card_map = {str(c["_id"]): c for c in cards}
    patches = []
    queue = []
    for old in updated["entries"]:
        card = card_map.get(old["card_id"])
        if card is None:
            continue
        answers = list(old["answers"])
        kind = "carry" if card.get("flashcards_learning") and not answers else old["kind"]
        entry = make_entry(card, kind)
        entry["answers"] = answers
        entry["completed"] = bool(answers and answers[-1] == "know")
        if answers and answers[-1] == "dontknow":
            if srs.get_srs_status(card) == "known":
                entry["completed"] = True  # A later successful review supersedes this failure.
            else:
                entry.update(requires_learning=True, success_streak=0,
                             learning_started_at=srs.ensure_utc_datetime(card.get("last_reviewed_at")) or assignment["created_at"],
                             last_answer_at=srs.ensure_utc_datetime(card.get("last_reviewed_at")), ready_at=now)
                patches.append((card["_id"], learning_state(entry)))
        old.update(entry)
        if not entry["completed"]:
            queue.append(entry["card_id"])
    # Keep the old pending order, append cards wrongly removed after repeated errors.
    updated["queue"] = [cid for cid in assignment["queue"] if cid in queue]
    updated["queue"].extend(cid for cid in queue if cid not in updated["queue"])
    updated["schema_version"] = LEARNING_VERSION
    return updated, patches


async def initialize(db, now=None):
    """Idempotent rollout: capture existing users before their next midnight."""
    now = now or datetime.now(timezone.utc)
    await db.flashcard_daily_assignments.create_index([("user_id", 1), ("local_date", 1)], unique=True)
    for uid in await db.flashcard_sets.distinct("user_id"):
        await ensure_rotation(db, uid, now)


async def ensure_rotation(db, user_id, now):
    rotation = await db.flashcard_rotations.find_one({"_id": user_id})
    if rotation is None:
        sets = await db.flashcard_sets.find({"user_id": user_id}).to_list(length=None)
        user = await db.users.find_one({"telegram_id": user_id}) or {}
        seed = seed_rotation(user_id, sets, user, now)
        await db.flashcard_rotations.update_one({"_id": user_id}, {"$setOnInsert": seed}, upsert=True)
        rotation = await db.flashcard_rotations.find_one({"_id": user_id})
    if "phased_enabled_date" not in rotation:
        user = await db.users.find_one({"telegram_id": user_id}) or {}
        enabled = (srs.get_user_local_date(user, now) + timedelta(days=1)).isoformat()
        await db.flashcard_rotations.update_one(
            {"_id": user_id, "phased_enabled_date": {"$exists": False}},
            {"$set": {"phased_enabled_date": enabled}},
        )
        rotation = await db.flashcard_rotations.find_one({"_id": user_id})
    return rotation


def build_overview(assignment, sets, cards, user, now):
    by_set = srs.build_cards_by_set(cards)
    set_map = {str(s["_id"]): s for s in sets}
    card_map = {str(c["_id"]): c for c in cards if c.get("set_id") in set_map}
    entries = {e["card_id"]: e for e in assignment["entries"]}
    queue = [cid for cid in assignment["queue"] if cid in card_map]
    ready, next_available = available_queue({**assignment, "queue": queue}, now)
    phased = assignment.get("schema_version", 2) >= PHASED_VERSION
    summaries = []
    for position, raw in enumerate(ordered_sets(sets), 1):
        sid = str(raw["_id"])
        stats = srs.compute_set_counts(by_set.get(sid, []), now)
        status = "active" if sid == assignment["set_id"] else (
            "completed" if stats["card_count"] and not stats["new_count"]
            and not (phased and any(unfinished(c) for c in by_set.get(sid, []))) else "queued")
        summaries.append(srs._build_set_summary(
            raw, stats, queue_position=position, deck_status=status,
            activated_at=assignment["created_at"] if status == "active" else srs.ensure_utc_datetime(raw.get("activated_at")),
            completed_at=srs.ensure_utc_datetime(raw.get("completed_at")),
            last_studied_at=stats["latest_reviewed_at"],
        ))
    summary_map = {s["_id"]: s for s in summaries}
    payload = []
    for cid in ready:
        card, entry = card_map[cid], entries[cid]
        deck = summary_map[card["set_id"]]
        payload.append({
            "_id": cid, "set_id": card["set_id"], "set_name": deck["name"],
            "deck_status": deck["deck_status"], "queue_position": deck["queue_position"],
            "front": card.get("front", ""), "back": card.get("back", ""),
            "example": card.get("example", ""), "has_image": bool(card.get("image_url")),
            "srs_status": srs.get_srs_status(card), "session_type": entry["kind"],
            "attempt": len(entry["answers"]) + 1,
            "requires_learning": entry["requires_learning"], "success_streak": entry["success_streak"],
            "last_reviewed_at": srs.ensure_utc_datetime(card.get("last_reviewed_at")),
            "last_review_result": card.get("last_review_result"),
        })
    new_count = sum(entries[cid]["kind"] == "new" and not entries[cid]["answers"] for cid in queue)
    due_ids = [cid for cid in queue if entries[cid]["kind"] == "due" and not entries[cid]["answers"]]
    due_count = len(due_ids)
    learning_count = len(queue) - new_count - due_count
    active_due = sum(card_map[cid]["set_id"] == assignment["set_id"] for cid in due_ids)
    total_cards = sum(e["card_id"] in card_map for e in assignment["entries"])
    completed_cards = sum(e["card_id"] in card_map and e.get("completed", False) for e in assignment["entries"])
    all_answers = [a for e in assignment["entries"] for a in e["answers"]]
    phase_stats = {}
    if phased:
        for phase in ("learning", "review"):
            group = [e for e in assignment["entries"] if e["card_id"] in card_map and e["phase"] == phase]
            phase_stats[f"{phase}_total"] = len(group)
            phase_stats[f"{phase}_completed"] = sum(e["completed"] for e in group)
            phase_stats[f"{phase}_remaining"] = sum(e["card_id"] in queue for e in group)
        phase_stats["phase"] = "learning" if phase_stats["learning_remaining"] else "review" if queue else "completed"
    return {
        "calendar_mode": True, "session_id": assignment["_id"], "sets": summaries,
        "active_set": summary_map.get(assignment["set_id"]), "next_set": None,
        "today_due_count": due_count, "today_total_due_count": due_count,
        "today_active_due_count": active_due, "today_backlog_due_count": due_count - active_due,
        "today_new_count": new_count, "daily_new_limit": None if phased else NEW_LIMIT,
        "daily_review_limit": PHASED_REVIEW_LIMIT if phased else REVIEW_LIMIT,
        "remaining_cards": len(queue), "retry_count": learning_count,
        "today_learning_count": learning_count, "today_carry_count": sum(entries[cid]["kind"] == "carry" for cid in queue),
        "total_cards": total_cards, "completed_cards": completed_cards,
        "session_state": "ready" if ready else "waiting" if queue else "completed",
        "next_available_at": next_available.isoformat() if not ready and next_available else None,
        "learning_version": PHASED_VERSION if phased else LEARNING_VERSION, **phase_stats,
        "answered_attempts": len(all_answers), "session_correct": all_answers.count("know"),
        "session_incorrect": all_answers.count("dontknow"),
        "can_activate_next_today": False, "activation_blocked_today": False,
        "today_local_date": assignment["local_date"], "timezone": srs.get_user_timezone_name(user),
        "totals": {key: sum(s[field] for s in summaries) for key, field in (
            ("new", "new_count"), ("learning", "learning_count"), ("known", "known_count"), ("due", "due_count"))},
        "updates": [], "cards_by_set": by_set, "user_doc": user, "now": now,
        "session_cards": payload,
        "pending_card_ids": queue,
    }


async def get_overview(user_id, *, now=None):
    db = mongo_service.db()
    now = srs.ensure_utc_datetime(now) or datetime.now(timezone.utc)
    rotation = await ensure_rotation(db, user_id, now)
    user = await db.users.find_one({"telegram_id": user_id}) or {}
    today = srs.get_user_local_date(user, now)
    if today.isoformat() < rotation["enabled_date"]:
        return None  # Existing mode remains available on the rollout day.

    async def transaction(session):
        rotation = await db.flashcard_rotations.find_one({"_id": user_id}, session=session)
        sets = await db.flashcard_sets.find({"user_id": user_id}, session=session).to_list(length=None)
        cards = await db.flashcards.find({"user_id": user_id}, session=session).to_list(length=None)
        set_ids = {str(s["_id"]) for s in sets}
        live_cards = [c for c in cards if c.get("set_id") in set_ids]

        async def upgrade(old):
            upgraded, patches = upgrade_assignment(old, live_cards, now)
            if old.get("schema_version", 1) < LEARNING_VERSION:
                await db.flashcard_daily_assignments.replace_one({"_id": old["_id"]}, upgraded, session=session)
                for cid, state in patches:
                    await db.flashcards.update_one({"_id": cid, "user_id": user_id},
                                                  {"$set": {"flashcards_learning": state}}, session=session)
                    next(c for c in live_cards if c["_id"] == cid)["flashcards_learning"] = state
            return upgraded

        if rotation.get("learning_version", 1) < LEARNING_VERSION:
            latest = await db.flashcard_daily_assignments.find(
                {"user_id": user_id, "local_date": {"$lte": today.isoformat()},
                 "entries.answers.0": {"$exists": True}}, session=session,
            ).sort("local_date", -1).limit(1).to_list(length=1)
            if latest:
                await upgrade(latest[0])
            rotation["learning_version"] = LEARNING_VERSION
            await db.flashcard_rotations.replace_one({"_id": user_id}, rotation, session=session)
        key = f"{user_id}:{today.isoformat()}"
        assignment = await db.flashcard_daily_assignments.find_one({"_id": key}, session=session)
        created = assignment is None
        if assignment is None:
            assignment, rotation = build_assignment(user_id, sets, cards, rotation, user, now)
            # Replacing the rotation also serializes competing first requests.
            await db.flashcard_rotations.replace_one({"_id": user_id}, rotation, session=session)
            await db.flashcard_daily_assignments.insert_one(assignment, session=session)
        else:
            assignment = await upgrade(assignment)
        overview = build_overview(assignment, sets, cards, user, now)
        live_queue = overview["pending_card_ids"]
        if live_queue != assignment["queue"]:
            await db.flashcard_daily_assignments.update_one({"_id": key}, {"$set": {"queue": live_queue}}, session=session)
        return overview, created

    async with await db.client.start_session() as session:
        overview, created = await session.with_transaction(transaction)
    if created:
        logger.info("Flashcards daily assignment user=%s date=%s carry=%s new=%s reviews=%s", user_id,
                    overview["today_local_date"], overview["today_carry_count"],
                    overview["today_new_count"], overview["today_due_count"])
    return overview


async def review(user_id, session_id, card_id, attempt, result, *, now=None):
    db = mongo_service.db()

    async def transaction(session):
        reviewed_at = srs.ensure_utc_datetime(now) or datetime.now(timezone.utc)
        user = await db.users.find_one({"telegram_id": user_id}, session=session) or {}
        expected_id = f"{user_id}:{srs.get_user_local_date(user, reviewed_at).isoformat()}"
        if session_id != expected_id:
            raise AssignmentConflict("assignment_expired")
        assignment = await db.flashcard_daily_assignments.find_one({"_id": session_id, "user_id": user_id}, session=session)
        if assignment is None:
            raise AssignmentConflict("assignment_changed")
        updated, changed = apply_answer(assignment, card_id, attempt, result, now=reviewed_at)
        if not changed:
            return
        card = await db.flashcards.find_one({"_id": ObjectId(card_id), "user_id": user_id}, session=session)
        if card is None or not await db.flashcard_sets.find_one(
            {"_id": ObjectId(card["set_id"]), "user_id": user_id}, session=session
        ):
            raise AssignmentConflict("card_removed")
        entry = next(e for e in updated["entries"] if e["card_id"] == card_id)
        update = review_update(card, entry, result, user, reviewed_at)
        await db.flashcard_daily_assignments.replace_one({"_id": session_id}, updated, session=session)
        await db.flashcards.update_one({"_id": card["_id"], "user_id": user_id}, update, session=session)
        await db.flashcard_sets.update_one({"_id": ObjectId(card["set_id"]), "user_id": user_id},
                                          {"$set": {"last_studied_at": reviewed_at, "updated_at": reviewed_at}}, session=session)
        await mongo_service.update_flashcard_daily_stats(user_id, result, now=reviewed_at, session=session)

    async with await db.client.start_session() as session:
        await session.with_transaction(transaction)
