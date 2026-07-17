from typing import Optional, Dict, List, Any
"""
app/config.py
All settings loaded from environment variables via pydantic-settings.
App will REFUSE to start if a required variable is missing.
"""
from functools import lru_cache
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # ── Database ──────────────────────────────────────────
    DATABASE_URL: str

    # ── Redis ─────────────────────────────────────────────
    REDIS_URL: str = "redis://localhost:6379/0"

    # ── Security ──────────────────────────────────────────
    SECRET_KEY: str
    REFRESH_SECRET_KEY: str
    PASSWORD_PEPPER: str
    ENCRYPTION_KEY: str = ""

    # ── App ───────────────────────────────────────────────
    APP_ENV: str = "development"
    DEBUG: bool = False
    CORS_ORIGINS: str = "http://localhost:3000"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_DAYS: int = 30

    # ── AI Gateway ────────────────────────────────────────
    OPENROUTER_API_KEY: str = ""
    OPENROUTER_BASE_URL: str = "https://openrouter.ai/api/v1"

    # ── Payment ───────────────────────────────────────────
    SAFEPAY_SECRET_KEY: str = ""
    SAFEPAY_WEBHOOK_SECRET: str = ""
    SAFEPAY_BASE_URL: str = "https://sandbox.api.getsafepay.com"

    # DialogPay
    DIALOGPAY_MERCHANT_ID: str = ""
    DIALOGPAY_DATABASE_NAME: str = ""
    DIALOGPAY_USERNAME: str = ""
    DIALOGPAY_PASSWORD: str = ""
    DIALOGPAY_PRIVATE_KEY: str = ""
    DIALOGPAY_PAYMENT_SERVICE_ID: str = ""          # ← new
    DIALOGPAY_PUBLIC_KEY: str = ""
    DIALOGPAY_BASE_URL: str = "https://checkout-ms.dialog-pay.com"
    FRONTEND_URL: str = "http://localhost:5173"

    # ── Storage ───────────────────────────────────────────
    AWS_ACCESS_KEY_ID: str = ""
    AWS_SECRET_ACCESS_KEY: str = ""
    AWS_S3_BUCKET: str = ""
    AWS_REGION: str = "ap-south-1"

    # ── Email ─────────────────────────────────────────────
    SENDGRID_API_KEY: str = ""
    SENDGRID_FROM_EMAIL: str = "noreply@yourdomain.com"

    # ── SMS ───────────────────────────────────────────────
    TWILIO_ACCOUNT_SID: str = ""
    TWILIO_AUTH_TOKEN: str = ""
    TWILIO_PHONE_NUMBER: str = ""

    # ── Search ────────────────────────────────────────────
    TAVILY_API_KEY: str = ""
    TAVILY_BASE_URL: str = "https://api.tavily.com"

    # ── Celery ────────────────────────────────────────────
    CELERY_BROKER_URL: str = "redis://localhost:6379/0"

    # ── Monitoring ────────────────────────────────────────
    SENTRY_DSN: str = ""

    # ── Computed properties ───────────────────────────────
    @property
    def cors_origins_list(self) -> List[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",")]

    @property
    def is_production(self) -> bool:
        return self.APP_ENV == "production"

    @property
    def is_development(self) -> bool:
        return self.APP_ENV == "development"

    model_config = {"env_file": ".env", "extra": "ignore"}


@lru_cache()
def get_settings() -> Settings:
    return Settings()


# Single global instance — import this everywhere
settings = get_settings()
