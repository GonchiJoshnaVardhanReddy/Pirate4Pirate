from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator


class AuditLogRecord(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    actor_type: str
    actor_id: str | None
    action: str
    entity_type: str
    entity_id: str | None
    details: dict[str, Any] | None = None
    previous_hash: str | None = None
    current_hash: str
    created_at: datetime


class AuditLogListResponse(BaseModel):
    total: int
    logs: list[AuditLogRecord] = Field(default_factory=list)


class RollbackActionRequest(BaseModel):
    reason: str = Field(min_length=5, max_length=1000)
    triggered_by: str = Field(default="system", min_length=2, max_length=80)

    @field_validator("reason", "triggered_by")
    @classmethod
    def normalize_text(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("Value cannot be empty or whitespace.")
        return normalized
