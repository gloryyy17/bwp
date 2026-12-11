"""Read-only queries and admin user-status controls for M7 admin-web."""

import uuid

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.access import Role, UserRole
from app.models.audit import AuditEvent
from app.models.cause import Cause, CauseStatus
from app.models.kyc import KYCSubmission
from app.models.ledger import LedgerEntry, LedgerEntryType
from app.models.referral import ReferralCode, ReferralRedemption
from app.models.user import AccountStatus, KYCStatus, User
from app.schemas.admin import (
    AdminAuditEventItem,
    AdminAuditListResponse,
    AdminLedgerEntryItem,
    AdminLedgerListResponse,
    AdminOverviewResponse,
    AdminReferralItem,
    AdminReferralListResponse,
    AdminUserItem,
    AdminUserListResponse,
    AdminUserStatusUpdateRequest,
)


def get_admin_overview(db: Session) -> AdminOverviewResponse:
    """Compute aggregate platform metrics in paise and counts."""
    total_users = db.scalar(select(func.count(User.id))) or 0
    pending_kyc_count = (
        db.scalar(
            select(func.count(KYCSubmission.id)).where(
                KYCSubmission.status.in_([KYCStatus.SUBMITTED, KYCStatus.CORRECTION_REQUIRED])
            )
        )
        or 0
    )
    active_causes_count = (
        db.scalar(select(func.count(Cause.id)).where(Cause.status == CauseStatus.ACTIVE)) or 0
    )
    total_donated_paise = (
        db.scalar(
            select(func.coalesce(func.sum(LedgerEntry.amount_paise), 0)).where(
                LedgerEntry.entry_type == LedgerEntryType.CREDIT
            )
        )
        or 0
    )
    total_audit_events = db.scalar(select(func.count(AuditEvent.id))) or 0

    return AdminOverviewResponse(
        total_users=total_users,
        pending_kyc_count=pending_kyc_count,
        active_causes_count=active_causes_count,
        total_donated_paise=int(total_donated_paise),
        total_audit_events=total_audit_events,
    )


def list_admin_users(
    db: Session,
    limit: int = 50,
    offset: int = 0,
) -> AdminUserListResponse:
    """List platform users with their assigned roles."""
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
                kyc_status=user.kyc_status,
                account_status=user.account_status,
                roles=sorted(roles),
                created_at=user.created_at,
            )
        )
    return AdminUserListResponse(items=items, total=total)


def update_user_account_status(
    db: Session,
    target_user_id: uuid.UUID,
    admin_user: User,
    payload: AdminUserStatusUpdateRequest,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> AdminUserItem:
    """Update a user's account status (ACTIVE/SUSPENDED) and record an AuditEvent."""
    if target_user_id == admin_user.id and payload.account_status == AccountStatus.SUSPENDED:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Administrators cannot suspend their own account.",
        )

    target = db.get(User, target_user_id)
    if target is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")

    old_status = target.account_status.value
    target.account_status = payload.account_status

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
        kyc_status=target.kyc_status,
        account_status=target.account_status,
        roles=sorted(roles),
        created_at=target.created_at,
    )


def list_admin_referrals(
    db: Session,
    limit: int = 50,
    offset: int = 0,
) -> AdminReferralListResponse:
    """List referral codes with owner email and redemption counts."""
    total = db.scalar(select(func.count(ReferralCode.id))) or 0
    rows = db.execute(
        select(ReferralCode, User.email)
        .join(User, User.id == ReferralCode.user_id)
        .order_by(ReferralCode.created_at.desc())
        .limit(limit)
        .offset(offset)
    ).all()

    items: list[AdminReferralItem] = []
    for ref_code, owner_email in rows:
        redemption_count = (
            db.scalar(
                select(func.count(ReferralRedemption.id)).where(
                    ReferralRedemption.referral_code_id == ref_code.id
                )
            )
            or 0
        )
        items.append(
            AdminReferralItem(
                id=ref_code.id,
                code=ref_code.code,
                owner_user_id=ref_code.user_id,
                owner_email=owner_email,
                is_active=ref_code.is_active,
                redemption_count=redemption_count,
                created_at=ref_code.created_at,
            )
        )
    return AdminReferralListResponse(items=items, total=total)


def list_admin_ledger(
    db: Session,
    entry_type: LedgerEntryType | None = None,
    limit: int = 50,
    offset: int = 0,
) -> AdminLedgerListResponse:
    """Read-only paginated listing of append-only ledger entries."""
    stmt = select(LedgerEntry)
    count_stmt = select(func.count(LedgerEntry.id))
    if entry_type is not None:
        stmt = stmt.where(LedgerEntry.entry_type == entry_type)
        count_stmt = count_stmt.where(LedgerEntry.entry_type == entry_type)

    total = db.scalar(count_stmt) or 0
    rows = list(
        db.scalars(stmt.order_by(LedgerEntry.created_at.desc()).limit(limit).offset(offset)).all()
    )
    return AdminLedgerListResponse(
        items=[AdminLedgerEntryItem.model_validate(r) for r in rows],
        total=total,
    )


def list_admin_audit_events(
    db: Session,
    entity_type: str | None = None,
    action: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> AdminAuditListResponse:
    """Read-only paginated listing of immutable audit events."""
    stmt = select(AuditEvent)
    count_stmt = select(func.count(AuditEvent.id))

    if entity_type:
        stmt = stmt.where(AuditEvent.entity_type == entity_type)
        count_stmt = count_stmt.where(AuditEvent.entity_type == entity_type)
    if action:
        stmt = stmt.where(AuditEvent.action == action)
        count_stmt = count_stmt.where(AuditEvent.action == action)

    total = db.scalar(count_stmt) or 0
    rows = list(
        db.scalars(stmt.order_by(AuditEvent.created_at.desc()).limit(limit).offset(offset)).all()
    )
    return AdminAuditListResponse(
        items=[AdminAuditEventItem.model_validate(r) for r in rows],
        total=total,
    )
