"""Admin Web management endpoints: overview, users, KYC queue, referrals, funds, ledger, audit."""

import uuid

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.api.v1.admin_deps import require_admin_reauth
from app.core.database import get_db
from app.models.ledger import LedgerEntryType
from app.models.user import KYCStatus, User
from app.schemas.admin import (
    AdminAuditEventItem,
    AdminCauseFundsUpdateRequest,
    AdminCauseFundsUpdateResponse,
    AdminLedgerListResponse,
    AdminOverviewResponse,
    AdminReferralListResponse,
    AdminUserItem,
    AdminUserListResponse,
    AdminUserStatusUpdateRequest,
)
from app.schemas.kyc import KYCQueueResponse
from app.services.admin import (
    get_admin_overview,
    list_admin_audit_events,
    list_admin_ledger,
    list_admin_referrals,
    list_admin_users,
    update_admin_user_status,
    update_cause_funds_audited,
)
from app.services.kyc import list_kyc_queue_paginated
from app.services.seed_causes import seed_sample_causes

router = APIRouter(prefix="/admin", tags=["Admin"])


def _client_meta(request: Request) -> tuple[str | None, str | None]:
    return (
        request.client.host if request.client else None,
        request.headers.get("User-Agent"),
    )


@router.get("/overview", response_model=AdminOverviewResponse)
def admin_overview_endpoint(
    _: User = Depends(
        require_roles("SUPER_ADMIN", "ADMIN", "KYC_REVIEWER", "CONTENT_ADMIN", "FINANCE_ADMIN")
    ),
    db: Session = Depends(get_db),
) -> AdminOverviewResponse:
    """Return high-level platform metrics for the Admin Overview screen."""
    return get_admin_overview(db)


@router.get("/kyc/queue", response_model=KYCQueueResponse)
def admin_kyc_queue_endpoint(
    status_filter: KYCStatus | None = Query(default=KYCStatus.SUBMITTED, alias="status"),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    _: User = Depends(require_roles("SUPER_ADMIN", "ADMIN", "KYC_REVIEWER")),
    db: Session = Depends(get_db),
) -> KYCQueueResponse:
    """List KYC submissions with user details for the Admin Web review queue."""
    return list_kyc_queue_paginated(db=db, status_filter=status_filter, limit=limit, offset=offset)


@router.get("/users", response_model=AdminUserListResponse)
def admin_users_endpoint(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    _: User = Depends(require_roles("SUPER_ADMIN", "ADMIN")),
    db: Session = Depends(get_db),
) -> AdminUserListResponse:
    """List registered users and roles."""
    return list_admin_users(db=db, limit=limit, offset=offset)


@router.patch("/users/{user_id}/status", response_model=AdminUserItem)
def admin_update_user_status_endpoint(
    user_id: uuid.UUID,
    payload: AdminUserStatusUpdateRequest,
    request: Request,
    admin_user: User = Depends(require_admin_reauth),
    db: Session = Depends(get_db),
) -> AdminUserItem:
    """Activate or suspend a user account (requires Admin re-authentication)."""
    ip_address, user_agent = _client_meta(request)
    return update_admin_user_status(
        db=db,
        user_id=user_id,
        admin_user=admin_user,
        payload=payload,
        ip_address=ip_address,
        user_agent=user_agent,
    )


@router.get("/referrals", response_model=AdminReferralListResponse)
def admin_referrals_endpoint(
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    _: User = Depends(require_roles("SUPER_ADMIN", "ADMIN")),
    db: Session = Depends(get_db),
) -> AdminReferralListResponse:
    """List referral codes and their redemption counts."""
    return list_admin_referrals(db=db, limit=limit, offset=offset)


@router.get("/ledger", response_model=AdminLedgerListResponse)
def admin_ledger_endpoint(
    entry_type: LedgerEntryType | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    _: User = Depends(require_roles("SUPER_ADMIN", "ADMIN", "FINANCE_ADMIN")),
    db: Session = Depends(get_db),
) -> AdminLedgerListResponse:
    """Read-only append-only financial ledger entries."""
    return list_admin_ledger(db=db, entry_type=entry_type, limit=limit, offset=offset)


@router.get("/audit-events", response_model=list[AdminAuditEventItem])
def admin_audit_events_endpoint(
    entity_type: str | None = Query(default=None),
    action: str | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    _: User = Depends(require_roles("SUPER_ADMIN", "ADMIN", "FINANCE_ADMIN")),
    db: Session = Depends(get_db),
) -> list[AdminAuditEventItem]:
    """Return immutable platform audit events."""
    return list_admin_audit_events(
        db=db,
        entity_type=entity_type,
        action=action,
        limit=limit,
        offset=offset,
    ).items


@router.post("/causes/{cause_id}/funds", response_model=AdminCauseFundsUpdateResponse)
def admin_update_cause_funds_endpoint(
    cause_id: uuid.UUID,
    payload: AdminCauseFundsUpdateRequest,
    request: Request,
    admin_user: User = Depends(
        require_roles("SUPER_ADMIN", "ADMIN", "FINANCE_ADMIN", "CONTENT_ADMIN")
    ),
    db: Session = Depends(get_db),
) -> AdminCauseFundsUpdateResponse:
    """Apply audited updates to a cause's funding goal, collected grants, or utilization totals."""
    ip_address, user_agent = _client_meta(request)
    return update_cause_funds_audited(
        db=db,
        cause_id=cause_id,
        admin_user=admin_user,
        payload=payload,
        ip_address=ip_address,
        user_agent=user_agent,
    )


@router.post("/seed-causes")
def admin_seed_causes_endpoint(
    admin_user: User = Depends(require_roles("SUPER_ADMIN", "ADMIN", "CONTENT_ADMIN")),
    db: Session = Depends(get_db),
) -> dict[str, int]:
    """Idempotently seed sample localized BWP causes with images and baseline corpus."""
    created = seed_sample_causes(db=db, owner_user=admin_user)
    db.commit()
    return {"created": created}
