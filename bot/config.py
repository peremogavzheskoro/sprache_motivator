from pydantic_settings import BaseSettings
from pydantic import ValidationError
from typing import List


class Settings(BaseSettings):
    # Telegram
    BOT_TOKEN: str
    
    # OpenAI
    OPENAI_API_KEY: str
    # Sentences, translations and word explanations / checking of learner answers.
    AI_MODEL: str = "gpt-6-luna"
    AI_CHECK_MODEL: str = "gpt-6-luna"
    # Models newer than gpt-4 only. Thinking is billed as output and slows the reply,
    # but checking with "low" finds more mistakes (tools/compare_trainer_models.py).
    AI_REASONING_EFFORT: str = "none"
    AI_CHECK_REASONING_EFFORT: str = "low"
    
    # MongoDB (required)
    # Example: mongodb+srv://user:pass@cluster/dbname
    MONGODB_URI: str
    
    # Redis
    REDIS_HOST: str = "redis"
    REDIS_PORT: int = 6379
    
    # Admin
    ADMIN_IDS: str = ""
    
    # Bot Config
    MAX_CONCURRENT_USERS: int = 100
    DAILY_TRAINER_TIMES: str = "08:00,14:00,20:00"
    
    # Token Limits
    MAX_TOKENS_PER_USER_DAILY: int = 10000
    CACHE_TTL_SECONDS: int = 2592000  # 30 days
    
    # Subscription
    STRIPE_PAYMENT_LINK: str = ""  # Stripe payment link for €4/month subscription (translator only)
    ADMIN_CONTACT: str = "@reeziat"  # Admin contact for support
    # Public free launch: cap GPT-backed trainer sentences per user per local day.
    TRAINER_DAILY_LIMIT: int = 30
    # Word lookups (translation + GPT explanation) in the video trainer per user per day.
    VIDEO_LOOKUP_DAILY_LIMIT: int = 150
    # Global safety net for the free service: estimated USD of OpenAI usage per day (0 = no cap).
    # When reached, trainers and word explanations pause for users until the next day.
    AI_DAILY_BUDGET_USD: float = 3.0
    
    # Cloudinary (для хранения изображений карточек)
    CLOUDINARY_URL: str = ""  # cloudinary://api_key:api_secret@cloud_name
    CLOUDINARY_FOLDER: str = "sprache_motivator_flashcards"  # Папка для изображений карточек
    
    # Web App (Mini App)
    WEBAPP_URL: str = ""  # URL where the web app is hosted (e.g., https://yourdomain.com)
    WEBAPP_PORT: int = 8080  # Port for the web app server
    WEBAPP_HOST: str = ""  # Hostname for nginx-proxy (extracted from WEBAPP_URL)
    # Voice flashcards: opt-in rollout; no paid provider fallback.
    FLASHCARDS_VOICE_ENABLED: bool = False
    FLASHCARDS_VOICE_ADMIN_ONLY: bool = True
    GROQ_API_KEY: str = ""
    GOOGLE_APPLICATION_CREDENTIALS: str = ""
    VOICE_CACHE_DIR: str = "voice_cache"
    VOICE_CACHE_MAX_BYTES: int = 512 * 1024 * 1024
    VOICE_USER_DAILY_LIMIT: int = 100
    VOICE_GLOBAL_DAILY_LIMIT: int = 1800
    VOICE_GLOBAL_MINUTE_LIMIT: int = 18
    VOICE_GLOBAL_HOURLY_SECONDS: int = 6800
    VOICE_GLOBAL_DAILY_SECONDS: int = 27000
    VOICE_TTS_MONTHLY_CHAR_LIMIT: int = 3500000
    
    @property
    def redis_url(self) -> str:
        return f"redis://{self.REDIS_HOST}:{self.REDIS_PORT}"
    
    @property
    def admin_id_list(self) -> List[int]:
        if not self.ADMIN_IDS:
            return []
        return [int(x.strip()) for x in self.ADMIN_IDS.split(",") if x.strip()]
    
    @property
    def trainer_times(self) -> List[str]:
        return [x.strip() for x in self.DAILY_TRAINER_TIMES.split(",")]
    
    @property
    def mongo_enabled(self) -> bool:
        """Check if MongoDB URI is provided and valid"""
        return bool(self.MONGODB_URI and self.MONGODB_URI.startswith("mongodb"))
    
    class Config:
        env_file = ".env"


# Safe settings initialization:
# In CI/tests there may be no environment variables; avoid import-time crashes.
try:
    settings = Settings()
except ValidationError:
    # Fallback minimal values for test import context only.
    # Runtime must provide real values via environment/.env
    settings = Settings(
        BOT_TOKEN="test_token",
        OPENAI_API_KEY="test_key",
        MONGODB_URI="mongodb://localhost:27017/sprache_motivator"
    )
