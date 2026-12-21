"""Referral code generation, management, and redemption services."""

import secrets
import uuid

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.referral import ReferralCode, ReferralRedemption
from app.models.user import User
from app.services.audit import RequestContext, record_audit_event

_CODE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


def _generate_code_string() -> str:
    suffix = "".join(secrets.choice(_CODE_ALPHABET) for _ in range(8))
    return f"BWP-{suffix}"


def create_referral_code(
    db: Session,
    *,
    owner: User,
    context: RequestContext,
    custom_code: str | None = None,
    is_admin: bool = False,
) -> ReferralCode:
    """Generate a unique active referral code (or custom admin code) for the user."""
    if custom_code is not None:
        if not is_admin:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only administrators can issue custom referral codes.",
            )
        if db.scalar(select(ReferralCode.id).where(ReferralCode.code == custom_code)) is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Referral code already exists.",
            )
        code_str = custom_code
    else:
        code_str = _generate_code_string()
        while db.scalar(select(ReferralCode.id).where(ReferralCode.code == code_str)) is not None:
            code_str = _generate_code_string()

    referral_code = ReferralCode(user_id=owner.id, code=code_str, is_active=True)
    db.add(referral_code)
    db.flush()

    record_audit_event(
        db,
        actor_user_id=owner.id,
        entity_type="referral_code",
        entity_id=referral_code.id,
        action="REFERRAL_CODE_CREATED",
        new_values={"code": referral_code.code, "is_active": True},
        context=context,
    )
    db.commit()
    db.refresh(referral_code)
    return referral_code


def list_user_referral_codes(db: Session, *, user_id: uuid.UUID) -> list[tuple[ReferralCode, int]]:
    """Return a user's referral codes along with redemption counts."""
    stmt = (
        select(ReferralCode, func.count(ReferralRedemption.id))
        .outerjoin(
            ReferralRedemption,
            ReferralRedemption.referral_code_id == ReferralCode.id,
        )
        .where(ReferralCode.user_id == user_id)
        .group_by(ReferralCode.id)
        .order_by(ReferralCode.created_at.desc())
    )
    return [(row[0], int(row[1])) for row in db.execute(stmt).all()]


def update_referral_code_status(
    db: Session,
    *,
    code_id: uuid.UUID,
    is_active: bool,
    actor: User,
    is_admin: bool,
    context: RequestContext,
) -> tuple[ReferralCode, int]:
    """Activate or deactivate a referral code owned by the caller (or admin)."""
    referral_code = db.get(ReferralCode, code_id)
    if referral_code is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Referral code not found.",
        )
    if referral_code.user_id != actor.id and not is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You cannot modify another user's referral code.",
        )

    old_active = referral_code.is_active
    referral_code.is_active = is_active
    record_audit_event(
        db,
        actor_user_id=actor.id,
        entity_type="referral_code",
        entity_id=referral_code.id,
        action="REFERRAL_CODE_STATUS_UPDATED",
        old_values={"is_active": old_active},
        new_values={"is_active": is_active},
        context=context,
    )
    db.commit()
    db.refresh(referral_code)
    count = (
        db.scalar(
            select(func.count(ReferralRedemption.id)).where(
                ReferralRedemption.referral_code_id == referral_code.id
            )
        )
        or 0
    )
    return referral_code, int(count)


def redeem_referral_code(
    db: Session,
    *,
    code: str,
    referred_user: User,
    context: RequestContext,
) -> ReferralRedemption:
    """Redeem a referral code once per user while blocking self-referral."""
    existing_redemption = db.scalar(
        select(ReferralRedemption).where(ReferralRedemption.referred_user_id == referred_user.id)
    )
    if existing_redemption is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="User has already redeemed a referral code.",
        )

    referral_code = db.scalar(select(ReferralCode).where(ReferralCode.code == code))
    if referral_code is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Referral code not found.",
        )
    if not referral_code.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Referral code is inactive.",
        )
    if referral_code.user_id == referred_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Self-referral is not allowed.",
        )

    redemption = ReferralRedemption(
        referral_code_id=referral_code.id,
        referred_user_id=referred_user.id,
    )
    db.add(redemption)
    db.flush()

    record_audit_event(
        db,
        actor_user_id=referred_user.id,
        entity_type="referral_redemption",
        entity_id=redemption.id,
        action="REFERRAL_REDEEMED",
        new_values={
            "referral_code_id": str(referral_code.id),
            "code": referral_code.code,
        },
        context=context,
    )
    db.commit()
    db.refresh(redemption)
    return redemption
