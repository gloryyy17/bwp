"""Pydantic v2 schemas for KYC document submission and reviewer workflow."""

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.models.kyc import KYCDocumentType, KYCReviewAction
from app.models.user import KYCStatus


class KYCSubmissionCreate(BaseModel):
    """Payload for submitting a KYC document storage reference."""

    document_type: KYCDocumentType
    document_reference: str = Field(min_length=4, max_length=512)

    @field_validator("document_reference")
    @classmethod
    def validate_reference(cls, value: str) -> str:
        stripped = value.strip()
        if len(stripped) < 4:
            raise ValueError("document_reference must not be blank")
        return stripped


class KYCReviewEventRead(BaseModel):
    """Serialized KYC review decision event."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    submission_id: uuid.UUID
    reviewer_user_id: uuid.UUID
    action: KYCReviewAction
    remarks: str | None
    created_at: datetime


class KYCSubmissionRead(BaseModel):
    """Serialized KYC submission record."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    user_id: uuid.UUID
    document_type: KYCDocumentType
    document_reference: str
    status: KYCStatus
    submitted_at: datetime
    reviewed_at: datetime | None


class KYCQueueItemRead(BaseModel):
    """KYC queue item enriched with the applicant's contact information."""

    submission_id: uuid.UUID
    user_id: uuid.UUID
    user_full_name: str
    user_email: str
    document_type: KYCDocumentType
    status: KYCStatus
    submitted_at: datetime


class KYCSubmissionReviewRead(KYCQueueItemRead):
    """KYC review details available to authorized reviewers."""

    user_kyc_status: KYCStatus
    document_reference: str
    reviewed_at: datetime | None
    review_history: list["KYCReviewEventRead"]


class KYCStatusResponse(BaseModel):
    """Current user's KYC status, latest submission, and review trail."""

    kyc_status: KYCStatus
    submissions: list[KYCSubmissionRead]
    review_events: list[KYCReviewEventRead]


class KYCReviewDecisionRequest(BaseModel):
    """Reviewer decision payload for a KYC submission."""

    action: KYCReviewAction
    remarks: str | None = Field(default=None, max_length=2000)

    @model_validator(mode="after")
    def validate_remarks_for_negative_actions(self) -> "KYCReviewDecisionRequest":
        if self.action in (KYCReviewAction.REJECT, KYCReviewAction.REQUEST_CORRECTION):
            if not self.remarks or not self.remarks.strip():
                raise ValueError("remarks are required when rejecting or requesting KYC correction")
        if self.remarks is not None:
            self.remarks = self.remarks.strip() or None
        return self


class KYCReviewDecisionResponse(BaseModel):
    """Updated KYC submission and recorded review event."""

    submission: KYCSubmissionRead
    review_event: KYCReviewEventRead
