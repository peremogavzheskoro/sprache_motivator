"""
Web server for Telegram Mini App (Web App) - Flashcards
Serves static files and API endpoints for flashcard management
"""

import os
import hashlib
import hmac
import json
import logging
import base64
from functools import lru_cache
from urllib.parse import parse_qsl
from datetime import datetime, timezone, timedelta
from pathlib import Path

from aiohttp import web
from bson import ObjectId

from bot.config import settings
from bot.services import mongo_service, cloudinary_service
from bot.services.database_service import UserService
from bot.models.database import async_session_maker
import bot.services.subtitle_service as subtitle_service
from bot.services import usage_limits
import bot.services.flashcards_service as flashcards_service

logger = logging.getLogger(__name__)


class IgnoreBadHttpNoiseFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        exc = record.exc_info[1] if record.exc_info else None
        return exc.__class__.__name__ not in {"BadStatusLine", "BadHttpMessage"}

# Get the webapp directory path
WEBAPP_DIR = Path(__file__).parent
STATIC_DIR = WEBAPP_DIR / "static"
TEMPLATES_DIR = WEBAPP_DIR / "templates"


def build_no_cache_headers() -> dict[str, str]:
    return {
        "Cache-Control": "no-store, no-cache, max-age=0, must-revalidate",
        "Pragma": "no-cache",
        "Expires": "0",
    }


@lru_cache(maxsize=256)
def _content_hash(path: Path, _mtime_ns: int) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:12]


def get_asset_version(path: Path) -> str:
    """Version by content: a deploy keeps the phone's cache for files that did not change."""
    try:
        return _content_hash(path, path.stat().st_mtime_ns)
    except FileNotFoundError:
        return str(int(datetime.now(timezone.utc).timestamp()))


async def cache_static_files(request: web.Request, response: web.StreamResponse) -> None:
    """A file requested with its version never changes, so the phone may keep it for a year."""
    if request.path.startswith("/static/"):
        response.headers["Vary"] = "Accept-Encoding"
        if request.query.get("v") and response.status in (200, 304):
            response.headers["Cache-Control"] = "public, max-age=31536000, immutable"


def render_template_response(template_path: Path, replacements: dict[str, str] | None = None) -> web.Response:
    if not template_path.exists():
        raise web.HTTPNotFound(text="App not found")

    html = template_path.read_text(encoding="utf-8")
    for placeholder, value in (replacements or {}).items():
        html = html.replace(placeholder, value)

    return web.Response(
        text=html,
        content_type="text/html",
        headers=build_no_cache_headers(),
    )


def validate_telegram_data(init_data: str) -> dict | None:
    """
    Validate Telegram WebApp init data and extract user info.
    Returns user data if valid, None otherwise.
    """
    if not init_data:
        return None
    
    try:
        # Parse init data
        parsed_data = dict(parse_qsl(init_data, keep_blank_values=True))
        
        # Get hash from data
        received_hash = parsed_data.pop('hash', None)
        if not received_hash:
            return None
        
        # Sort and create data check string
        data_check_string = '\n'.join(
            f"{k}={v}" for k, v in sorted(parsed_data.items())
        )
        
        # Create secret key
        secret_key = hmac.new(
            b"WebAppData",
            settings.BOT_TOKEN.encode(),
            hashlib.sha256
        ).digest()
        
        # Calculate hash
        calculated_hash = hmac.new(
            secret_key,
            data_check_string.encode(),
            hashlib.sha256
        ).hexdigest()
        
        # Validate hash
        if not hmac.compare_digest(calculated_hash, received_hash):
            logger.warning("Invalid hash in Telegram init data")
            return None
        
        # Parse user data
        user_data = parsed_data.get('user')
        if user_data:
            return json.loads(user_data)
        
        return None
        
    except Exception as e:
        logger.error(f"Error validating Telegram data: {e}")
        return None


def get_user_id_from_request(request: web.Request) -> int | None:
    """Extract and validate user ID from request headers."""
    init_data = request.headers.get('X-Telegram-Init-Data', '')
    user_data = validate_telegram_data(init_data)
    
    if user_data and 'id' in user_data:
        return user_data['id']
    
    return None


def get_srs_status(card: dict) -> str:
    """Normalize SRS status for cards created before SRS fields existed."""
    return card.get("srs_status") or "new"


def serialize_mongo_value(value):
    """Convert BSON/Python values to JSON-safe primitives."""
    if isinstance(value, ObjectId):
        return str(value)
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, list):
        return [serialize_mongo_value(item) for item in value]
    if isinstance(value, dict):
        return {key: serialize_mongo_value(item) for key, item in value.items()}
    return value


def serialize_mongo_document(document: dict) -> dict:
    """Convert a MongoDB document to a JSON-safe dict."""
    return {key: serialize_mongo_value(value) for key, value in document.items()}


def get_next_srs_interval(current_interval: int) -> int:
    """Return the next review interval for a known card."""
    if current_interval <= 0:
        return 1
    if current_interval == 1:
        return 3
    if current_interval == 3:
        return 7
    if current_interval == 7:
        return 14
    if current_interval == 14:
        return 30
    return current_interval * 2


