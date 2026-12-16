"""Voice matching, provider boundaries and authenticated routes; no real provider requests."""
import asyncio
import base64
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

from aiohttp import web
from aiohttp.test_utils import TestClient, TestServer

from bot.services import flashcards_voice_service as voice
from bot.webapp import voice_routes as routes


class MatchingTests(unittest.TestCase):
    def test_normalization_and_recorded_variants(self):
        self.assertTrue(voice.answer_matches("  ДОМ! ", "дом, здание; жилище\nдомик"))
        self.assertTrue(voice.answer_matches("Guten Tag!", "guten tag"))
        self.assertFalse(voice.answer_matches("", "дом"))
        self.assertFalse(voice.answer_matches("жилище", "дом"))
        self.assertFalse(voice.answer_matches("Haus", "das Haus"))
        self.assertFalse(voice.answer_matches("die Haus", "das Haus"))
        self.assertFalse(voice.answer_matches("schon", "schön"))
        self.assertTrue(voice.answer_matches("дом здание", "дом, здание"))

    def test_directions_and_interface_language(self):
        card = {"front": "дім", "back": "das Haus"}
        sides = voice.select_sides(card, "front", "back", "uk")
        self.assertEqual((sides["question"], sides["question_language"], sides["answer_language"]),
                         ("дім", "uk", "de"))
        reversed_sides = voice.select_sides(card, "back", "back", "ru")
        self.assertEqual(reversed_sides["answer_language"], "ru")
        with self.assertRaises(voice.VoiceError):
            voice.select_sides(card, "unknown", "back", "ru")

    @unittest.skipUnless(shutil.which("ffmpeg"), "ffmpeg is required for audio validation")
    def test_actual_audio_duration_and_rejection(self):
        def wav(seconds):
            return subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "sine=frequency=440",
                                   "-t", str(seconds), "-f", "wav", "pipe:1"],
                                  check=True, capture_output=True).stdout
        self.assertAlmostEqual(voice.audio_duration(wav(0.5), "wav"), 0.5, places=1)
        with self.assertRaises(voice.VoiceError):
            voice.audio_duration(wav(22), "wav")
        with self.assertRaises(voice.VoiceError):
            voice.audio_duration(b"not audio", "webm")


class ServiceTests(unittest.IsolatedAsyncioTestCase):
    async def test_synthesis_cached_and_quota_checked_only_once(self):
        with tempfile.TemporaryDirectory() as directory, \
                patch.object(voice.settings, "VOICE_CACHE_DIR", directory), \
                patch.object(voice, "reserve", new_callable=AsyncMock) as reserve:
            service = voice.VoiceService()
            service.google_token = AsyncMock(return_value="fake-token")
            service._post = AsyncMock(return_value={"audioContent": base64.b64encode(b"mp3-data").decode()})
            self.assertEqual(await service.speech("das Haus", "de"), b"mp3-data")
            self.assertEqual(await service.speech("das Haus", "de"), b"mp3-data")
            self.assertEqual(service._post.await_count, 1)
            self.assertEqual(reserve.await_count, 1)
            await service.speech("die Häuser", "de")
            self.assertEqual(service._post.await_count, 2)
            self.assertEqual(len(list(Path(directory).glob("*.mp3"))), 2)

    async def test_cache_eviction_and_concurrent_same_text(self):
        with tempfile.TemporaryDirectory() as directory, \
                patch.object(voice.settings, "VOICE_CACHE_DIR", directory), \
                patch.object(voice.settings, "VOICE_CACHE_MAX_BYTES", 8), \
                patch.object(voice, "reserve", new_callable=AsyncMock):
            service = voice.VoiceService()
            service.google_token = AsyncMock(return_value="token")
            service._post = AsyncMock(return_value={"audioContent": base64.b64encode(b"12345678").decode()})
            await asyncio.gather(service.speech("one", "de"), service.speech("one", "de"))
            self.assertEqual(service._post.await_count, 1)
            await service.speech("two", "de")
            self.assertEqual(len(list(Path(directory).glob("*.mp3"))), 1)

    async def test_quota_failure_never_calls_provider(self):
        service = voice.VoiceService()
        service._post = AsyncMock()
        with patch.object(voice, "audio_duration", return_value=1), \
                patch.object(voice, "reserve", side_effect=voice.VoiceError("voice_limit", 429)):
            with self.assertRaises(voice.VoiceError):
                await service.transcribe(1, b"audio", "audio/webm", "de")
        service._post.assert_not_awaited()

    async def test_empty_transcript_is_not_wrong_answer(self):
        service = voice.VoiceService()
        service._post = AsyncMock(return_value={"text": ""})
        with patch.object(voice, "audio_duration", return_value=1), \
                patch.object(voice, "reserve", new_callable=AsyncMock):
            with self.assertRaises(voice.VoiceError) as caught:
                await service.transcribe(1, b"audio", "audio/webm", "de")
        self.assertEqual(caught.exception.code, "voice_empty")


class RouteTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        app = web.Application(client_max_size=4 * 1024 * 1024)
        routes.install_voice_routes(app, lambda request: 7 if request.headers.get("X-Test-Auth") else None)
        self.client = TestClient(TestServer(app))
        await self.client.start_server()

    async def asyncTearDown(self):
        await self.client.close()

    async def test_authentication_and_rollout_gate(self):
        self.assertEqual((await self.client.get("/api/flashcards/voice/status")).status, 401)
        with patch.object(routes, "available", return_value=False):
            response = await self.client.post("/api/flashcards/voice/speech", headers={"X-Test-Auth": "1"},
                                              json={"role": "question"})
            self.assertEqual(response.status, 503)

    async def test_speech_uses_server_text(self):
        sides = {"question": "das Haus", "question_language": "de"}
        with patch.object(routes, "available", return_value=True), \
                patch.object(routes, "current_card", new_callable=AsyncMock, return_value=sides), \
                patch.object(routes.voice_service, "speech", new_callable=AsyncMock, return_value=b"mp3") as speech:
            response = await self.client.post("/api/flashcards/voice/speech", headers={"X-Test-Auth": "1"},
                                              json={"role": "question", "text": "client injection"})
            self.assertEqual(response.status, 200)
            speech.assert_awaited_once_with("das Haus", "de")

    async def test_stale_attempt_rejected_before_provider(self):
        with patch.object(routes, "available", return_value=True), \
                patch.object(routes, "current_card", side_effect=voice.VoiceError("voice_session_changed", 409)), \
                patch.object(routes.voice_service, "speech", new_callable=AsyncMock) as speech:
            response = await self.client.post("/api/flashcards/voice/speech", headers={"X-Test-Auth": "1"}, json={"role": "answer"})
            self.assertEqual(response.status, 409)
            speech.assert_not_awaited()

    async def test_actual_card_lookup_rejects_session_attempt_and_foreign_card(self):
        overview = {"calendar_mode": True, "session_id": "daily", "session_cards": [
            {"_id": "owned", "attempt": 2, "front": "das Haus", "back": "дом"}]}
        with patch.object(routes.mongo_service, "is_ready", return_value=True), \
                patch.object(routes.flashcards_service, "get_user_flashcards_overview", new_callable=AsyncMock,
                             return_value=overview) as fetch:
            for metadata in [
                {"session_id": "old", "card_id": "owned", "attempt": 2},
                {"session_id": "daily", "card_id": "owned", "attempt": 1},
                {"session_id": "daily", "card_id": "owned", "attempt": "2"},
                {"session_id": "daily", "card_id": "foreign", "attempt": 2},
            ]:
                with self.assertRaises(voice.VoiceError) as caught:
                    await routes.current_card(7, metadata)
                self.assertEqual(caught.exception.status, 409)
            self.assertTrue(all(call.args == (7,) for call in fetch.await_args_list))

    async def test_assessment_rechecks_session_and_never_reviews(self):
        import aiohttp
        sides = {"answer": "дом, здание", "answer_language": "ru"}
        with patch.object(routes, "available", return_value=True), \
                patch.object(routes, "current_card", new_callable=AsyncMock, return_value=sides) as card, \
                patch.object(routes.voice_service, "transcribe", new_callable=AsyncMock, return_value="ДОМ!"), \
                patch.object(routes.flashcards_service, "review_session_card", new_callable=AsyncMock) as review:
            form = aiohttp.FormData()
            form.add_field("metadata", '{}')
            form.add_field("audio", b"audio", filename="answer.webm", content_type="audio/webm")
            response = await self.client.post("/api/flashcards/voice/check", headers={"X-Test-Auth": "1"}, data=form)
            self.assertEqual(response.status, 200)
            self.assertEqual((await response.json())["result"], "know")
            self.assertEqual(card.await_count, 2)
            review.assert_not_awaited()


if __name__ == "__main__":
    unittest.main()
