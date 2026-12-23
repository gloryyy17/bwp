"""KYC submission and reviewer decision services."""

import logging
import uuid

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.api.deps import is_organization_only_user
from app.core.security import utc_now
from app.models.kyc import (
    KYCDocument,
    KYCDocumentType,
    KYCReviewAction,
    KYCReviewEvent,
    KYCSubmission,
)
from app.models.user import KYCStatus, User
from app.services.audit import RequestContext, record_audit_event
from app.services.kyc_storage import KYCObjectStorage, KYCStorageError

_ACTION_TO_STATUS: dict[KYCReviewAction, KYCStatus] = {
    KYCReviewAction.APPROVE: KYCStatus.APPROVED,
    KYCReviewAction.REJECT: KYCStatus.REJECTED,
    KYCReviewAction.REQUEST_CORRECTION: KYCStatus.CORRECTION_REQUIRED,
}
_logger = logging.getLogger(__name__)


def _ensure_kyc_can_be_submitted(db: Session, user: User) -> None:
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


def submit_kyc_document(
    db: Session,
    *,
    user: User,
    document_type: KYCDocumentType,
    document_reference: str,
    context: RequestContext,
) -> KYCSubmission:
    """Create a KYC submission and move the user's KYC status to SUBMITTED."""
    _ensure_kyc_can_be_submitted(db, user)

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


def submit_kyc_document_file(
    db: Session,
    *,
    user: User,
    document_type: KYCDocumentType,
    data: bytes,
    content_type: str,
    storage: KYCObjectStorage,
    context: RequestContext,
) -> KYCSubmission:
    """Encrypt and store a document, then atomically create its KYC submission."""
    locked_user = db.scalar(
        select(User)
        .where(User.id == user.id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    if locked_user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="KYC applicant not found.",
        )
    if is_organization_only_user(db, locked_user.id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Organizations are verified through Organization Review, not Donor KYC.",
        )
    _ensure_kyc_can_be_submitted(db, locked_user)

    old_status = locked_user.kyc_status
    submission = KYCSubmission(
        user_id=locked_user.id,
        document_type=document_type,
        document_reference="pending-secure-upload",
        status=KYCStatus.SUBMITTED,
    )
    locked_user.kyc_status = KYCStatus.SUBMITTED
    db.add(submission)
    db.flush()

    document_id = uuid.uuid4()
    stored_document: KYCDocument | None = None
    try:
        stored_document = storage.store(
            submission_id=submission.id,
            document_id=document_id,
            data=data,
            content_type=content_type,
        )
        submission.document_reference = str(document_id)
        db.add(stored_document)
        record_audit_event(
            db,
            actor_user_id=locked_user.id,
            entity_type="kyc_submission",
            entity_id=submission.id,
            action="KYC_SUBMITTED",
            old_values={"kyc_status": old_status.value},
            new_values={
                "kyc_status": KYCStatus.SUBMITTED.value,
                "document_type": document_type.value,
                "document_id": str(document_id),
            },
            context=context,
        )
        db.commit()
    except Exception as exc:
        db.rollback()
        if stored_document is not None:
            try:
                storage.delete(stored_document.object_key)
            except KYCStorageError:
                _logger.exception("Could not remove an orphaned encrypted KYC object.")
        if isinstance(exc, SQLAlchemyError):
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="KYC submission could not be saved.",
            ) from exc
        raise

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
    submission = db.scalar(
        select(KYCSubmission)
        .where(KYCSubmission.id == submission_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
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
    if (
        action == KYCReviewAction.APPROVE
        and db.scalar(select(KYCDocument.id).where(KYCDocument.submission_id == submission.id))
        is None
    ):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A securely stored KYC document is required for approval.",
        )

    applicant = db.get(User, submission.user_id)
    if applicant is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Applicant user not found.",
        )
    if is_organization_only_user(db, applicant.id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Organizations are verified through Organization Review, not Donor KYC.",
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