def is_due_flashcard(card: dict, now: datetime) -> bool:
    """Return True if a card should appear in the global review session."""
    status = get_srs_status(card)
    if status == "new":
        return True

    next_review = card.get("srs_next_review")
    if next_review is None:
        return True

    # Old cards may have naive datetimes stored — treat them as UTC
    if next_review.tzinfo is None:
        next_review = next_review.replace(tzinfo=timezone.utc)

    return next_review <= now


def build_srs_review_update(card: dict, result: str) -> dict:
    """Build the MongoDB update document for a self-rated flashcard review."""
    now = datetime.now(timezone.utc)
    current_interval = int(card.get("srs_interval", 0) or 0)

    if result == "know":
        next_interval = get_next_srs_interval(current_interval)
        return {
            "$set": {
                "srs_status": "known",
                "srs_interval": next_interval,
                "srs_next_review": now + timedelta(days=next_interval),
            },
            "$inc": {"srs_correct": 1},
        }

    return {
        "$set": {
            "srs_status": "learning",
            "srs_interval": 1,
            "srs_next_review": now + timedelta(days=1),
        },
        "$inc": {"srs_incorrect": 1},
    }


async def get_dashboard_payload(user_id: int) -> dict:
    """Return aggregate flashcard stats for the mini app dashboard."""
    overview = await flashcards_service.get_user_flashcards_overview(user_id)
    return flashcards_service.serialize_flashcard_overview(overview)


async def get_due_session_cards(user_id: int) -> list[dict]:
    """Return due/new cards from all sets for a mini app study session."""
    overview = await flashcards_service.get_user_flashcards_overview(user_id)
    cards = flashcards_service.build_today_session_cards(overview)
    for card in cards:
        card["last_reviewed_at"] = serialize_mongo_value(card.get("last_reviewed_at"))
    return cards


# Routes

async def serve_flashcards_app(request: web.Request) -> web.Response:
    """Serve the flashcards Mini App HTML."""
    html_path = TEMPLATES_DIR / "flashcards.html"
    return render_template_response(
        html_path,
        replacements={
            "__FLASHCARDS_CSS_VERSION__": get_asset_version(STATIC_DIR / "css" / "flashcards.css"),
            "__FLASHCARDS_JS_VERSION__": get_asset_version(STATIC_DIR / "js" / "flashcards.js"),
            "__VOICE_JS_VERSION__": get_asset_version(STATIC_DIR / "js" / "flashcards_voice.js"),
        },
    )


async def serve_subtitle_trainer_app(request: web.Request) -> web.Response:
    """Serve the Subtitle Trainer Mini App HTML."""
    html_path = TEMPLATES_DIR / "subtitle_trainer.html"
    return render_template_response(
        html_path,
        replacements={
            "__SUBTITLE_TRAINER_CSS_VERSION__": get_asset_version(STATIC_DIR / "css" / "subtitle_trainer.css"),
            "__SUBTITLE_TRAINER_JS_VERSION__": get_asset_version(STATIC_DIR / "js" / "subtitle_trainer.js"),
        },
    )


async def serve_stylistics_app(request: web.Request) -> web.Response:
    """Serve the Stylistics Mini App HTML."""
    return render_template_response(
        TEMPLATES_DIR / "stylistics.html",
        replacements={
            "__FLASHCARDS_CSS_VERSION__": get_asset_version(STATIC_DIR / "css" / "flashcards.css"),
            "__STYLISTICS_CSS_VERSION__": get_asset_version(STATIC_DIR / "css" / "stylistics.css"),
            "__STYLISTICS_KIT_VERSION__": get_asset_version(STATIC_DIR / "js" / "stylistics_scene_kit.js"),
            "__STYLISTICS_A2_VERSION__": get_asset_version(STATIC_DIR / "js" / "stylistics_scenes_a2.js"),
            "__STYLISTICS_B1_VERSION__": get_asset_version(STATIC_DIR / "js" / "stylistics_scenes_b1.js"),
            "__STYLISTICS_B2_VERSION__": get_asset_version(STATIC_DIR / "js" / "stylistics_scenes_b2.js"),
            "__STYLISTICS_SOUND_VERSION__": get_asset_version(STATIC_DIR / "js" / "stylistics_sound.js"),
            "__STYLISTICS_JS_VERSION__": get_asset_version(STATIC_DIR / "js" / "stylistics.js"),
        },
    )


async def subtitle_videos(request: web.Request) -> web.Response:
    """
    GET /api/subtitle/videos
    Returns prepared channel videos for the subtitle trainer.
    """
    user_id = get_user_id_from_request(request)
    if not user_id:
        raise web.HTTPUnauthorized(text="Invalid authentication")

    try:
        videos = await subtitle_service.list_prepared_videos(limit=20)
    except RuntimeError as exc:
        raise web.HTTPInternalServerError(text=str(exc))
    except Exception as exc:
        logger.error("subtitle_videos error: %s", exc)
        raise web.HTTPInternalServerError(text="Не вдалося завантажити список відео.")

    return web.json_response({"videos": videos})


