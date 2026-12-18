from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from bot.config import settings
from bot.locales.texts import get_text
from bot.models.database import UserStatus, async_session_maker
from bot.services.database_service import UserService
from bot.utils.keyboards import get_stylistics_button_texts, get_stylistics_keyboard

router = Router()


@router.message(F.text.in_(get_stylistics_button_texts()))
async def stylistics_menu(message: Message, state: FSMContext):
    """Show the Stylistics intro with a button that opens the Mini App."""
    await state.clear()

    async with async_session_maker() as session:
        user = await UserService.get_or_create_user(session, message.from_user.id)
        if user.status != UserStatus.APPROVED:
            return
        lang = user.interface_language.value
        await message.answer(
            get_text(lang, "stylistics_menu"),
            parse_mode="HTML",
            reply_markup=get_stylistics_keyboard(lang, settings.WEBAPP_URL),
        )
