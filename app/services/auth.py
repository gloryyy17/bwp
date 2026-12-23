"""Authentication, JWT rotation, OTP verification, and RBAC services."""

import uuid
from datetime import timedelta

from fastapi import HTTPException, status
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.api.deps import get_user_roles
from app.core.config import Settings
from app.core.security import (
    constant_time_equals,
    create_access_token,
    ensure_utc,
    generate_numeric_otp,
    generate_opaque_token,
    hash_password,
    hash_token,
    utc_now,
    verify_password,
)
from app.models.access import OTPPurpose, OTPVerification, RefreshToken, Role, UserRole
from app.models.referral import ReferralCode, ReferralRedemption
from app.models.user import AccountStatus, User
from app.schemas.auth import RoleName
from app.services.audit import RequestContext, record_audit_event

OTP_TTL_MINUTES = 10


def _get_or_create_role(db: Session, role_name: RoleName) -> Role:
    role = db.scalar(select(Role).where(Role.name == role_name.value))
    if role is None:
        role = Role(name=role_name.value, description=f"{role_name.value} platform role")
        db.add(role)
        db.flush()
    return role


def register_user(
    db: Session,
    *,
    full_name: str,
    email: str,
    phone: str | None,
    password: str,
    context: RequestContext,
    referral_code: str | None = None,
) -> tuple[User, list[str]]:
    """Create a new active user with hashed password, default DONOR role, and audit entry."""
    existing_email = db.scalar(select(User.id).where(User.email == email))
    if existing_email is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )
    if phone is not None:
        existing_phone = db.scalar(select(User.id).where(User.phone == phone))
        if existing_phone is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An account with this phone number already exists.",
            )

    matched_referral: ReferralCode | None = None
    if referral_code is not None:
        matched_referral = db.scalar(select(ReferralCode).where(ReferralCode.code == referral_code))
        if matched_referral is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Referral code not found.",
            )
        if not matched_referral.is_active:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Referral code is inactive.",
            )

    user = User(
        full_name=full_name,
        email=email,
        phone=phone,
        password_hash=hash_password(password),
    )
    db.add(user)
    db.flush()

    donor_role = _get_or_create_role(db, RoleName.DONOR)
    db.add(UserRole(user_id=user.id, role_id=donor_role.id))

    if matched_referral is not None:
        redemption = ReferralRedemption(
            referral_code_id=matched_referral.id,
            referred_user_id=user.id,
        )
        db.add(redemption)
        db.flush()
        record_audit_event(
            db,
            actor_user_id=user.id,
            entity_type="referral_redemption",
            entity_id=redemption.id,
            action="REFERRAL_REDEEMED",
            new_values={
                "referral_code_id": str(matched_referral.id),
                "code": matched_referral.code,
            },
            context=context,
        )

    record_audit_event(
        db,
        actor_user_id=user.id,
        entity_type="user",
        entity_id=user.id,
        action="USER_REGISTERED",
        new_values={"email": user.email, "roles": [RoleName.DONOR.value]},
        context=context,
    )
    db.commit()
    db.refresh(user)
    return user, [RoleName.DONOR.value]


def update_user_profile(
    db: Session,
    *,
    current_user: User,
    full_name: str | None,
    phone: str | None,
    context: RequestContext,
) -> tuple[User, list[str]]:
    """Update permitted profile fields and audit the exact changed values."""
    old_values = {
        "full_name": current_user.full_name,
        "phone": current_user.phone,
    }
    new_full_name = current_user.full_name if full_name is None else full_name
    new_phone = current_user.phone if phone is None else phone

    if new_phone is not None:
        existing_phone = db.scalar(
            select(User.id).where(User.phone == new_phone, User.id != current_user.id)
        )
        if existing_phone is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An account with this phone number already exists.",
            )

    current_user.full_name = new_full_name
    current_user.phone = new_phone
    record_audit_event(
        db,
        actor_user_id=current_user.id,
        entity_type="user",
        entity_id=current_user.id,
        action="USER_PROFILE_UPDATED",
        old_values=old_values,
        new_values={
            "full_name": current_user.full_name,
            "phone": current_user.phone,
        },
        context=context,
    )
    db.commit()
    db.refresh(current_user)
    return current_user, get_user_roles(db, current_user.id)


