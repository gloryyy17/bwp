"""Administrative dashboard, user, referral, and audit endpoints."""

import uuid
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, Query
from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.api.deps import get_request_context, get_user_roles, require_roles
from app.core.database import get_db
from app.models.audit import AuditEvent
from app.models.cause import Cause, CauseStatus, UtilizationReport, UtilizationReportStatus
from app.models.ledger import LedgerEntry, LedgerEntryType
from app.models.referral import ReferralCode, ReferralRedemption
from app.models.user import KYCStatus, User
from app.schemas.admin import (
    AdminCauseFundsUpdateRequest,
    AdminCauseFundsUpdateResponse,
    AdminOverviewRead,
    AdminReferralListRead,
    AdminReferralRead,
    AdminStatisticsMonthRead,
    AdminStatisticsRead,
    AdminUserListRead,
    AdminUserRead,
)
from app.schemas.common import AuditEventRead
from app.services.audit import RequestContext
from app.services.cause_funds import update_cause_funds_audited

router = APIRouter(prefix="/admin", tags=["Admin & Audit"])


@router.get(
    "/overview",
    response_model=AdminOverviewRead,
    summary="Get administrative dashboard totals (Admin only)",
)
def get_admin_overview(
    _: User = Depends(require_roles("ADMIN", "SUPER_ADMIN")),
    db: Session = Depends(get_db),
) -> AdminOverviewRead:
    """Return user, KYC, cause, verified-ledger, and audit totals."""
    net_verified_donations = case(
        (LedgerEntry.entry_type == LedgerEntryType.CREDIT, LedgerEntry.amount_paise),
        (LedgerEntry.entry_type == LedgerEntryType.REVERSAL, -LedgerEntry.amount_paise),
        else_=0,
    )
    return AdminOverviewRead(
        total_users=db.scalar(select(func.count(User.id))) or 0,
        pending_kyc_count=db.scalar(
            select(func.count(User.id)).where(User.kyc_status == KYCStatus.SUBMITTED)
        )
        or 0,
        active_causes_count=db.scalar(
            select(func.count(Cause.id)).where(Cause.status == CauseStatus.ACTIVE)
        )
        or 0,
        total_donated_paise=db.scalar(select(func.coalesce(func.sum(net_verified_donations), 0)))
        or 0,
        total_audit_events=db.scalar(select(func.count(AuditEvent.id))) or 0,
    )


@router.get(
    "/statistics",
    response_model=AdminStatisticsRead,
    summary="Get verified monthly donation and fund-utilization totals (Admin only)",
)
def get_admin_statistics(
    months: int = Query(default=6, ge=3, le=12),
    _: User = Depends(require_roles("ADMIN", "SUPER_ADMIN")),
    db: Session = Depends(get_db),
) -> AdminStatisticsRead:
    """Aggregate verified donation credits, reversals, and verified utilization reports."""
    now = datetime.now(UTC)
    current_month_index = now.year * 12 + now.month - 1
    periods: list[str] = []
    period_values: dict[str, dict[str, int]] = {}
    for offset in range(months - 1, -1, -1):
        month_index = current_month_index - offset
        year, month_zero_indexed = divmod(month_index, 12)
        period = f"{year:04d}-{month_zero_indexed + 1:02d}"
        periods.append(period)
        period_values[period] = {
            "donations_paise": 0,
            "refunds_paise": 0,
            "utilization_paise": 0,
            "verified_donation_count": 0,
        }

    start_year, start_month = (int(value) for value in periods[0].split("-"))
    start_at = datetime(start_year, start_month, 1, tzinfo=UTC)
    next_month_index = current_month_index + 1
    next_year, next_month_zero_indexed = divmod(next_month_index, 12)
    end_at = datetime(next_year, next_month_zero_indexed + 1, 1, tzinfo=UTC)

    ledger_entries = db.scalars(
        select(LedgerEntry).where(
            LedgerEntry.created_at >= start_at,
            LedgerEntry.created_at < end_at,
            LedgerEntry.entry_type.in_((LedgerEntryType.CREDIT, LedgerEntryType.REVERSAL)),
        )
    ).all()
    for entry in ledger_entries:
        period = entry.created_at.strftime("%Y-%m")
        bucket = period_values.get(period)
        if bucket is None:
            continue
        if entry.entry_type == LedgerEntryType.CREDIT:
            bucket["donations_paise"] += entry.amount_paise
            bucket["verified_donation_count"] += 1
        else:
            bucket["refunds_paise"] += entry.amount_paise

    utilization_reports = db.scalars(
        select(UtilizationReport).where(
            UtilizationReport.status == UtilizationReportStatus.VERIFIED,
            UtilizationReport.verified_at.is_not(None),
            UtilizationReport.verified_at >= start_at,
            UtilizationReport.verified_at < end_at,
        )
    ).all()
    for report in utilization_reports:
        if report.verified_at is None:
            continue
        bucket = period_values.get(report.verified_at.strftime("%Y-%m"))
        if bucket is not None:
            bucket["utilization_paise"] += report.amount_spent_paise

    return AdminStatisticsRead(
        months=[
            AdminStatisticsMonthRead(
                period=period,
                net_donations_paise=values["donations_paise"] - values["refunds_paise"],
                **values,
            )
            for period, values in period_values.items()
        ]
    )


