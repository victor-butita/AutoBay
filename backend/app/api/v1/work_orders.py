from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.deps import require_permissions
from app.db.session import get_db
from app.models.user import User
from app.schemas.lifecycle import BulkActionOut, BulkIdsIn, Visibility
from app.schemas.work_order import (
    ReceptionCreate,
    WorkshopBoardOut,
    WorkOrderListOut,
    WorkOrderNotesUpdate,
    WorkOrderOut,
    WorkOrderStatusUpdate,
)
from app.services import work_order_service

router = APIRouter(tags=["Work Orders"])


@router.post("/reception", response_model=WorkOrderOut, status_code=201)
def create_reception(
    payload: ReceptionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("work_orders.create")),
) -> WorkOrderOut:
    result = work_order_service.create_reception(db, payload, actor=current_user)
    db.commit()
    return result


@router.get("/work-orders", response_model=WorkOrderListOut)
def list_work_orders(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    search: Optional[str] = None,
    status: Optional[str] = None,
    visibility: Visibility = Query("active"),
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("work_orders.read")),
) -> WorkOrderListOut:
    items, total = work_order_service.list_work_orders(
        db,
        page=page,
        page_size=page_size,
        search=search,
        status=status,
        visibility=visibility,
    )
    return WorkOrderListOut(items=items, total=total, page=page, page_size=page_size)


@router.get("/work-orders/board", response_model=WorkshopBoardOut)
def workshop_board(
    advisor_id: Optional[int] = Query(None),
    date_from: Optional[str] = Query(None, description="YYYY-MM-DD received from"),
    date_to: Optional[str] = Query(None, description="YYYY-MM-DD received to"),
    unassigned_only: bool = Query(False),
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("work_orders.read")),
) -> WorkshopBoardOut:
    from datetime import datetime, time, timezone

    def parse_day(value: Optional[str], *, end: bool = False) -> Optional[datetime]:
        if not value:
            return None
        raw = value.strip()
        day = datetime.strptime(raw[:10], "%Y-%m-%d").date()
        if end:
            return datetime.combine(day, time(23, 59, 59, 999999), tzinfo=timezone.utc)
        return datetime.combine(day, time.min, tzinfo=timezone.utc)

    return WorkshopBoardOut(
        columns=work_order_service.workshop_board(
            db,
            advisor_id=advisor_id,
            date_from=parse_day(date_from),
            date_to=parse_day(date_to, end=True),
            unassigned_only=unassigned_only,
        )
    )


@router.post("/work-orders/bulk-archive", response_model=BulkActionOut)
def bulk_archive_work_orders(
    payload: BulkIdsIn,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("work_orders.update")),
) -> BulkActionOut:
    result = work_order_service.set_work_orders_archived(
        db, payload.ids, archived=True, actor=current_user
    )
    db.commit()
    return result


@router.post("/work-orders/bulk-unarchive", response_model=BulkActionOut)
def bulk_unarchive_work_orders(
    payload: BulkIdsIn,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("work_orders.update")),
) -> BulkActionOut:
    result = work_order_service.set_work_orders_archived(
        db, payload.ids, archived=False, actor=current_user
    )
    db.commit()
    return result


@router.post("/work-orders/bulk-delete", response_model=BulkActionOut)
def bulk_delete_work_orders(
    payload: BulkIdsIn,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("work_orders.update")),
) -> BulkActionOut:
    result = work_order_service.delete_work_orders(db, payload.ids, actor=current_user)
    db.commit()
    return result


@router.delete("/work-orders/{work_order_id}", status_code=204)
def delete_work_order(
    work_order_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("work_orders.update")),
) -> None:
    work_order_service.delete_work_order(db, work_order_id, actor=current_user)
    db.commit()


@router.get("/work-orders/{work_order_id}", response_model=WorkOrderOut)
def get_work_order(
    work_order_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("work_orders.read")),
) -> WorkOrderOut:
    return work_order_service._to_out(
        work_order_service.get_work_order(db, work_order_id),
        include_history=True,
    )


@router.patch("/work-orders/{work_order_id}/status", response_model=WorkOrderOut)
def update_work_order_status(
    work_order_id: int,
    payload: WorkOrderStatusUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("work_orders.update")),
) -> WorkOrderOut:
    result = work_order_service.update_status(
        db, work_order_id, payload, actor=current_user
    )
    db.commit()
    return result


@router.patch("/work-orders/{work_order_id}", response_model=WorkOrderOut)
def update_work_order_notes(
    work_order_id: int,
    payload: WorkOrderNotesUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("work_orders.update")),
) -> WorkOrderOut:
    result = work_order_service.update_notes(
        db, work_order_id, payload, actor=current_user
    )
    db.commit()
    return result
