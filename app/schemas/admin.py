"""Pydantic schemas for Admin Web auth, overview, users, referrals, funds, ledger, and audit."""

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.models.ledger import LedgerEntryType
from app.models.user import AccountStatus, KYCStatus


class AdminLoginRequest(BaseModel):
    """Step 1 admin web login payload."""

    email: EmailStr
    password: str = Field(..., min_length=1, max_length=128)


class AdminLoginChallengeResponse(BaseModel):
    """MFA challenge created during Admin Web sign-in."""

    challenge_id: uuid.UUID
    mfa_required: bool = True
    expires_in_seconds: int
    mock_otp_preview: str | None = None


class AdminMfaVerifyRequest(BaseModel):
    """Step 2 admin web OTP verification payload."""

    challenge_id: uuid.UUID
    otp: str = Field(..., min_length=4, max_length=12)


class AdminMfaVerifyResponse(BaseModel):
    """Admin Web session response after MFA verification."""

    accessToken: str  # noqa: N815
    access_token: str
    userId: uuid.UUID  # noqa: N815
    user_id: uuid.UUID
    email: str
    fullName: str  # noqa: N815
    full_name: str
    roles: list[str]


class AdminReauthRequest(BaseModel):
    """Admin privilege re-authentication payload."""

    password: str = Field(..., min_length=1, max_length=128)


class AdminReauthResponse(BaseModel):
    """Short-lived re-authentication token response."""

    reauth_token: str
    expires_in_seconds: int


class AdminOverviewResponse(BaseModel):
    """Aggregate platform metrics for the admin overview dashboard."""

    total_users: int
    pending_kyc_count: int
    active_causes_count: int
    total_donated_paise: int
    total_utilized_paise: int = 0
    total_remaining_paise: int = 0
    total_audit_events: int


class AdminUserItem(BaseModel):
    """User summary for admin management."""

    id: uuid.UUID
    full_name: str
    email: str
    phone: str | None = None
    kyc_status: KYCStatus
    account_status: AccountStatus
    roles: list[str]
    created_at: datetime


class AdminUserListResponse(BaseModel):
    """Paginated user list."""

    items: list[AdminUserItem]
    total: int


class AdminUserStatusUpdateRequest(BaseModel):
    """Admin request to activate or suspend a user account."""

    account_status: AccountStatus
    remarks: str | None = Field(default=None, max_length=500)


class AdminReferralItem(BaseModel):
    """Admin referral code and redemption summary."""

    id: uuid.UUID
    code: str
    owner_user_id: uuid.UUID
    owner_email: str
    is_active: bool
    redemption_count: int
    created_at: datetime


class AdminReferralListResponse(BaseModel):
    """Paginated referral list."""

    items: list[AdminReferralItem]
    total: int


class AdminLedgerEntryItem(BaseModel):
    """Read-only append-only ledger entry."""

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


class AdminLedgerListResponse(BaseModel):
    """Paginated read-only ledger response."""

    items: list[AdminLedgerEntryItem]
    total: int


class AdminAuditEventItem(BaseModel):
    """Read-only immutable audit log entry."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    actor_user_id: uuid.UUID | None
    entity_type: str
    entity_id: str
    action: str
    old_values: dict[str, Any] | None
    new_values: dict[str, Any] | None
    ip_address: str | None
    user_agent: str | None
    created_at: datetime


class AdminAuditEventListResponse(BaseModel):
    """Paginated immutable audit log response."""

    items: list[AdminAuditEventItem]
    total: int


class AdminCauseFundsUpdateRequest(BaseModel):
    """Audited admin update to a cause goal, collected grants, or utilization totals."""

    goal_paise: int | None = Field(default=None, gt=0)
    target_collected_paise: int | None = Field(default=None, ge=0)
    target_utilized_paise: int | None = Field(default=None, ge=0)
    reason: str = Field(..., min_length=3, max_length=500)


class AdminCauseFundsUpdateResponse(BaseModel):
    """Updated financial snapshot after an audited admin funds update."""

    cause_id: uuid.UUID
    goal_paise: int
    total_collected_paise: int
    total_utilized_paise: int
    available_balance_paise: int
