"""Pydantic v2 schemas for registered organizations and their documents."""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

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


class OrganizationCreateRequest(BaseModel):
    """Payload to register a new welfare/partner organization in the Admin Dashboard."""

    organization_name: str = Field(min_length=2, max_length=255)
    email: EmailStr
    phone: str = Field(min_length=7, max_length=32)
    concerned_person: str = Field(min_length=2, max_length=255)
    address: str = Field(min_length=5, max_length=2000)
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

    @field_validator("country")
    @classmethod
    def validate_country(cls, value: str) -> str:
        return _clean_required(value, "country", 2)

    @field_validator("pan_number", mode="before")
    @classmethod
    def normalize_pan_number(cls, value: str | None) -> str | None:
        return _clean_optional_pan(value)


class OrganizationUpdateRequest(BaseModel):
    """Partial update payload for a registered organization."""

    organization_name: str | None = Field(default=None, min_length=2, max_length=255)
    email: EmailStr | None = None
    phone: str | None = Field(default=None, min_length=7, max_length=32)
    concerned_person: str | None = Field(default=None, min_length=2, max_length=255)
    address: str | None = Field(default=None, min_length=5, max_length=2000)
    country: str | None = Field(default=None, min_length=2, max_length=100)
    pan_number: str | None = Field(default=None, min_length=5, max_length=32)
    status: OrganizationStatus | None = None

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: EmailStr | None) -> str | None:
        return str(value).strip().lower() if value is not None else None

    @field_validator("pan_number", mode="before")
    @classmethod
    def normalize_pan_number(cls, value: str | None) -> str | None:
        return _clean_optional_pan(value)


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
    country: str
    pan_number: str | None
    status: OrganizationStatus
    created_by_user_id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    documents: list[OrganizationDocumentRead] = Field(default_factory=list)


class OrganizationListRead(BaseModel):
    """Paginated response for registered organizations in the Admin Dashboard."""

    items: list[OrganizationRead]
    total: int
