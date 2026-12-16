from datetime import datetime, timedelta, timezone
from itertools import count

from bot.services.flashcards_service import (
    build_cards_by_set,
    build_srs_review_update,
    build_today_session_cards,
    prepare_autopilot_state,
)


_ID_COUNTER = count(1)


def make_set(name: str, created_at: datetime, **extra):
    return {
        "_id": f"set-{next(_ID_COUNTER)}",
        "name": name,
        "created_at": created_at,
        "updated_at": created_at,
        **extra,
    }


def make_card(set_id: str, created_at: datetime, **extra):
    return {
        "_id": f"card-{next(_ID_COUNTER)}",
        "set_id": set_id,
        "created_at": created_at,
        "front": extra.pop("front", "front"),
        "back": extra.pop("back", "back"),
        **extra,
    }


def test_first_non_empty_unresolved_set_becomes_active():
    now = datetime(2026, 4, 16, 9, 0, tzinfo=timezone.utc)
    empty_set = make_set("Empty", now - timedelta(days=3))
    first_set = make_set("Deck A", now - timedelta(days=2))
    second_set = make_set("Deck B", now - timedelta(days=1))

    cards = [
        make_card(str(first_set["_id"]), now - timedelta(days=2), srs_status="new"),
        make_card(str(first_set["_id"]), now - timedelta(days=2), srs_status="new"),
        make_card(str(second_set["_id"]), now - timedelta(days=1), srs_status="new"),
    ]
    overview = prepare_autopilot_state(
        [empty_set, first_set, second_set],
        build_cards_by_set(cards),
        user_doc={"trainer_timezone": "Europe/Berlin", "flashcards_daily_new_limit": 10},
        now=now,
    )

    statuses = {item["name"]: item["deck_status"] for item in overview["sets"]}
    assert statuses == {"Empty": "queued", "Deck A": "active", "Deck B": "queued"}
    assert overview["active_set"]["name"] == "Deck A"
    assert overview["next_set"]["name"] == "Deck B"
    assert overview["today_new_count"] == 2


def test_previous_deck_due_cards_do_not_enter_active_today_session():
    now = datetime(2026, 4, 16, 12, 0, tzinfo=timezone.utc)
    completed_set = make_set("Deck 1", now - timedelta(days=3))
    active_set = make_set("Deck 2", now - timedelta(days=2))

    cards = [
        make_card(
            str(completed_set["_id"]),
            now - timedelta(days=3),
            srs_status="known",
            srs_interval=7,
            srs_next_review=now - timedelta(hours=1),
        ),
        make_card(str(active_set["_id"]), now - timedelta(days=2), srs_status="new"),
    ]
    overview = prepare_autopilot_state(
        [completed_set, active_set],
        build_cards_by_set(cards),
        user_doc={"trainer_timezone": "Europe/Berlin", "flashcards_daily_new_limit": 10},
        now=now,
    )

    assert overview["sets"][0]["deck_status"] == "completed"
    assert overview["sets"][1]["deck_status"] == "active"
    assert overview["sets"][0]["due_count"] == 1
    assert overview["today_due_count"] == 0
    assert overview["today_total_due_count"] == 0
    assert overview["today_active_due_count"] == 0
    assert overview["today_backlog_due_count"] == 0
    assert overview["today_new_count"] == 1

    overview["cards_by_set"] = build_cards_by_set(cards)
    overview["now"] = now
    session_cards = build_today_session_cards(overview)
    assert [item["set_name"] for item in session_cards] == ["Deck 2"]
    assert [item["session_type"] for item in session_cards] == ["new"]


