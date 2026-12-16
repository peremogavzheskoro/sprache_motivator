"""Pure tests plus opt-in transaction tests against an isolated Mongo database.

Set FLASHCARDS_TEST_MONGODB_URI to a replica-set URI to run integration tests.
Only a randomly named sprache_flashcards_test_* database is written/deleted.
"""
import asyncio
import os
import unittest
from pathlib import Path
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from bson import ObjectId
from bson import json_util
from motor.motor_asyncio import AsyncIOMotorClient

from bot.services import flashcards_daily_service as daily, flashcards_service as srs, mongo_service


NOW = datetime(2026, 9, 9, 12, tzinfo=timezone.utc)
USER = {"telegram_id": 1000, "trainer_timezone": "Europe/Berlin"}


def fixtures():
    sets = [{"_id": ObjectId(), "user_id": 1000, "name": name,
             "created_at": NOW - timedelta(days=10 - i)} for i, name in enumerate(("A", "B", "C", "Old"))]
    cards = []
    for deck in sets[:3]:
        cards.extend({"_id": ObjectId(), "user_id": 1000, "set_id": str(deck["_id"]),
                      "front": f"word-{i}", "back": "answer", "srs_status": "new",
                      "created_at": NOW - timedelta(days=4, minutes=15 - i)} for i in range(15))
    cards.extend({"_id": ObjectId(), "user_id": 1000, "set_id": str(sets[3]["_id"]),
                  "front": f"old-{i}", "back": "answer", "srs_status": "learning" if i == 1 else "known",
                  "srs_interval": 7, "srs_next_review": NOW - timedelta(days=2),
                  "created_at": NOW - timedelta(days=9)} for i in range(60))
    return sets, cards


