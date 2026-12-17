"""KYC submission and review audit-trail models."""

import uuid
from datetime import datetime
from enum import StrEnum

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    LargeBinary,
    String,
    Text,
    Uuid,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.user import KYCStatus


class KYCDocumentType(StrEnum):
    """Supported KYC document classifications."""

    PAN = "PAN"
    AADHAAR_MASKED = "AADHAAR_MASKED"
    PASSPORT = "PASSPORT"
    VOTER_ID = "VOTER_ID"
    DRIVING_LICENSE = "DRIVING_LICENSE"
    TRUST_REGISTRATION = "TRUST_REGISTRATION"
    OTHER = "OTHER"


class KYCReviewAction(StrEnum):
    """Reviewer decisions recorded against a KYC submission."""

    APPROVE = "APPROVE"
    REJECT = "REJECT"
    REQUEST_CORRECTION = "REQUEST_CORRECTION"


class KYCSubmission(Base):
    """User-submitted KYC document reference awaiting or completing review."""

    __tablename__ = "kyc_submissions"
    __table_args__ = (
        CheckConstraint(
            "reviewed_at IS NULL OR reviewed_at >= submitted_at",
            name="reviewed_after_submitted",
        ),
        Index("ix_kyc_submissions_user_id", "user_id"),
        Index("ix_kyc_submissions_status", "status"),
        Index("ix_kyc_submissions_submitted_at", "submitted_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
    )
    document_type: Mapped[KYCDocumentType] = mapped_column(
        Enum(
            KYCDocumentType,
            name="kyc_document_type_enum",
            native_enum=True,
        ),
        nullable=False,
    )
    document_reference: Mapped[str] = mapped_column(String(512), nullable=False)
    status: Mapped[KYCStatus] = mapped_column(
        Enum(KYCStatus, name="kyc_status_enum", native_enum=True),
        nullable=False,
        default=KYCStatus.SUBMITTED,
        server_default=KYCStatus.SUBMITTED.value,
    )
    submitted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class KYCReviewEvent(Base):
    """Immutable review action log for a KYC submission."""

    __tablename__ = "kyc_review_events"
    __table_args__ = (
        Index("ix_kyc_review_events_submission_id", "submission_id"),
        Index("ix_kyc_review_events_reviewer_user_id", "reviewer_user_id"),
        Index("ix_kyc_review_events_created_at", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    submission_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("kyc_submissions.id", ondelete="RESTRICT"),
        nullable=False,
    )
    reviewer_user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
    )
    action: Mapped[KYCReviewAction] = mapped_column(
        Enum(
            KYCReviewAction,
            name="kyc_review_action_enum",
            native_enum=True,
        ),
        nullable=False,
    )
    remarks: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )


class KYCDocument(Base):
    """Metadata for an encrypted KYC object stored in private object storage."""

    __tablename__ = "kyc_documents"
    __table_args__ = (CheckConstraint("size_bytes > 0", name="positive_size"),)

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    submission_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("kyc_submissions.id", ondelete="RESTRICT"),
        nullable=False,
        unique=True,
    )
    object_key: Mapped[str] = mapped_column(String(512), nullable=False, unique=True)
    encrypted_data_key: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
    legacy_encryption_key_reference: Mapped[str | None] = mapped_column(
        "legacy_key_reference",
        String(255),
        nullable=True,
    )
    nonce: Mapped[bytes] = mapped_column(LargeBinary(12), nullable=False)
    content_type: Mapped[str] = mapped_column(String(100), nullable=False)
    size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
