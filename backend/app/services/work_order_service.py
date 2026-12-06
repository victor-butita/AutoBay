from typing import Dict, List, Optional, Tuple

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.core.exceptions import ConflictError, NotFoundError
from app.models.customer import Customer
from app.models.user import User
from app.models.vehicle import Vehicle
from app.models.work_order import WorkOrder, WorkOrderStatusHistory
from app.schemas.work_order import (
    ReceptionCreate,
    StatusHistoryOut,
    WorkOrderNotesUpdate,
    WorkOrderOut,
    WorkOrderStatusUpdate,
)
from app.services.audit import write_audit

VALID_STATUSES = [
    "RECEIVED",
    "INSPECTION_PENDING",
    "DIAGNOSIS_IN_PROGRESS",
    "AWAITING_CUSTOMER_APPROVAL",
    "APPROVED",
    "AWAITING_PARTS",
    "IN_PROGRESS",
    "QUALITY_CHECK",
    "COMPLETED",
    "READY_FOR_COLLECTION",
    "COLLECTED",
    "ON_HOLD",
    "CANCELLED",
    "REJECTED",
]

ALLOWED_TRANSITIONS = {
    "RECEIVED": {"INSPECTION_PENDING", "CANCELLED", "ON_HOLD"},
    "INSPECTION_PENDING": {"DIAGNOSIS_IN_PROGRESS", "ON_HOLD", "CANCELLED"},
    "DIAGNOSIS_IN_PROGRESS": {
        "AWAITING_CUSTOMER_APPROVAL",
        "APPROVED",
        "ON_HOLD",
        "CANCELLED",
    },
    "AWAITING_CUSTOMER_APPROVAL": {"APPROVED", "REJECTED", "ON_HOLD", "CANCELLED"},
    "APPROVED": {"AWAITING_PARTS", "IN_PROGRESS", "ON_HOLD", "CANCELLED"},
    "AWAITING_PARTS": {"IN_PROGRESS", "ON_HOLD", "CANCELLED"},
    "IN_PROGRESS": {
        "QUALITY_CHECK",
        "AWAITING_CUSTOMER_APPROVAL",
        "AWAITING_PARTS",
        "ON_HOLD",
        "CANCELLED",
    },
    "QUALITY_CHECK": {"COMPLETED", "IN_PROGRESS", "ON_HOLD"},
    "COMPLETED": {"READY_FOR_COLLECTION", "IN_PROGRESS"},
    "READY_FOR_COLLECTION": {"COLLECTED", "ON_HOLD"},
    "COLLECTED": set(),
    "ON_HOLD": {
        "INSPECTION_PENDING",
        "DIAGNOSIS_IN_PROGRESS",
        "AWAITING_CUSTOMER_APPROVAL",
        "APPROVED",
        "AWAITING_PARTS",
        "IN_PROGRESS",
        "QUALITY_CHECK",
        "CANCELLED",
    },
    "CANCELLED": set(),
    "REJECTED": {"AWAITING_CUSTOMER_APPROVAL", "CANCELLED"},
}

BOARD_COLUMNS = [
    "RECEIVED",
    "INSPECTION_PENDING",
    "DIAGNOSIS_IN_PROGRESS",
    "AWAITING_CUSTOMER_APPROVAL",
    "APPROVED",
    "AWAITING_PARTS",
    "IN_PROGRESS",
    "QUALITY_CHECK",
    "READY_FOR_COLLECTION",
]


def _next_job_card_number(db: Session) -> str:
    from datetime import datetime, timezone

    current_year = datetime.now(timezone.utc).year
    prefix = f"JC-{current_year}-"
    latest = db.scalar(
        select(WorkOrder.job_card_number)
        .where(WorkOrder.job_card_number.like(f"{prefix}%"))
        .order_by(WorkOrder.id.desc())
        .limit(1)
    )
    seq = 1
    if latest:
        try:
            seq = int(latest.split("-")[-1]) + 1
        except ValueError:
            seq = 1
    return f"{prefix}{seq:05d}"


