"""Authentication, JWT rotation, OTP, and RBAC API endpoints."""

import uuid

from fastapi import APIRouter, Depends, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_request_context, get_user_roles, require_roles
from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.core.security import decode_access_token
from app.models.user import User
from app.schemas.auth import (
    AssignRoleRequest,
    GoogleAuthRequest,
    LoginRequest,
    MessageResponse,
    OTPRequestPayload,
    OTPRequestResponse,
    OTPVerifyPayload,
    OTPVerifyResponse,
    RefreshTokenRequest,
    RegisterRequest,
    TokenPairResponse,
    UpdateAccountStatusRequest,
    UserRead,
)
from app.services.audit import RequestContext
from app.services.auth import (
    assign_role_to_user,
    create_otp_challenge,
    login_or_register_google_user,
    login_user,
    logout_user,
    register_user,
    rotate_refresh_token,
    update_user_account_status,
    verify_otp_challenge,
)

router = APIRouter(prefix="/auth", tags=["Auth & RBAC"])
_optional_bearer = HTTPBearer(auto_error=False)


def _get_optional_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_optional_bearer),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> User | None:
    if credentials is None or not credentials.credentials:
        return None
    try:
        payload = decode_access_token(credentials.credentials, settings)
        return db.get(User, uuid.UUID(str(payload["sub"])))
    except (JWTError, ValueError, KeyError):
        return None


def _to_user_read(user: User, roles: list[str]) -> UserRead:
    return UserRead(
        id=user.id,
        full_name=user.full_name,
        email=user.email,
        phone=user.phone,
        kyc_status=user.kyc_status,
        account_status=user.account_status,
        roles=roles,
        created_at=user.created_at,
        updated_at=user.updated_at,
    )


@router.post(
    "/register",
    response_model=UserRead,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new platform user",
)
def register(
    payload: RegisterRequest,
    db: Session = Depends(get_db),
    context: RequestContext = Depends(get_request_context),
) -> UserRead:
    """Create a user account with admin referral code, required mobile, and DONOR role."""
    user, roles = register_user(
        db,
        full_name=payload.full_name,
        email=payload.email,
        phone=payload.phone,
        password=payload.password,
        referral_code=payload.referral_code,
        context=context,
    )
    return _to_user_read(user, roles)


@router.post(
    "/google",
    response_model=TokenPairResponse,
    summary="Sign in or register via Google account (new accounts require admin referral)",
)
def google_sign_in(
    payload: GoogleAuthRequest,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    context: RequestContext = Depends(get_request_context),
) -> TokenPairResponse:
    """Authenticate Google user or register new donor with required mobile + admin referral."""
    access_token, refresh_token = login_or_register_google_user(
        db,
        id_token=payload.id_token,
        email=payload.email,
        full_name=payload.full_name,
        phone=payload.phone,
        referral_code=payload.referral_code,
        settings=settings,
        context=context,
    )
    return TokenPairResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in_seconds=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )


@router.post(
    "/login",
    response_model=TokenPairResponse,
    summary="Authenticate and issue access + refresh tokens",
)
def login(
    payload: LoginRequest,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    context: RequestContext = Depends(get_request_context),
) -> TokenPairResponse:
    """Verify email/password and return a JWT access token and rotating refresh token."""
    access_token, refresh_token = login_user(
        db,
        email=payload.email,
        password=payload.password,
        settings=settings,
        context=context,
    )
    return TokenPairResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in_seconds=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )


@router.post(
    "/refresh",
    response_model=TokenPairResponse,
    summary="Rotate refresh token and issue new access token",
)
def refresh_tokens(
    payload: RefreshTokenRequest,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    context: RequestContext = Depends(get_request_context),
) -> TokenPairResponse:
    """Rotate refresh token and revoke all sessions if token replay is detected."""
    access_token, new_refresh_token = rotate_refresh_token(
        db,
        raw_refresh_token=payload.refresh_token,
        settings=settings,
        context=context,
    )
    return TokenPairResponse(
        access_token=access_token,
        refresh_token=new_refresh_token,
        expires_in_seconds=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )


