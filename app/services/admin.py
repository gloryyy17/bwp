"""Admin services: overview, users, referrals, ledger, audit log, and audited fund updates."""

import uuid
from datetime import UTC, datetime

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.access import Role, UserRole
from app.models.audit import AuditEvent
from app.models.cause import (
    Cause,
    CauseStatus,
    UtilizationReport,
    UtilizationReportStatus,
)
from app.models.donation import DonationAllocation, DonationIntent, DonationIntentStatus
from app.models.ledger import LedgerEntry, LedgerEntryType
from app.models.referral import ReferralCode, ReferralRedemption
from app.models.user import KYCStatus, User
from app.schemas.admin import (
    AdminAuditEventItem,
    AdminAuditEventListResponse,
    AdminCauseFundsUpdateRequest,
    AdminCauseFundsUpdateResponse,
    AdminLedgerEntryItem,
    AdminLedgerListResponse,
    AdminOverviewResponse,
    AdminReferralItem,
    AdminReferralListResponse,
    AdminUserItem,
    AdminUserListResponse,
    AdminUserStatusUpdateRequest,
)
from app.services.cause import compute_cause_financials


def get_admin_overview(db: Session) -> AdminOverviewResponse:
    """Return aggregate platform metrics for the Admin Overview dashboard."""
    total_users = db.scalar(select(func.count(User.id))) or 0
    pending_kyc_count = (
        db.scalar(select(func.count(User.id)).where(User.kyc_status == KYCStatus.SUBMITTED)) or 0
    )
    active_causes_count = (
        db.scalar(select(func.count(Cause.id)).where(Cause.status == CauseStatus.ACTIVE)) or 0
    )
    total_donated_paise = (
        db.scalar(
            select(func.coalesce(func.sum(DonationAllocation.amount_paise), 0))
            .join(DonationIntent, DonationIntent.id == DonationAllocation.donation_intent_id)
            .where(DonationIntent.status == DonationIntentStatus.PAID)
        )
        or 0
    )
    total_utilized_paise = (
        db.scalar(
            select(func.coalesce(func.sum(UtilizationReport.amount_spent_paise), 0)).where(
                UtilizationReport.status == UtilizationReportStatus.VERIFIED
            )
        )
        or 0
    )
    total_audit_events = db.scalar(select(func.count(AuditEvent.id))) or 0

    return AdminOverviewResponse(
        total_users=int(total_users),
        pending_kyc_count=int(pending_kyc_count),
        active_causes_count=int(active_causes_count),
        total_donated_paise=int(total_donated_paise),
        total_utilized_paise=int(total_utilized_paise),
        total_remaining_paise=max(int(total_donated_paise) - int(total_utilized_paise), 0),
        total_audit_events=int(total_audit_events),
    )


def list_admin_users(db: Session, limit: int = 50, offset: int = 0) -> AdminUserListResponse:
    """List registered platform users and their assigned roles."""
    total = db.scalar(select(func.count(User.id))) or 0
    users = list(
        db.scalars(select(User).order_by(User.created_at.desc()).limit(limit).offset(offset)).all()
    )
    items: list[AdminUserItem] = []
    for user in users:
        roles = list(
            db.scalars(
                select(Role.name)
                .join(UserRole, UserRole.role_id == Role.id)
                .where(UserRole.user_id == user.id)
            ).all()
        )
        items.append(
            AdminUserItem(
                id=user.id,
                full_name=user.full_name,
                email=user.email,
                phone=user.phone,
                kyc_status=user.kyc_status,
                account_status=user.account_status,
                roles=sorted(roles),
                created_at=user.created_at,
            )
        )
    return AdminUserListResponse(items=items, total=int(total))


