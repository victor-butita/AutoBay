from datetime import date, datetime
from typing import List, Optional

from pydantic import BaseModel, Field

from app.schemas.common import ORMModel


class VehicleCreate(BaseModel):
    customer_id: int
    registration_number: str = Field(min_length=3, max_length=20)
    make: str = Field(min_length=1, max_length=80)
    model: str = Field(min_length=1, max_length=80)
    year: Optional[int] = Field(default=None, ge=1950, le=2100)
    colour: Optional[str] = Field(default=None, max_length=50)
    vin: Optional[str] = Field(default=None, max_length=50)
    engine_number: Optional[str] = Field(default=None, max_length=50)
    fuel_type: Optional[str] = Field(default=None, max_length=30)
    transmission: Optional[str] = Field(default=None, max_length=30)
    current_mileage: Optional[int] = Field(default=None, ge=0)
    insurance_expiry: Optional[date] = None
    notes: Optional[str] = None


class VehicleUpdate(BaseModel):
    customer_id: Optional[int] = None
    registration_number: Optional[str] = Field(default=None, min_length=3, max_length=20)
    make: Optional[str] = Field(default=None, min_length=1, max_length=80)
    model: Optional[str] = Field(default=None, min_length=1, max_length=80)
    year: Optional[int] = Field(default=None, ge=1950, le=2100)
    colour: Optional[str] = Field(default=None, max_length=50)
    vin: Optional[str] = Field(default=None, max_length=50)
    engine_number: Optional[str] = Field(default=None, max_length=50)
    fuel_type: Optional[str] = Field(default=None, max_length=30)
    transmission: Optional[str] = Field(default=None, max_length=30)
    current_mileage: Optional[int] = Field(default=None, ge=0)
    insurance_expiry: Optional[date] = None
    notes: Optional[str] = None
    is_active: Optional[bool] = None


class VehicleOut(ORMModel):
    id: int
    customer_id: int
    registration_number: str
    make: str
    model: str
    year: Optional[int] = None
    colour: Optional[str] = None
    vin: Optional[str] = None
    engine_number: Optional[str] = None
    fuel_type: Optional[str] = None
    transmission: Optional[str] = None
    current_mileage: Optional[int] = None
    insurance_expiry: Optional[date] = None
    notes: Optional[str] = None
    is_active: bool
    created_at: datetime
    updated_at: datetime
    customer_name: Optional[str] = None


class VehicleListOut(BaseModel):
    items: List[VehicleOut]
    total: int
    page: int
    page_size: int