@router.post(
    "/logout",
    response_model=MessageResponse,
    summary="Revoke the active refresh token",
)
def logout(
    payload: RefreshTokenRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    context: RequestContext = Depends(get_request_context),
) -> MessageResponse:
    """Revoke the user's refresh token and audit the logout event."""
    logout_user(
        db,
        current_user=current_user,
        raw_refresh_token=payload.refresh_token,
        context=context,
    )
    return MessageResponse(message="Logged out successfully.")


@router.post(
    "/otp/request",
    response_model=OTPRequestResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Issue a hashed OTP verification challenge",
)
def request_otp(
    payload: OTPRequestPayload,
    optional_user: User | None = Depends(_get_optional_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    context: RequestContext = Depends(get_request_context),
) -> OTPRequestResponse:
    """Generate and persist a hashed 6-digit OTP challenge."""
    challenge, mock_preview = create_otp_challenge(
        db,
        user=optional_user,
        destination=payload.destination,
        purpose=payload.purpose,
        settings=settings,
        context=context,
    )
    return OTPRequestResponse(
        challenge_id=challenge.id,
        destination=challenge.destination,
        purpose=challenge.purpose,
        expires_at=challenge.expires_at,
        mock_otp_preview=mock_preview,
    )


@router.post(
    "/otp/verify",
    response_model=OTPVerifyResponse,
    summary="Verify a one-time password challenge",
)
def verify_otp(
    payload: OTPVerifyPayload,
    optional_user: User | None = Depends(_get_optional_user),
    db: Session = Depends(get_db),
    context: RequestContext = Depends(get_request_context),
) -> OTPVerifyResponse:
    """Validate an active OTP code in constant time and mark it verified."""
    challenge = verify_otp_challenge(
        db,
        destination=payload.destination,
        purpose=payload.purpose,
        otp_code=payload.otp_code,
        actor_user_id=optional_user.id if optional_user else None,
        context=context,
    )
    return OTPVerifyResponse(
        verified=True,
        challenge_id=challenge.id,
        purpose=challenge.purpose,
        verified_at=challenge.verified_at,
    )


@router.get("/me", response_model=UserRead, summary="Get authenticated user profile and roles")
def get_me(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UserRead:
    """Return the currently authenticated user and assigned RBAC roles."""
    roles = get_user_roles(db, current_user.id)
    return _to_user_read(current_user, roles)


@router.post(
    "/users/{user_id}/roles",
    response_model=UserRead,
    summary="Assign an RBAC role to a user (Admin only)",
)
def assign_role(
    user_id: uuid.UUID,
    payload: AssignRoleRequest,
    admin_user: User = Depends(require_roles("ADMIN", "SUPER_ADMIN")),
    db: Session = Depends(get_db),
    context: RequestContext = Depends(get_request_context),
) -> UserRead:
    """Assign a platform role to a user and record an audit event."""
    target_user, roles = assign_role_to_user(
        db,
        target_user_id=user_id,
        role_name=payload.role,
        admin_user=admin_user,
        context=context,
    )
    return _to_user_read(target_user, roles)


@router.patch(
    "/users/{user_id}/status",
    response_model=UserRead,
    summary="Activate or suspend a user account (Admin only)",
)
def update_account_status(
    user_id: uuid.UUID,
    payload: UpdateAccountStatusRequest,
    admin_user: User = Depends(require_roles("ADMIN", "SUPER_ADMIN")),
    db: Session = Depends(get_db),
    context: RequestContext = Depends(get_request_context),
) -> UserRead:
    """Update a user's operational account status and log an audit trail."""
    updated = update_user_account_status(
        db,
        target_user_id=user_id,
        new_status=payload.account_status,
        reason=payload.reason,
        admin_user=admin_user,
        context=context,
    )
    return _to_user_read(updated, get_user_roles(db, updated.id))
