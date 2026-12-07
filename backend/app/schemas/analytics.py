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
    actor_email: Optional[str] = None
    action: str
    entity_type: Optional[str] = None
    entity_id: Optional[str] = None
    summary: Optional[str] = None
    ip_address: Optional[str] = None
    created_at: datetime


class AuditLogListOut(BaseModel):
    items: List[AuditLogOut]
    total: int
    page: int = 1
    page_size: int = 50


class DaySeriesPoint(BaseModel):
    date: str
    invoiced: Decimal
    collected: Decimal
    jobs_opened: int


class StaffReportRow(BaseModel):
    user_id: int
    full_name: str
    email: str
    roles: List[str] = []
    jobs_advised: int = 0
    jobs_collected: int = 0
    invoices_created: int = 0
    payments_received_count: int = 0
    payments_received_amount: Decimal = Decimal("0.00")
    audit_actions: int = 0


class InvoiceReportRow(BaseModel):
    id: int
    invoice_number: str
    customer_name: Optional[str] = None
    job_card_number: Optional[str] = None
    vehicle_registration: Optional[str] = None
    status: str
    total: Decimal
    amount_paid: Decimal
    balance_due: Decimal
    issued_at: datetime
    created_by_name: Optional[str] = None


class PaymentReportRow(BaseModel):
    id: int
    invoice_number: Optional[str] = None
    method: str
    status: str
    amount: Decimal
    reference: Optional[str] = None
    received_by_name: Optional[str] = None
    verified_at: Optional[datetime] = None
    created_at: datetime


class AnalyticsBundle(BaseModel):
    weekly: WeeklyKpiPack
    operations: OperationsSnapshot
    financial: FinancialSnapshot
    inventory: InventorySnapshot
    series: List[DaySeriesPoint] = []
    staff: List[StaffReportRow] = []
    payments_by_method: List[NamedAmount] = []
    invoices: List[InvoiceReportRow] = []
    payments: List[PaymentReportRow] = []
