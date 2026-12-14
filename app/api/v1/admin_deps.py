"""Admin re-authentication helpers for sensitive administrative mutations."""

import base64
import hashlib
import hmac
import json
import time
import uuid

from fastapi import Depends, Header, HTTPException, status

from app.api.deps import require_roles
from app.core.config import Settings, get_settings
from app.models.user import User

REAUTH_TTL_SECONDS = 300


def create_reauth_token(user_id: uuid.UUID, settings: Settings) -> tuple[str, int]:
    """Generate a short-lived HMAC-signed re-authentication token."""
    exp = int(time.time()) + REAUTH_TTL_SECONDS
    payload = json.dumps({"sub": str(user_id), "exp": exp}, separators=(",", ":")).encode("utf-8")
    body = base64.urlsafe_b64encode(payload).decode("ascii").rstrip("=")
    sig = hmac.new(
        settings.SECRET_KEY.get_secret_value().encode("utf-8"),
        f"reauth:{body}".encode(),
        hashlib.sha256,
    ).hexdigest()
    return f"{body}.{sig}", REAUTH_TTL_SECONDS


def verify_reauth_token(token: str, user_id: uuid.UUID, settings: Settings) -> bool:
    """Validate an X-Admin-Reauth-Token against user_id and expiry."""
    if "." not in token:
        return False
    body, sig = token.split(".", 1)
    expected = hmac.new(
        settings.SECRET_KEY.get_secret_value().encode("utf-8"),
        f"reauth:{body}".encode(),
        hashlib.sha256,
    ).hexdigest()
    if not hmac.compare_digest(sig, expected):
        return False
    try:
        padded = body + "=" * (-len(body) % 4)
        data = json.loads(base64.urlsafe_b64decode(padded).decode("utf-8"))
        return data.get("sub") == str(user_id) and int(data.get("exp", 0)) >= int(time.time())
    except Exception:
        return False


def require_admin_reauth(
    admin_user: User = Depends(
        require_roles("SUPER_ADMIN", "ADMIN", "CONTENT_ADMIN", "KYC_REVIEWER")
    ),
    reauth_token: str | None = Header(default=None, alias="X-Admin-Reauth-Token"),
    settings: Settings = Depends(get_settings),
) -> User:
    """Ensure the admin holds a valid recent re-authentication token for critical actions."""
    if not reauth_token or not verify_reauth_token(reauth_token, admin_user.id, settings):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin re-authentication token required (X-Admin-Reauth-Token).",
        )
    return admin_user
