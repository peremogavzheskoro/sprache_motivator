from openai import AsyncOpenAI
from typing import Optional, Tuple
import re
import json
from bot.config import settings
from bot.services.ai_models import chat_params
from bot.locales.texts import get_text
from bot.services.redis_service import redis_service
from bot.services.trainer_feedback import same_answer


class TranslationService:
    def __init__(self):
        # Fail fast: a user waiting in chat should not hang for minutes on an API outage.
        self.client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY, timeout=30.0, max_retries=1)

    async def _chat(self, feature: str, **kwargs):
        """chat.completions.create that records tokens and cost for the current user."""
        from bot.services import usage_tracker
        response = await self.client.chat.completions.create(**kwargs)
        await usage_tracker.record(feature, kwargs.get("model", ""), getattr(response, "usage", None))
        return response

    async def translate(
        self, 
        text: str, 
        source_lang: str, 
        target_lang: str,
        user_id: Optional[int] = None
    ) -> Tuple[str, int]:
        """
        Translate text using OpenAI API with caching
        Returns: (translation, tokens_used)
        """
        # Check cache first
        cached = await redis_service.get_cached_translation(text, source_lang, target_lang)
        if cached:
            return cached, 0
        
        # Check token limit
        if user_id:
            tokens_used_today = await redis_service.get_user_tokens_today(user_id)
            if tokens_used_today >= settings.MAX_TOKENS_PER_USER_DAILY:
                raise Exception("Daily token limit reached")
        
        # Prepare prompt based on target language
        if target_lang == "de":
            prompt = f"Translate the following text to German. If it's a noun, include the appropriate article (der/die/das). Provide only the translation without explanations.\n\nText: {text}"
        elif source_lang == "auto":
            # Auto-detect source language for English/German text
            prompt = f"Translate the following text to {target_lang}. Provide only the translation without explanations.\n\nText: {text}"
        else:
            prompt = f"Translate the following text from {source_lang} to {target_lang}. Provide only the translation without explanations.\n\nText: {text}"
        
        # Call OpenAI API
        response = await self._chat(
            "translator" if user_id else "trainer_translate",
            messages=[
                {"role": "system", "content": "You are a professional translator."},
                {"role": "user", "content": prompt}
            ],
            **chat_params(settings.AI_MODEL, max_tokens=500, temperature=0.3),
        )
        
        translation = response.choices[0].message.content.strip()
        tokens_used = response.usage.total_tokens
        
        # Cache the translation
        await redis_service.cache_translation(text, source_lang, target_lang, translation)
        
        # Update user token count
        if user_id:
            await redis_service.increment_user_tokens(user_id, tokens_used)
        
        return translation, tokens_used
    
    async def generate_sentence(self, difficulty: str, target_lang: str, interface_lang: str, topic=None, user_id: int = None) -> str:
        """Generate a sentence for daily trainer.
        If user_id is provided, avoids generating sentences the user has already mastered (100% quality).
        """
        from bot.models.database import TrainerTopic, TOPIC_METADATA
        from bot.services import mongo_service
        import random
        import hashlib
        
        # Map language codes to full names for clarity
        lang_names = {
            "uk": "Ukrainian",
            "ru": "Russian", 
            "en": "English",
            "de": "German"
        }
        
        difficulty_descriptions = {
            "A2": "elementary level (A2)",
            "B1": "intermediate level (B1)",
            "B2": "upper-intermediate level (B2)",
            "A2-B2": "mixed difficulty between A2 and B2"
        }
        
        # Sentence length limits by difficulty level (in words)
        sentence_length_limits = {
            "A2": "5-10 words",
            "B1": "8-14 words", 
            "B2": "10-18 words",
            "A2-B2": "6-15 words"
        }
        
        # Topic descriptions for prompts
        topic_descriptions = {
            TrainerTopic.PERSONAL_INFO: "personal information and introduction (name, age, origin, profession)",
            TrainerTopic.FAMILY_FRIENDS: "family and friends (relationships, character, connections)",
            TrainerTopic.HOME_DAILY: "home and daily life (housing, neighbors, household chores, daily habits)",
            TrainerTopic.LEISURE_HOBBIES: "leisure and hobbies (sports, hobbies, free time, meetings)",
            TrainerTopic.SHOPPING_MONEY: "shopping and money (purchases, stores, prices, goods)",
            TrainerTopic.FOOD_DRINK: "food and drink (eating, restaurants, favorite dishes)",
            TrainerTopic.HEALTH_DOCTOR: "health and doctor visits (illness, doctor appointments, medicine)",
            TrainerTopic.TRANSPORT: "traffic and transport (bus, train, road, tickets)",
            TrainerTopic.TRAVEL_VACATION: "travel and vacation (trips, holidays, hotels, excursions)",
            TrainerTopic.WEATHER_SEASONS: "weather and seasons (weather, seasons, clothing)",
            TrainerTopic.SCHOOL_LEARNING: "school and learning (studying, language courses, exams)",
            TrainerTopic.CELEBRATIONS: "celebrations and holidays (holidays, traditions, congratulations)",
            TrainerTopic.WORK_CAREER: "work and career (job, profession, working conditions)",
            TrainerTopic.JOB_APPLICATION: "job application and CV (interview, resume, job search)",
            TrainerTopic.RESIDENCE_NEIGHBORHOOD: "residence and neighborhood (life in city/village, neighbors)",
            TrainerTopic.LEISURE_MEDIA: "leisure and media (cinema, television, internet, social media)",
            TrainerTopic.FOOD_NUTRITION: "food, drink and nutrition (eating habits, diet, health)",
            TrainerTopic.TRAVEL_TRAFFIC: "travel and traffic (journeys, transport, impressions)",
            TrainerTopic.ENVIRONMENT_NATURE: "environment and nature (ecology, waste, recycling)",
            TrainerTopic.SOCIETY_COEXISTENCE: "society and coexistence (helping others, respect, rules)",
            TrainerTopic.HEALTH_LIFESTYLE: "health and lifestyle (sports, stress, healthy living)",
            TrainerTopic.FASHION_CLOTHING: "fashion and clothing (style, shopping, appearance)",
            TrainerTopic.TECHNOLOGY_DIGITALIZATION: "technology and digitalization (impact of technology, internet, online work)",
            TrainerTopic.MEDIA_ADVERTISING: "media, advertising and consumption (advertising, manipulation, social media)",
            TrainerTopic.FUTURE_DREAMS: "future and dreams (goals, career, self-development)",
            TrainerTopic.SOCIAL_PROBLEMS: "social problems (poverty, unemployment, housing, discrimination)",
            TrainerTopic.CULTURE_IDENTITY: "culture and identity (cultural differences, traditions, integration)",
            TrainerTopic.SCIENCE_INNOVATION: "science and innovation (inventions, artificial intelligence, medicine)",
            TrainerTopic.ENVIRONMENT_CLIMATE: "environment and climate change (climate, global warming, solutions)",
            TrainerTopic.FUTURE_WORK: "work of the future (automation, remote work, work-life balance)",
        }
        
        interface_lang_name = lang_names.get(interface_lang, interface_lang)
        practice_lang_name = lang_names.get(target_lang, target_lang)
        
        # Get mastered sentence hashes if user_id provided
        mastered_hashes = set()
        if user_id and mongo_service.is_ready():
            topic_value = topic.value if topic and topic != TrainerTopic.RANDOM else None
            mastered_hashes = set(await mongo_service.get_mastered_sentences_hashes(user_id, topic_value))
        
        def _hash_sentence(sentence: str) -> str:
            """Create a normalized hash of a sentence for comparison."""
            normalized = ' '.join(sentence.lower().strip().split())
            return hashlib.md5(normalized.encode('utf-8')).hexdigest()
        
        # Handle topic selection
        topic_instruction = ""
        if topic and topic != TrainerTopic.RANDOM:
            topic_desc = topic_descriptions.get(topic, "general topic")
            topic_instruction = f" about the topic: {topic_desc}"
        elif not topic or topic == TrainerTopic.RANDOM:
            # Select random topic
            available_topics = [t for t in TrainerTopic if t != TrainerTopic.RANDOM]
            random_topic = random.choice(available_topics)
            topic_desc = topic_descriptions.get(random_topic, "general topic")
            topic_instruction = f" about the topic: {topic_desc}"
        
        # Sentence style variations for more engaging content
        style_variations = [
            "first person, about something that happened today or yesterday",
            "a question to a neighbour, colleague, doctor or shop assistant",
            "a request or an arrangement (time, place, appointment)",
            "a plan for the next days",
            "an opinion or a feeling with a simple reason",
            "a small everyday problem and what the person does about it",
            "a line from a phone call or a short message",
        ]
        
        # Try up to 5 times to generate a non-mastered sentence
        max_attempts = 5
        length_limit = sentence_length_limits.get(difficulty, "6-12 words")
        
        for attempt in range(max_attempts):
            selected_style = random.choice(style_variations)
            
            # Add uniqueness instruction on retries
            uniqueness_hint = ""
            if attempt > 0:
                uniqueness_hint = f"\n- This is attempt {attempt + 1}, so create something completely different from typical sentences"
            
            prompt = f"""Write one natural sentence in {interface_lang_name} at {difficulty_descriptions.get(difficulty, 'A2')} difficulty level{topic_instruction}.

Style: {selected_style}

Requirements:
- CRITICAL: The sentence MUST be grammatically perfect in {interface_lang_name}. Double-check verb conjugations, cases, and word endings.
- IMPORTANT: Keep the sentence SHORT - exactly {length_limit}. No longer!
- Something people really say or write in everyday life in Germany: work, appointments, offices, housing, shopping, family
- Plain facts only: no poetic images, jokes, sounds of nature or odd combinations of things
- Every word must be common, and its {practice_lang_name} translation must be known at {difficulty} level
- ONE simple idea per sentence, no compound sentences with multiple clauses{uniqueness_hint}

Provide only the sentence without any explanations."""
            
            response = await self._chat(
                "trainer_generate",
                messages=[
                    {"role": "system", "content": f"You are a native {interface_lang_name} speaker and language teacher. You write natural everyday practice sentences with PERFECT grammar. NEVER make grammar mistakes - always verify verb forms, noun cases, and word endings are correct in {interface_lang_name}."},
                    {"role": "user", "content": prompt}
                ],
                **chat_params(settings.AI_MODEL, max_tokens=150, temperature=0.8),
            )
            
            sentence = response.choices[0].message.content.strip()
            
            # Check if this sentence is already mastered
            sentence_hash = _hash_sentence(sentence)
            if sentence_hash not in mastered_hashes:
                return sentence
            
            # If mastered, try again with higher temperature
        
        # After max attempts, return the last generated sentence anyway
        # (very unlikely to hit this with GPT's randomness)
        return sentence
    
    async def check_translation(
        self,
        original: str,
        user_translation: str,
        expected_lang: str,
        interface_lang: str
    ) -> Tuple[bool, str, str, int]:
        """
        Evaluate a translation attempt.
        Returns: (is_correct, corrected_answer, explanation, quality_percentage)
        """
        lang_names = {"uk": "Ukrainian", "ru": "Russian", "en": "English", "de": "German"}
        explain_in = lang_names.get(interface_lang, interface_lang)
        target = lang_names.get(expected_lang, expected_lang)

        system_prompt = f"""You check translations into {target} written by adult learners (A2-B1).

"corrected": the learner's own sentence with the smallest changes that make it correct. Keep the learner's words and word order wherever they are acceptable. If the answer is unusable, give a natural translation.

"errors": only real mistakes, most important first, at most 3. Group mistakes of the same kind into one item.
- wrong: the exact fragment the learner wrote (empty string if something is missing)
- right: the corrected fragment, exactly as it appears in "corrected"
- rule: ONE short sentence in {explain_in}, up to 15 words, that says WHY: name the rule and what triggers it in this sentence. Simple words, no praise, never just "must be X". Write it in {explain_in} even though the sentence is {target}; name a case in {explain_in} with the {target} term in brackets.
Look at verb form and agreement, verb position, case after the verb or preposition, article and gender, noun capitals, missing or changed meaning.

These are NOT mistakes: synonyms, another correct word order or tense with the same meaning, another spelling of a name, ae/oe/ue/ss for ä/ö/ü/ß, a missing full stop at the end.
If nothing is wrong, return an empty list.

"quality": 100 no mistakes; 85-94 one small mistake; 70-84 two small or one serious; 50-69 several, meaning still clear; 20-49 meaning partly lost; 0-19 unrelated or no translation."""

        response = await self._chat(
            "trainer_check",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": json.dumps(
                    {"original": original, "learner_answer": user_translation}, ensure_ascii=False
                )},
            ],
            response_format=CHECK_FORMAT,
            **chat_params(
                settings.AI_CHECK_MODEL,
                max_tokens=1500,  # thinking counts too
                temperature=0.1,
                effort=settings.AI_CHECK_REASONING_EFFORT,
            ),
        )
        # A cut-off or refused reply fails here; the trainers then ask to send the answer again.
        data = json.loads(response.choices[0].message.content or "")

        corrected = data["corrected"].strip()
        errors = [e for e in data["errors"] if e["wrong"].strip() != e["right"].strip()][:3]
        if same_answer(user_translation, corrected):
            errors = []  # nothing was changed, so there is nothing to explain
        elif expected_lang == "de":
            # All forgotten capitals go into one item, whether or not the model listed them.
            others = [e for e in errors if e["wrong"].lower() != e["right"].lower()]
            missed = _missed_capitals(user_translation, corrected, others)
            if missed:
                errors = [e for e in errors if e in others or not set(re.findall(r"\w+", e["right"])) & set(missed)]
                errors.append({
                    "wrong": ", ".join(word.lower() for word in missed),
                    "right": ", ".join(missed),
                    "rule": get_text(interface_lang, "rule_capitals"),
                })

        quality = max(0, min(100, int(data["quality"])))
        if not errors and not same_answer(user_translation, corrected) and quality < 85:
            # The model rejects the answer but names no mistake: show the correction anyway.
            return False, corrected, get_text(interface_lang, "rule_compare"), quality
        quality = min(quality, 94) if errors else 100
        return not errors, corrected, format_errors(errors), quality


