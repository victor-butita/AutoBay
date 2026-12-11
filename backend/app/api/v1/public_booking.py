"""Public guest booking — no customer account required."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.appointment import (
    AppointmentOut,
    AvailabilitySlotListOut,
    GuestAppointmentRequest,
)
from app.services import appointment_service

router = APIRouter(prefix="/public", tags=["Public booking"])


@router.get("/slots", response_model=AvailabilitySlotListOut)
def list_public_slots(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db),
) -> AvailabilitySlotListOut:
    items, total = appointment_service.list_slots(
        db, page=page, page_size=page_size, bookable_only=True
    )
    return AvailabilitySlotListOut(items=items, total=total)


@router.post("/appointments", response_model=AppointmentOut, status_code=201)
def book_guest_appointment(
    payload: GuestAppointmentRequest,
    db: Session = Depends(get_db),
) -> AppointmentOut:
    result = appointment_service.guest_book_appointment(db, payload)
    db.commit()
    return result
