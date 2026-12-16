from bot.handlers.translator import MAIN_MENU_BUTTON_TEXTS, TRANSLATOR_BUTTON_TEXTS
from bot.locales.texts import get_text
from bot.utils.keyboards import get_main_menu_button_texts, get_translator_button_texts


def test_current_translator_buttons_open_translator_mode():
    for lang in ("uk", "ru"):
        label = get_text(lang, "btn_translator")
        assert label in get_translator_button_texts()
        assert label in TRANSLATOR_BUTTON_TEXTS


def test_menu_buttons_are_never_translation_input():
    for label in get_main_menu_button_texts():
        assert label in MAIN_MENU_BUTTON_TEXTS


def test_legacy_translator_buttons_remain_supported():
    assert "📖 Переводчик" in TRANSLATOR_BUTTON_TEXTS
    assert "📖 Перекладач" in TRANSLATOR_BUTTON_TEXTS
