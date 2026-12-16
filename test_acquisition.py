"""Where new users come from: /start deep-link labels and the admin report."""
import asyncio
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

from bot.services import acquisition


class _FakeUsers:
    def __init__(self, docs):
        self.docs = docs

    async def update_one(self, flt, update):
        for doc in self.docs:
            if doc["telegram_id"] == flt["telegram_id"] and "source" not in doc:
                doc.update(update["$set"])
                return SimpleNamespace(modified_count=1)
        return SimpleNamespace(modified_count=0)

    def find(self, flt, projection=None):
        since = flt["created_at"]["$gte"]
        found = [d for d in self.docs if d["created_at"] >= since]

        class _Cursor:
            async def to_list(self, length=None):
                return found

        return _Cursor()


def _use_db(monkeypatch, docs):
    db = SimpleNamespace(users=_FakeUsers(docs))
    monkeypatch.setattr(acquisition, "_db", lambda: db)
    return docs


def test_normalize_source_accepts_only_safe_labels():
    assert acquisition.normalize_source("Threads") == "threads"
    assert acquisition.normalize_source("threads_reply") == "threads_reply"
    assert acquisition.normalize_source(" ig-post ") == "ig-post"
    assert acquisition.normalize_source("") is None
    assert acquisition.normalize_source(None) is None
    assert acquisition.normalize_source("<script>") is None
    assert acquisition.normalize_source("x" * 41) is None


def test_record_source_keeps_first_touch(monkeypatch):
    docs = _use_db(monkeypatch, [{"telegram_id": 1, "created_at": datetime.utcnow()}])
    assert asyncio.run(acquisition.record_source(1, "threads")) is True
    assert asyncio.run(acquisition.record_source(1, "ig")) is False
    assert docs[0]["source"] == "threads"
    assert asyncio.run(acquisition.record_source(1, None)) is False


def test_sources_report_counts_per_source(monkeypatch):
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    _use_db(monkeypatch, [
        {"telegram_id": 1, "source": "threads", "status": "approved", "created_at": now},
        {"telegram_id": 2, "source": "threads", "status": "pending", "created_at": now - timedelta(days=10)},
        {"telegram_id": 3, "source": "promo_x", "status": "approved", "created_at": now},
        {"telegram_id": 4, "status": "approved", "created_at": now},
        {"telegram_id": 5, "source": "threads", "status": "approved", "created_at": now - timedelta(days=60)},
    ])
    report = asyncio.run(acquisition.build_sources_report("uk", days=30))
    assert "Threads · профіль: <b>2</b> / 1 / 1" in report
    assert "promo_x: <b>1</b> / 1 / 1" in report
    assert "без мітки: <b>1</b> / 1 / 1" in report
    assert "Разом: 4, з міткою: 3" in report
    # Untagged users are listed last.
    assert report.index("без мітки") > report.index("promo_x")


def test_sources_report_escapes_unknown_labels(monkeypatch):
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    _use_db(monkeypatch, [{"telegram_id": 1, "source": "a_b", "status": "pending", "created_at": now}])
    assert "a_b" in asyncio.run(acquisition.build_sources_report("ru"))
