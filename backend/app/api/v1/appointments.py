from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.deps import require_permissions
from app.db.session import get_db
from app.models.user import User
from app.schemas.appointment import (
    AppointmentCreate,
    AppointmentListOut,
    AppointmentOut,
    AppointmentStatusUpdate,
    AvailabilitySlotBulkCreate,
    AvailabilitySlotCreate,
    AvailabilitySlotListOut,
    AvailabilitySlotOut,
    AvailabilitySlotUpdate,
)
from app.services import appointment_service

router = APIRouter(tags=["Appointments"])


@router.get("/appointments", response_model=AppointmentListOut)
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


@router.post("/appointments", response_model=AppointmentOut, status_code=201)
def create_appointment(
    payload: AppointmentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("appointments.create")),
) -> AppointmentOut:
    result = appointment_service.create_appointment(db, payload, actor=current_user)
    db.commit()
    return result


@router.patch("/appointments/{appointment_id}/status", response_model=AppointmentOut)
def update_appointment_status(
    appointment_id: int,
    payload: AppointmentStatusUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("appointments.update")),
) -> AppointmentOut:
    result = appointment_service.update_status(db, appointment_id, payload, actor=current_user)
    db.commit()
    return result


@router.get("/queues/slots", response_model=AvailabilitySlotListOut)
def list_queue_slots(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
    bookable_only: bool = False,
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("appointments.read")),
) -> AvailabilitySlotListOut:
    items, total = appointment_service.list_slots(
        db, page=page, page_size=page_size, bookable_only=bookable_only
    )
    return AvailabilitySlotListOut(items=items, total=total)


@router.post("/queues/slots", response_model=AvailabilitySlotOut, status_code=201)
def create_queue_slot(
    payload: AvailabilitySlotCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("appointments.create")),
) -> AvailabilitySlotOut:
    result = appointment_service.create_slot(db, payload, actor=current_user)
    db.commit()
    return result


@router.post("/queues/slots/bulk", response_model=AvailabilitySlotListOut, status_code=201)
def bulk_create_queue_slots(
    payload: AvailabilitySlotBulkCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("appointments.create")),
) -> AvailabilitySlotListOut:
    items = appointment_service.bulk_create_slots(db, payload, actor=current_user)
    db.commit()
    return AvailabilitySlotListOut(items=items, total=len(items))


@router.patch("/queues/slots/{slot_id}", response_model=AvailabilitySlotOut)
def update_queue_slot(
    slot_id: int,
    payload: AvailabilitySlotUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("appointments.update")),
) -> AvailabilitySlotOut:
    result = appointment_service.update_slot(db, slot_id, payload, actor=current_user)
    db.commit()
    return result
