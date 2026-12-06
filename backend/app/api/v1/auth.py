from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.core.rate_limit import enforce_login_rate_limit, enforce_register_rate_limit
from app.db.session import get_db
from app.models.user import User
from app.schemas.auth import (
    LoginRequest,
    RefreshRequest,
    RegisterCustomerRequest,
    TokenResponse,
    UserMeOut,
)
from app.schemas.common import MessageOut
from app.services import auth_service
from app.services.audit import write_audit

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=TokenResponse, status_code=201)
def register_customer(
    payload: RegisterCustomerRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> TokenResponse:
    enforce_register_rate_limit(request)
    user = auth_service.register_customer(db, payload)
    access, refresh = auth_service.issue_tokens(
        db, user, user_agent=request.headers.get("user-agent")
    )
    db.commit()
    return TokenResponse(access_token=access, refresh_token=refresh)


@router.post("/login", response_model=TokenResponse)
def login(
    payload: LoginRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> TokenResponse:
    enforce_login_rate_limit(request, payload.email)
    user = auth_service.authenticate_user(db, payload.email, payload.password)
    access, refresh = auth_service.issue_tokens(
        db, user, user_agent=request.headers.get("user-agent")
    )
    write_audit(
        db,
        action="auth.login",
        actor_user_id=user.id,
        entity_type="user",
        entity_id=str(user.id),
        summary="User logged in",
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    return TokenResponse(access_token=access, refresh_token=refresh)


@router.post("/refresh", response_model=TokenResponse)
def refresh_token(payload: RefreshRequest, db: Session = Depends(get_db)) -> TokenResponse:
    access, refresh = auth_service.refresh_access_token(db, payload.refresh_token)
    db.commit()
    return TokenResponse(access_token=access, refresh_token=refresh)


@router.post("/logout", response_model=MessageOut)
def logout(payload: RefreshRequest, db: Session = Depends(get_db)) -> MessageOut:
    auth_service.revoke_refresh_token(db, payload.refresh_token)
    db.commit()
    return MessageOut(message="Logged out")


@router.get("/me", response_model=UserMeOut)
def me(current_user: User = Depends(get_current_user)) -> UserMeOut:
    return UserMeOut(
        id=current_user.id,
        email=current_user.email,
        full_name=current_user.full_name,
        phone=current_user.phone,
        is_active=current_user.is_active,
        is_staff=current_user.is_staff,
        roles=current_user.role_codes(),
        permissions=sorted(current_user.permission_codes()),
    )
