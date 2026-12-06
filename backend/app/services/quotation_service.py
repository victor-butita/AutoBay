from datetime import datetime, timedelta, timezone
from decimal import Decimal, ROUND_HALF_UP
from typing import List, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.exceptions import ConflictError, ForbiddenError, NotFoundError, ValidationAppError
from app.models.customer import Customer
from app.models.quotation import Quotation, QuotationApproval, QuotationItem
from app.models.user import User
from app.models.work_order import WorkOrder, WorkOrderStatusHistory
from app.schemas.quotation import (
    QuotationApprovalOut,
    QuotationCreate,
    QuotationDecisionIn,
    QuotationItemIn,
    QuotationItemOut,
    QuotationOut,
    QuotationUpdate,
)
from app.services.audit import write_audit
from app.services.notifications import send_quotation_email
from app.services import work_order_service

MONEY = Decimal("0.01")


def _money(value: Decimal) -> Decimal:
    return value.quantize(MONEY, rounding=ROUND_HALF_UP)


def _line_total(item: QuotationItemIn) -> Decimal:
    base = _money(item.quantity * item.unit_price)
    tax = _money(base * (item.tax_rate / Decimal("100")))
    return _money(base + tax)


def _recompute(items: List[QuotationItemIn], discount: Decimal) -> tuple[Decimal, Decimal, Decimal]:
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
        raise ValidationAppError("Discount cannot exceed quotation total")
    return subtotal, tax_amount, total


def _next_quotation_number(db: Session) -> str:
    year = datetime.now(timezone.utc).year
    prefix = f"QT-{year}-"
    latest = db.scalar(
        select(Quotation.quotation_number)
        .where(Quotation.quotation_number.like(f"{prefix}%"))
        .order_by(Quotation.id.desc())
        .limit(1)
    )
    seq = 1
    if latest:
        try:
            seq = int(latest.split("-")[-1]) + 1
        except ValueError:
            seq = 1
    return f"{prefix}{seq:05d}"


def _get_quotation(db: Session, quotation_id: int) -> Quotation:
    quotation = db.scalar(
        select(Quotation)
        .where(Quotation.id == quotation_id)
        .options(
            selectinload(Quotation.items),
            selectinload(Quotation.approvals),
            selectinload(Quotation.work_order).selectinload(WorkOrder.customer),
            selectinload(Quotation.work_order).selectinload(WorkOrder.vehicle),
        )
    )
    if not quotation:
        raise NotFoundError("Quotation not found")
    return quotation


def _to_out(quotation: Quotation) -> QuotationOut:
    work_order = quotation.work_order
    return QuotationOut(
        id=quotation.id,
        work_order_id=quotation.work_order_id,
        quotation_number=quotation.quotation_number,
        version=quotation.version,
        status=quotation.status,
        currency=quotation.currency,
        notes=quotation.notes,
        customer_message=quotation.customer_message,
        valid_until=quotation.valid_until,
        subtotal=quotation.subtotal,
        tax_amount=quotation.tax_amount,
        discount_amount=quotation.discount_amount,
        total=quotation.total,
        created_by_id=quotation.created_by_id,
        sent_at=quotation.sent_at,
        decided_at=quotation.decided_at,
        created_at=quotation.created_at,
        updated_at=quotation.updated_at,
        job_card_number=work_order.job_card_number if work_order else None,
        customer_name=work_order.customer.full_name if work_order and work_order.customer else None,
        vehicle_registration=work_order.vehicle.registration_number if work_order and work_order.vehicle else None,
        items=[QuotationItemOut.model_validate(item) for item in quotation.items],
        approvals=[QuotationApprovalOut.model_validate(item) for item in quotation.approvals],
    )


def list_for_work_order(db: Session, work_order_id: int) -> List[QuotationOut]:
    work_order_service.get_work_order(db, work_order_id)
    rows = db.scalars(
        select(Quotation)
        .where(Quotation.work_order_id == work_order_id)
        .options(
            selectinload(Quotation.items),
            selectinload(Quotation.approvals),
            selectinload(Quotation.work_order).selectinload(WorkOrder.customer),
            selectinload(Quotation.work_order).selectinload(WorkOrder.vehicle),
        )
        .order_by(Quotation.version.desc())
    ).all()
    return [_to_out(row) for row in rows]


