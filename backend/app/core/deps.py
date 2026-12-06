from typing import Callable, Iterable, Optional

from fastapi import Depends, Header
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.exceptions import ForbiddenError, UnauthorizedError
from app.core.security import safe_decode_token
from app.db.session import get_db
from app.models.user import User
from app.services.auth_service import get_user_by_id

bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    if not credentials or credentials.scheme.lower() != "bearer":
        raise UnauthorizedError("Authentication required")
    payload = safe_decode_token(credentials.credentials)
    if not payload or payload.get("type") != "access":
        raise UnauthorizedError("Invalid or expired access token")
    user = get_user_by_id(db, int(payload["sub"]))
    if not user or not user.is_active:
        raise UnauthorizedError("User unavailable")
    return user


def get_current_active_staff(user: User = Depends(get_current_user)) -> User:
    if not user.is_staff:
        raise ForbiddenError("Staff access required")
    return user


def require_permissions(*required: str) -> Callable:
    required_set = set(required)

    def dependency(user: User = Depends(get_current_user)) -> User:
        if not required_set:
            return user
        granted = user.permission_codes()
        if "system.admin" in granted:
            return user
        if not required_set.issubset(granted):
            raise ForbiddenError(
                f"Missing permissions: {', '.join(sorted(required_set - granted))}"
            )
        return user

    return dependency


def require_any_permission(*required: str) -> Callable:
    required_set = set(required)

    def dependency(user: User = Depends(get_current_user)) -> User:
        granted = user.permission_codes()
        if "system.admin" in granted:
            return user
        if granted.isdisjoint(required_set):
            raise ForbiddenError("Insufficient permissions")
        return user

    return dependency


def client_ip(x_forwarded_for: Optional[str] = Header(default=None)) -> Optional[str]:
    if x_forwarded_for:
        return x_forwarded_for.split(",")[0].strip()
    return None


def has_permission(user: User, codes: Iterable[str]) -> bool:
    granted = user.permission_codes()
    return "system.admin" in granted or set(codes).issubset(granted)
