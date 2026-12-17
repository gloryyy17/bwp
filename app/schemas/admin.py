"""Pydantic response schemas for administrative dashboard data."""

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models.user import AccountStatus, KYCStatus


class AdminOverviewRead(BaseModel):
    """Aggregated counts and verified donation total for the admin dashboard."""

    total_users: int
    pending_kyc_count: int
    active_causes_count: int
    total_donated_paise: int
    total_audit_events: int


class AdminStatisticsMonthRead(BaseModel):
    """Verified donation, refund, and fund-utilization totals for one month."""

    period: str
    donations_paise: int
    refunds_paise: int
    net_donations_paise: int
    utilization_paise: int
    verified_donation_count: int


class AdminStatisticsRead(BaseModel):
    """Monthly financial series used by the admin dashboard chart."""

    months: list[AdminStatisticsMonthRead]


class AdminUserRead(BaseModel):
    """User fields needed by the administrative users table."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    full_name: str
    email: str
    kyc_status: KYCStatus
    account_status: AccountStatus
    roles: list[str]
    created_at: datetime


class AdminUserListRead(BaseModel):
    """Paginated administrative user list."""

    items: list[AdminUserRead]
    total: int


class AdminReferralRead(BaseModel):
    """Referral code fields needed by the administrative referrals table."""

    id: uuid.UUID
    code: str
    owner_user_id: uuid.UUID
    owner_email: str
    is_active: bool
    redemption_count: int
    created_at: datetime


class AdminReferralListRead(BaseModel):
    """Paginated administrative referral list."""

    items: list[AdminReferralRead]
    total: int
