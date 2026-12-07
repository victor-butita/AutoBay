from datetime import datetime, timedelta, timezone
from decimal import Decimal, ROUND_HALF_UP
import json
from typing import List, Optional

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.core.exceptions import ConflictError, ForbiddenError, NotFoundError, ValidationAppError
from app.models.billing import Invoice, InvoiceItem, Payment, PaymentAttempt
from app.models.customer import Customer
from app.models.quotation import Quotation
from app.models.user import User
from app.models.work_order import WorkOrder
from app.schemas.billing import (
    CashPaymentIn,
    CashPaymentOut,
    InvoiceCreate,
    InvoiceItemIn,
    InvoiceItemOut,
    InvoiceListOut,
    InvoiceOut,
    MpesaStkIn,
    PaymentAttemptOut,
    PaymentOut,
    PosLookupOut,
    PosQuoteLineOut,
    RevenueReportOut,
)
from app.services.audit import write_audit
from app.services.mpesa import get_mpesa_provider, normalize_msisdn
from app.services import work_order_service

MONEY = Decimal("0.01")


def _money(value: Decimal) -> Decimal:
    return value.quantize(MONEY, rounding=ROUND_HALF_UP)


def _line_total(item: InvoiceItemIn) -> Decimal:
    base = _money(item.quantity * item.unit_price)
    tax = _money(base * (item.tax_rate / Decimal("100")))
    return _money(base + tax)


def _recompute(items: List[InvoiceItemIn], discount: Decimal) -> tuple[Decimal, Decimal, Decimal]:
    subtotal = Decimal("0.00")
    tax_amount = Decimal("0.00")
    for item in items:
        base = _money(item.quantity * item.unit_price)
        tax = _money(base * (item.tax_rate / Decimal("100")))
        subtotal += base
        tax_amount += tax
    subtotal = _money(subtotal)
    tax_amount = _money(tax_amount)
    discount = _money(discount)
    total = _money(subtotal + tax_amount - discount)
    if total < 0:
        raise ValidationAppError("Discount cannot exceed invoice total")
    return subtotal, tax_amount, total


def _next_invoice_number(db: Session) -> str:
    year = datetime.now(timezone.utc).year
    prefix = f"INV-{year}-"
    latest = db.scalar(
        select(Invoice.invoice_number)
        .where(Invoice.invoice_number.like(f"{prefix}%"))
        .order_by(Invoice.id.desc())
        .limit(1)
    )
    seq = 1
    if latest:
        try:
            seq = int(latest.split("-")[-1]) + 1
        except ValueError:
            seq = 1
    return f"{prefix}{seq:05d}"


def _load_invoice(db: Session, invoice_id: int) -> Invoice:
    invoice = db.scalar(
        select(Invoice)
        .where(Invoice.id == invoice_id)
        .options(
            selectinload(Invoice.items),
            selectinload(Invoice.payments).selectinload(Payment.attempts),
            selectinload(Invoice.work_order).selectinload(WorkOrder.vehicle),
            selectinload(Invoice.customer),
        )
    )
    if not invoice:
        raise NotFoundError("Invoice not found")
    return invoice


def _payment_out(payment: Payment) -> PaymentOut:
    return PaymentOut(
        id=payment.id,
        invoice_id=payment.invoice_id,
        method=payment.method,
        status=payment.status,
        amount=payment.amount,
        currency=payment.currency,
        phone=payment.phone,
        reference=payment.reference,
        provider_receipt=payment.provider_receipt,
        notes=payment.notes,
        verified_at=payment.verified_at,
        created_at=payment.created_at,
        attempts=[PaymentAttemptOut.model_validate(a) for a in payment.attempts],
    )


