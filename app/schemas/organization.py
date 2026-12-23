"""Pydantic v2 schemas for registered organizations and their documents."""

from __future__ import annotations

import uuid
from datetime import datetime
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator

from app.core.security import MAX_BCRYPT_PASSWORD_BYTES
from app.models.organization import OrganizationDocumentKind, OrganizationStatus


def _clean_required(value: str, label: str, min_len: int) -> str:
    stripped = value.strip()
    if len(stripped) < min_len:
        raise ValueError(f"{label} must be at least {min_len} characters.")
    return stripped


def _clean_optional_pan(value: str | None) -> str | None:
    if value is None:
        return None
    if isinstance(value, str):
        stripped = value.strip().upper()
        return stripped or None
    return value


def _clean_optional_text(value: str | None) -> str | None:
    if value is None:
        return None
    if isinstance(value, str):
        stripped = value.strip()
        return stripped or None
    return value


class OrganizationCreateRequest(BaseModel):
    """Payload to register a new welfare/partner organization in the Admin Dashboard."""

    organization_name: str = Field(min_length=2, max_length=255)
    email: EmailStr
    phone: str = Field(min_length=7, max_length=32)
    concerned_person: str = Field(min_length=2, max_length=255)
    address: str = Field(min_length=5, max_length=2000)
    city: str | None = Field(default=None, max_length=100)
    state: str | None = Field(default=None, max_length=100)
    country: str = Field(default="India", min_length=2, max_length=100)
    pan_number: str | None = Field(default=None, min_length=5, max_length=32)

    @field_validator("organization_name")
    @classmethod
    def validate_org_name(cls, value: str) -> str:
        return _clean_required(value, "organization_name", 2)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: EmailStr) -> str:
        return str(value).strip().lower()

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, value: str) -> str:
        return _clean_required(value, "phone", 7)

    @field_validator("concerned_person")
    @classmethod
    def validate_concerned_person(cls, value: str) -> str:
        return _clean_required(value, "concerned_person", 2)

    @field_validator("address")
    @classmethod
    def validate_address(cls, value: str) -> str:
        return _clean_required(value, "address", 5)

    @field_validator("city", "state", mode="before")
    @classmethod
    def normalize_optional_location(cls, value: str | None) -> str | None:
        return _clean_optional_text(value)

    @field_validator("country")
    @classmethod
    def validate_country(cls, value: str) -> str:
        return _clean_required(value, "country", 2)

    @field_validator("pan_number", mode="before")
    @classmethod
    def normalize_pan_number(cls, value: str | None) -> str | None:
        return _clean_optional_pan(value)


class OrganizationRegisterRequest(OrganizationCreateRequest):
    """Payload for APK organization onboarding with owner account credentials."""

    phone: str = Field(min_length=7, max_length=20)
    password: str = Field(min_length=8, max_length=72, repr=False)

    @field_validator("password")
    @classmethod
    def validate_password_bytes(cls, value: str) -> str:
        if len(value.encode("utf-8")) > MAX_BCRYPT_PASSWORD_BYTES:
            raise ValueError("Password exceeds 72 UTF-8 bytes limit.")
        return value


class OrganizationUpdateRequest(BaseModel):
    """Partial update payload for a registered organization."""

    organization_name: str | None = Field(default=None, min_length=2, max_length=255)
    email: EmailStr | None = None
    phone: str | None = Field(default=None, min_length=7, max_length=32)
    concerned_person: str | None = Field(default=None, min_length=2, max_length=255)
    address: str | None = Field(default=None, min_length=5, max_length=2000)
    city: str | None = Field(default=None, max_length=100)
    state: str | None = Field(default=None, max_length=100)
    country: str | None = Field(default=None, min_length=2, max_length=100)
    pan_number: str | None = Field(default=None, min_length=5, max_length=32)
    status: OrganizationStatus | None = None

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: EmailStr | None) -> str | None:
        return str(value).strip().lower() if value is not None else None

    @field_validator("city", "state", mode="before")
    @classmethod
    def normalize_optional_location(cls, value: str | None) -> str | None:
        return _clean_optional_text(value)

    @field_validator("pan_number", mode="before")
    @classmethod
    def normalize_pan_number(cls, value: str | None) -> str | None:
        return _clean_optional_pan(value)


class OrganizationReviewAction(StrEnum):
    """Supported admin verification actions for registered organizations."""

    APPROVE = "APPROVE"
    REJECT = "REJECT"
    SUSPEND = "SUSPEND"


class OrganizationReviewRequest(BaseModel):
    """Admin verification decision payload for a registered organization."""

    action: OrganizationReviewAction
    remarks: str | None = Field(default=None, max_length=2000)

    @model_validator(mode="after")
    def validate_remarks(self) -> OrganizationReviewRequest:
        cleaned = self.remarks.strip() if self.remarks is not None else ""
        if self.action in (OrganizationReviewAction.REJECT, OrganizationReviewAction.SUSPEND):
            if not cleaned:
                raise ValueError(
                    "remarks are required when rejecting or suspending an organization."
                )
        self.remarks = cleaned or None
        return self


class OrganizationDocumentRead(BaseModel):
    """Public-safe metadata for an organization attachment (certificate, logo, PAN card)."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    organization_id: uuid.UUID
    document_kind: OrganizationDocumentKind
    content_type: str
    size_bytes: int
    original_filename: str | None
    created_at: datetime
    updated_at: datetime


class OrganizationRead(BaseModel):
    """Serialized registered organization and attached document metadata."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    owner_user_id: uuid.UUID | None
    organization_name: str
    email: str
    phone: str
    concerned_person: str
    address: str
    city: str | None
    state: str | None
    country: str
    pan_number: str | None
    status: OrganizationStatus
    review_remarks: str | None = None
    reviewed_by: uuid.UUID | None = None
    reviewed_by_name: str | None = None
    reviewed_at: datetime | None = None
    created_by_user_id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    documents: list[OrganizationDocumentRead] = Field(default_factory=list)


class OrganizationListRead(BaseModel):
    """Paginated response for registered organizations in the Admin Dashboard."""

    items: list[OrganizationRead]
    total: int


class PublicOrganizationRead(BaseModel):
    """Non-PII public summary of an approved/active welfare organization for mobile discovery."""

    id: uuid.UUID
    organization_name: str
    city: str | None = None
    state: str | None = None
    country: str
    status: OrganizationStatus
    has_logo: bool = False
    created_at: datetime


class PublicOrganizationListRead(BaseModel):
    """List of publicly visible approved organizations."""

    items: list[PublicOrganizationRead]
    total: int
