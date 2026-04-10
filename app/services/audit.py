from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session

from app.models.entities import AuditLog
from app.schemas.audit import AuditLogListResponse, AuditLogRecord


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class AuditService:
    def write_log(
        self,
        session: Session,
        actor_type: str,
        actor_id: str | None,
        action: str,
        entity_type: str,
        entity_id: str | None,
        reason: str,
        evidence: dict[str, Any] | None = None,
        rollback_supported: bool = False,
        rollback_of_action_id: int | None = None,
        status: str | None = None,
    ) -> AuditLog:
        normalized_details = {
            "reason": reason,
            "evidence": evidence or {},
            "status": status,
            "rollback_supported": rollback_supported,
            "rollback_of_action_id": rollback_of_action_id,
        }
        created_at = utc_now()

        previous_log = session.scalar(
            select(AuditLog).order_by(AuditLog.id.desc()).limit(1)
        )
        previous_hash = previous_log.current_hash if previous_log else None

        fingerprint = json.dumps(
            {
                "actor_type": actor_type,
                "actor_id": actor_id,
                "action": action,
                "entity_type": entity_type,
                "entity_id": entity_id,
                "details": normalized_details,
                "created_at": created_at.isoformat(),
                "previous_hash": previous_hash,
            },
            sort_keys=True,
            ensure_ascii=True,
            separators=(",", ":"),
        )
        current_hash = hashlib.sha256(fingerprint.encode("utf-8")).hexdigest()

        audit_log = AuditLog(
            actor_type=actor_type,
            actor_id=actor_id,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            details=normalized_details,
            previous_hash=previous_hash,
            current_hash=current_hash,
            created_at=created_at,
        )
        session.add(audit_log)
        session.flush()
        return audit_log

    def list_logs(
        self,
        session: Session,
        limit: int,
        actor_type: str | None = None,
        actor_id: str | None = None,
        action: str | None = None,
        entity_type: str | None = None,
    ) -> AuditLogListResponse:
        filters = []
        if actor_type:
            filters.append(AuditLog.actor_type == actor_type)
        if actor_id:
            filters.append(AuditLog.actor_id == actor_id)
        if action:
            filters.append(AuditLog.action == action)
        if entity_type:
            filters.append(AuditLog.entity_type == entity_type)

        base_query: Select = select(AuditLog)
        count_query = select(func.count(AuditLog.id))
        if filters:
            base_query = base_query.where(*filters)
            count_query = count_query.where(*filters)

        total = session.scalar(count_query) or 0
        logs = list(
            session.scalars(base_query.order_by(AuditLog.id.desc()).limit(limit))
        )
        return AuditLogListResponse(
            total=total,
            logs=[AuditLogRecord.model_validate(log) for log in logs],
        )
