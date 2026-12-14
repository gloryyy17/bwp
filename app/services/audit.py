"""Immutable audit event logging service with secret scrubbing."""

import uuid
from dataclasses import dataclass
from typing import Any

from fastapi import Request
from sqlalchemy.orm import Session

from app.models.audit import AuditEvent

_REDACTED_KEYS = frozenset(
    {
        "password",
        "password_hash",
        "secret",
        "secret_key",
        "token",
        "access_token",
        "refresh_token",
        "token_hash",
        "otp",
        "otp_hash",
        "authorization",
        "payment_webhook_secret",
    }
)


@dataclass(frozen=True, slots=True)
class RequestContext:
    """Client metadata captured for security and financial audit trails."""

    ip_address: str | None = None
    user_agent: str | None = None


def extract_request_context(request: Request) -> RequestContext:
    """Extract client IP and User-Agent from the incoming HTTP request."""
    ip_address = request.client.host if request.client else None
    raw_ua = request.headers.get("User-Agent")
    user_agent = raw_ua[:512] if raw_ua else None
    return RequestContext(ip_address=ip_address, user_agent=user_agent)


def _sanitize_values(values: dict[str, Any] | None) -> dict[str, Any] | None:
    if values is None:
        return None
    sanitized: dict[str, Any] = {}
    for key, value in values.items():
        if key.lower() in _REDACTED_KEYS:
            sanitized[key] = "[REDACTED]"
        elif isinstance(value, dict):
            sanitized[key] = _sanitize_values(value)
        elif isinstance(value, uuid.UUID):
            sanitized[key] = str(value)
        else:
            sanitized[key] = value
    return sanitized


def record_audit_event(
    db: Session,
    *,
    actor_user_id: uuid.UUID | None,
    entity_type: str,
    entity_id: str | uuid.UUID,
    action: str,
    old_values: dict[str, Any] | None = None,
    new_values: dict[str, Any] | None = None,
    context: RequestContext | None = None,
) -> AuditEvent:
    """Append an AuditEvent row into the active database session."""
    event = AuditEvent(
        actor_user_id=actor_user_id,
        entity_type=entity_type,
        entity_id=str(entity_id),
        action=action,
        old_values=_sanitize_values(old_values),
        new_values=_sanitize_values(new_values),
        ip_address=context.ip_address if context else None,
        user_agent=context.user_agent if context else None,
    )
    db.add(event)
    return event
