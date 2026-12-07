from datetime import datetime, timezone
from typing import List, Optional, Tuple

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.core.exceptions import ConflictError, ForbiddenError, NotFoundError, ValidationAppError
from app.core.security import hash_password
from app.models.customer import Customer
from app.models.role import Role
from app.models.user import RefreshToken, User
from app.schemas.user import (
    AdminPasswordResetRequest,
    AdminUserCreateRequest,
    AdminUserUpdateRequest,
    StaffCreateRequest,
    StaffUpdateRequest,
    UserOut,
)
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
        last_login_at=user.last_login_at,
        customer_id=user.customer_profile.id if user.customer_profile else None,
    )


def _load_user(db: Session, user_id: int) -> Optional[User]:
    return db.scalar(
        select(User)
        .options(selectinload(User.roles), selectinload(User.customer_profile))
        .where(User.id == user_id)
    )


def list_staff(db: Session) -> List[UserOut]:
    users = db.scalars(
        select(User)
        .options(selectinload(User.roles), selectinload(User.customer_profile))
        .where(User.is_staff.is_(True))
        .order_by(User.full_name.asc())
    ).all()
    return [_to_out(user) for user in users]


def list_users(
    db: Session,
    *,
    page: int = 1,
    page_size: int = 50,
    search: Optional[str] = None,
    staff_only: Optional[bool] = None,
    visibility: str = "active",
) -> Tuple[List[UserOut], int]:
    from app.services.lifecycle import apply_is_active_visibility

    query = select(User).options(selectinload(User.roles), selectinload(User.customer_profile))
    count_query = select(func.count(User.id))
    query, count_query = apply_is_active_visibility(query, count_query, User.is_active, visibility)  # type: ignore[arg-type]
    if staff_only is True:
        query = query.where(User.is_staff.is_(True))
        count_query = count_query.where(User.is_staff.is_(True))
    elif staff_only is False:
        query = query.where(User.is_staff.is_(False))
        count_query = count_query.where(User.is_staff.is_(False))
    if search:
        term = f"%{search.strip()}%"
        filt = or_(User.email.ilike(term), User.full_name.ilike(term), User.phone.ilike(term))
        query = query.where(filt)
        count_query = count_query.where(filt)
    total = db.scalar(count_query) or 0
    rows = db.scalars(
        query.order_by(User.full_name.asc()).offset((page - 1) * page_size).limit(page_size)
    ).all()
    return [_to_out(row) for row in rows], total


def create_staff(
    db: Session,
    payload: StaffCreateRequest,
    *,
    actor_user_id: Optional[int] = None,
) -> UserOut:
    return create_user(
        db,
        AdminUserCreateRequest(
            email=payload.email,
            full_name=payload.full_name,
            phone=payload.phone,
            password=payload.password,
            role_codes=payload.role_codes,
            is_active=payload.is_active,
            create_customer_profile=False,
        ),
        actor_user_id=actor_user_id,
    )


def create_user(
    db: Session,
    payload: AdminUserCreateRequest,
    *,
    actor_user_id: Optional[int] = None,
) -> UserOut:
    email = payload.email.lower().strip()
    if db.scalar(select(User).where(User.email == email)):
        raise ConflictError("Email is already registered")
    if payload.phone:
        phone = payload.phone.strip()
        if db.scalar(select(User).where(User.phone == phone)):
            raise ConflictError("Phone number is already registered")
    else:
        phone = None

    roles = db.scalars(select(Role).where(Role.code.in_(payload.role_codes))).all()
    found = {role.code for role in roles}
    missing = set(payload.role_codes) - found
    if missing:
        raise NotFoundError(f"Unknown roles: {', '.join(sorted(missing))}")

    role_codes = {role.code for role in roles}
    is_customer_only = role_codes == {"customer"}
    is_staff = bool(role_codes - {"customer"})
    if not is_staff and not is_customer_only:
        raise ValidationAppError("Select at least one role")
    if is_staff and role_codes == {"customer"}:
        raise ConflictError("Staff accounts require a staff role")

    want_customer = payload.create_customer_profile or is_customer_only or "customer" in role_codes

    user = User(
        email=email,
        phone=phone,
        full_name=payload.full_name.strip(),
        hashed_password=hash_password(payload.password),
        is_active=payload.is_active,
        is_staff=is_staff,
        roles=list(roles),
    )
    db.add(user)
    db.flush()

    if want_customer:
        if not phone:
            raise ValidationAppError("Phone is required for customer profiles")
        parts = payload.full_name.strip().split(" ", 1)
        db.add(
            Customer(
                user_id=user.id,
                first_name=parts[0],
                last_name=parts[1] if len(parts) > 1 else parts[0],
                email=email,
                phone=phone,
                city=payload.city,
                address_line=payload.address_line,
                segment="retail",
            )
        )

    write_audit(
        db,
        action="user.create",
        actor_user_id=actor_user_id,
        entity_type="user",
        entity_id=str(user.id),
        summary=f"Created user {email} ({', '.join(sorted(role_codes))})",
    )
    db.flush()
    loaded = _load_user(db, user.id)
    assert loaded
    return _to_out(loaded)


