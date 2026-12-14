"""Pydantic v2 schemas for payments, webhooks, ledger, refunds, settlements, and mandates."""

import uuid
from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.models.ledger import LedgerEntryType
from app.models.payment import (
    MandateFrequency,
    MandateStatus,
    PaymentAttemptStatus,
    PaymentProvider,
    ReconciliationStatus,
    RefundStatus,
    SettlementStatus,
)


class PaymentAttemptCreateRequest(BaseModel):
    """Initiate a payment attempt for an open donation intent."""

    donation_intent_id: uuid.UUID
    provider: PaymentProvider


class PaymentAttemptRead(BaseModel):
    """Serialized payment attempt record."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    donation_intent_id: uuid.UUID
    provider: PaymentProvider
    provider_order_id: str | None
    provider_payment_id: str | None
    amount_paise: int
    status: PaymentAttemptStatus
    failure_reason: str | None
    created_at: datetime
    updated_at: datetime


class WebhookPaymentEventRequest(BaseModel):
    """Signed gateway webhook event payload."""

    provider_order_id: str = Field(min_length=4, max_length=128)
    provider_payment_id: str = Field(min_length=4, max_length=128)
    event_status: Literal["SUCCEEDED", "FAILED"]
    amount_paise: int = Field(gt=0)
    verification_reference: str | None = Field(default=None, min_length=4, max_length=255)
    failure_reason: str | None = Field(default=None, max_length=512)


class VerifiedPaymentRead(BaseModel):
    """Serialized verified payment record."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    payment_attempt_id: uuid.UUID
    provider_payment_id: str
    verified_amount_paise: int
    verified_at: datetime
    verification_reference: str


class WebhookProcessResponse(BaseModel):
    """Response returned after webhook signature verification and processing."""

    status: PaymentAttemptStatus
    idempotent_replay: bool = False
    payment_attempt_id: uuid.UUID
    verified_payment_id: uuid.UUID | None = None
    ledger_entry_id: uuid.UUID | None = None


class LedgerEntryRead(BaseModel):
    """Serialized append-only ledger entry."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    donation_intent_id: uuid.UUID
    payment_attempt_id: uuid.UUID | None
    original_entry_id: uuid.UUID | None
    entry_type: LedgerEntryType
    amount_paise: int
    reference: str
    adjustment_reason: str | None
    created_at: datetime


class LedgerAdjustmentCreateRequest(BaseModel):
    """Admin payload to append an ADJUSTMENT ledger entry with mandatory reason."""

    donation_intent_id: uuid.UUID
    payment_attempt_id: uuid.UUID | None = None
    amount_paise: int = Field(gt=0)
    reference: str = Field(min_length=4, max_length=255)
    adjustment_reason: str = Field(min_length=5, max_length=2000)

    @field_validator("reference", "adjustment_reason")
    @classmethod
    def strip_required_text(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("Field must not be blank")
        return stripped


class RefundCreateRequest(BaseModel):
    """Admin payload to initiate and record a payment refund and ledger reversal."""

    payment_attempt_id: uuid.UUID
    amount_paise: int = Field(gt=0)
    reason: str = Field(min_length=4, max_length=500)


class RefundRead(BaseModel):
    """Serialized refund record."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    payment_attempt_id: uuid.UUID
    amount_paise: int
    reason: str
    status: RefundStatus
    provider_refund_id: str | None
    created_at: datetime
    completed_at: datetime | None


class ProviderSettlementCreateRequest(BaseModel):
    """Payload to record a payment provider batch settlement."""

    provider: PaymentProvider
    settlement_reference: str = Field(min_length=4, max_length=128)
    gross_amount_paise: int = Field(ge=0)
    fees_paise: int = Field(ge=0)
    net_amount_paise: int = Field(ge=0)
    settlement_date: date
    status: SettlementStatus = SettlementStatus.SETTLED

    @model_validator(mode="after")
    def validate_settlement_math(self) -> "ProviderSettlementCreateRequest":
        if self.gross_amount_paise - self.fees_paise != self.net_amount_paise:
            raise ValueError("net_amount_paise must equal gross_amount_paise - fees_paise")
        return self


class ProviderSettlementRead(BaseModel):
    """Serialized provider settlement batch."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    provider: PaymentProvider
    settlement_reference: str
    gross_amount_paise: int
    fees_paise: int
    net_amount_paise: int
    settlement_date: date
    status: SettlementStatus


class ReconciliationCreateRequest(BaseModel):
    """Payload to reconcile a payment attempt against a provider settlement."""

    provider_settlement_id: uuid.UUID
    payment_attempt_id: uuid.UUID
    expected_amount_paise: int = Field(ge=0)
    actual_amount_paise: int = Field(ge=0)


class ReconciliationRecordRead(BaseModel):
    """Serialized reconciliation record."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    provider_settlement_id: uuid.UUID
    payment_attempt_id: uuid.UUID
    expected_amount_paise: int
    actual_amount_paise: int
    difference_paise: int
    status: ReconciliationStatus
    reconciled_at: datetime


class RecurringMandateCreateRequest(BaseModel):
    """Payload to create a recurring donation mandate."""

    provider: PaymentProvider
    amount_paise: int = Field(gt=0)
    frequency: MandateFrequency
    next_charge_at: datetime | None = None


class RecurringMandateStatusUpdateRequest(BaseModel):
    """Payload to transition recurring mandate lifecycle status."""

    status: Literal[
        MandateStatus.ACTIVE,
        MandateStatus.PAUSED,
        MandateStatus.CANCELLED,
    ]


class RecurringMandateRead(BaseModel):
    """Serialized recurring donation mandate."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    user_id: uuid.UUID
    provider: PaymentProvider
    provider_mandate_id: str
    amount_paise: int
    frequency: MandateFrequency
    status: MandateStatus
    next_charge_at: datetime | None
    created_at: datetime
