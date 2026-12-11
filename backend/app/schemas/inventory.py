from datetime import datetime
from decimal import Decimal
from typing import List, Optional

from pydantic import BaseModel, Field

from app.schemas.common import ORMModel


class SupplierCreate(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    contact_name: Optional[str] = Field(default=None, max_length=120)
    phone: Optional[str] = Field(default=None, max_length=30)
    email: Optional[str] = Field(default=None, max_length=255)
    city: Optional[str] = Field(default=None, max_length=100)
    notes: Optional[str] = Field(default=None, max_length=2000)
    reliability_score: Optional[int] = Field(default=None, ge=1, le=5)


class SupplierUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=200)
    contact_name: Optional[str] = Field(default=None, max_length=120)
    phone: Optional[str] = Field(default=None, max_length=30)
    email: Optional[str] = Field(default=None, max_length=255)
    city: Optional[str] = Field(default=None, max_length=100)
    notes: Optional[str] = Field(default=None, max_length=2000)
    reliability_score: Optional[int] = Field(default=None, ge=1, le=5)
    is_active: Optional[bool] = None


class SupplierOut(ORMModel):
    id: int
    name: str
    contact_name: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    city: Optional[str] = None
    notes: Optional[str] = None
    reliability_score: Optional[int] = None
    is_active: bool
    created_at: datetime
    updated_at: datetime


class SupplierListOut(BaseModel):
    items: List[SupplierOut]
    total: int


class PartCreate(BaseModel):
    sku: str = Field(min_length=2, max_length=60)
    name: str = Field(min_length=2, max_length=200)
    description: Optional[str] = Field(default=None, max_length=2000)
    brand: Optional[str] = Field(default=None, max_length=100)
    category: Optional[str] = Field(default=None, max_length=80)
    item_kind: str = Field(default="PART", pattern="^(PART|TOOL|MACHINERY)$")
    operational_status: Optional[str] = Field(
        default=None,
        pattern="^(IN_SERVICE|MAINTENANCE|OUT_OF_SERVICE|RETIRED)$",
    )
    unit: str = Field(default="pcs", max_length=20)
    buy_price: Decimal = Field(default=Decimal("0.00"), ge=0)
    sell_price: Decimal = Field(default=Decimal("0.00"), ge=0)
    min_level: Decimal = Field(default=Decimal("0.00"), ge=0)
    preferred_supplier_id: Optional[int] = None
    opening_qty: Decimal = Field(default=Decimal("0.00"), ge=0)


class PartUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=200)
    description: Optional[str] = Field(default=None, max_length=2000)
    brand: Optional[str] = Field(default=None, max_length=100)
    category: Optional[str] = Field(default=None, max_length=80)
    item_kind: Optional[str] = Field(default=None, pattern="^(PART|TOOL|MACHINERY)$")
    operational_status: Optional[str] = Field(
        default=None,
        pattern="^(IN_SERVICE|MAINTENANCE|OUT_OF_SERVICE|RETIRED)$",
    )
    unit: Optional[str] = Field(default=None, max_length=20)
    buy_price: Optional[Decimal] = Field(default=None, ge=0)
    sell_price: Optional[Decimal] = Field(default=None, ge=0)
    min_level: Optional[Decimal] = Field(default=None, ge=0)
    preferred_supplier_id: Optional[int] = None
    is_active: Optional[bool] = None


class PartOut(ORMModel):
    id: int
    sku: str
    name: str
    description: Optional[str] = None
    brand: Optional[str] = None
    category: Optional[str] = None
    item_kind: str = "PART"
    operational_status: Optional[str] = None
    unit: str
    buy_price: Decimal
    sell_price: Decimal
    qty_on_hand: Decimal
    qty_reserved: Decimal
    qty_available: Decimal
    min_level: Decimal
    preferred_supplier_id: Optional[int] = None
    preferred_supplier_name: Optional[str] = None
    is_active: bool
    is_low_stock: bool = False
    created_at: datetime
    updated_at: datetime


class PartListOut(BaseModel):
    items: List[PartOut]
    total: int


class StockAdjustIn(BaseModel):
    quantity: Decimal
    notes: Optional[str] = Field(default=None, max_length=1000)
    unit_cost: Optional[Decimal] = Field(default=None, ge=0)


class StockMovementOut(ORMModel):
    id: int
    part_id: int
    movement_type: str
    quantity: Decimal
    unit_cost: Optional[Decimal] = None
    reference_type: Optional[str] = None
    reference_id: Optional[str] = None
    notes: Optional[str] = None
    created_by_id: Optional[int] = None
    created_at: datetime
    part_sku: Optional[str] = None
    part_name: Optional[str] = None


class ReservationCreate(BaseModel):
    part_id: int
    quantity: Decimal = Field(gt=0)
    notes: Optional[str] = Field(default=None, max_length=1000)


class ReservationIssueIn(BaseModel):
    quantity: Optional[Decimal] = Field(default=None, gt=0)


class ReservationOut(ORMModel):
    id: int
    part_id: int
    work_order_id: int
    quantity: Decimal
    qty_issued: Decimal
    qty_outstanding: Decimal
    status: str
    notes: Optional[str] = None
    created_at: datetime
    part_sku: Optional[str] = None
    part_name: Optional[str] = None
    job_card_number: Optional[str] = None


class ReservationListOut(BaseModel):
    items: List[ReservationOut]


class PurchaseOrderItemIn(BaseModel):
    part_id: int
    quantity_ordered: Decimal = Field(gt=0)
    unit_cost: Decimal = Field(ge=0)
    description: Optional[str] = Field(default=None, max_length=255)


class PurchaseOrderCreate(BaseModel):
    supplier_id: int
    notes: Optional[str] = Field(default=None, max_length=2000)
    expected_at: Optional[datetime] = None
    items: List[PurchaseOrderItemIn] = Field(min_length=1)


class PurchaseOrderItemOut(ORMModel):
    id: int
    part_id: int
    description: str
    quantity_ordered: Decimal
    quantity_received: Decimal
    unit_cost: Decimal
    line_total: Decimal
    part_sku: Optional[str] = None
    part_name: Optional[str] = None


class PurchaseOrderOut(ORMModel):
    id: int
    po_number: str
    supplier_id: int
    status: str
    currency: str
    notes: Optional[str] = None
    ordered_at: Optional[datetime] = None
    expected_at: Optional[datetime] = None
    created_by_id: Optional[int] = None
    subtotal: Decimal
    total: Decimal
    created_at: datetime
    updated_at: datetime
    supplier_name: Optional[str] = None
    items: List[PurchaseOrderItemOut] = []


class PurchaseOrderListOut(BaseModel):
    items: List[PurchaseOrderOut]
    total: int


class GoodsReceiptLineIn(BaseModel):
    purchase_order_item_id: int
    quantity_received: Decimal = Field(gt=0)


class GoodsReceiptCreate(BaseModel):
    notes: Optional[str] = Field(default=None, max_length=2000)
    items: List[GoodsReceiptLineIn] = Field(min_length=1)


class GoodsReceiptItemOut(ORMModel):
    id: int
    purchase_order_item_id: int
    part_id: int
    quantity_received: Decimal
    unit_cost: Decimal


class GoodsReceiptOut(ORMModel):
    id: int
    grn_number: str
    purchase_order_id: int
    received_at: datetime
    notes: Optional[str] = None
    received_by_id: Optional[int] = None
    items: List[GoodsReceiptItemOut] = []
