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

    # SQLite for local/dev; MariaDB/MySQL for production via DATABASE_URL.
    database_url: str = "sqlite:///./autobay.db"
    allow_sqlite_in_prod: bool = False

    cors_origins: str = "http://localhost:5173"
    trusted_hosts: str = "*"
    enable_api_docs: bool = True
    seed_demo_data: bool = True
    seed_on_startup: bool = True

    timezone: str = "Africa/Nairobi"
    default_currency: str = "KES"

    upload_dir: str = "./storage/uploads"
    max_upload_mb: int = 10
    # HostAfrica: absolute path to public_html so Passenger can serve the Vue SPA on refresh
    frontend_dir: str = ""

    mpesa_environment: str = "sandbox"
    mpesa_consumer_key: str = ""
    mpesa_consumer_secret: str = ""
    mpesa_business_short_code: str = ""
    mpesa_passkey: str = ""
    mpesa_callback_url: str = "http://localhost:8000/api/v1/payments/mpesa/callback"
    mpesa_transaction_type: str = "CustomerPayBillOnline"

    @property
    def is_production(self) -> bool:
        return self.app_env.lower() in {"production", "prod"}

    @property
    def cors_origin_list(self) -> List[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def trusted_host_list(self) -> List[str]:
        return [host.strip() for host in self.trusted_hosts.split(",") if host.strip()]

    @property
    def is_sqlite(self) -> bool:
        return self.database_url.startswith("sqlite")

    @property
    def mpesa_configured(self) -> bool:
        return bool(self.mpesa_consumer_key and self.mpesa_consumer_secret and self.mpesa_passkey)

    @property
    def docs_enabled(self) -> bool:
        if self.is_production:
            return self.enable_api_docs and self.app_debug
        return self.enable_api_docs


@lru_cache
def get_settings() -> Settings:
    return Settings()
