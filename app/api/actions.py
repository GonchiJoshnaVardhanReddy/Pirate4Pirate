from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException

from app.schemas.actions import (
    ActionExecutionResponse,
    BlockIPRequest,
    RunScanRequest,
    UnblockIPRequest,
)
from app.schemas.audit import RollbackActionRequest
from app.security.auth import AuthContext, require_admin_auth
from app.services.action_engine import (
    ActionConflictError,
    ActionEngineService,
    ActionExecutionError,
    ActionNotFoundError,
    ActionValidationError,
)

router = APIRouter(prefix="/actions", tags=["actions"])
action_service = ActionEngineService()


@router.post("/block-ip", response_model=ActionExecutionResponse)
def block_ip(
    payload: BlockIPRequest,
    auth: AuthContext = Depends(require_admin_auth),
) -> ActionExecutionResponse:
    try:
        secured_payload = payload.model_copy(update={"triggered_by": auth.actor_id})
        return action_service.block_ip(secured_payload)
    except ActionValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except ActionConflictError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except ActionExecutionError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.post("/unblock-ip", response_model=ActionExecutionResponse)
def unblock_ip(
    payload: UnblockIPRequest,
    auth: AuthContext = Depends(require_admin_auth),
) -> ActionExecutionResponse:
    try:
        secured_payload = payload.model_copy(update={"triggered_by": auth.actor_id})
        return action_service.unblock_ip(secured_payload)
    except ActionValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except ActionNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ActionExecutionError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.post("/run-scan", response_model=ActionExecutionResponse)
def run_scan(
    payload: RunScanRequest,
    auth: AuthContext = Depends(require_admin_auth),
) -> ActionExecutionResponse:
    try:
        secured_payload = payload.model_copy(update={"triggered_by": auth.actor_id})
        return action_service.run_scan(secured_payload)
    except ActionValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except ActionExecutionError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.post("/rollback/{action_id}", response_model=ActionExecutionResponse)
def rollback_action(
    action_id: int,
    payload: RollbackActionRequest,
    auth: AuthContext = Depends(require_admin_auth),
) -> ActionExecutionResponse:
    try:
        secured_payload = payload.model_copy(update={"triggered_by": auth.actor_id})
        return action_service.rollback_action(action_id=action_id, payload=secured_payload)
    except ActionValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except ActionNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ActionConflictError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except ActionExecutionError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
