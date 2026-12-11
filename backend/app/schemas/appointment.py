from datetime import date, datetime, time
from typing import List, Optional

from pydantic import BaseModel, EmailStr, Field

from app.schemas.common import ORMModel


class AppointmentCreate(BaseModel):
    customer_id: int
    vehicle_id: Optional[int] = None
    availability_slot_id: Optional[int] = None
    scheduled_start: datetime
    scheduled_end: Optional[datetime] = None
    service_category: Optional[str] = Field(default=None, max_length=80)
    notes: Optional[str] = Field(default=None, max_length=2000)
    customer_notes: Optional[str] = Field(default=None, max_length=2000)
    status: str = Field(default="CONFIRMED", max_length=30)


class AppointmentRequest(BaseModel):
    availability_slot_id: int
    vehicle_id: Optional[int] = None
    service_category: Optional[str] = Field(default=None, max_length=80)
    customer_notes: Optional[str] = Field(default=None, max_length=2000)


class GuestAppointmentRequest(BaseModel):
    """Book without creating a customer login account."""

    availability_slot_id: int
    full_name: str = Field(min_length=2, max_length=160)
    email: EmailStr
    phone: str = Field(min_length=9, max_length=30)
    vehicle_registration: Optional[str] = Field(default=None, max_length=40)
    vehicle_make: Optional[str] = Field(default=None, max_length=80)
    vehicle_model: Optional[str] = Field(default=None, max_length=80)
    service_category: Optional[str] = Field(default=None, max_length=80)
    customer_notes: Optional[str] = Field(default=None, max_length=2000)


class AppointmentStatusUpdate(BaseModel):
    status: str = Field(max_length=30)
    notes: Optional[str] = Field(default=None, max_length=2000)


class AppointmentOut(ORMModel):
    id: int
    customer_id: int
    vehicle_id: Optional[int] = None
    availability_slot_id: Optional[int] = None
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
    slot_label: Optional[str] = None


class AppointmentListOut(BaseModel):
    items: List[AppointmentOut]
    total: int


class AvailabilitySlotCreate(BaseModel):
    starts_at: datetime
    ends_at: datetime
    capacity: int = Field(default=2, ge=1, le=20)
    service_category: Optional[str] = Field(default=None, max_length=80)
    label: Optional[str] = Field(default=None, max_length=120)
    notes: Optional[str] = Field(default=None, max_length=1000)


class AvailabilitySlotBulkCreate(BaseModel):
    """Generate queue slots for a calendar day."""

    day: date
    start_time: time = Field(default=time(8, 0))
    end_time: time = Field(default=time(17, 0))
    slot_minutes: int = Field(default=60, ge=30, le=240)
    capacity: int = Field(default=2, ge=1, le=20)
    service_category: Optional[str] = Field(default=None, max_length=80)
    label_prefix: Optional[str] = Field(default="Bay queue", max_length=80)


class AvailabilitySlotUpdate(BaseModel):
    capacity: Optional[int] = Field(default=None, ge=1, le=20)
    status: Optional[str] = Field(default=None, pattern="^(OPEN|CLOSED)$")
    label: Optional[str] = Field(default=None, max_length=120)
    notes: Optional[str] = Field(default=None, max_length=1000)
    service_category: Optional[str] = Field(default=None, max_length=80)


class AvailabilitySlotOut(ORMModel):
    id: int
    starts_at: datetime
    ends_at: datetime
    capacity: int
    booked_count: int
    remaining: int
    service_category: Optional[str] = None
    status: str
    label: Optional[str] = None
    notes: Optional[str] = None
    created_at: datetime
    is_bookable: bool = True


class AvailabilitySlotListOut(BaseModel):
    items: List[AvailabilitySlotOut]
    total: int
