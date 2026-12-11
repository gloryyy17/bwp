"""Pydantic schemas for M3 KYC submission, review, and configurable fields."""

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
    """Admin request to replace or update configurable KYC fields."""

    fields: list[KYCFieldConfigItem] = Field(..., min_length=1)


class KYCSubmitRequest(BaseModel):
    """Donor/user KYC submission payload using a private bucket object key."""

    document_type: KYCDocumentType
    document_reference: str = Field(..., min_length=3, max_length=512)
    submitted_data: dict[str, Any] = Field(default_factory=dict)

    @field_validator("document_reference")
    @classmethod
    def validate_private_object_key(cls, value: str) -> str:
        """Reject public URLs; require a private bucket object key."""
        trimmed = value.strip()
        if not trimmed or trimmed.startswith(("http://", "https://")):
            raise ValueError("document_reference must be a private bucket object key, not a URL.")
        if ".." in trimmed:
            raise ValueError("document_reference must not contain path traversal segments.")
        return trimmed


class KYCReviewEventResponse(BaseModel):
    """Serialized KYC review event."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    submission_id: uuid.UUID
    reviewer_user_id: uuid.UUID
    action: KYCReviewAction
    remarks: str | None
    created_at: datetime


class KYCSubmissionSummary(BaseModel):
    """Summary of a user's KYC submission without exposing presigned URLs."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    user_id: uuid.UUID
    document_type: KYCDocumentType
    status: KYCStatus
    submitted_data: dict[str, Any]
    submitted_at: datetime
    reviewed_at: datetime | None


class KYCStatusResponse(BaseModel):
    """Authenticated user's KYC status and latest submission summary."""

    kyc_status: KYCStatus
    is_approved: bool
    latest_submission: KYCSubmissionSummary | None
    latest_remarks: str | None
    active_fields: list[KYCFieldConfigItem]


class KYCQueueItem(BaseModel):
    """Queue item for KYC reviewers and admins."""

    submission_id: uuid.UUID
    user_id: uuid.UUID
    user_full_name: str
    user_email: str
    document_type: KYCDocumentType
    status: KYCStatus
    submitted_at: datetime


class KYCQueueResponse(BaseModel):
    """Paginated KYC review queue."""

    items: list[KYCQueueItem]
    total: int


class KYCSubmissionReviewResponse(BaseModel):
    """Detailed KYC submission view for reviewers with a 5-min presigned document URL."""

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
    review_history: list[KYCReviewEventResponse]


class KYCDecideRequest(BaseModel):
    """Reviewer/Admin decision on a KYC submission."""

    action: KYCReviewAction
    remarks: str | None = Field(default=None, max_length=2000)


class KYCDecideResponse(BaseModel):
    """Result of a KYC review decision."""

    submission_id: uuid.UUID
    user_id: uuid.UUID
    status: KYCStatus
    action: KYCReviewAction
    remarks: str | None
    reviewed_at: datetime
