from datetime import datetime
from decimal import Decimal
from typing import List, Optional

from pydantic import BaseModel, Field

from app.schemas.common import ORMModel


class InvoiceItemIn(BaseModel):
    line_type: str = Field(default="LABOUR", max_length=20)
    description: str = Field(min_length=2, max_length=500)
    quantity: Decimal = Field(default=Decimal("1.00"), gt=0)
    unit_price: Decimal = Field(default=Decimal("0.00"), ge=0)
    tax_rate: Decimal = Field(default=Decimal("16.00"), ge=0, le=100)
    quotation_item_id: Optional[int] = None
    sort_order: int = 0


class InvoiceCreate(BaseModel):
    work_order_id: int
    quotation_id: Optional[int] = None
    notes: Optional[str] = Field(default=None, max_length=2000)
    discount_amount: Decimal = Field(default=Decimal("0.00"), ge=0)
    items: Optional[List[InvoiceItemIn]] = None


class InvoiceItemOut(ORMModel):
    id: int
    line_type: str
    description: str
    quantity: Decimal
    unit_price: Decimal
    tax_rate: Decimal
    line_total: Decimal
    sort_order: int
    quotation_item_id: Optional[int] = None


class PaymentAttemptOut(ORMModel):
    id: int
    provider: str
    status: str
    checkout_request_id: Optional[str] = None
    merchant_request_id: Optional[str] = None
    result_code: Optional[str] = None
    result_desc: Optional[str] = None
    created_at: datetime


class PaymentOut(ORMModel):
    id: int
    invoice_id: int
    method: str
    status: str
    amount: Decimal
    currency: str
    phone: Optional[str] = None
    reference: Optional[str] = None
    provider_receipt: Optional[str] = None
    notes: Optional[str] = None
    verified_at: Optional[datetime] = None
    created_at: datetime
    attempts: List[PaymentAttemptOut] = []


class InvoiceOut(ORMModel):
    id: int
    invoice_number: str
    work_order_id: int
    customer_id: int
    quotation_id: Optional[int] = None
    status: str
    currency: str
    subtotal: Decimal
    tax_amount: Decimal
    discount_amount: Decimal
    total: Decimal
    amount_paid: Decimal
    balance_due: Decimal
    notes: Optional[str] = None
    issued_at: datetime
    due_at: Optional[datetime] = None
    paid_at: Optional[datetime] = None
    created_at: datetime
    job_card_number: Optional[str] = None
    customer_name: Optional[str] = None
    customer_phone: Optional[str] = None
    vehicle_registration: Optional[str] = None
    items: List[InvoiceItemOut] = []
    payments: List[PaymentOut] = []


class InvoiceListOut(BaseModel):
    items: List[InvoiceOut]
    total: int


class CashPaymentIn(BaseModel):
    amount: Optional[Decimal] = Field(default=None, gt=0)
    amount_tendered: Optional[Decimal] = Field(default=None, ge=0)
    method: str = Field(default="CASH", pattern="^(CASH|BANK_TRANSFER|CARD)$")
    reference: Optional[str] = Field(default=None, max_length=100)
    notes: Optional[str] = Field(default=None, max_length=1000)


class CashPaymentOut(BaseModel):
    payment: PaymentOut
    invoice: InvoiceOut
    amount_tendered: Optional[Decimal] = None
    change_due: Decimal = Decimal("0.00")


class MpesaStkIn(BaseModel):
    amount: Optional[Decimal] = Field(default=None, gt=0)
    phone: str = Field(min_length=9, max_length=20)


class MpesaSimulateIn(BaseModel):
    success: bool = True
    result_desc: Optional[str] = "The service request is processed successfully."


class PosQuoteLineOut(BaseModel):
    quotation_item_id: Optional[int] = None
    line_type: str
    description: str
    quantity: Decimal
    unit_price: Decimal
    tax_rate: Decimal
    line_total: Decimal


class PosLookupOut(BaseModel):
    work_order_id: int
    job_card_number: str
    status: str
    customer_id: int
    customer_name: str
    customer_phone: Optional[str] = None
    vehicle_registration: Optional[str] = None
    vehicle_label: Optional[str] = None
    quotation_id: Optional[int] = None
    quotation_number: Optional[str] = None
    discount_amount: Decimal = Decimal("0.00")
    lines: List[PosQuoteLineOut] = []
    open_invoice: Optional[InvoiceOut] = None
    can_invoice: bool = False
    message: Optional[str] = None


class RevenueReportOut(BaseModel):
    currency: str
    invoice_count: int
    invoiced_total: Decimal
    collected_total: Decimal
    outstanding_total: Decimal
    paid_invoice_count: int
