from __future__ import annotations

from fastapi import APIRouter, HTTPException

from app.schemas.auth import AuthTokenRequest, AuthTokenResponse
from app.security.auth import create_admin_token, verify_admin_credentials

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/token", response_model=AuthTokenResponse)
def issue_token(payload: AuthTokenRequest) -> AuthTokenResponse:
    if not verify_admin_credentials(payload.username, payload.password):
        raise HTTPException(status_code=401, detail="Invalid admin username or password.")

    token, expires_in = create_admin_token(payload.username)
    return AuthTokenResponse(access_token=token, expires_in=expires_in)
