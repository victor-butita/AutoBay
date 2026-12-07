from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import require_permissions
from app.core.exceptions import ForbiddenError, NotFoundError
from app.db.session import get_db
from app.models.customer import Customer
from app.models.user import User
from app.schemas.appointment import (
    AppointmentListOut,
    AppointmentOut,
    AppointmentRequest,
    AvailabilitySlotListOut,
)
from app.schemas.auth import PortalProfileOut, PortalProfileUpdate
from app.schemas.billing import InvoiceListOut, InvoiceOut, MpesaStkIn, PaymentOut
from app.schemas.quotation import QuotationDecisionIn, QuotationListOut, QuotationOut
from app.schemas.work_order import WorkOrderListOut, WorkOrderOut
from app.services import (
    appointment_service,
    auth_service,
    billing_service,
    quotation_service,
    work_order_service,
)

router = APIRouter(prefix="/portal", tags=["Customer Portal"])


def _portal_customer(db: Session, user: User) -> Customer:
    customer = db.scalar(select(Customer).where(Customer.user_id == user.id))
    if not customer:
        raise ForbiddenError("No customer profile linked to this account")
    return customer


@router.get("/me")
def portal_me(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("portal.self")),
) -> dict:
    customer = _portal_customer(db, current_user)
    return {
        "user_id": current_user.id,
        "email": current_user.email,
        "full_name": current_user.full_name,
        "customer_id": customer.id,
        "customer_name": customer.full_name,
        "phone": customer.phone,
    }


@router.get("/profile", response_model=PortalProfileOut)
def portal_profile(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("portal.self")),
) -> PortalProfileOut:
    customer = _portal_customer(db, current_user)
    return auth_service.portal_profile_out(current_user, customer)


@router.patch("/profile", response_model=PortalProfileOut)
def update_portal_profile(
    payload: PortalProfileUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("portal.self")),
) -> PortalProfileOut:
    customer = _portal_customer(db, current_user)
    result = auth_service.update_portal_profile(
        db, user=current_user, customer=customer, payload=payload
    )
    db.commit()
    return result


@router.get("/jobs", response_model=WorkOrderListOut)
def portal_jobs(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("portal.self")),
) -> WorkOrderListOut:
    customer = _portal_customer(db, current_user)
    items, total = work_order_service.list_work_orders(
        db, page=1, page_size=50, customer_id=customer.id
    )
    return WorkOrderListOut(items=items, total=total, page=1, page_size=50)


@router.get("/jobs/{work_order_id}", response_model=WorkOrderOut)
def portal_job_detail(
    work_order_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("portal.self")),
) -> WorkOrderOut:
    customer = _portal_customer(db, current_user)
    work_order = work_order_service.get_work_order(db, work_order_id)
    if work_order.customer_id != customer.id:
        raise ForbiddenError("Job card not found for your account")
    return work_order_service._to_out(work_order, include_history=True)


@router.get("/jobs/{work_order_id}/quotations", response_model=QuotationListOut)
def portal_job_quotations(
    work_order_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("portal.self")),
) -> QuotationListOut:
    customer = _portal_customer(db, current_user)
    work_order = work_order_service.get_work_order(db, work_order_id)
    if work_order.customer_id != customer.id:
        raise ForbiddenError("Job card not found for your account")
    items = [
        item
        for item in quotation_service.list_for_work_order(db, work_order_id)
        if item.status != "DRAFT"
    ]
    return QuotationListOut(items=items)


@router.get("/quotations/{quotation_ref}", response_model=QuotationOut)
def portal_quotation(
    quotation_ref: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("portal.self")),
) -> QuotationOut:
    customer = _portal_customer(db, current_user)
    if quotation_ref.isdigit():
        quotation = quotation_service.get_quotation(db, int(quotation_ref))
    else:
        quotation = quotation_service.get_quotation_by_number(db, quotation_ref)
    work_order = work_order_service.get_work_order(db, quotation.work_order_id)
    if work_order.customer_id != customer.id:
        raise ForbiddenError("Quotation not found for your account")
    if quotation.status == "DRAFT":
        raise NotFoundError("Quotation not found")
    return quotation


@router.post("/quotations/{quotation_id}/decide", response_model=QuotationOut)
def portal_decide_quotation(
    quotation_id: int,
    payload: QuotationDecisionIn,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("portal.self")),
) -> QuotationOut:
    customer = _portal_customer(db, current_user)
    result = quotation_service.decide_quotation(
        db,
        quotation_id,
        payload,
        actor=current_user,
        channel="PORTAL",
        customer=customer,
    )
    db.commit()
    return result


@router.get("/queues/slots", response_model=AvailabilitySlotListOut)
def portal_available_slots(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("portal.self")),
) -> AvailabilitySlotListOut:
    """Customers only see open future slots with remaining capacity."""
    _portal_customer(db, current_user)
    items, total = appointment_service.list_slots(
        db, page=1, page_size=100, bookable_only=True
    )
    return AvailabilitySlotListOut(items=items, total=total)


@router.get("/appointments", response_model=AppointmentListOut)
def portal_appointments(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("portal.self")),
) -> AppointmentListOut:
    customer = _portal_customer(db, current_user)
    items, total = appointment_service.list_appointments(db, page=1, page_size=50, customer_id=customer.id)
    return AppointmentListOut(items=items, total=total)


@router.post("/appointments", response_model=AppointmentOut, status_code=201)
def portal_request_appointment(
    payload: AppointmentRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("portal.self")),
) -> AppointmentOut:
    customer = _portal_customer(db, current_user)
    result = appointment_service.request_appointment(
        db, payload, customer=customer, actor=current_user
    )
    db.commit()
    return result


@router.get("/invoices", response_model=InvoiceListOut)
def portal_invoices(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("portal.self")),
) -> InvoiceListOut:
    customer = _portal_customer(db, current_user)
    return billing_service.list_invoices(db, page=1, page_size=50, customer_id=customer.id)


@router.get("/invoices/{invoice_id}", response_model=InvoiceOut)
def portal_invoice(
    invoice_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("portal.self")),
) -> InvoiceOut:
    customer = _portal_customer(db, current_user)
    billing_service.assert_customer_owns_invoice(db, invoice_id, customer)
    return billing_service.get_invoice(db, invoice_id)


@router.post("/invoices/{invoice_id}/payments/mpesa/stk", response_model=PaymentOut, status_code=201)
def portal_mpesa_stk(
    invoice_id: int,
    payload: MpesaStkIn,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("portal.self")),
) -> PaymentOut:
    customer = _portal_customer(db, current_user)
    billing_service.assert_customer_owns_invoice(db, invoice_id, customer)
    result = billing_service.initiate_mpesa_stk(db, invoice_id, payload, actor=current_user)
    db.commit()
    return result
