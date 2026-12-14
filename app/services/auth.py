"""Authentication, JWT rotation, OTP verification, and RBAC services."""

import json
import urllib.error
import urllib.parse
import urllib.request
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


def _validate_admin_referral_code(db: Session, code: str) -> ReferralCode:
    normalized = code.strip().upper()
    referral_code = db.scalar(select(ReferralCode).where(ReferralCode.code == normalized))
    if referral_code is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Admin referral code not found.",
        )
    if not referral_code.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Referral code is inactive.",
        )
    issuer_roles = set(get_user_roles(db, referral_code.user_id))
    if not (issuer_roles & {RoleName.ADMIN.value, RoleName.SUPER_ADMIN.value}):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Registration requires an active referral code issued by a BWP Admin.",
        )
    return referral_code


def register_user(
    db: Session,
    *,
    full_name: str,
    email: str,
    phone: str,
    password: str,
    referral_code: str,
    context: RequestContext,
) -> tuple[User, list[str]]:
    """Create a new active user with admin referral code, required phone, and DONOR role."""
    existing_email = db.scalar(select(User.id).where(User.email == email))
    if existing_email is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )
    existing_phone = db.scalar(select(User.id).where(User.phone == phone))
    if existing_phone is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this phone number already exists.",
        )

    admin_code = _validate_admin_referral_code(db, referral_code)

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
    db.add(ReferralRedemption(referral_code_id=admin_code.id, referred_user_id=user.id))

    record_audit_event(
        db,
        actor_user_id=user.id,
        entity_type="user",
        entity_id=user.id,
        action="USER_REGISTERED",
        new_values={
            "email": user.email,
            "roles": [RoleName.DONOR.value],
            "referral_code": admin_code.code,
        },
        context=context,
    )
    db.commit()
    db.refresh(user)
    return user, [RoleName.DONOR.value]


def _verify_google_identity(
    *,
    id_token: str | None,
    email: str | None,
    full_name: str | None,
    settings: Settings,
) -> tuple[str, str]:
    """Verify Google ID token via Google tokeninfo (or dev-mode Google account payload)."""
    if id_token:
        query = urllib.parse.urlencode({"id_token": id_token})
        url = f"https://oauth2.googleapis.com/tokeninfo?{query}"
        try:
            with urllib.request.urlopen(url, timeout=8) as resp:  # noqa: S310
                data = json.loads(resp.read().decode("utf-8"))
        except (urllib.error.URLError, ValueError) as exc:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Failed to verify Google ID token.",
            ) from exc

        if settings.GOOGLE_CLIENT_ID and data.get("aud") != settings.GOOGLE_CLIENT_ID:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Google token audience mismatch.",
            )
        if data.get("email_verified") not in ("true", True):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Google account email is not verified.",
            )
        verified_email = str(data.get("email", "")).strip().lower()
        verified_name = str(data.get("name") or full_name or verified_email.split("@")[0]).strip()
        if not verified_email:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Google token did not return an email address.",
            )
        return verified_email, verified_name

    if settings.ENVIRONMENT == "production":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Google ID token is required in production.",
        )

    if not email:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Google email or id_token is required.",
        )
    resolved_name = (full_name or email.split("@")[0]).strip()
    return email.strip().lower(), resolved_name


def login_or_register_google_user(
    db: Session,
    *,
    id_token: str | None,
    email: str | None,
    full_name: str | None,
    phone: str | None,
    referral_code: str | None,
    settings: Settings,
    context: RequestContext,
) -> tuple[str, str]:
    """Authenticate an existing Google user or register a new one with mobile + admin referral."""
    verified_email, verified_name = _verify_google_identity(
        id_token=id_token,
        email=email,
        full_name=full_name,
        settings=settings,
    )

    user = db.scalar(select(User).where(User.email == verified_email))
    if user is None:
        if not phone or not referral_code:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    "REFERRAL_AND_PHONE_REQUIRED: New Google accounts require a mobile "
                    "number and an admin-issued referral code."
                ),
            )
        existing_phone = db.scalar(select(User.id).where(User.phone == phone))
        if existing_phone is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An account with this phone number already exists.",
            )
        admin_code = _validate_admin_referral_code(db, referral_code)
        user = User(
            full_name=verified_name,
            email=verified_email,
            phone=phone,
            password_hash=hash_password(generate_opaque_token(32)),
        )
        db.add(user)
        db.flush()
        donor_role = _get_or_create_role(db, RoleName.DONOR)
        db.add(UserRole(user_id=user.id, role_id=donor_role.id))
        db.add(ReferralRedemption(referral_code_id=admin_code.id, referred_user_id=user.id))
        record_audit_event(
            db,
            actor_user_id=user.id,
            entity_type="user",
            entity_id=user.id,
            action="USER_GOOGLE_REGISTERED",
            new_values={"email": user.email, "referral_code": admin_code.code},
            context=context,
        )
    elif user.account_status != AccountStatus.ACTIVE:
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
        action="USER_GOOGLE_LOGGED_IN",
        context=context,
    )
    db.commit()
    return access_token, raw_refresh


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
    if user.account_status != AccountStatus.ACTIVE:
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