def _invoice_out(invoice: Invoice) -> InvoiceOut:
    work_order = invoice.work_order
    return InvoiceOut(
        id=invoice.id,
        invoice_number=invoice.invoice_number,
        work_order_id=invoice.work_order_id,
        customer_id=invoice.customer_id,
        quotation_id=invoice.quotation_id,
        status=invoice.status,
        currency=invoice.currency,
        subtotal=invoice.subtotal,
        tax_amount=invoice.tax_amount,
        discount_amount=invoice.discount_amount,
        total=invoice.total,
        amount_paid=invoice.amount_paid,
        balance_due=invoice.balance_due,
        notes=invoice.notes,
        issued_at=invoice.issued_at,
        due_at=invoice.due_at,
        paid_at=invoice.paid_at,
        created_at=invoice.created_at,
        job_card_number=work_order.job_card_number if work_order else None,
        customer_name=invoice.customer.full_name if invoice.customer else None,
        customer_phone=invoice.customer.phone if invoice.customer else None,
        vehicle_registration=work_order.vehicle.registration_number if work_order and work_order.vehicle else None,
        items=[InvoiceItemOut.model_validate(i) for i in invoice.items],
        payments=[_payment_out(p) for p in invoice.payments],
    )


def _refresh_invoice_balances(invoice: Invoice) -> None:
    paid = _money(
        sum((p.amount for p in invoice.payments if p.status == "VERIFIED"), Decimal("0.00"))
    )
    invoice.amount_paid = paid
    invoice.balance_due = _money(invoice.total - paid)
    if invoice.balance_due <= 0:
        invoice.status = "PAID"
        invoice.balance_due = Decimal("0.00")
        invoice.paid_at = datetime.now(timezone.utc)
    elif paid > 0:
        invoice.status = "PARTIAL"
        invoice.paid_at = None
    else:
        invoice.status = "ISSUED"
        invoice.paid_at = None


def list_invoices(
    db: Session,
    *,
    page: int = 1,
    page_size: int = 50,
    customer_id: Optional[int] = None,
    status: Optional[str] = None,
) -> InvoiceListOut:
    stmt = select(Invoice).options(
        selectinload(Invoice.items),
        selectinload(Invoice.payments).selectinload(Payment.attempts),
        selectinload(Invoice.work_order).selectinload(WorkOrder.vehicle),
        selectinload(Invoice.customer),
    )
    count_stmt = select(func.count(Invoice.id))
    if customer_id:
        stmt = stmt.where(Invoice.customer_id == customer_id)
        count_stmt = count_stmt.where(Invoice.customer_id == customer_id)
    if status:
        statuses = [s.strip().upper() for s in status.split(",") if s.strip()]
        if len(statuses) == 1:
            stmt = stmt.where(Invoice.status == statuses[0])
            count_stmt = count_stmt.where(Invoice.status == statuses[0])
        elif statuses:
            stmt = stmt.where(Invoice.status.in_(statuses))
            count_stmt = count_stmt.where(Invoice.status.in_(statuses))
    total = db.scalar(count_stmt) or 0
    rows = db.scalars(stmt.order_by(Invoice.id.desc()).offset((page - 1) * page_size).limit(page_size)).all()
    return InvoiceListOut(items=[_invoice_out(r) for r in rows], total=total)


def get_invoice(db: Session, invoice_id: int) -> InvoiceOut:
    return _invoice_out(_load_invoice(db, invoice_id))


