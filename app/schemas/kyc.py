"""Pydantic schemas for KYC submission, review, and configurable dynamic fields."""

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.kyc import KYCDocumentType, KYCReviewAction
from app.models.user import KYCStatus


class KYCFieldConfigItem(BaseModel):
    """Configurable KYC field definition."""

    model_config = ConfigDict(from_attributes=True)

    field_key: str = Field(..., min_length=1, max_length=64, pattern=r"^[a-z0-9_]+$")
    label: str = Field(..., min_length=1, max_length=128)
    field_type: str = Field(default="text", min_length=1, max_length=32)
    required: bool = True
    is_active: bool = True
    display_order: int = 0
    validation_regex: str | None = Field(default=None, max_length=256)


class KYCFieldConfigListResponse(BaseModel):
    """List of configured KYC fields."""

    fields: list[KYCFieldConfigItem]


class KYCFieldConfigUpdateRequest(BaseModel):
    """Admin request to replace configurable KYC fields."""

    fields: list[KYCFieldConfigItem] = Field(..., min_length=1)


class KYCSubmissionCreate(BaseModel):
    """Donor/user KYC submission payload using a private document reference."""

    document_type: KYCDocumentType
    document_reference: str = Field(..., min_length=3, max_length=512)
    submitted_data: dict[str, Any] = Field(default_factory=dict)

    @field_validator("document_reference")
    @classmethod
    def validate_private_object_key(cls, value: str) -> str:
        trimmed = value.strip()
        if not trimmed or trimmed.startswith(("http://", "https://")):
            raise ValueError("document_reference must be a private bucket object key, not a URL.")
        if ".." in trimmed:
            raise ValueError("document_reference must not contain path traversal segments.")
        return trimmed


class KYCSubmissionRead(BaseModel):
    """Serialized KYC submission record."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    user_id: uuid.UUID
    document_type: KYCDocumentType
    document_reference: str
    submitted_data: dict[str, Any] = Field(default_factory=dict)
    status: KYCStatus
    submitted_at: datetime
    reviewed_at: datetime | None


class KYCReviewEventRead(BaseModel):
    """Serialized immutable KYC review decision event."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    submission_id: uuid.UUID
    reviewer_user_id: uuid.UUID
    action: KYCReviewAction
    remarks: str | None
    created_at: datetime


class KYCStatusResponse(BaseModel):
    """Authenticated user's KYC status, history, and configurable fields."""

    kyc_status: KYCStatus
    submissions: list[KYCSubmissionRead]
    review_events: list[KYCReviewEventRead]
    is_approved: bool = False
    latest_submission: KYCSubmissionRead | None = None
    latest_remarks: str | None = None
    active_fields: list[KYCFieldConfigItem] = Field(default_factory=list)


class KYCReviewDecisionRequest(BaseModel):
    """Reviewer/Admin decision on a KYC submission."""

    action: KYCReviewAction
    remarks: str | None = Field(default=None, max_length=2000)


class KYCReviewDecisionResponse(BaseModel):
    """Result of reviewing a KYC submission."""

    submission: KYCSubmissionRead
    review_event: KYCReviewEventRead


class KYCQueueItem(BaseModel):
    """Admin-web KYC queue summary item."""

    submission_id: uuid.UUID
    user_id: uuid.UUID
    user_full_name: str
    user_email: str
    document_type: KYCDocumentType
    status: KYCStatus
    submitted_at: datetime


class KYCQueueResponse(BaseModel):
    """Paginated KYC review queue for Admin Web."""

    items: list[KYCQueueItem]
    total: int


class KYCSubmissionReviewResponse(BaseModel):
    """Detailed KYC submission view for reviewers with a 5-min presigned URL."""

    submission_id: uuid.UUID
    user_id: uuid.UUID
    user_full_name: str
    user_email: str
    user_kyc_status: KYCStatus
    document_type: KYCDocumentType
    document_presigned_url: str
    presigned_url_expires_in_seconds: int
    status: KYCStatus
    submitted_data: dict[str, Any]
    submitted_at: datetime
    reviewed_at: datetime | None
    review_history: list[KYCReviewEventRead]