async def subtitle_session(request: web.Request) -> web.Response:
    """
    POST /api/subtitle/session
    Body: {input: "<YouTube URL or ID>"}
    """
    user_id = get_user_id_from_request(request)
    if not user_id:
        raise web.HTTPUnauthorized(text="Invalid authentication")

    try:
        body = await request.json()
    except Exception:
        raise web.HTTPBadRequest(text="Invalid JSON body")

    input_str: str = (body.get("input") or "").strip()
    if not input_str:
        raise web.HTTPBadRequest(text="'input' field is required")
    try:
        result = await subtitle_service.get_prepared_video_session(input_str)
    except ValueError as exc:
        raise web.HTTPBadRequest(text=str(exc))
    except RuntimeError as exc:
        raise web.HTTPInternalServerError(text=str(exc))
    except Exception as exc:
        logger.error("subtitle_session error: %s", exc)
        raise web.HTTPInternalServerError(text="Не вдалося завантажити відео.")

    return web.json_response(result)


async def subtitle_lookup(request: web.Request) -> web.Response:
    """
    POST /api/subtitle/lookup
    Body: {surfaceForm, normalizedForm, cueText, previousCue, nextCue, videoLang, targetLang}
    Returns a WordCard dict.
    """
    user_id = get_user_id_from_request(request)
    if not user_id:
        raise web.HTTPUnauthorized(text="Invalid authentication")

    try:
        payload = await request.json()
    except Exception:
        raise web.HTTPBadRequest(text="Invalid JSON body")

    payload = sanitize_lookup_payload(payload)
    if not payload.get("surfaceForm"):
        raise web.HTTPBadRequest(text="'surfaceForm' is required")

    user = await get_registered_user(user_id)
    if user is None:
        raise web.HTTPForbidden(text=LOOKUP_TEXTS["uk"]["not_registered"])
    lang = "ru" if user.interface_language == "ru" else "uk"

    cache_key = lookup_cache_key(payload)
    cached = await _cache_get(cache_key)
    if cached is not None:
        return web.json_response(cached)

    from bot.services.usage_tracker import current_actor
    current_actor.set(user_id)
    if not await usage_limits.try_consume_video_lookup(user):
        raise web.HTTPTooManyRequests(
            text=LOOKUP_TEXTS[lang]["limit"].format(limit=usage_limits.video_lookup_daily_limit())
        )

    explain = not await usage_limits.ai_paused(user)
    try:
        card = await subtitle_service.lookup_word(payload, explain=explain)
    except Exception as exc:
        logger.error("subtitle_lookup error: %s", exc)
        raise web.HTTPInternalServerError(text=LOOKUP_TEXTS[lang]["failed"])

    # Cache complete cards only, so a budget pause never sticks an empty explanation for 30 days.
    if card.get("translation") and (card.get("explanation") or not settings.OPENAI_API_KEY):
        await _cache_set(cache_key, card)
    return web.json_response(card)


# ---------------------------------------------------------------------------
# Video word lookup guards: registered users only, bounded input, cache, daily limit.
# ---------------------------------------------------------------------------
LOOKUP_TEXTS = {
    "uk": {
        "not_registered": "Спочатку запустіть бота командою /start.",
        "limit": "На сьогодні ви переглянули {limit} слів — це денний ліміт. Нові слова будуть доступні завтра.",
        "failed": "Не вдалося перекласти слово.",
    },
    "ru": {
        "not_registered": "Сначала запустите бота командой /start.",
        "limit": "На сегодня вы посмотрели {limit} слов — это дневной лимит. Новые слова будут доступны завтра.",
        "failed": "Не удалось перевести слово.",
    },
}
LOOKUP_WORD_MAX_CHARS = 60
LOOKUP_CUE_MAX_CHARS = 300
LOOKUP_VIDEO_LANGS = {"de", "en"}
LOOKUP_TARGET_LANGS = {"uk", "ru", "en"}
LOOKUP_CACHE_TTL_SECONDS = 30 * 24 * 60 * 60


def sanitize_lookup_payload(payload) -> dict:
    """Keep only expected fields with bounded length so lookups cannot be used as a free translator."""
    if not isinstance(payload, dict):
        return {}

    def text(key: str, limit: int) -> str:
        value = payload.get(key)
        return value.strip()[:limit] if isinstance(value, str) else ""

    video_lang = text("videoLang", 5)
    target_lang = text("targetLang", 5)
    clean = {
        "surfaceForm": text("surfaceForm", LOOKUP_WORD_MAX_CHARS),
        "normalizedForm": text("normalizedForm", LOOKUP_WORD_MAX_CHARS),
        "cueText": text("cueText", LOOKUP_CUE_MAX_CHARS),
        "previousCue": text("previousCue", LOOKUP_CUE_MAX_CHARS),
        "nextCue": text("nextCue", LOOKUP_CUE_MAX_CHARS),
        "videoLang": video_lang if video_lang in LOOKUP_VIDEO_LANGS else "de",
        "targetLang": target_lang if target_lang in LOOKUP_TARGET_LANGS else "uk",
    }
    if "videoId" in payload:
        clean["videoId"] = text("videoId", 32)
    return clean


