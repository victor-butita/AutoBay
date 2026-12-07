from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.deps import require_permissions
from app.db.session import get_db
from app.models.user import User
from app.schemas.inventory import (
    GoodsReceiptCreate,
    GoodsReceiptOut,
    PartCreate,
    PartListOut,
    PartOut,
    PartUpdate,
    PurchaseOrderCreate,
    PurchaseOrderListOut,
    PurchaseOrderOut,
    ReservationCreate,
    ReservationIssueIn,
    ReservationListOut,
    ReservationOut,
    StockAdjustIn,
    StockMovementOut,
    SupplierCreate,
    SupplierListOut,
    SupplierOut,
    SupplierUpdate,
)
from app.schemas.lifecycle import BulkActionOut, BulkIdsIn, Visibility
from app.services import inventory_service

router = APIRouter(tags=["Inventory"])


@router.get("/suppliers", response_model=SupplierListOut)
def list_suppliers(
    search: Optional[str] = None,
    visibility: Visibility = Query("active"),
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("inventory.read")),
) -> SupplierListOut:
    return inventory_service.list_suppliers(db, search=search, visibility=visibility)


@router.post("/suppliers", response_model=SupplierOut, status_code=201)
def create_supplier(
    payload: SupplierCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("inventory.manage")),
) -> SupplierOut:
    result = inventory_service.create_supplier(db, payload, actor=current_user)
    db.commit()
    return result


@router.post("/suppliers/bulk-archive", response_model=BulkActionOut)
def bulk_archive_suppliers(
    payload: BulkIdsIn,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("inventory.manage")),
) -> BulkActionOut:
    result = inventory_service.archive_suppliers(db, payload.ids, actor=current_user, active=False)
    db.commit()
    return result


@router.post("/suppliers/bulk-unarchive", response_model=BulkActionOut)
def bulk_unarchive_suppliers(
    payload: BulkIdsIn,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("inventory.manage")),
) -> BulkActionOut:
    result = inventory_service.archive_suppliers(db, payload.ids, actor=current_user, active=True)
    db.commit()
    return result


@router.post("/suppliers/bulk-delete", response_model=BulkActionOut)
def bulk_delete_suppliers(
    payload: BulkIdsIn,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("inventory.manage")),
) -> BulkActionOut:
    result = inventory_service.delete_suppliers(db, payload.ids, actor=current_user)
    db.commit()
    return result


@router.patch("/suppliers/{supplier_id}", response_model=SupplierOut)
def update_supplier(
    supplier_id: int,
    payload: SupplierUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("inventory.manage")),
) -> SupplierOut:
    result = inventory_service.update_supplier(db, supplier_id, payload, actor=current_user)
    db.commit()
    return result


@router.delete("/suppliers/{supplier_id}", status_code=204)
def delete_supplier(
    supplier_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("inventory.manage")),
) -> None:
    inventory_service.delete_supplier(db, supplier_id, actor=current_user)
    db.commit()


@router.get("/parts", response_model=PartListOut)
def list_parts(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
    search: Optional[str] = None,
    low_stock_only: bool = False,
    visibility: Visibility = Query("active"),
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("inventory.read")),
) -> PartListOut:
    return inventory_service.list_parts(
        db,
        page=page,
        page_size=page_size,
        search=search,
        low_stock_only=low_stock_only,
        visibility=visibility,
    )


@router.post("/parts", response_model=PartOut, status_code=201)
def create_part(
    payload: PartCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("inventory.manage")),
) -> PartOut:
    result = inventory_service.create_part(db, payload, actor=current_user)
    db.commit()
    return result


@router.post("/parts/bulk-archive", response_model=BulkActionOut)
def bulk_archive_parts(
    payload: BulkIdsIn,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("inventory.manage")),
) -> BulkActionOut:
    result = inventory_service.archive_parts(db, payload.ids, actor=current_user, active=False)
    db.commit()
    return result


@router.post("/parts/bulk-unarchive", response_model=BulkActionOut)
def bulk_unarchive_parts(
    payload: BulkIdsIn,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("inventory.manage")),
) -> BulkActionOut:
    result = inventory_service.archive_parts(db, payload.ids, actor=current_user, active=True)
    db.commit()
    return result