def create_invoice(db: Session, payload: InvoiceCreate, *, actor: User) -> InvoiceOut:
    work_order = work_order_service.get_work_order(db, payload.work_order_id)
    if work_order.status in {"CANCELLED"}:
        raise ConflictError("Cannot invoice a cancelled job")

    open_existing = db.scalar(
        select(Invoice)
        .where(
            Invoice.work_order_id == work_order.id,
            Invoice.status.in_(["ISSUED", "PARTIAL"]),
        )
        .order_by(Invoice.id.desc())
        .limit(1)
    )
    if open_existing:
        raise ConflictError(f"Open invoice {open_existing.invoice_number} already exists for this job")

    items_in: List[InvoiceItemIn] = []
    quotation_id = payload.quotation_id
    discount = payload.discount_amount

    # POS cart lines win when provided (still optionally linked to a quotation).
    if payload.items:
        items_in = payload.items
        discount = payload.discount_amount
        if quotation_id:
            quotation = db.scalar(select(Quotation).where(Quotation.id == quotation_id))
            if not quotation or quotation.work_order_id != work_order.id:
                raise NotFoundError("Quotation not found for this job")
            if quotation.status != "APPROVED":
                raise ConflictError("Only approved quotations can be invoiced")
    elif quotation_id:
        quotation = db.scalar(
            select(Quotation)
            .where(Quotation.id == quotation_id)
            .options(selectinload(Quotation.items))
        )
        if not quotation or quotation.work_order_id != work_order.id:
            raise NotFoundError("Quotation not found for this job")
        if quotation.status != "APPROVED":
            raise ConflictError("Only approved quotations can be invoiced")
        items_in = [
            InvoiceItemIn(
                line_type=item.line_type,
                description=item.description,
                quantity=item.quantity,
                unit_price=item.unit_price,
                tax_rate=item.tax_rate,
                quotation_item_id=item.id,
                sort_order=item.sort_order,
            )
            for item in quotation.items
        ]
        discount = quotation.discount_amount
    else:
        # Prefer latest approved quotation automatically.
        quotation = db.scalar(
            select(Quotation)
            .where(Quotation.work_order_id == work_order.id, Quotation.status == "APPROVED")
            .options(selectinload(Quotation.items))
            .order_by(Quotation.version.desc())
            .limit(1)
        )
        if not quotation:
            raise ValidationAppError("Provide line items or an approved quotation")
        quotation_id = quotation.id
        items_in = [
            InvoiceItemIn(
                line_type=item.line_type,
                description=item.description,
                quantity=item.quantity,
                unit_price=item.unit_price,
                tax_rate=item.tax_rate,
                quotation_item_id=item.id,
                sort_order=item.sort_order,
            )
            for item in quotation.items
        ]
        discount = quotation.discount_amount

    if not items_in:
        raise ValidationAppError("Invoice needs at least one line item")

    subtotal, tax_amount, total = _recompute(items_in, discount)
    now = datetime.now(timezone.utc)
    invoice = Invoice(
        invoice_number=_next_invoice_number(db),
        work_order_id=work_order.id,
        customer_id=work_order.customer_id,
        quotation_id=quotation_id,
        status="ISSUED",
        currency="KES",
        subtotal=subtotal,
        tax_amount=tax_amount,
        discount_amount=_money(discount),
        total=total,
        amount_paid=Decimal("0.00"),
        balance_due=total,
        notes=payload.notes,
        issued_at=now,
        due_at=now + timedelta(days=7),
        created_by_id=actor.id,
        items=[
            InvoiceItem(
                line_type=item.line_type.upper(),
                description=item.description,
                quantity=_money(item.quantity),
                unit_price=_money(item.unit_price),
                tax_rate=_money(item.tax_rate),
                line_total=_line_total(item),
                sort_order=item.sort_order or idx,
                quotation_item_id=item.quotation_item_id,
            )
            for idx, item in enumerate(items_in)
        ],
    )
    db.add(invoice)
    db.flush()
    write_audit(
        db,
        action="invoice.created",
        actor_user_id=actor.id,
        entity_type="invoice",
        entity_id=str(invoice.id),
        summary=f"{invoice.invoice_number} for {work_order.job_card_number}",
    )
    return _invoice_out(_load_invoice(db, invoice.id))