def lookup_cache_key(payload: dict) -> str:
    raw = "|".join(
        payload.get(key, "")
        for key in ("videoLang", "targetLang", "normalizedForm", "surfaceForm", "cueText")
    )
    return "subtitle_lookup:" + hashlib.sha256(raw.encode("utf-8")).hexdigest()


async def get_registered_user(telegram_id: int):
    """Approved bot user (with telegram_id/timezone/interface language) or None. Never creates users."""
    if not mongo_service.is_ready():
        return None
    doc = await mongo_service.db().users.find_one(
        {"telegram_id": telegram_id},
        {"status": 1, "trainer_timezone": 1, "interface_language": 1},
    )
    if not doc or doc.get("status") != "approved":
        if telegram_id in settings.admin_id_list:
            return _LookupUser(telegram_id, None, "uk")
        return None
    return _LookupUser(telegram_id, doc.get("trainer_timezone"), doc.get("interface_language") or "uk")


class _LookupUser:
    def __init__(self, telegram_id: int, trainer_timezone, interface_language: str):
        self.telegram_id = telegram_id
        self.trainer_timezone = trainer_timezone
        self.interface_language = interface_language


async def _cache_get(key: str):
    try:
        from bot.services.redis_service import redis_service
        raw = await redis_service.redis.get(key)
        return json.loads(raw) if raw else None
    except Exception:
        return None


async def _cache_set(key: str, card: dict) -> None:
    try:
        from bot.services.redis_service import redis_service
        await redis_service.redis.setex(key, LOOKUP_CACHE_TTL_SECONDS, json.dumps(card, ensure_ascii=False))
    except Exception as exc:
        logger.warning("subtitle lookup cache write failed: %s", exc)


async def subtitle_save_word(request: web.Request) -> web.Response:
    """
    POST /api/subtitle/words
    Saves a looked-up word to the user's subtitle_words collection.
    """
    user_id = get_user_id_from_request(request)
    if not user_id:
        raise web.HTTPUnauthorized(text="Invalid authentication")

    try:
        body = await request.json()
    except Exception:
        raise web.HTTPBadRequest(text="Invalid JSON body")
    if not isinstance(body, dict):
        raise web.HTTPBadRequest(text="Invalid JSON body")
    # Bound stored text; explanations are the longest legitimate field.
    body = {key: (value[:1000] if isinstance(value, str) else "") for key, value in body.items()}

    if not body.get("surfaceForm"):
        raise web.HTTPBadRequest(text="'surfaceForm' is required")

    if not mongo_service.is_ready():
        raise web.HTTPServiceUnavailable(text="Database not available")

    try:
        doc = {
            "user_id": user_id,
            "videoId": body.get("videoId", ""),
            "surfaceForm": body.get("surfaceForm", ""),
            "normalizedForm": body.get("normalizedForm") or body.get("surfaceForm", ""),
            "translation": body.get("translation", ""),
            "cueText": body.get("cueText", ""),
            "cueTranslation": body.get("cueTranslation", ""),
            "explanation": body.get("explanation", ""),
            "videoLang": body.get("videoLang", "de"),
            "targetLang": body.get("targetLang", "uk"),
            "savedAt": datetime.now(timezone.utc),
        }
        await mongo_service.db().subtitle_words.update_one(
            {
                "user_id": user_id,
                "videoId": doc["videoId"],
                "normalizedForm": doc["normalizedForm"],
            },
            {"$set": doc},
            upsert=True,
        )
    except Exception as exc:
        logger.error("subtitle_save_word error: %s", exc)
        raise web.HTTPInternalServerError(text="Не вдалося зберегти слово.")

    return web.json_response({"ok": True})


async def get_user_lang(request: web.Request) -> web.Response:
    """Get user's interface language."""
    user_id = get_user_id_from_request(request)
    
    if not user_id:
        return web.json_response({"lang": "ru"})
    
    try:
        async with async_session_maker() as session:
            user = await UserService.get_or_create_user(session, user_id)
            lang = user.interface_language.value if user else "ru"
            return web.json_response({"lang": lang})
    except Exception as e:
        logger.error(f"Error getting user lang: {e}")
        return web.json_response({"lang": "ru"})


async def get_dashboard(request: web.Request) -> web.Response:
    """Get dashboard stats for the flashcards mini app."""
    user_id = get_user_id_from_request(request)

    if not user_id:
        raise web.HTTPUnauthorized(text="Invalid authentication")

    if not mongo_service.is_ready():
        raise web.HTTPServiceUnavailable(text="Database unavailable")

    try:
        return web.json_response(await get_dashboard_payload(user_id))
    except Exception as e:
        logger.error(f"Error getting flashcards dashboard: {e}")
        raise web.HTTPInternalServerError(text="Failed to get dashboard")


async def get_global_session(request: web.Request) -> web.Response:
    """Get due cards for the global SRS study session in the mini app."""
    user_id = get_user_id_from_request(request)

    if not user_id:
        raise web.HTTPUnauthorized(text="Invalid authentication")

    if not mongo_service.is_ready():
        raise web.HTTPServiceUnavailable(text="Database unavailable")

    try:
        overview = await flashcards_service.get_user_flashcards_overview(user_id)
        return web.json_response(serialize_mongo_value({
            "cards": flashcards_service.build_today_session_cards(overview),
            "dashboard": flashcards_service.serialize_flashcard_overview(overview),
            "session_id": overview.get("session_id"),
        }))
    except Exception as e:
        logger.error(f"Error getting flashcards session cards: {e}")
        raise web.HTTPInternalServerError(text="Failed to get session cards")


