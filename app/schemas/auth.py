from __future__ import annotations

from pydantic import BaseModel, Field, field_validator


class AuthTokenRequest(BaseModel):
    username: str = Field(min_length=2, max_length=120)
    password: str = Field(min_length=4, max_length=120)

    @field_validator("username", "password")
    @classmethod
    def normalize_credentials(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("Credentials cannot be empty.")
        return normalized


class AuthTokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
