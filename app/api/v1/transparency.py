"""Public transparency summary aggregating collected, utilized, and remaining funds."""

import uuid

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.cause import Cause, UtilizationReport, UtilizationReportStatus
from app.models.donation import DonationAllocation, DonationIntent, DonationIntentStatus
from app.schemas.cause import UtilizationReportRead

router = APIRouter(prefix="/transparency", tags=["Public Transparency"])


class CauseFundBreakdown(BaseModel):
    """Collected, utilized, and remaining funds for a single cause."""

    cause_id: uuid.UUID
    title: str
    category: str
    collected_paise: int
    utilized_paise: int
    remaining_paise: int


class TransparencySummaryResponse(BaseModel):
    """Platform-wide public fund summary derived from verified donations & reports."""

    total_collected_paise: int
    total_utilized_paise: int
    total_remaining_paise: int
    cause_breakdowns: list[CauseFundBreakdown]
    recent_verified_reports: list[UtilizationReportRead]


@router.get(
    "/summary",
    response_model=TransparencySummaryResponse,
    summary="Get live collected, utilized, and remaining fund transparency summary",
)
def get_transparency_summary(db: Session = Depends(get_db)) -> TransparencySummaryResponse:
    """Compute real-time fund aggregates from PAID donation allocations and VERIFIED reports."""
    causes = list(db.scalars(select(Cause).order_by(Cause.created_at.desc())).all())

    collected_rows = db.execute(
        select(
            DonationAllocation.cause_id,
            func.coalesce(func.sum(DonationAllocation.amount_paise), 0),
        )
        .join(DonationIntent, DonationIntent.id == DonationAllocation.donation_intent_id)
        .where(DonationIntent.status == DonationIntentStatus.PAID)
        .group_by(DonationAllocation.cause_id)
    ).all()
    collected_by_cause: dict[uuid.UUID, int] = {
        row[0]: int(row[1]) for row in collected_rows
    }

    utilized_rows = db.execute(
        select(
            UtilizationReport.cause_id,
            func.coalesce(func.sum(UtilizationReport.amount_spent_paise), 0),
        )
        .where(UtilizationReport.status == UtilizationReportStatus.VERIFIED)
        .group_by(UtilizationReport.cause_id)
    ).all()
    utilized_by_cause: dict[uuid.UUID, int] = {
        row[0]: int(row[1]) for row in utilized_rows
    }

    breakdowns: list[CauseFundBreakdown] = []
    total_collected = 0
    total_utilized = 0
    for cause in causes:
        c_collected = collected_by_cause.get(cause.id, 0)
        c_utilized = utilized_by_cause.get(cause.id, 0)
        c_remaining = max(0, c_collected - c_utilized)
        total_collected += c_collected
        total_utilized += c_utilized
        breakdowns.append(
            CauseFundBreakdown(
                cause_id=cause.id,
                title=cause.title,
                category=cause.category,
                collected_paise=c_collected,
                utilized_paise=c_utilized,
                remaining_paise=c_remaining,
            )
        )

    recent_reports = list(
        db.scalars(
            select(UtilizationReport)
            .where(UtilizationReport.status == UtilizationReportStatus.VERIFIED)
            .order_by(UtilizationReport.verified_at.desc())
            .limit(20)
        ).all()
    )

    return TransparencySummaryResponse(
        total_collected_paise=total_collected,
        total_utilized_paise=total_utilized,
        total_remaining_paise=max(0, total_collected - total_utilized),
        cause_breakdowns=breakdowns,
        recent_verified_reports=[
            UtilizationReportRead.model_validate(rep) for rep in recent_reports
        ],
    )
