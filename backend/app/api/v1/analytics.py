from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.deps import require_permissions
from app.db.session import get_db
from app.models.user import User
from app.schemas.analytics import AnalyticsBundle, AuditLogListOut, FinancialSnapshot, WeeklyKpiPack
from app.services import analytics_service

router = APIRouter(tags=["Analytics"])


@router.get("/analytics", response_model=AnalyticsBundle)
def analytics_bundle(
    days: int = Query(7, ge=1, le=90),
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("analytics.read")),
) -> AnalyticsBundle:
    return analytics_service.analytics_bundle(db, days=days)


@router.get("/analytics/weekly", response_model=WeeklyKpiPack)
def weekly_kpis(
    days: int = Query(7, ge=1, le=90),
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("analytics.read")),
) -> WeeklyKpiPack:
    return analytics_service.weekly_kpi_pack(db, days=days)


@router.get("/analytics/financial", response_model=FinancialSnapshot)
def financial_snapshot(
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("analytics.read")),
) -> FinancialSnapshot:
    return analytics_service.financial_snapshot(db)


@router.get("/audit-logs", response_model=AuditLogListOut)
def audit_logs(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
    action: Optional[str] = Query(default=None, max_length=100),
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("audit.read")),
) -> AuditLogListOut:
    return analytics_service.list_audit_logs(db, page=page, page_size=page_size, action=action)
