"""Pydantic v2 schemas for referral code generation and redemption."""

import re
import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ReferralCodeCreateRequest(BaseModel):
    """Optional payload allowing admins to specify a custom referral code."""

    custom_code: str | None = Field(default=None, min_length=4, max_length=32)

    @field_validator("custom_code")
    @classmethod
    def normalize_custom_code(cls, value: str | None) -> str | None:
        if value is None:
            return None
        normalized = value.strip().upper()
        if not normalized:
            return None
        if not re.fullmatch(r"[A-Z0-9][A-Z0-9_-]{2,30}[A-Z0-9]", normalized):
            raise ValueError(
                "custom_code must be 4-32 alphanumeric characters (hyphens or underscores allowed)"
            )
        return normalized


class ReferralCodeRead(BaseModel):
    """Serialized referral code owned by a user."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    user_id: uuid.UUID
    code: str
    is_active: bool
    created_at: datetime
    redemption_count: int = 0


class ReferralCodeStatusUpdate(BaseModel):
    """Toggle referral code active state."""

    is_active: bool


class ReferralRedeemRequest(BaseModel):
    """Payload to redeem an active referral code."""

    code: str = Field(min_length=4, max_length=32)

    @field_validator("code")
    @classmethod
    def normalize_code(cls, value: str) -> str:
        return value.strip().upper()


class ReferralRedemptionRead(BaseModel):
    """Serialized referral redemption record."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    referral_code_id: uuid.UUID
    referred_user_id: uuid.UUID
    redeemed_at: datetime
