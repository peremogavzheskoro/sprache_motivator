"""What the learner sees after an answer; shared by the express and daily trainers."""
from __future__ import annotations

import re

from bot.locales.texts import get_text
from bot.services import mongo_service


def same_answer(left: str, right: str) -> bool:
    """Equal apart from spacing and the final punctuation mark. Letter case matters."""
    def norm(text: str) -> str:
        return re.sub(r"\s+", " ", text or "").strip().rstrip(".!?… ")
    return bool(norm(left)) and norm(left) == norm(right)


def answer_text(lang: str, is_correct: bool, quality: int, correct: str, explanation: str) -> str:
    if is_correct:
        return get_text(lang, "correct_answer_with_quality", quality=quality)
    return get_text(lang, "incorrect_answer", quality=quality, correct=correct or "", explanation=explanation or "")


async def reference_translation(training: dict, source_lang: str, target_lang: str) -> str:
    """Translation for the hint button, made only when somebody asks for it."""
    saved = training.get("expected_translation")
    if saved:
        return saved
    from bot.services.translation_service import translation_service
    translation, _ = await translation_service.translate(training["sentence"], source_lang, target_lang, None)
    await mongo_service.db().training_sessions.update_one(
        {"_id": training["_id"]}, {"$set": {"expected_translation": translation}}
    )
    return translation


async def claim_retry(training_id, user_id) -> dict | None:
    """Reserve the single retry of a sentence. None if it is used, foreign or missing."""
    return await mongo_service.db().training_sessions.find_one_and_update(
        {
            "_id": training_id,
            "user_id": user_id,
            "is_correct": False,
            "retry_used": {"$ne": True},
        },
        {"$set": {"retry_used": True}},
    )


async def check_retry(training: dict, answer: str, learning_lang: str, lang: str) -> str:
    """Feedback for the second try. Free when the learner repeats the shown correction.

    Statistics are not touched: they describe the first answer.
    """
    if same_answer(answer, training.get("corrected_answer", "")):
        return get_text(lang, "retry_correct")
    from bot.services.translation_service import translation_service
    is_correct, correct, explanation, quality = await translation_service.check_translation(
        training["sentence"], answer, learning_lang, lang
    )
    if is_correct:
        return get_text(lang, "retry_correct")
    return answer_text(lang, False, quality, correct, explanation)
