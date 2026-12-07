from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.deps import require_permissions
from app.db.session import get_db
from app.models.user import User
from app.schemas.common import MessageOut
from app.services import push_service

router = APIRouter(tags=["Push"])


class PushSubscribeIn(BaseModel):
    endpoint: str = Field(min_length=10, max_length=2000)
    p256dh: str = Field(min_length=10, max_length=255)
    auth: str = Field(min_length=8, max_length=255)


class PushUnsubscribeIn(BaseModel):
    endpoint: str = Field(min_length=10, max_length=2000)


class VapidPublicOut(BaseModel):
    public_key: str


@router.get("/push/vapid-public-key", response_model=VapidPublicOut)
def get_vapid_public_key() -> VapidPublicOut:
    return VapidPublicOut(public_key=push_service.vapid_public_key())


@router.post("/portal/push-subscribe", response_model=MessageOut)
def subscribe_push(
    payload: PushSubscribeIn,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("portal.self")),
) -> MessageOut:
    push_service.upsert_subscription(
        db,
        user_id=current_user.id,
        endpoint=payload.endpoint,
        p256dh=payload.p256dh,
        auth=payload.auth,
        user_agent=request.headers.get("user-agent"),
    )
    db.commit()
    return MessageOut(message="Push notifications enabled")


@router.post("/portal/push-unsubscribe", response_model=MessageOut)
def unsubscribe_push(
    payload: PushUnsubscribeIn,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("portal.self")),
) -> MessageOut:
    push_service.remove_subscription(db, user_id=current_user.id, endpoint=payload.endpoint)
    db.commit()
    return MessageOut(message="Push notifications disabled")
