from typing import List, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.exceptions import ConflictError, NotFoundError
from app.core.security import hash_password
from app.models.role import Role
from app.models.user import User
from app.schemas.user import StaffCreateRequest, StaffUpdateRequest, UserOut
from app.services.audit import write_audit


def _to_out(user: User) -> UserOut:
    return UserOut(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        phone=user.phone,
        is_active=user.is_active,
        is_staff=user.is_staff,
        roles=user.role_codes(),
    )


def list_staff(db: Session) -> List[UserOut]:
    users = db.scalars(
        select(User)
        .options(selectinload(User.roles))
        .where(User.is_staff.is_(True))
        .order_by(User.full_name.asc())
    ).all()
    return [_to_out(user) for user in users]


def create_staff(
    db: Session,
    payload: StaffCreateRequest,
    *,
    actor_user_id: Optional[int] = None,
) -> UserOut:
    email = payload.email.lower().strip()
    if db.scalar(select(User).where(User.email == email)):
        raise ConflictError("Email is already registered")

    roles = db.scalars(select(Role).where(Role.code.in_(payload.role_codes))).all()
    found = {role.code for role in roles}
    missing = set(payload.role_codes) - found
    if missing:
        raise NotFoundError(f"Unknown roles: {', '.join(sorted(missing))}")
    if any(role.code == "customer" for role in roles) and len(roles) == 1:
        raise ConflictError("Staff accounts require a staff role")

    user = User(
        email=email,
        phone=payload.phone,
        full_name=payload.full_name.strip(),
        hashed_password=hash_password(payload.password),
        is_active=payload.is_active,
        is_staff=True,
        roles=list(roles),
    )
    db.add(user)
    db.flush()
    write_audit(
        db,
        action="staff.create",
        actor_user_id=actor_user_id,
        entity_type="user",
        entity_id=str(user.id),
        summary=f"Created staff user {email}",
    )
    return _to_out(user)


def update_staff(
    db: Session,
    user_id: int,
    payload: StaffUpdateRequest,
    *,
    actor_user_id: Optional[int] = None,
) -> UserOut:
    user = db.scalar(
        select(User).options(selectinload(User.roles)).where(User.id == user_id, User.is_staff.is_(True))
    )
    if not user:
        raise NotFoundError("Staff user not found")

    data = payload.model_dump(exclude_unset=True)
    role_codes = data.pop("role_codes", None)
    for key, value in data.items():
        setattr(user, key, value)

    if role_codes is not None:
        roles = db.scalars(select(Role).where(Role.code.in_(role_codes))).all()
        found = {role.code for role in roles}
        missing = set(role_codes) - found
        if missing:
            raise NotFoundError(f"Unknown roles: {', '.join(sorted(missing))}")
        user.roles = list(roles)

    write_audit(
        db,
        action="staff.update",
        actor_user_id=actor_user_id,
        entity_type="user",
        entity_id=str(user.id),
        summary=f"Updated staff user {user.email}",
    )
    db.flush()
    return _to_out(user)