@router.post("/parts/bulk-delete", response_model=BulkActionOut)
def bulk_delete_parts(
    payload: BulkIdsIn,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("inventory.manage")),
) -> BulkActionOut:
    result = inventory_service.delete_parts(db, payload.ids, actor=current_user)
    db.commit()
    return result


@router.patch("/parts/{part_id}", response_model=PartOut)
def update_part(
    part_id: int,
    payload: PartUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("inventory.manage")),
) -> PartOut:
    result = inventory_service.update_part(db, part_id, payload, actor=current_user)
    db.commit()
    return result


@router.delete("/parts/{part_id}", status_code=204)
def delete_part(
    part_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("inventory.manage")),
) -> None:
    inventory_service.delete_part(db, part_id, actor=current_user)
    db.commit()


@router.post("/parts/{part_id}/adjust", response_model=PartOut)
def adjust_part_stock(
    part_id: int,
    payload: StockAdjustIn,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("inventory.manage")),
) -> PartOut:
    result = inventory_service.adjust_stock(db, part_id, payload, actor=current_user)
    db.commit()
    return result


@router.get("/stock-movements", response_model=List[StockMovementOut])
def list_stock_movements(
    part_id: Optional[int] = None,
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("inventory.read")),
) -> List[StockMovementOut]:
    return inventory_service.list_movements(db, part_id=part_id, limit=limit)


@router.get("/work-orders/{work_order_id}/parts", response_model=ReservationListOut)
def list_job_parts(
    work_order_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("inventory.read")),
) -> ReservationListOut:
    return inventory_service.list_reservations_for_job(db, work_order_id)


@router.post("/work-orders/{work_order_id}/parts/reserve", response_model=ReservationOut, status_code=201)
def reserve_job_part(
    work_order_id: int,
    payload: ReservationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("inventory.issue")),
) -> ReservationOut:
    result = inventory_service.reserve_part(db, work_order_id, payload, actor=current_user)
    db.commit()
    return result


@router.post("/part-reservations/{reservation_id}/issue", response_model=ReservationOut)
def issue_job_part(
    reservation_id: int,
    payload: ReservationIssueIn,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("inventory.issue")),
) -> ReservationOut:
    result = inventory_service.issue_reservation(db, reservation_id, payload, actor=current_user)
    db.commit()
    return result


@router.post("/part-reservations/{reservation_id}/release", response_model=ReservationOut)
def release_job_part(
    reservation_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("inventory.issue")),
) -> ReservationOut:
    result = inventory_service.release_reservation(db, reservation_id, actor=current_user)
    db.commit()
    return result


@router.get("/purchase-orders", response_model=PurchaseOrderListOut)
def list_purchase_orders(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
    status: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("procurement.read")),
) -> PurchaseOrderListOut:
    return inventory_service.list_purchase_orders(db, page=page, page_size=page_size, status=status)


@router.post("/purchase-orders", response_model=PurchaseOrderOut, status_code=201)
def create_purchase_order(
    payload: PurchaseOrderCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("procurement.manage")),
) -> PurchaseOrderOut:
    result = inventory_service.create_purchase_order(db, payload, actor=current_user)
    db.commit()
    return result


@router.get("/purchase-orders/{po_id}", response_model=PurchaseOrderOut)
def get_purchase_order(
    po_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("procurement.read")),
) -> PurchaseOrderOut:
    return inventory_service._po_out(inventory_service.get_purchase_order(db, po_id))


@router.post("/purchase-orders/{po_id}/cancel", response_model=PurchaseOrderOut)
def cancel_purchase_order(
    po_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("procurement.manage")),
) -> PurchaseOrderOut:
    result = inventory_service.cancel_purchase_order(db, po_id, actor=current_user)
    db.commit()
    return result


@router.post("/purchase-orders/{po_id}/email", response_model=PurchaseOrderOut)
def email_purchase_order(
    po_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("procurement.manage")),
) -> PurchaseOrderOut:
    result = inventory_service.email_purchase_order(db, po_id, actor=current_user)
    db.commit()
    return result


@router.post("/purchase-orders/{po_id}/receive", response_model=GoodsReceiptOut, status_code=201)
def receive_purchase_order(
    po_id: int,
    payload: GoodsReceiptCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("procurement.manage")),
) -> GoodsReceiptOut:
    result = inventory_service.receive_goods(db, po_id, payload, actor=current_user)
    db.commit()
    return result