async def review_global_session_card(request: web.Request) -> web.Response:
    """Review a card from the global SRS session."""
    user_id = get_user_id_from_request(request)

    if not user_id:
        raise web.HTTPUnauthorized(text="Invalid authentication")

    if not mongo_service.is_ready():
        raise web.HTTPServiceUnavailable(text="Database unavailable")

    try:
        data = await request.json()
        card_id = (data.get("card_id") or "").strip()
        result = (data.get("result") or "").strip()

        if not card_id or result not in {"know", "dontknow"}:
            raise web.HTTPBadRequest(text="card_id and valid result are required")
        try:
            from bot.services.flashcards_daily_service import AssignmentConflict
            await flashcards_service.review_session_card(
                user_id, card_id, result, session_id=data.get("session_id"), attempt=data.get("attempt"),
            )
        except AssignmentConflict as exc:
            return web.json_response({"error": exc.code, "refresh_session": True}, status=409)
        except LookupError as exc:
            raise web.HTTPNotFound(text=str(exc)) from exc

        overview = await flashcards_service.get_user_flashcards_overview(user_id)
        return web.json_response(serialize_mongo_value({
            "success": True, "session_id": overview.get("session_id"),
            "cards": flashcards_service.build_today_session_cards(overview),
            "dashboard": flashcards_service.serialize_flashcard_overview(overview),
        }))

    except web.HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error reviewing flashcard in session: {e}")
        raise web.HTTPInternalServerError(text="Failed to review card")


async def get_sets(request: web.Request) -> web.Response:
    """Get all flashcard sets for user."""
    user_id = get_user_id_from_request(request)
    
    if not user_id:
        raise web.HTTPUnauthorized(text="Invalid authentication")
    
    if not mongo_service.is_ready():
        raise web.HTTPServiceUnavailable(text="Database unavailable")
    
    try:
        overview = await flashcards_service.get_user_flashcards_overview(user_id)
        sets = []
        for item in overview["sets"]:
            sets.append({
                "_id": item["_id"],
                "name": item["name"],
                "card_count": item["card_count"],
                "new_count": item["new_count"],
                "learning_count": item["learning_count"],
                "known_count": item["known_count"],
                "due_count": item["due_count"],
                "problem_count": item["problem_count"],
                "deck_status": item["deck_status"],
                "queue_position": item["queue_position"],
                "created_at": item["created_at"].isoformat() if item["created_at"] else None,
                "updated_at": item["updated_at"].isoformat() if item["updated_at"] else None,
                "activated_at": item["activated_at"].isoformat() if item["activated_at"] else None,
                "completed_at": item["completed_at"].isoformat() if item["completed_at"] else None,
                "last_studied_at": item["last_studied_at"].isoformat() if item["last_studied_at"] else None,
            })
        return web.json_response({"sets": sets})
        
    except Exception as e:
        logger.error(f"Error getting sets: {e}")
        raise web.HTTPInternalServerError(text="Failed to get sets")


async def create_set(request: web.Request) -> web.Response:
    """Create a new flashcard set."""
    user_id = get_user_id_from_request(request)
    
    if not user_id:
        raise web.HTTPUnauthorized(text="Invalid authentication")
    
    if not mongo_service.is_ready():
        raise web.HTTPServiceUnavailable(text="Database unavailable")
    
    try:
        data = await request.json()
        name = data.get("name", "").strip()
        
        if not name:
            raise web.HTTPBadRequest(text="Name is required")
        
        if len(name) > 50:
            name = name[:50]
        
        # Create the set
        set_doc = {
            "user_id": user_id,
            "name": name,
            "created_at": datetime.now(timezone.utc),
            "updated_at": datetime.now(timezone.utc)
        }
        
        result = await mongo_service.db().flashcard_sets.insert_one(set_doc)
        
        return web.json_response({
            "success": True,
            "set_id": str(result.inserted_id)
        })
        
    except web.HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating set: {e}")
        raise web.HTTPInternalServerError(text="Failed to create set")


async def delete_set(request: web.Request) -> web.Response:
    """Delete a flashcard set and all its cards."""
    user_id = get_user_id_from_request(request)
    
    if not user_id:
        raise web.HTTPUnauthorized(text="Invalid authentication")
    
    if not mongo_service.is_ready():
        raise web.HTTPServiceUnavailable(text="Database unavailable")
    
    set_id = request.match_info.get('set_id')
    
    if not set_id:
        raise web.HTTPBadRequest(text="Set ID is required")
    
    try:
        # Verify ownership
        flashcard_set = await mongo_service.db().flashcard_sets.find_one({
            "_id": ObjectId(set_id),
            "user_id": user_id
        })
        
        if not flashcard_set:
            raise web.HTTPNotFound(text="Set not found")
        
        # Delete all cards in the set
        await mongo_service.db().flashcards.delete_many({"set_id": set_id})
        
        # Delete the set
        await mongo_service.db().flashcard_sets.delete_one({
            "_id": ObjectId(set_id),
            "user_id": user_id
        })
        
        return web.json_response({"success": True})
        
    except web.HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting set: {e}")
        raise web.HTTPInternalServerError(text="Failed to delete set")