def create_quotation(
    db: Session,
    work_order_id: int,
    payload: QuotationCreate,
    *,
    actor: User,
) -> QuotationOut:
    work_order = work_order_service.get_work_order(db, work_order_id)
    if work_order.status in {"CANCELLED", "COLLECTED"}:
        raise ConflictError("Cannot quote a closed job card")

    # Supersede previous open drafts/sent quotes when creating a new version.
    existing = db.scalars(
        select(Quotation).where(
            Quotation.work_order_id == work_order_id,
            Quotation.status.in_(["DRAFT", "SENT", "AWAITING_APPROVAL"]),
        )
    ).all()
    for row in existing:
        if row.status == "DRAFT":
            continue
        row.status = "SUPERSEDED"

    version = (
        db.scalar(
            select(Quotation.version)
            .where(Quotation.work_order_id == work_order_id)
            .order_by(Quotation.version.desc())
            .limit(1)
        )
        or 0
    ) + 1

    subtotal, tax_amount, total = _recompute(payload.items, payload.discount_amount)
    quotation = Quotation(
        work_order_id=work_order_id,
        quotation_number=_next_quotation_number(db),
        version=version,
        status="DRAFT",
        currency=payload.currency.upper(),
        notes=payload.notes,
        customer_message=payload.customer_message,
        valid_until=datetime.now(timezone.utc) + timedelta(days=7),
        subtotal=subtotal,
        tax_amount=tax_amount,
        discount_amount=_money(payload.discount_amount),
        total=total,
        created_by_id=actor.id,
        items=[
            QuotationItem(
                line_type=item.line_type.upper(),
                description=item.description,
                quantity=_money(item.quantity),
                unit_price=_money(item.unit_price),
                tax_rate=_money(item.tax_rate),
                line_total=_line_total(item),
                sort_order=item.sort_order or idx,
                is_optional=item.is_optional,
            )
            for idx, item in enumerate(payload.items)
        ],
    )
    db.add(quotation)
    db.flush()
    write_audit(
        db,
        action="quotation.created",
        actor_user_id=actor.id,
        entity_type="quotation",
        entity_id=str(quotation.id),
        summary=f"Created {quotation.quotation_number} for {work_order.job_card_number}",
    )
    return _to_out(_get_quotation(db, quotation.id))


def update_quotation(
    db: Session,
    quotation_id: int,
    payload: QuotationUpdate,
    *,
    actor: User,
) -> QuotationOut:
    quotation = _get_quotation(db, quotation_id)
    if quotation.status != "DRAFT":
        raise ConflictError("Only draft quotations can be edited")

    if payload.notes is not None:
        quotation.notes = payload.notes
    if payload.customer_message is not None:
        quotation.customer_message = payload.customer_message
    if payload.discount_amount is not None:
        quotation.discount_amount = _money(payload.discount_amount)
    if payload.items is not None:
        quotation.items.clear()
        db.flush()
        for idx, item in enumerate(payload.items):
            quotation.items.append(
                QuotationItem(
                    line_type=item.line_type.upper(),
                    description=item.description,
                    quantity=_money(item.quantity),
                    unit_price=_money(item.unit_price),
                    tax_rate=_money(item.tax_rate),
                    line_total=_line_total(item),
                    sort_order=item.sort_order or idx,
                    is_optional=item.is_optional,
                )
            )
        subtotal, tax_amount, total = _recompute(payload.items, quotation.discount_amount)
        quotation.subtotal = subtotal
        quotation.tax_amount = tax_amount
        quotation.total = total
    else:
        # Recompute from existing items if only discount changed.
        item_payload = [
            QuotationItemIn(
                line_type=item.line_type,
                description=item.description,
                quantity=item.quantity,
                unit_price=item.unit_price,
                tax_rate=item.tax_rate,
                sort_order=item.sort_order,
                is_optional=item.is_optional,
            )
            for item in quotation.items
        ]
        subtotal, tax_amount, total = _recompute(item_payload, quotation.discount_amount)
        quotation.subtotal = subtotal
        quotation.tax_amount = tax_amount
        quotation.total = total

    write_audit(
        db,
        action="quotation.updated",
        actor_user_id=actor.id,
        entity_type="quotation",
        entity_id=str(quotation.id),
        summary=f"Updated draft {quotation.quotation_number}",
    )
    db.flush()
    return _to_out(_get_quotation(db, quotation.id))


