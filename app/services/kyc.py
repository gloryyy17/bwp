"""Business logic for KYC submission, configurable fields, presigned URLs, and decisions."""

import re
import uuid
from datetime import UTC, datetime
from typing import Any

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.models.audit import AuditEvent
from app.models.kyc import KYCFieldConfig, KYCReviewAction, KYCReviewEvent, KYCSubmission
from app.models.user import KYCStatus, User
from app.schemas.kyc import (
    KYCFieldConfigItem,
    KYCQueueItem,
    KYCQueueResponse,
    KYCReviewDecisionRequest,
    KYCReviewDecisionResponse,
    KYCReviewEventRead,
    KYCStatusResponse,
    KYCSubmissionCreate,
    KYCSubmissionRead,
    KYCSubmissionReviewResponse,
)
from app.services.storage import generate_kyc_presigned_url

_ACTION_TO_STATUS = {
    KYCReviewAction.APPROVE: KYCStatus.APPROVED,
    KYCReviewAction.REJECT: KYCStatus.REJECTED,
    KYCReviewAction.REQUEST_CORRECTION: KYCStatus.CORRECTION_REQUIRED,
}


def is_kyc_approved(db: Session, user_id: uuid.UUID) -> bool:
    """Return True if and only if the user exists and has APPROVED KYC status."""
    kyc_status = db.scalar(select(User.kyc_status).where(User.id == user_id))
    return kyc_status == KYCStatus.APPROVED


def get_active_kyc_fields(db: Session) -> list[KYCFieldConfig]:
    """Return active configurable KYC fields ordered by display_order."""
    stmt = (
        select(KYCFieldConfig)
        .where(KYCFieldConfig.is_active.is_(True))
        .order_by(KYCFieldConfig.display_order.asc(), KYCFieldConfig.field_key.asc())
    )
    return list(db.scalars(stmt).all())


def _validate_submitted_data(db: Session, submitted_data: dict[str, Any]) -> None:
    """Validate submitted_data against active configurable KYC fields."""
    active_fields = get_active_kyc_fields(db)
    for field in active_fields:
        value = submitted_data.get(field.field_key)
        is_missing = value is None or (isinstance(value, str) and not value.strip())
        if field.required and is_missing:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Missing required KYC field: {field.field_key}",
            )
        if not is_missing and field.validation_regex:
            if not re.fullmatch(field.validation_regex, str(value)):
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail=f"Invalid format for KYC field: {field.field_key}",
                )


def submit_kyc(
    db: Session,
    user: User,
    payload: KYCSubmissionCreate,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> KYCSubmissionRead:
    """Submit a private KYC document reference and update user status to SUBMITTED."""
    if user.kyc_status == KYCStatus.APPROVED:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="KYC is already approved for this account.",
        )
    if user.kyc_status == KYCStatus.SUBMITTED:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A KYC submission is already pending admin review.",
        )

    _validate_submitted_data(db, payload.submitted_data)

    now = datetime.now(UTC)
    submission = KYCSubmission(
        user_id=user.id,
        document_type=payload.document_type,
        document_reference=payload.document_reference,
        submitted_data=payload.submitted_data,
        status=KYCStatus.SUBMITTED,
        submitted_at=now,
    )
    old_status = user.kyc_status.value
    user.kyc_status = KYCStatus.SUBMITTED
    db.add(submission)
    db.flush()

    db.add(
        AuditEvent(
            actor_user_id=user.id,
            entity_type="kyc_submission",
            entity_id=str(submission.id),
            action="KYC_SUBMITTED",
            old_values={"kyc_status": old_status},
            new_values={
                "kyc_status": KYCStatus.SUBMITTED.value,
                "document_type": payload.document_type.value,
            },
            ip_address=ip_address,
            user_agent=user_agent,
        )
    )
    db.commit()
    db.refresh(submission)
    return KYCSubmissionRead.model_validate(submission)


def get_user_kyc_status(db: Session, user: User) -> KYCStatusResponse:
    """Return full KYC submission history, review events, and active dynamic fields."""
    submissions = list(
        db.scalars(
            select(KYCSubmission)
            .where(KYCSubmission.user_id == user.id)
            .order_by(KYCSubmission.submitted_at.desc())
        ).all()
    )
    submission_ids = [s.id for s in submissions]
    events: list[KYCReviewEvent] = []
    if submission_ids:
        events = list(
            db.scalars(
                select(KYCReviewEvent)
                .where(KYCReviewEvent.submission_id.in_(submission_ids))
                .order_by(KYCReviewEvent.created_at.desc())
            ).all()
        )

    latest = submissions[0] if submissions else None
    latest_remarks = events[0].remarks if events else None
    fields = [KYCFieldConfigItem.model_validate(f) for f in get_active_kyc_fields(db)]

    return KYCStatusResponse(
        kyc_status=user.kyc_status,
        submissions=[KYCSubmissionRead.model_validate(s) for s in submissions],
        review_events=[KYCReviewEventRead.model_validate(e) for e in events],
        is_approved=user.kyc_status == KYCStatus.APPROVED,
        latest_submission=KYCSubmissionRead.model_validate(latest) if latest else None,
        latest_remarks=latest_remarks,
        active_fields=fields,
    )


def list_kyc_queue_legacy(
    db: Session,
    status_filter: KYCStatus | None = None,
) -> list[KYCSubmissionRead]:
    """Return KYC submissions list preserving legacy array contract."""
    stmt = select(KYCSubmission).order_by(KYCSubmission.submitted_at.asc())
    if status_filter is not None:
        stmt = stmt.where(KYCSubmission.status == status_filter)
    return [KYCSubmissionRead.model_validate(s) for s in db.scalars(stmt).all()]


