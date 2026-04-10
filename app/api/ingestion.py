from __future__ import annotations

from fastapi.concurrency import run_in_threadpool
from fastapi import APIRouter, Depends, HTTPException, Query

from app.schemas.events import IngestionResponse, LogSource
from app.security.auth import AuthContext, require_admin_auth
from app.services.log_ingestion import LogIngestionService
from app.services.realtime import realtime_hub
from app.utils.config import settings

router = APIRouter(prefix="/ingestion", tags=["ingestion"])
ingestion_service = LogIngestionService()


@router.get("/preview", response_model=IngestionResponse)
async def preview_ingestion(
    source: LogSource | None = None,
    max_lines_per_file: int | None = Query(default=None, ge=1, le=50000),
) -> IngestionResponse:
    try:
        return await run_in_threadpool(
            ingestion_service.ingest_logs,
            source,
            max_lines_per_file or settings.ingest_max_lines_per_file,
            False,
            True,
        )
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/run", response_model=IngestionResponse)
async def run_ingestion(
    source: LogSource | None = None,
    max_lines_per_file: int | None = Query(default=None, ge=1, le=50000),
    _: AuthContext = Depends(require_admin_auth),
) -> IngestionResponse:
    try:
        result = await run_in_threadpool(
            ingestion_service.ingest_logs,
            source,
            max_lines_per_file or settings.ingest_max_lines_per_file,
            True,
            True,
        )
        for batch in result.batches:
            for event in batch.events:
                await realtime_hub.broadcast_event(event.model_dump(mode="json"))
        return _strip_events_from_response(result)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


def _strip_events_from_response(response: IngestionResponse) -> IngestionResponse:
    return IngestionResponse(
        batches=[
            batch.model_copy(update={"events": []})
            for batch in response.batches
        ],
        total_parsed=response.total_parsed,
        total_skipped=response.total_skipped,
        persisted_count=response.persisted_count,
    )
