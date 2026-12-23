"""Administrative dashboard, user, referral, and audit endpoints."""

import uuid
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, Query
from sqlalchemy import case, func, or_, select
from sqlalchemy.orm import Session

from app.api.deps import (
    exclude_organization_only_users_clause,
    get_request_context,
    get_user_roles,
    require_roles,
)
from app.core.database import get_db
from app.models.audit import AuditEvent
from app.models.cause import Cause, CauseStatus, UtilizationReport, UtilizationReportStatus
from app.models.donation import DonationAllocation, DonationIntent, DonationIntentStatus
from app.models.ledger import LedgerEntry, LedgerEntryType
from app.models.payment import PaymentAttempt, VerifiedPayment
from app.models.referral import ReferralCode, ReferralRedemption
from app.models.user import KYCStatus, User
from app.schemas.admin import (
    AdminCauseFundsUpdateRequest,
    AdminCauseFundsUpdateResponse,
    AdminDonationAllocationRead,
    AdminDonationListRead,
    AdminDonationRead,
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
    summary="List donors and user accounts with their roles (Admin only)",
)
def list_admin_users(
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    search: str | None = Query(default=None),
    _: User = Depends(require_roles("ADMIN", "SUPER_ADMIN")),
    db: Session = Depends(get_db),
) -> AdminUserListRead:
    """Return active donor/admin user accounts with optional search filter."""
    visibility_filter = (
        User.is_archived.is_(False),
        exclude_organization_only_users_clause(),
    )
    stmt = select(User).where(*visibility_filter)
    count_stmt = select(func.count(User.id)).where(*visibility_filter)
    term = search.strip().lower() if search else ""
    if term:
        pattern = f"%{term}%"
        filter_expr = or_(
            func.lower(User.full_name).like(pattern),
            func.lower(User.email).like(pattern),
        )
        stmt = stmt.where(filter_expr)
        count_stmt = count_stmt.where(filter_expr)
    users = list(
        db.scalars(stmt.order_by(User.created_at.desc()).offset(offset).limit(limit)).all()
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
        total=db.scalar(count_stmt) or 0,
    )


@router.get(
    "/donations",
    response_model=AdminDonationListRead,
    summary="List donations, contributions, and cause allocations (Admin only)",
)
def list_admin_donations(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    status_filter: DonationIntentStatus | None = Query(default=None),
    search: str | None = Query(default=None),
    _: User = Depends(require_roles("ADMIN", "SUPER_ADMIN", "FINANCE_ADMIN")),
    db: Session = Depends(get_db),
) -> AdminDonationListRead:
    """Return donation intents enriched with donor details, allocations, and payment status."""
    stmt = select(DonationIntent, User).join(User, User.id == DonationIntent.user_id)
    count_stmt = select(func.count(DonationIntent.id)).join(User, User.id == DonationIntent.user_id)
    if status_filter is not None:
        stmt = stmt.where(DonationIntent.status == status_filter)
        count_stmt = count_stmt.where(DonationIntent.status == status_filter)
    term = search.strip().lower() if search else ""
    if term:
        pattern = f"%{term}%"
        filter_expr = or_(
            func.lower(User.full_name).like(pattern),
            func.lower(User.email).like(pattern),
            func.lower(DonationIntent.idempotency_key).like(pattern),
        )
        stmt = stmt.where(filter_expr)
        count_stmt = count_stmt.where(filter_expr)

    rows = db.execute(
        stmt.order_by(DonationIntent.created_at.desc()).offset(offset).limit(limit)
    ).all()
    intent_ids = [intent.id for intent, _ in rows]

    allocations_by_intent: dict[uuid.UUID, list[AdminDonationAllocationRead]] = {}
    attempts_by_intent: dict[uuid.UUID, PaymentAttempt] = {}
    verified_by_attempt: dict[uuid.UUID, uuid.UUID] = {}
    if intent_ids:
        alloc_rows = db.execute(
            select(DonationAllocation, Cause.title)
            .join(Cause, Cause.id == DonationAllocation.cause_id)
            .where(DonationAllocation.donation_intent_id.in_(intent_ids))
        ).all()
        for alloc, cause_title in alloc_rows:
            allocations_by_intent.setdefault(alloc.donation_intent_id, []).append(
                AdminDonationAllocationRead(
                    cause_id=alloc.cause_id,
                    cause_title=cause_title,
                    amount_paise=alloc.amount_paise,
                )
            )

        attempt_rows = list(
            db.scalars(
                select(PaymentAttempt)
                .where(PaymentAttempt.donation_intent_id.in_(intent_ids))
                .order_by(PaymentAttempt.created_at.desc())
            ).all()
        )
        for attempt in attempt_rows:
            attempts_by_intent.setdefault(attempt.donation_intent_id, attempt)

        attempt_ids = [attempt.id for attempt in attempts_by_intent.values()]
        if attempt_ids:
            for verified in db.scalars(
                select(VerifiedPayment).where(VerifiedPayment.payment_attempt_id.in_(attempt_ids))
            ).all():
                verified_by_attempt[verified.payment_attempt_id] = verified.id

    items: list[AdminDonationRead] = []
    for intent, donor in rows:
        attempt = attempts_by_intent.get(intent.id)
        items.append(
            AdminDonationRead(
                id=intent.id,
                donor_user_id=donor.id,
                donor_full_name=donor.full_name,
                donor_email=donor.email,
                idempotency_key=intent.idempotency_key,
                amount_paise=intent.amount_paise,
                currency=intent.currency,
                status=intent.status,
                payment_attempt_id=attempt.id if attempt else None,
                payment_provider=attempt.provider if attempt else None,
                payment_status=attempt.status if attempt else None,
                verified_payment_id=(verified_by_attempt.get(attempt.id) if attempt else None),
                allocations=allocations_by_intent.get(intent.id, []),
                created_at=intent.created_at,
            )
        )

    return AdminDonationListRead(
        items=items,
        total=db.scalar(count_stmt) or 0,
    )


@router.get(
    "/referrals",
    response_model=AdminReferralListRead,
    summary="List referral codes and redemption counts (Admin only)",
)
def list_admin_referrals(
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    search: str | None = Query(default=None),
    _: User = Depends(require_roles("ADMIN", "SUPER_ADMIN")),
    db: Session = Depends(get_db),
) -> AdminReferralListRead:
    """Return referral codes, owners, and redemption totals."""
    stmt = (
        select(ReferralCode, User.email, func.count(ReferralRedemption.id))
        .join(User, User.id == ReferralCode.user_id)
        .outerjoin(
            ReferralRedemption,
            ReferralRedemption.referral_code_id == ReferralCode.id,
        )
    )
    count_stmt = select(func.count(ReferralCode.id)).join(User, User.id == ReferralCode.user_id)
    term = search.strip().lower() if search else ""
    if term:
        pattern = f"%{term}%"
        filter_expr = or_(
            func.lower(ReferralCode.code).like(pattern),
            func.lower(User.email).like(pattern),
        )
        stmt = stmt.where(filter_expr)
        count_stmt = count_stmt.where(filter_expr)

    rows = db.execute(
        stmt.group_by(ReferralCode.id, User.email)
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
        total=db.scalar(count_stmt) or 0,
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
