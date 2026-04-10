from __future__ import annotations

import hashlib
import secrets
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import Header, HTTPException
from jwt import ExpiredSignatureError, InvalidTokenError

from app.utils.config import settings


@dataclass(frozen=True)
class AuthContext:
    actor_type: str
    actor_id: str
    method: str


def verify_admin_credentials(username: str, password: str) -> bool:
    configured_username = settings.security.admin_username
    configured_password = settings.security.admin_password
    return secrets.compare_digest(username, configured_username) and secrets.compare_digest(
        password, configured_password
    )


def create_admin_token(subject: str) -> tuple[str, int]:
    now = datetime.now(timezone.utc)
    expiry = now + timedelta(minutes=settings.security.jwt_exp_minutes)
    payload = {
        "sub": subject,
        "role": "admin",
        "iat": int(now.timestamp()),
        "exp": int(expiry.timestamp()),
    }
    token = jwt.encode(
        payload,
        settings.security.jwt_secret,
        algorithm=settings.security.jwt_algorithm,
    )
    return token, int((expiry - now).total_seconds())


def require_admin_auth(
    authorization: str | None = Header(default=None),
    x_api_key: str | None = Header(default=None, alias="X-API-Key"),
) -> AuthContext:
    if x_api_key:
        for configured_key in settings.security.admin_api_keys:
            if secrets.compare_digest(x_api_key.strip(), configured_key):
                key_fingerprint = hashlib.sha256(configured_key.encode("utf-8")).hexdigest()[:12]
                return AuthContext(
                    actor_type="user",
                    actor_id=f"api_key:{key_fingerprint}",
                    method="api_key",
                )

    if authorization:
        scheme, token = _split_authorization_header(authorization)
        if scheme.lower() != "bearer" or not token:
            raise _unauthorized("Authorization header must be in 'Bearer <token>' format.")
        return _auth_context_from_token(token)

    raise _unauthorized("Admin authentication is required.")


def _auth_context_from_token(token: str) -> AuthContext:
    try:
        claims = jwt.decode(
            token,
            settings.security.jwt_secret,
            algorithms=[settings.security.jwt_algorithm],
        )
    except ExpiredSignatureError as exc:
        raise _unauthorized("JWT has expired.") from exc
    except InvalidTokenError as exc:
        raise _unauthorized("JWT is invalid.") from exc

    subject = claims.get("sub")
    role = claims.get("role")
    if not isinstance(subject, str) or not subject.strip():
        raise _unauthorized("JWT is missing a valid subject.")
    if role != "admin":
        raise _unauthorized("JWT does not have admin privileges.")
    return AuthContext(actor_type="user", actor_id=subject.strip(), method="jwt")


def _split_authorization_header(header_value: str) -> tuple[str, str]:
    parts = header_value.strip().split(" ", 1)
    if len(parts) != 2:
        return header_value.strip(), ""
    return parts[0], parts[1].strip()


def _unauthorized(detail: str) -> HTTPException:
    return HTTPException(
        status_code=401,
        detail=detail,
        headers={"WWW-Authenticate": "Bearer"},
    )
