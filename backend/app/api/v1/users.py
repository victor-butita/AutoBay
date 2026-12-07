from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.deps import require_permissions
from app.db.session import get_db
from app.models.user import User
from app.schemas.lifecycle import BulkActionOut, BulkIdsIn, Visibility
from app.schemas.user import (
    AdminPasswordResetRequest,
    AdminUserCreateRequest,
    AdminUserUpdateRequest,
    StaffCreateRequest,
    StaffUpdateRequest,
    UserListOut,
    UserOut,
)
from app.services import user_service

router = APIRouter(prefix="/users", tags=["Users"])


@router.get("/staff", response_model=list[UserOut])
def list_staff(
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("staff.read")),
) -> list[UserOut]:
    return user_service.list_staff(db)


@router.post("/staff", response_model=UserOut, status_code=201)
def create_staff(
    payload: StaffCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("staff.create")),
) -> UserOut:
    result = user_service.create_staff(db, payload, actor_user_id=current_user.id)
    db.commit()
    return result


@router.patch("/staff/{user_id}", response_model=UserOut)
def update_staff(
    user_id: int,
    payload: StaffUpdateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("staff.update")),
) -> UserOut:
    result = user_service.update_staff(db, user_id, payload, actor_user_id=current_user.id)
    db.commit()
    return result


@router.get("", response_model=UserListOut)
def list_users(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
    search: Optional[str] = None,
    staff_only: Optional[bool] = None,
    visibility: Visibility = Query("active"),
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("staff.read")),
) -> UserListOut:
    items, total = user_service.list_users(
        db,
        page=page,
        page_size=page_size,
        search=search,
        staff_only=staff_only,
        visibility=visibility,
    )
    return UserListOut(items=items, total=total)


@router.post("", response_model=UserOut, status_code=201)
def create_user(
    payload: AdminUserCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("staff.create")),
) -> UserOut:
    result = user_service.create_user(db, payload, actor_user_id=current_user.id)
    db.commit()
    return result


@router.post("/bulk-archive", response_model=BulkActionOut)
def bulk_archive_users(
    payload: BulkIdsIn,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("staff.update")),
) -> BulkActionOut:
    result = user_service.archive_users(
        db, payload.ids, actor_user_id=current_user.id, active=False
    )
    db.commit()
    return result


@router.post("/bulk-unarchive", response_model=BulkActionOut)
def bulk_unarchive_users(
    payload: BulkIdsIn,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("staff.update")),
) -> BulkActionOut:
    result = user_service.archive_users(
        db, payload.ids, actor_user_id=current_user.id, active=True
    )
    db.commit()
    return result


@router.post("/bulk-delete", response_model=BulkActionOut)
def bulk_delete_users(
    payload: BulkIdsIn,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("staff.update")),
) -> BulkActionOut:
    result = user_service.delete_users(db, payload.ids, actor_user_id=current_user.id)
    db.commit()
    return result


@router.patch("/{user_id}", response_model=UserOut)
def update_user(
    user_id: int,
    payload: AdminUserUpdateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("staff.update")),
) -> UserOut:
    result = user_service.update_user(db, user_id, payload, actor_user_id=current_user.id)
    db.commit()
    return result


@router.post("/{user_id}/reset-password", response_model=UserOut)
def reset_user_password(
    user_id: int,
    payload: AdminPasswordResetRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("staff.update")),
) -> UserOut:
    result = user_service.admin_reset_password(db, user_id, payload, actor=current_user)
    db.commit()
    return result