@router.get(
    "/users",
    response_model=AdminUserListRead,
    summary="List users and their roles (Admin only)",
)
def list_admin_users(
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    _: User = Depends(require_roles("ADMIN", "SUPER_ADMIN")),
    db: Session = Depends(get_db),
) -> AdminUserListRead:
    """Return user accounts with their assigned roles."""
    users = list(
        db.scalars(select(User).order_by(User.created_at.desc()).offset(offset).limit(limit)).all()
    )
    return AdminUserListRead(
        items=[
            AdminUserRead(
                id=user.id,
                full_name=user.full_name,
                email=user.email,
                kyc_status=user.kyc_status,
                account_status=user.account_status,
                roles=get_user_roles(db, user.id),
                created_at=user.created_at,
            )
            for user in users
        ],
        total=db.scalar(select(func.count(User.id))) or 0,
    )


@router.get(
    "/referrals",
    response_model=AdminReferralListRead,
    summary="List referral codes and redemption counts (Admin only)",
)
def list_admin_referrals(
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    _: User = Depends(require_roles("ADMIN", "SUPER_ADMIN")),
    db: Session = Depends(get_db),
) -> AdminReferralListRead:
    """Return referral codes, owners, and redemption totals."""
    rows = db.execute(
        select(ReferralCode, User.email, func.count(ReferralRedemption.id))
        .join(User, User.id == ReferralCode.user_id)
        .outerjoin(
            ReferralRedemption,
            ReferralRedemption.referral_code_id == ReferralCode.id,
        )
        .group_by(ReferralCode.id, User.email)
        .order_by(ReferralCode.created_at.desc())
        .offset(offset)
        .limit(limit)
    ).all()
    return AdminReferralListRead(
        items=[
            AdminReferralRead(
                id=code.id,
                code=code.code,
                owner_user_id=code.user_id,
                owner_email=owner_email,
                is_active=code.is_active,
                redemption_count=redemption_count,
                created_at=code.created_at,
            )
            for code, owner_email, redemption_count in rows
        ],
        total=db.scalar(select(func.count(ReferralCode.id))) or 0,
    )


@router.get(
    "/audit-events",
    response_model=list[AuditEventRead],
    summary="Query immutable security and financial audit events (Admin only)",
)
def list_audit_events(
    entity_type: str | None = Query(default=None),
    action: str | None = Query(default=None),
    actor_user_id: uuid.UUID | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    _: User = Depends(require_roles("ADMIN", "SUPER_ADMIN")),
    db: Session = Depends(get_db),
) -> list[AuditEventRead]:
    """Return audit events filtered by entity type, action, or actor."""
    stmt = select(AuditEvent)
    if entity_type is not None:
        stmt = stmt.where(AuditEvent.entity_type == entity_type.strip())
    if action is not None:
        stmt = stmt.where(AuditEvent.action == action.strip())
    if actor_user_id is not None:
        stmt = stmt.where(AuditEvent.actor_user_id == actor_user_id)
    stmt = stmt.order_by(AuditEvent.created_at.desc()).offset(offset).limit(limit)
    events = list(db.scalars(stmt).all())
    return [AuditEventRead.model_validate(item) for item in events]


@router.post(
    "/causes/{cause_id}/funds",
    response_model=AdminCauseFundsUpdateResponse,
    summary="Apply audited updates to a cause funding goal and totals",
)
def update_admin_cause_funds(
    cause_id: uuid.UUID,
    payload: AdminCauseFundsUpdateRequest,
    admin_user: User = Depends(require_roles("ADMIN", "SUPER_ADMIN", "FINANCE_ADMIN")),
    db: Session = Depends(get_db),
    context: RequestContext = Depends(get_request_context),
) -> AdminCauseFundsUpdateResponse:
    """Apply financial adjustments through the append-only ledger and utilization reports."""
    return update_cause_funds_audited(
        db,
        cause_id=cause_id,
        admin_user=admin_user,
        payload=payload,
        context=context,
    )
