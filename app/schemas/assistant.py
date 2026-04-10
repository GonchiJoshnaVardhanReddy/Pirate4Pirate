from __future__ import annotations

from pydantic import BaseModel, Field, field_validator


class AssistantExplainRequest(BaseModel):
    alert_id: int | None = Field(default=None, ge=1)
    event_id: int | None = Field(default=None, ge=1)
    language: str = Field(default="en", min_length=2, max_length=20)
    context_text: str = Field(min_length=5, max_length=5000)

    @field_validator("language")
    @classmethod
    def normalize_language(cls, value: str) -> str:
        normalized = value.strip().lower()
        if not normalized:
            raise ValueError("language cannot be empty.")
        return normalized

    @field_validator("context_text")
    @classmethod
    def normalize_context_text(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("context_text cannot be empty.")
        return normalized


class AssistantExplainResponse(BaseModel):
    summary: str = Field(min_length=5, max_length=1200)
    risk_explanation: str = Field(min_length=10, max_length=2500)
    remediation_steps: list[str] = Field(min_length=1, max_length=10)
    safety_note: str = Field(min_length=5, max_length=1200)

    @field_validator("summary", "risk_explanation", "safety_note")
    @classmethod
    def normalize_text_fields(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("Text fields cannot be empty.")
        return normalized

    @field_validator("remediation_steps")
    @classmethod
    def normalize_steps(cls, value: list[str]) -> list[str]:
        normalized_steps = [step.strip() for step in value if step and step.strip()]
        if not normalized_steps:
            raise ValueError("At least one remediation step is required.")
        return normalized_steps
