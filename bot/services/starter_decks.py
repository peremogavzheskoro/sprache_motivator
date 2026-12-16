"""Ready-made beginner flashcard decks so a new user can start learning at once.

Every word exists in German and English with translations into Ukrainian and
Russian, so the same five decks are built for any learning/interface pair.
Front = word in the learning language, back = translation, example = sentence
in the learning language.
"""
from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone

from bot.services import mongo_service

logger = logging.getLogger(__name__)

# (de, en, uk, ru, example_de, example_en)
STARTER_DECKS = [
    {
        "key": "greetings",
        "name": {"uk": "Старт 1 · Знайомство", "ru": "Старт 1 · Знакомство"},
        "cards": [
            ("Hallo", "hello", "привіт", "привет", "Hallo, wie geht's?", "Hello, how are you?"),
            ("Guten Morgen", "good morning", "доброго ранку", "доброе утро", "Guten Morgen, Anna!", "Good morning, Anna!"),
            ("Tschüss", "bye", "бувай", "пока", "Tschüss, bis morgen!", "Bye, see you tomorrow!"),
            ("danke", "thank you", "дякую", "спасибо", "Danke für deine Hilfe.", "Thank you for your help."),
            ("bitte", "please", "будь ласка", "пожалуйста", "Einen Kaffee, bitte.", "A coffee, please."),
            ("Entschuldigung", "excuse me", "вибачте", "извините", "Entschuldigung, wo ist der Bahnhof?", "Excuse me, where is the station?"),
            ("ja", "yes", "так", "да", "Ja, das stimmt.", "Yes, that's right."),
            ("nein", "no", "ні", "нет", "Nein, danke.", "No, thank you."),
            ("der Name", "name", "ім'я", "имя", "Mein Name ist Max.", "My name is Max."),
            ("heißen", "to be called", "називатися", "называться", "Wie heißt du?", "What is this city called?"),
            ("wohnen", "to live", "жити, мешкати", "жить, проживать", "Ich wohne in Berlin.", "I live in London."),
            ("kommen aus", "to come from", "бути родом з", "быть родом из", "Ich komme aus der Ukraine.", "I come from Ukraine."),
        ],
    },
    {
        "key": "people",
        "name": {"uk": "Старт 2 · Люди і сім'я", "ru": "Старт 2 · Люди и семья"},
        "cards": [
            ("die Familie", "family", "сім'я", "семья", "Meine Familie ist groß.", "My family is big."),
            ("die Mutter", "mother", "мати, мама", "мать, мама", "Meine Mutter ist Lehrerin.", "My mother is a teacher."),
            ("der Vater", "father", "батько, тато", "отец, папа", "Mein Vater arbeitet viel.", "My father works a lot."),
            ("der Bruder", "brother", "брат", "брат", "Ich habe einen Bruder.", "I have a brother."),
            ("die Schwester", "sister", "сестра", "сестра", "Meine Schwester ist zehn Jahre alt.", "My sister is ten years old."),
            ("das Kind", "child", "дитина", "ребёнок", "Das Kind spielt im Garten.", "The child is playing in the garden."),
            ("der Freund", "friend", "друг", "друг", "Er ist mein bester Freund.", "He is my best friend."),
            ("der Mann", "man", "чоловік", "мужчина", "Der Mann liest eine Zeitung.", "The man is reading a newspaper."),
            ("die Frau", "woman", "жінка", "женщина", "Die Frau trinkt Tee.", "The woman is drinking tea."),
            ("alt", "old", "старий", "старый", "Mein Auto ist alt.", "My car is old."),
            ("jung", "young", "молодий", "молодой", "Sie ist noch jung.", "She is still young."),
            ("verheiratet", "married", "одружений, заміжня", "женат, замужем", "Bist du verheiratet?", "Are you married?"),
        ],
    },
    {
        "key": "food",
        "name": {"uk": "Старт 3 · Їжа та напої", "ru": "Старт 3 · Еда и напитки"},
        "cards": [
            ("das Wasser", "water", "вода", "вода", "Ein Glas Wasser, bitte.", "A glass of water, please."),
            ("das Brot", "bread", "хліб", "хлеб", "Ich kaufe Brot.", "I'm buying bread."),
            ("der Kaffee", "coffee", "кава", "кофе", "Ich trinke morgens Kaffee.", "I drink coffee in the morning."),
            ("der Tee", "tea", "чай", "чай", "Möchtest du Tee?", "Would you like some tea?"),
            ("die Milch", "milk", "молоко", "молоко", "Die Milch ist im Kühlschrank.", "The milk is in the fridge."),
            ("der Apfel", "apple", "яблуко", "яблоко", "Der Apfel ist rot.", "The apple is red."),
            ("das Fleisch", "meat", "м'ясо", "мясо", "Ich esse kein Fleisch.", "I don't eat meat."),
            ("das Gemüse", "vegetables", "овочі", "овощи", "Gemüse ist gesund.", "Vegetables are healthy."),
            ("essen", "to eat", "їсти", "есть", "Wir essen um sieben.", "We eat at seven."),
            ("trinken", "to drink", "пити", "пить", "Was möchtest du trinken?", "What would you like to drink?"),
            ("lecker", "delicious", "смачний", "вкусный", "Die Suppe ist lecker.", "The soup is delicious."),
            ("die Rechnung", "the bill", "рахунок (у кафе)", "счёт (в кафе)", "Die Rechnung, bitte!", "The bill, please!"),
        ],
    },
    {
        "key": "home",
        "name": {"uk": "Старт 4 · Дім і щоденне життя", "ru": "Старт 4 · Дом и повседневность"},
        "cards": [
            ("das Haus", "house", "будинок", "дом", "Das Haus hat einen Garten.", "The house has a garden."),
            ("die Wohnung", "apartment", "квартира", "квартира", "Meine Wohnung ist klein.", "My apartment is small."),
            ("das Zimmer", "room", "кімната", "комната", "Das Zimmer ist hell.", "The room is bright."),
            ("die Küche", "kitchen", "кухня", "кухня", "Wir kochen in der Küche.", "We cook in the kitchen."),
            ("das Bett", "bed", "ліжко", "кровать", "Das Bett ist bequem.", "The bed is comfortable."),
            ("der Tisch", "table", "стіл", "стол", "Das Buch liegt auf dem Tisch.", "The book is on the table."),
            ("schlafen", "to sleep", "спати", "спать", "Ich schlafe acht Stunden.", "I sleep eight hours."),
            ("arbeiten", "to work", "працювати", "работать", "Sie arbeitet im Büro.", "She works in an office."),
            ("aufstehen", "to get up", "вставати", "вставать", "Ich stehe um sieben Uhr auf.", "I get up at seven o'clock."),
            ("kochen", "to cook", "готувати (їжу)", "готовить (еду)", "Heute koche ich Suppe.", "Today I'm cooking soup."),
            ("heute", "today", "сьогодні", "сегодня", "Heute ist Montag.", "Today is Monday."),
            ("morgen", "tomorrow", "завтра", "завтра", "Morgen habe ich frei.", "I'm free tomorrow."),
        ],
    },
    {
        "key": "city",
        "name": {"uk": "Старт 5 · Місто і транспорт", "ru": "Старт 5 · Город и транспорт"},
        "cards": [
            ("die Stadt", "city", "місто", "город", "Berlin ist eine große Stadt.", "London is a big city."),
            ("die Straße", "street", "вулиця", "улица", "Die Straße ist sehr lang.", "The street is very long."),
            ("der Bahnhof", "station", "вокзал", "вокзал", "Der Bahnhof ist nicht weit.", "The station is not far."),
            ("der Bus", "bus", "автобус", "автобус", "Ich fahre mit dem Bus.", "I take the bus."),
            ("der Zug", "train", "поїзд", "поезд", "Der Zug hat Verspätung.", "The train is late."),
            ("das Auto", "car", "автомобіль, машина", "автомобиль, машина", "Das Auto ist neu.", "The car is new."),
            ("die Fahrkarte", "ticket", "квиток", "билет", "Ich brauche eine Fahrkarte.", "I need a ticket."),
            ("der Supermarkt", "supermarket", "супермаркет", "супермаркет", "Der Supermarkt ist bis 22 Uhr geöffnet.", "The supermarket is open until 10 p.m."),
            ("die Apotheke", "pharmacy", "аптека", "аптека", "Wo ist die nächste Apotheke?", "Where is the nearest pharmacy?"),
            ("links", "left", "ліворуч", "налево", "Gehen Sie hier links.", "Turn left here."),
            ("rechts", "right", "праворуч", "направо", "Die Bank ist rechts.", "The bank is on the right."),
            ("geradeaus", "straight ahead", "прямо", "прямо", "Gehen Sie geradeaus.", "Go straight ahead."),
        ],
    },
]