def test_dashboard_due_count_uses_only_active_deck():
    now = datetime(2026, 4, 16, 12, 0, tzinfo=timezone.utc)
    completed_set = make_set("Deck 1", now - timedelta(days=3))
    active_set = make_set("Deck 2", now - timedelta(days=2))

    cards = [
        make_card(
            str(completed_set["_id"]),
            now - timedelta(days=3),
            srs_status="known",
            srs_interval=7,
            srs_next_review=now - timedelta(hours=1),
        ),
        make_card(
            str(active_set["_id"]),
            now - timedelta(days=2),
            srs_status="learning",
            srs_interval=1,
            srs_next_review=now - timedelta(minutes=5),
        ),
        make_card(str(active_set["_id"]), now - timedelta(days=2), srs_status="new"),
    ]

    overview = prepare_autopilot_state(
        [completed_set, active_set],
        build_cards_by_set(cards),
        user_doc={"trainer_timezone": "Europe/Berlin", "flashcards_daily_new_limit": 10},
        now=now,
    )

    assert overview["sets"][0]["due_count"] == 1
    assert overview["today_due_count"] == 1
    assert overview["today_total_due_count"] == 1
    assert overview["today_active_due_count"] == 1
    assert overview["today_backlog_due_count"] == 0
    assert overview["today_new_count"] == 1


def test_next_deck_is_blocked_until_tomorrow_after_completion_today():
    now = datetime(2026, 4, 16, 18, 30, tzinfo=timezone.utc)
    completed_today = make_set(
        "Deck 1",
        now - timedelta(days=4),
        deck_status="completed",
        completed_at=now - timedelta(hours=1),
    )
    queued_next = make_set("Deck 2", now - timedelta(days=2))
    cards = [
        make_card(
            str(completed_today["_id"]),
            now - timedelta(days=4),
            srs_status="known",
            srs_interval=14,
            srs_next_review=now + timedelta(days=1),
        ),
        make_card(str(queued_next["_id"]), now - timedelta(days=2), srs_status="new"),
    ]

    overview = prepare_autopilot_state(
        [completed_today, queued_next],
        build_cards_by_set(cards),
        user_doc={"trainer_timezone": "Europe/Berlin", "flashcards_daily_new_limit": 10},
        now=now,
    )

    assert overview["active_set"] is None
    assert overview["next_set"]["name"] == "Deck 2"
    assert overview["activation_blocked_today"] is True
    assert overview["today_new_count"] == 0


def test_newly_completed_active_deck_does_not_unlock_next_deck_same_day():
    now = datetime(2026, 5, 11, 12, 6, 55, tzinfo=timezone.utc)
    active_set = make_set(
        "Deck 1",
        now - timedelta(days=4),
        deck_status="active",
        activated_at=now - timedelta(days=1),
        last_studied_at=now,
        updated_at=now,
    )
    queued_next = make_set("Deck 2", now - timedelta(days=2))
    cards = [
        make_card(
            str(active_set["_id"]),
            now - timedelta(days=4),
            srs_status="known",
            srs_interval=14,
            srs_next_review=now + timedelta(days=14),
            last_reviewed_at=now,
        ),
        make_card(str(queued_next["_id"]), now - timedelta(days=2), srs_status="new"),
    ]

    overview = prepare_autopilot_state(
        [active_set, queued_next],
        build_cards_by_set(cards),
        user_doc={"trainer_timezone": "Europe/Berlin", "flashcards_daily_new_limit": 10},
        now=now,
    )

    assert overview["active_set"] is None
    assert overview["next_set"]["name"] == "Deck 2"
    assert overview["sets"][0]["deck_status"] == "completed"
    assert overview["sets"][1]["deck_status"] == "queued"
    assert overview["activation_blocked_today"] is True
    assert overview["today_new_count"] == 0


def test_next_deck_opens_when_active_learning_cards_are_not_due_today():
    now = datetime(2026, 6, 20, 9, 0, tzinfo=timezone.utc)
    waiting_set = make_set(
        "Waiting Deck",
        now - timedelta(days=4),
        deck_status="active",
        activated_at=now - timedelta(days=3),
        last_studied_at=now - timedelta(hours=12),
    )
    next_set = make_set("Next Deck", now - timedelta(days=2))
    cards = [
        make_card(
            str(waiting_set["_id"]),
            now - timedelta(days=4),
            srs_status="learning",
            srs_interval=1,
            srs_next_review=now + timedelta(hours=12),
            last_reviewed_at=now - timedelta(hours=12),
        ),
        make_card(str(next_set["_id"]), now - timedelta(days=2), srs_status="new"),
        make_card(str(next_set["_id"]), now - timedelta(days=2), srs_status="new"),
    ]

    overview = prepare_autopilot_state(
        [waiting_set, next_set],
        build_cards_by_set(cards),
        user_doc={"trainer_timezone": "Europe/Berlin", "flashcards_daily_new_limit": 10},
        now=now,
    )

    assert overview["sets"][0]["deck_status"] == "queued"
    assert overview["sets"][1]["deck_status"] == "active"
    assert overview["active_set"]["name"] == "Next Deck"
    assert overview["today_due_count"] == 0
    assert overview["today_new_count"] == 2


