from datetime import datetime
from decimal import Decimal
from typing import List, Optional

from pydantic import BaseModel, Field

from app.schemas.common import ORMModel


class QuotationItemIn(BaseModel):
    line_type: str = Field(default="LABOUR", max_length=20)
    description: str = Field(min_length=2, max_length=500)
    quantity: Decimal = Field(default=Decimal("1.00"), gt=0)
    unit_price: Decimal = Field(default=Decimal("0.00"), ge=0)
    tax_rate: Decimal = Field(default=Decimal("16.00"), ge=0, le=100)
    sort_order: int = Field(default=0, ge=0)
    is_optional: bool = False


class QuotationCreate(BaseModel):
    notes: Optional[str] = Field(default=None, max_length=4000)
    customer_message: Optional[str] = Field(default=None, max_length=2000)
    discount_amount: Decimal = Field(default=Decimal("0.00"), ge=0)
    currency: str = Field(default="KES", min_length=3, max_length=3)
    items: List[QuotationItemIn] = Field(min_length=1)


class QuotationUpdate(BaseModel):
    notes: Optional[str] = Field(default=None, max_length=4000)
    customer_message: Optional[str] = Field(default=None, max_length=2000)
    discount_amount: Optional[Decimal] = Field(default=None, ge=0)
    items: Optional[List[QuotationItemIn]] = None


class QuotationDecisionIn(BaseModel):
    decision: str = Field(pattern="^(APPROVED|REJECTED)$")
    comment: Optional[str] = Field(default=None, max_length=2000)


class QuotationItemOut(ORMModel):
    id: int
    line_type: str
    description: str
    quantity: Decimal
    unit_price: Decimal
    tax_rate: Decimal
    line_total: Decimal
    sort_order: int
    is_optional: bool


class QuotationApprovalOut(ORMModel):
    id: int
    decision: str
    channel: str
    comment: Optional[str] = None
    decided_by_user_id: Optional[int] = None
    created_at: datetime


class QuotationOut(ORMModel):
    id: int
    work_order_id: int
    quotation_number: str
    version: int
    status: str
    currency: str
    notes: Optional[str] = None
    customer_message: Optional[str] = None
    valid_until: Optional[datetime] = None
    subtotal: Decimal
    tax_amount: Decimal
    discount_amount: Decimal
    total: Decimal
    created_by_id: Optional[int] = None
    sent_at: Optional[datetime] = None
    decided_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
    job_card_number: Optional[str] = None
    customer_name: Optional[str] = None
    vehicle_registration: Optional[str] = None
    items: List[QuotationItemOut] = []
    approvals: List[QuotationApprovalOut] = []


class QuotationListOut(BaseModel):
    items: List[QuotationOut]