def record_cash_payment(db: Session, invoice_id: int, payload: CashPaymentIn, *, actor: User) -> CashPaymentOut:
    invoice = _load_invoice(db, invoice_id)
    if invoice.status in {"VOID", "PAID"}:
        raise ConflictError("Invoice is not open for payment")

    amount = _money(payload.amount) if payload.amount is not None else invoice.balance_due
    if amount <= 0:
        raise ValidationAppError("Payment amount must be greater than zero")
    if amount > invoice.balance_due:
        raise ValidationAppError("Amount exceeds balance due")

    tendered = _money(payload.amount_tendered) if payload.amount_tendered is not None else None
    change_due = Decimal("0.00")
    if payload.method == "CASH" and tendered is not None:
        if tendered < amount:
            raise ValidationAppError("Amount tendered is less than payment amount")
        change_due = _money(tendered - amount)

    note_parts = []
    if payload.notes:
        note_parts.append(payload.notes)
    if tendered is not None:
        note_parts.append(f"Tendered {_money(tendered)}; change {change_due}")
    notes = " | ".join(note_parts) if note_parts else None

    payment = Payment(
        invoice_id=invoice.id,
        method=payload.method,
        status="VERIFIED",
        amount=amount,
        currency=invoice.currency,
        reference=payload.reference,
        notes=notes,
        received_by_id=actor.id,
        verified_at=datetime.now(timezone.utc),
    )
    db.add(payment)
    db.flush()
    invoice.payments.append(payment)
    _refresh_invoice_balances(invoice)
    write_audit(
        db,
        action="payment.verified",
        actor_user_id=actor.id,
        entity_type="payment",
        entity_id=str(payment.id),
        summary=f"{payload.method} {amount} on {invoice.invoice_number}",
    )
    db.flush()
    return CashPaymentOut(
        payment=_payment_out(payment),
        invoice=_invoice_out(_load_invoice(db, invoice.id)),
        amount_tendered=tendered,
        change_due=change_due,
    )


def get_payment(db: Session, payment_id: int) -> PaymentOut:
    payment = db.scalar(
        select(Payment)
        .where(Payment.id == payment_id)
        .options(selectinload(Payment.attempts))
    )
    if not payment:
        raise NotFoundError("Payment not found")
    return _payment_out(payment)


def pos_lookup(db: Session, query: str) -> PosLookupOut:
    term = (query or "").strip()
    if len(term) < 2:
        raise ValidationAppError("Enter a job card number or plate (min 2 characters)")

    items, _total = work_order_service.list_work_orders(db, page=1, page_size=5, search=term)
    if not items:
        raise NotFoundError("No job found for that search")
    order = work_order_service.get_work_order(db, items[0].id)

    open_invoice_row = db.scalar(
        select(Invoice)
        .where(
            Invoice.work_order_id == order.id,
            Invoice.status.in_(["ISSUED", "PARTIAL"]),
        )
        .order_by(Invoice.id.desc())
        .limit(1)
    )
    open_invoice = _invoice_out(_load_invoice(db, open_invoice_row.id)) if open_invoice_row else None

    quotation = db.scalar(
        select(Quotation)
        .where(Quotation.work_order_id == order.id, Quotation.status == "APPROVED")
        .options(selectinload(Quotation.items))
        .order_by(Quotation.version.desc())
        .limit(1)
    )

    lines: List[PosQuoteLineOut] = []
    quotation_id = None
    quotation_number = None
    discount = Decimal("0.00")
    can_invoice = False
    message = None

    if open_invoice:
        lines = [
            PosQuoteLineOut(
                quotation_item_id=item.quotation_item_id,
                line_type=item.line_type,
                description=item.description,
                quantity=item.quantity,
                unit_price=item.unit_price,
                tax_rate=item.tax_rate,
                line_total=item.line_total,
            )
            for item in open_invoice.items
        ]
        discount = open_invoice.discount_amount
        quotation_id = open_invoice.quotation_id
        message = f"Resuming open invoice {open_invoice.invoice_number}"
    elif quotation:
        quotation_id = quotation.id
        quotation_number = quotation.quotation_number
        discount = quotation.discount_amount
        lines = [
            PosQuoteLineOut(
                quotation_item_id=item.id,
                line_type=item.line_type,
                description=item.description,
                quantity=item.quantity,
                unit_price=item.unit_price,
                tax_rate=item.tax_rate,
                line_total=item.line_total,
            )
            for item in quotation.items
        ]
        can_invoice = True
    else:
        message = "No approved quotation — add lines manually to invoice"
        can_invoice = True

    vehicle_label = None
    if order.vehicle:
        bits = [order.vehicle.make, order.vehicle.model, order.vehicle.year and str(order.vehicle.year)]
        vehicle_label = " ".join(str(b) for b in bits if b)

    return PosLookupOut(
        work_order_id=order.id,
        job_card_number=order.job_card_number,
        status=order.status,
        customer_id=order.customer_id,
        customer_name=order.customer.full_name if order.customer else "Customer",
        customer_phone=order.customer.phone if order.customer else None,
        vehicle_registration=order.vehicle.registration_number if order.vehicle else None,
        vehicle_label=vehicle_label,
        quotation_id=quotation_id,
        quotation_number=quotation_number,
        discount_amount=discount,
        lines=lines,
        open_invoice=open_invoice,
        can_invoice=can_invoice,
        message=message,
    )


