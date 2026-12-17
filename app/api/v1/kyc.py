"""KYC submission and review API endpoints."""

import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_request_context, require_roles
from app.core.database import get_db
from app.models.kyc import KYCReviewEvent, KYCSubmission
from app.models.user import KYCStatus, User
from app.schemas.kyc import (
    KYCQueueItemRead,
    KYCReviewDecisionRequest,
    KYCReviewDecisionResponse,
    KYCReviewEventRead,
    KYCStatusResponse,
    KYCSubmissionCreate,
    KYCSubmissionRead,
    KYCSubmissionReviewRead,
)
from app.services.audit import RequestContext
from app.services.kyc import (
    get_user_kyc_overview,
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
    response_model=list[KYCQueueItemRead],
    summary="List KYC submissions awaiting review (Super Admin only)",
)
def get_kyc_review_queue(
    status_filter: KYCStatus = Query(default=KYCStatus.SUBMITTED),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    _: User = Depends(require_roles("SUPER_ADMIN")),
    db: Session = Depends(get_db),
) -> list[KYCQueueItemRead]:
    """Return KYC submissions filtered by status for reviewer workflow."""
    rows = db.execute(
        select(KYCSubmission, User)
        .join(User, User.id == KYCSubmission.user_id)
        .where(KYCSubmission.status == status_filter)
        .order_by(KYCSubmission.submitted_at.desc())
        .offset(offset)
        .limit(limit)
    ).all()
    return [
        KYCQueueItemRead(
            submission_id=submission.id,
            user_id=user.id,
            user_full_name=user.full_name,
            user_email=user.email,
            document_type=submission.document_type,
            status=submission.status,
            submitted_at=submission.submitted_at,
        )
        for submission, user in rows
    ]


@router.get(
    "/submissions/{submission_id}",
    response_model=KYCSubmissionReviewRead,
    summary="Get a KYC submission for Super Admin review",
)
def get_kyc_submission_review(
    submission_id: uuid.UUID,
    _: User = Depends(require_roles("SUPER_ADMIN")),
    db: Session = Depends(get_db),
) -> KYCSubmissionReviewRead:
    """Return submission metadata and review history without exposing a public file URL."""
    submission = db.get(KYCSubmission, submission_id)
    if submission is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="KYC submission not found.",
        )
    user = db.get(User, submission.user_id)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="KYC applicant not found.",
        )
    review_history = list(
        db.scalars(
            select(KYCReviewEvent)
            .where(KYCReviewEvent.submission_id == submission.id)
            .order_by(KYCReviewEvent.created_at.asc())
        ).all()
    )
    return KYCSubmissionReviewRead(
        submission_id=submission.id,
        user_id=user.id,
        user_full_name=user.full_name,
        user_email=user.email,
        user_kyc_status=user.kyc_status,
        document_type=submission.document_type,
        document_reference=submission.document_reference,
        status=submission.status,
        submitted_at=submission.submitted_at,
        reviewed_at=submission.reviewed_at,
        review_history=[KYCReviewEventRead.model_validate(event) for event in review_history],
    )


@router.post(
    "/submissions/{submission_id}/review",
    response_model=KYCReviewDecisionResponse,
    summary="Approve, reject, or request correction on a KYC submission",
)
def decide_kyc_submission(
    submission_id: uuid.UUID,
    payload: KYCReviewDecisionRequest,
    reviewer: User = Depends(require_roles("SUPER_ADMIN")),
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
