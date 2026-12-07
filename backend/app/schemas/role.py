from typing import List, Optional

from pydantic import BaseModel, Field

from app.schemas.common import ORMModel


class PermissionOut(ORMModel):
    id: int
    code: str
    description: Optional[str] = None


class RoleOut(ORMModel):
    id: int
    code: str
    name: str
    description: Optional[str] = None
    is_system: bool
    permission_codes: List[str] = []


class RoleMatrixOut(BaseModel):
    roles: List[RoleOut]
    permissions: List[PermissionOut]


class RolePermissionsUpdate(BaseModel):
    permission_codes: List[str] = Field(default_factory=list)
