from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.deps import require_permissions
from app.db.session import get_db
from app.models.user import User
from app.schemas.role import RoleMatrixOut, RoleOut, RolePermissionsUpdate
from app.services import role_service

router = APIRouter(prefix="/roles", tags=["Roles"])


@router.get("/matrix", response_model=RoleMatrixOut)
def get_role_matrix(
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("roles.manage")),
) -> RoleMatrixOut:
    return role_service.get_matrix(db)


@router.put("/{role_id}/permissions", response_model=RoleOut)
def update_role_permissions(
    role_id: int,
    payload: RolePermissionsUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("roles.manage")),
) -> RoleOut:
    result = role_service.update_role_permissions(
        db, role_id, payload.permission_codes, actor=current_user
    )
    db.commit()
    return result
