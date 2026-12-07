from typing import Optional, Tuple

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.core.exceptions import ConflictError, NotFoundError
from app.models.customer import Customer
from app.models.vehicle import Vehicle
from app.schemas.customer import CustomerCreate, CustomerOut, CustomerUpdate
from app.services.audit import write_audit


def _to_out(customer: Customer) -> CustomerOut:
    return CustomerOut(
        id=customer.id,
        first_name=customer.first_name,
        last_name=customer.last_name,
        full_name=customer.full_name,
        phone=customer.phone,
        email=customer.email,
        alternate_phone=customer.alternate_phone,
        id_number=customer.id_number,
        address_line=customer.address_line,
        city=customer.city,
        notes=customer.notes,
        segment=customer.segment,
        is_active=customer.is_active,
        created_at=customer.created_at,
        updated_at=customer.updated_at,
        vehicle_count=len(customer.vehicles) if customer.vehicles is not None else 0,
    )


def list_customers(
    db: Session,
    *,
    page: int = 1,
    page_size: int = 20,
    search: Optional[str] = None,
    active_only: bool = False,
    visibility: str = "active",
) -> Tuple[list[CustomerOut], int]:
    from app.services.lifecycle import apply_is_active_visibility

    stmt = select(Customer).options(selectinload(Customer.vehicles))
    count_stmt = select(func.count(Customer.id))

    if search:
        term = f"%{search.strip()}%"
        filters = or_(
            Customer.first_name.ilike(term),
            Customer.last_name.ilike(term),
            Customer.phone.ilike(term),
            Customer.email.ilike(term),
        )
        stmt = stmt.where(filters)
        count_stmt = count_stmt.where(filters)

    # Back-compat: active_only=True forces active even if visibility=all
    vis = "active" if active_only else visibility
    stmt, count_stmt = apply_is_active_visibility(stmt, count_stmt, Customer.is_active, vis)  # type: ignore[arg-type]

    total = db.scalar(count_stmt) or 0
    rows = db.scalars(
        stmt.order_by(Customer.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return [_to_out(row) for row in rows], total


def get_customer(db: Session, customer_id: int) -> Customer:
    customer = db.scalar(
        select(Customer)
        .options(selectinload(Customer.vehicles))
        .where(Customer.id == customer_id)
    )
    if not customer:
        raise NotFoundError("Customer not found")
    return customer


def get_customer_out(db: Session, customer_id: int) -> CustomerOut:
    return _to_out(get_customer(db, customer_id))


def create_customer(
    db: Session,
    payload: CustomerCreate,
    *,
    actor_user_id: Optional[int] = None,
) -> CustomerOut:
    phone = payload.phone.strip()
    existing = db.scalar(select(Customer).where(Customer.phone == phone))
    if existing:
        raise ConflictError("A customer with this phone already exists")

    customer = Customer(
        first_name=payload.first_name.strip(),
        last_name=payload.last_name.strip(),
        phone=phone,
        email=payload.email.lower() if payload.email else None,
        alternate_phone=payload.alternate_phone,
        id_number=payload.id_number,
        address_line=payload.address_line,
        city=payload.city,
        notes=payload.notes,
        segment=payload.segment or "retail",
        is_active=True,
    )
    db.add(customer)
    db.flush()
    write_audit(
        db,
        action="customer.create",
        actor_user_id=actor_user_id,
        entity_type="customer",
        entity_id=str(customer.id),
        summary=f"Created customer {customer.full_name}",
    )
    db.refresh(customer)
    customer.vehicles = []
    return _to_out(customer)


def update_customer(
    db: Session,
    customer_id: int,
    payload: CustomerUpdate,
    *,
    actor_user_id: Optional[int] = None,
) -> CustomerOut:
    customer = get_customer(db, customer_id)
    data = payload.model_dump(exclude_unset=True)
    if "phone" in data and data["phone"]:
        phone = data["phone"].strip()
        clash = db.scalar(
            select(Customer).where(Customer.phone == phone, Customer.id != customer_id)
        )
        if clash:
            raise ConflictError("A customer with this phone already exists")
        data["phone"] = phone
    if "email" in data and data["email"]:
        data["email"] = data["email"].lower()

    for key, value in data.items():
        setattr(customer, key, value)

    write_audit(
        db,
        action="customer.update",
        actor_user_id=actor_user_id,
        entity_type="customer",
        entity_id=str(customer.id),
        summary=f"Updated customer {customer.full_name}",
    )
    db.flush()
    return _to_out(customer)


def get_customer_vehicles(db: Session, customer_id: int) -> list[Vehicle]:
    get_customer(db, customer_id)
    return list(
        db.scalars(
            select(Vehicle)
            .where(Vehicle.customer_id == customer_id)
            .order_by(Vehicle.created_at.desc())
        ).all()
    )


def archive_customers(db: Session, ids: list[int], *, actor_user_id: Optional[int] = None, active: bool = False):
    from app.services.lifecycle import bulk_set_active

    return bulk_set_active(
        db,
        model=Customer,
        ids=ids,
        active=active,
        actor_user_id=actor_user_id,
        entity_type="customer",
    )


def delete_customer(db: Session, customer_id: int, *, actor_user_id: Optional[int] = None) -> None:
    from app.models.work_order import WorkOrder
    from app.services.lifecycle import count_related

    customer = get_customer(db, customer_id)
    wo_count = count_related(db, WorkOrder, WorkOrder.customer_id, customer_id)
    if wo_count:
        raise ConflictError(f"Cannot delete customer with {wo_count} job card(s). Archive instead.")
    vehicle_ids = [v.id for v in customer.vehicles or []]
    for vid in vehicle_ids:
        db.delete(db.get(Vehicle, vid))
    write_audit(
        db,
        action="customer.delete",
        actor_user_id=actor_user_id,
        entity_type="customer",
        entity_id=str(customer_id),
        summary=f"Deleted customer {customer.full_name}",
    )
    db.delete(customer)
    db.flush()


def delete_customers(db: Session, ids: list[int], *, actor_user_id: Optional[int] = None):
    from app.services.lifecycle import bulk_delete

    def _one(session: Session, entity_id: int) -> None:
        delete_customer(session, entity_id, actor_user_id=None)

    return bulk_delete(
        db,
        ids=ids,
        actor_user_id=actor_user_id,
        entity_type="customer",
        delete_one=_one,
    )