CHECK_FORMAT = {
    "type": "json_schema",
    "json_schema": {
        "name": "answer_check",
        "strict": True,
        "schema": {
            "type": "object",
            "additionalProperties": False,
            "required": ["corrected", "errors", "quality"],
            "properties": {
                "corrected": {"type": "string"},
                "errors": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "additionalProperties": False,
                        "required": ["wrong", "right", "rule"],
                        "properties": {
                            "wrong": {"type": "string"},
                            "right": {"type": "string"},
                            "rule": {"type": "string"},
                        },
                    },
                },
                "quality": {"type": "integer"},
            },
        },
    },
}


def _missed_capitals(answer: str, corrected: str, errors: list) -> list:
    """Words the learner wrote in lower case that no listed mistake mentions."""
    written = set(re.findall(r"\w+", answer))
    explained = set(re.findall(r"\w+", " ".join(e["right"] for e in errors)))
    first_written = (re.findall(r"\w+", answer) or [""])[0]
    missed = []
    for index, word in enumerate(re.findall(r"\w+", corrected)):
        if index == 0 and first_written != word.lower():
            continue  # another word was moved to the front; that is not a capitals mistake
        if word[0].isupper() and word not in written | explained and word.lower() in written:
            if word not in missed:
                missed.append(word)
    return missed


def format_errors(errors: list) -> str:
    lines = []
    for number, error in enumerate(errors, 1):
        wrong, right = error["wrong"].strip(), error["right"].strip()
        change = f"{wrong} → {right}" if wrong and right else (f"+ {right}" if right else f"− {wrong}")
        lines.append(f"{number}. {change}\n{error['rule'].strip()}")
    return "\n\n".join(lines)


translation_service = TranslationService()