def _to_out(order: WorkOrder, *, include_history: bool = False) -> WorkOrderOut:
    history: list[StatusHistoryOut] = []
    if include_history:
        history = [
            StatusHistoryOut(
                id=item.id,
                from_status=item.from_status,
                to_status=item.to_status,
                reason=item.reason,
                created_at=item.created_at,
            )
            for item in order.status_history
        ]
    vehicle_label = None
    if order.vehicle:
        vehicle_label = f"{order.vehicle.make} {order.vehicle.model}".strip()
    return WorkOrderOut(
        id=order.id,
        job_card_number=order.job_card_number,
        customer_id=order.customer_id,
        vehicle_id=order.vehicle_id,
        advisor_id=order.advisor_id,
        status=order.status,
        priority=order.priority,
        service_category=order.service_category,
        reported_issue=order.reported_issue,
        customer_description=order.customer_description,
        customer_instructions=order.customer_instructions,
        odometer_in=order.odometer_in,
        fuel_level=order.fuel_level,
        exterior_condition=order.exterior_condition,
        damage_notes=order.damage_notes,
        belongings=order.belongings,
        received_at=order.received_at,
        inspection_summary=order.inspection_summary,
        diagnosis_notes=order.diagnosis_notes,
        internal_notes=order.internal_notes,
        created_at=order.created_at,
        updated_at=order.updated_at,
        customer_name=order.customer.full_name if order.customer else None,
        customer_phone=order.customer.phone if order.customer else None,
        vehicle_registration=order.vehicle.registration_number if order.vehicle else None,
        vehicle_label=vehicle_label,
        advisor_name=order.advisor.full_name if order.advisor else None,
        status_history=history,
    )


def _load_query():
    return select(WorkOrder).options(
        selectinload(WorkOrder.customer),
        selectinload(WorkOrder.vehicle),
        selectinload(WorkOrder.advisor),
        selectinload(WorkOrder.status_history),
    )


def get_work_order(db: Session, work_order_id: int) -> WorkOrder:
    order = db.scalar(_load_query().where(WorkOrder.id == work_order_id))
    if not order:
        raise NotFoundError("Work order not found")
    return order


