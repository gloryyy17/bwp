"""Public cause image upload (admin-only) and media retrieval endpoints."""

from fastapi import APIRouter, Depends, File, HTTPException, Response, UploadFile, status
from fastapi.responses import FileResponse
from pydantic import BaseModel

from app.api.deps import require_roles
from app.models.user import User
from app.services.storage import resolve_media_file, save_cause_media_image

router = APIRouter(prefix="/media", tags=["Media"])


class MediaUploadResponse(BaseModel):
    """Relative URL for an uploaded cause image."""

    url: str


@router.post("/upload", response_model=MediaUploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_cause_image(
    file: UploadFile = File(...),
    _: User = Depends(require_roles("SUPER_ADMIN", "ADMIN", "CONTENT_ADMIN")),
) -> MediaUploadResponse:
    """Upload a public cause banner image (PNG, JPG, JPEG, WEBP, up to 5 MB)."""
    raw = await file.read()
    try:
        relative_url = save_cause_media_image(raw, file.filename)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)
        ) from exc
    return MediaUploadResponse(url=relative_url)


@router.get("/{filename}")
def get_media_file(filename: str, response: Response) -> FileResponse:
    """Serve an uploaded cause banner image."""
    path = resolve_media_file(filename)
    if path is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Media file not found.")
    response.headers["Cache-Control"] = "public, max-age=300"
    return FileResponse(path)
