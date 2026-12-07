from datetime import datetime, timedelta, timezone
from decimal import Decimal, ROUND_HALF_UP
from typing import Dict, List, Optional, Tuple, Union

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.core.exceptions import NotFoundError
from app.models.appointment import Appointment
from app.models.audit import AuditLog
from app.models.billing import Invoice, InvoiceItem, Payment
from app.models.customer import Customer
from app.models.inventory import Part
from app.models.quotation import Quotation
from app.models.user import User
from app.models.vehicle import Vehicle
from app.models.work_order import WorkOrder
from app.schemas.analytics import (
    AnalyticsBundle,
    AuditLogListOut,
    AuditLogOut,
    DaySeriesPoint,
    FinancialSnapshot,
    InventorySnapshot,
    InvoiceReportRow,
    NamedAmount,
    NamedCount,
    OperationsSnapshot,
    PaymentReportRow,
    StaffReportRow,
    WeeklyKpiPack,
)
from app.services.work_order_service import BOARD_COLUMNS

MONEY = Decimal("0.01")
ACTIVE_STATUSES = set(BOARD_COLUMNS)


def _money(value: Union[Decimal, float, int]) -> Decimal:
    return Decimal(str(value)).quantize(MONEY, rounding=ROUND_HALF_UP)


def _period_bounds(
    days: int = 7,
    *,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
) -> Tuple[datetime, datetime]:
    """Resolve report window from custom dates or trailing day count."""
    if start_date and end_date:
        try:
            start = datetime.fromisoformat(start_date).replace(tzinfo=timezone.utc)
            end = datetime.fromisoformat(end_date).replace(tzinfo=timezone.utc)
        except ValueError as exc:
            from app.core.exceptions import ValidationAppError

            raise ValidationAppError("Invalid date format. Use YYYY-MM-DD.") from exc
        if end < start:
            from app.core.exceptions import ValidationAppError

            raise ValidationAppError("End date must be on or after start date.")
        # Inclusive end of day
        end = end + timedelta(days=1) - timedelta(microseconds=1)
        # Cap range at 366 days
        if (end - start).days > 366:
            from app.core.exceptions import ValidationAppError

            raise ValidationAppError("Date range cannot exceed 366 days.")
        return start, end
    end = datetime.now(timezone.utc)
    start = end - timedelta(days=days)
    return start, end


