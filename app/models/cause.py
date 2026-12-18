"""Welfare cause, status history, and fund utilization report models."""

import uuid
from datetime import datetime
from enum import StrEnum

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    String,
    Text,
    UniqueConstraint,
    Uuid,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class CauseStatus(StrEnum):
    """Operational lifecycle states for a welfare cause."""

    ACTIVE = "ACTIVE"
    PAUSED = "PAUSED"
    CLOSED = "CLOSED"


class UtilizationReportStatus(StrEnum):
    """Verification states for cause fund utilization reports."""

    SUBMITTED = "SUBMITTED"
    VERIFIED = "VERIFIED"
    REJECTED = "REJECTED"


class ContentLocale(StrEnum):
    """Supported languages for cause content."""

    EN = "en"
    MR = "mr"
    HI = "hi"


class ImpactExampleStatus(StrEnum):
    """Moderation states for cause impact examples."""

    PENDING = "PENDING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"


class Cause(Base):
    """Verified welfare cause eligible to receive donation allocations."""

    __tablename__ = "causes"
    __table_args__ = (
        CheckConstraint("min_allocation_paise > 0", name="positive_min_allocation"),
        CheckConstraint("goal_paise > 0", name="positive_goal_paise"),
        Index("ix_causes_organization_user_id", "organization_user_id"),
        Index("ix_causes_category", "category"),
        Index("ix_causes_status", "status"),
        Index("ix_causes_created_at", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    organization_user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    category: Mapped[str] = mapped_column(String(100), nullable=False)
    image_url: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    goal_paise: Mapped[int] = mapped_column(
        BigInteger,
        nullable=False,
        default=50000000,
        server_default="50000000",
    )
    status: Mapped[CauseStatus] = mapped_column(
        Enum(CauseStatus, name="cause_status_enum", native_enum=True),
        nullable=False,
        default=CauseStatus.ACTIVE,
        server_default=CauseStatus.ACTIVE.value,
    )
    min_allocation_paise: Mapped[int] = mapped_column(
        BigInteger,
        nullable=False,
        default=100,
        server_default="100",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )


class CauseStatusHistory(Base):
    """Audit history of status transitions for a welfare cause."""

    __tablename__ = "cause_status_history"
    __table_args__ = (
        Index("ix_cause_status_history_cause_id", "cause_id"),
        Index("ix_cause_status_history_changed_by", "changed_by"),
        Index("ix_cause_status_history_created_at", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    cause_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("causes.id", ondelete="RESTRICT"),
        nullable=False,
    )
    previous_status: Mapped[CauseStatus | None] = mapped_column(
        Enum(CauseStatus, name="cause_status_enum", native_enum=True),
        nullable=True,
    )
    new_status: Mapped[CauseStatus] = mapped_column(
        Enum(CauseStatus, name="cause_status_enum", native_enum=True),
        nullable=False,
    )
    changed_by: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
    )
    remarks: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )


class UtilizationReport(Base):
    """Periodic report documenting how donated funds were spent on a cause."""

    __tablename__ = "utilization_reports"
    __table_args__ = (
        CheckConstraint("amount_spent_paise > 0", name="positive_amount_spent"),
        CheckConstraint(
            "verified_at IS NULL OR verified_at >= submitted_at",
            name="verified_after_submitted",
        ),
        Index("ix_utilization_reports_cause_id", "cause_id"),
        Index("ix_utilization_reports_status", "status"),
        Index("ix_utilization_reports_submitted_at", "submitted_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    cause_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("causes.id", ondelete="RESTRICT"),
        nullable=False,
    )
    report_title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    amount_spent_paise: Mapped[int] = mapped_column(BigInteger, nullable=False)
    evidence_reference: Mapped[str] = mapped_column(String(512), nullable=False)
    submitted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[UtilizationReportStatus] = mapped_column(
        Enum(
            UtilizationReportStatus,
            name="utilization_report_status_enum",
            native_enum=True,
        ),
        nullable=False,
        default=UtilizationReportStatus.SUBMITTED,
        server_default=UtilizationReportStatus.SUBMITTED.value,
    )


class CauseTranslation(Base):
    """Localized display copy for a welfare cause."""

    __tablename__ = "cause_translations"
    __table_args__ = (
        UniqueConstraint("cause_id", "locale", name="uq_cause_translations_cause_locale"),
        Index("ix_cause_translations_cause_id", "cause_id"),
        Index("ix_cause_translations_locale", "locale"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    cause_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("causes.id", ondelete="CASCADE"),
        nullable=False,
    )
    locale: Mapped[ContentLocale] = mapped_column(
        Enum(
            ContentLocale,
            name="content_locale_enum",
            native_enum=True,
            values_callable=lambda enum_type: [item.value for item in enum_type],
        ),
        nullable=False,
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    category_label: Mapped[str] = mapped_column(String(100), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )


class ImpactExample(Base):
    """Moderated donation-impact examples associated with a welfare cause."""

    __tablename__ = "impact_examples"
    __table_args__ = (
        CheckConstraint("amount_paise > 0", name="positive_impact_amount"),
        Index("ix_impact_examples_cause_id", "cause_id"),
        Index("ix_impact_examples_status", "status"),
        Index("ix_impact_examples_locale", "locale"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    cause_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("causes.id", ondelete="CASCADE"),
        nullable=False,
    )
    locale: Mapped[ContentLocale] = mapped_column(
        Enum(
            ContentLocale,
            name="content_locale_enum",
            native_enum=True,
            values_callable=lambda enum_type: [item.value for item in enum_type],
        ),
        nullable=False,
        default=ContentLocale.EN,
        server_default=ContentLocale.EN.value,
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    amount_paise: Mapped[int] = mapped_column(BigInteger, nullable=False)
    status: Mapped[ImpactExampleStatus] = mapped_column(
        Enum(ImpactExampleStatus, name="impact_example_status_enum", native_enum=True),
        nullable=False,
        default=ImpactExampleStatus.PENDING,
        server_default=ImpactExampleStatus.PENDING.value,
    )
    reviewed_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