async def update_set(request: web.Request) -> web.Response:
    """Update flashcard set name."""
    user_id = get_user_id_from_request(request)

    if not user_id:
        raise web.HTTPUnauthorized(text="Invalid authentication")

    if not mongo_service.is_ready():
        raise web.HTTPServiceUnavailable(text="Database unavailable")

    set_id = request.match_info.get('set_id')

    if not set_id:
        raise web.HTTPBadRequest(text="Set ID is required")

    try:
        flashcard_set = await mongo_service.db().flashcard_sets.find_one({
            "_id": ObjectId(set_id),
            "user_id": user_id
        })

        if not flashcard_set:
            raise web.HTTPNotFound(text="Set not found")

        data = await request.json()
        name = data.get("name", "").strip()

        if not name:
            raise web.HTTPBadRequest(text="Name is required")

        if len(name) > 50:
            name = name[:50]

        await mongo_service.db().flashcard_sets.update_one(
            {"_id": ObjectId(set_id), "user_id": user_id},
            {"$set": {"name": name, "updated_at": datetime.now(timezone.utc)}}
        )

        return web.json_response({"success": True})

    except web.HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating set: {e}")
        raise web.HTTPInternalServerError(text="Failed to update set")


async def get_cards(request: web.Request) -> web.Response:
    """Get all cards in a flashcard set."""
    user_id = get_user_id_from_request(request)
    
    if not user_id:
        raise web.HTTPUnauthorized(text="Invalid authentication")
    
    if not mongo_service.is_ready():
        raise web.HTTPServiceUnavailable(text="Database unavailable")
    
    set_id = request.match_info.get('set_id')
    
    if not set_id:
        raise web.HTTPBadRequest(text="Set ID is required")
    
    try:
        # Verify ownership of the set
        flashcard_set = await mongo_service.db().flashcard_sets.find_one({
            "_id": ObjectId(set_id),
            "user_id": user_id
        })
        
        if not flashcard_set:
            raise web.HTTPNotFound(text="Set not found")
        
        # Get cards
        cards = await mongo_service.db().flashcards.find(
            {"set_id": set_id}
        ).sort("created_at", 1).to_list(length=1000)
        
        # Convert ObjectId to string
        for index, card in enumerate(cards):
            serialized_card = serialize_mongo_document(card)
            serialized_card["example"] = serialized_card.get("example", "")
            serialized_card["has_image"] = bool(serialized_card.get("image_url"))
            cards[index] = serialized_card
        
        return web.json_response({"cards": cards})
        
    except web.HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting cards: {e}")
        raise web.HTTPInternalServerError(text="Failed to get cards")


async def add_card(request: web.Request) -> web.Response:
    """Add a card to a flashcard set."""
    user_id = get_user_id_from_request(request)
    
    if not user_id:
        raise web.HTTPUnauthorized(text="Invalid authentication")
    
    if not mongo_service.is_ready():
        raise web.HTTPServiceUnavailable(text="Database unavailable")
    
    set_id = request.match_info.get('set_id')
    
    if not set_id:
        raise web.HTTPBadRequest(text="Set ID is required")
    
    try:
        # Verify ownership of the set
        flashcard_set = await mongo_service.db().flashcard_sets.find_one({
            "_id": ObjectId(set_id),
            "user_id": user_id
        })
        
        if not flashcard_set:
            raise web.HTTPNotFound(text="Set not found")
        
        data = await request.json()
        front = data.get("front", "").strip()
        back = data.get("back", "").strip()
        example = data.get("example", "").strip()
        
        if not front or not back:
            raise web.HTTPBadRequest(text="Front and back are required")
        
        if len(front) > 200:
            front = front[:200]
        if len(back) > 200:
            back = back[:200]
        
        # Create the card
        card_doc = {
            "user_id": user_id,
            "set_id": set_id,
            "front": front,
            "back": back,
            "example": example,
            "created_at": datetime.now(timezone.utc),
            "srs_status": "new",
            "srs_interval": 0,
            "srs_correct": 0,
            "srs_incorrect": 0,
        }
        
        result = await mongo_service.db().flashcards.insert_one(card_doc)
        
        # Update set's updated_at
        await mongo_service.db().flashcard_sets.update_one(
            {"_id": ObjectId(set_id)},
            {"$set": {"updated_at": datetime.now(timezone.utc)}}
        )
        
        return web.json_response({
            "success": True,
            "card_id": str(result.inserted_id)
        })
        
    except web.HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error adding card: {e}")
        raise web.HTTPInternalServerError(text="Failed to add card")