LEARNING_LANGS = ("de", "en")
INTERFACE_LANGS = ("uk", "ru")
_FIELD = {"de": 0, "en": 1, "uk": 2, "ru": 3}
_EXAMPLE = {"de": 4, "en": 5}


def build_starter_decks(learning_lang: str, interface_lang: str) -> list[dict]:
    """Decks as plain data: [{key, name, cards: [{front, back, example}]}]."""
    learning_lang = learning_lang if learning_lang in LEARNING_LANGS else "en"
    interface_lang = interface_lang if interface_lang in INTERFACE_LANGS else "uk"
    decks = []
    for deck in STARTER_DECKS:
        decks.append({
            "key": deck["key"],
            "name": deck["name"][interface_lang],
            "cards": [
                {
                    "front": row[_FIELD[learning_lang]],
                    "back": row[_FIELD[interface_lang]],
                    "example": row[_EXAMPLE[learning_lang]],
                }
                for row in deck["cards"]
            ],
        })
    return decks


async def has_starter_decks(telegram_id: int, learning_lang: str) -> bool:
    if not mongo_service.is_ready():
        return True  # nothing to offer without a database
    found = await mongo_service.db().flashcard_sets.find_one(
        {"user_id": telegram_id, "starter_pack": learning_lang}, {"_id": 1}
    )
    return found is not None


