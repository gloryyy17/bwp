"""Audited admin adjustments to cause funding totals."""

import uuid

from fastapi import HTTPException, status
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core.security import utc_now
from app.models.cause import Cause, UtilizationReport, UtilizationReportStatus
from app.models.donation import DonationAllocation, DonationIntent, DonationIntentStatus
from app.models.ledger import LedgerEntry, LedgerEntryType
from app.models.user import User
from app.schemas.admin import AdminCauseFundsUpdateRequest, AdminCauseFundsUpdateResponse
from app.services.audit import RequestContext, record_audit_event
from app.services.cause import compute_cause_financials

_ADMIN_GRANT_PREFIX = "admin-cause-fund-"
_LEGACY_ADMIN_GRANT_PREFIX = "admin-grant-"
_ADMIN_UTILIZATION_PREFIXES = ("admin-adjustment:", "evidence-vault/admin-")


def _add_admin_grant(
    db: Session,
    *,
    cause: Cause,
    admin_user: User,
    amount_paise: int,
    reason: str,
) -> None:
    intent = DonationIntent(
        user_id=admin_user.id,
        idempotency_key=f"{_ADMIN_GRANT_PREFIX}{uuid.uuid4().hex}",
        amount_paise=amount_paise,
        currency="INR",
        status=DonationIntentStatus.PAID,
    )
    db.add(intent)
    db.flush()
    db.add(
        DonationAllocation(
            donation_intent_id=intent.id,
            cause_id=cause.id,
            amount_paise=amount_paise,
        )
    )
    db.add(
        LedgerEntry(
            donation_intent_id=intent.id,
            entry_type=LedgerEntryType.ADJUSTMENT,
            amount_paise=amount_paise,
            reference=f"cause-fund-adjustment-{uuid.uuid4().hex}",
            adjustment_reason=reason,
        )
    )


def _adjust_collected_funds(
    db: Session,
    *,
    cause: Cause,
    admin_user: User,
    old_total: int,
    new_total: int,
    reason: str,
    grant_rows: list[tuple[DonationIntent, DonationAllocation, LedgerEntry]],
) -> None:
    difference = new_total - old_total
    if difference > 0:
        _add_admin_grant(
            db,
            cause=cause,
            admin_user=admin_user,
            amount_paise=difference,
            reason=reason,
        )
        return
    if difference == 0:
        return

    amount_to_remove = old_total - new_total
    for intent, allocation, original_entry in grant_rows:
        if amount_to_remove <= 0:
            break
        remainder = allocation.amount_paise - min(allocation.amount_paise, amount_to_remove)
        intent.status = DonationIntentStatus.CANCELLED
        db.add(
            LedgerEntry(
                donation_intent_id=intent.id,
                original_entry_id=original_entry.id,
                entry_type=LedgerEntryType.REVERSAL,
                amount_paise=allocation.amount_paise,
                reference=f"cause-fund-reversal-{uuid.uuid4().hex}",
                adjustment_reason=reason,
            )
        )
        amount_to_remove -= min(allocation.amount_paise, amount_to_remove)
        if remainder:
            _add_admin_grant(
                db,
                cause=cause,
                admin_user=admin_user,
                amount_paise=remainder,
                reason=reason,
            )


def _load_admin_grant_rows(
    db: Session,
    cause_id: uuid.UUID,
) -> list[tuple[DonationIntent, DonationAllocation, LedgerEntry]]:
    return list(
        db.execute(
            select(DonationIntent, DonationAllocation, LedgerEntry)
            .join(DonationAllocation, DonationAllocation.donation_intent_id == DonationIntent.id)
            .join(LedgerEntry, LedgerEntry.donation_intent_id == DonationIntent.id)
            .where(
                DonationAllocation.cause_id == cause_id,
                DonationIntent.status == DonationIntentStatus.PAID,
                LedgerEntry.entry_type == LedgerEntryType.ADJUSTMENT,
                or_(
                    DonationIntent.idempotency_key.like(f"{_ADMIN_GRANT_PREFIX}%"),
                    DonationIntent.idempotency_key.like(f"{_LEGACY_ADMIN_GRANT_PREFIX}%"),
                ),
            )
            .order_by(DonationIntent.created_at.desc())
        ).all()
    )


