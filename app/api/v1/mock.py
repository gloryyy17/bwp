"""Contract mock endpoints for Person B and Person C when MOCK_MODE=true."""

from fastapi import APIRouter, Depends, HTTPException, status

from app.core.config import Settings, get_settings
from app.models.cause import CauseStatus
from app.models.user import KYCStatus
from app.schemas.mock import (
    MockCauseItem,
    MockCauseListResponse,
    MockDonationPreviewRequest,
    MockDonationPreviewResponse,
    MockKYCStatusResponse,
    MockStatusResponse,
)

MOCK_NOTICE = "MOCK_MODE response only; no real payment, money movement, or DB ledger write."

router = APIRouter(prefix="/mock", tags=["Contract Mock"])


def require_mock_mode(settings: Settings = Depends(get_settings)) -> Settings:
    """Block mock endpoints unless MOCK_MODE=true in a non-production environment."""
    if not settings.MOCK_MODE or settings.ENVIRONMENT == "production":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Mock contract endpoints are disabled unless MOCK_MODE=true.",
        )
    return settings


@router.get(
    "/status",
    response_model=MockStatusResponse,
    summary="Inspect active mock contract status",
)
def get_mock_status(settings: Settings = Depends(require_mock_mode)) -> MockStatusResponse:
    """Return mock mode status and list mocked vs database-backed endpoints."""
    return MockStatusResponse(
        mock=True,
        environment=settings.ENVIRONMENT,
        notice=MOCK_NOTICE,
        mocked_endpoints=[
            "GET /api/v1/mock/status",
            "GET /api/v1/mock/causes",
            "GET /api/v1/mock/kyc/status",
            "POST /api/v1/mock/donations/preview",
        ],
        database_required_endpoints=["GET /health"],
    )


@router.get(
    "/causes",
    response_model=MockCauseListResponse,
    summary="Mock cause catalog for contract integration",
)
def list_mock_causes(_: Settings = Depends(require_mock_mode)) -> MockCauseListResponse:
    """Return deterministic sample causes without touching the database."""
    return MockCauseListResponse(
        mock=True,
        notice=MOCK_NOTICE,
        items=[
            MockCauseItem(
                id="00000000-0000-4000-8000-000000000101",
                title="Monastic Healthcare & Medicine Support",
                description="Essential medical aid and clinic supplies for elderly monastics.",
                category="HEALTHCARE",
                status=CauseStatus.ACTIVE,
                min_allocation_paise=10000,
            ),
            MockCauseItem(
                id="00000000-0000-4000-8000-000000000102",
                title="Community Education & Scholarship Fund",
                description="Books, tuition support, and learning kits for rural students.",
                category="EDUCATION",
                status=CauseStatus.ACTIVE,
                min_allocation_paise=5000,
            ),
        ],
    )


@router.get(
    "/kyc/status",
    response_model=MockKYCStatusResponse,
    summary="Mock KYC status payload for client state testing",
)
def get_mock_kyc_status(_: Settings = Depends(require_mock_mode)) -> MockKYCStatusResponse:
    """Return a labeled sample KYC status payload without creating DB records."""
    return MockKYCStatusResponse(
        mock=True,
        notice=MOCK_NOTICE,
        kyc_status=KYCStatus.APPROVED,
        can_donate=True,
    )


@router.post(
    "/donations/preview",
    response_model=MockDonationPreviewResponse,
    summary="Preview donation payload without payment or ledger side effects",
)
def preview_mock_donation(
    payload: MockDonationPreviewRequest,
    _: Settings = Depends(require_mock_mode),
) -> MockDonationPreviewResponse:
    """Validate donation shape and return a clearly labeled non-transactional preview."""
    return MockDonationPreviewResponse(
        mock=True,
        notice=MOCK_NOTICE,
        cause_id=payload.cause_id,
        amount_paise=payload.amount_paise,
        currency=payload.currency.upper(),
        simulated_provider="MOCK",
        creates_verified_payment=False,
        creates_ledger_entry=False,
    )