def test_session_limits_new_cards_to_daily_budget():
    now = datetime(2026, 4, 16, 12, 0, tzinfo=timezone.utc)
    active_set = make_set("Deck A", now - timedelta(days=3))
    queued_set = make_set("Deck B", now - timedelta(days=2))
    cards = [
        make_card(str(active_set["_id"]), now - timedelta(days=2), srs_status="new", front=f"n-{idx}")
        for idx in range(12)
    ]
    cards.append(
        make_card(
            str(active_set["_id"]),
            now - timedelta(days=2),
            srs_status="learning",
            srs_next_review=now - timedelta(minutes=5),
            front="active-due-card",
        )
    )
    cards.append(
        make_card(
            str(queued_set["_id"]),
            now - timedelta(days=1),
            srs_status="learning",
            srs_next_review=now - timedelta(minutes=10),
            front="due-card",
        )
    )

    overview = prepare_autopilot_state(
        [active_set, queued_set],
        build_cards_by_set(cards),
        user_doc={"trainer_timezone": "Europe/Berlin", "flashcards_daily_new_limit": 10},
        now=now,
    )
    overview["cards_by_set"] = build_cards_by_set(cards)
    overview["now"] = now

    session_cards = build_today_session_cards(overview)
    assert len(session_cards) == 11
    assert session_cards[0]["session_type"] == "due"
    assert all(item["set_name"] == "Deck A" for item in session_cards)
    assert sum(1 for item in session_cards if item["session_type"] == "new") == 10


def apply_overview_updates(raw_sets, overview):
    for change in overview["updates"]:
        target = next(item for item in raw_sets if item["_id"] == change["set_id"])
        target.update(change["update"]["$set"])
        for field in change["update"].get("$unset", {}):
            target.pop(field, None)


def test_requeued_last_card_does_not_temporarily_activate_next_deck():
    now = datetime(2026, 9, 9, 5, 25, tzinfo=timezone.utc)
    current = make_set("Current", now - timedelta(days=2), deck_status="active",
                       activated_at=now - timedelta(days=1))
    following = make_set("Following", now - timedelta(days=1))
    card = make_card(current["_id"], now - timedelta(days=2), srs_status="new")
    cards = [card, make_card(following["_id"], now, srs_status="new")]
    raw_sets = [current, following]

    # The UI repeats a failed card in the same session, although SRS moves it to tomorrow.
    card.update(build_srs_review_update(card, "dontknow", now=now)["$set"])
    current["last_studied_at"] = now
    overview = prepare_autopilot_state(raw_sets, build_cards_by_set(cards), now=now)
    assert overview["active_set"]["_id"] == current["_id"]
    assert overview["today_new_count"] == 0
    apply_overview_updates(raw_sets, overview)
    assert following.get("activated_at") is None

    # Finishing that repeated card must block the following deck on the very first read.
    later = now + timedelta(seconds=8)
    card.update(build_srs_review_update(card, "know", now=later)["$set"])
    current["last_studied_at"] = later
    overview = prepare_autopilot_state(raw_sets, build_cards_by_set(cards), now=later)
    assert overview["activation_blocked_today"] is True
    assert overview["active_set"] is None
    apply_overview_updates(raw_sets, overview)
    overview = prepare_autopilot_state(raw_sets, build_cards_by_set(cards), now=later)
    assert overview["active_set"] is None
    assert following.get("activated_at") is None


