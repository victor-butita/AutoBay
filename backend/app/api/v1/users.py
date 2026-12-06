from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.deps import require_permissions
from app.db.session import get_db
from app.models.user import User
from app.schemas.user import StaffCreateRequest, StaffUpdateRequest, UserOut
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
