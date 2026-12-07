from datetime import datetime
from typing import Dict, List, Optional

from pydantic import BaseModel, Field

from app.schemas.common import ORMModel


class ReceptionCreate(BaseModel):
    customer_id: int
    vehicle_id: int
    reported_issue: str = Field(min_length=3, max_length=2000)
    customer_description: Optional[str] = Field(default=None, max_length=4000)
    customer_instructions: Optional[str] = Field(default=None, max_length=2000)
    service_category: Optional[str] = Field(default=None, max_length=80)
    odometer_in: Optional[int] = Field(default=None, ge=0)
    fuel_level: Optional[str] = Field(default=None, max_length=20)
    exterior_condition: Optional[str] = Field(default=None, max_length=2000)
    damage_notes: Optional[str] = Field(default=None, max_length=2000)
    belongings: Optional[str] = Field(default=None, max_length=2000)
    priority: str = Field(default="NORMAL", max_length=20)
    advisor_id: Optional[int] = None
    internal_notes: Optional[str] = Field(default=None, max_length=2000)


class WorkOrderStatusUpdate(BaseModel):
    status: str = Field(min_length=2, max_length=40)
    reason: Optional[str] = Field(default=None, max_length=1000)


class WorkOrderNotesUpdate(BaseModel):
    inspection_summary: Optional[str] = Field(default=None, max_length=4000)
    diagnosis_notes: Optional[str] = Field(default=None, max_length=4000)
    internal_notes: Optional[str] = Field(default=None, max_length=4000)
    priority: Optional[str] = Field(default=None, max_length=20)
    service_category: Optional[str] = Field(default=None, max_length=80)


class StatusHistoryOut(ORMModel):
    id: int
    from_status: Optional[str] = None
    to_status: str
    reason: Optional[str] = None
    created_at: datetime


class TrackingStageOut(BaseModel):
    code: str
    label: str
    description: str
    state: str  # completed | current | upcoming | skipped
    reached_at: Optional[datetime] = None


class JobTrackingOut(BaseModel):
    """Kilimall-style progress for a job card."""

    current_stage_code: Optional[str] = None
    current_stage_label: Optional[str] = None
    percent_complete: int = 0
    is_cancelled: bool = False
    is_on_hold: bool = False
    summary: str
    stages: List[TrackingStageOut] = []


class WorkOrderOut(ORMModel):
    id: int
    job_card_number: str
    customer_id: int
    vehicle_id: int
    advisor_id: Optional[int] = None
    status: str
    is_archived: bool = False
    priority: str
    service_category: Optional[str] = None
    reported_issue: str
    customer_description: Optional[str] = None
    customer_instructions: Optional[str] = None
    odometer_in: Optional[int] = None
    fuel_level: Optional[str] = None
    exterior_condition: Optional[str] = None
    damage_notes: Optional[str] = None
    belongings: Optional[str] = None
    received_at: datetime
    inspection_summary: Optional[str] = None
    diagnosis_notes: Optional[str] = None
    internal_notes: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    customer_name: Optional[str] = None
    customer_phone: Optional[str] = None
    vehicle_registration: Optional[str] = None
    vehicle_label: Optional[str] = None
    advisor_name: Optional[str] = None
    status_history: List[StatusHistoryOut] = []
    tracking: Optional[JobTrackingOut] = None


class WorkOrderListOut(BaseModel):
    items: List[WorkOrderOut]
    total: int
    page: int
    page_size: int


class WorkshopBoardOut(BaseModel):
    columns: Dict[str, List[WorkOrderOut]]
