from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, EmailStr, Field

from app.schemas.common import ORMModel


class CustomerCreate(BaseModel):
    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(min_length=1, max_length=100)
    phone: str = Field(min_length=9, max_length=30)
    email: Optional[EmailStr] = None
    alternate_phone: Optional[str] = Field(default=None, max_length=30)
    id_number: Optional[str] = Field(default=None, max_length=50)
    address_line: Optional[str] = Field(default=None, max_length=255)
    city: Optional[str] = Field(default=None, max_length=100)
    notes: Optional[str] = None
    segment: Optional[str] = Field(default="retail", max_length=50)


class CustomerUpdate(BaseModel):
    first_name: Optional[str] = Field(default=None, min_length=1, max_length=100)
    last_name: Optional[str] = Field(default=None, min_length=1, max_length=100)
    phone: Optional[str] = Field(default=None, min_length=9, max_length=30)
    email: Optional[EmailStr] = None
    alternate_phone: Optional[str] = Field(default=None, max_length=30)
    id_number: Optional[str] = Field(default=None, max_length=50)
    address_line: Optional[str] = Field(default=None, max_length=255)
    city: Optional[str] = Field(default=None, max_length=100)
    notes: Optional[str] = None
    segment: Optional[str] = Field(default=None, max_length=50)
    is_active: Optional[bool] = None


class CustomerOut(ORMModel):
    id: int
    first_name: str
    last_name: str
    full_name: str
    phone: str
    email: Optional[EmailStr] = None
    alternate_phone: Optional[str] = None
    id_number: Optional[str] = None
    address_line: Optional[str] = None
    city: Optional[str] = None
    notes: Optional[str] = None
    segment: Optional[str] = None
    is_active: bool
    created_at: datetime
    updated_at: datetime
    vehicle_count: int = 0


class CustomerListOut(BaseModel):
    items: List[CustomerOut]
    total: int
    page: int
    page_size: int
