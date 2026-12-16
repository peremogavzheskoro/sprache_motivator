"""Bounded Google Standard synthesis and Groq transcription. No audio answer storage."""
import asyncio
import base64
import hashlib
import json
import logging
import re
import subprocess
import tempfile
import time
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

import aiohttp

from bot.config import settings
from bot.services.redis_service import redis_service

logger = logging.getLogger(__name__)
VOICES = {"de": "de-DE-Standard-G", "ru": "ru-RU-Standard-A", "uk": "uk-UA-Standard-B"}
MAX_AUDIO_BYTES = 3 * 1024 * 1024
MIME_EXTENSIONS = {"audio/webm": "webm", "audio/mp4": "mp4", "audio/ogg": "ogg", "audio/wav": "wav"}


class VoiceError(Exception):
    def __init__(self, code, status=503, retry_after=0):
        self.code, self.status, self.retry_after = code, status, retry_after
        super().__init__(code)


def normalize_answer(text):
    text = unicodedata.normalize("NFKC", text).casefold()
    # Punctuation separates words; letters (including umlauts) are preserved.
    return " ".join("".join(" " if unicodedata.category(c).startswith("P") else c
                            for c in text).split())


def answer_matches(transcript, expected):
    value = normalize_answer(transcript)
    variants = [expected, *re.split(r"[,;\n]+", expected)]
    return bool(value) and any(value == normalize_answer(v) for v in variants if v.strip())


def select_sides(card, question_side, german_side, interface_language):
    if question_side not in {"front", "back"} or german_side not in {"front", "back"}:
        raise VoiceError("invalid_direction", 400)
    answer_side = "back" if question_side == "front" else "front"
    native = "uk" if interface_language == "uk" else "ru"
    return {
        "question": card.get(question_side, ""), "answer": card.get(answer_side, ""),
        "question_language": "de" if question_side == german_side else native,
        "answer_language": "de" if answer_side == german_side else native,
    }


# Reserve all counters atomically. Failed calls remain counted conservatively.
RESERVE_SCRIPT = """
for i=1,#KEYS do
  local current = tonumber(redis.call('GET', KEYS[i]) or '0')
  if current + tonumber(ARGV[(i-1)*3+1]) > tonumber(ARGV[(i-1)*3+2]) then
    return 0
  end
end
for i=1,#KEYS do
  redis.call('INCRBY', KEYS[i], ARGV[(i-1)*3+1])
  redis.call('EXPIRE', KEYS[i], ARGV[(i-1)*3+3])
end
return 1
"""


async def reserve(counters):
    if not redis_service.redis:
        raise VoiceError("voice_unavailable")
    try:
        result = await redis_service.redis.eval(RESERVE_SCRIPT, len(counters),
            *[c[0] for c in counters], *[v for c in counters for v in c[1:]])
    except Exception:
        raise VoiceError("voice_unavailable") from None
    if not result:
        raise VoiceError("voice_limit", 429, 60)


def audio_duration(audio, extension):
    """Probe untrusted audio before sending it to a billed provider; always remove scratch data."""
    path = None
    try:
        with tempfile.NamedTemporaryFile(suffix="." + extension, delete=False) as scratch:
            path = Path(scratch.name)
            scratch.write(audio)
        demuxer = {"webm": "matroska", "mp4": "mov", "ogg": "ogg", "wav": "wav"}[extension]
        result = subprocess.run(["ffmpeg", "-v", "error", "-protocol_whitelist", "file,pipe",
                                 "-f", demuxer, "-i", str(path), "-t", "21",
                                 "-vn", "-ar", "8000", "-ac", "1", "-f", "s16le", "pipe:1"],
                                capture_output=True, timeout=10, check=True)
        duration = len(result.stdout) / 16000
        # Decode handles browser WebM files without duration metadata, bounded to 21 seconds.
        if not 0 < duration <= 20.5:
            raise VoiceError("invalid_audio", 400)
        return duration
    except FileNotFoundError:
        raise VoiceError("voice_unavailable") from None
    except (ValueError, subprocess.SubprocessError):
        raise VoiceError("invalid_audio", 400) from None
    finally:
        if path:
            path.unlink(missing_ok=True)


