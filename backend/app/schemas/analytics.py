from datetime import datetime
from decimal import Decimal
from typing import Dict, List, Optional

from pydantic import BaseModel

from app.schemas.common import ORMModel


class NamedCount(BaseModel):
    key: str
    label: str
    count: int


class NamedAmount(BaseModel):
    key: str
    label: str
    amount: Decimal


class WeeklyKpiPack(BaseModel):
    generated_at: datetime
    period_start: datetime
    period_end: datetime
    currency: str = "KES"
    customers_total: int
    vehicles_total: int
    active_jobs: int
    overdue_jobs: int
    jobs_opened_period: int
    jobs_collected_period: int
    quotations_sent_period: int
    quotations_approved_period: int
    invoiced_period: Decimal
    collected_period: Decimal
    outstanding_ar: Decimal
    low_stock_parts: int
    inventory_valuation: Decimal
    appointments_requested_period: int


class OperationsSnapshot(BaseModel):
    jobs_by_status: List[NamedCount]
    wip_job_count: int
    awaiting_approval: int
    awaiting_parts: int
    ready_for_collection: int


class FinancialSnapshot(BaseModel):
    currency: str = "KES"
    invoiced_total: Decimal
    collected_total: Decimal
    outstanding_total: Decimal
    labour_invoiced: Decimal
    parts_invoiced: Decimal
    other_invoiced: Decimal
    paid_invoice_count: int
    open_invoice_count: int


class InventorySnapshot(BaseModel):
    parts_count: int
    valuation_at_buy: Decimal
    low_stock: List[Dict[str, object]]
    reserved_value: Decimal


class AuditLogOut(ORMModel):
    id: int
    actor_user_id: Optional[int] = None
    actor_name: Optional[str] = None
    action: str
    entity_type: Optional[str] = None
    entity_id: Optional[str] = None
    summary: Optional[str] = None
    ip_address: Optional[str] = None
    created_at: datetime


class AuditLogListOut(BaseModel):
    items: List[AuditLogOut]
    total: int


class AnalyticsBundle(BaseModel):
    weekly: WeeklyKpiPack
    operations: OperationsSnapshot
    financial: FinancialSnapshot
    inventory: InventorySnapshot
