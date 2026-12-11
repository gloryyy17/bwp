"""Pydantic schemas for M7 admin-web overview, users, referrals, read-only ledger, and audit log."""

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.models.ledger import LedgerEntryType
from app.models.user import AccountStatus, KYCStatus


class AdminOverviewResponse(BaseModel):
    """Aggregate platform metrics for the admin overview dashboard."""

    total_users: int
    pending_kyc_count: int
    active_causes_count: int
    total_donated_paise: int
    total_audit_events: int


class AdminUserItem(BaseModel):
    """User summary for admin management."""

    id: uuid.UUID
    full_name: str
    email: str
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
    """Read-only referral code and redemption summary."""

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
    created_at: datetime


class AdminAuditListResponse(BaseModel):
    """Paginated audit log response."""

    items: list[AdminAuditEventItem]
    total: int