async def delete_card(request: web.Request) -> web.Response:
    """Delete a card from a flashcard set."""
    user_id = get_user_id_from_request(request)
    
    if not user_id:
        raise web.HTTPUnauthorized(text="Invalid authentication")
    
    if not mongo_service.is_ready():
        raise web.HTTPServiceUnavailable(text="Database unavailable")
    
    set_id = request.match_info.get('set_id')
    card_id = request.match_info.get('card_id')
    
    if not set_id or not card_id:
        raise web.HTTPBadRequest(text="Set ID and Card ID are required")
    
    try:
        # Verify ownership
        card = await mongo_service.db().flashcards.find_one({
            "_id": ObjectId(card_id),
            "set_id": set_id,
            "user_id": user_id
        })
        
        if not card:
            raise web.HTTPNotFound(text="Card not found")
        
        # Delete the card
        await mongo_service.db().flashcards.delete_one({
            "_id": ObjectId(card_id),
            "user_id": user_id
        })
        
        return web.json_response({"success": True})
        
    except web.HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting card: {e}")
        raise web.HTTPInternalServerError(text="Failed to delete card")


async def update_card(request: web.Request) -> web.Response:
    """Update an existing flashcard."""
    user_id = get_user_id_from_request(request)

    if not user_id:
        raise web.HTTPUnauthorized(text="Invalid authentication")

    if not mongo_service.is_ready():
        raise web.HTTPServiceUnavailable(text="Database unavailable")

    set_id = request.match_info.get('set_id')
    card_id = request.match_info.get('card_id')

    if not set_id or not card_id:
        raise web.HTTPBadRequest(text="Set ID and Card ID are required")

    try:
        # Verify ownership
        card = await mongo_service.db().flashcards.find_one({
            "_id": ObjectId(card_id),
            "set_id": set_id,
            "user_id": user_id
        })

        if not card:
            raise web.HTTPNotFound(text="Card not found")

        data = await request.json()
        front = data.get("front", "").strip()
        back = data.get("back", "").strip()
        example = data.get("example", "").strip()

        if not front or not back:
            raise web.HTTPBadRequest(text="Front and back are required")

        if len(front) > 200:
            front = front[:200]
        if len(back) > 200:
            back = back[:200]
        if len(example) > 300:
            example = example[:300]

        await mongo_service.db().flashcards.update_one(
            {"_id": ObjectId(card_id)},
            {
                "$set": {
                    "front": front,
                    "back": back,
                    "example": example
                }
            }
        )

        await mongo_service.db().flashcard_sets.update_one(
            {"_id": ObjectId(set_id)},
            {"$set": {"updated_at": datetime.now(timezone.utc)}}
        )

        return web.json_response({"success": True})

    except web.HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating card: {e}")
        raise web.HTTPInternalServerError(text="Failed to update card")


# ---- Card Image endpoints ----

MAX_IMAGE_SIZE = 2 * 1024 * 1024  # 2 MB after base64


async def upload_card_image(request: web.Request) -> web.Response:
    """Upload an image for a flashcard to Cloudinary."""
    user_id = get_user_id_from_request(request)
    if not user_id:
        raise web.HTTPUnauthorized(text="Invalid authentication")

    set_id = request.match_info.get('set_id')
    card_id = request.match_info.get('card_id')
    if not set_id or not card_id:
        raise web.HTTPBadRequest(text="Set ID and Card ID are required")

    try:
        # Verify card exists and belongs to user
        if mongo_service.is_ready():
            card = await mongo_service.db().flashcards.find_one({
                "_id": ObjectId(card_id),
                "set_id": set_id,
                "user_id": user_id
            })
            if not card:
                raise web.HTTPNotFound(text="Card not found")

        # Read multipart or JSON body
        content_type = request.content_type

        if 'multipart' in content_type:
            reader = await request.multipart()
            field = await reader.next()
            if field is None or field.name != 'image':
                raise web.HTTPBadRequest(text="Image field is required")
            raw = await field.read(decode=False)
            mime = field.headers.get('Content-Type', 'image/jpeg')
        else:
            # JSON with base64
            data = await request.json()
            b64 = data.get('image_data', '')
            mime = data.get('mime', 'image/jpeg')
            if not b64:
                raise web.HTTPBadRequest(text="image_data is required")
            raw = base64.b64decode(b64)

        if len(raw) > MAX_IMAGE_SIZE:
            raise web.HTTPRequestEntityTooLarge(text="Image too large (max 2MB)")

        # Upload to Cloudinary with unique public_id
        public_id = f"user_{user_id}_card_{card_id}"
        result = await cloudinary_service.upload_image(
            image_data=raw,
            public_id=public_id,
            format=mime.split('/')[-1] if '/' in mime else 'jpg'
        )

        if not result:
            raise web.HTTPInternalServerError(text="Failed to upload image")

        # Store Cloudinary URL in MongoDB (if available)
        if mongo_service.is_ready():
            await mongo_service.db().flashcards.update_one(
                {"_id": ObjectId(card_id)},
                {"$set": {
                    "image_url": result.get('secure_url'),
                    "cloudinary_public_id": result.get('public_id')
                }}
            )

        return web.json_response({
            "success": True,
            "url": result.get('secure_url')
        })

    except web.HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error uploading card image: {e}")
        raise web.HTTPInternalServerError(text="Failed to upload image")


