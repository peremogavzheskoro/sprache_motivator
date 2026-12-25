"""Compare models on learner answers with known mistakes: accuracy, price, speed.

    python tools/compare_trainer_models.py --env path/to/.env
    python tools/compare_trainer_models.py --env path/to/.env gpt-4o gpt-6-luna gpt-6-luna:low

"model:effort" sets the thinking level. Uses the bot's real check; no database or users.
Writes every explanation to trainer_models_report.md: read it, the numbers do not
show whether a rule is explained well.
"""
import argparse
import asyncio
import os
import re
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

# interface language, original, learner answer, fragments the correction must contain
# (empty = the answer is right and must be accepted)
CASES = [
    ("uk", "Я щодня їжджу на роботу автобусом.", "Ich fahre jeden Tag mit dem Bus zur Arbeit.", []),
    ("uk", "Я щодня їжджу на роботу автобусом.", "Jeden Tag fahre ich mit dem Bus zur Arbeit.", []),
    ("uk", "Мені потрібно записатися до лікаря.", "Ich brauche einen Termin beim Arzt.", []),
    ("uk", "Мій дідусь ще дуже здоровий.", "Mein Opa ist noch sehr gesund.", []),
    ("uk", "Я хотів би чашку кави.", "Ich moechte gern eine Tasse Kaffee.", []),
    ("uk", "Чи ти сортуєш сміття вдома чи на роботі?", "Trennst du den Müll daheim oder auf der Arbeit?", []),
    ("uk", "Олена подарувала Сергію теплий шарф на Різдво.", "Olena schenkte Sergij einen warmen Schal zu Weihnachten.", []),
    ("uk", "Я зателефоную тобі завтра.", "Ich rufe dich morgen an", []),
    ("ru", "Мы вчера смотрели интересный фильм.", "Wir haben gestern einen interessanten Film gesehen.", []),
    ("ru", "Я ищу новую квартиру.", "Ich bin auf der Suche nach einer neuen Wohnung.", []),
    ("uk", "Я їду з моїм братом до міста.", "Ich fahre mit meinen Bruder in die Stadt.", ["meinem Bruder"]),
    ("uk", "Сьогодні я йду до лікаря.", "Heute ich gehe zum Arzt.", ["gehe ich"]),
    ("uk", "Вчора ми поїхали до Берліна.", "Gestern haben wir nach Berlin gefahren.", ["sind"]),
    ("uk", "Моя сестра купила нову сукню.", "meine schwester hat ein neues kleid gekauft", ["Schwester", "Kleid"]),
    ("uk", "Я залишаюся вдома, бо я хворий.", "Ich bleibe zu Hause, weil ich bin krank.", ["krank bin"]),
    ("uk", "Восени листя шурхотить під ногами Марії.", "Im Herbst die Blätter raschelt unter die Füße von Maria.", ["rascheln die Blätter", "Füßen"]),
    ("uk", "На пляжі вітер шурхотить пляшками.", "am strand raschelt der wind mit die flaschen", ["Strand", "Wind", "den Flaschen"]),
    ("uk", "Мене звати Олена, мені двадцять п'ять років.", "Mein Name ist Olena, ich habe fünfundzwanzig Jahre.", ["bin fünfundzwanzig"]),
    ("uk", "Завтра о восьмій у мене співбесіда.", "Morgen habe ich ein Vorstellungsgespräch.", ["acht"]),
    ("uk", "Ключ лежить на столі.", "Der Schlüssel liegt auf den Tisch.", ["auf dem Tisch"]),
    ("uk", "Я чекаю на автобус.", "Ich warte für den Bus.", ["auf den Bus"]),
    ("uk", "Я не маю часу.", "Ich habe nicht Zeit.", ["keine Zeit"]),
    ("uk", "Вона може добре плавати.", "Sie kann gut zu schwimmen.", ["kann gut schwimmen"]),
    ("ru", "Я помогаю своей маме на кухне.", "Ich helfe meine Mutter in der Küche.", ["meiner Mutter"]),
    ("ru", "Каждый день я гуляю в парке.", "Eden Tag ich spaziere im Park.", ["Jeden Tag"]),
    ("ru", "Мой сын ходит в школу.", "Mein Sohn gehen in die Schule.", ["geht"]),
    ("ru", "Я купил хлеб в магазине.", "Ich habe das Brot im Supermarkt gekaufen.", ["gekauft"]),
    ("ru", "Я ищу новую квартиру.", "не знаю", ["Wohnung"]),
]


def read_key(env_file: str | None) -> str:
    if env_file:
        for line in Path(env_file).read_text(encoding="utf-8-sig").splitlines():
            match = re.match(r"\s*OPENAI_API_KEY\s*=\s*(.+)", line)
            if match:
                return match[1].strip().strip("\"'")
    return os.environ.get("OPENAI_API_KEY", "")


