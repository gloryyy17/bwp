"""Welfare causes and utilization report API endpoints."""

import uuid

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.api.deps import (
    get_current_user,
    get_optional_user,
    get_request_context,
    get_user_roles,
    require_roles,
)
from app.core.database import get_db
from app.models.cause import CauseStatus, ContentLocale
from app.models.user import User
from app.schemas.cause import (
    CauseCreateRequest,
    CauseDetailResponse,
    CauseRead,
    CauseStatusHistoryRead,
    CauseTranslationRead,
    CauseTranslationsUpdateRequest,
    CauseUpdateRequest,
    ImpactExampleCreateRequest,
    ImpactExampleRead,
    ImpactExampleReviewRequest,
    UtilizationReportCreateRequest,
    UtilizationReportRead,
    UtilizationReportVerifyRequest,
)
from app.services.audit import RequestContext
from app.services.cause import (
    create_cause,
    create_impact_example,
    get_cause_detail,
    list_causes,
    review_impact_example,
    serialize_cause,
    submit_utilization_report,
    update_cause,
    upsert_cause_translations,
    verify_utilization_report,
)

router = APIRouter(prefix="/causes", tags=["Causes & Utilization"])


@router.post(
    "",
    response_model=CauseRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new welfare cause (Organization / Admin)",
)
def create_welfare_cause(
    payload: CauseCreateRequest,
    actor: User = Depends(require_roles("ORGANIZATION", "ADMIN", "SUPER_ADMIN")),
    db: Session = Depends(get_db),
    context: RequestContext = Depends(get_request_context),
) -> CauseRead:
    """Create an active cause and record initial status history."""
    cause = create_cause(db, payload=payload, actor=actor, context=context)
    return serialize_cause(db, cause)


@router.get("", response_model=list[CauseRead], summary="List welfare causes")
def get_causes(
    response: Response,
    status_filter: CauseStatus | None = Query(default=None),
    category: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    locale: ContentLocale = Query(default=ContentLocale.EN),
    include_all: bool = Query(default=False),
    optional_user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
) -> list[CauseRead]:
    """List causes with optional filters and localized content."""
    response.headers["Cache-Control"] = "no-store"
    effective_status = status_filter
    if effective_status is None:
        can_view_all = False
        if include_all and optional_user is not None:
            roles = set(get_user_roles(db, optional_user.id))
            can_view_all = bool(roles & {"ADMIN", "SUPER_ADMIN", "CONTENT_ADMIN"})
        if not can_view_all:
            effective_status = CauseStatus.ACTIVE
    items = list_causes(
        db,
        status_filter=effective_status,
        category=category,
        limit=limit,
        offset=offset,
    )
    return [serialize_cause(db, item, locale=locale) for item in items]


@router.get(
    "/{cause_id}",
    response_model=CauseDetailResponse,
    summary="Get cause details, status history, and utilization reports",
)
def get_cause(
    cause_id: uuid.UUID,
    response: Response,
    locale: ContentLocale = Query(default=ContentLocale.EN),
    db: Session = Depends(get_db),
) -> CauseDetailResponse:
    """Fetch full details for a single cause."""
    response.headers["Cache-Control"] = "no-store"
    cause, history, reports = get_cause_detail(db, cause_id=cause_id)
    return CauseDetailResponse(
        cause=serialize_cause(db, cause, locale=locale),
        status_history=[CauseStatusHistoryRead.model_validate(item) for item in history],
        utilization_reports=[UtilizationReportRead.model_validate(rep) for rep in reports],
    )


@router.patch(
    "/{cause_id}",
    response_model=CauseRead,
    summary="Update cause metadata or transition cause status",
)
def patch_cause(
    cause_id: uuid.UUID,
    payload: CauseUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    context: RequestContext = Depends(get_request_context),
) -> CauseRead:
    """Update a cause (owning organization or ADMIN/SUPER_ADMIN)."""
    roles = set(get_user_roles(db, current_user.id))
    is_admin = bool(roles & {"ADMIN", "SUPER_ADMIN"})
    updated = update_cause(
        db,
        cause_id=cause_id,
        payload=payload,
        actor=current_user,
        is_admin=is_admin,
        context=context,
    )
    return serialize_cause(db, updated)