class VoiceService:
    def __init__(self):
        self.synthesis_lock = asyncio.Lock()
        self.credentials = None

    async def google_token(self):
        try:
            import google.auth
            from google.auth.transport.requests import Request
            if self.credentials is None:
                scopes = ["https://www.googleapis.com/auth/cloud-platform"]
                if settings.GOOGLE_APPLICATION_CREDENTIALS:
                    from google.oauth2.service_account import Credentials
                    self.credentials = await asyncio.to_thread(Credentials.from_service_account_file,
                        settings.GOOGLE_APPLICATION_CREDENTIALS, scopes=scopes)
                else:
                    self.credentials, _ = await asyncio.to_thread(google.auth.default, scopes=scopes)
            if not self.credentials.valid:
                await asyncio.to_thread(self.credentials.refresh, Request())
            return self.credentials.token
        except Exception:
            raise VoiceError("voice_credentials") from None

    async def _post(self, url, headers, **kwargs):
        try:
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=30)) as session:
                async with session.post(url, headers=headers, **kwargs) as response:
                    if response.status == 429:
                        raise VoiceError("voice_limit", 429, 60)
                    if response.status >= 400:
                        logger.warning("voice provider failure status=%s", response.status)
                        raise VoiceError("voice_provider")
                    return await response.json()
        except (aiohttp.ClientError, asyncio.TimeoutError, ValueError):
            raise VoiceError("voice_provider") from None

    async def speech(self, text, language):
        if not text.strip() or len(text.encode("utf-8")) > 4500 or language not in VOICES:
            raise VoiceError("invalid_voice_text", 400)
        voice = VOICES[language]
        key = hashlib.sha256(json.dumps([text, language, voice, 0.9, "MP3"],
                                       ensure_ascii=False).encode()).hexdigest()
        root = Path(settings.VOICE_CACHE_DIR).resolve()
        path = root / (key + ".mp3")
        async with self.synthesis_lock:
            root.mkdir(parents=True, exist_ok=True)
            if path.exists():
                path.touch()
                logger.info("voice speech cache_hit=1")
                return path.read_bytes()
            token = await self.google_token()
            month = datetime.now(timezone.utc).strftime("%Y-%m")
            await reserve([(f"voice:tts:{month}", len(text), settings.VOICE_TTS_MONTHLY_CHAR_LIMIT, 40 * 86400)])
            response = await self._post("https://texttospeech.googleapis.com/v1/text:synthesize",
                {"Authorization": "Bearer " + token}, json={
                    "input": {"text": text},
                    "voice": {"languageCode": voice[:5], "name": voice},
                    "audioConfig": {"audioEncoding": "MP3", "speakingRate": 0.9},
                })
            try:
                audio = base64.b64decode(response["audioContent"], validate=True)
            except (KeyError, ValueError, TypeError):
                raise VoiceError("voice_provider") from None
            if not audio or len(audio) > settings.VOICE_CACHE_MAX_BYTES:
                raise VoiceError("voice_provider")
            files = sorted(root.glob("*.mp3"), key=lambda p: p.stat().st_mtime)
            used = sum(p.stat().st_size for p in files)
            for old in files:
                if used + len(audio) <= settings.VOICE_CACHE_MAX_BYTES:
                    break
                used -= old.stat().st_size
                old.unlink()
            temporary = path.with_suffix(".tmp")
            temporary.write_bytes(audio)
            temporary.replace(path)
            logger.info("voice speech cache_hit=0 characters=%s", len(text))
            return audio

    async def transcribe(self, user_id, audio, mime, language):
        mime = mime.split(";")[0].lower()
        if not audio or len(audio) > MAX_AUDIO_BYTES or mime not in MIME_EXTENSIONS:
            raise VoiceError("invalid_audio", 400)
        await asyncio.to_thread(audio_duration, audio, MIME_EXTENSIONS[mime])
        # Reserve the maximum accepted recording length, rather than trusting client duration.
        now = int(time.time())
        await reserve([
            (f"voice:user:{user_id}:{now // 86400}", 1, settings.VOICE_USER_DAILY_LIMIT, 172800),
            (f"voice:requests:day:{now // 86400}", 1, settings.VOICE_GLOBAL_DAILY_LIMIT, 172800),
            (f"voice:requests:minute:{now // 60}", 1, settings.VOICE_GLOBAL_MINUTE_LIMIT, 120),
            (f"voice:seconds:hour:{now // 3600}", 21, settings.VOICE_GLOBAL_HOURLY_SECONDS, 7200),
            (f"voice:seconds:day:{now // 86400}", 21, settings.VOICE_GLOBAL_DAILY_SECONDS, 172800),
        ])
        form = aiohttp.FormData()
        form.add_field("file", audio, filename="answer." + MIME_EXTENSIONS[mime], content_type=mime)
        form.add_field("model", "whisper-large-v3-turbo")
        form.add_field("language", language)
        form.add_field("response_format", "json")
        form.add_field("temperature", "0")
        response = await self._post("https://api.groq.com/openai/v1/audio/transcriptions",
            {"Authorization": "Bearer " + settings.GROQ_API_KEY}, data=form)
        text = response.get("text", "")
        if not isinstance(text, str) or not text.strip():
            raise VoiceError("voice_empty", 422)
        logger.info("voice transcription completed bytes=%s language=%s", len(audio), language)
        return text.strip()


voice_service = VoiceService()
