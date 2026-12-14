"""Pydantic v2 schemas for authentication, tokens, OTP, Google Sign-In, and RBAC."""

import re
import uuid
from datetime import datetime
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.core.security import MAX_BCRYPT_PASSWORD_BYTES
from app.models.access import OTPPurpose
from app.models.user import AccountStatus, KYCStatus

_COMMON_WEAK_PASSWORDS = {
    "password",
    "password123",
    "12345678",
    "123456789",
    "1234567890",
    "qwerty123",
    "admin123",
    "bwp12345",
    "welcome123",
    "letmein123",
}


def validate_strong_password(value: str) -> str:
    """Reject simple or weak passwords and enforce complexity rules."""
    if len(value.encode("utf-8")) > MAX_BCRYPT_PASSWORD_BYTES:
        raise ValueError("Password exceeds 72 UTF-8 bytes limit.")
    lowered = value.strip().lower()
    if lowered in _COMMON_WEAK_PASSWORDS:
        raise ValueError("Password is too common. Choose a stronger password.")
    if len(value) < 8:
        raise ValueError("Password must be at least 8 characters long.")
    if not re.search(r"[A-Z]", value):
        raise ValueError("Password must include at least one uppercase letter.")
    if not re.search(r"[a-z]", value):
        raise ValueError("Password must include at least one lowercase letter.")
    if not re.search(r"\d", value):
        raise ValueError("Password must include at least one number.")
    if not re.search(r"[!@#$%^&*()_+\-=\[\]{};':\"\\|,.<>/?~`]", value):
        raise ValueError("Password must include at least one special character.")
    return value


def validate_required_phone(value: str) -> str:
    """Validate mandatory mobile number containing at least 10 digits."""
    stripped = value.strip()
    digits = re.sub(r"\D", "", stripped)
    if len(digits) < 10 or len(digits) > 15:
        raise ValueError("Enter a valid mobile number (10 to 15 digits).")
    return stripped


class RoleName(StrEnum):
    """Canonical platform RBAC roles."""

    DONOR = "DONOR"
    ORGANIZATION = "ORGANIZATION"
    KYC_REVIEWER = "KYC_REVIEWER"
    ADMIN = "ADMIN"
    SUPER_ADMIN = "SUPER_ADMIN"


class RegisterRequest(BaseModel):
    """User registration request payload requiring mobile number and admin referral code."""

    full_name: str = Field(min_length=2, max_length=255)
    email: EmailStr
    phone: str = Field(min_length=10, max_length=20)
    password: str = Field(min_length=8, max_length=72)
    referral_code: str = Field(min_length=4, max_length=32)

    @field_validator("full_name")
    @classmethod
    def strip_full_name(cls, value: str) -> str:
        stripped = value.strip()
        if len(stripped) < 2:
            raise ValueError("full_name must contain at least 2 characters")
        return stripped

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: EmailStr) -> str:
        return str(value).strip().lower()

    @field_validator("phone")
    @classmethod
    def normalize_phone(cls, value: str) -> str:
        return validate_required_phone(value)

    @field_validator("password")
    @classmethod
    def validate_password_strength(cls, value: str) -> str:
        return validate_strong_password(value)

    @field_validator("referral_code")
    @classmethod
    def normalize_referral_code(cls, value: str) -> str:
        normalized = value.strip().upper()
        if len(normalized) < 4:
            raise ValueError("A valid admin referral code is required.")
        return normalized


class GoogleAuthRequest(BaseModel):
    """Google Sign-In payload for existing users or referral-gated new users."""

    id_token: str | None = Field(default=None, min_length=10, max_length=4096)
    email: EmailStr | None = None
    full_name: str | None = Field(default=None, min_length=2, max_length=255)
    phone: str | None = Field(default=None, min_length=10, max_length=20)
    referral_code: str | None = Field(default=None, min_length=4, max_length=32)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: EmailStr | None) -> str | None:
        return str(value).strip().lower() if value is not None else None

    @field_validator("phone")
    @classmethod
    def normalize_phone(cls, value: str | None) -> str | None:
        if value is None or not value.strip():
            return None
        return validate_required_phone(value)

    @field_validator("referral_code")
    @classmethod
    def normalize_referral_code(cls, value: str | None) -> str | None:
        if value is None or not value.strip():
            return None
        return value.strip().upper()


class LoginRequest(BaseModel):
    """Email + password login request."""

    email: EmailStr
    password: str = Field(min_length=1, max_length=72)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: EmailStr) -> str:
        return str(value).strip().lower()


class RefreshTokenRequest(BaseModel):
    """Refresh token rotation or logout payload."""

    refresh_token: str = Field(min_length=16, max_length=512)


class TokenPairResponse(BaseModel):
    """Access and refresh token bundle returned on login or refresh."""

    access_token: str
    refresh_token: str
    token_type: str = "bearer"  # noqa: S105
    expires_in_seconds: int


class UserRead(BaseModel):
    """Public-safe representation of an authenticated user."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    full_name: str
    email: str
    phone: str | None
    kyc_status: KYCStatus
    account_status: AccountStatus
    roles: list[str] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime


class OTPRequestPayload(BaseModel):
    """Request generation of a hashed OTP challenge."""

    destination: str = Field(min_length=3, max_length=320)
    purpose: OTPPurpose

    @field_validator("destination")
    @classmethod
    def strip_destination(cls, value: str) -> str:
        return value.strip().lower()


class OTPRequestResponse(BaseModel):
    """Confirmation of OTP generation without exposing raw OTP in production."""

    challenge_id: uuid.UUID
    destination: str
    purpose: OTPPurpose
    expires_at: datetime
    mock_otp_preview: str | None = None


class OTPVerifyPayload(BaseModel):
    """Payload to verify a previously issued OTP."""

    destination: str = Field(min_length=3, max_length=320)
    purpose: OTPPurpose
    otp_code: str = Field(min_length=6, max_length=6, pattern=r"^\d{6}$")

    @field_validator("destination")
    @classmethod
    def strip_destination(cls, value: str) -> str:
        return value.strip().lower()


class OTPVerifyResponse(BaseModel):
    """Result of successful OTP verification."""

    verified: bool
    challenge_id: uuid.UUID
    purpose: OTPPurpose
    verified_at: datetime


class AssignRoleRequest(BaseModel):
    """Admin payload to assign a role to a user."""

    role: RoleName


class UpdateAccountStatusRequest(BaseModel):
    """Admin payload to activate or suspend a user account."""

    account_status: AccountStatus
    reason: str = Field(min_length=3, max_length=500)


class MessageResponse(BaseModel):
    """Generic confirmation message response."""

    message: str
