from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from fastapi.concurrency import run_in_threadpool

from app.models.session import get_session
from app.schemas.audit import AuditLogListResponse
from app.security.auth import AuthContext, require_admin_auth
from app.services.audit import AuditService

router = APIRouter(prefix="/audit", tags=["audit"])
audit_service = AuditService()


@router.get("/logs", response_model=AuditLogListResponse)
async def list_audit_logs(
    limit: int = Query(default=50, ge=1, le=200),
    actor_type: str | None = Query(default=None, min_length=2, max_length=40),
    actor_id: str | None = Query(default=None, min_length=2, max_length=120),
    action: str | None = Query(default=None, min_length=2, max_length=120),
    entity_type: str | None = Query(default=None, min_length=2, max_length=80),
    _: AuthContext = Depends(require_admin_auth),
) -> AuditLogListResponse:
    with get_session() as session:
        return await run_in_threadpool(
            audit_service.list_logs,
            session,
            limit,
            actor_type.strip() if actor_type else None,
            actor_id.strip() if actor_id else None,
            action.strip() if action else None,
            entity_type.strip() if entity_type else None,
        )