@router.put(
    "/{cause_id}/translations",
    response_model=list[CauseTranslationRead],
    summary="Create or update localized cause content",
)
def save_cause_translations(
    cause_id: uuid.UUID,
    payload: CauseTranslationsUpdateRequest,
    actor: User = Depends(require_roles("ADMIN", "SUPER_ADMIN", "CONTENT_ADMIN")),
    db: Session = Depends(get_db),
    context: RequestContext = Depends(get_request_context),
) -> list[CauseTranslationRead]:
    """Upsert localized title, description, and category labels."""
    translations = upsert_cause_translations(
        db,
        cause_id=cause_id,
        items=payload.translations,
        actor=actor,
        context=context,
    )
    return [CauseTranslationRead.model_validate(item) for item in translations]


@router.post(
    "/{cause_id}/impact-examples",
    response_model=ImpactExampleRead,
    status_code=status.HTTP_201_CREATED,
    summary="Add a cause impact example",
)
def add_impact_example(
    cause_id: uuid.UUID,
    payload: ImpactExampleCreateRequest,
    actor: User = Depends(require_roles("ADMIN", "SUPER_ADMIN", "CONTENT_ADMIN")),
    db: Session = Depends(get_db),
    context: RequestContext = Depends(get_request_context),
) -> ImpactExampleRead:
    """Create a pending impact example for admin review."""
    example = create_impact_example(
        db,
        cause_id=cause_id,
        payload=payload,
        actor=actor,
        context=context,
    )
    return ImpactExampleRead.model_validate(example)


@router.post(
    "/impact-examples/{example_id}/review",
    response_model=ImpactExampleRead,
    summary="Approve or reject an impact example",
)
def review_cause_impact_example(
    example_id: uuid.UUID,
    payload: ImpactExampleReviewRequest,
    reviewer: User = Depends(require_roles("ADMIN", "SUPER_ADMIN", "CONTENT_ADMIN")),
    db: Session = Depends(get_db),
    context: RequestContext = Depends(get_request_context),
) -> ImpactExampleRead:
    """Record a moderation decision for an impact example."""
    example = review_impact_example(
        db,
        example_id=example_id,
        new_status=payload.status,
        reviewer=reviewer,
        context=context,
    )
    return ImpactExampleRead.model_validate(example)


@router.post(
    "/{cause_id}/utilization-reports",
    response_model=UtilizationReportRead,
    status_code=status.HTTP_201_CREATED,
    summary="Submit a fund utilization report for a cause",
)
def create_utilization_report(
    cause_id: uuid.UUID,
    payload: UtilizationReportCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    context: RequestContext = Depends(get_request_context),
) -> UtilizationReportRead:
    """Submit a fund utilization report with evidence reference."""
    roles = set(get_user_roles(db, current_user.id))
    is_admin = bool(roles & {"ADMIN", "SUPER_ADMIN"})
    report = submit_utilization_report(
        db,
        cause_id=cause_id,
        payload=payload,
        actor=current_user,
        is_admin=is_admin,
        context=context,
    )
    return UtilizationReportRead.model_validate(report)


@router.post(
    "/utilization-reports/{report_id}/verify",
    response_model=UtilizationReportRead,
    summary="Verify or reject a utilization report (Super Admin only)",
)
def review_utilization_report(
    report_id: uuid.UUID,
    payload: UtilizationReportVerifyRequest,
    reviewer: User = Depends(require_roles("SUPER_ADMIN")),
    db: Session = Depends(get_db),
    context: RequestContext = Depends(get_request_context),
) -> UtilizationReportRead:
    """Finalize verification status of a submitted utilization report."""
    report = verify_utilization_report(
        db,
        report_id=report_id,
        new_status=payload.status,
        reviewer=reviewer,
        context=context,
    )
    return UtilizationReportRead.model_validate(report)
