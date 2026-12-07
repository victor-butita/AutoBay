from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, EmailStr, Field

from app.schemas.common import ORMModel


class StaffCreateRequest(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=150)
    phone: Optional[str] = Field(default=None, max_length=30)
    password: str = Field(min_length=8, max_length=128)
    role_codes: List[str] = Field(min_length=1)
    is_active: bool = True


class StaffUpdateRequest(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=150)
    phone: Optional[str] = Field(default=None, max_length=30)
    is_active: Optional[bool] = None
    role_codes: Optional[List[str]] = None


class AdminUserCreateRequest(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=150)
    phone: Optional[str] = Field(default=None, max_length=30)
    password: str = Field(min_length=8, max_length=128)
    role_codes: List[str] = Field(min_length=1)
    is_active: bool = True
    # When True (or role includes customer only), also create a Customer profile.
    create_customer_profile: bool = False
    city: Optional[str] = Field(default=None, max_length=100)
    address_line: Optional[str] = Field(default=None, max_length=255)


class AdminUserUpdateRequest(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=150)
    phone: Optional[str] = Field(default=None, max_length=30)
    is_active: Optional[bool] = None
    role_codes: Optional[List[str]] = None


class AdminPasswordResetRequest(BaseModel):
    new_password: str = Field(min_length=8, max_length=128)


class UserOut(ORMModel):
    id: int
    email: EmailStr
    full_name: str
    phone: Optional[str] = None
    is_active: bool
    is_staff: bool
    roles: List[str] = []
    last_login_at: Optional[datetime] = None
    customer_id: Optional[int] = None


class UserListOut(BaseModel):
    items: List[UserOut]
    total: int
