"""Authenticated voice APIs; assessment never writes learning results."""
import json
import logging
import os

from aiohttp import web

from bot.config import settings
from bot.services import flashcards_service, mongo_service
from bot.services.flashcards_voice_service import (
    MAX_AUDIO_BYTES, VoiceError, answer_matches, select_sides, voice_service,
)

logger = logging.getLogger(__name__)


def available(user_id):
    return bool(settings.FLASHCARDS_VOICE_ENABLED and settings.GROQ_API_KEY and
        (settings.GOOGLE_APPLICATION_CREDENTIALS or os.environ.get("GOOGLE_APPLICATION_CREDENTIALS") or voice_service.credentials) and
        (not settings.FLASHCARDS_VOICE_ADMIN_ONLY or user_id in settings.admin_id_list))


async def current_card(user_id, metadata):
    if not mongo_service.is_ready():
        raise VoiceError("voice_unavailable")
    overview = await flashcards_service.get_user_flashcards_overview(user_id)
    if not overview.get("calendar_mode") or metadata.get("session_id") != overview.get("session_id"):
        raise VoiceError("voice_session_changed", 409)
    card = next((c for c in flashcards_service.build_today_session_cards(overview)
                 if str(c["_id"]) == metadata.get("card_id")), None)
    if not card or type(metadata.get("attempt")) is not int or metadata["attempt"] != card.get("attempt"):
        raise VoiceError("voice_session_changed", 409)
    from bot.models.database import async_session_maker
    from bot.services.database_service import UserService
    async with async_session_maker() as session:
        user = await UserService.get_or_create_user(session, user_id)
        language = user.interface_language.value if user else "ru"
    return select_sides(card, metadata.get("question_side"), metadata.get("german_side"), language)


def install_voice_routes(app, authenticate):
    async def status(request):
        user_id = authenticate(request)
        if not user_id:
            raise web.HTTPUnauthorized()
        return web.json_response({"available": available(user_id)})

    async def handle(request):
        user_id = authenticate(request)
        if not user_id:
            raise web.HTTPUnauthorized()
        try:
            if not available(user_id):
                raise VoiceError("voice_unavailable")
            if request.path.endswith("/speech"):
                metadata = await request.json()
                if not isinstance(metadata, dict) or metadata.get("role") not in {"question", "answer"}:
                    raise VoiceError("invalid_direction", 400)
                sides = await current_card(user_id, metadata)
                role = metadata["role"]
                audio = await voice_service.speech(sides[role], sides[role + "_language"])
                return web.Response(body=audio, content_type="audio/mpeg", headers={"Cache-Control": "no-store"})
            if not request.content_type.startswith("multipart/"):
                raise VoiceError("invalid_audio", 400)
            reader = await request.multipart()
            metadata, audio, mime = None, bytearray(), None
            async for part in reader:
                if part.name == "metadata":
                    raw = bytearray()
                    while True:
                        chunk = await part.read_chunk()
                        if not chunk:
                            break
                        raw.extend(chunk)
                        if len(raw) > 4096:
                            raise VoiceError("invalid_audio", 400)
                    metadata = json.loads(raw)
                elif part.name == "audio" and mime is None:
                    mime = part.headers.get("Content-Type", "")
                    while True:
                        chunk = await part.read_chunk()
                        if not chunk:
                            break
                        audio.extend(chunk)
                        if len(audio) > MAX_AUDIO_BYTES:
                            raise VoiceError("invalid_audio", 413)
                else:
                    raise VoiceError("invalid_audio", 400)
            if not isinstance(metadata, dict):
                raise VoiceError("invalid_audio", 400)
            sides = await current_card(user_id, metadata)
            transcript = await voice_service.transcribe(user_id, bytes(audio), mime or "", sides["answer_language"])
            # Revalidate after provider latency (other devices, deletion, midnight).
            fresh = await current_card(user_id, metadata)
            if fresh != sides:
                raise VoiceError("voice_session_changed", 409)
            result = "know" if answer_matches(transcript, sides["answer"]) else "dontknow"
            return web.json_response({"transcript": transcript, "result": result, "answer": sides["answer"]},
                                     headers={"Cache-Control": "no-store"})
        except VoiceError as error:
            headers = {"Retry-After": str(error.retry_after)} if error.retry_after else {}
            return web.json_response({"error": error.code}, status=error.status, headers=headers)
        except (ValueError, TypeError):
            return web.json_response({"error": "invalid_audio"}, status=400)
        except web.HTTPException:
            raise
        except Exception:
            # Provider exceptions can contain secrets or transcript data: do not log them.
            logger.warning("voice request failed")
            return web.json_response({"error": "voice_unavailable"}, status=503)

    app.router.add_get("/api/flashcards/voice/status", status)
    app.router.add_post("/api/flashcards/voice/speech", handle)
    app.router.add_post("/api/flashcards/voice/check", handle)
