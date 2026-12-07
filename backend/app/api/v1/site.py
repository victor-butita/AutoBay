from fastapi import APIRouter, Depends, File, UploadFile
from sqlalchemy.orm import Session

from app.core.deps import require_permissions
from app.db.session import get_db
from app.models.user import User
from app.schemas.site import (
    LogoUploadOut,
    PublicSiteConfig,
    SiteSettingsAdminOut,
    SiteSettingsUpdate,
)
from app.services import site_service

router = APIRouter(prefix="/site", tags=["Site"])


@router.get("/public", response_model=PublicSiteConfig)
def get_public_site(db: Session = Depends(get_db)) -> PublicSiteConfig:
    return site_service.get_public_config(db)


@router.get("/settings", response_model=SiteSettingsAdminOut)
def get_site_settings(
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("site.manage")),
) -> SiteSettingsAdminOut:
    return site_service.get_admin_settings(db)


@router.put("/settings", response_model=SiteSettingsAdminOut)
def update_site_settings(
    payload: SiteSettingsUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("site.manage")),
) -> SiteSettingsAdminOut:
    result = site_service.update_settings(
        db,
        public=payload.public,
        email=payload.email,
        payments=payload.payments,
        actor=current_user,
    )
    db.commit()
    return result


@router.post("/logo", response_model=LogoUploadOut)
async def upload_logo(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("site.manage")),
) -> LogoUploadOut:
    public = await site_service.upload_logo(db, file, actor=current_user)
    db.commit()
    return LogoUploadOut(logo_url=public.logo_url or "", public=public)
