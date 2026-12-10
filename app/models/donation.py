"""Donation intent and cause allocation models."""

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
    UniqueConstraint,
    Uuid,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class DonationIntentStatus(StrEnum):
    """Lifecycle states of a donor's donation intent."""

    CREATED = "CREATED"
    PENDING_PAYMENT = "PENDING_PAYMENT"
    PAID = "PAID"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"
    REFUNDED = "REFUNDED"


class DonationIntent(Base):
    """Idempotent donation commitment initiated by a verified donor."""

    __tablename__ = "donation_intents"
    __table_args__ = (
        CheckConstraint("amount_paise > 0", name="positive_amount"),
        CheckConstraint("char_length(currency) = 3", name="iso_currency_length"),
        Index("ix_donation_intents_user_id", "user_id"),
        Index("ix_donation_intents_status", "status"),
        Index("ix_donation_intents_created_at", "created_at"),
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
    idempotency_key: Mapped[str] = mapped_column(String(128), nullable=False, unique=True)
    amount_paise: Mapped[int] = mapped_column(BigInteger, nullable=False)
    currency: Mapped[str] = mapped_column(
        String(3),
        nullable=False,
        default="INR",
        server_default="INR",
    )
    status: Mapped[DonationIntentStatus] = mapped_column(
        Enum(
            DonationIntentStatus,
            name="donation_intent_status_enum",
            native_enum=True,
        ),
        nullable=False,
        default=DonationIntentStatus.CREATED,
        server_default=DonationIntentStatus.CREATED.value,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )


class DonationAllocation(Base):
    """Per-cause split of a donation intent in integer paise."""

    __tablename__ = "donation_allocations"
    __table_args__ = (
        CheckConstraint("amount_paise > 0", name="positive_amount"),
        UniqueConstraint(
            "donation_intent_id",
            "cause_id",
            name="uq_donation_allocations_intent_cause",
        ),
        Index("ix_donation_allocations_donation_intent_id", "donation_intent_id"),
        Index("ix_donation_allocations_cause_id", "cause_id"),
        Index("ix_donation_allocations_allocated_at", "allocated_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    donation_intent_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("donation_intents.id", ondelete="RESTRICT"),
        nullable=False,
    )
    cause_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("causes.id", ondelete="RESTRICT"),
        nullable=False,
    )
    amount_paise: Mapped[int] = mapped_column(BigInteger, nullable=False)
    allocated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
