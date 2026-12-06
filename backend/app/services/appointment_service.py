from typing import List, Optional, Tuple

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.core.exceptions import ForbiddenError, NotFoundError, ValidationAppError
from app.models.appointment import Appointment
from app.models.customer import Customer
from app.models.user import User
from app.models.vehicle import Vehicle
from app.schemas.appointment import (
    AppointmentCreate,
    AppointmentOut,
    AppointmentRequest,
    AppointmentStatusUpdate,
)
from app.services.audit import write_audit

VALID_STATUSES = {
    "REQUESTED",
    "CONFIRMED",
    "CHECKED_IN",
    "COMPLETED",
    "CANCELLED",
    "NO_SHOW",
}


def _to_out(row: Appointment) -> AppointmentOut:
    return AppointmentOut(
        id=row.id,
        customer_id=row.customer_id,
        vehicle_id=row.vehicle_id,
        scheduled_start=row.scheduled_start,
        scheduled_end=row.scheduled_end,
        status=row.status,
        service_category=row.service_category,
        notes=row.notes,
        customer_notes=row.customer_notes,
        created_at=row.created_at,
        updated_at=row.updated_at,
        customer_name=row.customer.full_name if row.customer else None,
        vehicle_registration=row.vehicle.registration_number if row.vehicle else None,
    )


def list_appointments(
    db: Session,
    *,
    page: int = 1,
    page_size: int = 20,
    customer_id: Optional[int] = None,
) -> Tuple[List[AppointmentOut], int]:
    query = select(Appointment).options(
        selectinload(Appointment.customer),
        selectinload(Appointment.vehicle),
    )
    count_query = select(func.count(Appointment.id))
    if customer_id:
        query = query.where(Appointment.customer_id == customer_id)
        count_query = count_query.where(Appointment.customer_id == customer_id)
    total = db.scalar(count_query) or 0
    rows = db.scalars(
        query.order_by(Appointment.scheduled_start.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return [_to_out(row) for row in rows], total


def create_appointment(db: Session, payload: AppointmentCreate, *, actor: User) -> AppointmentOut:
    if payload.status not in VALID_STATUSES:
        raise ValidationAppError("Invalid appointment status")
    customer = db.get(Customer, payload.customer_id)
    if not customer:
        raise NotFoundError("Customer not found")
    if payload.vehicle_id:
        vehicle = db.get(Vehicle, payload.vehicle_id)
        if not vehicle or vehicle.customer_id != customer.id:
            raise ValidationAppError("Vehicle does not belong to customer")
    row = Appointment(
        customer_id=payload.customer_id,
        vehicle_id=payload.vehicle_id,
        scheduled_start=payload.scheduled_start,
        scheduled_end=payload.scheduled_end,
        status=payload.status,
        service_category=payload.service_category,
        notes=payload.notes,
        customer_notes=payload.customer_notes,
    )
    db.add(row)
    db.flush()
    write_audit(
        db,
        action="appointment.created",
        actor_user_id=actor.id,
        entity_type="appointment",
        entity_id=str(row.id),
        summary=f"Appointment for {customer.full_name}",
    )
    return _to_out(
        db.scalar(
            select(Appointment)
            .where(Appointment.id == row.id)
            .options(selectinload(Appointment.customer), selectinload(Appointment.vehicle))
        )
    )


def request_appointment(
    db: Session,
    payload: AppointmentRequest,
    *,
    customer: Customer,
    actor: User,
) -> AppointmentOut:
    if payload.vehicle_id:
        vehicle = db.get(Vehicle, payload.vehicle_id)
        if not vehicle or vehicle.customer_id != customer.id:
            raise ForbiddenError("Vehicle does not belong to your account")
    return create_appointment(
        db,
        AppointmentCreate(
            customer_id=customer.id,
            vehicle_id=payload.vehicle_id,
            scheduled_start=payload.scheduled_start,
            service_category=payload.service_category,
            customer_notes=payload.customer_notes,
            status="REQUESTED",
        ),
        actor=actor,
    )


def update_status(
    db: Session,
    appointment_id: int,
    payload: AppointmentStatusUpdate,
    *,
    actor: User,
) -> AppointmentOut:
    if payload.status not in VALID_STATUSES:
        raise ValidationAppError("Invalid appointment status")
    row = db.scalar(
        select(Appointment)
        .where(Appointment.id == appointment_id)
        .options(selectinload(Appointment.customer), selectinload(Appointment.vehicle))
    )
    if not row:
        raise NotFoundError("Appointment not found")
    row.status = payload.status
    if payload.notes is not None:
        row.notes = payload.notes
    write_audit(
        db,
        action="appointment.status",
        actor_user_id=actor.id,
        entity_type="appointment",
        entity_id=str(row.id),
        summary=f"Appointment → {payload.status}",
    )
    db.flush()
    return _to_out(row)
