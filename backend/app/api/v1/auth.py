from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.core.rate_limit import (
    enforce_forgot_password_rate_limit,
    enforce_login_rate_limit,
    enforce_register_rate_limit,
)
from app.db.session import get_db
from app.models.user import User
from app.schemas.auth import (
    ForgotPasswordOut,
    ForgotPasswordRequest,
    LoginRequest,
    PasswordChangeRequest,
    RefreshRequest,
    RegisterCustomerRequest,
    ResetPasswordRequest,
    StaffProfileUpdate,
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
    """Customer self-registration is disabled — book as guest with email/phone instead."""
    from fastapi import HTTPException

    raise HTTPException(
        status_code=410,
        detail="Customer accounts are no longer created online. Book at /book with your email and phone for job updates.",
    )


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


def _me_out(user: User) -> UserMeOut:
    return UserMeOut(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        phone=user.phone,
        is_active=user.is_active,
        is_staff=user.is_staff,
        roles=user.role_codes(),
        permissions=sorted(user.permission_codes()),
    )


@router.get("/me", response_model=UserMeOut)
def me(current_user: User = Depends(get_current_user)) -> UserMeOut:
    return _me_out(current_user)


@router.patch("/me", response_model=UserMeOut)
def update_me(
    payload: StaffProfileUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> UserMeOut:
    data = payload.model_dump(exclude_unset=True)
    auth_service.update_own_profile(db, current_user, data)
    db.commit()
    db.refresh(current_user)
    return _me_out(current_user)


@router.post("/forgot-password", response_model=ForgotPasswordOut)
def forgot_password(
    payload: ForgotPasswordRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> ForgotPasswordOut:
    enforce_forgot_password_rate_limit(request, payload.email)
    result = auth_service.request_password_reset(db, payload.email)
    db.commit()
    return result


@router.post("/reset-password", response_model=MessageOut)
def reset_password(
    payload: ResetPasswordRequest,
    db: Session = Depends(get_db),
) -> MessageOut:
    auth_service.reset_password_with_token(db, payload.token, payload.new_password)
    db.commit()
    return MessageOut(message="Password updated. You can sign in now.")


@router.post("/change-password", response_model=MessageOut)
def change_password(
    payload: PasswordChangeRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> MessageOut:
    auth_service.change_password(db, current_user, payload)
    db.commit()
    return MessageOut(message="Password changed")