def update_admin_user_status(
    db: Session,
    user_id: uuid.UUID,
    admin_user: User,
    payload: AdminUserStatusUpdateRequest,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> AdminUserItem:
    """Activate or suspend a user account and record an audit event."""
    if user_id == admin_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Admins cannot suspend their own active session account.",
        )

    target = db.get(User, user_id)
    if target is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")

    old_status = target.account_status.value
    target.account_status = payload.account_status
    target.updated_at = datetime.now(UTC)

    db.add(
        AuditEvent(
            actor_user_id=admin_user.id,
            entity_type="user",
            entity_id=str(target.id),
            action="USER_ACCOUNT_STATUS_UPDATED",
            old_values={"account_status": old_status},
            new_values={
                "account_status": payload.account_status.value,
                "remarks": payload.remarks,
            },
            ip_address=ip_address,
            user_agent=user_agent,
        )
    )
    db.commit()
    db.refresh(target)

    roles = list(
        db.scalars(
            select(Role.name)
            .join(UserRole, UserRole.role_id == Role.id)
            .where(UserRole.user_id == target.id)
        ).all()
    )
    return AdminUserItem(
        id=target.id,
        full_name=target.full_name,
        email=target.email,
        phone=target.phone,
        kyc_status=target.kyc_status,
        account_status=target.account_status,
        roles=sorted(roles),
        created_at=target.created_at,
    )


def list_admin_referrals(
    db: Session, limit: int = 100, offset: int = 0
) -> AdminReferralListResponse:
    """List admin/member referral codes and redemption counts."""
    total = db.scalar(select(func.count(ReferralCode.id))) or 0
    rows = db.execute(
        select(ReferralCode, User.email)
        .join(User, User.id == ReferralCode.user_id)
        .order_by(ReferralCode.created_at.desc())
        .limit(limit)
        .offset(offset)
    ).all()

    items: list[AdminReferralItem] = []
    for code_row, owner_email in rows:
        count = (
            db.scalar(
                select(func.count(ReferralRedemption.id)).where(
                    ReferralRedemption.referral_code_id == code_row.id
                )
            )
            or 0
        )
        items.append(
            AdminReferralItem(
                id=code_row.id,
                code=code_row.code,
                owner_user_id=code_row.user_id,
                owner_email=owner_email,
                is_active=code_row.is_active,
                redemption_count=int(count),
                created_at=code_row.created_at,
            )
        )
    return AdminReferralListResponse(items=items, total=int(total))


def list_admin_ledger(
    db: Session,
    entry_type: LedgerEntryType | None = None,
    limit: int = 100,
    offset: int = 0,
) -> AdminLedgerListResponse:
    """List immutable ledger entries for finance & admin transparency review."""
    stmt = select(LedgerEntry).order_by(LedgerEntry.created_at.desc())
    count_stmt = select(func.count(LedgerEntry.id))
    if entry_type is not None:
        stmt = stmt.where(LedgerEntry.entry_type == entry_type)
        count_stmt = count_stmt.where(LedgerEntry.entry_type == entry_type)

    total = db.scalar(count_stmt) or 0
    entries = list(db.scalars(stmt.limit(limit).offset(offset)).all())
    return AdminLedgerListResponse(
        items=[AdminLedgerEntryItem.model_validate(e) for e in entries],
        total=int(total),
    )


def list_admin_audit_events(
    db: Session,
    entity_type: str | None = None,
    action: str | None = None,
    limit: int = 100,
    offset: int = 0,
) -> AdminAuditEventListResponse:
    """List immutable audit log events with optional filters."""
    stmt = select(AuditEvent).order_by(AuditEvent.created_at.desc())
    count_stmt = select(func.count(AuditEvent.id))

    if entity_type:
        stmt = stmt.where(AuditEvent.entity_type == entity_type)
        count_stmt = count_stmt.where(AuditEvent.entity_type == entity_type)
    if action:
        stmt = stmt.where(AuditEvent.action == action)
        count_stmt = count_stmt.where(AuditEvent.action == action)

    total = db.scalar(count_stmt) or 0
    rows = list(db.scalars(stmt.limit(limit).offset(offset)).all())
    return AdminAuditEventListResponse(
        items=[AdminAuditEventItem.model_validate(r) for r in rows],
        total=int(total),
    )


