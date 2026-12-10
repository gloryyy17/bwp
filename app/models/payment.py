"""Payment attempts, verified payments, refunds, settlements, reconciliation, and mandates."""

import uuid
from datetime import date, datetime
from enum import StrEnum

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    Date,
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


class PaymentProvider(StrEnum):
    """Supported payment gateway providers."""

    RAZORPAY = "RAZORPAY"
    STRIPE = "STRIPE"
    CASHFREE = "CASHFREE"
    PAYU = "PAYU"
    MOCK = "MOCK"


class PaymentAttemptStatus(StrEnum):
    """Lifecycle states of an individual gateway payment attempt."""

    INITIATED = "INITIATED"
    PENDING = "PENDING"
    SUCCEEDED = "SUCCEEDED"
    FAILED = "FAILED"
    EXPIRED = "EXPIRED"
    REFUNDED = "REFUNDED"


class RefundStatus(StrEnum):
    """Processing states of a payment refund."""

    REQUESTED = "REQUESTED"
    PROCESSING = "PROCESSING"
    SUCCEEDED = "SUCCEEDED"
    FAILED = "FAILED"


class SettlementStatus(StrEnum):
    """Provider payout settlement states."""

    PENDING = "PENDING"
    SETTLED = "SETTLED"
    FAILED = "FAILED"


class ReconciliationStatus(StrEnum):
    """Outcome of reconciling a payment attempt against a provider settlement."""

    MATCHED = "MATCHED"
    MISMATCHED = "MISMATCHED"
    RESOLVED = "RESOLVED"


class MandateFrequency(StrEnum):
    """Supported recurring donation intervals."""

    WEEKLY = "WEEKLY"
    MONTHLY = "MONTHLY"
    QUARTERLY = "QUARTERLY"
    YEARLY = "YEARLY"


class MandateStatus(StrEnum):
    """Lifecycle states for recurring payment mandates."""

    CREATED = "CREATED"
    ACTIVE = "ACTIVE"
    PAUSED = "PAUSED"
    CANCELLED = "CANCELLED"
    EXPIRED = "EXPIRED"


