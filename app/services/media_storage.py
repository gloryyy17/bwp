"""Validated local storage for public cause images."""

import re
import uuid
from pathlib import Path

MEDIA_UPLOAD_DIR = Path(__file__).resolve().parents[2] / "uploads"
MAX_IMAGE_BYTES = 5 * 1024 * 1024
_PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
_JPEG_SIGNATURE = b"\xff\xd8\xff"


def _image_extension(content: bytes) -> str:
    if content.startswith(_PNG_SIGNATURE):
        return "png"
    if content.startswith(_JPEG_SIGNATURE):
        return "jpg"
    if len(content) >= 12 and content[:4] == b"RIFF" and content[8:12] == b"WEBP":
        return "webp"
    raise ValueError("Only valid PNG, JPEG, or WEBP images are accepted.")


def save_cause_media_image(content: bytes) -> str:
    """Validate image signatures and save a cause image with a generated filename."""
    if not content:
        raise ValueError("Uploaded image file is empty.")
    if len(content) > MAX_IMAGE_BYTES:
        raise ValueError("Uploaded image exceeds the 5 MB limit.")

    extension = _image_extension(content)
    MEDIA_UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    filename = f"cause-{uuid.uuid4().hex}.{extension}"
    (MEDIA_UPLOAD_DIR / filename).write_bytes(content)
    return f"/api/v1/media/{filename}"


def resolve_media_file(filename: str) -> Path | None:
    """Resolve only generated cause-image filenames within the upload directory."""
    if re.fullmatch(r"cause-[0-9a-f]{32}\.(?:png|jpg|webp)", filename) is None:
        return None

    upload_dir = MEDIA_UPLOAD_DIR.resolve()
    candidate = (upload_dir / filename).resolve()
    try:
        candidate.relative_to(upload_dir)
    except ValueError:
        return None
    return candidate if candidate.is_file() else None
