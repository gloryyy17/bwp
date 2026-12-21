"""Public transparency reporting endpoints."""

from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.cause import TransparencySummaryRead
from app.services.cause import get_transparency_summary

router = APIRouter(prefix="/transparency", tags=["Transparency"])


@router.get(
    "/summary",
    response_model=TransparencySummaryRead,
    summary="Get aggregated collected, utilized, and remaining funds across active causes",
)
def read_transparency_summary(
    response: Response,
    db: Session = Depends(get_db),
) -> TransparencySummaryRead:
    """Return ledger-backed public fund transparency summary."""
    response.headers["Cache-Control"] = "no-store"
    return get_transparency_summary(db)