class DailyRulesTests(unittest.TestCase):
    def setUp(self):
        self.sets, self.cards = fixtures()
        self.rotation = daily.seed_rotation(1000, self.sets, USER, NOW - timedelta(days=1))

    def assignment(self, now=NOW):
        return daily.build_assignment(1000, self.sets, self.cards, self.rotation, USER, now)

    def test_limits_priority_and_fixed_assignment(self):
        plan, _ = self.assignment()
        self.assertEqual(len(plan["entries"]), 15)
        self.assertEqual(sum(e["kind"] == "new" for e in plan["entries"]), 10)
        self.assertEqual(sum(e["kind"] == "due" for e in plan["entries"]), 5)
        error = next(c for c in self.cards if c["srs_status"] == "learning")
        self.assertEqual(plan["queue"][0], str(error["_id"]))
        extra = deepcopy(self.cards[0]); extra["_id"] = ObjectId()
        overview = daily.build_overview(plan, self.sets, self.cards + [extra], USER, NOW + timedelta(hours=3))
        self.assertEqual(len(overview["session_cards"]), 15)
        self.assertEqual(overview["today_due_count"], 5)
        self.assertEqual(overview["today_backlog_due_count"], 5)

    def test_calendar_skips_absences_and_returns_unfinished_after_circle(self):
        by_set = srs.build_cards_by_set(self.cards)
        selected, rotation = daily.select_calendar_deck(self.rotation, self.sets, by_set, NOW.date())
        self.assertEqual(selected, str(self.sets[0]["_id"]))
        selected, _ = daily.select_calendar_deck(rotation, self.sets, by_set, (NOW + timedelta(days=2)).date())
        self.assertEqual(selected, str(self.sets[2]["_id"]))
        selected, _ = daily.select_calendar_deck(rotation, self.sets, by_set, (NOW + timedelta(days=3)).date())
        self.assertEqual(selected, str(self.sets[0]["_id"]))

    def test_midnight_and_dst_use_local_dates(self):
        for before, after in (
            (datetime(2026, 3, 28, 22, 59, tzinfo=timezone.utc), datetime(2026, 3, 28, 23, tzinfo=timezone.utc)),
            (datetime(2026, 3, 29, 21, 59, tzinfo=timezone.utc), datetime(2026, 3, 29, 22, tzinfo=timezone.utc)),
            (datetime(2026, 10, 25, 22, 59, tzinfo=timezone.utc), datetime(2026, 10, 25, 23, tzinfo=timezone.utc)),
        ):
            rotation = daily.seed_rotation(1000, self.sets, USER, before - timedelta(days=1))
            first, rotation = daily.build_assignment(1000, self.sets, self.cards, rotation, USER, before)
            second, _ = daily.build_assignment(1000, self.sets, self.cards, rotation, USER, after)
            self.assertNotEqual(first["_id"], second["_id"])
            self.assertNotEqual(first["set_id"], second["set_id"])

    def test_unlimited_errors_then_two_successes_and_duplicates(self):
        plan, _ = self.assignment()
        cid = plan["queue"][0]
        plan["entries"] = [plan["entries"][0]]
        plan["queue"] = [cid]
        results = ["dontknow"] * 35 + ["know", "dontknow", "know", "know"]
        for attempt, result in enumerate(results, 1):
            now = NOW
            plan, changed = daily.apply_answer(plan, cid, attempt, result, now=now)
            self.assertTrue(changed)
            duplicate, changed = daily.apply_answer(plan, cid, attempt, result, now=now)
            self.assertFalse(changed)
            self.assertEqual(plan, duplicate)
            if attempt < len(results):
                self.assertEqual(plan["queue"], [cid])
                overview = daily.build_overview(plan, self.sets, self.cards, USER, now)
                self.assertEqual(overview["session_state"], "ready")
                self.assertEqual(overview["remaining_cards"], 1)
                self.assertEqual(overview["session_cards"][0]["attempt"], attempt + 1)
                self.assertIsNone(overview["next_available_at"])
                plan["entries"][0]["ready_at"] = now + timedelta(seconds=30)
                self.assertEqual(daily.available_queue(plan, now), ([cid], None))
        self.assertEqual(plan["entries"][0]["success_streak"], 2)
        self.assertEqual(plan["queue"], [])
        self.assertEqual(daily.build_overview(plan, self.sets, self.cards, USER, now)["session_state"], "completed")

    def test_reinsert_after_three_others_or_all_remaining(self):
        for count in (2, 3, 4, 8):
            plan, _ = self.assignment()
            plan["entries"] = plan["entries"][:count]
            plan["queue"] = plan["queue"][:count]
            cid = plan["queue"][0]
            others = plan["queue"][1:]
            plan, _ = daily.apply_answer(plan, cid, 1, "dontknow", now=NOW)
            self.assertEqual(plan["queue"].index(cid), min(3, count - 1))
            for other in others[:3]:
                plan, _ = daily.apply_answer(plan, other, 1, "know", now=NOW)
            self.assertEqual(plan["queue"][0], cid)

    def test_learning_streak_resets_and_srs_advances_only_at_graduation(self):
        card = next(c for c in self.cards if c["srs_status"] == "known")
        entry = daily.make_entry(card, "due")
        plan = {"entries": [entry], "queue": [entry["card_id"]]}
        update = daily.review_update(card, {**entry, "completed": True}, "know", USER, NOW)
        self.assertGreater(update["$set"]["srs_interval"], 7)
        for i, result in enumerate(("dontknow", "know", "dontknow", "know", "know")):
            now = NOW + timedelta(seconds=i * 30)
            plan, _ = daily.apply_answer(plan, entry["card_id"], i + 1, result, now=now)
            current = plan["entries"][0]
            self.assertEqual(current["success_streak"], (0, 1, 0, 1, 2)[i])
            update = daily.review_update(card, current, result, USER, now)
            if i < 4:
                self.assertNotIn("srs_interval", update["$set"])
                self.assertEqual(update["$set"]["srs_status"], "learning")
            else:
                self.assertEqual(update["$set"]["srs_interval"], 1)
                self.assertEqual(update["$set"]["srs_next_review"], daily.next_local_review(USER, now))
                self.assertIn("flashcards_learning", update["$unset"])

    def test_carry_priority_and_local_review_dates(self):
        for count, due_count, new_count in ((1, 5, 9), (12, 3, 0), (15, 0, 0)):
            cards = deepcopy(self.cards)
            for i, card in enumerate(cards[:count]):
                card.update(srs_status="learning", flashcards_learning={
                    "success_streak": 1, "started_at": NOW - timedelta(minutes=i),
                    "last_answer_at": NOW - timedelta(minutes=1), "ready_at": NOW})
            plan, _ = daily.build_assignment(1000, self.sets, cards, self.rotation, USER, NOW)
            self.assertEqual([e["kind"] for e in plan["entries"]], ["carry"] * count + ["due"] * due_count + ["new"] * new_count)
            self.assertEqual(plan["queue"][0], str(cards[count - 1]["_id"]))
            self.assertEqual(plan["entries"][0]["success_streak"], 1)
            self.assertEqual(len(set(plan["queue"])), 15)
        due = {"srs_status": "known", "srs_next_review": NOW + timedelta(hours=9)}
        self.assertTrue(daily.review_due_today(due, USER, NOW))  # Later today still belongs to today's review batch.
        due["srs_next_review"] = NOW + timedelta(hours=10)
        self.assertFalse(daily.review_due_today(due, USER, NOW))  # Berlin midnight.
        for now, expected in ((datetime(2026, 3, 28, 23, tzinfo=timezone.utc), datetime(2026, 3, 29, 22, tzinfo=timezone.utc)),
                              (datetime(2026, 10, 24, 22, tzinfo=timezone.utc), datetime(2026, 10, 25, 23, tzinfo=timezone.utc))):
            self.assertEqual(daily.next_local_review(USER, now), expected)

    def test_legacy_upgrade_preserves_membership_successes_history_and_later_success(self):
        plan, _ = self.assignment()
        plan.pop("schema_version")
        for entry, answers in zip(plan["entries"], (["dontknow", "dontknow"], ["know"], ["dontknow", "dontknow"])):
            entry["answers"] = answers
        plan["queue"] = plan["queue"][3:]
        upgraded, patches = daily.upgrade_assignment(plan, self.cards, NOW)
        self.assertEqual(len(upgraded["entries"]), 15)
        self.assertEqual([e["answers"] for e in upgraded["entries"]], [e["answers"] for e in plan["entries"]])
        self.assertIn(plan["entries"][0]["card_id"], upgraded["queue"])
        self.assertTrue(upgraded["entries"][1]["completed"])
        self.assertTrue(upgraded["entries"][2]["completed"])  # Card is now known after a later answer.
        self.assertEqual(len(patches), 1)
        self.assertEqual(daily.upgrade_assignment(upgraded, self.cards, NOW), (upgraded, []))

    def test_wrong_card_order_attempt_and_conflicting_duplicate_rejected(self):
        plan, _ = self.assignment()
        for cid, attempt in ((str(ObjectId()), 1), (plan["queue"][0], 2), (plan["queue"][1], 1)):
            with self.assertRaises(daily.AssignmentConflict):
                daily.apply_answer(plan, cid, attempt, "know")
        cid = plan["queue"][0]
        plan, _ = daily.apply_answer(plan, cid, 1, "know")
        with self.assertRaises(daily.AssignmentConflict):
            daily.apply_answer(plan, cid, 1, "dontknow")

    def test_deleted_cards_not_replaced_and_reviews_without_new_decks(self):
        plan, _ = self.assignment()
        deleted = plan["queue"][0]
        overview = daily.build_overview(plan, self.sets, [c for c in self.cards if str(c["_id"]) != deleted], USER, NOW)
        self.assertEqual(overview["remaining_cards"], 14)
        for c in self.cards:
            c["srs_status"] = "known"
            c["srs_next_review"] = NOW - timedelta(days=1)
        plan, _ = self.assignment()
        self.assertIsNone(plan["set_id"])
        self.assertEqual(len(plan["queue"]), 5)

    def test_new_decks_append_and_empty_completed_deleted_are_skipped(self):
        self.cards = [c for c in self.cards if c["set_id"] != str(self.sets[0]["_id"])]
        self.sets = self.sets[1:]
        plan, rotation = self.assignment()
        self.assertEqual(plan["set_id"], str(self.sets[0]["_id"]))
        added = {"_id": ObjectId(), "name": "Added", "created_at": NOW - timedelta(days=100)}
        self.sets.append(added)
        _, rotation = daily.select_calendar_deck(rotation, self.sets, srs.build_cards_by_set(self.cards), (NOW + timedelta(days=1)).date())
        self.assertEqual(rotation["order"][-1], str(added["_id"]))

    def test_rollout_starts_tomorrow_after_last_assigned_deck(self):
        self.sets[0].update(deck_status="active", activated_at=NOW - timedelta(days=2))
        rotation = daily.seed_rotation(1000, self.sets, USER, NOW)
        self.assertEqual(rotation["enabled_date"], "2026-09-10")
        selected, _ = daily.select_calendar_deck(rotation, self.sets, srs.build_cards_by_set(self.cards), (NOW + timedelta(days=1)).date())
        self.assertEqual(selected, str(self.sets[1]["_id"]))


