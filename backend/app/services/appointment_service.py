from datetime import datetime, timedelta, timezone
from typing import List, Optional, Tuple
from zoneinfo import ZoneInfo

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.core.exceptions import ConflictError, ForbiddenError, NotFoundError, ValidationAppError
from app.models.appointment import Appointment, AvailabilitySlot
from app.models.customer import Customer
from app.models.user import User
from app.models.vehicle import Vehicle
from app.schemas.appointment import (
    AppointmentCreate,
    AppointmentOut,
    AppointmentRequest,
    AvailabilitySlotBulkCreate,
    AvailabilitySlotCreate,
    AvailabilitySlotOut,
    AvailabilitySlotUpdate,
    AppointmentStatusUpdate,
    GuestAppointmentRequest,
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

ACTIVE_BOOKING_STATUSES = {"REQUESTED", "CONFIRMED", "CHECKED_IN"}


def _aware(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


def _booked_count(db: Session, slot_id: int) -> int:
    return (
        db.scalar(
            select(func.count(Appointment.id)).where(
                Appointment.availability_slot_id == slot_id,
                Appointment.status.in_(ACTIVE_BOOKING_STATUSES),
            )
        )
        or 0
    )


def _slot_out(db: Session, slot: AvailabilitySlot, *, now: Optional[datetime] = None) -> AvailabilitySlotOut:
    now = now or datetime.now(timezone.utc)
    booked = _booked_count(db, slot.id)
    remaining = max(0, slot.capacity - booked)
    starts = _aware(slot.starts_at)
    is_bookable = (
        slot.status == "OPEN"
        and remaining > 0
        and starts > now
    )
    return AvailabilitySlotOut(
        id=slot.id,
        starts_at=slot.starts_at,
        ends_at=slot.ends_at,
        capacity=slot.capacity,
        booked_count=booked,
        remaining=remaining,
        service_category=slot.service_category,
        status=slot.status,
        label=slot.label,
        notes=slot.notes,
        created_at=slot.created_at,
        is_bookable=is_bookable,
    )


def _to_out(row: Appointment) -> AppointmentOut:
    return AppointmentOut(
        id=row.id,
        customer_id=row.customer_id,
        vehicle_id=row.vehicle_id,
        availability_slot_id=row.availability_slot_id,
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
        slot_label=row.availability_slot.label if row.availability_slot else None,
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
        selectinload(Appointment.availability_slot),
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


NAIROBI = ZoneInfo("Africa/Nairobi")


def ensure_upcoming_slots(db: Session, *, days: int = 10) -> int:
    """Publish default weekday bay slots when the public calendar has nothing bookable."""
    existing, _ = list_slots(db, page=1, page_size=1, bookable_only=True)
    if existing:
        return 0

    now = datetime.now(timezone.utc)
    local_today = datetime.now(NAIROBI).date()
    weekday_hours = (8, 9, 10, 11, 13, 14, 15, 16)
    saturday_hours = (8, 9, 10, 11, 13, 14)
    created = 0

    for offset in range(0, days + 1):
        day = local_today + timedelta(days=offset)
        if day.weekday() == 6:
            continue
        hours = saturday_hours if day.weekday() == 5 else weekday_hours
        for hour in hours:
            start_local = datetime(day.year, day.month, day.day, hour, 0, tzinfo=NAIROBI)
            start = start_local.astimezone(timezone.utc)
            if start <= now + timedelta(minutes=30):
                continue
            end = start + timedelta(hours=1)
            clash = db.scalar(
                select(AvailabilitySlot.id).where(
                    AvailabilitySlot.starts_at >= start - timedelta(minutes=1),
                    AvailabilitySlot.starts_at <= start + timedelta(minutes=1),
                )
            )
            if clash:
                continue
            db.add(
                AvailabilitySlot(
                    starts_at=start,
                    ends_at=end,
                    capacity=2,
                    status="OPEN",
                    label=f"Bay {start_local.strftime('%H:%M')}",
                    service_category="General service",
                )
            )
            created += 1
    if created:
        db.flush()
    return created


def list_slots(
    db: Session,
    *,
    page: int = 1,
    page_size: int = 50,
    bookable_only: bool = False,
    from_dt: Optional[datetime] = None,
) -> Tuple[List[AvailabilitySlotOut], int]:
    now = datetime.now(timezone.utc)
    query = select(AvailabilitySlot)
    count_query = select(func.count(AvailabilitySlot.id))
    start_filter = from_dt or (now if bookable_only else None)
    if start_filter is not None:
        query = query.where(AvailabilitySlot.starts_at >= start_filter)
        count_query = count_query.where(AvailabilitySlot.starts_at >= start_filter)
    if bookable_only:
        query = query.where(AvailabilitySlot.status == "OPEN")
        count_query = count_query.where(AvailabilitySlot.status == "OPEN")
    total = db.scalar(count_query) or 0
    rows = db.scalars(
        query.order_by(AvailabilitySlot.starts_at.asc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    items = [_slot_out(db, row, now=now) for row in rows]
    if bookable_only:
        items = [item for item in items if item.is_bookable]
        total = len(items)
    return items, total


def create_slot(db: Session, payload: AvailabilitySlotCreate, *, actor: User) -> AvailabilitySlotOut:
    starts = _aware(payload.starts_at)
    ends = _aware(payload.ends_at)
    if ends <= starts:
        raise ValidationAppError("Slot end must be after start")
    if starts < datetime.now(timezone.utc) - timedelta(minutes=5):
        raise ValidationAppError("Cannot publish slots in the past")
    slot = AvailabilitySlot(
        starts_at=starts,
        ends_at=ends,
        capacity=payload.capacity,
        service_category=payload.service_category,
        status="OPEN",
        label=payload.label,
        notes=payload.notes,
        created_by_id=actor.id,
    )
    db.add(slot)
    db.flush()
    write_audit(
        db,
        action="queue.slot_created",
        actor_user_id=actor.id,
        entity_type="availability_slot",
        entity_id=str(slot.id),
        summary=f"Queue slot {starts.isoformat()} cap {payload.capacity}",
    )
    return _slot_out(db, slot)


def bulk_create_slots(
    db: Session, payload: AvailabilitySlotBulkCreate, *, actor: User
) -> List[AvailabilitySlotOut]:
    if payload.end_time <= payload.start_time:
        raise ValidationAppError("Day end time must be after start time")
    cursor = datetime.combine(payload.day, payload.start_time, tzinfo=timezone.utc)
    day_end = datetime.combine(payload.day, payload.end_time, tzinfo=timezone.utc)
    step = timedelta(minutes=payload.slot_minutes)
    created: List[AvailabilitySlotOut] = []
    while cursor + step <= day_end:
        created.append(
            create_slot(
                db,
                AvailabilitySlotCreate(
                    starts_at=cursor,
                    ends_at=cursor + step,
                    capacity=payload.capacity,
                    service_category=payload.service_category,
                    label=f"{payload.label_prefix or 'Bay queue'} {cursor.strftime('%H:%M')}",
                ),
                actor=actor,
            )
        )
        cursor += step
    if not created:
        raise ValidationAppError("No slots generated for that window")
    return created


def update_slot(
    db: Session, slot_id: int, payload: AvailabilitySlotUpdate, *, actor: User
) -> AvailabilitySlotOut:
    slot = db.get(AvailabilitySlot, slot_id)
    if not slot:
        raise NotFoundError("Queue slot not found")
    booked = _booked_count(db, slot.id)
    if payload.capacity is not None:
        if payload.capacity < booked:
            raise ValidationAppError(f"Capacity cannot be below current bookings ({booked})")
        slot.capacity = payload.capacity
    if payload.status is not None:
        slot.status = payload.status
    if payload.label is not None:
        slot.label = payload.label
    if payload.notes is not None:
        slot.notes = payload.notes
    if payload.service_category is not None:
        slot.service_category = payload.service_category
    write_audit(
        db,
        action="queue.slot_updated",
        actor_user_id=actor.id,
        entity_type="availability_slot",
        entity_id=str(slot.id),
        summary=f"Queue slot {slot.id} updated",
    )
    db.flush()
    return _slot_out(db, slot)


def _claim_slot(db: Session, slot_id: int) -> AvailabilitySlot:
    slot = db.scalar(
        select(AvailabilitySlot).where(AvailabilitySlot.id == slot_id).with_for_update()
    )
    if not slot:
        raise NotFoundError("Queue slot not found")
    if slot.status != "OPEN":
        raise ConflictError("This queue slot is closed")
    if _aware(slot.starts_at) <= datetime.now(timezone.utc):
        raise ConflictError("This queue slot has already started")
    booked = _booked_count(db, slot.id)
    if booked >= slot.capacity:
        raise ConflictError("This queue slot is full")
    return slot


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

    slot = None
    scheduled_start = payload.scheduled_start
    scheduled_end = payload.scheduled_end
    if payload.availability_slot_id:
        slot = _claim_slot(db, payload.availability_slot_id)
        scheduled_start = slot.starts_at
        scheduled_end = slot.ends_at

    row = Appointment(
        customer_id=payload.customer_id,
        vehicle_id=payload.vehicle_id,
        availability_slot_id=slot.id if slot else None,
        scheduled_start=scheduled_start,
        scheduled_end=scheduled_end,
        status=payload.status,
        service_category=payload.service_category or (slot.service_category if slot else None),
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
            .options(
                selectinload(Appointment.customer),
                selectinload(Appointment.vehicle),
                selectinload(Appointment.availability_slot),
            )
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
            availability_slot_id=payload.availability_slot_id,
            scheduled_start=datetime.now(timezone.utc),  # replaced by slot times
            service_category=payload.service_category,
            customer_notes=payload.customer_notes,
            status="REQUESTED",
        ),
        actor=actor,
    )


def _find_or_create_guest_customer(db: Session, payload: GuestAppointmentRequest) -> Customer:
    email = payload.email.strip().lower()
    phone = payload.phone.strip()
    existing = db.scalar(
        select(Customer).where(
            (Customer.email == email) | (Customer.phone == phone)
        ).order_by(Customer.id.asc())
    )
    names = payload.full_name.strip().split(None, 1)
    first = names[0]
    last = names[1] if len(names) > 1 else "Guest"
    if existing:
        if not existing.email:
            existing.email = email
        if phone and existing.phone != phone:
            existing.alternate_phone = existing.alternate_phone or phone
        if existing.first_name in {"", "Guest"}:
            existing.first_name = first
            existing.last_name = last
        return existing
    row = Customer(
        user_id=None,
        first_name=first,
        last_name=last,
        email=email,
        phone=phone,
        notes="Guest booking — updates via email/SMS",
        segment="guest",
    )
    db.add(row)
    db.flush()
    return row


def guest_book_appointment(db: Session, payload: GuestAppointmentRequest) -> AppointmentOut:
    """Public booking: no login. Progress updates go to contact email/phone."""
    customer = _find_or_create_guest_customer(db, payload)
    vehicle_id = None
    reg = (payload.vehicle_registration or "").strip().upper()
    if reg:
        vehicle = db.scalar(select(Vehicle).where(Vehicle.registration_number == reg))
        if vehicle:
            if payload.vehicle_make:
                vehicle.make = payload.vehicle_make
            if payload.vehicle_model:
                vehicle.model = payload.vehicle_model
        else:
            vehicle = Vehicle(
                customer_id=customer.id,
                registration_number=reg,
                make=payload.vehicle_make or "Unknown",
                model=payload.vehicle_model or "Unknown",
            )
            db.add(vehicle)
            db.flush()
        vehicle_id = vehicle.id

    slot = _claim_slot(db, payload.availability_slot_id)
    row = Appointment(
        customer_id=customer.id,
        vehicle_id=vehicle_id,
        availability_slot_id=slot.id,
        scheduled_start=slot.starts_at,
        scheduled_end=slot.ends_at,
        status="REQUESTED",
        service_category=payload.service_category or slot.service_category,
        customer_notes=payload.customer_notes,
        notes="Booked online without account — notify via email/SMS",
    )
    db.add(row)
    db.flush()
    write_audit(
        db,
        action="appointment.guest_booked",
        actor_user_id=None,
        entity_type="appointment",
        entity_id=str(row.id),
        summary=f"Guest booking for {customer.full_name} ({customer.email})",
    )
    out = _to_out(
        db.scalar(
            select(Appointment)
            .where(Appointment.id == row.id)
            .options(
                selectinload(Appointment.customer),
                selectinload(Appointment.vehicle),
                selectinload(Appointment.availability_slot),
            )
        )
    )
    try:
        from app.services.notifications import send_appointment_confirmation_email

        if customer.email:
            send_appointment_confirmation_email(
                to_email=customer.email,
                customer_name=customer.full_name,
                scheduled_start=slot.starts_at.isoformat(),
                slot_label=slot.label or "Bay slot",
                phone=customer.phone,
            )
    except Exception:  # noqa: BLE001 — booking must succeed even if mail fails
        pass
    return out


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
        .options(
            selectinload(Appointment.customer),
            selectinload(Appointment.vehicle),
            selectinload(Appointment.availability_slot),
        )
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
