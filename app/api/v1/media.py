"""Authenticated cause image uploads and public image retrieval."""

from fastapi import APIRouter, Depends, File, HTTPException, Response, UploadFile, status
from fastapi.responses import FileResponse
from pydantic import BaseModel

from app.api.deps import require_roles
from app.models.user import User
from app.services.media_storage import MAX_IMAGE_BYTES, resolve_media_file, save_cause_media_image

router = APIRouter(prefix="/media", tags=["Media"])


class MediaUploadResponse(BaseModel):
    """Relative URL for an uploaded cause image."""

    url: str


@router.post("/upload", response_model=MediaUploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_cause_image(
    file: UploadFile = File(...),
    _: User = Depends(require_roles("SUPER_ADMIN", "ADMIN", "CONTENT_ADMIN")),
) -> MediaUploadResponse:
    """Upload a PNG, JPEG, or WEBP cause image, limited to 5 MB."""
    content = await file.read(MAX_IMAGE_BYTES + 1)
    try:
        image_url = save_cause_media_image(content)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(exc),
        ) from exc
    return MediaUploadResponse(url=image_url)


@router.get("/{filename}", response_class=FileResponse)
def get_cause_image(filename: str, response: Response) -> FileResponse:
    """Serve a previously uploaded public cause image."""
    path = resolve_media_file(filename)
    if path is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Media file not found.")
    response.headers["Cache-Control"] = "public, max-age=300"
    return FileResponse(path)