def list_work_orders(
    db: Session,
    *,
    page: int = 1,
    page_size: int = 20,
    search: Optional[str] = None,
    status: Optional[str] = None,
    customer_id: Optional[int] = None,
) -> Tuple[list[WorkOrderOut], int]:
    stmt = _load_query()
    count_stmt = select(func.count(WorkOrder.id))

    if customer_id:
        stmt = stmt.where(WorkOrder.customer_id == customer_id)
        count_stmt = count_stmt.where(WorkOrder.customer_id == customer_id)

    if status:
        stmt = stmt.where(WorkOrder.status == status.upper())
        count_stmt = count_stmt.where(WorkOrder.status == status.upper())

    if search:
        term = f"%{search.strip()}%"
        stmt = stmt.join(Customer).join(Vehicle).where(
            or_(
                WorkOrder.job_card_number.ilike(term),
                WorkOrder.reported_issue.ilike(term),
                Customer.first_name.ilike(term),
                Customer.last_name.ilike(term),
                Customer.phone.ilike(term),
                Vehicle.registration_number.ilike(term),
            )
        )
        count_stmt = (
            select(func.count(WorkOrder.id))
            .select_from(WorkOrder)
            .join(Customer)
            .join(Vehicle)
            .where(
                or_(
                    WorkOrder.job_card_number.ilike(term),
                    WorkOrder.reported_issue.ilike(term),
                    Customer.first_name.ilike(term),
                    Customer.last_name.ilike(term),
                    Customer.phone.ilike(term),
                    Vehicle.registration_number.ilike(term),
                )
            )
        )
        if status:
            count_stmt = count_stmt.where(WorkOrder.status == status.upper())

    total = db.scalar(count_stmt) or 0
    rows = db.scalars(
        stmt.order_by(WorkOrder.received_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return [_to_out(row) for row in rows], total


def create_reception(
    db: Session,
    payload: ReceptionCreate,
    *,
    actor: User,
) -> WorkOrderOut:
    customer = db.get(Customer, payload.customer_id)
    if not customer or not customer.is_active:
        raise NotFoundError("Customer not found or inactive")
    vehicle = db.get(Vehicle, payload.vehicle_id)
    if not vehicle or not vehicle.is_active:
        raise NotFoundError("Vehicle not found or inactive")
    if vehicle.customer_id != customer.id:
        raise ConflictError("Vehicle does not belong to the selected customer")

    advisor_id = payload.advisor_id or (actor.id if actor.is_staff else None)
    if payload.odometer_in is not None:
        vehicle.current_mileage = payload.odometer_in

    order = WorkOrder(
        job_card_number=_next_job_card_number(db),
        customer_id=customer.id,
        vehicle_id=vehicle.id,
        advisor_id=advisor_id,
        status="RECEIVED",
        priority=payload.priority.upper(),
        service_category=payload.service_category,
        reported_issue=payload.reported_issue.strip(),
        customer_description=payload.customer_description,
        customer_instructions=payload.customer_instructions,
        odometer_in=payload.odometer_in,
        fuel_level=payload.fuel_level,
        exterior_condition=payload.exterior_condition,
        damage_notes=payload.damage_notes,
        belongings=payload.belongings,
        internal_notes=payload.internal_notes,
    )
    db.add(order)
    db.flush()
    db.add(
        WorkOrderStatusHistory(
            work_order_id=order.id,
            from_status=None,
            to_status="RECEIVED",
            changed_by_id=actor.id,
            reason="Vehicle reception created",
        )
    )
    # Move immediately into inspection queue as operational default.
    order.status = "INSPECTION_PENDING"
    db.add(
        WorkOrderStatusHistory(
            work_order_id=order.id,
            from_status="RECEIVED",
            to_status="INSPECTION_PENDING",
            changed_by_id=actor.id,
            reason="Queued for inspection",
        )
    )
    write_audit(
        db,
        action="work_order.reception",
        actor_user_id=actor.id,
        entity_type="work_order",
        entity_id=str(order.id),
        summary=f"Opened job card {order.job_card_number}",
    )
    db.flush()
    return _to_out(get_work_order(db, order.id), include_history=True)


def update_status(
    db: Session,
    work_order_id: int,
    payload: WorkOrderStatusUpdate,
    *,
    actor: User,
) -> WorkOrderOut:
    order = get_work_order(db, work_order_id)
    new_status = payload.status.upper()
    if new_status not in VALID_STATUSES:
        raise ConflictError(f"Unknown status: {new_status}")
    allowed = ALLOWED_TRANSITIONS.get(order.status, set())
    if new_status not in allowed:
        raise ConflictError(f"Cannot move from {order.status} to {new_status}")

    previous = order.status
    order.status = new_status
    db.add(
        WorkOrderStatusHistory(
            work_order_id=order.id,
            from_status=previous,
            to_status=new_status,
            changed_by_id=actor.id,
            reason=payload.reason,
        )
    )
    write_audit(
        db,
        action="work_order.status",
        actor_user_id=actor.id,
        entity_type="work_order",
        entity_id=str(order.id),
        summary=f"{order.job_card_number}: {previous} → {new_status}",
    )
    db.flush()
    return _to_out(get_work_order(db, order.id), include_history=True)


def update_notes(
    db: Session,
    work_order_id: int,
    payload: WorkOrderNotesUpdate,
    *,
    actor: User,
) -> WorkOrderOut:
    order = get_work_order(db, work_order_id)
    data = payload.model_dump(exclude_unset=True)
    if "priority" in data and data["priority"]:
        data["priority"] = data["priority"].upper()
    for key, value in data.items():
        setattr(order, key, value)
    write_audit(
        db,
        action="work_order.update",
        actor_user_id=actor.id,
        entity_type="work_order",
        entity_id=str(order.id),
        summary=f"Updated job card {order.job_card_number}",
    )
    db.flush()
    return _to_out(get_work_order(db, order.id), include_history=True)


def workshop_board(db: Session) -> Dict[str, List[WorkOrderOut]]:
    rows = db.scalars(
        _load_query()
        .where(WorkOrder.status.in_(BOARD_COLUMNS))
        .order_by(WorkOrder.priority.desc(), WorkOrder.received_at.asc())
    ).all()
    columns: Dict[str, List[WorkOrderOut]] = {status: [] for status in BOARD_COLUMNS}
    for row in rows:
        if row.status in columns:
            columns[row.status].append(_to_out(row))
    return columns