def update_staff(
    db: Session,
    user_id: int,
    payload: StaffUpdateRequest,
    *,
    actor_user_id: Optional[int] = None,
) -> UserOut:
    return update_user(
        db,
        user_id,
        AdminUserUpdateRequest(
            full_name=payload.full_name,
            phone=payload.phone,
            is_active=payload.is_active,
            role_codes=payload.role_codes,
        ),
        actor_user_id=actor_user_id,
        staff_only=True,
    )


def update_user(
    db: Session,
    user_id: int,
    payload: AdminUserUpdateRequest,
    *,
    actor_user_id: Optional[int] = None,
    staff_only: bool = False,
) -> UserOut:
    user = _load_user(db, user_id)
    if not user or (staff_only and not user.is_staff):
        raise NotFoundError("User not found")

    data = payload.model_dump(exclude_unset=True)
    role_codes = data.pop("role_codes", None)
    if "phone" in data and data["phone"]:
        phone = data["phone"].strip()
        clash = db.scalar(select(User).where(User.phone == phone, User.id != user.id))
        if clash:
            raise ConflictError("Phone number is already registered")
        user.phone = phone
        if user.customer_profile:
            user.customer_profile.phone = phone
        data.pop("phone", None)
    for key, value in data.items():
        setattr(user, key, value)

    if role_codes is not None:
        roles = db.scalars(select(Role).where(Role.code.in_(role_codes))).all()
        found = {role.code for role in roles}
        missing = set(role_codes) - found
        if missing:
            raise NotFoundError(f"Unknown roles: {', '.join(sorted(missing))}")
        codes = {role.code for role in roles}
        if not codes:
            raise ValidationAppError("At least one role is required")
        user.roles = list(roles)
        user.is_staff = bool(codes - {"customer"})

    write_audit(
        db,
        action="user.update",
        actor_user_id=actor_user_id,
        entity_type="user",
        entity_id=str(user.id),
        summary=f"Updated user {user.email}",
    )
    db.flush()
    loaded = _load_user(db, user.id)
    assert loaded
    return _to_out(loaded)


def admin_reset_password(
    db: Session,
    user_id: int,
    payload: AdminPasswordResetRequest,
    *,
    actor: User,
) -> UserOut:
    user = _load_user(db, user_id)
    if not user:
        raise NotFoundError("User not found")
    if user.id == actor.id and "system.admin" not in actor.permission_codes():
        # Owners can still reset themselves via change-password; allow admin reset for others primarily.
        pass
    if "garage_owner" in user.role_codes() and "system.admin" not in actor.permission_codes():
        raise ForbiddenError("Only a system admin can reset an owner password")

    user.hashed_password = hash_password(payload.new_password)
    for refresh in db.scalars(
        select(RefreshToken).where(RefreshToken.user_id == user.id, RefreshToken.revoked_at.is_(None))
    ).all():
        refresh.revoked_at = datetime.now(timezone.utc)
    write_audit(
        db,
        action="user.password_reset",
        actor_user_id=actor.id,
        entity_type="user",
        entity_id=str(user.id),
        summary=f"Admin reset password for {user.email}",
    )
    db.flush()
    return _to_out(user)


def archive_users(db: Session, ids: list[int], *, actor_user_id: Optional[int] = None, active: bool = False):
    from app.services.lifecycle import bulk_set_active
    # Never archive yourself via bulk
    ids = [i for i in ids if i != actor_user_id]
    return bulk_set_active(db, model=User, ids=ids, active=active, actor_user_id=actor_user_id, entity_type="user")


def delete_user(db: Session, user_id: int, *, actor_user_id: Optional[int] = None) -> None:
    if actor_user_id and user_id == actor_user_id:
        raise ConflictError("You cannot delete your own account")
    user = db.get(User, user_id)
    if not user:
        raise NotFoundError("User not found")
    if not user.is_active:
        # allow delete only when already archived
        pass
    else:
        raise ConflictError("Archive the user before deleting")
    write_audit(
        db,
        action="user.delete",
        actor_user_id=actor_user_id,
        entity_type="user",
        entity_id=str(user_id),
        summary=f"Deleted user {user.email}",
    )
    db.delete(user)
    db.flush()


def delete_users(db: Session, ids: list[int], *, actor_user_id: Optional[int] = None):
    from app.services.lifecycle import bulk_delete

    def _one(session: Session, entity_id: int) -> None:
        delete_user(session, entity_id, actor_user_id=actor_user_id)

    return bulk_delete(db, ids=ids, actor_user_id=actor_user_id, entity_type="user", delete_one=_one)
