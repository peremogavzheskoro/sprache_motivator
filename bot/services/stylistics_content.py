"""Curated German sentences for the Stylistics mode (no AI calls, no cost).

The sentences live in bot/data/stylistics/<level>.txt, one block per sentence:

    [scene-number] German text, where ___ marks a gap
    > Ukrainian translation | Russian translation
    word | uk | ru | uk note | ru note      the right words first, in gap order
    word | uk | ru | ~                      no note

The level plus [scene-number] is the sentence ID that user progress refers to:
never renumber or reuse it, give a new sentence the next free number.
Every wrong word must be impossible in the sentence, not just less elegant.
Every level has its own picture for a scene: bot/webapp/static/js/stylistics_scenes_<level>.js.
"""
import re
from pathlib import Path

LEVELS = ("A2", "B1", "B2")
DATA_DIR = Path(__file__).resolve().parent.parent / "data" / "stylistics"


def _parse(level: str, block: str) -> dict:
    head, translation, *rows = block.splitlines()
    scene, number, text = re.fullmatch(r"\[([a-z]+)-(\d+)] (.+)", head).groups()
    uk, ru = translation.removeprefix("> ").split(" | ")
    words = {}
    for row in rows:
        word, word_uk, word_ru, *notes = row.split(" | ")
        note_uk, note_ru = ("", "") if notes == ["~"] else notes
        words[word] = {"uk": (word_uk, note_uk), "ru": (word_ru, note_ru)}
    return {
        "id": f"{level.lower()}-{scene}-{number}", "level": level, "scene": scene, "number": int(number),
        "text": text, "right": list(words)[:text.count("___")],
        "translation": {"uk": uk, "ru": ru}, "words": words,
    }


def _load(level: str) -> list[dict]:
    blocks = (DATA_DIR / f"{level.lower()}.txt").read_text(encoding="utf-8").strip().split("\n\n")
    # First the first sentence of every scene, then the second ones: pictures alternate.
    return sorted((_parse(level, block) for block in blocks), key=lambda item: item["number"])


ITEMS = [item for level in LEVELS for item in _load(level)]
ITEMS_BY_ID = {item["id"]: item for item in ITEMS}
