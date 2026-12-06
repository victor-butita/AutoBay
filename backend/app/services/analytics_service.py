from datetime import datetime, timedelta, timezone
from decimal import Decimal, ROUND_HALF_UP
from typing import List, Optional, Tuple, Union

from sqlalchemy import func, select
from sqlalchemy.orm import Session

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
    FinancialSnapshot,
    InventorySnapshot,
    NamedCount,
    OperationsSnapshot,
    WeeklyKpiPack,
)
from app.services.work_order_service import BOARD_COLUMNS

MONEY = Decimal("0.01")
ACTIVE_STATUSES = set(BOARD_COLUMNS)


def _money(value: Union[Decimal, float, int]) -> Decimal:
    return Decimal(str(value)).quantize(MONEY, rounding=ROUND_HALF_UP)


def _period_bounds(days: int = 7) -> Tuple[datetime, datetime]:
    end = datetime.now(timezone.utc)
    start = end - timedelta(days=days)
    return start, end


def weekly_kpi_pack(db: Session, *, days: int = 7) -> WeeklyKpiPack:
    start, end = _period_bounds(days)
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


def analytics_bundle(db: Session, *, days: int = 7) -> AnalyticsBundle:
    return AnalyticsBundle(
        weekly=weekly_kpi_pack(db, days=days),
        operations=operations_snapshot(db),
        financial=financial_snapshot(db),
        inventory=inventory_snapshot(db),
    )


def list_audit_logs(
    db: Session,
    *,
    page: int = 1,
    page_size: int = 50,
    action: Optional[str] = None,
) -> AuditLogListOut:
    stmt = select(AuditLog)
    count_stmt = select(func.count(AuditLog.id))
    if action:
        stmt = stmt.where(AuditLog.action.ilike(f"%{action.strip()}%"))
        count_stmt = count_stmt.where(AuditLog.action.ilike(f"%{action.strip()}%"))
    total = db.scalar(count_stmt) or 0
    rows = db.scalars(stmt.order_by(AuditLog.id.desc()).offset((page - 1) * page_size).limit(page_size)).all()
    actor_ids = {row.actor_user_id for row in rows if row.actor_user_id}
    actors = {}
    if actor_ids:
        users = db.scalars(select(User).where(User.id.in_(actor_ids))).all()
        actors = {user.id: user.full_name for user in users}
    items: List[AuditLogOut] = [
        AuditLogOut(
            id=row.id,
            actor_user_id=row.actor_user_id,
            actor_name=actors.get(row.actor_user_id) if row.actor_user_id else None,
            action=row.action,
            entity_type=row.entity_type,
            entity_id=row.entity_id,
            summary=row.summary,
            ip_address=row.ip_address,
            created_at=row.created_at,
        )
        for row in rows
    ]
    return AuditLogListOut(items=items, total=int(total))
