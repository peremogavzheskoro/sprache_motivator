from bot.handlers.admin import MENU_NAVIGATION_BUTTON_TEXTS
from bot.handlers.flashcards import MAIN_MENU_BUTTON_TEXTS as FLASHCARDS_MENU_BUTTON_TEXTS
from bot.handlers.friends import MAIN_MENU_BUTTON_TEXTS as FRIENDS_MENU_BUTTON_TEXTS
from bot.handlers.settings import MAIN_MENU_BUTTON_TEXTS as SUPPORT_MENU_BUTTON_TEXTS
from bot.handlers.translator import MAIN_MENU_BUTTON_TEXTS as TRANSLATOR_MENU_BUTTON_TEXTS
from bot.locales.texts import get_text
from bot.models.database import WorkMode
from bot.utils.keyboards import get_admin_menu_button_texts, get_main_menu_button_texts


def test_main_menu_buttons_do_not_be_consumed_by_active_forms():
    menu_labels = get_main_menu_button_texts()

    for label in menu_labels:
        assert label in TRANSLATOR_MENU_BUTTON_TEXTS
        assert label in FLASHCARDS_MENU_BUTTON_TEXTS
        assert label in FRIENDS_MENU_BUTTON_TEXTS
        assert label in SUPPORT_MENU_BUTTON_TEXTS
        assert label in MENU_NAVIGATION_BUTTON_TEXTS


def test_admin_form_guard_also_contains_admin_menu_buttons():
    for label in get_admin_menu_button_texts():
        assert label in MENU_NAVIGATION_BUTTON_TEXTS


def test_new_guard_messages_are_localized():
    keys = (
        "translator_nothing_to_save",
        "flashcards_text_required",
        "friend_identifier_required",
        "admin_access_enter_valid_id",
        "broadcast_text_required",
        "user_rating_mode_express",
    )

    for lang in ("uk", "ru"):
        for key in keys:
            assert get_text(lang, key) != key


def test_express_trainer_has_a_distinct_work_mode():
    assert WorkMode.EXPRESS_TRAINER.value == "express_trainer"
