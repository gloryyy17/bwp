"""Welfare causes and utilization report API endpoints."""

import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_request_context, get_user_roles, require_roles
from app.core.database import get_db
from app.models.cause import CauseStatus
from app.models.user import User
from app.schemas.cause import (
    CauseCreateRequest,
    CauseDetailResponse,
    CauseRead,
    CauseStatusHistoryRead,
    CauseUpdateRequest,
    UtilizationReportCreateRequest,
    UtilizationReportRead,
    UtilizationReportVerifyRequest,
)
from app.services.audit import RequestContext
from app.services.cause import (
    create_cause,
    get_cause_detail,
    list_causes,
    submit_utilization_report,
    update_cause,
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
    return CauseRead.model_validate(cause)


@router.get("", response_model=list[CauseRead], summary="List welfare causes")
def get_causes(
    status_filter: CauseStatus | None = Query(default=None),
    category: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> list[CauseRead]:
    """List causes optionally filtered by status or category."""
    items = list_causes(
        db,
        status_filter=status_filter,
        category=category,
        limit=limit,
        offset=offset,
    )
    return [CauseRead.model_validate(item) for item in items]


@router.get(
    "/{cause_id}",
    response_model=CauseDetailResponse,
    summary="Get cause details, status history, and utilization reports",
)
def get_cause(cause_id: uuid.UUID, db: Session = Depends(get_db)) -> CauseDetailResponse:
    """Fetch full details for a single cause."""
    cause, history, reports = get_cause_detail(db, cause_id=cause_id)
    return CauseDetailResponse(
        cause=CauseRead.model_validate(cause),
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
    return CauseRead.model_validate(updated)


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
    summary="Verify or reject a utilization report (Reviewer / Admin)",
)
def review_utilization_report(
    report_id: uuid.UUID,
    payload: UtilizationReportVerifyRequest,
    reviewer: User = Depends(require_roles("KYC_REVIEWER", "ADMIN", "SUPER_ADMIN")),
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