def test_older_due_deck_does_not_replace_current_unfinished_deck():
    now = datetime(2026, 9, 9, 12, tzinfo=timezone.utc)
    older = make_set("Older", now - timedelta(days=3), deck_status="queued")
    current = make_set("Current", now - timedelta(days=2), deck_status="active",
                       activated_at=now - timedelta(hours=2))
    cards = [
        make_card(older["_id"], now, srs_status="learning", srs_next_review=now),
        make_card(current["_id"], now, srs_status="new"),
    ]
    overview = prepare_autopilot_state([older, current], build_cards_by_set(cards), now=now)
    assert overview["active_set"]["_id"] == current["_id"]


def test_waiting_deck_stays_active_until_local_day_changes():
    before_midnight = datetime(2026, 9, 9, 20, 59, tzinfo=timezone.utc)
    current = make_set("Current", before_midnight - timedelta(days=2), deck_status="active",
                       activated_at=before_midnight - timedelta(days=1),
                       last_studied_at=before_midnight)
    following = make_set("Following", before_midnight - timedelta(days=1))
    cards = [
        make_card(current["_id"], before_midnight, srs_status="learning",
                  srs_next_review=before_midnight + timedelta(days=1),
                  last_reviewed_at=before_midnight),
        make_card(following["_id"], before_midnight, srs_status="new"),
    ]
    raw_sets = [current, following]
    user = {"trainer_timezone": "Europe/Kiev"}
    overview = prepare_autopilot_state(raw_sets, build_cards_by_set(cards), user_doc=user, now=before_midnight)
    assert overview["active_set"]["_id"] == current["_id"]
    apply_overview_updates(raw_sets, overview)
    overview = prepare_autopilot_state(raw_sets, build_cards_by_set(cards), user_doc=user,
                                       now=before_midnight + timedelta(minutes=1))
    assert overview["today_local_date"] == "2026-09-10"
    assert overview["active_set"]["_id"] == following["_id"]


def test_completed_deck_unlocks_next_at_local_midnight():
    before_midnight = datetime(2026, 9, 9, 20, 59, tzinfo=timezone.utc)
    current = make_set("Current", before_midnight - timedelta(days=2), deck_status="completed",
                       completed_at=before_midnight)
    following = make_set("Following", before_midnight - timedelta(days=1))
    cards = [make_card(current["_id"], before_midnight, srs_status="known"),
             make_card(following["_id"], before_midnight, srs_status="new")]
    raw_sets = [current, following]
    user = {"trainer_timezone": "Europe/Kiev"}
    overview = prepare_autopilot_state(raw_sets, build_cards_by_set(cards), user_doc=user, now=before_midnight)
    assert overview["activation_blocked_today"] is True
    assert overview["active_set"] is None
    apply_overview_updates(raw_sets, overview)
    overview = prepare_autopilot_state(raw_sets, build_cards_by_set(cards), user_doc=user,
                                       now=before_midnight + timedelta(minutes=1))
    assert overview["activation_blocked_today"] is False
    assert overview["active_set"]["_id"] == following["_id"]


def test_srs_interval_progression_is_preserved():
    now = datetime(2026, 4, 16, 12, 0, tzinfo=timezone.utc)
    card = {"srs_interval": 14}

    know_update = build_srs_review_update(card, "know", now=now)
    dont_know_update = build_srs_review_update(card, "dontknow", now=now)

    assert know_update["$set"]["srs_interval"] == 30
    assert know_update["$set"]["srs_next_review"] == now + timedelta(days=30)
    assert dont_know_update["$set"]["srs_interval"] == 1
    assert dont_know_update["$set"]["srs_next_review"] == now + timedelta(days=1)


if __name__ == "__main__":
    test_first_non_empty_unresolved_set_becomes_active()
    test_previous_deck_due_cards_do_not_enter_active_today_session()
    test_dashboard_due_count_uses_only_active_deck()
    test_next_deck_is_blocked_until_tomorrow_after_completion_today()
    test_newly_completed_active_deck_does_not_unlock_next_deck_same_day()
    test_next_deck_opens_when_active_learning_cards_are_not_due_today()
    test_session_limits_new_cards_to_daily_budget()
    test_srs_interval_progression_is_preserved()
    print("flashcards_service_tests_ok")
