"""Cryptographic helpers for passwords, JWT access tokens, opaque tokens, OTPs, and webhooks."""

import hashlib
import hmac
import secrets
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import bcrypt
from jose import JWTError, jwt

from app.core.config import Settings

MAX_BCRYPT_PASSWORD_BYTES = 72


def utc_now() -> datetime:
    """Return the current timezone-aware UTC datetime."""
    return datetime.now(UTC)


def ensure_utc(value: datetime) -> datetime:
    """Normalize a datetime to UTC (handles SQLite naive timestamps cleanly)."""
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


def hash_password(plain_password: str) -> str:
    """Hash a plaintext password using bcrypt with per-password salt."""
    password_bytes = plain_password.encode("utf-8")
    if len(password_bytes) > MAX_BCRYPT_PASSWORD_BYTES:
        raise ValueError("Password exceeds maximum length of 72 UTF-8 bytes.")
    hashed = bcrypt.hashpw(password_bytes, bcrypt.gensalt())
    return hashed.decode("utf-8")


def verify_password(plain_password: str, password_hash: str) -> bool:
    """Verify a plaintext password against a stored bcrypt hash."""
    password_bytes = plain_password.encode("utf-8")
    if len(password_bytes) > MAX_BCRYPT_PASSWORD_BYTES:
        return False
    try:
        return bcrypt.checkpw(password_bytes, password_hash.encode("utf-8"))
    except ValueError:
        return False


def generate_opaque_token(num_bytes: int = 32) -> str:
    """Generate a URL-safe cryptographically random opaque token."""
    return secrets.token_urlsafe(num_bytes)


def hash_token(raw_token: str) -> str:
    """Hash an opaque refresh token or OTP with SHA-256 hex digest."""
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def constant_time_equals(left: str, right: str) -> bool:
    """Compare two secret strings in constant time."""
    return hmac.compare_digest(left.encode("utf-8"), right.encode("utf-8"))


def generate_numeric_otp(length: int = 6) -> str:
    """Generate a cryptographically random numeric OTP of fixed length."""
    upper = 10**length
    return f"{secrets.randbelow(upper):0{length}d}"


def create_access_token(
    *,
    user_id: uuid.UUID,
    roles: list[str],
    settings: Settings,
    expires_delta: timedelta | None = None,
) -> str:
    """Mint a signed JWT access token containing subject, roles, jti, and expiry."""
    now = utc_now()
    expire = now + (expires_delta or timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES))
    payload: dict[str, Any] = {
        "sub": str(user_id),
        "roles": sorted({role.upper() for role in roles}),
        "type": "access",
        "jti": str(uuid.uuid4()),
        "iat": int(now.timestamp()),
        "exp": int(expire.timestamp()),
    }
    return jwt.encode(
        payload,
        settings.SECRET_KEY.get_secret_value(),
        algorithm=settings.JWT_ALGORITHM,
    )


def decode_access_token(token: str, settings: Settings) -> dict[str, Any]:
    """Decode and validate a JWT access token."""
    payload = jwt.decode(
        token,
        settings.SECRET_KEY.get_secret_value(),
        algorithms=[settings.JWT_ALGORITHM],
    )
    if payload.get("type") != "access" or not payload.get("sub"):
        raise JWTError("Invalid access token claims")
    return payload


def compute_webhook_signature(payload: bytes, secret: str) -> str:
    """Compute hex HMAC-SHA256 signature for payment webhook payload."""
    return hmac.new(secret.encode("utf-8"), payload, hashlib.sha256).hexdigest()


def verify_webhook_signature(payload: bytes, signature: str | None, secret: str) -> bool:
    """Verify an incoming payment webhook HMAC-SHA256 signature in constant time."""
    if not signature:
        return False
    normalized = signature.strip()
    if normalized.lower().startswith("sha256="):
        normalized = normalized[7:]
    expected = compute_webhook_signature(payload, secret)
    return hmac.compare_digest(expected, normalized)
