"""Welfare cause lifecycle and fund utilization report services."""

import uuid

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import utc_now
from app.models.cause import (
    Cause,
    CauseStatus,
    CauseStatusHistory,
    UtilizationReport,
    UtilizationReportStatus,
)
from app.models.user import User
from app.schemas.cause import CauseCreateRequest, CauseUpdateRequest, UtilizationReportCreateRequest
from app.services.audit import RequestContext, record_audit_event


def create_cause(
    db: Session,
    *,
    payload: CauseCreateRequest,
    actor: User,
    context: RequestContext,
) -> Cause:
    """Create an active cause and initial status history entry."""
    cause = Cause(
        organization_user_id=actor.id,
        title=payload.title,
        description=payload.description,
        category=payload.category.upper(),
        status=CauseStatus.ACTIVE,
        min_allocation_paise=payload.min_allocation_paise,
    )
    db.add(cause)
    db.flush()

    db.add(
        CauseStatusHistory(
            cause_id=cause.id,
            previous_status=None,
            new_status=CauseStatus.ACTIVE,
            changed_by=actor.id,
            remarks="Cause created",
        )
    )
    record_audit_event(
        db,
        actor_user_id=actor.id,
        entity_type="cause",
        entity_id=cause.id,
        action="CAUSE_CREATED",
        new_values={
            "title": cause.title,
            "category": cause.category,
            "min_allocation_paise": cause.min_allocation_paise,
            "status": cause.status.value,
        },
        context=context,
    )
    db.commit()
    db.refresh(cause)
    return cause


def list_causes(
    db: Session,
    *,
    status_filter: CauseStatus | None,
    category: str | None,
    limit: int,
    offset: int,
) -> list[Cause]:
    """List causes with optional status and category filters."""
    stmt = select(Cause)
    if status_filter is not None:
        stmt = stmt.where(Cause.status == status_filter)
    if category is not None:
        stmt = stmt.where(Cause.category == category.strip().upper())
    stmt = stmt.order_by(Cause.created_at.desc()).offset(offset).limit(limit)
    return list(db.scalars(stmt).all())


def get_cause_detail(
    db: Session,
    *,
    cause_id: uuid.UUID,
) -> tuple[Cause, list[CauseStatusHistory], list[UtilizationReport]]:
    """Fetch a cause along with its status transitions and utilization reports."""
    cause = db.get(Cause, cause_id)
    if cause is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Cause not found.",
        )

    history = list(
        db.scalars(
            select(CauseStatusHistory)
            .where(CauseStatusHistory.cause_id == cause.id)
            .order_by(CauseStatusHistory.created_at.asc())
        ).all()
    )
    reports = list(
        db.scalars(
            select(UtilizationReport)
            .where(UtilizationReport.cause_id == cause.id)
            .order_by(UtilizationReport.submitted_at.desc())
        ).all()
    )
    return cause, history, reports


def update_cause(
    db: Session,
    *,
    cause_id: uuid.UUID,
    payload: CauseUpdateRequest,
    actor: User,
    is_admin: bool,
    context: RequestContext,
) -> Cause:
    """Update cause details and record status history if status transitions."""
    cause = db.get(Cause, cause_id)
    if cause is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Cause not found.",
        )
    if cause.organization_user_id != actor.id and not is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the owning organization or an admin can update this cause.",
        )

    old_values = {
        "title": cause.title,
        "category": cause.category,
        "min_allocation_paise": cause.min_allocation_paise,
        "status": cause.status.value,
    }

    if payload.title is not None:
        cause.title = payload.title.strip()
    if payload.description is not None:
        cause.description = payload.description.strip()
    if payload.category is not None:
        cause.category = payload.category.strip().upper()
    if payload.min_allocation_paise is not None:
        cause.min_allocation_paise = payload.min_allocation_paise

    if payload.status is not None and payload.status != cause.status:
        previous = cause.status
        cause.status = payload.status
        db.add(
            CauseStatusHistory(
                cause_id=cause.id,
                previous_status=previous,
                new_status=payload.status,
                changed_by=actor.id,
                remarks=payload.status_remarks,
            )
        )

    new_values = {
        "title": cause.title,
        "category": cause.category,
        "min_allocation_paise": cause.min_allocation_paise,
        "status": cause.status.value,
    }
    record_audit_event(
        db,
        actor_user_id=actor.id,
        entity_type="cause",
        entity_id=cause.id,
        action="CAUSE_UPDATED",
        old_values=old_values,
        new_values=new_values,
        context=context,
    )
    db.commit()
    db.refresh(cause)
    return cause


def submit_utilization_report(
    db: Session,
    *,
    cause_id: uuid.UUID,
    payload: UtilizationReportCreateRequest,
    actor: User,
    is_admin: bool,
    context: RequestContext,
) -> UtilizationReport:
    """Submit a fund utilization report for a cause."""
    cause = db.get(Cause, cause_id)
    if cause is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Cause not found.",
        )
    if cause.organization_user_id != actor.id and not is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the owning organization or an admin can submit utilization reports.",
        )

    report = UtilizationReport(
        cause_id=cause.id,
        report_title=payload.report_title.strip(),
        description=payload.description.strip(),
        amount_spent_paise=payload.amount_spent_paise,
        evidence_reference=payload.evidence_reference.strip(),
        status=UtilizationReportStatus.SUBMITTED,
    )
    db.add(report)
    db.flush()

    record_audit_event(
        db,
        actor_user_id=actor.id,
        entity_type="utilization_report",
        entity_id=report.id,
        action="UTILIZATION_REPORT_SUBMITTED",
        new_values={
            "cause_id": str(cause.id),
            "amount_spent_paise": report.amount_spent_paise,
            "status": report.status.value,
        },
        context=context,
    )
    db.commit()
    db.refresh(report)
    return report


def verify_utilization_report(
    db: Session,
    *,
    report_id: uuid.UUID,
    new_status: UtilizationReportStatus,
    reviewer: User,
    context: RequestContext,
) -> UtilizationReport:
    """Verify or reject a submitted fund utilization report."""
    report = db.get(UtilizationReport, report_id)
    if report is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Utilization report not found.",
        )
    if report.status != UtilizationReportStatus.SUBMITTED:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Only SUBMITTED utilization reports can be verified or rejected.",
        )

    old_status = report.status
    report.status = new_status
    report.verified_at = utc_now()

    record_audit_event(
        db,
        actor_user_id=reviewer.id,
        entity_type="utilization_report",
        entity_id=report.id,
        action="UTILIZATION_REPORT_REVIEWED",
        old_values={"status": old_status.value},
        new_values={"status": new_status.value},
        context=context,
    )
    db.commit()
    db.refresh(report)
    return report