def _issue_token_pair(db: Session, *, user: User, settings: Settings) -> tuple[str, str]:
    roles = get_user_roles(db, user.id)
    access_token = create_access_token(user_id=user.id, roles=roles, settings=settings)
    raw_refresh = generate_opaque_token(48)
    now = utc_now()
    refresh_record = RefreshToken(
        user_id=user.id,
        token_hash=hash_token(raw_refresh),
        expires_at=now + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
        created_at=now,
    )
    db.add(refresh_record)
    return access_token, raw_refresh


def login_user(
    db: Session,
    *,
    email: str,
    password: str,
    settings: Settings,
    context: RequestContext,
) -> tuple[str, str]:
    """Authenticate credentials and mint access + hashed refresh tokens."""
    user = db.scalar(select(User).where(User.email == email))
    if user is None or not verify_password(password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )
    if user.is_archived or user.account_status != AccountStatus.ACTIVE:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is suspended.",
        )

    access_token, raw_refresh = _issue_token_pair(db, user=user, settings=settings)
    record_audit_event(
        db,
        actor_user_id=user.id,
        entity_type="auth_session",
        entity_id=user.id,
        action="USER_LOGGED_IN",
        context=context,
    )
    db.commit()
    return access_token, raw_refresh


def rotate_refresh_token(
    db: Session,
    *,
    raw_refresh_token: str,
    settings: Settings,
    context: RequestContext,
) -> tuple[str, str]:
    """Rotate a valid refresh token and revoke all sessions if reuse is detected."""
    token_digest = hash_token(raw_refresh_token)
    stored = db.scalar(select(RefreshToken).where(RefreshToken.token_hash == token_digest))
    if stored is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token.",
        )

    now = utc_now()
    if stored.revoked_at is not None:
        # Defense against stolen refresh token replay: revoke all active sessions for user.
        db.execute(
            update(RefreshToken)
            .where(RefreshToken.user_id == stored.user_id, RefreshToken.revoked_at.is_(None))
            .values(revoked_at=now)
        )
        record_audit_event(
            db,
            actor_user_id=stored.user_id,
            entity_type="auth_session",
            entity_id=stored.id,
            action="REFRESH_TOKEN_REUSE_DETECTED",
            context=context,
        )
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token has been revoked.",
        )

    if ensure_utc(stored.expires_at) <= now:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token has expired.",
        )

    user = db.get(User, stored.user_id)
    if user is None or user.account_status != AccountStatus.ACTIVE:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account is inactive or unavailable.",
        )

    stored.revoked_at = now
    access_token, new_raw_refresh = _issue_token_pair(db, user=user, settings=settings)
    record_audit_event(
        db,
        actor_user_id=user.id,
        entity_type="auth_session",
        entity_id=stored.id,
        action="TOKEN_REFRESHED",
        context=context,
    )
    db.commit()
    return access_token, new_raw_refresh


def logout_user(
    db: Session,
    *,
    current_user: User,
    raw_refresh_token: str,
    context: RequestContext,
) -> None:
    """Revoke the supplied refresh token belonging to the authenticated user."""
    token_digest = hash_token(raw_refresh_token)
    stored = db.scalar(
        select(RefreshToken).where(
            RefreshToken.token_hash == token_digest,
            RefreshToken.user_id == current_user.id,
        )
    )
    if stored is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Refresh token not found for current user.",
        )
    if stored.revoked_at is None:
        stored.revoked_at = utc_now()
    record_audit_event(
        db,
        actor_user_id=current_user.id,
        entity_type="auth_session",
        entity_id=stored.id,
        action="USER_LOGGED_OUT",
        context=context,
    )
    db.commit()


def create_otp_challenge(
    db: Session,
    *,
    user: User | None,
    destination: str,
    purpose: OTPPurpose,
    settings: Settings,
    context: RequestContext,
) -> tuple[OTPVerification, str | None]:
    """Generate and persist a hashed 6-digit OTP challenge."""
    raw_otp = generate_numeric_otp(6)
    now = utc_now()
    challenge = OTPVerification(
        user_id=user.id if user else None,
        destination=destination,
        otp_hash=hash_token(raw_otp),
        purpose=purpose,
        expires_at=now + timedelta(minutes=OTP_TTL_MINUTES),
        created_at=now,
    )
    db.add(challenge)
    db.flush()

    record_audit_event(
        db,
        actor_user_id=user.id if user else None,
        entity_type="otp_verification",
        entity_id=challenge.id,
        action="OTP_REQUESTED",
        new_values={"purpose": purpose.value},
        context=context,
    )
    db.commit()
    db.refresh(challenge)

    mock_preview = (
        raw_otp if (settings.MOCK_MODE and settings.ENVIRONMENT != "production") else None
    )
    return challenge, mock_preview


