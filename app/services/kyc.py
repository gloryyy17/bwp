"""KYC submission and reviewer decision services."""

import uuid

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import utc_now
from app.models.kyc import KYCDocumentType, KYCReviewAction, KYCReviewEvent, KYCSubmission
from app.models.user import KYCStatus, User
from app.services.audit import RequestContext, record_audit_event

_ACTION_TO_STATUS: dict[KYCReviewAction, KYCStatus] = {
    KYCReviewAction.APPROVE: KYCStatus.APPROVED,
    KYCReviewAction.REJECT: KYCStatus.REJECTED,
    KYCReviewAction.REQUEST_CORRECTION: KYCStatus.CORRECTION_REQUIRED,
}


def submit_kyc_document(
    db: Session,
    *,
    user: User,
    document_type: KYCDocumentType,
    document_reference: str,
    context: RequestContext,
) -> KYCSubmission:
    """Create a KYC submission and move the user's KYC status to SUBMITTED."""
    if user.kyc_status == KYCStatus.APPROVED:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="User KYC is already approved.",
        )

    active_pending = db.scalar(
        select(KYCSubmission.id).where(
            KYCSubmission.user_id == user.id,
            KYCSubmission.status == KYCStatus.SUBMITTED,
        )
    )
    if active_pending is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A KYC submission is already awaiting review.",
        )

    old_status = user.kyc_status
    submission = KYCSubmission(
        user_id=user.id,
        document_type=document_type,
        document_reference=document_reference,
        status=KYCStatus.SUBMITTED,
    )
    user.kyc_status = KYCStatus.SUBMITTED
    db.add(submission)
    db.flush()

    record_audit_event(
        db,
        actor_user_id=user.id,
        entity_type="kyc_submission",
        entity_id=submission.id,
        action="KYC_SUBMITTED",
        old_values={"kyc_status": old_status.value},
        new_values={
            "kyc_status": KYCStatus.SUBMITTED.value,
            "document_type": document_type.value,
        },
        context=context,
    )
    db.commit()
    db.refresh(submission)
    return submission


def get_user_kyc_overview(
    db: Session,
    *,
    user: User,
) -> tuple[list[KYCSubmission], list[KYCReviewEvent]]:
    """Fetch a user's KYC submissions and associated review events."""
    submissions = list(
        db.scalars(
            select(KYCSubmission)
            .where(KYCSubmission.user_id == user.id)
            .order_by(KYCSubmission.submitted_at.desc())
        ).all()
    )
    submission_ids = [item.id for item in submissions]
    review_events: list[KYCReviewEvent] = []
    if submission_ids:
        review_events = list(
            db.scalars(
                select(KYCReviewEvent)
                .where(KYCReviewEvent.submission_id.in_(submission_ids))
                .order_by(KYCReviewEvent.created_at.desc())
            ).all()
        )
    return submissions, review_events


def list_kyc_queue(
    db: Session,
    *,
    status_filter: KYCStatus,
    limit: int,
    offset: int,
) -> list[KYCSubmission]:
    """List KYC submissions filtered by status for reviewer queues."""
    stmt = (
        select(KYCSubmission)
        .where(KYCSubmission.status == status_filter)
        .order_by(KYCSubmission.submitted_at.asc())
        .offset(offset)
        .limit(limit)
    )
    return list(db.scalars(stmt).all())


def review_kyc_submission(
    db: Session,
    *,
    submission_id: uuid.UUID,
    reviewer: User,
    action: KYCReviewAction,
    remarks: str | None,
    context: RequestContext,
) -> tuple[KYCSubmission, KYCReviewEvent]:
    """Apply a reviewer's approve/reject/correction decision and audit it."""
    submission = db.get(KYCSubmission, submission_id)
    if submission is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="KYC submission not found.",
        )
    if submission.user_id == reviewer.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Reviewers cannot review their own KYC submission.",
        )
    if submission.status != KYCStatus.SUBMITTED:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Only SUBMITTED KYC submissions can be reviewed.",
        )

    applicant = db.get(User, submission.user_id)
    if applicant is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Applicant user not found.",
        )

    old_status = submission.status
    new_status = _ACTION_TO_STATUS[action]
    submission.status = new_status
    submission.reviewed_at = utc_now()
    applicant.kyc_status = new_status

    review_event = KYCReviewEvent(
        submission_id=submission.id,
        reviewer_user_id=reviewer.id,
        action=action,
        remarks=remarks,
    )
    db.add(review_event)
    db.flush()

    record_audit_event(
        db,
        actor_user_id=reviewer.id,
        entity_type="kyc_submission",
        entity_id=submission.id,
        action="KYC_REVIEWED",
        old_values={"status": old_status.value},
        new_values={
            "status": new_status.value,
            "decision": action.value,
            "applicant_user_id": str(applicant.id),
        },
        context=context,
    )
    db.commit()
    db.refresh(submission)
    db.refresh(review_event)
    return submission, review_event
