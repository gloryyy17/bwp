"""PII-safe structured JSON logging and redaction filters."""

import json
import logging
import re
from datetime import UTC, datetime
from typing import Any

_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
_PHONE_RE = re.compile(r"(?<!\d)(?:\+91[\s-]?)?[6-9]\d{9}(?!\d)")
_PAN_RE = re.compile(r"\b[A-Z]{5}[0-9]{4}[A-Z]\b")
_BEARER_RE = re.compile(r"(?i)\bBearer\s+[A-Za-z0-9\-._~+/]+=*")
_PRESIGNED_RE = re.compile(r"https?://[^\s\"']*(?:sig=|expires=|private-kyc)[^\s\"']*")
_SENSITIVE_KV_RE = re.compile(
    r"(?i)\b(password|secret|token|otp|document_reference|presigned_url)\s*[:=]\s*([^\s,;\"']+)"
)

_SENSITIVE_KEYS = frozenset(
    {
        "password",
        "password_hash",
        "secret",
        "secret_key",
        "token",
        "access_token",
        "refresh_token",
        "otp",
        "otp_code",
        "email",
        "phone",
        "pan",
        "pan_number",
        "document_reference",
        "document_presigned_url",
        "presigned_url",
        "authorization",
    }
)


def redact_pii(text: str) -> str:
    """Scrub common PII, credentials, tokens, and private KYC URLs from log strings."""
    scrubbed = _PRESIGNED_RE.sub("[REDACTED_URL]", text)
    scrubbed = _BEARER_RE.sub("Bearer [REDACTED]", scrubbed)
    scrubbed = _EMAIL_RE.sub("[REDACTED_EMAIL]", scrubbed)
    scrubbed = _PHONE_RE.sub("[REDACTED_PHONE]", scrubbed)
    scrubbed = _PAN_RE.sub("[REDACTED_PAN]", scrubbed)
    scrubbed = _SENSITIVE_KV_RE.sub(r"\1=[REDACTED]", scrubbed)
    return scrubbed


def sanitize_log_value(value: Any, key: str | None = None) -> Any:
    """Recursively sanitize dicts/lists/strings for PII-safe JSON logging."""
    if key and key.lower() in _SENSITIVE_KEYS:
        return "[REDACTED]"
    if isinstance(value, dict):
        return {str(k): sanitize_log_value(v, str(k)) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [sanitize_log_value(item) for item in value]
    if isinstance(value, str):
        return redact_pii(value)
    return value


class PIISafeJSONFormatter(logging.Formatter):
    """Structured JSON log formatter that redacts PII and secrets."""

    def format(self, record: logging.LogRecord) -> str:
        message = redact_pii(record.getMessage())
        payload: dict[str, Any] = {
            "timestamp": datetime.now(UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": message,
        }
        for attr in ("request_id", "method", "path", "status_code", "duration_ms"):
            val = getattr(record, attr, None)
            if val is not None:
                payload[attr] = sanitize_log_value(val, attr)

        if record.exc_info:
            payload["exception"] = redact_pii(self.formatException(record.exc_info))
        return json.dumps(payload, default=str)


def configure_pii_safe_logging(level: int = logging.INFO) -> None:
    """Configure root and bwp.api loggers with the PII-safe JSON formatter."""
    handler = logging.StreamHandler()
    handler.setFormatter(PIISafeJSONFormatter())
    root = logging.getLogger()
    root.handlers.clear()
    root.addHandler(handler)
    root.setLevel(level)
