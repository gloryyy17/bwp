"""Pydantic v2 schemas for welfare causes, status history, and utilization reports."""

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.cause import CauseStatus, UtilizationReportStatus


class CauseCreateRequest(BaseModel):
    """Payload to create a welfare cause."""

    title: str = Field(min_length=3, max_length=255)
    description: str = Field(min_length=10, max_length=10000)
    category: str = Field(min_length=2, max_length=100)
    min_allocation_paise: int = Field(default=100, gt=0)

    @field_validator("title", "description", "category")
    @classmethod
    def strip_text(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("Field must not be blank")
        return stripped


class CauseUpdateRequest(BaseModel):
    """Partial update payload for a welfare cause."""

    title: str | None = Field(default=None, min_length=3, max_length=255)
    description: str | None = Field(default=None, min_length=10, max_length=10000)
    category: str | None = Field(default=None, min_length=2, max_length=100)
    min_allocation_paise: int | None = Field(default=None, gt=0)
    status: CauseStatus | None = None
    status_remarks: str | None = Field(default=None, max_length=1000)


class CauseRead(BaseModel):
    """Serialized welfare cause."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    organization_user_id: uuid.UUID
    title: str
    description: str
    category: str
    status: CauseStatus
    min_allocation_paise: int
    created_at: datetime
    updated_at: datetime


class CauseStatusHistoryRead(BaseModel):
    """Serialized cause status transition record."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    cause_id: uuid.UUID
    previous_status: CauseStatus | None
    new_status: CauseStatus
    changed_by: uuid.UUID
    remarks: str | None
    created_at: datetime


class UtilizationReportCreateRequest(BaseModel):
    """Payload to submit a fund utilization report for a cause."""

    report_title: str = Field(min_length=3, max_length=255)
    description: str = Field(min_length=10, max_length=10000)
    amount_spent_paise: int = Field(gt=0)
    evidence_reference: str = Field(min_length=4, max_length=512)


class UtilizationReportVerifyRequest(BaseModel):
    """Reviewer decision on a fund utilization report."""

    status: Literal[UtilizationReportStatus.VERIFIED, UtilizationReportStatus.REJECTED]


class UtilizationReportRead(BaseModel):
    """Serialized fund utilization report."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    cause_id: uuid.UUID
    report_title: str
    description: str
    amount_spent_paise: int
    evidence_reference: str
    submitted_at: datetime
    verified_at: datetime | None
    status: UtilizationReportStatus


class CauseDetailResponse(BaseModel):
    """Detailed cause payload including status history and utilization reports."""

    cause: CauseRead
    status_history: list[CauseStatusHistoryRead]
    utilization_reports: list[UtilizationReportRead]
