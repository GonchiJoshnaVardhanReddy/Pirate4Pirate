from __future__ import annotations

from fastapi import APIRouter, Query
from fastapi.concurrency import run_in_threadpool

from app.models.session import get_session
from app.schemas.monitoring import EventListResponse
from app.services.monitoring import MonitoringService

router = APIRouter(tags=["events"])
monitoring_service = MonitoringService()


@router.get("/events", response_model=EventListResponse)
async def list_events(
    limit: int = Query(default=100, ge=1, le=1000),
    offset: int = Query(default=0, ge=0, le=100000),
    source: str | None = Query(default=None, min_length=1, max_length=100),
    event_type: str | None = Query(default=None, min_length=1, max_length=120),
    alert_id: int | None = Query(default=None, ge=1),
) -> EventListResponse:
    with get_session() as session:
        return await run_in_threadpool(
            monitoring_service.list_events,
            session,
            limit,
            offset,
            source.strip() if source else None,
            event_type.strip() if event_type else None,
            alert_id,
        )
