"""Pydantic v2 schemas for M0 contract mock endpoints."""

from pydantic import BaseModel, Field

from app.models.cause import CauseStatus
from app.models.user import KYCStatus


class MockStatusResponse(BaseModel):
    """Indicates mock contract mode status and safety guarantees."""

    mock: bool = True
    environment: str
    notice: str
    mocked_endpoints: list[str]
    database_required_endpoints: list[str]


class MockCauseItem(BaseModel):
    """Sample cause payload matching the M0 Cause contract."""

    id: str
    title: str
    description: str
    category: str
    status: CauseStatus
    min_allocation_paise: int = Field(gt=0)


class MockCauseListResponse(BaseModel):
    """Mocked list of active welfare causes."""

    mock: bool = True
    notice: str
    items: list[MockCauseItem]


class MockDonationPreviewRequest(BaseModel):
    """Request payload for previewing a cause-allocated donation in integer paise."""

    cause_id: str
    amount_paise: int = Field(gt=0, description="Donation amount in integer paise")
    currency: str = Field(default="INR", min_length=3, max_length=3)


class MockDonationPreviewResponse(BaseModel):
    """Non-transactional mock preview response; creates no payment or ledger record."""

    mock: bool = True
    notice: str
    cause_id: str
    amount_paise: int = Field(gt=0)
    currency: str
    simulated_provider: str = "MOCK"
    creates_verified_payment: bool = False
    creates_ledger_entry: bool = False


class MockKYCStatusResponse(BaseModel):
    """Mocked KYC review status payload for frontend integration."""

    mock: bool = True
    notice: str
    kyc_status: KYCStatus
    can_donate: bool
