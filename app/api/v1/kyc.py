"""Unified KYC endpoints: dynamic fields, submission, status, review, and decisions."""

import uuid

from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.api.v1.admin_deps import require_admin_reauth
from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.models.user import KYCStatus, User
from app.schemas.kyc import (
    KYCFieldConfigItem,
    KYCFieldConfigListResponse,
    KYCFieldConfigUpdateRequest,
    KYCReviewDecisionRequest,
    KYCReviewDecisionResponse,
    KYCStatusResponse,
    KYCSubmissionCreate,
    KYCSubmissionRead,
    KYCSubmissionReviewResponse,
)
from app.services.kyc import (
    decide_kyc_submission,
    get_active_kyc_fields,
    get_kyc_submission_review,
    get_user_kyc_status,
    list_kyc_queue_legacy,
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
    """Replace configurable KYC fields (Admin + Re-auth required)."""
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
    "/submissions",
    response_model=KYCSubmissionRead,
    status_code=status.HTTP_201_CREATED,
)
def submit_kyc_submission(
    payload: KYCSubmissionCreate,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> KYCSubmissionRead:
    """Submit a private KYC document reference for Admin review."""
    ip_address, user_agent = _client_meta(request)
    return submit_kyc(
        db=db,
        user=current_user,
        payload=payload,
        ip_address=ip_address,
        user_agent=user_agent,
    )


@router.post(
    "/submit",
    response_model=KYCSubmissionRead,
    status_code=status.HTTP_201_CREATED,
    include_in_schema=False,
)
def submit_kyc_alias(
    payload: KYCSubmissionCreate,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> KYCSubmissionRead:
    """Alias for /kyc/submissions."""
    return submit_kyc_submission(payload=payload, request=request, current_user=current_user, db=db)


@router.get("/status", response_model=KYCStatusResponse)
def get_kyc_status_endpoint(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> KYCStatusResponse:
    """Return the authenticated user's KYC status, submissions, and active dynamic fields."""
    return get_user_kyc_status(db=db, user=current_user)


@router.get("/queue", response_model=list[KYCSubmissionRead])
def get_kyc_review_queue(
    status_filter: KYCStatus | None = Query(default=None, alias="status"),
    _: User = Depends(require_roles("ADMIN", "SUPER_ADMIN", "KYC_REVIEWER")),
    db: Session = Depends(get_db),
) -> list[KYCSubmissionRead]:
    """List KYC submissions awaiting review."""
    return list_kyc_queue_legacy(db=db, status_filter=status_filter)


@router.get("/submissions/{submission_id}", response_model=KYCSubmissionReviewResponse)
def review_kyc_submission_detail(
    submission_id: uuid.UUID,
    _: User = Depends(require_roles("ADMIN", "SUPER_ADMIN", "KYC_REVIEWER")),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> KYCSubmissionReviewResponse:
    """Fetch KYC submission details with a 5-minute presigned document URL."""
    return get_kyc_submission_review(db=db, submission_id=submission_id, settings=settings)


@router.post("/submissions/{submission_id}/review", response_model=KYCReviewDecisionResponse)
def review_kyc_submission(
    submission_id: uuid.UUID,
    payload: KYCReviewDecisionRequest,
    request: Request,
    reviewer: User = Depends(require_roles("ADMIN", "SUPER_ADMIN", "KYC_REVIEWER")),
    db: Session = Depends(get_db),
) -> KYCReviewDecisionResponse:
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


@router.post(
    "/submissions/{submission_id}/decide",
    response_model=KYCReviewDecisionResponse,
    include_in_schema=False,
)
def decide_kyc_submission_alias(
    submission_id: uuid.UUID,
    payload: KYCReviewDecisionRequest,
    request: Request,
    reviewer: User = Depends(require_roles("ADMIN", "SUPER_ADMIN", "KYC_REVIEWER")),
    db: Session = Depends(get_db),
) -> KYCReviewDecisionResponse:
    """Alias for /kyc/submissions/{submission_id}/review."""
    return review_kyc_submission(
        submission_id=submission_id,
        payload=payload,
        request=request,
        reviewer=reviewer,
        db=db,
    )