def weekly_kpi_pack(db: Session, *, days: int = 7, start_date: Optional[str] = None, end_date: Optional[str] = None) -> WeeklyKpiPack:
    start, end = _period_bounds(days, start_date=start_date, end_date=end_date)
    customers_total = db.scalar(select(func.count(Customer.id))) or 0
    vehicles_total = db.scalar(select(func.count(Vehicle.id))) or 0
    active_jobs = db.scalar(select(func.count(WorkOrder.id)).where(WorkOrder.status.in_(ACTIVE_STATUSES))) or 0

    overdue_cutoff = end - timedelta(days=3)
    overdue_jobs = (
        db.scalar(
            select(func.count(WorkOrder.id)).where(
                WorkOrder.status.in_(ACTIVE_STATUSES),
                WorkOrder.received_at < overdue_cutoff,
            )
        )
        or 0
    )

    jobs_opened = (
        db.scalar(select(func.count(WorkOrder.id)).where(WorkOrder.created_at >= start, WorkOrder.created_at <= end))
        or 0
    )
    jobs_collected = (
        db.scalar(
            select(func.count(WorkOrder.id)).where(
                WorkOrder.status == "COLLECTED",
                WorkOrder.updated_at >= start,
                WorkOrder.updated_at <= end,
            )
        )
        or 0
    )
    quotations_sent = (
        db.scalar(
            select(func.count(Quotation.id)).where(
                Quotation.sent_at.is_not(None),
                Quotation.sent_at >= start,
                Quotation.sent_at <= end,
            )
        )
        or 0
    )
    quotations_approved = (
        db.scalar(
            select(func.count(Quotation.id)).where(
                Quotation.status == "APPROVED",
                Quotation.decided_at.is_not(None),
                Quotation.decided_at >= start,
                Quotation.decided_at <= end,
            )
        )
        or 0
    )
    invoiced_period = db.scalar(
        select(func.coalesce(func.sum(Invoice.total), 0)).where(Invoice.issued_at >= start, Invoice.issued_at <= end)
    ) or 0
    collected_period = db.scalar(
        select(func.coalesce(func.sum(Payment.amount), 0)).where(
            Payment.status == "VERIFIED",
            Payment.verified_at.is_not(None),
            Payment.verified_at >= start,
            Payment.verified_at <= end,
        )
    ) or 0
    outstanding_ar = db.scalar(select(func.coalesce(func.sum(Invoice.balance_due), 0))) or 0
    low_stock_parts = len(
        [
            p
            for p in db.scalars(select(Part).where(Part.is_active.is_(True))).all()
            if (p.qty_on_hand - p.qty_reserved) <= p.min_level
        ]
    )
    inventory_valuation = db.scalar(
        select(func.coalesce(func.sum(Part.qty_on_hand * Part.buy_price), 0)).where(Part.is_active.is_(True))
    ) or 0
    appointments_requested = (
        db.scalar(
            select(func.count(Appointment.id)).where(
                Appointment.created_at >= start,
                Appointment.created_at <= end,
            )
        )
        or 0
    )

    return WeeklyKpiPack(
        generated_at=end,
        period_start=start,
        period_end=end,
        customers_total=int(customers_total),
        vehicles_total=int(vehicles_total),
        active_jobs=int(active_jobs),
        overdue_jobs=int(overdue_jobs),
        jobs_opened_period=int(jobs_opened),
        jobs_collected_period=int(jobs_collected),
        quotations_sent_period=int(quotations_sent),
        quotations_approved_period=int(quotations_approved),
        invoiced_period=_money(invoiced_period),
        collected_period=_money(collected_period),
        outstanding_ar=_money(outstanding_ar),
        low_stock_parts=int(low_stock_parts),
        inventory_valuation=_money(inventory_valuation),
        appointments_requested_period=int(appointments_requested),
    )


def operations_snapshot(db: Session) -> OperationsSnapshot:
    rows = db.execute(select(WorkOrder.status, func.count(WorkOrder.id)).group_by(WorkOrder.status)).all()
    by_status = [
        NamedCount(key=status, label=status.replace("_", " ").title(), count=int(count))
        for status, count in rows
    ]
    by_status.sort(key=lambda item: item.count, reverse=True)
    counts = {item.key: item.count for item in by_status}
    return OperationsSnapshot(
        jobs_by_status=by_status,
        wip_job_count=sum(counts.get(s, 0) for s in ACTIVE_STATUSES),
        awaiting_approval=counts.get("AWAITING_CUSTOMER_APPROVAL", 0),
        awaiting_parts=counts.get("AWAITING_PARTS", 0),
        ready_for_collection=counts.get("READY_FOR_COLLECTION", 0),
    )


def financial_snapshot(db: Session) -> FinancialSnapshot:
    invoiced_total = db.scalar(select(func.coalesce(func.sum(Invoice.total), 0))) or 0
    collected_total = db.scalar(select(func.coalesce(func.sum(Invoice.amount_paid), 0))) or 0
    outstanding_total = db.scalar(select(func.coalesce(func.sum(Invoice.balance_due), 0))) or 0
    paid_invoice_count = db.scalar(select(func.count(Invoice.id)).where(Invoice.status == "PAID")) or 0
    open_invoice_count = (
        db.scalar(select(func.count(Invoice.id)).where(Invoice.status.in_(["ISSUED", "PARTIAL"]))) or 0
    )

    mix = db.execute(
        select(InvoiceItem.line_type, func.coalesce(func.sum(InvoiceItem.line_total), 0)).group_by(InvoiceItem.line_type)
    ).all()
    mix_map = {str(line_type).upper(): _money(total) for line_type, total in mix}

    return FinancialSnapshot(
        invoiced_total=_money(invoiced_total),
        collected_total=_money(collected_total),
        outstanding_total=_money(outstanding_total),
        labour_invoiced=mix_map.get("LABOUR", Decimal("0.00")),
        parts_invoiced=mix_map.get("PART", Decimal("0.00")),
        other_invoiced=mix_map.get("OTHER", Decimal("0.00")),
        paid_invoice_count=int(paid_invoice_count),
        open_invoice_count=int(open_invoice_count),
    )


