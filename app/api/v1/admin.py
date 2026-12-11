"""M7 admin-web backend endpoints: overview, users, referrals, read-only ledger, audit log."""

import uuid

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.orm import Session

from app.api.deps import require_admin_reauth, require_roles
from app.core.database import get_db
from app.models.ledger import LedgerEntryType
from app.models.user import User
from app.schemas.admin import (
    AdminAuditListResponse,
    AdminLedgerListResponse,
    AdminOverviewResponse,
    AdminReferralListResponse,
    AdminUserItem,
    AdminUserListResponse,
    AdminUserStatusUpdateRequest,
)
from app.services.admin import (
    get_admin_overview,
    list_admin_audit_events,
    list_admin_ledger,
    list_admin_referrals,
    list_admin_users,
    update_user_account_status,
)

router = APIRouter(prefix="/admin", tags=["Admin Console"])


def _client_meta(request: Request) -> tuple[str | None, str | None]:
    ip_address = request.client.host if request.client else None
    user_agent = request.headers.get("User-Agent")
    return ip_address, user_agent


@router.get("/overview", response_model=AdminOverviewResponse)
def get_overview_endpoint(
    _: User = Depends(
        require_roles(
            "SUPER_ADMIN",
            "ADMIN",
            "KYC_REVIEWER",
            "CONTENT_ADMIN",
            "CONTENT_MANAGER",
            "FINANCE_ADMIN",
            "FINANCE_AUDITOR",
        )
    ),
    db: Session = Depends(get_db),
) -> AdminOverviewResponse:
    """Aggregate platform overview metrics."""
    return get_admin_overview(db)


@router.get("/users", response_model=AdminUserListResponse)
def list_users_endpoint(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    _: User = Depends(require_roles("SUPER_ADMIN", "ADMIN")),
    db: Session = Depends(get_db),
) -> AdminUserListResponse:
    """List platform users (Admin only)."""
    return list_admin_users(db, limit=limit, offset=offset)


@router.patch("/users/{user_id}/status", response_model=AdminUserItem)
def update_user_status_endpoint(
    user_id: uuid.UUID,
    payload: AdminUserStatusUpdateRequest,
    request: Request,
    admin_user: User = Depends(require_admin_reauth),
    db: Session = Depends(get_db),
) -> AdminUserItem:
    """Update user account status (ACTIVE/SUSPENDED) with AuditEvent (Admin only)."""
    ip_address, user_agent = _client_meta(request)
    return update_user_account_status(
        db=db,
        target_user_id=user_id,
        admin_user=admin_user,
        payload=payload,
        ip_address=ip_address,
        user_agent=user_agent,
    )


@router.get("/referrals", response_model=AdminReferralListResponse)
def list_referrals_endpoint(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    _: User = Depends(require_roles("SUPER_ADMIN", "ADMIN")),
    db: Session = Depends(get_db),
) -> AdminReferralListResponse:
    """Read-only referral codes and redemption counts (Admin only)."""
    return list_admin_referrals(db, limit=limit, offset=offset)


@router.get("/ledger", response_model=AdminLedgerListResponse)
def list_ledger_endpoint(
    entry_type: LedgerEntryType | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    _: User = Depends(require_roles("SUPER_ADMIN", "ADMIN", "FINANCE_ADMIN", "FINANCE_AUDITOR")),
    db: Session = Depends(get_db),
) -> AdminLedgerListResponse:
    """Read-only view of append-only ledger entries (Admin / Finance Auditor)."""
    return list_admin_ledger(db, entry_type=entry_type, limit=limit, offset=offset)


@router.get("/audit-events", response_model=AdminAuditListResponse)
def list_audit_events_endpoint(
    entity_type: str | None = Query(default=None),
    action: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    _: User = Depends(require_roles("SUPER_ADMIN", "ADMIN", "FINANCE_ADMIN", "FINANCE_AUDITOR")),
    db: Session = Depends(get_db),
) -> AdminAuditListResponse:
    """Read-only view of immutable audit events (Admin / Finance Auditor)."""
    return list_admin_audit_events(
        db,
        entity_type=entity_type,
        action=action,
        limit=limit,
        offset=offset,
    )
