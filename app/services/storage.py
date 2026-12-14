"""Storage helpers: 5-min presigned private KYC URLs and cause media image uploads."""

import hashlib
import hmac
import time
import uuid
from pathlib import Path
from urllib.parse import urlencode

from app.core.config import Settings, get_settings

KYC_PRESIGNED_TTL_SECONDS = 300  # 5 minutes
MEDIA_UPLOAD_DIR = Path(__file__).resolve().parents[2] / "uploads"
ALLOWED_IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp"}
MAX_IMAGE_BYTES = 5 * 1024 * 1024  # 5 MB


def generate_kyc_presigned_url(
    object_key: str,
    settings: Settings | None = None,
    ttl_seconds: int = KYC_PRESIGNED_TTL_SECONDS,
) -> tuple[str, int]:
    """Generate a 5-minute HMAC-signed presigned URL for a private KYC object key."""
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


def save_cause_media_image(content: bytes, original_filename: str | None) -> str:
    """Validate and save an uploaded public cause image, returning its API relative path."""
    if not content:
        raise ValueError("Uploaded image file is empty.")
    if len(content) > MAX_IMAGE_BYTES:
        raise ValueError("Uploaded image exceeds 5 MB limit.")

    ext = Path(original_filename or "").suffix.lower()
    if ext not in ALLOWED_IMAGE_EXTENSIONS:
        raise ValueError("Unsupported image format. Allowed: PNG, JPG, JPEG, WEBP.")

    MEDIA_UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    safe_name = f"cause-{uuid.uuid4().hex}{ext}"
    (MEDIA_UPLOAD_DIR / safe_name).write_bytes(content)
    return f"/api/v1/media/{safe_name}"


def resolve_media_file(filename: str) -> Path | None:
    """Safely resolve a stored public media filename without path traversal."""
    if not filename or "/" in filename or "\\" in filename or ".." in filename:
        return None
    candidate = (MEDIA_UPLOAD_DIR / filename).resolve()
    try:
        candidate.relative_to(MEDIA_UPLOAD_DIR.resolve())
    except ValueError:
        return None
    if not candidate.is_file():
        return None
    return candidate