def verify_otp_challenge(
    db: Session,
    *,
    destination: str,
    purpose: OTPPurpose,
    otp_code: str,
    actor_user_id: uuid.UUID | None,
    context: RequestContext,
) -> OTPVerification:
    """Verify the most recent unverified OTP challenge for destination + purpose."""
    stmt = (
        select(OTPVerification)
        .where(
            OTPVerification.destination == destination,
            OTPVerification.purpose == purpose,
            OTPVerification.verified_at.is_(None),
        )
        .order_by(OTPVerification.created_at.desc())
        .limit(1)
    )
    challenge = db.scalar(stmt)
    if challenge is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No active OTP challenge found for this destination.",
        )

    now = utc_now()
    if ensure_utc(challenge.expires_at) <= now:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="OTP challenge has expired.",
        )

    if not constant_time_equals(challenge.otp_hash, hash_token(otp_code)):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid OTP code.",
        )

    challenge.verified_at = now
    record_audit_event(
        db,
        actor_user_id=actor_user_id or challenge.user_id,
        entity_type="otp_verification",
        entity_id=challenge.id,
        action="OTP_VERIFIED",
        new_values={"purpose": purpose.value},
        context=context,
    )
    db.commit()
    db.refresh(challenge)
    return challenge


def assign_role_to_user(
    db: Session,
    *,
    target_user_id: uuid.UUID,
    role_name: RoleName,
    admin_user: User,
    context: RequestContext,
) -> tuple[User, list[str]]:
    """Assign an RBAC role to a target user (SUPER_ADMIN required to grant SUPER_ADMIN)."""
    if role_name == RoleName.SUPER_ADMIN:
        admin_roles = set(get_user_roles(db, admin_user.id))
        if RoleName.SUPER_ADMIN.value not in admin_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only SUPER_ADMIN may assign the SUPER_ADMIN role.",
            )

    target_user = db.get(User, target_user_id)
    if target_user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Target user not found.",
        )

    role = _get_or_create_role(db, role_name)
    existing = db.scalar(
        select(UserRole).where(
            UserRole.user_id == target_user.id,
            UserRole.role_id == role.id,
        )
    )
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"User already holds role {role_name.value}.",
        )

    db.add(UserRole(user_id=target_user.id, role_id=role.id))
    record_audit_event(
        db,
        actor_user_id=admin_user.id,
        entity_type="user_role",
        entity_id=target_user.id,
        action="ROLE_ASSIGNED",
        new_values={"role": role_name.value},
        context=context,
    )
    db.commit()
    return target_user, get_user_roles(db, target_user.id)


def update_user_account_status(
    db: Session,
    *,
    target_user_id: uuid.UUID,
    new_status: AccountStatus,
    reason: str,
    admin_user: User,
    context: RequestContext,
) -> User:
    """Activate or suspend a user account and revoke active tokens on suspension."""
    if target_user_id == admin_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Administrators cannot change their own account status.",
        )
    target_user = db.get(User, target_user_id)
    if target_user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Target user not found.",
        )

    old_status = target_user.account_status
    target_user.account_status = new_status
    if new_status == AccountStatus.SUSPENDED:
        db.execute(
            update(RefreshToken)
            .where(RefreshToken.user_id == target_user.id, RefreshToken.revoked_at.is_(None))
            .values(revoked_at=utc_now())
        )

    record_audit_event(
        db,
        actor_user_id=admin_user.id,
        entity_type="user",
        entity_id=target_user.id,
        action="ACCOUNT_STATUS_UPDATED",
        old_values={"account_status": old_status.value},
        new_values={"account_status": new_status.value, "reason": reason},
        context=context,
    )
    db.commit()
    db.refresh(target_user)
    return target_user
