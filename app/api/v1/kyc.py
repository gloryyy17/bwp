"""KYC submission and review API endpoints."""

import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_request_context, require_roles
from app.core.database import get_db
from app.models.user import KYCStatus, User
from app.schemas.kyc import (
    KYCReviewDecisionRequest,
    KYCReviewDecisionResponse,
    KYCReviewEventRead,
    KYCStatusResponse,
    KYCSubmissionCreate,
    KYCSubmissionRead,
)
from app.services.audit import RequestContext
from app.services.kyc import (
    get_user_kyc_overview,
    list_kyc_queue,
    review_kyc_submission,
    submit_kyc_document,
)

router = APIRouter(prefix="/kyc", tags=["KYC"])


@router.post(
    "/submissions",
    response_model=KYCSubmissionRead,
    status_code=status.HTTP_201_CREATED,
    summary="Submit a KYC document reference for verification",
)
def create_kyc_submission(
    payload: KYCSubmissionCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    context: RequestContext = Depends(get_request_context),
) -> KYCSubmissionRead:
    """Submit a private KYC document reference and mark status as SUBMITTED."""
    submission = submit_kyc_document(
        db,
        user=current_user,
        document_type=payload.document_type,
        document_reference=payload.document_reference,
        context=context,
    )
    return KYCSubmissionRead.model_validate(submission)


@router.get(
    "/status",
    response_model=KYCStatusResponse,
    summary="Get authenticated user's KYC status and submission history",
)
def get_my_kyc_status(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> KYCStatusResponse:
    """Return caller's KYC status, submissions, and review events."""
    submissions, review_events = get_user_kyc_overview(db, user=current_user)
    return KYCStatusResponse(
        kyc_status=current_user.kyc_status,
        submissions=[KYCSubmissionRead.model_validate(s) for s in submissions],
        review_events=[KYCReviewEventRead.model_validate(e) for e in review_events],
    )


@router.get(
    "/queue",
    response_model=list[KYCSubmissionRead],
    summary="List KYC submissions awaiting review (Reviewer / Admin only)",
)
def get_kyc_review_queue(
    status_filter: KYCStatus = Query(default=KYCStatus.SUBMITTED),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    _: User = Depends(require_roles("KYC_REVIEWER", "ADMIN", "SUPER_ADMIN")),
    db: Session = Depends(get_db),
) -> list[KYCSubmissionRead]:
    """Return KYC submissions filtered by status for reviewer workflow."""
    items = list_kyc_queue(db, status_filter=status_filter, limit=limit, offset=offset)
    return [KYCSubmissionRead.model_validate(item) for item in items]


@router.post(
    "/submissions/{submission_id}/review",
    response_model=KYCReviewDecisionResponse,
    summary="Approve, reject, or request correction on a KYC submission",
)
def decide_kyc_submission(
    submission_id: uuid.UUID,
    payload: KYCReviewDecisionRequest,
    reviewer: User = Depends(require_roles("KYC_REVIEWER", "ADMIN", "SUPER_ADMIN")),
    db: Session = Depends(get_db),
    context: RequestContext = Depends(get_request_context),
) -> KYCReviewDecisionResponse:
    """Record a reviewer decision, update user KYC status, and log audit trail."""
    submission, review_event = review_kyc_submission(
        db,
        submission_id=submission_id,
        reviewer=reviewer,
        action=payload.action,
        remarks=payload.remarks,
        context=context,
    )
    return KYCReviewDecisionResponse(
        submission=KYCSubmissionRead.model_validate(submission),
        review_event=KYCReviewEventRead.model_validate(review_event),
    )
