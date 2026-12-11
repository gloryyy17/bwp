"""M4 endpoints for welfare causes, en/mr/hi translations, and approved-only impact examples."""

import uuid

from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy.orm import Session

from app.api.deps import require_admin_reauth, require_roles
from app.core.database import get_db
from app.models.cause import CauseStatus, ContentLocale
from app.models.user import User
from app.schemas.cause import (
    CauseAdminDetailResponse,
    CauseCreateRequest,
    CauseListResponse,
    CauseResponse,
    CauseTranslationPayload,
    CauseTranslationUpsertRequest,
    CauseUpdateRequest,
    ImpactExampleCreateRequest,
    ImpactExampleDecideRequest,
    ImpactExampleResponse,
    UtilizationReportCreateRequest,
    UtilizationReportDecideRequest,
    UtilizationReportResponse,
)
from app.services.cause import (
    create_cause,
    create_impact_example,
    create_utilization_report,
    decide_impact_example,
    decide_utilization_report,
    get_cause_admin_detail,
    get_cause_detail,
    list_causes,
    update_cause,
    upsert_cause_translation,
)
from app.services.seed_causes import seed_sample_causes

router = APIRouter(prefix="/causes", tags=["Causes"])


def _client_meta(request: Request) -> tuple[str | None, str | None]:
    ip_address = request.client.host if request.client else None
    user_agent = request.headers.get("User-Agent")
    return ip_address, user_agent


