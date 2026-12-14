"""Business logic for welfare causes, images, localized translations, impact, and reports."""

import uuid
from datetime import UTC, datetime

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.audit import AuditEvent
from app.models.cause import (
    Cause,
    CauseStatus,
    CauseStatusHistory,
    CauseTranslation,
    ContentLocale,
    ImpactExample,
    ImpactExampleStatus,
    UtilizationReport,
    UtilizationReportStatus,
)
from app.models.donation import DonationAllocation, DonationIntent, DonationIntentStatus
from app.models.user import User
from app.schemas.cause import (
    CauseCreateRequest,
    CauseDetailResponse,
    CauseRead,
    CauseStatusHistoryRead,
    CauseTranslationItem,
    CauseTranslationResponse,
    CauseUpdateRequest,
    ImpactExampleCreateRequest,
    ImpactExampleResponse,
    ImpactExampleReviewRequest,
    UtilizationReportCreateRequest,
    UtilizationReportRead,
    UtilizationReportVerifyRequest,
)


def compute_cause_financials(db: Session, cause_id: uuid.UUID) -> tuple[int, int, int]:
    """Compute (collected_paise, utilized_paise, available_paise) from ledger and reports."""
    collected = (
        db.scalar(
            select(func.coalesce(func.sum(DonationAllocation.amount_paise), 0))
            .join(DonationIntent, DonationIntent.id == DonationAllocation.donation_intent_id)
            .where(
                DonationAllocation.cause_id == cause_id,
                DonationIntent.status == DonationIntentStatus.PAID,
            )
        )
        or 0
    )
    utilized = (
        db.scalar(
            select(func.coalesce(func.sum(UtilizationReport.amount_spent_paise), 0)).where(
                UtilizationReport.cause_id == cause_id,
                UtilizationReport.status == UtilizationReportStatus.VERIFIED,
            )
        )
        or 0
    )
    available = max(int(collected) - int(utilized), 0)
    return int(collected), int(utilized), available


def _serialize_cause(
    db: Session, cause: Cause, locale: ContentLocale = ContentLocale.EN
) -> CauseRead:
    """Build a CauseRead payload with live totals, localization fallback, impact, and reports."""
    translations = list(
        db.scalars(select(CauseTranslation).where(CauseTranslation.cause_id == cause.id)).all()
    )
    by_locale = {t.locale: t for t in translations}
    chosen = by_locale.get(locale) or by_locale.get(ContentLocale.EN)

    title = chosen.title if chosen else cause.title
    description = chosen.description if chosen else cause.description
    category_label = chosen.category_label if chosen else cause.category

    examples = list(
        db.scalars(
            select(ImpactExample)
            .where(
                ImpactExample.cause_id == cause.id,
                ImpactExample.status == ImpactExampleStatus.APPROVED,
            )
            .order_by(ImpactExample.amount_paise.asc())
        ).all()
    )
    verified_reports = list(
        db.scalars(
            select(UtilizationReport)
            .where(
                UtilizationReport.cause_id == cause.id,
                UtilizationReport.status == UtilizationReportStatus.VERIFIED,
            )
            .order_by(UtilizationReport.verified_at.desc(), UtilizationReport.submitted_at.desc())
        ).all()
    )

    collected, utilized, available = compute_cause_financials(db, cause.id)
    return CauseRead(
        id=cause.id,
        organization_user_id=cause.organization_user_id,
        title=title,
        description=description,
        category=cause.category,
        image_url=cause.image_url,
        goal_paise=cause.goal_paise,
        status=cause.status,
        min_allocation_paise=cause.min_allocation_paise,
        created_at=cause.created_at,
        updated_at=cause.updated_at,
        locale=locale,
        category_label=category_label,
        total_collected_paise=collected,
        total_utilized_paise=utilized,
        available_balance_paise=available,
        translations=[CauseTranslationResponse.model_validate(t) for t in translations],
        approved_impact_examples=[ImpactExampleResponse.model_validate(e) for e in examples],
        verified_utilization_reports=[
            UtilizationReportRead.model_validate(r) for r in verified_reports
        ],
    )


