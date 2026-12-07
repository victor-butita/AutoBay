import re
from typing import Optional, Tuple

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.core.exceptions import ConflictError, NotFoundError
from app.models.customer import Customer
from app.models.vehicle import Vehicle
from app.schemas.vehicle import VehicleCreate, VehicleOut, VehicleUpdate
from app.services.audit import write_audit


def normalize_plate(value: str) -> str:
    return re.sub(r"[^A-Z0-9]", "", value.upper())


def _to_out(vehicle: Vehicle) -> VehicleOut:
    return VehicleOut(
        id=vehicle.id,
        customer_id=vehicle.customer_id,
        registration_number=vehicle.registration_number,
        make=vehicle.make,
        model=vehicle.model,
        year=vehicle.year,
        colour=vehicle.colour,
        vin=vehicle.vin,
        engine_number=vehicle.engine_number,
        fuel_type=vehicle.fuel_type,
        transmission=vehicle.transmission,
        current_mileage=vehicle.current_mileage,
        insurance_expiry=vehicle.insurance_expiry,
        notes=vehicle.notes,
        is_active=vehicle.is_active,
        created_at=vehicle.created_at,
        updated_at=vehicle.updated_at,
        customer_name=vehicle.customer.full_name if vehicle.customer else None,
    )


def list_vehicles(
    db: Session,
    *,
    page: int = 1,
    page_size: int = 20,
    search: Optional[str] = None,
    customer_id: Optional[int] = None,
    visibility: str = "active",
) -> Tuple[list[VehicleOut], int]:
    from app.services.lifecycle import apply_is_active_visibility

    stmt = select(Vehicle).options(selectinload(Vehicle.customer))
    count_stmt = select(func.count(Vehicle.id))

    if customer_id:
        stmt = stmt.where(Vehicle.customer_id == customer_id)
        count_stmt = count_stmt.where(Vehicle.customer_id == customer_id)

    stmt, count_stmt = apply_is_active_visibility(stmt, count_stmt, Vehicle.is_active, visibility)  # type: ignore[arg-type]

    if search:
        term = f"%{search.strip()}%"
        filters = or_(
            Vehicle.registration_number.ilike(term),
            Vehicle.make.ilike(term),
            Vehicle.model.ilike(term),
            Vehicle.vin.ilike(term),
        )
        stmt = stmt.where(filters)
        count_stmt = count_stmt.where(filters)

    total = db.scalar(count_stmt) or 0
    rows = db.scalars(
        stmt.order_by(Vehicle.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return [_to_out(row) for row in rows], total


def get_vehicle(db: Session, vehicle_id: int) -> Vehicle:
    vehicle = db.scalar(
        select(Vehicle)
        .options(selectinload(Vehicle.customer))
        .where(Vehicle.id == vehicle_id)
    )
    if not vehicle:
        raise NotFoundError("Vehicle not found")
    return vehicle


def get_vehicle_out(db: Session, vehicle_id: int) -> VehicleOut:
    return _to_out(get_vehicle(db, vehicle_id))


def create_vehicle(
    db: Session,
    payload: VehicleCreate,
    *,
    actor_user_id: Optional[int] = None,
) -> VehicleOut:
    customer = db.get(Customer, payload.customer_id)
    if not customer or not customer.is_active:
        raise NotFoundError("Customer not found or inactive")

    plate = normalize_plate(payload.registration_number)
    if db.scalar(select(Vehicle).where(Vehicle.registration_number == plate)):
        raise ConflictError("A vehicle with this registration number already exists")

    vehicle = Vehicle(
        customer_id=payload.customer_id,
        registration_number=plate,
        make=payload.make.strip(),
        model=payload.model.strip(),
        year=payload.year,
        colour=payload.colour,
        vin=payload.vin.strip().upper() if payload.vin else None,
        engine_number=payload.engine_number,
        fuel_type=payload.fuel_type,
        transmission=payload.transmission,
        current_mileage=payload.current_mileage,
        insurance_expiry=payload.insurance_expiry,
        notes=payload.notes,
        is_active=True,
    )
    db.add(vehicle)
    db.flush()
    write_audit(
        db,
        action="vehicle.create",
        actor_user_id=actor_user_id,
        entity_type="vehicle",
        entity_id=str(vehicle.id),
        summary=f"Registered vehicle {plate}",
    )
    db.refresh(vehicle)
    vehicle.customer = customer
    return _to_out(vehicle)


def update_vehicle(
    db: Session,
    vehicle_id: int,
    payload: VehicleUpdate,
    *,
    actor_user_id: Optional[int] = None,
) -> VehicleOut:
    vehicle = get_vehicle(db, vehicle_id)
    data = payload.model_dump(exclude_unset=True)

    if "customer_id" in data and data["customer_id"] is not None:
        customer = db.get(Customer, data["customer_id"])
        if not customer:
            raise NotFoundError("Customer not found")

    if "registration_number" in data and data["registration_number"]:
        plate = normalize_plate(data["registration_number"])
        clash = db.scalar(
            select(Vehicle).where(
                Vehicle.registration_number == plate,
                Vehicle.id != vehicle_id,
            )
        )
        if clash:
            raise ConflictError("A vehicle with this registration number already exists")
        data["registration_number"] = plate

    if "vin" in data and data["vin"]:
        data["vin"] = data["vin"].strip().upper()

    for key, value in data.items():
        setattr(vehicle, key, value)

    write_audit(
        db,
        action="vehicle.update",
        actor_user_id=actor_user_id,
        entity_type="vehicle",
        entity_id=str(vehicle.id),
        summary=f"Updated vehicle {vehicle.registration_number}",
    )
    db.flush()
    return _to_out(vehicle)


def archive_vehicles(db: Session, ids: list[int], *, actor_user_id: Optional[int] = None, active: bool = False):
    from app.services.lifecycle import bulk_set_active

    return bulk_set_active(
        db, model=Vehicle, ids=ids, active=active, actor_user_id=actor_user_id, entity_type="vehicle"
    )


def delete_vehicle(db: Session, vehicle_id: int, *, actor_user_id: Optional[int] = None) -> None:
    from app.models.work_order import WorkOrder
    from app.services.lifecycle import count_related

    vehicle = get_vehicle(db, vehicle_id)
    wo_count = count_related(db, WorkOrder, WorkOrder.vehicle_id, vehicle_id)
    if wo_count:
        raise ConflictError(f"Cannot delete vehicle with {wo_count} job card(s). Archive instead.")
    write_audit(
        db,
        action="vehicle.delete",
        actor_user_id=actor_user_id,
        entity_type="vehicle",
        entity_id=str(vehicle_id),
        summary=f"Deleted vehicle {vehicle.registration_number}",
    )
    db.delete(vehicle)
    db.flush()


def delete_vehicles(db: Session, ids: list[int], *, actor_user_id: Optional[int] = None):
    from app.services.lifecycle import bulk_delete

    def _one(session: Session, entity_id: int) -> None:
        delete_vehicle(session, entity_id, actor_user_id=None)

    return bulk_delete(db, ids=ids, actor_user_id=actor_user_id, entity_type="vehicle", delete_one=_one)
