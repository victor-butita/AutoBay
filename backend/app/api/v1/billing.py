from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, require_permissions
from app.db.session import get_db
from app.models.user import User
from app.schemas.billing import (
    CashPaymentIn,
    CashPaymentOut,
    InvoiceCreate,
    InvoiceListOut,
    InvoiceOut,
    MpesaSimulateIn,
    MpesaStkIn,
    PaymentOut,
    PosLookupOut,
    RevenueReportOut,
)
from app.services import billing_service

router = APIRouter(tags=["Billing"])


@router.get("/pos/lookup", response_model=PosLookupOut)
def pos_lookup(
    q: str = Query(..., min_length=2, max_length=80),
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("invoices.read")),
) -> PosLookupOut:
    return billing_service.pos_lookup(db, q)


@router.get("/invoices", response_model=InvoiceListOut)
def list_invoices(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
    status: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("invoices.read")),
) -> InvoiceListOut:
    return billing_service.list_invoices(db, page=page, page_size=page_size, status=status)


@router.post("/invoices", response_model=InvoiceOut, status_code=201)
def create_invoice(
    payload: InvoiceCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("invoices.create")),
) -> InvoiceOut:
    result = billing_service.create_invoice(db, payload, actor=current_user)
    db.commit()
    return result


@router.get("/invoices/{invoice_id}", response_model=InvoiceOut)
def get_invoice(
    invoice_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("invoices.read")),
) -> InvoiceOut:
    return billing_service.get_invoice(db, invoice_id)


@router.post("/invoices/{invoice_id}/payments/cash", response_model=CashPaymentOut, status_code=201)
def cash_payment(
    invoice_id: int,
    payload: CashPaymentIn,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("payments.create")),
) -> CashPaymentOut:
    result = billing_service.record_cash_payment(db, invoice_id, payload, actor=current_user)
    db.commit()
    return result


@router.post("/invoices/{invoice_id}/payments/mpesa/stk", response_model=PaymentOut, status_code=201)
def mpesa_stk(
    invoice_id: int,
    payload: MpesaStkIn,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("payments.create")),
) -> PaymentOut:
    result = billing_service.initiate_mpesa_stk(db, invoice_id, payload, actor=current_user)
    db.commit()
    return result


@router.get("/payments/{payment_id}", response_model=PaymentOut)
def get_payment(
    payment_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("payments.create")),
) -> PaymentOut:
    return billing_service.get_payment(db, payment_id)


@router.post("/payments/mpesa/callback")
def mpesa_callback(payload: Dict[str, Any], db: Session = Depends(get_db)) -> dict:
    # Public callback — verification is by CheckoutRequestID match + receipt idempotency.
    billing_service.verify_mpesa_callback(db, payload)
    db.commit()
    return {"ResultCode": 0, "ResultDesc": "Accepted"}


@router.post("/payments/{payment_id}/mpesa/simulate", response_model=PaymentOut)
def mpesa_simulate(
    payment_id: int,
    payload: MpesaSimulateIn,
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("payments.create")),
) -> PaymentOut:
    """Dev/sandbox helper: simulate Daraja callback. Never marks paid at STK initiate."""
    result = billing_service.simulate_mpesa_success(
        db, payment_id, success=payload.success, result_desc=payload.result_desc
    )
    db.commit()
    return result


@router.get("/reports/revenue", response_model=RevenueReportOut)
def revenue_report(
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("invoices.read")),
) -> RevenueReportOut:
    return billing_service.revenue_report(db)
