"""Pydantic v2 schemas for idempotent donation intents and cause allocations."""

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.donation import DonationIntentStatus


class DonationAllocationInput(BaseModel):
    """Requested per-cause allocation in integer paise."""

    cause_id: uuid.UUID
    amount_paise: int = Field(gt=0)


class DonationIntentCreateRequest(BaseModel):
    """Idempotent donation intent creation payload."""

    idempotency_key: str = Field(min_length=8, max_length=128)
    currency: str = Field(default="INR", min_length=3, max_length=3)
    allocations: list[DonationAllocationInput] = Field(min_length=1, max_length=25)

    @field_validator("idempotency_key")
    @classmethod
    def strip_idempotency_key(cls, value: str) -> str:
        stripped = value.strip()
        if len(stripped) < 8:
            raise ValueError("idempotency_key must be at least 8 non-whitespace characters")
        return stripped

    @field_validator("currency")
    @classmethod
    def uppercase_currency(cls, value: str) -> str:
        stripped = value.strip().upper()
        if len(stripped) != 3 or not stripped.isalpha():
            raise ValueError("currency must be a 3-letter ISO currency code")
        return stripped

    @field_validator("allocations")
    @classmethod
    def ensure_unique_causes(
        cls,
        value: list[DonationAllocationInput],
    ) -> list[DonationAllocationInput]:
        cause_ids = [item.cause_id for item in value]
        if len(cause_ids) != len(set(cause_ids)):
            raise ValueError("Duplicate cause_id entries are not permitted in allocations")
        return value


class DonationAllocationRead(BaseModel):
    """Serialized cause allocation."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    donation_intent_id: uuid.UUID
    cause_id: uuid.UUID
    amount_paise: int
    allocated_at: datetime


class DonationIntentRead(BaseModel):
    """Serialized donation intent with its cause allocations."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    user_id: uuid.UUID
    idempotency_key: str
    amount_paise: int
    currency: str
    status: DonationIntentStatus
    created_at: datetime
    allocations: list[DonationAllocationRead] = Field(default_factory=list)
