"""Telegram profile of the bot: command menu, description and short description.

The description is what a visitor sees in an empty chat before pressing Start,
so it is the first impression for everyone who arrives from an ad.
"""
import logging

from aiogram import Bot
from aiogram.types import BotCommand

logger = logging.getLogger(__name__)

# Shown as the chat title and in the Mini App header; keep it in step with the
# Instagram/Threads profiles (@sprache.motivator).
BOT_NAME = "Sprache Motivator"

PROFILE = {
    "uk": {
        "commands": [
            ("start", "Головне меню"),
            ("help", "Як працює бот"),
        ],
        "short_description": (
            "Безкоштовна щоденна практика англійської та німецької: "
            "картки й тренажери перекладу з перевіркою ШІ."
        ),
        "description": (
            "Sprache Motivator — 10–15 хвилин мовної практики на день. Безкоштовно.\n\n"
            "🎴 Картки з розумним повторенням слів\n"
            "⚡️ Тренажер перекладу речень: ШІ перевіряє й пояснює помилки\n"
            "🎯 Щоденні завдання у зручний для вас час\n"
            "📊 Прогрес, серії днів і навчання з друзями\n\n"
            "Англійська або німецька, рівні A2–B2. Натисніть «Почати»!"
        ),
    },
    "ru": {
        "commands": [
            ("start", "Главное меню"),
            ("help", "Как работает бот"),
        ],
        "short_description": (
            "Бесплатная ежедневная практика английского и немецкого: "
            "карточки и тренажёры перевода с проверкой ИИ."
        ),
        "description": (
            "Sprache Motivator — 10–15 минут языковой практики в день. Бесплатно.\n\n"
            "🎴 Карточки с умным повторением слов\n"
            "⚡️ Тренажёр перевода предложений: ИИ проверяет и объясняет ошибки\n"
            "🎯 Ежедневные задания в удобное для вас время\n"
            "📊 Прогресс, серии дней и обучение с друзьями\n\n"
            "Английский или немецкий, уровни A2–B2. Нажмите «Начать»!"
        ),
    },
}

# Telegram falls back to the default (no language_code) for every other language.
DEFAULT_LANG = "uk"


async def _ensure_name(bot: Bot) -> None:
    """Set the bot's display name once; setMyName is rate-limited, so skip it if already set."""
    try:
        current = await bot.get_my_name()
        if current.name != BOT_NAME:
            await bot.set_my_name(BOT_NAME)
    except Exception as exc:
        logger.warning("Could not update bot name: %s", exc)


async def setup_bot_profile(bot: Bot) -> None:
    """Publish name, commands and descriptions. Never blocks startup on failure."""
    await _ensure_name(bot)
    for lang, profile in PROFILE.items():
        codes = [lang, None] if lang == DEFAULT_LANG else [lang]
        commands = [BotCommand(command=c, description=d) for c, d in profile["commands"]]
        for code in codes:
            try:
                await bot.set_my_commands(commands, language_code=code)
                await bot.set_my_short_description(profile["short_description"], language_code=code)
                await bot.set_my_description(profile["description"], language_code=code)
            except Exception as exc:
                logger.warning("Could not update bot profile for %s: %s", code or "default", exc)