class PhasedRulesTests(unittest.TestCase):
    def setUp(self):
        self.sets, self.cards = fixtures()
        self.rotation = daily.seed_rotation(1000, self.sets, USER, NOW - timedelta(days=1))
        self.rotation["phased_enabled_date"] = NOW.date().isoformat()

    def build(self, now=NOW):
        return daily.build_assignment(1000, self.sets, self.cards, self.rotation, USER, now)[0]

    def test_forty_new_words_then_thirty_reviews_without_interleaving(self):
        for _ in range(25):
            card = deepcopy(self.cards[0]); card["_id"] = ObjectId(); self.cards.append(card)
        plan = self.build()
        o = daily.build_overview(plan, self.sets, self.cards, USER, NOW)
        self.assertEqual((o["learning_total"], o["review_total"], o["total_cards"]), (40, 30, 70))
        self.assertIsNone(o["daily_new_limit"])
        self.assertEqual(len(o["session_cards"]), 40)
        attempts = 0
        while o["phase"] == "learning":
            card = o["session_cards"][0]
            self.assertEqual(card["set_id"], str(self.sets[0]["_id"]))
            plan, _ = daily.apply_answer(plan, card["_id"], card["attempt"], "know", now=NOW)
            attempts += 1
            o = daily.build_overview(plan, self.sets, self.cards, USER, NOW)
        self.assertEqual(attempts, 80)
        self.assertEqual((o["phase"], o["learning_completed"], o["review_remaining"]), ("review", 40, 30))
        while o["remaining_cards"]:
            card = o["session_cards"][0]
            plan, _ = daily.apply_answer(plan, card["_id"], card["attempt"], "know", now=NOW)
            o = daily.build_overview(plan, self.sets, self.cards, USER, NOW)
        self.assertEqual((o["phase"], o["review_completed"]), ("completed", 30))

    def test_reviews_recent_local_day_then_unfinished_due_and_id(self):
        old = self.cards[45:]
        for i, card in enumerate(old):
            card["last_reviewed_at"] = NOW - timedelta(days=1 + i // 12)
        # Two times on the same local date: unfinished wins despite the earlier hour.
        old[0]["last_reviewed_at"] = NOW - timedelta(days=1) + timedelta(hours=2)
        old[1]["last_reviewed_at"] = NOW - timedelta(days=1, hours=1)
        old[0]["srs_next_review"] = NOW - timedelta(days=20)
        old[2]["srs_next_review"] = NOW + timedelta(days=1)  # Not due.
        old[3]["last_reviewed_at"] = NOW  # Already practised today.
        plan = self.build()
        reviews = [e for e in plan["entries"] if e["phase"] == "review"]
        ids = [e["card_id"] for e in reviews]
        self.assertEqual(ids[0], str(old[1]["_id"]))
        self.assertEqual(ids[1], str(old[0]["_id"]))
        self.assertNotIn(str(old[2]["_id"]), ids)
        self.assertNotIn(str(old[3]["_id"]), ids)
        self.assertEqual(len(ids), 30)
        days = [daily.last_practice_date(next(c for c in old if str(c["_id"]) == cid), USER) for cid in ids]
        self.assertEqual(days, sorted(days, reverse=True))

    def test_unfinished_deck_eligible_no_duplicates_and_deleted_learning_advances(self):
        for c in self.cards[:15]:
            c.update(srs_status="learning", flashcards_learning={"success_streak": 1, "started_at": NOW - timedelta(days=1)})
        plan = self.build()
        self.assertEqual(plan["set_id"], str(self.sets[0]["_id"]))
        self.assertTrue(all(e["success_streak"] == 1 for e in plan["entries"] if e["phase"] == "learning"))
        self.assertEqual(len(plan["queue"]), len(set(plan["queue"])))
        remaining = [c for c in self.cards if c["set_id"] != plan["set_id"]]
        o = daily.build_overview(plan, self.sets, remaining, USER, NOW)
        self.assertEqual((o["phase"], o["learning_total"], o["review_total"]), ("review", 0, 30))
        self.cards = [c for c in self.cards if c["srs_status"] == "known"]
        o = daily.build_overview(self.build(), self.sets, self.cards, USER, NOW)
        self.assertEqual((o["phase"], o["learning_total"]), ("review", 0))
        self.cards = []
        self.assertEqual(daily.build_overview(self.build(), self.sets, self.cards, USER, NOW)["phase"], "completed")


@unittest.skipUnless(os.environ.get("FLASHCARDS_TEST_MONGODB_URI"), "isolated replica-set URI not configured")
class DailyTransactionTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.client = AsyncIOMotorClient(os.environ["FLASHCARDS_TEST_MONGODB_URI"], serverSelectionTimeoutMS=10000)
        self.database_name = "sprache_flashcards_test_" + uuid4().hex[:12]
        self.db = self.client[self.database_name]
        self.previous_db = mongo_service._db
        mongo_service._db = self.db
        self.addAsyncCleanup(self.cleanup_database)
        self.sets, self.cards = fixtures()
        await self.db.users.insert_one(dict(USER))
        await self.db.flashcard_sets.insert_many(self.sets)
        await self.db.flashcards.insert_many(self.cards)
        await self.db.daily_stats.create_index([("user_id", 1), ("date", 1)], unique=True)
        await daily.initialize(self.db, NOW - timedelta(days=1))
        # Keep the v2 regression suite on its historical rollout rules.
        await self.db.flashcard_rotations.update_one({"_id": 1000}, {"$set": {"phased_enabled_date": "2099-01-01"}})

    async def cleanup_database(self):
        mongo_service._db = self.previous_db
        assert self.database_name.startswith("sprache_flashcards_test_")
        await self.client.drop_database(self.database_name)
        self.client.close()

    async def test_concurrent_creation_duplicate_review_resume_and_expiry(self):
        overviews = await asyncio.gather(*(daily.get_overview(1000, now=NOW) for _ in range(4)))
        self.assertEqual(await self.db.flashcard_daily_assignments.count_documents({}), 1)
        self.assertTrue(all(o["session_cards"] == overviews[0]["session_cards"] for o in overviews))
        overview = overviews[0]
        card = overview["session_cards"][0]
        await asyncio.gather(*(daily.review(1000, overview["session_id"], card["_id"], 1, "know", now=NOW) for _ in range(4)))
        stats = await self.db.daily_stats.find_one({"user_id": 1000})
        self.assertEqual(stats["flashcard_reviews"], 1)
        reviewed = await self.db.flashcards.find_one({"_id": ObjectId(card["_id"])})
        self.assertEqual(reviewed["srs_correct"], 1)
        reopened = await daily.get_overview(1000, now=NOW + timedelta(hours=1))
        self.assertEqual(reopened["remaining_cards"], 15)
        self.assertEqual(reopened["session_cards"][3]["_id"], card["_id"])
        self.assertEqual(reopened["session_cards"][3]["success_streak"], 1)
        with self.assertRaises(daily.AssignmentConflict):
            await daily.review(1000, overview["session_id"], card["_id"], 1, "know", now=NOW + timedelta(days=1))

    async def test_repeated_errors_do_not_finish_and_learning_has_one_day_interval(self):
        overview = await daily.get_overview(1000, now=NOW)
        attempts = 0
        now = NOW
        while overview["remaining_cards"]:
            if overview["session_state"] == "waiting":
                now = datetime.fromisoformat(overview["next_available_at"])
                overview = await daily.get_overview(1000, now=now)
            card = overview["session_cards"][0]
            result = "dontknow" if card["attempt"] <= 5 else "know"
            await daily.review(1000, overview["session_id"], card["_id"], card["attempt"], result, now=now)
            attempts += 1
            self.assertLessEqual(attempts, 105)
            overview = await daily.get_overview(1000, now=now)
        self.assertEqual(attempts, 105)
        self.assertEqual(overview["remaining_cards"], 0)
        reviewed = await self.db.flashcards.find_one({"_id": ObjectId(card["_id"])})
        self.assertEqual(reviewed["srs_interval"], 1)
        self.assertEqual(srs.ensure_utc_datetime(reviewed["srs_next_review"]), daily.next_local_review(USER, now))
        self.assertNotIn("flashcards_learning", reviewed)
        self.assertEqual((await self.db.daily_stats.find_one({"user_id": 1000}))["flashcard_reviews"], 105)
        self.assertEqual((await daily.get_overview(1000, now=now + timedelta(hours=1)))["remaining_cards"], 0)

    async def test_carry_survives_midnight_and_last_card_resumes_without_wait(self):
        overview = await daily.get_overview(1000, now=NOW)
        card = overview["session_cards"][0]
        await daily.review(1000, overview["session_id"], card["_id"], 1, "know", now=NOW)
        tomorrow = await daily.get_overview(1000, now=NOW + timedelta(days=1))
        self.assertEqual(tomorrow["today_new_count"], 9)
        self.assertEqual(tomorrow["today_due_count"], 5)
        self.assertEqual(tomorrow["today_carry_count"], 1)
        self.assertEqual(tomorrow["session_cards"][0]["success_streak"], 1)
        self.assertEqual(tomorrow["session_cards"][0]["_id"], card["_id"])
        await daily.review(1000, tomorrow["session_id"], card["_id"], 1, "know", now=NOW + timedelta(days=1))
        self.assertNotIn("flashcards_learning", await self.db.flashcards.find_one({"_id": ObjectId(card["_id"])}))
        # Leave a single pending new word, and verify immediate recall via another client.
        plan = await self.db.flashcard_daily_assignments.find_one({"_id": tomorrow["session_id"]})
        single = next(e for e in plan["entries"] if e["kind"] == "new")
        plan.update(entries=[single], queue=[single["card_id"]])
        await self.db.flashcard_daily_assignments.replace_one({"_id": plan["_id"]}, plan)
        await daily.review(1000, plan["_id"], single["card_id"], 1, "know", now=NOW + timedelta(days=1))
        another = AsyncIOMotorClient(os.environ["FLASHCARDS_TEST_MONGODB_URI"])
        try:
            mongo_service._db = another[self.database_name]
            resumed = await daily.get_overview(1000, now=NOW + timedelta(days=1))
            self.assertEqual(resumed["session_state"], "ready")
            self.assertEqual(resumed["remaining_cards"], 1)
            ready = await daily.get_overview(1000, now=NOW + timedelta(days=1, seconds=30))
            self.assertEqual(ready["session_cards"][0]["success_streak"], 1)
        finally:
            mongo_service._db = self.db
            another.close()

    async def test_migration_recovers_only_latest_assignment(self):
        rotation = await self.db.flashcard_rotations.find_one({"_id": 1000})
        for days_ago, index in ((2, 0), (1, 1)):
            date = NOW - timedelta(days=days_ago)
            cid = str(self.cards[index]["_id"])
            plan = {"_id": f"1000:{date.date().isoformat()}", "user_id": 1000, "local_date": date.date().isoformat(),
                    "created_at": date, "set_id": str(self.sets[0]["_id"]),
                    "entries": [{"card_id": cid, "kind": "new", "answers": ["dontknow", "dontknow"]}], "queue": []}
            await self.db.flashcard_daily_assignments.insert_one(plan)
            await self.db.flashcards.update_one({"_id": ObjectId(cid)}, {"$set": {"srs_status": "learning", "last_reviewed_at": date}})
        overview = await daily.get_overview(1000, now=NOW)
        self.assertEqual(overview["today_carry_count"], 1)
        self.assertEqual(overview["session_cards"][0]["_id"], str(self.cards[1]["_id"]))
        self.assertEqual(await self.db.flashcards.count_documents({"flashcards_learning": {"$exists": True}}), 1)
        updated_rotation = await self.db.flashcard_rotations.find_one({"_id": 1000})
        self.assertEqual(updated_rotation["order"], rotation["order"])

    @unittest.skipUnless(os.environ.get("FLASHCARDS_TEST_SNAPSHOT_PATH"), "real-data snapshot not configured")
    async def test_real_data_copy_migration_keeps_today_fixed_and_recovers_last_studied(self):
        snapshot = json_util.loads(Path(os.environ["FLASHCARDS_TEST_SNAPSHOT_PATH"]).read_text(encoding="utf-8-sig"))
        uid = snapshot["user_id"]
        now = srs.ensure_utc_datetime(snapshot["captured_at"])
        assert self.db.name == self.database_name and self.database_name.startswith("sprache_flashcards_test_")
        collections = ("users", "flashcard_sets", "flashcards", "flashcard_daily_assignments", "flashcard_rotations")
        for name in collections:
            await self.db[name].delete_many({})
            if snapshot[name]:
                await self.db[name].insert_many(deepcopy(snapshot[name]))
        before_cards = {c["_id"]: c for c in await self.db.flashcards.find({}).to_list(None)}
        today_key = f"{uid}:{srs.get_user_local_date(snapshot['users'][0], now).isoformat()}"
        before_today = await self.db.flashcard_daily_assignments.find_one({"_id": today_key})
        old_plans = await self.db.flashcard_daily_assignments.find({}).sort("local_date", -1).to_list(None)
        studied = next((p for p in old_plans if any(e["answers"] for e in p["entries"])), None)
        expected_recovered = {e["card_id"] for e in (studied or {}).get("entries", [])
                              if e["answers"] and e["answers"][-1] == "dontknow"
                              and ObjectId(e["card_id"]) in before_cards
                              and srs.get_srs_status(before_cards[ObjectId(e["card_id"])] ) != "known"}
        overview = await daily.get_overview(uid, now=now)
        after_today = await self.db.flashcard_daily_assignments.find_one({"_id": today_key})
        if before_today:
            self.assertEqual([e["card_id"] for e in after_today["entries"]], [e["card_id"] for e in before_today["entries"]])
        recovered = set()
        for after in await self.db.flashcards.find({}).to_list(None):
            if after.get("flashcards_learning"):
                recovered.add(str(after["_id"]))
            self.assertEqual({k: v for k, v in after.items() if k != "flashcards_learning"},
                             {k: v for k, v in before_cards[after["_id"]].items() if k != "flashcards_learning"})
        self.assertEqual(recovered, expected_recovered)
        for old in old_plans:
            new = await self.db.flashcard_daily_assignments.find_one({"_id": old["_id"]})
            self.assertEqual([e["answers"] for e in new["entries"]], [e["answers"] for e in old["entries"]])
        resumed = await daily.get_overview(uid, now=now)
        self.assertEqual(overview["session_cards"], resumed["session_cards"])
        tomorrow = await daily.get_overview(uid, now=now + timedelta(days=1))
        self.assertEqual(tomorrow["learning_version"], 3)
        self.assertLessEqual(tomorrow["review_total"], 30)
        self.assertEqual(tomorrow["total_cards"], tomorrow["learning_total"] + tomorrow["review_total"])
        self.assertEqual(await self.db.flashcards.count_documents({"flashcards_learning": {"$exists": True}}), len(expected_recovered))

    async def test_phased_rollout_keeps_today_then_full_deck_and_saved_review(self):
        today = await daily.get_overview(1000, now=NOW)
        first = today["session_cards"][0]
        await daily.review(1000, today["session_id"], first["_id"], 1, "know", now=NOW)
        old = await self.db.flashcard_daily_assignments.find_one({"_id": today["session_id"]})
        await self.db.flashcard_rotations.update_one({"_id": 1000}, {"$unset": {"phased_enabled_date": ""}})
        await daily.initialize(self.db, NOW)
        resumed = await daily.get_overview(1000, now=NOW)
        self.assertEqual(resumed["learning_version"], 2)
        self.assertEqual(await self.db.flashcard_daily_assignments.find_one({"_id": today["session_id"]}), old)
        tomorrow = NOW + timedelta(days=1)
        results = await asyncio.gather(*(daily.get_overview(1000, now=tomorrow) for _ in range(4)))
        o = results[0]
        self.assertTrue(all(r["session_cards"] == o["session_cards"] for r in results))
        self.assertEqual((o["learning_total"], o["review_total"], o["phase"]), (15, 30, "learning"))
        plan = await self.db.flashcard_daily_assignments.find_one({"_id": o["session_id"]})
        carried = next(e for e in plan["entries"] if e["card_id"] == first["_id"])
        self.assertEqual((carried["phase"], carried["success_streak"]), ("review", 1))
        with self.assertRaises(daily.AssignmentConflict):
            await daily.review(1000, o["session_id"], first["_id"], 1, "know", now=tomorrow)
        while o["phase"] == "learning":
            c = o["session_cards"][0]
            await asyncio.gather(*(daily.review(1000, o["session_id"], c["_id"], c["attempt"], "know", now=tomorrow) for _ in range(2)))
            o = await daily.get_overview(1000, now=tomorrow)
        self.assertEqual((o["learning_completed"], o["review_remaining"], o["answered_attempts"]), (15, 30, 30))
        self.assertEqual(o["session_cards"][0]["_id"], first["_id"])
        await daily.review(1000, o["session_id"], first["_id"], 1, "know", now=tomorrow)
        # Reconnect instead of using any process-local assignment cache.
        another = AsyncIOMotorClient(os.environ["FLASHCARDS_TEST_MONGODB_URI"])
        try:
            mongo_service._db = another[self.database_name]
            resumed = await daily.get_overview(1000, now=tomorrow)
            self.assertEqual((resumed["phase"], resumed["review_completed"], resumed["review_remaining"]), ("review", 1, 29))
        finally:
            mongo_service._db = self.db
            another.close()
        reviewed = await self.db.flashcards.find_one({"_id": ObjectId(first["_id"])})
        self.assertEqual(reviewed["srs_interval"], 1)
        self.assertEqual((await self.db.daily_stats.find_one({"user_id": 1000, "date": tomorrow.replace(hour=0, minute=0, second=0, microsecond=0)}))["flashcard_reviews"], 31)
        # New cards and newly due reviews cannot refill today's selection.
        extra = deepcopy(self.cards[0]); extra["_id"] = ObjectId()
        await self.db.flashcards.insert_one(extra)
        after = await daily.get_overview(1000, now=tomorrow)
        self.assertEqual(after["total_cards"], 45)
        with self.assertRaises(daily.AssignmentConflict):
            await daily.review(1000, today["session_id"], first["_id"], 1, "know", now=tomorrow)

    async def test_deletion_invalidates_without_replacement_and_new_day_advances(self):
        overview = await daily.get_overview(1000, now=NOW)
        cid = overview["session_cards"][0]["_id"]
        await self.db.flashcards.delete_one({"_id": ObjectId(cid)})
        with self.assertRaises(daily.AssignmentConflict):
            await daily.review(1000, overview["session_id"], cid, 1, "know", now=NOW)
        overview = await daily.get_overview(1000, now=NOW)
        self.assertEqual(overview["remaining_cards"], 14)
        tomorrow = await daily.get_overview(1000, now=NOW + timedelta(days=1))
        self.assertNotEqual(overview["active_set"]["_id"], tomorrow["active_set"]["_id"])

    async def test_http_dashboard_review_conflicts_and_reminder_counts(self):
        from aiohttp import web
        from aiohttp.test_utils import TestClient, TestServer
        from unittest.mock import patch
        from bot.webapp import server
        from bot.services.scheduler_service import SchedulerService

        original_overview = srs.get_user_flashcards_overview
        original_review = srs.review_session_card

        async def overview_at_test_time(uid):
            return await original_overview(uid, now=NOW)

        async def review_at_test_time(uid, cid, result, **kwargs):
            return await original_review(uid, cid, result, now=NOW, **kwargs)

        app = web.Application()
        app.router.add_get('/dashboard', server.get_dashboard)
        app.router.add_get('/session', server.get_global_session)
        app.router.add_post('/review', server.review_global_session_card)
        with patch.object(server, 'get_user_id_from_request', return_value=1000), \
             patch.object(srs, 'get_user_flashcards_overview', side_effect=overview_at_test_time), \
             patch.object(srs, 'review_session_card', side_effect=review_at_test_time):
            async with TestClient(TestServer(app)) as client:
                response = await client.get('/session')
                self.assertEqual(response.status, 200)
                data = await response.json()
                dashboard = await (await client.get('/dashboard')).json()
                self.assertEqual(dashboard['remaining_cards'], len(data['cards']))
                self.assertEqual(dashboard['today_due_count'], 5)
                card = data['cards'][0]
                body = {'session_id': data['session_id'], 'card_id': card['_id'], 'attempt': 1, 'result': 'know'}
                response = await client.post('/review', json=body)
                self.assertEqual(response.status, 200)
                reviewed = await response.json()
                self.assertEqual(reviewed['dashboard']['remaining_cards'], 15)
                self.assertEqual(reviewed['dashboard']['today_learning_count'], 1)
                self.assertNotIn('remaining_attempts_max', reviewed['dashboard'])
                self.assertEqual((await (await client.post('/review', json=body)).json())['dashboard']['remaining_cards'], 15)
                response = await client.post('/review', json={**body, 'attempt': 2})
                self.assertEqual(response.status, 409)
                self.assertTrue((await response.json())['refresh_session'])
                response = await client.post('/review', json={**body, 'session_id': '1000:2026-09-08'})
                self.assertEqual(response.status, 409)
                self.assertEqual((await response.json())['error'], 'assignment_expired')
                reminder = SchedulerService._build_flashcards_reminder_text(None, 'ru', reviewed['dashboard'])
                self.assertIn('Повторить сегодня: 4', reminder)
                self.assertIn('Новые сегодня: 10', reminder)
                self.assertIn('В обучении: 1', reminder)

    async def test_phased_http_transition_completion_and_optional_reminders(self):
        from aiohttp import web
        from aiohttp.test_utils import TestClient, TestServer
        from unittest.mock import patch
        from bot.webapp import server
        from bot.services.scheduler_service import SchedulerService
        await self.db.flashcard_rotations.update_one({"_id": 1000}, {"$set": {"phased_enabled_date": NOW.date().isoformat()}})
        await self.db.flashcards.delete_many({"_id": {"$nin": [self.cards[0]["_id"], self.cards[45]["_id"]]}})
        original_overview, original_review = srs.get_user_flashcards_overview, srs.review_session_card
        async def overview(uid):
            return await original_overview(uid, now=NOW)
        async def review(uid, cid, result, **kwargs):
            return await original_review(uid, cid, result, now=NOW, **kwargs)
        app = web.Application()
        app.router.add_get('/session', server.get_global_session)
        app.router.add_get('/dashboard', server.get_dashboard)
        app.router.add_post('/review', server.review_global_session_card)
        with patch.object(server, 'get_user_id_from_request', return_value=1000), \
             patch.object(srs, 'get_user_flashcards_overview', side_effect=overview), \
             patch.object(srs, 'review_session_card', side_effect=review):
            async with TestClient(TestServer(app)) as client:
                data = await (await client.get('/session')).json()
                self.assertEqual(data['dashboard']['phase'], 'learning')
                self.assertEqual(data['dashboard']['learning_total'], 1)
                self.assertEqual(data['dashboard']['review_total'], 1)
                cid = data['cards'][0]['_id']
                for attempt, phase in ((1, 'learning'), (2, 'review')):
                    body = {'session_id': data['session_id'], 'card_id': cid, 'attempt': attempt, 'result': 'know'}
                    response = await client.post('/review', json=body)
                    self.assertEqual(response.status, 200)
                    data = await response.json()
                    self.assertEqual(data['dashboard']['phase'], phase)
                self.assertEqual((await (await client.post('/review', json=body)).json())['dashboard'], data['dashboard'])
                self.assertEqual(await (await client.get('/dashboard')).json(), data['dashboard'])
                reminder = SchedulerService._build_flashcards_reminder_text(None, 'ru', data['dashboard'])
                self.assertIn('Закреплено: 1 / 1', reminder)
                self.assertIn('Повторение: 1 (по желанию)', reminder)
                response = await client.post('/review', json={**body, 'card_id': data['cards'][0]['_id'], 'attempt': 1})
                data = await response.json()
                self.assertEqual(data['dashboard']['phase'], 'completed')
                self.assertEqual(data['dashboard']['answered_attempts'], 3)
                self.assertEqual(data['cards'], [])
                self.assertEqual((await (await client.get('/session')).json())['cards'], [])

    @unittest.skipUnless(os.environ.get("FLASHCARDS_TEST_PHASED_SNAPSHOT_PATH"), "fresh snapshot not configured")
    async def test_fresh_real_copy_rollout_preserves_today_and_all_word_progress(self):
        snapshot = json_util.loads(Path(os.environ["FLASHCARDS_TEST_PHASED_SNAPSHOT_PATH"]).read_text(encoding="utf-8-sig"))
        uid, now = snapshot["user_id"], srs.ensure_utc_datetime(snapshot["captured_at"])
        assert self.db.name.startswith("sprache_flashcards_test_")
        for name in ("users", "flashcards", "flashcard_sets", "flashcard_rotations", "flashcard_daily_assignments"):
            await self.db[name].delete_many({})
            if snapshot[name]: await self.db[name].insert_many(deepcopy(snapshot[name]))
        before = await self.db.flashcards.find({}).sort("_id").to_list(None)
        plans = await self.db.flashcard_daily_assignments.find({}).sort("_id").to_list(None)
        await daily.initialize(self.db, now)
        today = await daily.get_overview(uid, now=now)
        self.assertEqual(today["learning_version"], 2)
        self.assertEqual(await self.db.flashcard_daily_assignments.find({}).sort("_id").to_list(None), plans)
        rotation = await self.db.flashcard_rotations.find_one({"_id": uid})
        self.assertEqual(rotation["phased_enabled_date"], (srs.get_user_local_date(snapshot['users'][0], now) + timedelta(days=1)).isoformat())
        tomorrow = await daily.get_overview(uid, now=now + timedelta(days=1))
        self.assertEqual(tomorrow["learning_version"], 3)
        self.assertLessEqual(tomorrow["review_total"], 30)
        plan = await self.db.flashcard_daily_assignments.find_one({"_id": tomorrow["session_id"]})
        self.assertEqual(len(plan["queue"]), len(set(plan["queue"])))
        expected_learning = [c for c in before if c["set_id"] == plan["set_id"] and (srs.get_srs_status(c) == "new" or daily.unfinished(c))]
        self.assertEqual(tomorrow["learning_total"], len(expected_learning))
        self.assertEqual(await self.db.flashcards.find({}).sort("_id").to_list(None), before)


if __name__ == "__main__":
    unittest.main()
