from __future__ import annotations

from fastapi.concurrency import run_in_threadpool
from fastapi import APIRouter, Depends, Query

from app.schemas.detection import DetectionResponse
from app.security.auth import AuthContext, require_admin_auth
from app.services.detection import DetectionEngineService
from app.services.realtime import realtime_hub

router = APIRouter(prefix="/detection", tags=["detection"])
detection_service = DetectionEngineService()


@router.get("/preview", response_model=DetectionResponse)
async def preview_detection(
    lookback_minutes: int | None = Query(default=None, ge=1, le=1440),
) -> DetectionResponse:
    return await run_in_threadpool(
        detection_service.run_detection,
        lookback_minutes,
        False,
    )


@router.post("/run", response_model=DetectionResponse)
async def run_detection(
    lookback_minutes: int | None = Query(default=None, ge=1, le=1440),
    _: AuthContext = Depends(require_admin_auth),
) -> DetectionResponse:
    result = await run_in_threadpool(
        detection_service.run_detection,
        lookback_minutes,
        True,
    )
    for finding in result.findings:
        if finding.generated_alert_id is not None:
            await realtime_hub.broadcast_alert(finding.model_dump(mode="json"))
    return result