_in_progress: set[tuple[int, str]] = set()


async def add_starter_decks(telegram_id: int, learning_lang: str, interface_lang: str) -> int:
    """Create the starter decks once per learning language. Returns decks created."""
    if not mongo_service.is_ready():
        logger.warning("Starter decks skipped for %s: MongoDB not ready", telegram_id)
        return 0
    marker = (telegram_id, learning_lang)
    if marker in _in_progress:  # double tap on the button
        return 0
    _in_progress.add(marker)
    try:
        if await has_starter_decks(telegram_id, learning_lang):
            return 0
        return await _insert_starter_decks(telegram_id, learning_lang, interface_lang)
    finally:
        _in_progress.discard(marker)


async def _insert_starter_decks(telegram_id: int, learning_lang: str, interface_lang: str) -> int:

    db = mongo_service.db()
    base = datetime.now(timezone.utc)
    decks = build_starter_decks(learning_lang, interface_lang)
    for deck_index, deck in enumerate(decks):
        # Distinct timestamps keep the deck and card order stable in the daily queue.
        set_time = base + timedelta(milliseconds=deck_index)
        result = await db.flashcard_sets.insert_one({
            "user_id": telegram_id,
            "name": deck["name"],
            "starter_pack": learning_lang,
            "starter_deck": deck["key"],
            "created_at": set_time,
            "updated_at": set_time,
        })
        set_id = str(result.inserted_id)
        await db.flashcards.insert_many([
            {
                "user_id": telegram_id,
                "set_id": set_id,
                "front": card["front"],
                "back": card["back"],
                "example": card["example"],
                "created_at": set_time + timedelta(microseconds=card_index),
                "srs_status": "new",
                "srs_interval": 0,
                "srs_correct": 0,
                "srs_incorrect": 0,
            }
            for card_index, card in enumerate(deck["cards"])
        ])
    logger.info("Added %d starter decks (%s) for user %s", len(decks), learning_lang, telegram_id)
    return len(decks)
