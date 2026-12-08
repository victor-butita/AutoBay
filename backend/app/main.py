from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text

from app import __version__
from app.api.v1.router import api_router
from app.core.config import Settings, get_settings
from app.core.exceptions import AppError, app_error_handler, http_error_handler
from app.core.security_headers import SecurityHeadersMiddleware
from app.core.startup import validate_settings
from app.db.base import Base
from app.db.session import SessionLocal, engine
from app.seed import seed_reference_data
import app.models  # noqa: F401 — register models for metadata


def resolve_frontend_dir(settings: Settings) -> Path | None:
    """Locate Vue build (public_html) so Passenger can serve SPA routes on refresh."""
    if settings.frontend_dir:
        configured = Path(settings.frontend_dir).expanduser()
        if (configured / "index.html").is_file():
            return configured.resolve()

    backend_root = Path(__file__).resolve().parents[1]
    candidates = [
        backend_root.parent.parent / "public_html",  # …/domain/repo/backend → …/domain/public_html
        backend_root.parent / "public_html",
        Path.home() / "domains/autohub.kimtechconsultancy.co.ke/public_html",
    ]
    for candidate in candidates:
        if (candidate / "index.html").is_file():
            return candidate.resolve()
    return None


@asynccontextmanager
async def lifespan(_: FastAPI):
    settings = get_settings()
    validate_settings(settings)
    Path(settings.upload_dir).mkdir(parents=True, exist_ok=True)
    (Path(settings.upload_dir) / "branding").mkdir(parents=True, exist_ok=True)
    # Bootstrap schema if missing. Alembic remains the migration path for changes.
    Base.metadata.create_all(bind=engine)
    if settings.seed_on_startup:
        seed_reference_data()
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    docs_url = "/docs" if settings.docs_enabled else None
    redoc_url = "/redoc" if settings.docs_enabled else None
    openapi_url = f"{settings.api_v1_prefix}/openapi.json" if settings.docs_enabled else None

    application = FastAPI(
        title=settings.app_name,
        version=__version__,
        description="AutoBay garage management API",
        lifespan=lifespan,
        docs_url=docs_url,
        redoc_url=redoc_url,
        openapi_url=openapi_url,
    )
    application.add_middleware(SecurityHeadersMiddleware)
    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    if settings.is_production and settings.trusted_host_list and "*" not in settings.trusted_host_list:
        application.add_middleware(TrustedHostMiddleware, allowed_hosts=settings.trusted_host_list)

    application.add_exception_handler(AppError, app_error_handler)
    application.add_exception_handler(HTTPException, http_error_handler)
    application.include_router(api_router, prefix=settings.api_v1_prefix)
    media_root = Path(settings.upload_dir)
    media_root.mkdir(parents=True, exist_ok=True)
    application.mount("/media", StaticFiles(directory=str(media_root)), name="media")

    @application.get("/health")
    def health() -> dict:
        return {
            "status": "ok",
            "service": settings.app_name,
            "version": __version__,
            "environment": settings.app_env,
            "database": "sqlite" if settings.is_sqlite else "external",
        }

    @application.get("/ready")
    def ready() -> dict:
        try:
            with SessionLocal() as db:
                db.execute(text("SELECT 1"))
            return {"status": "ready", "database": "ok"}
        except Exception as exc:  # noqa: BLE001 - surface readiness failure
            raise HTTPException(status_code=503, detail=f"database not ready: {exc}") from exc

    frontend_dir = resolve_frontend_dir(settings)
    if frontend_dir is not None:
        index_html = frontend_dir / "index.html"

        @application.get("/{full_path:path}")
        def spa_fallback(full_path: str) -> FileResponse:
            """HostAfrica mounts Passenger on the whole domain — serve Vue on /app, /portal, etc."""
            reserved = full_path.startswith(("api/", "media/")) or full_path in {"health", "ready", "docs", "redoc", "openapi.json"}
            if reserved:
                raise HTTPException(status_code=404, detail="Not Found")
            candidate = (frontend_dir / full_path).resolve()
            try:
                candidate.relative_to(frontend_dir)
            except ValueError as exc:
                raise HTTPException(status_code=404, detail="Not Found") from exc
            if candidate.is_file():
                return FileResponse(candidate)
            return FileResponse(index_html)

    return application


app = create_app()
