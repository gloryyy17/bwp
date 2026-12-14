"""Public financial transparency report endpoints (live ledger & utilization sync)."""

import uuid

from fastapi import APIRouter, Depends, Response
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.cause import Cause, UtilizationReport, UtilizationReportStatus
from app.schemas.cause import UtilizationReportRead
from app.services.cause import compute_cause_financials

router = APIRouter(prefix="/transparency", tags=["Transparency"])


class CauseFundBreakdown(BaseModel):
    """Collected, utilized, remaining, goal, and image breakdown per welfare cause."""

    cause_id: uuid.UUID
    title: str
    category: str
    image_url: str | None = None
    goal_paise: int = 50000000
    min_allocation_paise: int = 100
    collected_paise: int
    utilized_paise: int
    remaining_paise: int


class TransparencySummaryResponse(BaseModel):
    """Public platform fund collection, utilization, and remaining balance summary."""

    total_collected_paise: int
    total_utilized_paise: int
    total_remaining_paise: int
    cause_breakdowns: list[CauseFundBreakdown]
    recent_verified_reports: list[UtilizationReportRead]


@router.get("/summary", response_model=TransparencySummaryResponse)
def get_transparency_summary(
    response: Response,
    db: Session = Depends(get_db),
) -> TransparencySummaryResponse:
    """Return live public transparency totals synced from ledger and utilization reports."""
    response.headers["Cache-Control"] = "no-store"
    causes = list(db.scalars(select(Cause).order_by(Cause.created_at.desc())).all())

    breakdowns: list[CauseFundBreakdown] = []
    total_collected = 0
    total_utilized = 0

    for cause in causes:
        collected, utilized, remaining = compute_cause_financials(db, cause.id)
        total_collected += collected
        total_utilized += utilized
        breakdowns.append(
            CauseFundBreakdown(
                cause_id=cause.id,
                title=cause.title,
                category=cause.category,
                image_url=cause.image_url,
                goal_paise=cause.goal_paise,
                min_allocation_paise=cause.min_allocation_paise,
                collected_paise=collected,
                utilized_paise=utilized,
                remaining_paise=remaining,
            )
        )

    recent_reports = list(
        db.scalars(
            select(UtilizationReport)
            .where(UtilizationReport.status == UtilizationReportStatus.VERIFIED)
            .order_by(UtilizationReport.verified_at.desc(), UtilizationReport.submitted_at.desc())
            .limit(12)
        ).all()
    )

    return TransparencySummaryResponse(
        total_collected_paise=total_collected,
        total_utilized_paise=total_utilized,
        total_remaining_paise=max(total_collected - total_utilized, 0),
        cause_breakdowns=breakdowns,
        recent_verified_reports=[UtilizationReportRead.model_validate(r) for r in recent_reports],
    )
