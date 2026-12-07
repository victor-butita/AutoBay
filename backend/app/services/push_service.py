"""Web Push (PWA) helpers — Ready for collection alerts."""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional

from cryptography.hazmat.primitives import serialization
from py_vapid import Vapid01
from pywebpush import WebPushException, webpush
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.customer import Customer
from app.models.push import PushSubscription
from app.models.work_order import WorkOrder

logger = logging.getLogger("autobay.push")

VAPID_PATH = Path(__file__).resolve().parents[2] / "storage" / "vapid_private.pem"


def _ensure_vapid_file() -> Path:
    VAPID_PATH.parent.mkdir(parents=True, exist_ok=True)
    if not VAPID_PATH.exists():
        vapid = Vapid01()
        vapid.generate_keys()
        vapid.save_key(str(VAPID_PATH))
    return VAPID_PATH


def vapid_public_key() -> str:
    import base64

    path = _ensure_vapid_file()
    vapid = Vapid01.from_file(str(path))
    raw = vapid.public_key.public_bytes(
        encoding=serialization.Encoding.X962,
        format=serialization.PublicFormat.UncompressedPoint,
    )
    return base64.urlsafe_b64encode(raw).decode("utf-8").rstrip("=")


def upsert_subscription(
    db: Session,
    *,
    user_id: int,
    endpoint: str,
    p256dh: str,
    auth: str,
    user_agent: Optional[str] = None,
) -> PushSubscription:
    row = db.scalar(select(PushSubscription).where(PushSubscription.endpoint == endpoint))
    if row:
        row.user_id = user_id
        row.p256dh = p256dh
        row.auth = auth
        row.user_agent = user_agent
    else:
        row = PushSubscription(
            user_id=user_id,
            endpoint=endpoint,
            p256dh=p256dh,
            auth=auth,
            user_agent=user_agent,
        )
        db.add(row)
    db.flush()
    return row


def remove_subscription(db: Session, *, user_id: int, endpoint: str) -> None:
    row = db.scalar(
        select(PushSubscription).where(
            PushSubscription.user_id == user_id,
            PushSubscription.endpoint == endpoint,
        )
    )
    if row:
        db.delete(row)
        db.flush()


def _send_one(sub: PushSubscription, payload: Dict[str, Any]) -> bool:
    settings = get_settings()
    path = _ensure_vapid_file()
    subscription_info = {
        "endpoint": sub.endpoint,
        "keys": {"p256dh": sub.p256dh, "auth": sub.auth},
    }
    claims = {
        "sub": "mailto:alerts@autobay.local",
    }
    try:
        webpush(
            subscription_info=subscription_info,
            data=json.dumps(payload),
            vapid_private_key=str(path),
            vapid_claims=claims,
            ttl=60 * 60 * 12,
        )
        return True
    except WebPushException as exc:
        status = getattr(getattr(exc, "response", None), "status_code", None)
        logger.warning("push failed user=%s status=%s err=%s", sub.user_id, status, exc)
        # Gone / invalid subscription
        if status in {404, 410}:
            return False
        return True  # keep subscription on transient errors
    except Exception as exc:  # noqa: BLE001
        logger.warning("push unexpected error user=%s err=%s", sub.user_id, exc)
        return True


def notify_user(db: Session, user_id: int, payload: Dict[str, Any]) -> int:
    rows: List[PushSubscription] = list(
        db.scalars(select(PushSubscription).where(PushSubscription.user_id == user_id)).all()
    )
    sent = 0
    stale: List[PushSubscription] = []
    for row in rows:
        ok = _send_one(row, payload)
        if ok is False:
            stale.append(row)
        elif ok:
            sent += 1
    for row in stale:
        db.delete(row)
    if stale:
        db.flush()
    return sent


def notify_ready_for_collection(db: Session, order: WorkOrder) -> int:
    customer = order.customer
    if customer is None:
        customer = db.get(Customer, order.customer_id)
    if not customer or not customer.user_id:
        return 0
    plate = None
    if order.vehicle:
        plate = order.vehicle.registration_number
    settings = get_settings()
    title = "Your car is ready for collection"
    body = f"{plate or 'Your vehicle'} · {order.job_card_number} is ready at the bay."
    return notify_user(
        db,
        customer.user_id,
        {
            "title": title,
            "body": body,
            "url": f"{settings.app_url.rstrip('/')}/portal/jobs/{order.id}",
            "tag": f"ready-{order.id}",
        },
    )
