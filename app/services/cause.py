"""Welfare cause lifecycle and fund utilization report services."""

import uuid

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.security import utc_now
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
    CauseRead,
    CauseTranslationItem,
    CauseTranslationRead,
    CauseUpdateRequest,
    ImpactExampleCreateRequest,
    ImpactExampleRead,
    TransparencyBreakdownRead,
    TransparencySummaryRead,
    UtilizationReportCreateRequest,
    UtilizationReportRead,
)
from app.services.audit import RequestContext, record_audit_event


def compute_cause_financials(db: Session, cause_id: uuid.UUID) -> tuple[int, int, int]:
    """Return collected, verified-utilized, and available amounts in paise."""
    collected = db.scalar(
        select(func.coalesce(func.sum(DonationAllocation.amount_paise), 0))
        .join(DonationIntent, DonationIntent.id == DonationAllocation.donation_intent_id)
        .where(
            DonationAllocation.cause_id == cause_id,
            DonationIntent.status == DonationIntentStatus.PAID,
        )
    )
    utilized = db.scalar(
        select(func.coalesce(func.sum(UtilizationReport.amount_spent_paise), 0)).where(
            UtilizationReport.cause_id == cause_id,
            UtilizationReport.status == UtilizationReportStatus.VERIFIED,
        )
    )
    total_collected = int(collected or 0)
    total_utilized = int(utilized or 0)
    return total_collected, total_utilized, max(total_collected - total_utilized, 0)


def get_transparency_summary(db: Session) -> TransparencySummaryRead:
    """Compute public transparency totals across active causes and verified reports."""
    active_causes = list(
        db.scalars(
            select(Cause)
            .where(Cause.status == CauseStatus.ACTIVE)
            .order_by(Cause.created_at.desc())
        ).all()
    )
    breakdowns: list[TransparencyBreakdownRead] = []
    total_collected = 0
    total_utilized = 0
    for cause in active_causes:
        collected, utilized, remaining = compute_cause_financials(db, cause.id)
        total_collected += collected
        total_utilized += utilized
        breakdowns.append(
            TransparencyBreakdownRead(
                cause_id=cause.id,
                title=cause.title,
                category=cause.category,
                image_url=cause.image_url,
                goal_paise=cause.goal_paise,
                min_allocation_paise=cause.min_allocation_paise,
                collected_paise=collected,
                utilized_paise=utilized,
                remaining_paise=remaining,
            )
        )

    recent_reports = list(
        db.scalars(
            select(UtilizationReport)
            .where(UtilizationReport.status == UtilizationReportStatus.VERIFIED)
            .order_by(UtilizationReport.verified_at.desc(), UtilizationReport.submitted_at.desc())
            .limit(10)
        ).all()
    )
    return TransparencySummaryRead(
        total_collected_paise=total_collected,
        total_utilized_paise=total_utilized,
        total_remaining_paise=max(total_collected - total_utilized, 0),
        cause_breakdowns=breakdowns,
        recent_verified_reports=[
            UtilizationReportRead.model_validate(rep) for rep in recent_reports
        ],
    )


