from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.deps import require_permissions
from app.db.session import get_db
from app.models.user import User
from app.schemas.quotation import (
    QuotationCreate,
    QuotationDecisionIn,
    QuotationListOut,
    QuotationOut,
    QuotationUpdate,
)
from app.services import quotation_service

router = APIRouter(tags=["Quotations"])


@router.post("/work-orders/{work_order_id}/quotations", response_model=QuotationOut, status_code=201)
def create_quotation(
    work_order_id: int,
    payload: QuotationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("quotations.create")),
) -> QuotationOut:
    result = quotation_service.create_quotation(db, work_order_id, payload, actor=current_user)
    db.commit()
    return result


@router.get("/work-orders/{work_order_id}/quotations", response_model=QuotationListOut)
def list_quotations(
    work_order_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("quotations.read")),
) -> QuotationListOut:
    return QuotationListOut(items=quotation_service.list_for_work_order(db, work_order_id))


@router.get("/quotations/{quotation_id}", response_model=QuotationOut)
def get_quotation(
    quotation_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("quotations.read")),
) -> QuotationOut:
    return quotation_service.get_quotation(db, quotation_id)


@router.patch("/quotations/{quotation_id}", response_model=QuotationOut)
def update_quotation(
    quotation_id: int,
    payload: QuotationUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("quotations.create")),
) -> QuotationOut:
    result = quotation_service.update_quotation(db, quotation_id, payload, actor=current_user)
    db.commit()
    return result


@router.post("/quotations/{quotation_id}/send", response_model=QuotationOut)
def send_quotation(
    quotation_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("quotations.send")),
) -> QuotationOut:
    result = quotation_service.send_quotation(db, quotation_id, actor=current_user)
    db.commit()
    return result


@router.post("/quotations/{quotation_id}/decide", response_model=QuotationOut)
def staff_decide_quotation(
    quotation_id: int,
    payload: QuotationDecisionIn,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("quotations.approve")),
) -> QuotationOut:
    result = quotation_service.decide_quotation(
        db,
        quotation_id,
        payload,
        actor=current_user,
        channel="STAFF_ASSISTED",
    )
    db.commit()
    return result
