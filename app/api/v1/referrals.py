"""Referral code generation and redemption API endpoints."""

import uuid

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_request_context, get_user_roles, require_roles
from app.core.database import get_db
from app.models.user import User
from app.schemas.referral import (
    ReferralCodeRead,
    ReferralCodeStatusUpdate,
    ReferralRedeemRequest,
    ReferralRedemptionRead,
)
from app.services.audit import RequestContext
from app.services.referral import (
    create_referral_code,
    list_user_referral_codes,
    redeem_referral_code,
    update_referral_code_status,
)

router = APIRouter(prefix="/referrals", tags=["Referrals"])


@router.post(
    "/codes",
    response_model=ReferralCodeRead,
    status_code=status.HTTP_201_CREATED,
    summary="Generate a new referral code (Admin only)",
)
def generate_referral_code(
    current_user: User = Depends(require_roles("ADMIN", "SUPER_ADMIN")),
    db: Session = Depends(get_db),
    context: RequestContext = Depends(get_request_context),
) -> ReferralCodeRead:
    """Create a unique referral code issued by an administrator."""
    code = create_referral_code(db, owner=current_user, context=context)
    return ReferralCodeRead(
        id=code.id,
        user_id=code.user_id,
        code=code.code,
        is_active=code.is_active,
        created_at=code.created_at,
        redemption_count=0,
    )


@router.get(
    "/codes/me",
    response_model=list[ReferralCodeRead],
    summary="List referral codes belonging to the authenticated user",
)
def list_my_referral_codes(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ReferralCodeRead]:
    """Return caller's referral codes with redemption counts."""
    rows = list_user_referral_codes(db, user_id=current_user.id)
    return [
        ReferralCodeRead(
            id=code.id,
            user_id=code.user_id,
            code=code.code,
            is_active=code.is_active,
            created_at=code.created_at,
            redemption_count=count,
        )
        for code, count in rows
    ]


@router.patch(
    "/codes/{code_id}",
    response_model=ReferralCodeRead,
    summary="Activate or deactivate a referral code",
)
def patch_referral_code_status(
    code_id: uuid.UUID,
    payload: ReferralCodeStatusUpdate,
    current_user: User = Depends(require_roles("ADMIN", "SUPER_ADMIN")),
    db: Session = Depends(get_db),
    context: RequestContext = Depends(get_request_context),
) -> ReferralCodeRead:
    """Toggle referral code active flag (owner or ADMIN/SUPER_ADMIN)."""
    roles = set(get_user_roles(db, current_user.id))
    is_admin = bool(roles & {"ADMIN", "SUPER_ADMIN"})
    code, count = update_referral_code_status(
        db,
        code_id=code_id,
        is_active=payload.is_active,
        actor=current_user,
        is_admin=is_admin,
        context=context,
    )
    return ReferralCodeRead(
        id=code.id,
        user_id=code.user_id,
        code=code.code,
        is_active=code.is_active,
        created_at=code.created_at,
        redemption_count=count,
    )


@router.post(
    "/redeem",
    response_model=ReferralRedemptionRead,
    status_code=status.HTTP_201_CREATED,
    summary="Redeem a referral code",
)
def redeem_referral(
    payload: ReferralRedeemRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    context: RequestContext = Depends(get_request_context),
) -> ReferralRedemptionRead:
    """Redeem an active referral code once per user (blocks self-referral)."""
    redemption = redeem_referral_code(
        db,
        code=payload.code,
        referred_user=current_user,
        context=context,
    )
    return ReferralRedemptionRead.model_validate(redemption)
