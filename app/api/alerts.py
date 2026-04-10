from __future__ import annotations

from fastapi import APIRouter, Query
from fastapi.concurrency import run_in_threadpool

from app.models.entities import AlertStatus, SeverityLevel
from app.models.session import get_session
from app.schemas.monitoring import AlertListResponse
from app.services.monitoring import MonitoringService

router = APIRouter(tags=["alerts"])
monitoring_service = MonitoringService()


@router.get("/alerts", response_model=AlertListResponse)
async def list_alerts(
    limit: int = Query(default=50, ge=1, le=500),
    offset: int = Query(default=0, ge=0, le=100000),
    status: AlertStatus | None = Query(default=None),
    severity: SeverityLevel | None = Query(default=None),
    source: str | None = Query(default=None, min_length=1, max_length=100),
) -> AlertListResponse:
    with get_session() as session:
        return await run_in_threadpool(
            monitoring_service.list_alerts,
            session,
            limit,
            offset,
            status,
            severity,
            source.strip() if source else None,
        )
