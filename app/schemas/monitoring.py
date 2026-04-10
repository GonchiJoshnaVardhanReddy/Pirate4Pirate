from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.models.entities import AlertStatus, SeverityLevel


class AlertRecord(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: str
    source: str
    severity: SeverityLevel
    risk_score: int
    status: AlertStatus
    detected_at: datetime
    resolved_at: datetime | None = None


class EventRecord(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    alert_id: int | None = None
    event_type: str
    source: str
    message: str
    ip_address: str | None = None
    raw_payload: dict[str, Any] | None = None
    occurred_at: datetime


class AlertListResponse(BaseModel):
    total: int
    items: list[AlertRecord] = Field(default_factory=list)


class EventListResponse(BaseModel):
    total: int
    items: list[EventRecord] = Field(default_factory=list)
