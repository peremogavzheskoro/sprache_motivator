import html
import logging

from aiogram import Router, F
from aiogram.filters import Command, CommandObject, CommandStart
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext

from bot.models.database import (
    UserStatus,
    InterfaceLanguage,
    LearningLanguage,
    async_session_maker,
)
from bot.services.database_service import UserService
from bot.locales.texts import get_text
from bot.utils.keyboards import (
    HELP_SECTIONS,
    get_button_texts,
    get_help_keyboard,
    get_help_section_keyboard,
    get_language_selection_keyboard,
    get_main_menu_keyboard,
    get_new_user_admin_keyboard,
    get_onboarding_done_keyboard,
    get_onboarding_learning_language_keyboard,
)
from bot.services import acquisition, starter_decks, usage_limits
from bot.config import settings


router = Router()
logger = logging.getLogger(__name__)

# Shown before the user has picked an interface language, so it is bilingual.
FIRST_GREETING = (
    "👋 Привіт, {name}!\n\n"
    "Це <b>Sprache Motivator</b> — безкоштовний бот для щоденної практики "
    "англійської та німецької: картки зі словами й тренажери перекладу "
    "з перевіркою від штучного інтелекту.\n\n"
    "Оберіть мову інтерфейсу / Выберите язык интерфейса:"
)


def _display_name(tg_user) -> str:
    if tg_user.username:
        return f"@{tg_user.username}"
    return tg_user.first_name or "друже"


async def _clear_states(user_id: int, state: FSMContext) -> None:
    await state.clear()
    from bot.services.redis_service import redis_service
    await redis_service.clear_user_state(user_id)


async def _notify_admins_about_new_user(bot, user) -> None:
    lines = [
        "🆕 New user joined",
        "",
        f"Name: {user.first_name or ''} {user.last_name or ''}".rstrip(),
        f"Username: @{user.username or 'N/A'}",
        f"Telegram ID: {user.telegram_id}",
        f"Interface: {user.interface_language.value} · Learning: {user.learning_language.value}",
        f"Source: {acquisition.source_label((getattr(user, '_doc', None) or {}).get('source'))}",
    ]
    for admin_id in settings.admin_id_list:
        try:
            await bot.send_message(
                admin_id,
                "\n".join(lines),
                reply_markup=get_new_user_admin_keyboard(user.id),
            )
        except Exception as exc:
            logger.warning("Could not notify admin %s about new user: %s", admin_id, exc)


@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext, command: CommandObject = None):
    """Entry point: onboarding for new users, main menu for everyone else."""
    await _clear_states(message.from_user.id, state)

    async with async_session_maker() as session:
        user = await UserService.get_or_create_user(
            session,
            message.from_user.id,
            message.from_user.username,
            message.from_user.first_name,
            message.from_user.last_name,
        )

        if message.from_user.id in settings.admin_id_list:
            await UserService.update_user(
                session,
                user,
                status=UserStatus.APPROVED,
                subscription_active=True,
                subscription_until=None,
            )
            lang = user.interface_language.value
            await message.answer(get_text(lang, "main_menu"), reply_markup=get_main_menu_keyboard(user))
            return

        if user.status == UserStatus.REJECTED:
            await message.answer(get_text(user.interface_language.value, "rejected"))
            return

        if user.status == UserStatus.PENDING:
            # PENDING now means "onboarding not finished yet".
            # A labelled link (t.me/<bot>?start=threads) tells which channel brought them.
            await acquisition.record_source(
                message.from_user.id,
                acquisition.normalize_source(command.args if command else None),
            )
            await message.answer(
                FIRST_GREETING.format(name=html.escape(_display_name(message.from_user))),
                parse_mode="HTML",
                reply_markup=get_language_selection_keyboard(),
            )
            return

        lang = user.interface_language.value
        await message.answer(
            get_text(lang, "welcome_approved", name=_display_name(message.from_user)),
            reply_markup=get_main_menu_keyboard(user),
        )


@router.callback_query(F.data.startswith("lang_"))
async def select_language(callback: CallbackQuery):
    """Onboarding step 1: interface language."""
    lang_code = "uk" if callback.data == "lang_uk" else "ru"
    interface_lang = InterfaceLanguage.UKRAINIAN if lang_code == "uk" else InterfaceLanguage.RUSSIAN

    async with async_session_maker() as session:
        user = await UserService.get_or_create_user(session, callback.from_user.id)
        await UserService.update_user(session, user, interface_language=interface_lang)

        if user.status == UserStatus.PENDING:
            await callback.message.edit_text(
                get_text(lang_code, "onboarding_learning_lang"),
                reply_markup=get_onboarding_learning_language_keyboard(lang_code),
            )
        elif user.status == UserStatus.APPROVED:
            await callback.message.edit_text(get_text(lang_code, "settings_updated"))
            await callback.message.answer(
                get_text(lang_code, "main_menu"),
                reply_markup=get_main_menu_keyboard(user),
            )

    await callback.answer()