def update_cause_funds_audited(
    db: Session,
    cause_id: uuid.UUID,
    admin_user: User,
    payload: AdminCauseFundsUpdateRequest,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> AdminCauseFundsUpdateResponse:
    """Apply audited changes to a cause's funding goal, collected ledger grants, or utilization."""
    cause = db.get(Cause, cause_id)
    if cause is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cause not found.")

    reason = payload.reason.strip()
    old_collected, old_utilized, _ = compute_cause_financials(db, cause_id)
    old_goal = cause.goal_paise

    if payload.goal_paise is not None:
        cause.goal_paise = payload.goal_paise

    if (
        payload.target_collected_paise is not None
        and payload.target_collected_paise != old_collected
    ):
        diff = payload.target_collected_paise - old_collected
        if diff > 0:
            grant_intent = DonationIntent(
                user_id=admin_user.id,
                idempotency_key=f"admin-grant-{uuid.uuid4().hex}",
                amount_paise=diff,
                currency="INR",
                status=DonationIntentStatus.PAID,
            )
            db.add(grant_intent)
            db.flush()
            db.add(
                DonationAllocation(
                    donation_intent_id=grant_intent.id,
                    cause_id=cause.id,
                    amount_paise=diff,
                )
            )
            db.add(
                LedgerEntry(
                    donation_intent_id=grant_intent.id,
                    entry_type=LedgerEntryType.ADJUSTMENT,
                    amount_paise=diff,
                    reference=f"adj-grant-{uuid.uuid4().hex[:14]}",
                    adjustment_reason=f"[ADMIN CAUSE GRANT] {reason}",
                )
            )
        else:
            # Reduce previously recorded admin grant entries cleanly via REVERSAL entries.
            excess_to_remove = abs(diff)
            grant_rows = db.execute(
                select(DonationIntent, DonationAllocation)
                .join(
                    DonationAllocation, DonationAllocation.donation_intent_id == DonationIntent.id
                )
                .where(
                    DonationAllocation.cause_id == cause.id,
                    DonationIntent.status == DonationIntentStatus.PAID,
                    DonationIntent.idempotency_key.like("admin-%"),
                )
                .order_by(DonationIntent.created_at.desc())
            ).all()
            removable_total = sum(alloc.amount_paise for _, alloc in grant_rows)
            if excess_to_remove > removable_total:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=(
                        "Cannot reduce collected funds below verified online donor contributions. "
                        f"Maximum reducible admin grant is {removable_total} paise."
                    ),
                )
            for intent, alloc in grant_rows:
                if excess_to_remove <= 0:
                    break
                orig_entry = db.scalar(
                    select(LedgerEntry)
                    .where(LedgerEntry.donation_intent_id == intent.id)
                    .order_by(LedgerEntry.created_at.asc())
                )
                if alloc.amount_paise <= excess_to_remove:
                    intent.status = DonationIntentStatus.CANCELLED
                    if orig_entry is not None:
                        db.add(
                            LedgerEntry(
                                donation_intent_id=intent.id,
                                original_entry_id=orig_entry.id,
                                entry_type=LedgerEntryType.REVERSAL,
                                amount_paise=alloc.amount_paise,
                                reference=f"rev-grant-{uuid.uuid4().hex[:14]}",
                                adjustment_reason=reason,
                            )
                        )
                    excess_to_remove -= alloc.amount_paise
                else:
                    # Partial reduction: reverse old grant and re-record remainder cleanly.
                    remainder = alloc.amount_paise - excess_to_remove
                    intent.status = DonationIntentStatus.CANCELLED
                    if orig_entry is not None:
                        db.add(
                            LedgerEntry(
                                donation_intent_id=intent.id,
                                original_entry_id=orig_entry.id,
                                entry_type=LedgerEntryType.REVERSAL,
                                amount_paise=alloc.amount_paise,
                                reference=f"rev-grant-{uuid.uuid4().hex[:14]}",
                                adjustment_reason=reason,
                            )
                        )
                    rem_intent = DonationIntent(
                        user_id=admin_user.id,
                        idempotency_key=f"admin-grant-{uuid.uuid4().hex}",
                        amount_paise=remainder,
                        currency="INR",
                        status=DonationIntentStatus.PAID,
                    )
                    db.add(rem_intent)
                    db.flush()
                    db.add(
                        DonationAllocation(
                            donation_intent_id=rem_intent.id,
                            cause_id=cause.id,
                            amount_paise=remainder,
                        )
                    )
                    db.add(
                        LedgerEntry(
                            donation_intent_id=rem_intent.id,
                            entry_type=LedgerEntryType.ADJUSTMENT,
                            amount_paise=remainder,
                            reference=f"adj-grant-{uuid.uuid4().hex[:14]}",
                            adjustment_reason=f"[ADMIN ADJUSTED BALANCE] {reason}",
                        )
                    )
                    excess_to_remove = 0

    if payload.target_utilized_paise is not None and payload.target_utilized_paise != old_utilized:
        if payload.target_utilized_paise > old_utilized:
            delta_spent = payload.target_utilized_paise - old_utilized
            now = datetime.now(UTC)
            db.add(
                UtilizationReport(
                    cause_id=cause.id,
                    report_title=f"Verified Expenditure Update ({now.strftime('%Y-%m-%d')})",
                    description=reason,
                    amount_spent_paise=delta_spent,
                    evidence_reference=f"evidence-vault/admin-{uuid.uuid4().hex[:10]}.pdf",
                    submitted_at=now,
                    verified_at=now,
                    status=UtilizationReportStatus.VERIFIED,
                )
            )
        else:
            # Mark prior verified reports superseded down to target if correcting entered totals.
            to_reduce = old_utilized - payload.target_utilized_paise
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
            for rep in reports:
                if to_reduce <= 0:
                    break
                if rep.amount_spent_paise <= to_reduce:
                    rep.status = UtilizationReportStatus.REJECTED
                    to_reduce -= rep.amount_spent_paise
                else:
                    remainder = rep.amount_spent_paise - to_reduce
                    rep.status = UtilizationReportStatus.REJECTED
                    now = datetime.now(UTC)
                    db.add(
                        UtilizationReport(
                            cause_id=cause.id,
                            report_title=f"{rep.report_title} (Adjusted)",
                            description=reason,
                            amount_spent_paise=remainder,
                            evidence_reference=rep.evidence_reference,
                            submitted_at=now,
                            verified_at=now,
                            status=UtilizationReportStatus.VERIFIED,
                        )
                    )
                    to_reduce = 0

    cause.updated_at = datetime.now(UTC)
    db.flush()
    new_collected, new_utilized, new_available = compute_cause_financials(db, cause.id)

    db.add(
        AuditEvent(
            actor_user_id=admin_user.id,
            entity_type="cause",
            entity_id=str(cause.id),
            action="CAUSE_FUNDS_UPDATED",
            old_values={
                "goal_paise": old_goal,
                "total_collected_paise": old_collected,
                "total_utilized_paise": old_utilized,
            },
            new_values={
                "goal_paise": cause.goal_paise,
                "total_collected_paise": new_collected,
                "total_utilized_paise": new_utilized,
                "reason": reason,
            },
            ip_address=ip_address,
            user_agent=user_agent,
        )
    )
    db.commit()

    return AdminCauseFundsUpdateResponse(
        cause_id=cause.id,
        goal_paise=cause.goal_paise,
        total_collected_paise=new_collected,
        total_utilized_paise=new_utilized,
        available_balance_paise=new_available,
    )
