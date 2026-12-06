from functools import lru_cache
from typing import List

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = "AutoBay"
    app_env: str = "development"
    app_debug: bool = True
    app_url: str = "http://localhost:5173"
    api_url: str = "http://localhost:8000"
    api_v1_prefix: str = "/api/v1"

    secret_key: str = Field(
        default="dev-only-change-me-autobay-secret-key-32chars",
        min_length=32,
    )
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7
    algorithm: str = "HS256"

    # SQLite for Phase 1; switch DATABASE_URL to MariaDB/MySQL later without model rewrites.
    database_url: str = "sqlite:///./autobay.db"

    cors_origins: str = "http://localhost:5173"

    timezone: str = "Africa/Nairobi"
    default_currency: str = "KES"

    upload_dir: str = "./storage/uploads"
    max_upload_mb: int = 10

    mpesa_environment: str = "sandbox"
    mpesa_consumer_key: str = ""
    mpesa_consumer_secret: str = ""
    mpesa_business_short_code: str = ""
    mpesa_passkey: str = ""
    mpesa_callback_url: str = "http://localhost:8000/api/v1/payments/mpesa/callback"
    mpesa_transaction_type: str = "CustomerPayBillOnline"

    @property
    def cors_origin_list(self) -> List[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def is_sqlite(self) -> bool:
        return self.database_url.startswith("sqlite")

    @property
    def mpesa_configured(self) -> bool:
        return bool(self.mpesa_consumer_key and self.mpesa_consumer_secret and self.mpesa_passkey)


@lru_cache
def get_settings() -> Settings:
    return Settings()