def inventory_snapshot(db: Session) -> InventorySnapshot:
    parts = db.scalars(select(Part).where(Part.is_active.is_(True))).all()
    valuation = sum((p.qty_on_hand * p.buy_price for p in parts), Decimal("0.00"))
    reserved_value = sum((p.qty_reserved * p.buy_price for p in parts), Decimal("0.00"))
    low_stock = [
        {
            "id": p.id,
            "sku": p.sku,
            "name": p.name,
            "qty_available": float(p.qty_on_hand - p.qty_reserved),
            "min_level": float(p.min_level),
        }
        for p in parts
        if (p.qty_on_hand - p.qty_reserved) <= p.min_level
    ]
    low_stock.sort(key=lambda row: row["qty_available"])
    return InventorySnapshot(
        parts_count=len(parts),
        valuation_at_buy=_money(valuation),
        low_stock=low_stock[:20],
        reserved_value=_money(reserved_value),
    )


def _day_key(dt: datetime) -> str:
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc).date().isoformat()


def daily_series(db: Session, *, days: int = 7, start_date: Optional[str] = None, end_date: Optional[str] = None) -> List[DaySeriesPoint]:
    start, end = _period_bounds(days, start_date=start_date, end_date=end_date)
    # Build day buckets in UTC calendar dates
    day_keys: List[str] = []
    cursor = start.astimezone(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    end_day = end.astimezone(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    while cursor <= end_day:
        day_keys.append(cursor.date().isoformat())
        cursor += timedelta(days=1)

    invoiced_map: Dict[str, Decimal] = {k: Decimal("0.00") for k in day_keys}
    collected_map: Dict[str, Decimal] = {k: Decimal("0.00") for k in day_keys}
    jobs_map: Dict[str, int] = {k: 0 for k in day_keys}

    invoices = db.scalars(select(Invoice).where(Invoice.issued_at >= start, Invoice.issued_at <= end)).all()
    for inv in invoices:
        key = _day_key(inv.issued_at)
        if key in invoiced_map:
            invoiced_map[key] += _money(inv.total)

    payments = db.scalars(
        select(Payment).where(
            Payment.status == "VERIFIED",
            Payment.verified_at.is_not(None),
            Payment.verified_at >= start,
            Payment.verified_at <= end,
        )
    ).all()
    for pay in payments:
        if not pay.verified_at:
            continue
        key = _day_key(pay.verified_at)
        if key in collected_map:
            collected_map[key] += _money(pay.amount)

    jobs = db.scalars(select(WorkOrder).where(WorkOrder.created_at >= start, WorkOrder.created_at <= end)).all()
    for job in jobs:
        key = _day_key(job.created_at)
        if key in jobs_map:
            jobs_map[key] += 1

    return [
        DaySeriesPoint(
            date=key,
            invoiced=_money(invoiced_map[key]),
            collected=_money(collected_map[key]),
            jobs_opened=jobs_map[key],
        )
        for key in day_keys
    ]


def payments_by_method(db: Session, *, days: int = 7, start_date: Optional[str] = None, end_date: Optional[str] = None) -> List[NamedAmount]:
    start, end = _period_bounds(days, start_date=start_date, end_date=end_date)
    rows = db.execute(
        select(Payment.method, func.coalesce(func.sum(Payment.amount), 0))
        .where(
            Payment.status == "VERIFIED",
            Payment.verified_at.is_not(None),
            Payment.verified_at >= start,
            Payment.verified_at <= end,
        )
        .group_by(Payment.method)
    ).all()
    out = [
        NamedAmount(key=str(method), label=str(method).replace("_", " ").title(), amount=_money(total))
        for method, total in rows
    ]
    out.sort(key=lambda row: row.amount, reverse=True)
    return out


def staff_reports(db: Session, *, days: int = 7, start_date: Optional[str] = None, end_date: Optional[str] = None) -> List[StaffReportRow]:
    start, end = _period_bounds(days, start_date=start_date, end_date=end_date)
    staff_users = db.scalars(
        select(User).options(selectinload(User.roles)).where(User.is_staff.is_(True), User.is_active.is_(True))
    ).all()
    if not staff_users:
        return []

    advised = {
        uid: int(count)
        for uid, count in db.execute(
            select(WorkOrder.advisor_id, func.count(WorkOrder.id))
            .where(
                WorkOrder.advisor_id.is_not(None),
                WorkOrder.created_at >= start,
                WorkOrder.created_at <= end,
            )
            .group_by(WorkOrder.advisor_id)
        ).all()
    }
    collected = {
        uid: int(count)
        for uid, count in db.execute(
            select(WorkOrder.advisor_id, func.count(WorkOrder.id))
            .where(
                WorkOrder.advisor_id.is_not(None),
                WorkOrder.status == "COLLECTED",
                WorkOrder.updated_at >= start,
                WorkOrder.updated_at <= end,
            )
            .group_by(WorkOrder.advisor_id)
        ).all()
    }
    invoices_created = {
        uid: int(count)
        for uid, count in db.execute(
            select(Invoice.created_by_id, func.count(Invoice.id))
            .where(
                Invoice.created_by_id.is_not(None),
                Invoice.issued_at >= start,
                Invoice.issued_at <= end,
            )
            .group_by(Invoice.created_by_id)
        ).all()
    }
    payments_agg = {
        uid: (_money(amount), int(count))
        for uid, amount, count in db.execute(
            select(
                Payment.received_by_id,
                func.coalesce(func.sum(Payment.amount), 0),
                func.count(Payment.id),
            )
            .where(
                Payment.received_by_id.is_not(None),
                Payment.status == "VERIFIED",
                Payment.verified_at.is_not(None),
                Payment.verified_at >= start,
                Payment.verified_at <= end,
            )
            .group_by(Payment.received_by_id)
        ).all()
    }
    audit_counts = {
        uid: int(count)
        for uid, count in db.execute(
            select(AuditLog.actor_user_id, func.count(AuditLog.id))
            .where(
                AuditLog.actor_user_id.is_not(None),
                AuditLog.created_at >= start,
                AuditLog.created_at <= end,
            )
            .group_by(AuditLog.actor_user_id)
        ).all()
    }

    rows: List[StaffReportRow] = []
    for user in staff_users:
        pay_amount, pay_count = payments_agg.get(user.id, (Decimal("0.00"), 0))
        rows.append(
            StaffReportRow(
                user_id=user.id,
                full_name=user.full_name,
                email=user.email,
                roles=sorted(role.code for role in user.roles),
                jobs_advised=advised.get(user.id, 0),
                jobs_collected=collected.get(user.id, 0),
                invoices_created=invoices_created.get(user.id, 0),
                payments_received_count=pay_count,
                payments_received_amount=_money(pay_amount),
                audit_actions=audit_counts.get(user.id, 0),
            )
        )
    rows.sort(
        key=lambda r: (
            r.payments_received_amount,
            r.jobs_advised,
            r.invoices_created,
            r.audit_actions,
        ),
        reverse=True,
    )
    return rows


def invoice_report(db: Session, *, days: int = 7, start_date: Optional[str] = None, end_date: Optional[str] = None, limit: int = 100) -> List[InvoiceReportRow]:
    start, end = _period_bounds(days, start_date=start_date, end_date=end_date)
    rows = db.scalars(
        select(Invoice)
        .options(
            selectinload(Invoice.customer),
            selectinload(Invoice.work_order).selectinload(WorkOrder.vehicle),
            selectinload(Invoice.created_by),
        )
        .where(Invoice.issued_at >= start, Invoice.issued_at <= end)
        .order_by(Invoice.issued_at.desc())
        .limit(limit)
    ).all()
    out: List[InvoiceReportRow] = []
    for inv in rows:
        vehicle_reg = None
        job_card = None
        if inv.work_order:
            job_card = inv.work_order.job_card_number
            if inv.work_order.vehicle:
                vehicle_reg = inv.work_order.vehicle.registration_number
        out.append(
            InvoiceReportRow(
                id=inv.id,
                invoice_number=inv.invoice_number,
                customer_name=inv.customer.full_name if inv.customer else None,
                job_card_number=job_card,
                vehicle_registration=vehicle_reg,
                status=inv.status,
                total=_money(inv.total),
                amount_paid=_money(inv.amount_paid),
                balance_due=_money(inv.balance_due),
                issued_at=inv.issued_at,
                created_by_name=inv.created_by.full_name if inv.created_by else None,
            )
        )
    return out


def payment_report(db: Session, *, days: int = 7, start_date: Optional[str] = None, end_date: Optional[str] = None, limit: int = 100) -> List[PaymentReportRow]:
    start, end = _period_bounds(days, start_date=start_date, end_date=end_date)
    rows = db.scalars(
        select(Payment)
        .options(selectinload(Payment.invoice), selectinload(Payment.received_by))
        .where(Payment.created_at >= start, Payment.created_at <= end)
        .order_by(Payment.id.desc())
        .limit(limit)
    ).all()
    return [
        PaymentReportRow(
            id=row.id,
            invoice_number=row.invoice.invoice_number if row.invoice else None,
            method=row.method,
            status=row.status,
            amount=_money(row.amount),
            reference=row.reference or row.provider_receipt,
            received_by_name=row.received_by.full_name if row.received_by else None,
            verified_at=row.verified_at,
            created_at=row.created_at,
        )
        for row in rows
    ]


def analytics_bundle(db: Session, *, days: int = 7, start_date: Optional[str] = None, end_date: Optional[str] = None) -> AnalyticsBundle:
    return AnalyticsBundle(
        weekly=weekly_kpi_pack(db, days=days, start_date=start_date, end_date=end_date),
        operations=operations_snapshot(db),
        financial=financial_snapshot(db),
        inventory=inventory_snapshot(db),
        series=daily_series(db, days=days, start_date=start_date, end_date=end_date),
        staff=staff_reports(db, days=days, start_date=start_date, end_date=end_date),
        payments_by_method=payments_by_method(db, days=days, start_date=start_date, end_date=end_date),
        invoices=invoice_report(db, days=days, start_date=start_date, end_date=end_date),
        payments=payment_report(db, days=days, start_date=start_date, end_date=end_date),
    )


def _audit_out(row: AuditLog, actors: Dict[int, User]) -> AuditLogOut:
    actor = actors.get(row.actor_user_id) if row.actor_user_id else None
    return AuditLogOut(
        id=row.id,
        actor_user_id=row.actor_user_id,
        actor_name=actor.full_name if actor else None,
        actor_email=actor.email if actor else None,
        action=row.action,
        entity_type=row.entity_type,
        entity_id=row.entity_id,
        summary=row.summary,
        ip_address=row.ip_address,
        created_at=row.created_at,
    )


def list_audit_logs(
    db: Session,
    *,
    page: int = 1,
    page_size: int = 50,
    action: Optional[str] = None,
    actor: Optional[str] = None,
    entity_type: Optional[str] = None,
) -> AuditLogListOut:
    stmt = select(AuditLog)
    count_stmt = select(func.count(AuditLog.id))
    if action:
        term = f"%{action.strip()}%"
        stmt = stmt.where(or_(AuditLog.action.ilike(term), AuditLog.summary.ilike(term)))
        count_stmt = count_stmt.where(or_(AuditLog.action.ilike(term), AuditLog.summary.ilike(term)))
    if entity_type:
        stmt = stmt.where(AuditLog.entity_type.ilike(entity_type.strip()))
        count_stmt = count_stmt.where(AuditLog.entity_type.ilike(entity_type.strip()))
    if actor:
        actor_term = f"%{actor.strip()}%"
        actor_ids = db.scalars(
            select(User.id).where(or_(User.full_name.ilike(actor_term), User.email.ilike(actor_term)))
        ).all()
        if not actor_ids:
            return AuditLogListOut(items=[], total=0, page=page, page_size=page_size)
        stmt = stmt.where(AuditLog.actor_user_id.in_(actor_ids))
        count_stmt = count_stmt.where(AuditLog.actor_user_id.in_(actor_ids))

    total = db.scalar(count_stmt) or 0
    rows = db.scalars(stmt.order_by(AuditLog.id.desc()).offset((page - 1) * page_size).limit(page_size)).all()
    actor_ids = {row.actor_user_id for row in rows if row.actor_user_id}
    actors: Dict[int, User] = {}
    if actor_ids:
        users = db.scalars(select(User).where(User.id.in_(actor_ids))).all()
        actors = {user.id: user for user in users}
    items = [_audit_out(row, actors) for row in rows]
    return AuditLogListOut(items=items, total=int(total), page=page, page_size=page_size)


def get_audit_log(db: Session, audit_id: int) -> AuditLogOut:
    row = db.get(AuditLog, audit_id)
    if not row:
        raise NotFoundError("Audit event not found")
    actors: Dict[int, User] = {}
    if row.actor_user_id:
        user = db.get(User, row.actor_user_id)
        if user:
            actors[user.id] = user
    return _audit_out(row, actors)


def export_finance_csv(db: Session, *, days: int = 7, start_date: Optional[str] = None, end_date: Optional[str] = None) -> str:
    invoices = invoice_report(db, days=days, start_date=start_date, end_date=end_date, limit=500)
    payments = payment_report(db, days=days, start_date=start_date, end_date=end_date, limit=500)
    lines = [
        "section,id,reference,customer_or_method,status,amount,balance_due,when,staff",
    ]
    for inv in invoices:
        lines.append(
            ",".join(
                [
                    "invoice",
                    str(inv.id),
                    _csv(inv.invoice_number),
                    _csv(inv.customer_name or ""),
                    _csv(inv.status),
                    str(inv.total),
                    str(inv.balance_due),
                    inv.issued_at.isoformat(),
                    _csv(inv.created_by_name or ""),
                ]
            )
        )
    for pay in payments:
        lines.append(
            ",".join(
                [
                    "payment",
                    str(pay.id),
                    _csv(pay.invoice_number or pay.reference or ""),
                    _csv(pay.method),
                    _csv(pay.status),
                    str(pay.amount),
                    "",
                    (pay.verified_at or pay.created_at).isoformat(),
                    _csv(pay.received_by_name or ""),
                ]
            )
        )
    return "\n".join(lines) + "\n"


def export_staff_csv(db: Session, *, days: int = 7, start_date: Optional[str] = None, end_date: Optional[str] = None) -> str:
    rows = staff_reports(db, days=days, start_date=start_date, end_date=end_date)
    lines = [
        "user_id,full_name,email,roles,jobs_advised,jobs_collected,invoices_created,payments_count,payments_amount,audit_actions",
    ]
    for row in rows:
        lines.append(
            ",".join(
                [
                    str(row.user_id),
                    _csv(row.full_name),
                    _csv(row.email),
                    _csv("|".join(row.roles)),
                    str(row.jobs_advised),
                    str(row.jobs_collected),
                    str(row.invoices_created),
                    str(row.payments_received_count),
                    str(row.payments_received_amount),
                    str(row.audit_actions),
                ]
            )
        )
    return "\n".join(lines) + "\n"


def export_audit_csv(
    db: Session,
    *,
    action: Optional[str] = None,
    actor: Optional[str] = None,
    entity_type: Optional[str] = None,
) -> str:
    data = list_audit_logs(db, page=1, page_size=500, action=action, actor=actor, entity_type=entity_type)
    lines = ["id,when,actor,email,action,entity_type,entity_id,summary,ip"]
    for row in data.items:
        lines.append(
            ",".join(
                [
                    str(row.id),
                    row.created_at.isoformat(),
                    _csv(row.actor_name or "System"),
                    _csv(row.actor_email or ""),
                    _csv(row.action),
                    _csv(row.entity_type or ""),
                    _csv(row.entity_id or ""),
                    _csv(row.summary or ""),
                    _csv(row.ip_address or ""),
                ]
            )
        )
    return "\n".join(lines) + "\n"


def _csv(value: str) -> str:
    text = value.replace('"', '""')
    if any(ch in text for ch in [",", '"', "\n"]):
        return f'"{text}"'
    return text