@router.get("", response_model=CauseListResponse)
def list_causes_endpoint(
    locale: ContentLocale = Query(default=ContentLocale.EN),
    status_filter: CauseStatus | None = Query(default=CauseStatus.ACTIVE, alias="status"),
    category: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> CauseListResponse:
    """List causes in en/mr/hi with approved-only impact examples."""
    return list_causes(
        db=db,
        locale=locale,
        status_filter=status_filter,
        category=category,
        limit=limit,
        offset=offset,
    )


@router.post("/seed", status_code=status.HTTP_200_OK)
def seed_causes_endpoint(
    admin_user: User = Depends(require_roles("SUPER_ADMIN", "ADMIN")),
    db: Session = Depends(get_db),
) -> dict[str, int]:
    """Idempotently seed 6 synthetic sample causes (Admin only)."""
    created = seed_sample_causes(db=db, actor_user_id=admin_user.id)
    return {"created": created}


@router.get("/{cause_id}", response_model=CauseResponse)
def get_cause_endpoint(
    cause_id: uuid.UUID,
    locale: ContentLocale = Query(default=ContentLocale.EN),
    db: Session = Depends(get_db),
) -> CauseResponse:
    """Get localized cause detail with approved-only impact examples."""
    return get_cause_detail(db=db, cause_id=cause_id, locale=locale)


@router.get("/{cause_id}/admin", response_model=CauseAdminDetailResponse)
def get_cause_admin_endpoint(
    cause_id: uuid.UUID,
    locale: ContentLocale = Query(default=ContentLocale.EN),
    _: User = Depends(require_roles("SUPER_ADMIN", "ADMIN", "CONTENT_ADMIN", "CONTENT_MANAGER")),
    db: Session = Depends(get_db),
) -> CauseAdminDetailResponse:
    """Get full admin view of a cause including all translations and pending impact examples."""
    return get_cause_admin_detail(db=db, cause_id=cause_id, locale=locale)


@router.post("", response_model=CauseAdminDetailResponse, status_code=status.HTTP_201_CREATED)
def create_cause_endpoint(
    payload: CauseCreateRequest,
    request: Request,
    admin_user: User = Depends(
        require_roles("SUPER_ADMIN", "ADMIN", "CONTENT_ADMIN", "CONTENT_MANAGER")
    ),
    db: Session = Depends(get_db),
) -> CauseAdminDetailResponse:
    """Create a welfare cause (Admin / Content Manager)."""
    ip_address, user_agent = _client_meta(request)
    return create_cause(
        db=db,
        admin_user=admin_user,
        payload=payload,
        ip_address=ip_address,
        user_agent=user_agent,
    )


@router.patch("/{cause_id}", response_model=CauseAdminDetailResponse)
def update_cause_endpoint(
    cause_id: uuid.UUID,
    payload: CauseUpdateRequest,
    request: Request,
    admin_user: User = Depends(
        require_roles("SUPER_ADMIN", "ADMIN", "CONTENT_ADMIN", "CONTENT_MANAGER")
    ),
    db: Session = Depends(get_db),
) -> CauseAdminDetailResponse:
    """Update cause details or status (Admin / Content Manager)."""
    ip_address, user_agent = _client_meta(request)
    return update_cause(
        db=db,
        cause_id=cause_id,
        admin_user=admin_user,
        payload=payload,
        ip_address=ip_address,
        user_agent=user_agent,
    )


@router.put("/{cause_id}/translations/{locale}", response_model=CauseTranslationPayload)
def upsert_cause_translation_endpoint(
    cause_id: uuid.UUID,
    locale: ContentLocale,
    payload: CauseTranslationUpsertRequest,
    request: Request,
    admin_user: User = Depends(
        require_roles("SUPER_ADMIN", "ADMIN", "CONTENT_ADMIN", "CONTENT_MANAGER")
    ),
    db: Session = Depends(get_db),
) -> CauseTranslationPayload:
    """Create or update localized content (en/mr/hi) for a cause."""
    ip_address, user_agent = _client_meta(request)
    return upsert_cause_translation(
        db=db,
        cause_id=cause_id,
        locale=locale,
        admin_user=admin_user,
        payload=payload,
        ip_address=ip_address,
        user_agent=user_agent,
    )


@router.post(
    "/{cause_id}/impact-examples",
    response_model=ImpactExampleResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_impact_example_endpoint(
    cause_id: uuid.UUID,
    payload: ImpactExampleCreateRequest,
    request: Request,
    actor_user: User = Depends(
        require_roles("SUPER_ADMIN", "ADMIN", "CONTENT_ADMIN", "CONTENT_MANAGER")
    ),
    db: Session = Depends(get_db),
) -> ImpactExampleResponse:
    """Create a PENDING impact example in paise for a cause."""
    ip_address, user_agent = _client_meta(request)
    return create_impact_example(
        db=db,
        cause_id=cause_id,
        actor_user=actor_user,
        payload=payload,
        ip_address=ip_address,
        user_agent=user_agent,
    )


@router.post("/impact-examples/{example_id}/decide", response_model=ImpactExampleResponse)
def decide_impact_example_endpoint(
    example_id: uuid.UUID,
    payload: ImpactExampleDecideRequest,
    request: Request,
    admin_user: User = Depends(require_admin_reauth),
    db: Session = Depends(get_db),
) -> ImpactExampleResponse:
    """Approve or reject an impact example (Admin only)."""
    ip_address, user_agent = _client_meta(request)
    return decide_impact_example(
        db=db,
        example_id=example_id,
        admin_user=admin_user,
        payload=payload,
        ip_address=ip_address,
        user_agent=user_agent,
    )


@router.post(
    "/{cause_id}/utilization-reports",
    response_model=UtilizationReportResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_utilization_report_endpoint(
    cause_id: uuid.UUID,
    payload: UtilizationReportCreateRequest,
    request: Request,
    actor_user: User = Depends(
        require_roles("SUPER_ADMIN", "ADMIN", "CONTENT_ADMIN", "CONTENT_MANAGER")
    ),
    db: Session = Depends(get_db),
) -> UtilizationReportResponse:
    """Submit a fund utilization report for a cause (starts as SUBMITTED)."""
    ip_address, user_agent = _client_meta(request)
    return create_utilization_report(
        db=db,
        cause_id=cause_id,
        actor_user=actor_user,
        payload=payload,
        ip_address=ip_address,
        user_agent=user_agent,
    )


@router.post("/utilization-reports/{report_id}/decide", response_model=UtilizationReportResponse)
def decide_utilization_report_endpoint(
    report_id: uuid.UUID,
    payload: UtilizationReportDecideRequest,
    request: Request,
    admin_user: User = Depends(require_admin_reauth),
    db: Session = Depends(get_db),
) -> UtilizationReportResponse:
    """Verify or reject a utilization report (Super Admin with re-auth)."""
    ip_address, user_agent = _client_meta(request)
    return decide_utilization_report(
        db=db,
        report_id=report_id,
        admin_user=admin_user,
        payload=payload,
        ip_address=ip_address,
        user_agent=user_agent,
    )
