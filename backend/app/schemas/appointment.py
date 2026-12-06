from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field

from app.schemas.common import ORMModel


class AppointmentCreate(BaseModel):
    customer_id: int
    vehicle_id: Optional[int] = None
    scheduled_start: datetime
    scheduled_end: Optional[datetime] = None
    service_category: Optional[str] = Field(default=None, max_length=80)
    notes: Optional[str] = Field(default=None, max_length=2000)
    customer_notes: Optional[str] = Field(default=None, max_length=2000)
    status: str = Field(default="CONFIRMED", max_length=30)


class AppointmentRequest(BaseModel):
    vehicle_id: Optional[int] = None
    scheduled_start: datetime
    service_category: Optional[str] = Field(default=None, max_length=80)
    customer_notes: Optional[str] = Field(default=None, max_length=2000)


class AppointmentStatusUpdate(BaseModel):
    status: str = Field(max_length=30)
    notes: Optional[str] = Field(default=None, max_length=2000)


class AppointmentOut(ORMModel):
    id: int
    customer_id: int
    vehicle_id: Optional[int] = None
    scheduled_start: datetime
    scheduled_end: Optional[datetime] = None
    status: str
    service_category: Optional[str] = None
    notes: Optional[str] = None
    customer_notes: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    customer_name: Optional[str] = None
    vehicle_registration: Optional[str] = None


class AppointmentListOut(BaseModel):
    items: List[AppointmentOut]
    total: int