def initiate_mpesa_stk(db: Session, invoice_id: int, payload: MpesaStkIn, *, actor: Optional[User]) -> PaymentOut:
    invoice = _load_invoice(db, invoice_id)
    if invoice.status in {"VOID", "PAID"}:
        raise ConflictError("Invoice is not open for payment")
    amount = _money(payload.amount) if payload.amount is not None else invoice.balance_due
    if amount <= 0 or amount > invoice.balance_due:
        raise ValidationAppError("Invalid STK amount")
    try:
        phone = normalize_msisdn(payload.phone)
    except ValueError as exc:
        raise ValidationAppError(str(exc)) from exc

    payment = Payment(
        invoice_id=invoice.id,
        method="MPESA_STK",
        status="PENDING",
        amount=amount,
        currency=invoice.currency,
        phone=phone,
        received_by_id=actor.id if actor else None,
    )
    db.add(payment)
    db.flush()

    provider = get_mpesa_provider(db)
    result = provider.stk_push(
        amount=int(amount),
        phone=phone,
        account_reference=invoice.invoice_number,
        transaction_desc=f"AutoBay {invoice.invoice_number}",
    )
    # STK accepted ≠ paid. Keep PENDING until callback/simulate verifies.
    attempt = PaymentAttempt(
        payment_id=payment.id,
        provider="mpesa_stk",
        status="INITIATED",
        checkout_request_id=result.checkout_request_id,
        merchant_request_id=result.merchant_request_id,
        result_code=result.response_code,
        result_desc=result.response_description,
        raw_request=json.dumps(result.raw),
    )
    db.add(attempt)
    write_audit(
        db,
        action="payment.stk_initiated",
        actor_user_id=actor.id if actor else None,
        entity_type="payment",
        entity_id=str(payment.id),
        summary=f"STK {result.checkout_request_id} for {invoice.invoice_number}",
    )
    db.flush()
    payment = db.scalar(
        select(Payment)
        .where(Payment.id == payment.id)
        .options(selectinload(Payment.attempts))
    )
    return _payment_out(payment)


