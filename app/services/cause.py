"""Business logic for M4 causes, en/mr/hi translations, and approved-only impact examples."""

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
from app.models.donation import DonationAllocation
from app.models.ledger import LedgerEntry, LedgerEntryType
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


def _resolve_localized_fields(
    cause: Cause,
    translations: list[CauseTranslation],
    locale: ContentLocale,
) -> tuple[ContentLocale, str, str, str]:
    """Return (resolved_locale, title, description, category) with English fallback."""
    by_locale = {t.locale: t for t in translations}
    chosen = by_locale.get(locale) or by_locale.get(ContentLocale.EN)
    if chosen is not None:
        return chosen.locale, chosen.title, chosen.description, chosen.category_label
    return ContentLocale.EN, cause.title, cause.description, cause.category


def _compute_cause_financials(db: Session, cause_id: uuid.UUID) -> tuple[int, int, int]:
    """Compute aggregate (collected, utilized, available) in paise from verified records."""
    credited_intents = select(LedgerEntry.donation_intent_id).where(
        LedgerEntry.entry_type == LedgerEntryType.CREDIT
    )
    reversed_intents = select(LedgerEntry.donation_intent_id).where(
        LedgerEntry.entry_type == LedgerEntryType.REVERSAL
    )
    total_collected = (
        db.scalar(
            select(func.coalesce(func.sum(DonationAllocation.amount_paise), 0)).where(
                DonationAllocation.cause_id == cause_id,
                DonationAllocation.donation_intent_id.in_(credited_intents),
                ~DonationAllocation.donation_intent_id.in_(reversed_intents),
            )
        )
        or 0
    )
    total_utilized = (
        db.scalar(
            select(func.coalesce(func.sum(UtilizationReport.amount_spent_paise), 0)).where(
                UtilizationReport.cause_id == cause_id,
                UtilizationReport.status == UtilizationReportStatus.VERIFIED,
            )
        )
        or 0
    )
    available = max(0, int(total_collected) - int(total_utilized))
    return int(total_collected), int(total_utilized), available


def _build_cause_response(
    db: Session,
    cause: Cause,
    locale: ContentLocale,
) -> CauseResponse:
    translations = list(
        db.scalars(select(CauseTranslation).where(CauseTranslation.cause_id == cause.id)).all()
    )
    resolved_locale, title, description, category = _resolve_localized_fields(
        cause, translations, locale
    )

    approved_stmt = (
        select(ImpactExample)
        .where(
            ImpactExample.cause_id == cause.id,
            ImpactExample.status == ImpactExampleStatus.APPROVED,
        )
        .order_by(ImpactExample.amount_paise.asc(), ImpactExample.created_at.asc())
    )
    approved_all = list(db.scalars(approved_stmt).all())
    # Prefer requested locale if available for approved examples, else fall back to all approved
    locale_filtered = [ex for ex in approved_all if ex.locale == locale]
    approved_selected = locale_filtered if locale_filtered else approved_all

    verified_reports = list(
        db.scalars(
            select(UtilizationReport)
            .where(
                UtilizationReport.cause_id == cause.id,
                UtilizationReport.status == UtilizationReportStatus.VERIFIED,
            )
            .order_by(UtilizationReport.verified_at.desc())
        ).all()
    )
    total_collected, total_utilized, available = _compute_cause_financials(db, cause.id)

    return CauseResponse(
        id=cause.id,
        organization_user_id=cause.organization_user_id,
        locale=resolved_locale,
        title=title,
        description=description,
        category=category,
        status=cause.status,
        min_allocation_paise=cause.min_allocation_paise,
        total_collected_paise=total_collected,
        total_utilized_paise=total_utilized,
        available_balance_paise=available,
        available_locales=sorted({t.locale for t in translations}, key=lambda loc: loc.value),
        approved_impact_examples=[
            ImpactExampleResponse.model_validate(ex) for ex in approved_selected
        ],
        verified_utilization_reports=[
            UtilizationReportResponse.model_validate(rep) for rep in verified_reports
        ],
        created_at=cause.created_at,
        updated_at=cause.updated_at,
    )


