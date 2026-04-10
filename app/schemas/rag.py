from __future__ import annotations

from pydantic import BaseModel, Field, field_validator


class RAGRetrieveRequest(BaseModel):
    query_text: str = Field(min_length=2, max_length=5000)
    language: str | None = Field(default=None, min_length=2, max_length=20)
    category: str | None = Field(default=None, min_length=2, max_length=100)
    limit: int = Field(default=5, ge=1, le=20)

    @field_validator("query_text")
    @classmethod
    def normalize_query_text(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("query_text cannot be empty.")
        return normalized

    @field_validator("language", "category")
    @classmethod
    def normalize_optional_text(cls, value: str | None) -> str | None:
        if value is None:
            return None
        normalized = value.strip().lower()
        return normalized if normalized else None


class RAGDocument(BaseModel):
    playbook_id: int
    name: str
    category: str
    language: str
    trigger_condition: str
    remediation_steps: str
    score: float
    snippet: str


class RAGRetrieveResponse(BaseModel):
    query_text: str
    language: str | None = None
    category: str | None = None
    limit: int
    total_hits: int
    results: list[RAGDocument] = Field(default_factory=list)
