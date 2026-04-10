from __future__ import annotations

import ipaddress
from datetime import datetime

from pydantic import BaseModel, Field, field_validator

from app.models.entities import ActionStatus


class BlockIPRequest(BaseModel):
    ip_address: str = Field(min_length=7, max_length=45)
    reason: str = Field(min_length=5, max_length=1000)
    alert_id: int | None = Field(default=None, ge=1)
    triggered_by: str = Field(default="system", min_length=2, max_length=80)

    @field_validator("ip_address")
    @classmethod
    def validate_ip(cls, value: str) -> str:
        try:
            return str(ipaddress.ip_address(value.strip()))
        except ValueError as exc:
            raise ValueError("ip_address must be a valid IPv4 or IPv6 address.") from exc

    @field_validator("reason", "triggered_by")
    @classmethod
    def strip_text(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("Value cannot be empty or whitespace.")
        return normalized


class UnblockIPRequest(BaseModel):
    ip_address: str = Field(min_length=7, max_length=45)
    reason: str = Field(min_length=5, max_length=1000)
    alert_id: int | None = Field(default=None, ge=1)
    triggered_by: str = Field(default="system", min_length=2, max_length=80)

    @field_validator("ip_address")
    @classmethod
    def validate_ip(cls, value: str) -> str:
        try:
            return str(ipaddress.ip_address(value.strip()))
        except ValueError as exc:
            raise ValueError("ip_address must be a valid IPv4 or IPv6 address.") from exc

    @field_validator("reason", "triggered_by")
    @classmethod
    def strip_text(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("Value cannot be empty or whitespace.")
        return normalized


class RunScanRequest(BaseModel):
    reason: str = Field(min_length=5, max_length=1000)
    target: str | None = Field(default=None, max_length=255)
    alert_id: int | None = Field(default=None, ge=1)
    triggered_by: str = Field(default="system", min_length=2, max_length=80)

    @field_validator("reason", "triggered_by")
    @classmethod
    def strip_required_text(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("Value cannot be empty or whitespace.")
        return normalized

    @field_validator("target")
    @classmethod
    def strip_optional_text(cls, value: str | None) -> str | None:
        if value is None:
            return None
        normalized = value.strip()
        return normalized if normalized else None


class BlockedIPRecord(BaseModel):
    ip_address: str
    is_active: bool
    blocked_at: datetime
    expires_at: datetime | None = None


class ActionExecutionResponse(BaseModel):
    action_id: int
    action_type: str
    status: ActionStatus
    target: str | None = None
    result_message: str
    command_executed: bool
    rollback_of_action_id: int | None = None
    audit_log_id: int | None = None
    blocked_ip: BlockedIPRecord | None = None
