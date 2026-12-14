"""Welfare cause endpoints: images, goals, translations, impact examples, and reports."""

import uuid

from fastapi import APIRouter, Depends, Query, Request, Response, status
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.core.database import get_db
from app.models.cause import CauseStatus, ContentLocale
from app.models.user import User
from app.schemas.cause import (
    CauseCreateRequest,
    CauseDetailResponse,
    CauseRead,
    CauseTranslationResponse,
    CauseTranslationsUpdateRequest,
    CauseUpdateRequest,
    ImpactExampleCreateRequest,
    ImpactExampleResponse,
    ImpactExampleReviewRequest,
    UtilizationReportCreateRequest,
    UtilizationReportRead,
    UtilizationReportVerifyRequest,
)
from app.services.cause import (
    create_cause,
    create_impact_example,
    create_utilization_report,
    get_cause_detail,
    list_causes,
    review_impact_example,
    update_cause,
    upsert_cause_translations,
    verify_utilization_report,
)

router = APIRouter(prefix="/causes", tags=["Causes"])


def _client_meta(request: Request) -> tuple[str | None, str | None]:
    ip_address = request.client.host if request.client else None
    user_agent = request.headers.get("User-Agent")
    return ip_address, user_agent


@router.get("", response_model=list[CauseRead])
def get_causes(
    response: Response,
    status_filter: CauseStatus | None = Query(default=None),
    locale: ContentLocale = Query(default=ContentLocale.EN),
    include_all: bool = Query(default=False),
    db: Session = Depends(get_db),
) -> list[CauseRead]:
    """List public welfare causes with live funds, images, goals, and localized translations."""
    response.headers["Cache-Control"] = "no-store"
    return list_causes(
        db=db,
        status_filter=status_filter,
        locale=locale,
        include_all=include_all,
    )


@router.post("", response_model=CauseRead, status_code=status.HTTP_201_CREATED)
def create_cause_endpoint(
    payload: CauseCreateRequest,
    request: Request,
    actor: User = Depends(require_roles("ADMIN", "SUPER_ADMIN", "CONTENT_ADMIN", "ORGANIZATION")),
    db: Session = Depends(get_db),
) -> CauseRead:
    """Create a welfare cause (Admin / Organization)."""
    ip_address, user_agent = _client_meta(request)
    return create_cause(
        db=db, actor=actor, payload=payload, ip_address=ip_address, user_agent=user_agent
    )


@router.get("/{cause_id}", response_model=CauseDetailResponse)
def get_cause_detail_endpoint(
    cause_id: uuid.UUID,
    response: Response,
    locale: ContentLocale = Query(default=ContentLocale.EN),
    db: Session = Depends(get_db),
) -> CauseDetailResponse:
    """Fetch cause details, live fund totals, status history, and utilization reports."""
    response.headers["Cache-Control"] = "no-store"
    return get_cause_detail(db=db, cause_id=cause_id, locale=locale)


@router.patch("/{cause_id}", response_model=CauseRead)
def update_cause_endpoint(
    cause_id: uuid.UUID,
    payload: CauseUpdateRequest,
    request: Request,
    actor: User = Depends(require_roles("ADMIN", "SUPER_ADMIN", "CONTENT_ADMIN", "ORGANIZATION")),
    db: Session = Depends(get_db),
) -> CauseRead:
    """Update cause details, image_url, goal_paise, or status."""
    ip_address, user_agent = _client_meta(request)
    return update_cause(
        db=db,
        cause_id=cause_id,
        actor=actor,
        payload=payload,
        ip_address=ip_address,
        user_agent=user_agent,
    )


@router.put("/{cause_id}/translations", response_model=list[CauseTranslationResponse])
def upsert_translations_endpoint(
    cause_id: uuid.UUID,
    payload: CauseTranslationsUpdateRequest,
    request: Request,
    actor: User = Depends(require_roles("ADMIN", "SUPER_ADMIN", "CONTENT_ADMIN")),
    db: Session = Depends(get_db),
) -> list[CauseTranslationResponse]:
    """Upsert localized en/mr/hi translations for a cause."""
    ip_address, user_agent = _client_meta(request)
    return upsert_cause_translations(
        db=db,
        cause_id=cause_id,
        actor=actor,
        items=payload.translations,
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
    actor: User = Depends(require_roles("ADMIN", "SUPER_ADMIN", "CONTENT_ADMIN", "ORGANIZATION")),
    db: Session = Depends(get_db),
) -> ImpactExampleResponse:
    """Add a concrete impact example for a cause."""
    ip_address, user_agent = _client_meta(request)
    return create_impact_example(
        db=db,
        cause_id=cause_id,
        actor=actor,
        payload=payload,
        ip_address=ip_address,
        user_agent=user_agent,
    )


@router.post("/impact-examples/{example_id}/review", response_model=ImpactExampleResponse)
def review_impact_example_endpoint(
    example_id: uuid.UUID,
    payload: ImpactExampleReviewRequest,
    request: Request,
    admin_user: User = Depends(require_roles("ADMIN", "SUPER_ADMIN", "CONTENT_ADMIN")),
    db: Session = Depends(get_db),
) -> ImpactExampleResponse:
    """Approve or reject a pending impact example."""
    ip_address, user_agent = _client_meta(request)
    return review_impact_example(
        db=db,
        example_id=example_id,
        admin_user=admin_user,
        payload=payload,
        ip_address=ip_address,
        user_agent=user_agent,
    )


@router.post(
    "/{cause_id}/utilization-reports",
    response_model=UtilizationReportRead,
    status_code=status.HTTP_201_CREATED,
)
def submit_utilization_report_endpoint(
    cause_id: uuid.UUID,
    payload: UtilizationReportCreateRequest,
    request: Request,
    actor: User = Depends(require_roles("ADMIN", "SUPER_ADMIN", "CONTENT_ADMIN", "ORGANIZATION")),
    db: Session = Depends(get_db),
) -> UtilizationReportRead:
    """Submit a utilization report for a cause."""
    ip_address, user_agent = _client_meta(request)
    return create_utilization_report(
        db=db,
        cause_id=cause_id,
        actor=actor,
        payload=payload,
        ip_address=ip_address,
        user_agent=user_agent,
    )


@router.post("/utilization-reports/{report_id}/verify", response_model=UtilizationReportRead)
def verify_utilization_report_endpoint(
    report_id: uuid.UUID,
    payload: UtilizationReportVerifyRequest,
    request: Request,
    admin_user: User = Depends(
        require_roles("ADMIN", "SUPER_ADMIN", "FINANCE_ADMIN", "CONTENT_ADMIN")
    ),
    db: Session = Depends(get_db),
) -> UtilizationReportRead:
    """Verify or reject a utilization report."""
    ip_address, user_agent = _client_meta(request)
    return verify_utilization_report(
        db=db,
        report_id=report_id,
        admin_user=admin_user,
        payload=payload,
        ip_address=ip_address,
        user_agent=user_agent,
    )
