from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.deps import require_permissions
from app.db.session import get_db
from app.models.user import User
from app.schemas.appointment import AppointmentCreate, AppointmentListOut, AppointmentOut, AppointmentStatusUpdate
from app.services import appointment_service

router = APIRouter(prefix="/appointments", tags=["Appointments"])


@router.get("", response_model=AppointmentListOut)
def list_appointments(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    customer_id: Optional[int] = None,
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("appointments.read")),
) -> AppointmentListOut:
    items, total = appointment_service.list_appointments(
        db, page=page, page_size=page_size, customer_id=customer_id
    )
    return AppointmentListOut(items=items, total=total)


@router.post("", response_model=AppointmentOut, status_code=201)
def create_appointment(
    payload: AppointmentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("appointments.create")),
) -> AppointmentOut:
    result = appointment_service.create_appointment(db, payload, actor=current_user)
    db.commit()
    return result


@router.patch("/{appointment_id}/status", response_model=AppointmentOut)
def update_appointment_status(
    appointment_id: int,
    payload: AppointmentStatusUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("appointments.update")),
) -> AppointmentOut:
    result = appointment_service.update_status(db, appointment_id, payload, actor=current_user)
    db.commit()
    return result
