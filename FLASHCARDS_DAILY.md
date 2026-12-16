# Flashcard assignments: whole daily deck, then optional reviews (v3)

One Start button opens a durable daily assignment. Complete every new or
unfinished word in the calendar deck first, then automatically continue to at
most 30 optional review words. There is no shared 15-word quota or new-word
quota. Pause at any time; reopening returns the saved stage and queue.

New/forgotten words require two consecutive successful recalls. Errors reset
the streak; incomplete words return after three other words in the same stage,
or all remaining words if fewer. The last word returns immediately. Ordinary
scheduled reviews finish on their first correct answer. Only those successful
scheduled reviews advance long SRS intervals; learning graduation schedules the
next local day. Repeated learning attempts never multiply the SRS interval.

The calendar advances in the user's timezone, including missed days. Decks
with new OR unfinished words are eligible; new decks append to the stored
order. Previous-day unfinished words do not displace today's deck. Optional
reviews contain unfinished words and due learned words outside the learning
selection. Exclude words last practised today. Order by last practice LOCAL
date descending, then unfinished first, earliest due time, and card ID. Missing
practice dates come last. This gives yesterday, the day before, then older
material. Select at most 30 different reviews across all visits that day.

Assignments remain in `flashcard_daily_assignments`, unique on user/date.
Schema 3 adds `phase: learning|review` to each entry. Queue insertion stays
inside the current stage, and the API only exposes the current stage's cards.
The full pending queue remains persisted even when reviews are hidden. Deleted
cards are removed without replacement; no same-day refills. Existing per-word
learning state, histories, transactions and (assignment, card, attempt)
idempotency remain. Old-date answers return 409 requesting a session refresh.

Existing API addresses remain: dashboard, session and session/review.
Dashboard responses for v3 add:

- `phase`: `learning`, `review`, or `completed`.
- `learning_total`, `learning_completed`, `learning_remaining`.
- `review_total`, `review_completed`, `review_remaining`.
- `learning_version: 3`, `daily_new_limit: null`, `daily_review_limit: 30`.

Existing overall counters and per-card attempt/streak fields remain. UI shows
stage progress, separate answered-presentation counts and a persistent optional
review notice after the deck. Dashboard and reminders use the same stage
counters. No separate review screen or mandatory confirmation is introduced.

Rollout: `flashcard_rotations.phased_enabled_date` is captured once at startup
(or first access for new users) as the NEXT local date. Existing assignments
retain their original schema, membership, queue and responses. Before activation,
newly created assignments still use v2. After activation newly created
assignments use v3. Restart never moves the activation date. Existing v1-to-v2
learning recovery remains for older data; v2 assignments are not rewritten to v3.

Validation:

```text
python -m pytest test_flashcards_service.py test_flashcards_daily_service.py -q
node test_flashcards_daily_ui.cjs
```

Set `FLASHCARDS_TEST_MONGODB_URI` for isolated replica-set tests. Each test writes
only a random `sprache_flashcards_test_*` database and removes that database.
Optional `FLASHCARDS_TEST_SNAPSHOT_PATH` tests historical learning recovery;
`FLASHCARDS_TEST_PHASED_SNAPSHOT_PATH` tests rollout using a fresh metadata-only
copy of production data. Coverage includes 40 new + 30 review words, strict
stage order, optional pause/resume, HTTP counters, concurrency, duplicate
answers, midnight, SRS, calendar rotation, deletion and no refill.

Release 2026-09-15: ship daily service, facade, scheduler, JS and CSS together.
Retain the currently running image, source files and learning collections backup
under `/opt/sprache_motivator/releases/flashcards-phased-20260915/`. Verify the
installed backend with isolated tests, deployed asset hashes, current production
assignment preservation and next-local-day activation. Never answer real user
cards during verification. Previous v2 images cannot safely interpret v3 stage
queues; rollback after activation requires reviewing those assignments first.

Deployment verified: image `sprache_motivator-bot:phased-20260915`, previous image
`sprache_motivator-bot:before-phased-20260915`. Activation for the production
profile is 2026-09-16 in its configured timezone. Current assignment remained
schema 2 with identical membership and responses. A non-persisted tomorrow
preview selected 15 deck words plus 30 optional reviews. Public JS/CSS hashes
match the release; HTML and dashboard respond successfully. Local checks:
27 Python tests plus Node UI regression checks, with Russian/Ukrainian browser
layout verification at 320, 390 and 446 pixels. Real Mongo tests include both
historical and fresh copied data, HTTP transitions, duplicates and reconnection.
