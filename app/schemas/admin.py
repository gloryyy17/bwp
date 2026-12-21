"""Pydantic response schemas for administrative dashboard data."""

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.models.donation import DonationIntentStatus
from app.models.payment import PaymentAttemptStatus, PaymentProvider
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


class AdminCauseFundsUpdateRequest(BaseModel):
    """Audited admin changes to a cause goal and funding totals."""

    goal_paise: int | None = Field(default=None, gt=0)
    target_collected_paise: int | None = Field(default=None, ge=0)
    target_utilized_paise: int | None = Field(default=None, ge=0)
    reason: str = Field(min_length=3, max_length=1000)

    @field_validator("reason")
    @classmethod
    def strip_reason(cls, value: str) -> str:
        reason = value.strip()
        if not reason:
            raise ValueError("Reason must not be blank.")
        return reason

    @model_validator(mode="after")
    def require_update(self) -> "AdminCauseFundsUpdateRequest":
        if (
            self.goal_paise is None
            and self.target_collected_paise is None
            and self.target_utilized_paise is None
        ):
            raise ValueError("At least one cause funding value must be provided.")
        return self


class AdminCauseFundsUpdateResponse(BaseModel):
    """Updated goal and computed cause funding totals."""

    cause_id: uuid.UUID
    goal_paise: int
    total_collected_paise: int
    total_utilized_paise: int
    available_balance_paise: int


class AdminDonationAllocationRead(BaseModel):
    """Per-cause allocation line within an admin donation view."""

    cause_id: uuid.UUID
    cause_title: str
    amount_paise: int


class AdminDonationRead(BaseModel):
    """Aggregated donation and contribution record for administrative review."""

    id: uuid.UUID
    donor_user_id: uuid.UUID
    donor_full_name: str
    donor_email: str
    idempotency_key: str
    amount_paise: int
    currency: str
    status: DonationIntentStatus
    payment_attempt_id: uuid.UUID | None = None
    payment_provider: PaymentProvider | None = None
    payment_status: PaymentAttemptStatus | None = None
    verified_payment_id: uuid.UUID | None = None
    allocations: list[AdminDonationAllocationRead]
    created_at: datetime


class AdminDonationListRead(BaseModel):
    """Paginated administrative donations and contributions list."""

    items: list[AdminDonationRead]
    total: int
