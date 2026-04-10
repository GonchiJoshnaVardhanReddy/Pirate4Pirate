from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class LogSource(str, Enum):
    nginx = "nginx"
    auth = "auth"
    application = "application"


class NormalizedEvent(BaseModel):
    event_id: int | None = None
    source: LogSource
    event_type: str
    message: str
    ip_address: str | None = None
    occurred_at: datetime
    raw_payload: dict[str, Any] = Field(default_factory=dict)


class ParsedLogBatch(BaseModel):
    source: LogSource
    file_path: str
    total_lines: int
    parsed_count: int
    skipped_count: int
    events: list[NormalizedEvent] = Field(default_factory=list)


class IngestionResponse(BaseModel):
    batches: list[ParsedLogBatch]
    total_parsed: int
    total_skipped: int
    persisted_count: int