def _adjust_utilized_funds(
    db: Session,
    *,
    cause: Cause,
    old_total: int,
    new_total: int,
    reason: str,
    admin_reports: list[UtilizationReport],
) -> None:
    difference = new_total - old_total
    if difference > 0:
        now = utc_now()
        db.add(
            UtilizationReport(
                cause_id=cause.id,
                report_title="Admin-entered utilization adjustment",
                description=reason,
                amount_spent_paise=difference,
                evidence_reference=f"admin-adjustment:{uuid.uuid4().hex}",
                submitted_at=now,
                verified_at=now,
                status=UtilizationReportStatus.VERIFIED,
            )
        )
        return
    if difference == 0:
        return

    amount_to_remove = -difference
    for report in admin_reports:
        if amount_to_remove <= 0:
            break
        remainder = report.amount_spent_paise - min(report.amount_spent_paise, amount_to_remove)
        report.status = UtilizationReportStatus.REJECTED
        report.verified_at = None
        amount_to_remove -= min(report.amount_spent_paise, amount_to_remove)
        if remainder:
            now = utc_now()
            db.add(
                UtilizationReport(
                    cause_id=cause.id,
                    report_title="Admin-entered utilization adjustment",
                    description=reason,
                    amount_spent_paise=remainder,
                    evidence_reference=f"admin-adjustment:{uuid.uuid4().hex}",
                    submitted_at=now,
                    verified_at=now,
                    status=UtilizationReportStatus.VERIFIED,
                )
            )


def _admin_utilization_reports(db: Session, cause_id: uuid.UUID) -> list[UtilizationReport]:
    reports = list(
        db.scalars(
            select(UtilizationReport)
            .where(
                UtilizationReport.cause_id == cause_id,
                UtilizationReport.status == UtilizationReportStatus.VERIFIED,
            )
            .order_by(UtilizationReport.submitted_at.desc())
        ).all()
    )
    return [
        report
        for report in reports
        if report.evidence_reference.startswith(_ADMIN_UTILIZATION_PREFIXES)
    ]


def update_cause_funds_audited(
    db: Session,
    *,
    cause_id: uuid.UUID,
    admin_user: User,
    payload: AdminCauseFundsUpdateRequest,
    context: RequestContext,
) -> AdminCauseFundsUpdateResponse:
    """Update a cause goal and append ledger/report entries for admin adjustments."""
    cause = db.scalar(select(Cause).where(Cause.id == cause_id).with_for_update())
    if cause is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cause not found.")

    reason = payload.reason
    old_collected, old_utilized, _ = compute_cause_financials(db, cause.id)
    old_goal = cause.goal_paise
    new_collected = (
        payload.target_collected_paise
        if payload.target_collected_paise is not None
        else old_collected
    )
    new_utilized = (
        payload.target_utilized_paise if payload.target_utilized_paise is not None else old_utilized
    )
    if (
        payload.target_collected_paise is not None or payload.target_utilized_paise is not None
    ) and new_utilized > new_collected:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Utilized funds cannot exceed collected funds.",
        )

    grant_rows = _load_admin_grant_rows(db, cause.id)
    if new_collected < old_collected:
        reducible_total = sum(allocation.amount_paise for _, allocation, _ in grant_rows)
        if old_collected - new_collected > reducible_total:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "Collected funds cannot be reduced below verified donor contributions. "
                    f"Only {reducible_total} paise of admin adjustments can be reversed."
                ),
            )
    admin_reports = _admin_utilization_reports(db, cause.id)
    if new_utilized < old_utilized:
        reducible_total = sum(report.amount_spent_paise for report in admin_reports)
        if old_utilized - new_utilized > reducible_total:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "Verified utilization reports cannot be reduced through a balance adjustment. "
                    f"Only {reducible_total} paise of admin-entered utilization can be corrected."
                ),
            )

    if payload.goal_paise is not None:
        cause.goal_paise = payload.goal_paise
    if payload.target_collected_paise is not None:
        _adjust_collected_funds(
            db,
            cause=cause,
            admin_user=admin_user,
            old_total=old_collected,
            new_total=new_collected,
            reason=reason,
            grant_rows=grant_rows,
        )
    if payload.target_utilized_paise is not None:
        _adjust_utilized_funds(
            db,
            cause=cause,
            old_total=old_utilized,
            new_total=new_utilized,
            reason=reason,
            admin_reports=admin_reports,
        )

    cause.updated_at = utc_now()
    db.flush()
    collected, utilized, available = compute_cause_financials(db, cause.id)
    record_audit_event(
        db,
        actor_user_id=admin_user.id,
        entity_type="cause",
        entity_id=cause.id,
        action="CAUSE_FUNDS_UPDATED",
        old_values={
            "goal_paise": old_goal,
            "total_collected_paise": old_collected,
            "total_utilized_paise": old_utilized,
        },
        new_values={
            "goal_paise": cause.goal_paise,
            "total_collected_paise": collected,
            "total_utilized_paise": utilized,
            "reason": reason,
        },
        context=context,
    )
    db.commit()
    return AdminCauseFundsUpdateResponse(
        cause_id=cause.id,
        goal_paise=cause.goal_paise,
        total_collected_paise=collected,
        total_utilized_paise=utilized,
        available_balance_paise=available,
    )