async def get_card_image(request: web.Request) -> web.Response:
    """Get card's image URL from Cloudinary."""
    user_id = get_user_id_from_request(request)
    if not user_id:
        raise web.HTTPUnauthorized(text="Invalid authentication")

    set_id = request.match_info.get('set_id')
    card_id = request.match_info.get('card_id')

    try:
        # Try to get URL from MongoDB first
        image_url = None
        if mongo_service.is_ready():
            card = await mongo_service.db().flashcards.find_one(
                {"_id": ObjectId(card_id), "set_id": set_id, "user_id": user_id},
                {"image_url": 1}
            )
            if card:
                image_url = card.get("image_url")
        
        # If not in DB, generate URL from Cloudinary
        if not image_url:
            public_id = f"user_{user_id}_card_{card_id}"
            image_url = await cloudinary_service.get_image_url(public_id)
        
        if not image_url:
            raise web.HTTPNotFound(text="Image not found")

        # Return JSON with URL (client will load it)
        return web.json_response({
            "url": image_url
        })

    except web.HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting card image: {e}")
        raise web.HTTPInternalServerError(text="Failed to get image")


async def delete_card_image(request: web.Request) -> web.Response:
    """Delete a card's image from Cloudinary."""
    user_id = get_user_id_from_request(request)
    if not user_id:
        raise web.HTTPUnauthorized(text="Invalid authentication")

    set_id = request.match_info.get('set_id')
    card_id = request.match_info.get('card_id')

    try:
        # Verify ownership
        if mongo_service.is_ready():
            card = await mongo_service.db().flashcards.find_one({
                "_id": ObjectId(card_id), "set_id": set_id, "user_id": user_id
            })
            if not card:
                raise web.HTTPNotFound(text="Card not found")

        # Delete from Cloudinary
        public_id = f"user_{user_id}_card_{card_id}"
        deleted = await cloudinary_service.delete_image(public_id)

        # Remove URL from MongoDB
        if mongo_service.is_ready():
            await mongo_service.db().flashcards.update_one(
                {"_id": ObjectId(card_id)},
                {"$unset": {"image_url": "", "cloudinary_public_id": ""}}
            )

        return web.json_response({"success": deleted})

    except web.HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting card image: {e}")
        raise web.HTTPInternalServerError(text="Failed to delete image")


def create_webapp_routes() -> web.Application:
    """Create and return the web application with all routes."""
    app = web.Application(client_max_size=4 * 1024 * 1024)  # 4MB max body
    app.on_response_prepare.append(cache_static_files)
    
    # Static files
    app.router.add_static('/static', STATIC_DIR, name='static')
    
    # Main app page
    app.router.add_get('/flashcards', serve_flashcards_app)
    
    # API routes
    app.router.add_get('/api/flashcards/user/lang', get_user_lang)
    from bot.webapp.voice_routes import install_voice_routes
    install_voice_routes(app, get_user_id_from_request)
    app.router.add_get('/api/flashcards/dashboard', get_dashboard)
    app.router.add_get('/api/flashcards/session', get_global_session)
    app.router.add_post('/api/flashcards/session/review', review_global_session_card)
    app.router.add_get('/api/flashcards/sets', get_sets)
    app.router.add_post('/api/flashcards/sets', create_set)
    app.router.add_put('/api/flashcards/sets/{set_id}', update_set)
    app.router.add_delete('/api/flashcards/sets/{set_id}', delete_set)
    app.router.add_get('/api/flashcards/sets/{set_id}/cards', get_cards)
    app.router.add_post('/api/flashcards/sets/{set_id}/cards', add_card)
    app.router.add_put('/api/flashcards/sets/{set_id}/cards/{card_id}', update_card)
    app.router.add_delete('/api/flashcards/sets/{set_id}/cards/{card_id}', delete_card)
    # Card image routes
    app.router.add_post('/api/flashcards/sets/{set_id}/cards/{card_id}/image', upload_card_image)
    app.router.add_get('/api/flashcards/sets/{set_id}/cards/{card_id}/image', get_card_image)
    app.router.add_delete('/api/flashcards/sets/{set_id}/cards/{card_id}/image', delete_card_image)

    # Stylistics
    app.router.add_get('/stylistics', serve_stylistics_app)
    from bot.webapp.stylistics_routes import install_stylistics_routes
    install_stylistics_routes(app, get_user_id_from_request, get_registered_user)

    # Subtitle Trainer
    app.router.add_get('/subtitle-trainer', serve_subtitle_trainer_app)
    app.router.add_get('/api/subtitle/videos', subtitle_videos)
    app.router.add_post('/api/subtitle/session', subtitle_session)
    app.router.add_post('/api/subtitle/lookup', subtitle_lookup)
    app.router.add_post('/api/subtitle/words', subtitle_save_word)

    return app


async def start_webapp_server(host: str = "0.0.0.0", port: int = 8080):
    """Start the web server."""
    aiohttp_server_logger = logging.getLogger("aiohttp.server")
    if not any(isinstance(existing_filter, IgnoreBadHttpNoiseFilter) for existing_filter in aiohttp_server_logger.filters):
        aiohttp_server_logger.addFilter(IgnoreBadHttpNoiseFilter())

    app = create_webapp_routes()
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, host, port)
    await site.start()
    logger.info(f"Web app server started at http://{host}:{port}")
    return runner