def list_kyc_queue_paginated(
    db: Session,
    status_filter: KYCStatus | None = KYCStatus.SUBMITTED,
    limit: int = 50,
    offset: int = 0,
) -> KYCQueueResponse:
    """List KYC submissions with user metadata for Admin Web."""
    base_stmt = select(KYCSubmission, User).join(User, User.id == KYCSubmission.user_id)
    count_stmt = select(func.count(KYCSubmission.id))

    if status_filter is not None:
        base_stmt = base_stmt.where(KYCSubmission.status == status_filter)
        count_stmt = count_stmt.where(KYCSubmission.status == status_filter)

    total = db.scalar(count_stmt) or 0
    rows = db.execute(
        base_stmt.order_by(KYCSubmission.submitted_at.asc()).limit(limit).offset(offset)
    ).all()

    items = [
        KYCQueueItem(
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
    return KYCQueueResponse(items=items, total=total)


def get_kyc_submission_review(
    db: Session,
    submission_id: uuid.UUID,
    settings: Settings,
) -> KYCSubmissionReviewResponse:
    """Return full KYC submission review payload with a 5-minute presigned document URL."""
    row = db.execute(
        select(KYCSubmission, User)
        .join(User, User.id == KYCSubmission.user_id)
        .where(KYCSubmission.id == submission_id)
    ).first()
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="KYC submission not found.",
        )

    submission, user = row
    presigned_url, ttl_seconds = generate_kyc_presigned_url(
        submission.document_reference,
        settings=settings,
    )
    events = list(
        db.scalars(
            select(KYCReviewEvent)
            .where(KYCReviewEvent.submission_id == submission.id)
            .order_by(KYCReviewEvent.created_at.asc())
        ).all()
    )

    return KYCSubmissionReviewResponse(
        submission_id=submission.id,
        user_id=user.id,
        user_full_name=user.full_name,
        user_email=user.email,
        user_kyc_status=user.kyc_status,
        document_type=submission.document_type,
        document_presigned_url=presigned_url,
        presigned_url_expires_in_seconds=ttl_seconds,
        status=submission.status,
        submitted_data=submission.submitted_data,
        submitted_at=submission.submitted_at,
        reviewed_at=submission.reviewed_at,
        review_history=[KYCReviewEventRead.model_validate(e) for e in events],
    )


def decide_kyc_submission(
    db: Session,
    submission_id: uuid.UUID,
    reviewer: User,
    payload: KYCReviewDecisionRequest,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> KYCReviewDecisionResponse:
    """Approve, reject, or request correction on a KYC submission and record audit events."""
    if payload.action in (KYCReviewAction.REJECT, KYCReviewAction.REQUEST_CORRECTION):
        if not payload.remarks or not payload.remarks.strip():
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Remarks are required when rejecting or requesting correction.",
            )

    submission = db.get(KYCSubmission, submission_id)
    if submission is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="KYC submission not found.",
        )

    if submission.status not in (KYCStatus.SUBMITTED, KYCStatus.CORRECTION_REQUIRED):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Cannot review KYC submission in status {submission.status.value}.",
        )

    user = db.get(User, submission.user_id)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Associated user not found.",
        )

    now = datetime.now(UTC)
    new_status = _ACTION_TO_STATUS[payload.action]
    old_submission_status = submission.status.value
    old_user_status = user.kyc_status.value

    submission.status = new_status
    submission.reviewed_at = now
    user.kyc_status = new_status

    review_event = KYCReviewEvent(
        submission_id=submission.id,
        reviewer_user_id=reviewer.id,
        action=payload.action,
        remarks=payload.remarks.strip() if payload.remarks else None,
        created_at=now,
    )
    db.add(review_event)
    db.flush()

    db.add(
        AuditEvent(
            actor_user_id=reviewer.id,
            entity_type="kyc_submission",
            entity_id=str(submission.id),
            action=f"KYC_{payload.action.value}",
            old_values={
                "submission_status": old_submission_status,
                "user_kyc_status": old_user_status,
            },
            new_values={
                "submission_status": new_status.value,
                "user_kyc_status": new_status.value,
                "remarks": review_event.remarks,
            },
            ip_address=ip_address,
            user_agent=user_agent,
        )
    )
    db.commit()
    db.refresh(submission)
    db.refresh(review_event)

    return KYCReviewDecisionResponse(
        submission=KYCSubmissionRead.model_validate(submission),
        review_event=KYCReviewEventRead.model_validate(review_event),
    )


def replace_kyc_fields(
    db: Session,
    admin_user: User,
    items: list[KYCFieldConfigItem],
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> list[KYCFieldConfigItem]:
    """Replace configurable KYC field definitions and record an AuditEvent."""
    existing = list(db.scalars(select(KYCFieldConfig)).all())
    old_keys = [item.field_key for item in existing]
    for row in existing:
        db.delete(row)
    db.flush()

    created: list[KYCFieldConfig] = []
    for item in items:
        row = KYCFieldConfig(
            field_key=item.field_key,
            label=item.label,
            field_type=item.field_type,
            required=item.required,
            is_active=item.is_active,
            display_order=item.display_order,
            validation_regex=item.validation_regex,
        )
        db.add(row)
        created.append(row)

    db.add(
        AuditEvent(
            actor_user_id=admin_user.id,
            entity_type="kyc_field_config",
            entity_id="global",
            action="KYC_FIELDS_UPDATED",
            old_values={"field_keys": old_keys},
            new_values={"field_keys": [item.field_key for item in items]},
            ip_address=ip_address,
            user_agent=user_agent,
        )
    )
    db.commit()
    return [KYCFieldConfigItem.model_validate(r) for r in created]