class PaymentAttempt(Base):
    """Tracks each gateway order/payment attempt for a donation intent."""

    __tablename__ = "payment_attempts"
    __table_args__ = (
        CheckConstraint("amount_paise > 0", name="positive_amount"),
        Index("ix_payment_attempts_donation_intent_id", "donation_intent_id"),
        Index("ix_payment_attempts_status", "status"),
        Index("ix_payment_attempts_created_at", "created_at"),
        Index("ix_payment_attempts_provider_order_id", "provider_order_id"),
        Index("ix_payment_attempts_provider_payment_id", "provider_payment_id"),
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
    provider: Mapped[PaymentProvider] = mapped_column(
        Enum(
            PaymentProvider,
            name="payment_provider_enum",
            native_enum=True,
        ),
        nullable=False,
    )
    provider_order_id: Mapped[str | None] = mapped_column(
        String(128),
        nullable=True,
        unique=True,
    )
    provider_payment_id: Mapped[str | None] = mapped_column(
        String(128),
        nullable=True,
        unique=True,
    )
    amount_paise: Mapped[int] = mapped_column(BigInteger, nullable=False)
    status: Mapped[PaymentAttemptStatus] = mapped_column(
        Enum(
            PaymentAttemptStatus,
            name="payment_attempt_status_enum",
            native_enum=True,
        ),
        nullable=False,
        default=PaymentAttemptStatus.INITIATED,
        server_default=PaymentAttemptStatus.INITIATED.value,
    )
    failure_reason: Mapped[str | None] = mapped_column(String(512), nullable=True)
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


class VerifiedPayment(Base):
    """Cryptographically or webhook-verified payment record linked 1:1 to a PaymentAttempt."""

    __tablename__ = "verified_payments"
    __table_args__ = (
        CheckConstraint("verified_amount_paise > 0", name="positive_verified_amount"),
        Index("ix_verified_payments_verified_at", "verified_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    payment_attempt_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("payment_attempts.id", ondelete="RESTRICT"),
        nullable=False,
        unique=True,
    )
    provider_payment_id: Mapped[str] = mapped_column(String(128), nullable=False, unique=True)
    verified_amount_paise: Mapped[int] = mapped_column(BigInteger, nullable=False)
    verified_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
    verification_reference: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)


class Refund(Base):
    """Refund record associated with a payment attempt."""

    __tablename__ = "refunds"
    __table_args__ = (
        CheckConstraint("amount_paise > 0", name="positive_amount"),
        CheckConstraint(
            "completed_at IS NULL OR completed_at >= created_at",
            name="completed_after_created",
        ),
        Index("ix_refunds_payment_attempt_id", "payment_attempt_id"),
        Index("ix_refunds_status", "status"),
        Index("ix_refunds_created_at", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    payment_attempt_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("payment_attempts.id", ondelete="RESTRICT"),
        nullable=False,
    )
    amount_paise: Mapped[int] = mapped_column(BigInteger, nullable=False)
    reason: Mapped[str] = mapped_column(String(500), nullable=False)
    status: Mapped[RefundStatus] = mapped_column(
        Enum(
            RefundStatus,
            name="refund_status_enum",
            native_enum=True,
        ),
        nullable=False,
        default=RefundStatus.REQUESTED,
        server_default=RefundStatus.REQUESTED.value,
    )
    provider_refund_id: Mapped[str | None] = mapped_column(
        String(128),
        nullable=True,
        unique=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class ProviderSettlement(Base):
    """Batch settlement report received from a payment provider."""

    __tablename__ = "provider_settlements"
    __table_args__ = (
        UniqueConstraint(
            "provider",
            "settlement_reference",
            name="uq_provider_settlements_provider_ref",
        ),
        CheckConstraint("gross_amount_paise >= 0", name="non_negative_gross"),
        CheckConstraint("fees_paise >= 0", name="non_negative_fees"),
        CheckConstraint("net_amount_paise >= 0", name="non_negative_net"),
        CheckConstraint(
            "gross_amount_paise - fees_paise = net_amount_paise",
            name="net_equals_gross_minus_fees",
        ),
        Index("ix_provider_settlements_settlement_date", "settlement_date"),
        Index("ix_provider_settlements_status", "status"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    provider: Mapped[PaymentProvider] = mapped_column(
        Enum(
            PaymentProvider,
            name="payment_provider_enum",
            native_enum=True,
        ),
        nullable=False,
    )
    settlement_reference: Mapped[str] = mapped_column(String(128), nullable=False)
    gross_amount_paise: Mapped[int] = mapped_column(BigInteger, nullable=False)
    fees_paise: Mapped[int] = mapped_column(BigInteger, nullable=False)
    net_amount_paise: Mapped[int] = mapped_column(BigInteger, nullable=False)
    settlement_date: Mapped[date] = mapped_column(Date, nullable=False)
    status: Mapped[SettlementStatus] = mapped_column(
        Enum(
            SettlementStatus,
            name="settlement_status_enum",
            native_enum=True,
        ),
        nullable=False,
        default=SettlementStatus.PENDING,
        server_default=SettlementStatus.PENDING.value,
    )


class ReconciliationRecord(Base):
    """Reconciliation result comparing expected payment amount against provider settlement."""

    __tablename__ = "reconciliation_records"
    __table_args__ = (
        UniqueConstraint(
            "provider_settlement_id",
            "payment_attempt_id",
            name="uq_reconciliation_settlement_payment",
        ),
        CheckConstraint("expected_amount_paise >= 0", name="non_negative_expected"),
        CheckConstraint("actual_amount_paise >= 0", name="non_negative_actual"),
        CheckConstraint(
            "difference_paise = actual_amount_paise - expected_amount_paise",
            name="difference_matches_actual_minus_expected",
        ),
        Index("ix_reconciliation_records_provider_settlement_id", "provider_settlement_id"),
        Index("ix_reconciliation_records_payment_attempt_id", "payment_attempt_id"),
        Index("ix_reconciliation_records_status", "status"),
        Index("ix_reconciliation_records_reconciled_at", "reconciled_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    provider_settlement_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("provider_settlements.id", ondelete="RESTRICT"),
        nullable=False,
    )
    payment_attempt_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("payment_attempts.id", ondelete="RESTRICT"),
        nullable=False,
    )
    expected_amount_paise: Mapped[int] = mapped_column(BigInteger, nullable=False)
    actual_amount_paise: Mapped[int] = mapped_column(BigInteger, nullable=False)
    difference_paise: Mapped[int] = mapped_column(BigInteger, nullable=False)
    status: Mapped[ReconciliationStatus] = mapped_column(
        Enum(
            ReconciliationStatus,
            name="reconciliation_status_enum",
            native_enum=True,
        ),
        nullable=False,
        default=ReconciliationStatus.MATCHED,
        server_default=ReconciliationStatus.MATCHED.value,
    )
    reconciled_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )


class RecurringMandate(Base):
    """Authorized recurring donation mandate with a payment provider."""

    __tablename__ = "recurring_mandates"
    __table_args__ = (
        CheckConstraint("amount_paise > 0", name="positive_amount"),
        Index("ix_recurring_mandates_user_id", "user_id"),
        Index("ix_recurring_mandates_status", "status"),
        Index("ix_recurring_mandates_next_charge_at", "next_charge_at"),
        Index("ix_recurring_mandates_created_at", "created_at"),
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
    provider: Mapped[PaymentProvider] = mapped_column(
        Enum(
            PaymentProvider,
            name="payment_provider_enum",
            native_enum=True,
        ),
        nullable=False,
    )
    provider_mandate_id: Mapped[str] = mapped_column(String(128), nullable=False, unique=True)
    amount_paise: Mapped[int] = mapped_column(BigInteger, nullable=False)
    frequency: Mapped[MandateFrequency] = mapped_column(
        Enum(
            MandateFrequency,
            name="mandate_frequency_enum",
            native_enum=True,
        ),
        nullable=False,
    )
    status: Mapped[MandateStatus] = mapped_column(
        Enum(
            MandateStatus,
            name="mandate_status_enum",
            native_enum=True,
        ),
        nullable=False,
        default=MandateStatus.CREATED,
        server_default=MandateStatus.CREATED.value,
    )
    next_charge_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