async def run_model(name: str, parallel: int) -> dict:
    from bot.config import settings
    from bot.services import usage_tracker
    from bot.services.translation_service import TranslationService

    model, _, effort = name.partition(":")
    settings.AI_CHECK_MODEL = model
    settings.AI_CHECK_REASONING_EFFORT = effort or "none"
    if model not in usage_tracker.MODEL_PRICES:
        print(f"No price for {model} in usage_tracker.MODEL_PRICES: its cost is counted as gpt-4o.")
    service, costs, gate = TranslationService(), [], asyncio.Semaphore(parallel)

    async def record(feature, used_model, usage, telegram_id=None):
        costs.append(usage_tracker.estimate_cost(used_model, usage.prompt_tokens, usage.completion_tokens))

    usage_tracker.record = record

    async def one(case):
        lang, original, answer, must = case
        async with gate:
            started = time.perf_counter()
            try:
                ok, corrected, why, quality = await service.check_translation(original, answer, "de", lang)
            except Exception as exc:
                return {"case": case, "passed": False, "foreign": False, "seconds": time.perf_counter() - started, "text": f"ERROR {type(exc).__name__}: {str(exc)[:200]}", "error": True}
        passed = ok if not must else not ok and all(part in corrected for part in must)
        rules = " ".join(why.split("\n")[1::3])
        foreign = bool(rules) and len(re.findall("[а-яіїєґё]", rules.lower())) < len(re.findall("[a-zäöüß]", rules.lower()))
        return {"case": case, "passed": passed, "foreign": foreign, "seconds": time.perf_counter() - started, "text": f"{quality}% · {corrected}\n\n{why}", "error": False}

    return {"name": name, "rows": await asyncio.gather(*map(one, CASES)), "costs": costs}


async def sample_sentences(count: int) -> str:
    """Sentences the trainers would send, with the model used for generation."""
    from bot.services.translation_service import TranslationService

    service = TranslationService()
    plan = [(level, lang) for level in ("A2", "B1") for lang in ("uk", "ru")] * count
    texts = await asyncio.gather(*(service.generate_sentence(level, "de", lang) for level, lang in plan[:count]))
    return "\n## Приклади речень\n\n" + "\n".join(f"- {level}: {text}" for (level, _), text in zip(plan, texts)) + "\n"


def report(results: list) -> str:
    out = ["# Порівняння моделей", "", "| Модель | Правильні прийняв | Помилки знайшов | Не тією мовою | Збої | ¢ за перевірку | Медіана, с | Найдовша, с |", "|---|---|---|---|---|---|---|---|"]
    for r in results:
        good = [x for x in r["rows"] if not x["case"][3]]
        bad = [x for x in r["rows"] if x["case"][3]]
        seconds = [x["seconds"] for x in r["rows"]]
        cost = statistics.mean(r["costs"]) * 100 if r["costs"] else 0
        out.append(f"| {r['name']} | {sum(x['passed'] for x in good)}/{len(good)} | {sum(x['passed'] for x in bad)}/{len(bad)} | {sum(x['foreign'] for x in r['rows'])} | {sum(x['error'] for x in r['rows'])} | {cost:.3f} | {statistics.median(seconds):.1f} | {max(seconds):.1f} |")
    for index, case in enumerate(CASES):
        out += ["", f"## {index + 1}. {case[1]}", f"Відповідь: **{case[2]}**"]
        for r in results:
            row = r["rows"][index]
            out += ["", f"**{r['name']}** {'✅' if row['passed'] else '⚠️'}", "", row["text"]]
    return "\n".join(out) + "\n"


async def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("models", nargs="*", default=["gpt-4o", "gpt-6-luna", "gpt-6-luna:low"])
    parser.add_argument("--env")
    parser.add_argument("--parallel", type=int, default=4)
    parser.add_argument("--sentences", type=int, default=0, help="also generate this many sentences")
    args = parser.parse_args()
    key = read_key(args.env)
    if not key or key.startswith("your_"):
        sys.exit("OPENAI_API_KEY is missing or still the placeholder.")
    os.environ.update(OPENAI_API_KEY=key, BOT_TOKEN="unused", MONGODB_URI="mongodb://unused")
    os.chdir(ROOT)
    results = [await run_model(name, args.parallel) for name in args.models]
    text = report(results)
    if args.sentences:
        text += await sample_sentences(args.sentences)
    Path("trainer_models_report.md").write_text(text, encoding="utf-8")
    print(text.split("\n## ")[0])


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    asyncio.run(main())
