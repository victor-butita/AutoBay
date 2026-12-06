from fastapi.testclient import TestClient

from app.core.config import Settings
from app.core.startup import validate_settings
from app.main import app

client = TestClient(app)


def test_health_and_ready() -> None:
    health = client.get("/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"
    assert "X-Content-Type-Options" in health.headers
    assert health.headers["X-Frame-Options"] == "DENY"

    ready = client.get("/ready")
    assert ready.status_code == 200
    assert ready.json()["status"] == "ready"


def test_production_settings_reject_weak_secret() -> None:
    settings = Settings(
        app_env="production",
        app_debug=False,
        secret_key="dev-only-change-me-autobay-secret-key-32chars",
        database_url="mysql+pymysql://u:p@localhost/autobay",
        cors_origins="https://garage.example",
        allow_sqlite_in_prod=False,
        seed_demo_data=False,
    )
    try:
        validate_settings(settings)
        assert False, "expected RuntimeError"
    except RuntimeError as exc:
        assert "SECRET_KEY" in str(exc)


def test_production_settings_reject_sqlite_by_default() -> None:
    settings = Settings(
        app_env="production",
        app_debug=False,
        secret_key="a-strong-production-secret-key-value-123456",
        database_url="sqlite:///./prod.db",
        cors_origins="https://garage.example",
        allow_sqlite_in_prod=False,
        seed_demo_data=False,
    )
    try:
        validate_settings(settings)
        assert False, "expected RuntimeError"
    except RuntimeError as exc:
        assert "SQLite" in str(exc)


def test_production_settings_accept_mysql() -> None:
    settings = Settings(
        app_env="production",
        app_debug=False,
        secret_key="a-strong-production-secret-key-value-123456",
        database_url="mysql+pymysql://u:p@localhost/autobay",
        cors_origins="https://garage.example",
        trusted_hosts="garage.example",
        seed_demo_data=False,
        enable_api_docs=False,
    )
    validate_settings(settings)


def test_login_rate_limit_eventually_blocks() -> None:
    # Use a unique email so prior test traffic does not interfere.
    email = "ratelimit-user@example.com"
    blocked = False
    for _ in range(12):
        response = client.post(
            "/api/v1/auth/login",
            json={"email": email, "password": "definitely-wrong"},
        )
        if response.status_code == 429:
            blocked = True
            break
    assert blocked
