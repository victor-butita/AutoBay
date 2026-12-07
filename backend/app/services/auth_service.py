import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from typing import Optional, Tuple

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.config import get_settings
from app.core.exceptions import ConflictError, ForbiddenError, UnauthorizedError, ValidationAppError
from app.core.security import (
    create_access_token,
    create_refresh_token,
    hash_password,
    safe_decode_token,
    verify_password,
)
from app.models.customer import Customer
from app.models.role import Role
from app.models.user import PasswordResetToken, RefreshToken, User
from app.schemas.auth import (
    ForgotPasswordOut,
    PasswordChangeRequest,
    PortalProfileOut,
    PortalProfileUpdate,
    RegisterCustomerRequest,
)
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


def request_password_reset(db: Session, email: str) -> ForgotPasswordOut:
    """Always returns a generic message; exposes reset link only outside production."""
    settings = get_settings()
    message = "If that email is registered, a reset link is ready."
    user = get_user_by_email(db, email)
    if not user or not user.is_active:
        return ForgotPasswordOut(message=message)

    raw = secrets.token_urlsafe(32)
    db.add(
        PasswordResetToken(
            user_id=user.id,
            token_hash=_hash_token(raw),
            expires_at=datetime.now(timezone.utc) + timedelta(hours=2),
        )
    )
    write_audit(
        db,
        action="auth.password_reset_requested",
        actor_user_id=user.id,
        entity_type="user",
        entity_id=str(user.id),
        summary=f"Password reset requested for {user.email}",
    )
    db.flush()
    if settings.is_production:
        # Wire SMTP later; keep response opaque in production.
        return ForgotPasswordOut(message=message)

    reset_url = f"{settings.app_url.rstrip('/')}/reset-password?token={raw}"
    return ForgotPasswordOut(message=message, reset_token=raw, reset_url=reset_url)


def reset_password_with_token(db: Session, token: str, new_password: str) -> None:
    token_hash = _hash_token(token.strip())
    row = db.scalar(select(PasswordResetToken).where(PasswordResetToken.token_hash == token_hash))
    if not row or row.used_at is not None:
        raise UnauthorizedError("Invalid or expired reset link")
    expires = row.expires_at if row.expires_at.tzinfo else row.expires_at.replace(tzinfo=timezone.utc)
    if expires < datetime.now(timezone.utc):
        raise UnauthorizedError("Invalid or expired reset link")

    user = db.get(User, row.user_id)
    if not user or not user.is_active:
        raise UnauthorizedError("Invalid or expired reset link")

    user.hashed_password = hash_password(new_password)
    row.used_at = datetime.now(timezone.utc)
    # Invalidate outstanding refresh sessions after a reset.
    for refresh in db.scalars(
        select(RefreshToken).where(RefreshToken.user_id == user.id, RefreshToken.revoked_at.is_(None))
    ).all():
        refresh.revoked_at = datetime.now(timezone.utc)
    write_audit(
        db,
        action="auth.password_reset_completed",
        actor_user_id=user.id,
        entity_type="user",
        entity_id=str(user.id),
        summary=f"Password reset completed for {user.email}",
    )
    db.flush()


def change_password(db: Session, user: User, payload: PasswordChangeRequest) -> None:
    if not verify_password(payload.current_password, user.hashed_password):
        raise UnauthorizedError("Current password is incorrect")
    if payload.current_password == payload.new_password:
        raise ValidationAppError("New password must be different")
    user.hashed_password = hash_password(payload.new_password)
    write_audit(
        db,
        action="auth.password_changed",
        actor_user_id=user.id,
        entity_type="user",
        entity_id=str(user.id),
        summary="Password changed by account holder",
    )
    db.flush()


def update_own_profile(db: Session, user: User, data: dict) -> User:
    if "full_name" in data and data["full_name"] is not None:
        user.full_name = str(data["full_name"]).strip()
    if "phone" in data:
        cleaned = (str(data["phone"]).strip() if data["phone"] is not None else "") or None
        if cleaned:
            existing = db.scalar(select(User).where(User.phone == cleaned, User.id != user.id))
            if existing:
                raise ConflictError("Phone number already in use")
        user.phone = cleaned
    write_audit(
        db,
        action="auth.profile_updated",
        actor_user_id=user.id,
        entity_type="user",
        entity_id=str(user.id),
        summary="Staff updated own profile",
    )
    db.flush()
    return user


def portal_profile_out(user: User, customer: Customer) -> PortalProfileOut:
    return PortalProfileOut(
        user_id=user.id,
        email=user.email,
        full_name=user.full_name,
        phone=user.phone or customer.phone,
        customer_id=customer.id,
        first_name=customer.first_name,
        last_name=customer.last_name,
        alternate_phone=customer.alternate_phone,
        address_line=customer.address_line,
        city=customer.city,
        segment=customer.segment,
    )


def update_portal_profile(
    db: Session,
    *,
    user: User,
    customer: Customer,
    payload: PortalProfileUpdate,
) -> PortalProfileOut:
    data = payload.model_dump(exclude_unset=True)
    if "phone" in data and data["phone"]:
        phone = data["phone"].strip()
        clash = db.scalar(select(User).where(User.phone == phone, User.id != user.id))
        if clash:
            raise ConflictError("Phone number is already in use")
        user.phone = phone
        customer.phone = phone
    if "full_name" in data and data["full_name"]:
        user.full_name = data["full_name"].strip()
        parts = user.full_name.split(" ", 1)
        if "first_name" not in data:
            customer.first_name = parts[0]
        if "last_name" not in data:
            customer.last_name = parts[1] if len(parts) > 1 else parts[0]
    if "first_name" in data and data["first_name"]:
        customer.first_name = data["first_name"].strip()
    if "last_name" in data and data["last_name"]:
        customer.last_name = data["last_name"].strip()
    if "first_name" in data or "last_name" in data:
        user.full_name = f"{customer.first_name} {customer.last_name}".strip()
    if "alternate_phone" in data:
        customer.alternate_phone = data["alternate_phone"]
    if "address_line" in data:
        customer.address_line = data["address_line"]
    if "city" in data:
        customer.city = data["city"]
    customer.email = user.email
    write_audit(
        db,
        action="portal.profile_updated",
        actor_user_id=user.id,
        entity_type="customer",
        entity_id=str(customer.id),
        summary="Customer updated portal profile",
    )
    db.flush()
    return portal_profile_out(user, customer)