def verify_mpesa_callback(db: Session, payload: dict) -> Optional[PaymentOut]:
    body = payload.get("Body", {}).get("stkCallback", payload)
    checkout = body.get("CheckoutRequestID")
    result_code = str(body.get("ResultCode", "1"))
    result_desc = body.get("ResultDesc")
    if not checkout:
        raise ValidationAppError("Missing CheckoutRequestID")

    attempt = db.scalar(
        select(PaymentAttempt)
        .where(PaymentAttempt.checkout_request_id == checkout)
        .options(selectinload(PaymentAttempt.payment).selectinload(Payment.invoice).selectinload(Invoice.payments))
    )
    if not attempt:
        raise NotFoundError("Payment attempt not found")

    attempt.raw_callback = json.dumps(payload)
    attempt.result_code = result_code
    attempt.result_desc = result_desc
    payment = attempt.payment

    if result_code != "0":
        attempt.status = "FAILED"
        payment.status = "FAILED"
        db.flush()
        return _payment_out(payment)

    metadata = {
        item.get("Name"): item.get("Value")
        for item in (body.get("CallbackMetadata", {}) or {}).get("Item", [])
        if isinstance(item, dict)
    }
    receipt = str(metadata.get("MpesaReceiptNumber") or f"MOCK-{checkout[-8:]}")
    existing = db.scalar(select(Payment).where(Payment.provider_receipt == receipt))
    if existing and existing.id != payment.id:
        raise ConflictError("M-Pesa receipt already applied")

    attempt.status = "SUCCESS"
    payment.status = "VERIFIED"
    payment.provider_receipt = receipt
    payment.reference = receipt
    payment.verified_at = datetime.now(timezone.utc)
    _refresh_invoice_balances(payment.invoice)
    write_audit(
        db,
        action="payment.verified",
        entity_type="payment",
        entity_id=str(payment.id),
        summary=f"M-Pesa {receipt} verified",
    )
    db.flush()
    return _payment_out(
        db.scalar(select(Payment).where(Payment.id == payment.id).options(selectinload(Payment.attempts)))
    )


def simulate_mpesa_success(db: Session, payment_id: int, *, success: bool = True, result_desc: Optional[str] = None) -> PaymentOut:
    payment = db.scalar(
        select(Payment)
        .where(Payment.id == payment_id)
        .options(
            selectinload(Payment.attempts),
            selectinload(Payment.invoice).selectinload(Invoice.payments),
        )
    )
    if not payment:
        raise NotFoundError("Payment not found")
    attempt = payment.attempts[0] if payment.attempts else None
    if not attempt or not attempt.checkout_request_id:
        raise ConflictError("No STK attempt to simulate")
    callback = {
        "Body": {
            "stkCallback": {
                "MerchantRequestID": attempt.merchant_request_id,
                "CheckoutRequestID": attempt.checkout_request_id,
                "ResultCode": 0 if success else 1032,
                "ResultDesc": result_desc or ("The service request is processed successfully." if success else "Request cancelled by user"),
                "CallbackMetadata": {
                    "Item": [
                        {"Name": "Amount", "Value": float(payment.amount)},
                        {"Name": "MpesaReceiptNumber", "Value": f"SIM{payment.id:06d}"},
                        {"Name": "PhoneNumber", "Value": payment.phone},
                    ]
                }
                if success
                else {},
            }
        }
    }
    result = verify_mpesa_callback(db, callback)
    if not result:
        raise ConflictError("Simulation failed")
    return result


def revenue_report(db: Session) -> RevenueReportOut:
    invoiced = db.scalar(select(func.coalesce(func.sum(Invoice.total), 0))) or 0
    collected = db.scalar(select(func.coalesce(func.sum(Invoice.amount_paid), 0))) or 0
    outstanding = db.scalar(select(func.coalesce(func.sum(Invoice.balance_due), 0))) or 0
    count = db.scalar(select(func.count(Invoice.id))) or 0
    paid_count = db.scalar(select(func.count(Invoice.id)).where(Invoice.status == "PAID")) or 0
    return RevenueReportOut(
        currency="KES",
        invoice_count=int(count),
        invoiced_total=_money(Decimal(str(invoiced))),
        collected_total=_money(Decimal(str(collected))),
        outstanding_total=_money(Decimal(str(outstanding))),
        paid_invoice_count=int(paid_count),
    )


def assert_customer_owns_invoice(db: Session, invoice_id: int, customer: Customer) -> Invoice:
    invoice = _load_invoice(db, invoice_id)
    if invoice.customer_id != customer.id:
        raise ForbiddenError("Invoice not found for your account")
    return invoice
