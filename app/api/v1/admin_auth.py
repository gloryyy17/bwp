"""Admin Web MFA authentication and re-authentication endpoints."""

from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.api.v1.admin_deps import create_reauth_token
from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.core.security import (
    constant_time_equals,
    create_access_token,
    generate_numeric_otp,
    hash_token,
    verify_password,
)
from app.models.access import OTPPurpose, OTPVerification, Role, UserRole
from app.models.audit import AuditEvent
from app.models.user import AccountStatus, User
from app.schemas.admin import (
    AdminLoginChallengeResponse,
    AdminLoginRequest,
    AdminMfaVerifyRequest,
    AdminMfaVerifyResponse,
    AdminReauthRequest,
    AdminReauthResponse,
)

router = APIRouter(prefix="/auth", tags=["Admin Auth"])

ADMIN_ALLOWED_ROLES = {"SUPER_ADMIN", "ADMIN", "KYC_REVIEWER", "CONTENT_ADMIN", "FINANCE_ADMIN"}


def _get_user_roles(db: Session, user_id) -> list[str]:
    roles = list(
        db.scalars(
            select(Role.name)
            .join(UserRole, UserRole.role_id == Role.id)
            .where(UserRole.user_id == user_id)
        ).all()
    )
    return sorted(roles)


@router.post("/admin/login", response_model=AdminLoginChallengeResponse)
def admin_web_login(
    payload: AdminLoginRequest,
    request: Request,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> AdminLoginChallengeResponse:
    """Step 1 of Admin Web login: verify credentials & admin role, then issue MFA OTP."""
    email = payload.email.strip().lower()
    user = db.scalar(select(User).where(User.email == email))
    if (
        user is None
        or not user.password_hash
        or not verify_password(payload.password, user.password_hash)
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid admin email or password.",
        )
    if user.account_status != AccountStatus.ACTIVE:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin account is suspended.",
        )

    roles = _get_user_roles(db, user.id)
    if not (set(roles) & ADMIN_ALLOWED_ROLES):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This account does not have Admin Dashboard access permissions.",
        )

    otp_code = generate_numeric_otp(6)
    ttl_seconds = 300
    challenge = OTPVerification(
        user_id=user.id,
        destination=user.email,
        otp_hash=hash_token(otp_code),
        purpose=OTPPurpose.LOGIN_MFA,
        expires_at=datetime.now(UTC) + timedelta(seconds=ttl_seconds),
    )
    db.add(challenge)
    db.flush()
    db.add(
        AuditEvent(
            actor_user_id=user.id,
            entity_type="admin_mfa",
            entity_id=str(challenge.id),
            action="ADMIN_MFA_CHALLENGE_CREATED",
            old_values=None,
            new_values={"roles": roles},
            ip_address=request.client.host if request.client else None,
            user_agent=request.headers.get("User-Agent"),
        )
    )
    db.commit()
    db.refresh(challenge)

    return AdminLoginChallengeResponse(
        challenge_id=challenge.id,
        mfa_required=True,
        expires_in_seconds=ttl_seconds,
        mock_otp_preview=otp_code if settings.MOCK_MODE else None,
    )


@router.post("/mfa/verify", response_model=AdminMfaVerifyResponse)
def verify_admin_mfa(
    payload: AdminMfaVerifyRequest,
    request: Request,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> AdminMfaVerifyResponse:
    """Step 2 of Admin Web login: verify OTP challenge and issue scoped admin JWT."""
    challenge = db.get(OTPVerification, payload.challenge_id)
    if challenge is None or challenge.purpose != OTPPurpose.LOGIN_MFA:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid MFA challenge.",
        )
    if challenge.verified_at is not None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="MFA challenge has already been used.",
        )

    now = datetime.now(UTC)
    expires_at = challenge.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=UTC)
    if expires_at < now:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="MFA challenge has expired. Please sign in again.",
        )

    if not constant_time_equals(hash_token(payload.otp.strip()), challenge.otp_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid MFA OTP code.",
        )

    user = db.get(User, challenge.user_id) if challenge.user_id else None
    if user is None or user.account_status != AccountStatus.ACTIVE:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin account unavailable.",
        )

    roles = _get_user_roles(db, user.id)
    if not (set(roles) & ADMIN_ALLOWED_ROLES):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin role required.",
        )

    challenge.verified_at = now
    token = create_access_token(user_id=user.id, roles=roles, settings=settings)

    db.add(
        AuditEvent(
            actor_user_id=user.id,
            entity_type="admin_session",
            entity_id=str(user.id),
            action="ADMIN_MFA_VERIFIED",
            old_values=None,
            new_values={"roles": roles},
            ip_address=request.client.host if request.client else None,
            user_agent=request.headers.get("User-Agent"),
        )
    )
    db.commit()

    return AdminMfaVerifyResponse(
        accessToken=token,
        access_token=token,
        userId=user.id,
        user_id=user.id,
        email=user.email,
        fullName=user.full_name,
        full_name=user.full_name,
        roles=roles,
    )


@router.post("/admin/reauth", response_model=AdminReauthResponse)
def admin_reauth(
    payload: AdminReauthRequest,
    admin_user: User = Depends(require_roles(*ADMIN_ALLOWED_ROLES)),
    settings: Settings = Depends(get_settings),
) -> AdminReauthResponse:
    """Issue a short-lived X-Admin-Reauth-Token after confirming admin password."""
    if not admin_user.password_hash or not verify_password(
        payload.password, admin_user.password_hash
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Password verification failed.",
        )
    token, ttl = create_reauth_token(admin_user.id, settings)
    return AdminReauthResponse(reauth_token=token, expires_in_seconds=ttl)
