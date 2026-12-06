"""Production startup validation."""

from __future__ import annotations

import logging
from typing import List

from app.core.config import Settings

logger = logging.getLogger("autobay.startup")

WEAK_SECRETS = {
    "change-me-to-a-long-random-string",
    "dev-only-change-me-autobay-secret-key-32chars",
    "changemechangemechangemechangeme",
}


def validate_settings(settings: Settings) -> None:
    errors: List[str] = []
    warnings: List[str] = []

    if settings.is_production:
        if settings.app_debug:
            errors.append("APP_DEBUG must be false in production")
        if settings.secret_key in WEAK_SECRETS or len(settings.secret_key) < 32:
            errors.append("SECRET_KEY must be a strong unique value (32+ chars) in production")
        if settings.is_sqlite and not settings.allow_sqlite_in_prod:
            errors.append(
                "SQLite is not allowed in production. Set DATABASE_URL to MariaDB/MySQL "
                "or explicitly set ALLOW_SQLITE_IN_PROD=true for emergency single-node use"
            )
        if not settings.cors_origin_list:
            errors.append("CORS_ORIGINS must list your HTTPS frontend origin(s)")
        if any("localhost" in origin or "127.0.0.1" in origin for origin in settings.cors_origin_list):
            warnings.append("CORS_ORIGINS still includes localhost — remove before public launch")
        if settings.seed_demo_data:
            warnings.append("SEED_DEMO_DATA is enabled in production — demo users will not be created, but prefer SEED_DEMO_DATA=false")
        if not settings.trusted_hosts or settings.trusted_hosts.strip() == "*":
            warnings.append("TRUSTED_HOSTS is open (*). Set your real domain(s) for Host Africa")
        if not settings.mpesa_configured:
            warnings.append("M-Pesa Daraja credentials are not configured — STK will use mock provider")

    for warning in warnings:
        logger.warning(warning)

    if errors:
        joined = "; ".join(errors)
        raise RuntimeError(f"Production configuration invalid: {joined}")
