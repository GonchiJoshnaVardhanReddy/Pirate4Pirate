from __future__ import annotations

from fastapi import APIRouter, HTTPException
from fastapi.concurrency import run_in_threadpool

from app.schemas.assistant import AssistantExplainRequest, AssistantExplainResponse
from app.services.ai_assistant import (
    AIAssistantConnectionError,
    AIAssistantResponseError,
    AIAssistantService,
    AIAssistantValidationError,
)

router = APIRouter(prefix="/assistant", tags=["assistant"])
assistant_service = AIAssistantService()


@router.post("/explain", response_model=AssistantExplainResponse)
async def explain(payload: AssistantExplainRequest) -> AssistantExplainResponse:
    try:
        return await run_in_threadpool(assistant_service.explain, payload)
    except AIAssistantValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except AIAssistantConnectionError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    except AIAssistantResponseError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
