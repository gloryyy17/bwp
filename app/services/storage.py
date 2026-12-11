"""Private object storage helper for KYC documents with short-lived presigned URLs."""

import hashlib
import hmac
import time
from urllib.parse import urlencode

from app.core.config import Settings, get_settings

KYC_PRESIGNED_TTL_SECONDS = 300  # 5 minutes


def generate_kyc_presigned_url(
    object_key: str,
    settings: Settings | None = None,
    ttl_seconds: int = KYC_PRESIGNED_TTL_SECONDS,
) -> tuple[str, int]:
    """Generate a 5-minute HMAC-signed presigned URL for a private KYC object key.

    Never logs object keys or URLs.
    """
    if not object_key or object_key.startswith(("http://", "https://")):
        raise ValueError("KYC document reference must be a private bucket object key.")
    if ttl_seconds <= 0 or ttl_seconds > KYC_PRESIGNED_TTL_SECONDS:
        raise ValueError("KYC presigned URL TTL must be between 1 and 300 seconds.")

    cfg = settings or get_settings()
    expires_at = int(time.time()) + ttl_seconds
    canonical = f"GET:{object_key}:{expires_at}"
    signature = hmac.new(
        cfg.SECRET_KEY.get_secret_value().encode("utf-8"),
        canonical.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
    query = urlencode({"expires": expires_at, "sig": signature})
    clean_key = object_key.lstrip("/")
    return f"https://private-kyc.bwp.local/{clean_key}?{query}", ttl_seconds
