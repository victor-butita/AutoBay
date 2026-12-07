from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.deps import require_permissions
from app.db.session import get_db
from app.models.user import User
from app.schemas.lifecycle import BulkActionOut, BulkIdsIn, Visibility
from app.schemas.vehicle import VehicleCreate, VehicleListOut, VehicleOut, VehicleUpdate
from app.services import vehicle_service

router = APIRouter(prefix="/vehicles", tags=["Vehicles"])


@router.get("", response_model=VehicleListOut)
def list_vehicles(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    search: Optional[str] = None,
    customer_id: Optional[int] = None,
    visibility: Visibility = Query("active"),
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("vehicles.read")),
) -> VehicleListOut:
    items, total = vehicle_service.list_vehicles(
        db,
        page=page,
        page_size=page_size,
        search=search,
        customer_id=customer_id,
        visibility=visibility,
    )
    return VehicleListOut(items=items, total=total, page=page, page_size=page_size)


@router.post("", response_model=VehicleOut, status_code=201)
def create_vehicle(
    payload: VehicleCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("vehicles.create")),
) -> VehicleOut:
    result = vehicle_service.create_vehicle(db, payload, actor_user_id=current_user.id)
    db.commit()
    return result


@router.post("/bulk-archive", response_model=BulkActionOut)
def bulk_archive_vehicles(
    payload: BulkIdsIn,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("vehicles.update")),
) -> BulkActionOut:
    result = vehicle_service.archive_vehicles(
        db, payload.ids, actor_user_id=current_user.id, active=False
    )
    db.commit()
    return result


@router.post("/bulk-unarchive", response_model=BulkActionOut)
def bulk_unarchive_vehicles(
    payload: BulkIdsIn,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("vehicles.update")),
) -> BulkActionOut:
    result = vehicle_service.archive_vehicles(
        db, payload.ids, actor_user_id=current_user.id, active=True
    )
    db.commit()
    return result


@router.post("/bulk-delete", response_model=BulkActionOut)
def bulk_delete_vehicles(
    payload: BulkIdsIn,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("vehicles.update")),
) -> BulkActionOut:
    result = vehicle_service.delete_vehicles(db, payload.ids, actor_user_id=current_user.id)
    db.commit()
    return result


@router.get("/{vehicle_id}", response_model=VehicleOut)
def get_vehicle(
    vehicle_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("vehicles.read")),
) -> VehicleOut:
    return vehicle_service.get_vehicle_out(db, vehicle_id)


@router.patch("/{vehicle_id}", response_model=VehicleOut)
def update_vehicle(
    vehicle_id: int,
    payload: VehicleUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("vehicles.update")),
) -> VehicleOut:
    result = vehicle_service.update_vehicle(
        db, vehicle_id, payload, actor_user_id=current_user.id
    )
    db.commit()
    return result


@router.delete("/{vehicle_id}", status_code=204)
def delete_vehicle(
    vehicle_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("vehicles.update")),
) -> None:
    vehicle_service.delete_vehicle(db, vehicle_id, actor_user_id=current_user.id)
    db.commit()