def list_causes(
    db: Session,
    status_filter: CauseStatus | None = None,
    locale: ContentLocale = ContentLocale.EN,
    include_all: bool = False,
) -> list[CauseRead]:
    """List welfare causes sorted by newest first."""
    stmt = select(Cause).order_by(Cause.created_at.desc())
    if status_filter is not None:
        stmt = stmt.where(Cause.status == status_filter)
    elif not include_all:
        # Preserve default active listing when status_filter is omitted unless include_all=True.
        pass
    causes = list(db.scalars(stmt).all())
    return [_serialize_cause(db, cause, locale=locale) for cause in causes]


def create_cause(
    db: Session,
    actor: User,
    payload: CauseCreateRequest,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> CauseRead:
    """Create a welfare cause, initial EN translation, status history, and audit log."""
    cause = Cause(
        organization_user_id=actor.id,
        title=payload.title.strip(),
        description=payload.description.strip(),
        category=payload.category.strip(),
        image_url=payload.image_url.strip() if payload.image_url else None,
        goal_paise=payload.goal_paise,
        status=CauseStatus.ACTIVE,
        min_allocation_paise=payload.min_allocation_paise,
    )
    db.add(cause)
    db.flush()

    db.add(
        CauseTranslation(
            cause_id=cause.id,
            locale=ContentLocale.EN,
            title=cause.title,
            description=cause.description,
            category_label=cause.category,
        )
    )
    db.add(
        CauseStatusHistory(
            cause_id=cause.id,
            previous_status=None,
            new_status=CauseStatus.ACTIVE,
            changed_by=actor.id,
            remarks="Cause created",
        )
    )
    db.add(
        AuditEvent(
            actor_user_id=actor.id,
            entity_type="cause",
            entity_id=str(cause.id),
            action="CAUSE_CREATED",
            old_values=None,
            new_values={
                "title": cause.title,
                "category": cause.category,
                "goal_paise": cause.goal_paise,
                "image_url": cause.image_url,
                "status": CauseStatus.ACTIVE.value,
            },
            ip_address=ip_address,
            user_agent=user_agent,
        )
    )
    db.commit()
    db.refresh(cause)
    return _serialize_cause(db, cause)


def get_cause_detail(
    db: Session,
    cause_id: uuid.UUID,
    locale: ContentLocale = ContentLocale.EN,
) -> CauseDetailResponse:
    """Return full details for a single cause including status history and reports."""
    cause = db.get(Cause, cause_id)
    if cause is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cause not found.")

    history = list(
        db.scalars(
            select(CauseStatusHistory)
            .where(CauseStatusHistory.cause_id == cause_id)
            .order_by(CauseStatusHistory.created_at.desc())
        ).all()
    )
    reports = list(
        db.scalars(
            select(UtilizationReport)
            .where(UtilizationReport.cause_id == cause_id)
            .order_by(UtilizationReport.submitted_at.desc())
        ).all()
    )
    return CauseDetailResponse(
        cause=_serialize_cause(db, cause, locale=locale),
        status_history=[CauseStatusHistoryRead.model_validate(h) for h in history],
        utilization_reports=[UtilizationReportRead.model_validate(r) for r in reports],
    )


def update_cause(
    db: Session,
    cause_id: uuid.UUID,
    actor: User,
    payload: CauseUpdateRequest,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> CauseRead:
    """Update cause details, image_url, goal_paise, or lifecycle status with audit log."""
    cause = db.get(Cause, cause_id)
    if cause is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cause not found.")

    old_values = {
        "title": cause.title,
        "description": cause.description,
        "category": cause.category,
        "min_allocation_paise": cause.min_allocation_paise,
        "goal_paise": cause.goal_paise,
        "image_url": cause.image_url,
        "status": cause.status.value,
    }

    if payload.title is not None:
        cause.title = payload.title.strip()
    if payload.description is not None:
        cause.description = payload.description.strip()
    if payload.category is not None:
        cause.category = payload.category.strip()
    if payload.min_allocation_paise is not None:
        cause.min_allocation_paise = payload.min_allocation_paise
    if payload.goal_paise is not None:
        cause.goal_paise = payload.goal_paise
    if payload.image_url is not None:
        trimmed_img = payload.image_url.strip()
        cause.image_url = trimmed_img if trimmed_img else None

    if payload.status is not None and payload.status != cause.status:
        prev_status = cause.status
        cause.status = payload.status
        db.add(
            CauseStatusHistory(
                cause_id=cause.id,
                previous_status=prev_status,
                new_status=payload.status,
                changed_by=actor.id,
                remarks=payload.status_remarks,
            )
        )

    # Keep EN translation synced with base fields when updated directly.
    en_tr = db.scalar(
        select(CauseTranslation).where(
            CauseTranslation.cause_id == cause.id,
            CauseTranslation.locale == ContentLocale.EN,
        )
    )
    if en_tr is not None:
        en_tr.title = cause.title
        en_tr.description = cause.description
        en_tr.category_label = cause.category

    cause.updated_at = datetime.now(UTC)

    db.add(
        AuditEvent(
            actor_user_id=actor.id,
            entity_type="cause",
            entity_id=str(cause.id),
            action="CAUSE_UPDATED",
            old_values=old_values,
            new_values={
                "title": cause.title,
                "description": cause.description,
                "category": cause.category,
                "min_allocation_paise": cause.min_allocation_paise,
                "goal_paise": cause.goal_paise,
                "image_url": cause.image_url,
                "status": cause.status.value,
            },
            ip_address=ip_address,
            user_agent=user_agent,
        )
    )
    db.commit()
    db.refresh(cause)
    return _serialize_cause(db, cause)


def upsert_cause_translations(
    db: Session,
    cause_id: uuid.UUID,
    actor: User,
    items: list[CauseTranslationItem],
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> list[CauseTranslationResponse]:
    """Upsert localized en/mr/hi translations for a cause."""
    cause = db.get(Cause, cause_id)
    if cause is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cause not found.")

    saved: list[CauseTranslation] = []
    for item in items:
        existing = db.scalar(
            select(CauseTranslation).where(
                CauseTranslation.cause_id == cause_id,
                CauseTranslation.locale == item.locale,
            )
        )
        if existing is None:
            existing = CauseTranslation(
                cause_id=cause_id,
                locale=item.locale,
                title=item.title.strip(),
                description=item.description.strip(),
                category_label=item.category_label.strip(),
            )
            db.add(existing)
        else:
            existing.title = item.title.strip()
            existing.description = item.description.strip()
            existing.category_label = item.category_label.strip()
            existing.updated_at = datetime.now(UTC)
        saved.append(existing)

        if item.locale == ContentLocale.EN:
            cause.title = item.title.strip()
            cause.description = item.description.strip()

    db.flush()
    db.add(
        AuditEvent(
            actor_user_id=actor.id,
            entity_type="cause_translation",
            entity_id=str(cause_id),
            action="CAUSE_TRANSLATIONS_UPSERTED",
            old_values=None,
            new_values={"locales": [i.locale.value for i in items]},
            ip_address=ip_address,
            user_agent=user_agent,
        )
    )
    db.commit()
    for row in saved:
        db.refresh(row)
    return [CauseTranslationResponse.model_validate(r) for r in saved]


def create_impact_example(
    db: Session,
    cause_id: uuid.UUID,
    actor: User,
    payload: ImpactExampleCreateRequest,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> ImpactExampleResponse:
    """Create a pending concrete impact example for a cause."""
    cause = db.get(Cause, cause_id)
    if cause is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cause not found.")

    example = ImpactExample(
        cause_id=cause_id,
        locale=payload.locale,
        title=payload.title.strip(),
        description=payload.description.strip(),
        amount_paise=payload.amount_paise,
        status=ImpactExampleStatus.PENDING,
    )
    db.add(example)
    db.flush()
    db.add(
        AuditEvent(
            actor_user_id=actor.id,
            entity_type="impact_example",
            entity_id=str(example.id),
            action="IMPACT_EXAMPLE_CREATED",
            old_values=None,
            new_values={"cause_id": str(cause_id), "amount_paise": example.amount_paise},
            ip_address=ip_address,
            user_agent=user_agent,
        )
    )
    db.commit()
    db.refresh(example)
    return ImpactExampleResponse.model_validate(example)


def review_impact_example(
    db: Session,
    example_id: uuid.UUID,
    admin_user: User,
    payload: ImpactExampleReviewRequest,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> ImpactExampleResponse:
    """Approve or reject an impact example."""
    if payload.status == ImpactExampleStatus.PENDING:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Impact example decision must be APPROVED or REJECTED.",
        )
    example = db.get(ImpactExample, example_id)
    if example is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Impact example not found."
        )

    old_status = example.status.value
    example.status = payload.status
    example.reviewed_by_user_id = admin_user.id
    example.reviewed_at = datetime.now(UTC)
    db.add(
        AuditEvent(
            actor_user_id=admin_user.id,
            entity_type="impact_example",
            entity_id=str(example.id),
            action=f"IMPACT_EXAMPLE_{payload.status.value}",
            old_values={"status": old_status},
            new_values={"status": payload.status.value},
            ip_address=ip_address,
            user_agent=user_agent,
        )
    )
    db.commit()
    db.refresh(example)
    return ImpactExampleResponse.model_validate(example)


def create_utilization_report(
    db: Session,
    cause_id: uuid.UUID,
    actor: User,
    payload: UtilizationReportCreateRequest,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> UtilizationReportRead:
    """Submit a fund utilization report for a cause."""
    cause = db.get(Cause, cause_id)
    if cause is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cause not found.")

    report = UtilizationReport(
        cause_id=cause_id,
        report_title=payload.report_title.strip(),
        description=payload.description.strip(),
        amount_spent_paise=payload.amount_spent_paise,
        evidence_reference=payload.evidence_reference.strip(),
        status=UtilizationReportStatus.SUBMITTED,
        submitted_at=datetime.now(UTC),
    )
    db.add(report)
    db.flush()
    db.add(
        AuditEvent(
            actor_user_id=actor.id,
            entity_type="utilization_report",
            entity_id=str(report.id),
            action="UTILIZATION_REPORT_SUBMITTED",
            old_values=None,
            new_values={
                "cause_id": str(cause_id),
                "amount_spent_paise": payload.amount_spent_paise,
            },
            ip_address=ip_address,
            user_agent=user_agent,
        )
    )
    db.commit()
    db.refresh(report)
    return UtilizationReportRead.model_validate(report)


def verify_utilization_report(
    db: Session,
    report_id: uuid.UUID,
    admin_user: User,
    payload: UtilizationReportVerifyRequest,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> UtilizationReportRead:
    """Verify or reject a fund utilization report."""
    report = db.get(UtilizationReport, report_id)
    if report is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Utilization report not found.",
        )

    old_status = report.status.value
    report.status = payload.status
    report.verified_at = (
        datetime.now(UTC) if payload.status == UtilizationReportStatus.VERIFIED else None
    )

    db.add(
        AuditEvent(
            actor_user_id=admin_user.id,
            entity_type="utilization_report",
            entity_id=str(report.id),
            action=f"UTILIZATION_REPORT_{payload.status.value}",
            old_values={"status": old_status},
            new_values={"status": payload.status.value},
            ip_address=ip_address,
            user_agent=user_agent,
        )
    )
    db.commit()
    db.refresh(report)
    return UtilizationReportRead.model_validate(report)
