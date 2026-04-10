from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field

from app.models.entities import SeverityLevel


class DetectionFinding(BaseModel):
    rule_id: str
    title: str
    description: str
    source: str
    risk_score: int = Field(ge=0, le=100)
    severity: SeverityLevel
    evidence: dict[str, Any] = Field(default_factory=dict)
    related_event_ids: list[int] = Field(default_factory=list)
    generated_alert_id: int | None = None


class DetectionResponse(BaseModel):
    lookback_minutes: int
    window_start: datetime
    window_end: datetime
    evaluated_events: int
    findings: list[DetectionFinding] = Field(default_factory=list)
    alerts_created: int = 0