def list_causes(
    db: Session,
    locale: ContentLocale = ContentLocale.EN,
    status_filter: CauseStatus | None = CauseStatus.ACTIVE,
    category: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> CauseListResponse:
    """List causes localized in the requested language with approved-only impact examples."""
    stmt = select(Cause)
    count_stmt = select(func.count(Cause.id))

    if status_filter is not None:
        stmt = stmt.where(Cause.status == status_filter)
        count_stmt = count_stmt.where(Cause.status == status_filter)
    if category:
        stmt = stmt.where(Cause.category == category)
        count_stmt = count_stmt.where(Cause.category == category)

    total = db.scalar(count_stmt) or 0
    causes = list(
        db.scalars(stmt.order_by(Cause.created_at.desc()).limit(limit).offset(offset)).all()
    )
    items = [_build_cause_response(db, cause, locale) for cause in causes]
    return CauseListResponse(items=items, total=total)


def get_cause_detail(
    db: Session,
    cause_id: uuid.UUID,
    locale: ContentLocale = ContentLocale.EN,
) -> CauseResponse:
    """Get a single cause localized in en/mr/hi with approved-only impact examples."""
    cause = db.get(Cause, cause_id)
    if cause is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cause not found.")
    return _build_cause_response(db, cause, locale)


def get_cause_admin_detail(
    db: Session,
    cause_id: uuid.UUID,
    locale: ContentLocale = ContentLocale.EN,
) -> CauseAdminDetailResponse:
    """Get full admin detail for a cause including all translations and unapproved examples."""
    cause = db.get(Cause, cause_id)
    if cause is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cause not found.")
    base = _build_cause_response(db, cause, locale)
    translations = list(
        db.scalars(
            select(CauseTranslation)
            .where(CauseTranslation.cause_id == cause.id)
            .order_by(CauseTranslation.locale.asc())
        ).all()
    )
    all_examples = list(
        db.scalars(
            select(ImpactExample)
            .where(ImpactExample.cause_id == cause.id)
            .order_by(ImpactExample.created_at.desc())
        ).all()
    )
    all_reports = list(
        db.scalars(
            select(UtilizationReport)
            .where(UtilizationReport.cause_id == cause.id)
            .order_by(UtilizationReport.submitted_at.desc())
        ).all()
    )
    return CauseAdminDetailResponse(
        **base.model_dump(),
        translations=[CauseTranslationPayload.model_validate(t) for t in translations],
        all_impact_examples=[ImpactExampleResponse.model_validate(ex) for ex in all_examples],
        all_utilization_reports=[
            UtilizationReportResponse.model_validate(rep) for rep in all_reports
        ],
    )


def create_cause(
    db: Session,
    admin_user: User,
    payload: CauseCreateRequest,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> CauseAdminDetailResponse:
    """Create a welfare cause, initial status history, translations, and AuditEvent."""
    org_user = db.get(User, payload.organization_user_id)
    if org_user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Organization user not found.",
        )

    cause = Cause(
        organization_user_id=payload.organization_user_id,
        title=payload.title,
        description=payload.description,
        category=payload.category,
        status=payload.status,
        min_allocation_paise=payload.min_allocation_paise,
    )
    db.add(cause)
    db.flush()

    db.add(
        CauseStatusHistory(
            cause_id=cause.id,
            previous_status=None,
            new_status=payload.status,
            changed_by=admin_user.id,
            remarks="Initial cause creation",
        )
    )

    seen_locales: set[ContentLocale] = set()
    for tr in payload.translations:
        seen_locales.add(tr.locale)
        db.add(
            CauseTranslation(
                cause_id=cause.id,
                locale=tr.locale,
                title=tr.title,
                description=tr.description,
                category_label=tr.category_label,
            )
        )
    if ContentLocale.EN not in seen_locales:
        db.add(
            CauseTranslation(
                cause_id=cause.id,
                locale=ContentLocale.EN,
                title=payload.title,
                description=payload.description,
                category_label=payload.category,
            )
        )

    db.add(
        AuditEvent(
            actor_user_id=admin_user.id,
            entity_type="cause",
            entity_id=str(cause.id),
            action="CAUSE_CREATED",
            old_values=None,
            new_values={
                "title": payload.title,
                "category": payload.category,
                "status": payload.status.value,
                "min_allocation_paise": payload.min_allocation_paise,
            },
            ip_address=ip_address,
            user_agent=user_agent,
        )
    )
    db.commit()
    return get_cause_admin_detail(db, cause.id)


def update_cause(
    db: Session,
    cause_id: uuid.UUID,
    admin_user: User,
    payload: CauseUpdateRequest,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> CauseAdminDetailResponse:
    """Update cause attributes or status and record history + AuditEvent."""
    cause = db.get(Cause, cause_id)
    if cause is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cause not found.")

    old_values = {
        "title": cause.title,
        "category": cause.category,
        "status": cause.status.value,
        "min_allocation_paise": cause.min_allocation_paise,
    }

    if payload.title is not None:
        cause.title = payload.title
    if payload.description is not None:
        cause.description = payload.description
    if payload.category is not None:
        cause.category = payload.category
    if payload.min_allocation_paise is not None:
        cause.min_allocation_paise = payload.min_allocation_paise

    if payload.status is not None and payload.status != cause.status:
        db.add(
            CauseStatusHistory(
                cause_id=cause.id,
                previous_status=cause.status,
                new_status=payload.status,
                changed_by=admin_user.id,
                remarks=payload.remarks,
            )
        )
        cause.status = payload.status

    db.add(
        AuditEvent(
            actor_user_id=admin_user.id,
            entity_type="cause",
            entity_id=str(cause.id),
            action="CAUSE_UPDATED",
            old_values=old_values,
            new_values={
                "title": cause.title,
                "category": cause.category,
                "status": cause.status.value,
                "min_allocation_paise": cause.min_allocation_paise,
            },
            ip_address=ip_address,
            user_agent=user_agent,
        )
    )
    db.commit()
    return get_cause_admin_detail(db, cause.id)


def upsert_cause_translation(
    db: Session,
    cause_id: uuid.UUID,
    locale: ContentLocale,
    admin_user: User,
    payload: CauseTranslationUpsertRequest,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> CauseTranslationPayload:
    """Create or update localized content (en/mr/hi) for a cause and emit AuditEvent."""
    cause = db.get(Cause, cause_id)
    if cause is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cause not found.")

    existing = db.scalar(
        select(CauseTranslation).where(
            CauseTranslation.cause_id == cause_id,
            CauseTranslation.locale == locale,
        )
    )
    old_values = (
        {"title": existing.title, "category_label": existing.category_label} if existing else None
    )

    if existing is None:
        existing = CauseTranslation(
            cause_id=cause_id,
            locale=locale,
            title=payload.title,
            description=payload.description,
            category_label=payload.category_label,
        )
        db.add(existing)
    else:
        existing.title = payload.title
        existing.description = payload.description
        existing.category_label = payload.category_label

    db.add(
        AuditEvent(
            actor_user_id=admin_user.id,
            entity_type="cause_translation",
            entity_id=f"{cause_id}:{locale.value}",
            action="CAUSE_TRANSLATION_UPSERTED",
            old_values=old_values,
            new_values={
                "locale": locale.value,
                "title": payload.title,
                "category_label": payload.category_label,
            },
            ip_address=ip_address,
            user_agent=user_agent,
        )
    )
    db.commit()
    db.refresh(existing)
    return CauseTranslationPayload.model_validate(existing)


def create_impact_example(
    db: Session,
    cause_id: uuid.UUID,
    actor_user: User,
    payload: ImpactExampleCreateRequest,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> ImpactExampleResponse:
    """Create a PENDING impact example in paise for a cause."""
    cause = db.get(Cause, cause_id)
    if cause is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cause not found.")

    example = ImpactExample(
        cause_id=cause_id,
        locale=payload.locale,
        title=payload.title,
        description=payload.description,
        amount_paise=payload.amount_paise,
        status=ImpactExampleStatus.PENDING,
    )
    db.add(example)
    db.flush()

    db.add(
        AuditEvent(
            actor_user_id=actor_user.id,
            entity_type="impact_example",
            entity_id=str(example.id),
            action="IMPACT_EXAMPLE_CREATED",
            old_values=None,
            new_values={
                "cause_id": str(cause_id),
                "locale": payload.locale.value,
                "amount_paise": payload.amount_paise,
                "status": ImpactExampleStatus.PENDING.value,
            },
            ip_address=ip_address,
            user_agent=user_agent,
        )
    )
    db.commit()
    db.refresh(example)
    return ImpactExampleResponse.model_validate(example)


def decide_impact_example(
    db: Session,
    example_id: uuid.UUID,
    admin_user: User,
    payload: ImpactExampleDecideRequest,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> ImpactExampleResponse:
    """Approve or reject an impact example and record an AuditEvent."""
    if payload.status not in (ImpactExampleStatus.APPROVED, ImpactExampleStatus.REJECTED):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Impact example decision must be APPROVED or REJECTED.",
        )

    example = db.get(ImpactExample, example_id)
    if example is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Impact example not found.",
        )

    old_status = example.status.value
    now = datetime.now(UTC)
    example.status = payload.status
    example.reviewed_by_user_id = admin_user.id
    example.reviewed_at = now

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
    actor_user: User,
    payload: UtilizationReportCreateRequest,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> UtilizationReportResponse:
    """Submit a fund utilization report for a cause (starts as SUBMITTED)."""
    cause = db.get(Cause, cause_id)
    if cause is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cause not found.")

    report = UtilizationReport(
        cause_id=cause_id,
        report_title=payload.report_title,
        description=payload.description,
        amount_spent_paise=payload.amount_spent_paise,
        evidence_reference=payload.evidence_reference,
        status=UtilizationReportStatus.SUBMITTED,
    )
    db.add(report)
    db.flush()

    db.add(
        AuditEvent(
            actor_user_id=actor_user.id,
            entity_type="utilization_report",
            entity_id=str(report.id),
            action="UTILIZATION_REPORT_SUBMITTED",
            old_values=None,
            new_values={
                "cause_id": str(cause_id),
                "amount_spent_paise": payload.amount_spent_paise,
                "status": UtilizationReportStatus.SUBMITTED.value,
            },
            ip_address=ip_address,
            user_agent=user_agent,
        )
    )
    db.commit()
    db.refresh(report)
    return UtilizationReportResponse.model_validate(report)


def decide_utilization_report(
    db: Session,
    report_id: uuid.UUID,
    admin_user: User,
    payload: UtilizationReportDecideRequest,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> UtilizationReportResponse:
    """Verify or reject a utilization report and emit an AuditEvent."""
    if payload.status not in (
        UtilizationReportStatus.VERIFIED,
        UtilizationReportStatus.REJECTED,
    ):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Utilization report decision must be VERIFIED or REJECTED.",
        )

    report = db.get(UtilizationReport, report_id)
    if report is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Utilization report not found.",
        )

    old_status = report.status.value
    report.status = payload.status
    report.verified_at = datetime.now(UTC)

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
    return UtilizationReportResponse.model_validate(report)
