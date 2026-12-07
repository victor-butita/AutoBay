from typing import Optional

from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.core.deps import require_permissions
from app.db.session import get_db
from app.models.user import User
from app.schemas.analytics import AnalyticsBundle, AuditLogListOut, AuditLogOut, FinancialSnapshot, WeeklyKpiPack
from app.services import analytics_service

router = APIRouter(tags=["Analytics"])


@router.get("/analytics", response_model=AnalyticsBundle)
def analytics_bundle(
    days: int = Query(7, ge=1, le=366),
    start_date: Optional[str] = Query(default=None, description="YYYY-MM-DD"),
    end_date: Optional[str] = Query(default=None, description="YYYY-MM-DD"),
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("analytics.read")),
) -> AnalyticsBundle:
    return analytics_service.analytics_bundle(db, days=days, start_date=start_date, end_date=end_date)


@router.get("/analytics/weekly", response_model=WeeklyKpiPack)
def weekly_kpis(
    days: int = Query(7, ge=1, le=366),
    start_date: Optional[str] = Query(default=None),
    end_date: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("analytics.read")),
) -> WeeklyKpiPack:
    return analytics_service.weekly_kpi_pack(db, days=days, start_date=start_date, end_date=end_date)


@router.get("/analytics/financial", response_model=FinancialSnapshot)
def financial_snapshot(
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("analytics.read")),
) -> FinancialSnapshot:
    return analytics_service.financial_snapshot(db)


@router.get("/analytics/export/finance.csv")
def export_finance_csv(
    days: int = Query(7, ge=1, le=366),
    start_date: Optional[str] = Query(default=None),
    end_date: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("analytics.read")),
) -> Response:
    body = analytics_service.export_finance_csv(db, days=days, start_date=start_date, end_date=end_date)
    return Response(
        content=body,
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="autobay-finance.csv"'},
    )


@router.get("/analytics/export/staff.csv")
def export_staff_csv(
    days: int = Query(7, ge=1, le=366),
    start_date: Optional[str] = Query(default=None),
    end_date: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("analytics.read")),
) -> Response:
    body = analytics_service.export_staff_csv(db, days=days, start_date=start_date, end_date=end_date)
    return Response(
        content=body,
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="autobay-staff.csv"'},
    )


@router.get("/analytics/export/audit.csv")
def export_audit_csv(
    action: Optional[str] = Query(default=None, max_length=100),
    actor: Optional[str] = Query(default=None, max_length=120),
    entity_type: Optional[str] = Query(default=None, max_length=80),
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("audit.read")),
) -> Response:
    body = analytics_service.export_audit_csv(db, action=action, actor=actor, entity_type=entity_type)
    return Response(
        content=body,
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="autobay-audit.csv"'},
    )


@router.get("/audit-logs", response_model=AuditLogListOut)
def audit_logs(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
    action: Optional[str] = Query(default=None, max_length=100),
    actor: Optional[str] = Query(default=None, max_length=120),
    entity_type: Optional[str] = Query(default=None, max_length=80),
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("audit.read")),
) -> AuditLogListOut:
    return analytics_service.list_audit_logs(
        db,
        page=page,
        page_size=page_size,
        action=action,
        actor=actor,
        entity_type=entity_type,
    )


@router.get("/audit-logs/{audit_id}", response_model=AuditLogOut)
def audit_log_detail(
    audit_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_permissions("audit.read")),
) -> AuditLogOut:
    return analytics_service.get_audit_log(db, audit_id)