def serialize_cause(
    db: Session,
    cause: Cause,
    locale: ContentLocale = ContentLocale.EN,
) -> CauseRead:
    """Serialize a cause with localized content and current financial totals."""
    translations = list(
        db.scalars(select(CauseTranslation).where(CauseTranslation.cause_id == cause.id)).all()
    )
    translations_by_locale = {item.locale: item for item in translations}
    localized = translations_by_locale.get(locale) or translations_by_locale.get(ContentLocale.EN)
    impact_examples = list(
        db.scalars(
            select(ImpactExample)
            .where(
                ImpactExample.cause_id == cause.id,
                ImpactExample.status == ImpactExampleStatus.APPROVED,
            )
            .order_by(ImpactExample.amount_paise.asc())
        ).all()
    )
    reports = list(
        db.scalars(
            select(UtilizationReport)
            .where(
                UtilizationReport.cause_id == cause.id,
                UtilizationReport.status == UtilizationReportStatus.VERIFIED,
            )
            .order_by(UtilizationReport.submitted_at.desc())
        ).all()
    )
    collected, utilized, available = compute_cause_financials(db, cause.id)
    return CauseRead(
        id=cause.id,
        organization_user_id=cause.organization_user_id,
        title=localized.title if localized else cause.title,
        description=localized.description if localized else cause.description,
        category=cause.category,
        image_url=cause.image_url,
        goal_paise=cause.goal_paise,
        status=cause.status,
        min_allocation_paise=cause.min_allocation_paise,
        created_at=cause.created_at,
        updated_at=cause.updated_at,
        locale=locale,
        category_label=localized.category_label if localized else cause.category,
        total_collected_paise=collected,
        total_utilized_paise=utilized,
        available_balance_paise=available,
        translations=[CauseTranslationRead.model_validate(item) for item in translations],
        approved_impact_examples=[
            ImpactExampleRead.model_validate(item) for item in impact_examples
        ],
        verified_utilization_reports=[
            UtilizationReportRead.model_validate(item) for item in reports
        ],
    )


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
            "goal_paise": cause.goal_paise,
            "image_url": cause.image_url,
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
        cause.category = payload.category.strip().upper()
    if payload.min_allocation_paise is not None:
        cause.min_allocation_paise = payload.min_allocation_paise
    if payload.goal_paise is not None:
        cause.goal_paise = payload.goal_paise
    if payload.image_url is not None:
        image_url = payload.image_url.strip()
        cause.image_url = image_url or None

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

    english_translation = db.scalar(
        select(CauseTranslation).where(
            CauseTranslation.cause_id == cause.id,
            CauseTranslation.locale == ContentLocale.EN,
        )
    )
    if english_translation is not None:
        english_translation.title = cause.title
        english_translation.description = cause.description
        english_translation.category_label = cause.category

    new_values = {
        "title": cause.title,
        "description": cause.description,
        "category": cause.category,
        "min_allocation_paise": cause.min_allocation_paise,
        "goal_paise": cause.goal_paise,
        "image_url": cause.image_url,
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


def upsert_cause_translations(
    db: Session,
    *,
    cause_id: uuid.UUID,
    items: list[CauseTranslationItem],
    actor: User,
    context: RequestContext,
) -> list[CauseTranslation]:
    """Insert or update translations for a cause and append an audit event."""
    cause = db.get(Cause, cause_id)
    if cause is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cause not found.")

    saved: list[CauseTranslation] = []
    for item in items:
        translation = db.scalar(
            select(CauseTranslation).where(
                CauseTranslation.cause_id == cause_id,
                CauseTranslation.locale == item.locale,
            )
        )
        if translation is None:
            translation = CauseTranslation(
                cause_id=cause_id,
                locale=item.locale,
                title=item.title.strip(),
                description=item.description.strip(),
                category_label=item.category_label.strip(),
            )
            db.add(translation)
        else:
            translation.title = item.title.strip()
            translation.description = item.description.strip()
            translation.category_label = item.category_label.strip()
        if item.locale == ContentLocale.EN:
            cause.title = item.title.strip()
            cause.description = item.description.strip()
        saved.append(translation)

    record_audit_event(
        db,
        actor_user_id=actor.id,
        entity_type="cause_translation",
        entity_id=cause_id,
        action="CAUSE_TRANSLATIONS_UPSERTED",
        new_values={"locales": [item.locale.value for item in items]},
        context=context,
    )
    db.commit()
    for translation in saved:
        db.refresh(translation)
    return saved


def create_impact_example(
    db: Session,
    *,
    cause_id: uuid.UUID,
    payload: ImpactExampleCreateRequest,
    actor: User,
    context: RequestContext,
) -> ImpactExample:
    """Create a pending impact example and record the submission."""
    if db.get(Cause, cause_id) is None:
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
    record_audit_event(
        db,
        actor_user_id=actor.id,
        entity_type="impact_example",
        entity_id=example.id,
        action="IMPACT_EXAMPLE_CREATED",
        new_values={"cause_id": str(cause_id), "amount_paise": example.amount_paise},
        context=context,
    )
    db.commit()
    db.refresh(example)
    return example


def review_impact_example(
    db: Session,
    *,
    example_id: uuid.UUID,
    new_status: ImpactExampleStatus,
    reviewer: User,
    context: RequestContext,
) -> ImpactExample:
    """Approve or reject an impact example and append the moderation decision."""
    example = db.get(ImpactExample, example_id)
    if example is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Impact example not found.",
        )
    if example.status != ImpactExampleStatus.PENDING:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Only pending impact examples can be reviewed.",
        )

    previous_status = example.status
    example.status = new_status
    example.reviewed_by_user_id = reviewer.id
    example.reviewed_at = utc_now()
    record_audit_event(
        db,
        actor_user_id=reviewer.id,
        entity_type="impact_example",
        entity_id=example.id,
        action="IMPACT_EXAMPLE_REVIEWED",
        old_values={"status": previous_status.value},
        new_values={"status": new_status.value},
        context=context,
    )
    db.commit()
    db.refresh(example)
    return example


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
