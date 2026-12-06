import hashlib
from datetime import datetime, timedelta, timezone
from typing import Optional, Tuple

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.config import get_settings
from app.core.exceptions import ConflictError, ForbiddenError, UnauthorizedError
from app.core.security import (
    create_access_token,
    create_refresh_token,
    hash_password,
    safe_decode_token,
    verify_password,
)
from app.models.customer import Customer
from app.models.role import Role
from app.models.user import RefreshToken, User
from app.schemas.auth import RegisterCustomerRequest
from app.services.audit import write_audit


def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def get_user_by_email(db: Session, email: str) -> Optional[User]:
    stmt = (
        select(User)
        .options(selectinload(User.roles).selectinload(Role.permissions))
        .where(User.email == email.lower().strip())
    )
    return db.scalar(stmt)


def get_user_by_id(db: Session, user_id: int) -> Optional[User]:
    stmt = (
        select(User)
        .options(selectinload(User.roles).selectinload(Role.permissions))
        .where(User.id == user_id)
    )
    return db.scalar(stmt)


def authenticate_user(db: Session, email: str, password: str) -> User:
    user = get_user_by_email(db, email)
    if not user or not verify_password(password, user.hashed_password):
        raise UnauthorizedError("Invalid email or password")
    if not user.is_active:
        raise ForbiddenError("Account is deactivated")
    user.last_login_at = datetime.now(timezone.utc)
    return user


def issue_tokens(db: Session, user: User, user_agent: Optional[str] = None) -> Tuple[str, str]:
    settings = get_settings()
    access = create_access_token(
        str(user.id),
        extra_claims={"roles": user.role_codes(), "staff": user.is_staff},
    )
    refresh = create_refresh_token(str(user.id))
    db.add(
        RefreshToken(
            user_id=user.id,
            token_hash=_hash_token(refresh),
            expires_at=datetime.now(timezone.utc)
            + timedelta(days=settings.refresh_token_expire_days),
            user_agent=user_agent,
        )
    )
    return access, refresh


def refresh_access_token(db: Session, refresh_token: str) -> Tuple[str, str]:
    payload = safe_decode_token(refresh_token)
    if not payload or payload.get("type") != "refresh":
        raise UnauthorizedError("Invalid refresh token")

    token_hash = _hash_token(refresh_token)
    stored = db.scalar(select(RefreshToken).where(RefreshToken.token_hash == token_hash))
    if not stored or stored.revoked_at is not None:
        raise UnauthorizedError("Refresh token revoked or unknown")
    if stored.expires_at.replace(tzinfo=timezone.utc) < datetime.now(timezone.utc):
        raise UnauthorizedError("Refresh token expired")

    user = get_user_by_id(db, int(payload["sub"]))
    if not user or not user.is_active:
        raise UnauthorizedError("User unavailable")

    stored.revoked_at = datetime.now(timezone.utc)
    return issue_tokens(db, user, user_agent=stored.user_agent)


def revoke_refresh_token(db: Session, refresh_token: str) -> None:
    token_hash = _hash_token(refresh_token)
    stored = db.scalar(select(RefreshToken).where(RefreshToken.token_hash == token_hash))
    if stored and stored.revoked_at is None:
        stored.revoked_at = datetime.now(timezone.utc)


def register_customer(db: Session, payload: RegisterCustomerRequest) -> User:
    email = payload.email.lower().strip()
    phone = payload.phone.strip()
    if get_user_by_email(db, email):
        raise ConflictError("Email is already registered")
    if db.scalar(select(User).where(User.phone == phone)):
        raise ConflictError("Phone number is already registered")

    name_parts = payload.full_name.strip().split(" ", 1)
    first_name = payload.first_name or name_parts[0]
    last_name = payload.last_name or (name_parts[1] if len(name_parts) > 1 else name_parts[0])

    customer_role = db.scalar(select(Role).where(Role.code == "customer"))
    if not customer_role:
        raise ConflictError("Customer role is not configured. Run seed script.")

    user = User(
        email=email,
        phone=phone,
        full_name=payload.full_name.strip(),
        hashed_password=hash_password(payload.password),
        is_active=True,
        is_staff=False,
        roles=[customer_role],
    )
    db.add(user)
    db.flush()

    customer = Customer(
        user_id=user.id,
        first_name=first_name,
        last_name=last_name,
        email=email,
        phone=phone,
        segment="retail",
    )
    db.add(customer)
    write_audit(
        db,
        action="customer.register",
        actor_user_id=user.id,
        entity_type="user",
        entity_id=str(user.id),
        summary=f"Customer registered: {email}",
    )
    db.flush()
    return get_user_by_id(db, user.id)  # type: ignore[return-value]