def send_quotation(db: Session, quotation_id: int, *, actor: User) -> QuotationOut:
    quotation = _get_quotation(db, quotation_id)
    if quotation.status not in {"DRAFT", "SENT", "AWAITING_APPROVAL"}:
        raise ConflictError("Quotation cannot be sent in its current state")
    if not quotation.items:
        raise ValidationAppError("Quotation needs at least one line item")

    quotation.status = "AWAITING_APPROVAL"
    quotation.sent_at = datetime.now(timezone.utc)

    work_order = quotation.work_order
    if work_order.status in {
        "RECEIVED",
        "INSPECTION_PENDING",
        "DIAGNOSIS_IN_PROGRESS",
        "REJECTED",
        "IN_PROGRESS",
    }:
        from_status = work_order.status
        work_order.status = "AWAITING_CUSTOMER_APPROVAL"
        db.add(
            WorkOrderStatusHistory(
                work_order_id=work_order.id,
                from_status=from_status,
                to_status="AWAITING_CUSTOMER_APPROVAL",
                changed_by_id=actor.id,
                reason=f"Quotation {quotation.quotation_number} sent",
            )
        )

    customer = work_order.customer
    if customer and customer.email:
        send_quotation_email(
            to_email=customer.email,
            customer_name=customer.full_name,
            quotation_number=quotation.quotation_number,
            job_card_number=work_order.job_card_number,
            total=f"{quotation.total:,.2f}",
            currency=quotation.currency,
        )

    write_audit(
        db,
        action="quotation.sent",
        actor_user_id=actor.id,
        entity_type="quotation",
        entity_id=str(quotation.id),
        summary=f"Sent {quotation.quotation_number}",
    )
    db.flush()
    return _to_out(_get_quotation(db, quotation.id))


def decide_quotation(
    db: Session,
    quotation_id: int,
    payload: QuotationDecisionIn,
    *,
    actor: User,
    channel: str,
    customer: Optional[Customer] = None,
) -> QuotationOut:
    quotation = _get_quotation(db, quotation_id)
    if quotation.status not in {"SENT", "AWAITING_APPROVAL"}:
        raise ConflictError("Quotation is not awaiting a decision")

    work_order = quotation.work_order
    if customer and work_order.customer_id != customer.id:
        raise ForbiddenError("This quotation does not belong to your account")

    decision = payload.decision.upper()
    quotation.status = decision
    quotation.decided_at = datetime.now(timezone.utc)
    db.add(
        QuotationApproval(
            quotation_id=quotation.id,
            decision=decision,
            channel=channel,
            comment=payload.comment,
            decided_by_user_id=actor.id if actor else None,
        )
    )

    from_status = work_order.status
    if decision == "APPROVED":
        work_order.status = "APPROVED"
        to_status = "APPROVED"
        reason = f"Quotation {quotation.quotation_number} approved"
    else:
        work_order.status = "REJECTED"
        to_status = "REJECTED"
        reason = f"Quotation {quotation.quotation_number} rejected"

    db.add(
        WorkOrderStatusHistory(
            work_order_id=work_order.id,
            from_status=from_status,
            to_status=to_status,
            changed_by_id=actor.id if actor else None,
            reason=reason,
        )
    )
    write_audit(
        db,
        action=f"quotation.{decision.lower()}",
        actor_user_id=actor.id if actor else None,
        entity_type="quotation",
        entity_id=str(quotation.id),
        summary=reason,
    )
    db.flush()
    return _to_out(_get_quotation(db, quotation.id))


def get_quotation(db: Session, quotation_id: int) -> QuotationOut:
    return _to_out(_get_quotation(db, quotation_id))


def get_quotation_by_number(db: Session, quotation_number: str) -> QuotationOut:
    quotation = db.scalar(
        select(Quotation)
        .where(Quotation.quotation_number == quotation_number)
        .options(
            selectinload(Quotation.items),
            selectinload(Quotation.approvals),
            selectinload(Quotation.work_order).selectinload(WorkOrder.customer),
            selectinload(Quotation.work_order).selectinload(WorkOrder.vehicle),
        )
    )
    if not quotation:
        raise NotFoundError("Quotation not found")
    return _to_out(quotation)