@router.callback_query(F.data.startswith("onb_learn_"))
async def select_learning_language(callback: CallbackQuery):
    """Onboarding step 2: language to learn. Grants access immediately."""
    code = "de" if callback.data == "onb_learn_de" else "en"
    learning_lang = LearningLanguage.GERMAN if code == "de" else LearningLanguage.ENGLISH

    async with async_session_maker() as session:
        user = await UserService.get_or_create_user(session, callback.from_user.id)
        if user.status == UserStatus.REJECTED:
            await callback.answer()
            return

        is_new = user.status == UserStatus.PENDING
        await UserService.update_user(
            session,
            user,
            learning_language=learning_lang,
            status=UserStatus.APPROVED,
        )
        lang = user.interface_language.value

        text = get_text(
            lang,
            "onboarding_done",
            learning_lang=get_text(lang, f"learning_lang_accusative_{code}"),
        )
        if is_new:
            try:
                decks = await starter_decks.add_starter_decks(user.telegram_id, code, lang)
            except Exception as exc:
                logger.error("Starter decks failed for %s: %s", user.telegram_id, exc)
                decks = 0
            if decks:
                text += "\n\n" + get_text(lang, "onboarding_starter_added", decks=decks)

        await callback.message.edit_text(
            text,
            parse_mode="HTML",
            reply_markup=get_onboarding_done_keyboard(lang),
        )
        await callback.message.answer(
            get_text(lang, "main_menu"),
            reply_markup=get_main_menu_keyboard(user),
        )

        if is_new:
            await _notify_admins_about_new_user(callback.bot, user)

    await callback.answer()


async def _help_text(lang: str, section: str) -> str:
    return get_text(lang, f"help_{section}", limit=usage_limits.trainer_daily_limit())


@router.message(Command("help"))
@router.message(F.text.in_(get_button_texts("btn_help")))
async def show_help(message: Message, state: FSMContext):
    """In-bot guide: overview with links to every section."""
    await _clear_states(message.from_user.id, state)
    async with async_session_maker() as session:
        user = await UserService.get_or_create_user(session, message.from_user.id)
        if user.status != UserStatus.APPROVED:
            await cmd_start(message, state)
            return
        lang = user.interface_language.value
        await message.answer(
            await _help_text(lang, "main"),
            parse_mode="HTML",
            reply_markup=get_help_keyboard(lang),
        )


@router.callback_query(F.data.startswith("help_"))
async def show_help_section(callback: CallbackQuery):
    section = callback.data.removeprefix("help_")
    if section != "main" and section not in HELP_SECTIONS:
        await callback.answer()
        return

    async with async_session_maker() as session:
        user = await UserService.get_or_create_user(session, callback.from_user.id)
        lang = user.interface_language.value

    keyboard = get_help_keyboard(lang) if section == "main" else get_help_section_keyboard(lang)
    text = await _help_text(lang, section)
    try:
        await callback.message.edit_text(text, parse_mode="HTML", reply_markup=keyboard)
    except Exception:
        # Message too old to edit or identical content: send a fresh one.
        await callback.message.answer(text, parse_mode="HTML", reply_markup=keyboard)
    await callback.answer()


@router.message(F.text.in_([
    "🎯 Ежедневный тренажёр", "🎯 Щоденний тренажер"
]))
async def switch_to_trainer(message: Message, state: FSMContext):
    """Switch to trainer mode (high priority handler)"""
    from bot.handlers.trainer import trainer_menu
    await trainer_menu(message, state)


@router.message(F.text.in_([
    "🔙 Главное меню", "🔙 Головне меню",
    "📋 Главное меню", "📋 Головне меню"
]))
async def show_main_menu(message: Message, state: FSMContext):
    """Return to main menu and clear state"""
    await state.clear()

    async with async_session_maker() as session:
        user = await UserService.get_or_create_user(session, message.from_user.id)

        if user.status != UserStatus.APPROVED:
            return

        lang = user.interface_language.value
        await message.answer(
            get_text(lang, "main_menu"),
            reply_markup=get_main_menu_keyboard(user)
        )
