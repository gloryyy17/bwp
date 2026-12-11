"""M3 KYC submission, status, reviewer queue, review, and decision endpoints."""

import uuid

from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_admin_reauth, require_roles
from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.models.user import KYCStatus, User
from app.schemas.kyc import (
    KYCDecideRequest,
    KYCDecideResponse,
    KYCFieldConfigItem,
    KYCFieldConfigListResponse,
    KYCFieldConfigUpdateRequest,
    KYCQueueResponse,
    KYCStatusResponse,
    KYCSubmissionReviewResponse,
    KYCSubmissionSummary,
    KYCSubmitRequest,
)
from app.services.kyc import (
    decide_kyc_submission,
    get_active_kyc_fields,
    get_kyc_submission_review,
    get_user_kyc_status,
    list_kyc_queue,
    replace_kyc_fields,
    submit_kyc,
)

router = APIRouter(prefix="/kyc", tags=["KYC"])


def _client_meta(request: Request) -> tuple[str | None, str | None]:
    ip_address = request.client.host if request.client else None
    user_agent = request.headers.get("User-Agent")
    return ip_address, user_agent


@router.get("/fields", response_model=KYCFieldConfigListResponse)
def get_kyc_fields(
    _: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> KYCFieldConfigListResponse:
    """Return active configurable KYC fields."""
    fields = [KYCFieldConfigItem.model_validate(f) for f in get_active_kyc_fields(db)]
    return KYCFieldConfigListResponse(fields=fields)


@router.put("/fields", response_model=KYCFieldConfigListResponse)
def update_kyc_fields(
    payload: KYCFieldConfigUpdateRequest,
    request: Request,
    admin_user: User = Depends(require_admin_reauth),
    db: Session = Depends(get_db),
) -> KYCFieldConfigListResponse:
    """Replace configurable KYC fields (Admin only)."""
    ip_address, user_agent = _client_meta(request)
    updated = replace_kyc_fields(
        db=db,
        admin_user=admin_user,
        items=payload.fields,
        ip_address=ip_address,
        user_agent=user_agent,
    )
    return KYCFieldConfigListResponse(fields=updated)


@router.post(
    "/submit",
    response_model=KYCSubmissionSummary,
    status_code=status.HTTP_201_CREATED,
)
def submit_kyc_endpoint(
    payload: KYCSubmitRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> KYCSubmissionSummary:
    """Submit a KYC document reference (private bucket key) and configured fields."""
    ip_address, user_agent = _client_meta(request)
    return submit_kyc(
        db=db,
        user=current_user,
        payload=payload,
        ip_address=ip_address,
        user_agent=user_agent,
    )


@router.get("/status", response_model=KYCStatusResponse)
def get_kyc_status_endpoint(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> KYCStatusResponse:
    """Return the authenticated user's KYC status and latest submission summary."""
    return get_user_kyc_status(db=db, user=current_user)


@router.get("/queue", response_model=KYCQueueResponse)
def get_kyc_queue_endpoint(
    status_filter: KYCStatus | None = Query(default=KYCStatus.SUBMITTED, alias="status"),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    _: User = Depends(require_roles("SUPER_ADMIN", "ADMIN", "KYC_REVIEWER")),
    db: Session = Depends(get_db),
) -> KYCQueueResponse:
    """List KYC submissions in the review queue (Super Admin / KYC Reviewer)."""
    return list_kyc_queue(db=db, status_filter=status_filter, limit=limit, offset=offset)


@router.get("/submissions/{submission_id}", response_model=KYCSubmissionReviewResponse)
def review_kyc_submission_endpoint(
    submission_id: uuid.UUID,
    _: User = Depends(require_roles("SUPER_ADMIN", "ADMIN", "KYC_REVIEWER")),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> KYCSubmissionReviewResponse:
    """Fetch KYC submission details with a 5-minute presigned document URL."""
    return get_kyc_submission_review(db=db, submission_id=submission_id, settings=settings)


@router.post("/submissions/{submission_id}/decide", response_model=KYCDecideResponse)
def decide_kyc_submission_endpoint(
    submission_id: uuid.UUID,
    payload: KYCDecideRequest,
    request: Request,
    reviewer: User = Depends(require_roles("SUPER_ADMIN", "ADMIN", "KYC_REVIEWER")),
    db: Session = Depends(get_db),
) -> KYCDecideResponse:
    """Approve, reject, or request correction on a KYC submission."""
    ip_address, user_agent = _client_meta(request)
    return decide_kyc_submission(
        db=db,
        submission_id=submission_id,
        reviewer=reviewer,
        payload=payload,
        ip_address=ip_address,
        user_agent=user_agent,
    )
