from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.deps import require_permissions
from app.db.session import get_db
from app.models.user import User
from app.schemas.customer import CustomerCreate, CustomerListOut, CustomerOut, CustomerUpdate
from app.schemas.lifecycle import BulkActionOut, BulkIdsIn, Visibility
from app.schemas.vehicle import VehicleOut
from app.services import customer_service

router = APIRouter(prefix="/customers", tags=["Customers"])


@router.get("", response_model=CustomerListOut)
def list_customers(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    search: Optional[str] = None,
    active_only: bool = False,
    visibility: Visibility = Query("active"),
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("customers.read")),
) -> CustomerListOut:
    items, total = customer_service.list_customers(
        db,
        page=page,
        page_size=page_size,
        search=search,
        active_only=active_only,
        visibility=visibility,
    )
    return CustomerListOut(items=items, total=total, page=page, page_size=page_size)


@router.post("", response_model=CustomerOut, status_code=201)
def create_customer(
    payload: CustomerCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("customers.create")),
) -> CustomerOut:
    result = customer_service.create_customer(db, payload, actor_user_id=current_user.id)
    db.commit()
    return result


@router.post("/bulk-archive", response_model=BulkActionOut)
def bulk_archive_customers(
    payload: BulkIdsIn,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("customers.update")),
) -> BulkActionOut:
    result = customer_service.archive_customers(
        db, payload.ids, actor_user_id=current_user.id, active=False
    )
    db.commit()
    return result


@router.post("/bulk-unarchive", response_model=BulkActionOut)
def bulk_unarchive_customers(
    payload: BulkIdsIn,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("customers.update")),
) -> BulkActionOut:
    result = customer_service.archive_customers(
        db, payload.ids, actor_user_id=current_user.id, active=True
    )
    db.commit()
    return result


@router.post("/bulk-delete", response_model=BulkActionOut)
def bulk_delete_customers(
    payload: BulkIdsIn,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("customers.update")),
) -> BulkActionOut:
    result = customer_service.delete_customers(db, payload.ids, actor_user_id=current_user.id)
    db.commit()
    return result


@router.get("/{customer_id}", response_model=CustomerOut)
def get_customer(
    customer_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("customers.read")),
) -> CustomerOut:
    return customer_service.get_customer_out(db, customer_id)


@router.patch("/{customer_id}", response_model=CustomerOut)
def update_customer(
    customer_id: int,
    payload: CustomerUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("customers.update")),
) -> CustomerOut:
    result = customer_service.update_customer(
        db, customer_id, payload, actor_user_id=current_user.id
    )
    db.commit()
    return result


@router.delete("/{customer_id}", status_code=204)
def delete_customer(
    customer_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("customers.update")),
) -> None:
    customer_service.delete_customer(db, customer_id, actor_user_id=current_user.id)
    db.commit()


@router.get("/{customer_id}/vehicles", response_model=list[VehicleOut])
def list_customer_vehicles(
    customer_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("vehicles.read")),
) -> list[VehicleOut]:
    from app.services.vehicle_service import _to_out

    vehicles = customer_service.get_customer_vehicles(db, customer_id)
    return [_to_out(v) for v in vehicles]
