"""Pydantic schemas for welfare causes, images, localization, impact examples, and reports."""

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.cause import (
    CauseStatus,
    ContentLocale,
    ImpactExampleStatus,
    UtilizationReportStatus,
)


class CauseTranslationItem(BaseModel):
    """Localized cause copy for a single language."""

    model_config = ConfigDict(from_attributes=True)

    locale: ContentLocale
    title: str = Field(..., min_length=2, max_length=255)
    description: str = Field(..., min_length=5, max_length=4000)
    category_label: str = Field(..., min_length=2, max_length=100)


class CauseTranslationResponse(CauseTranslationItem):
    """Serialized localized cause translation."""

    id: uuid.UUID
    cause_id: uuid.UUID
    updated_at: datetime


class CauseTranslationsUpdateRequest(BaseModel):
    """Admin request to upsert one or more cause translations."""

    translations: list[CauseTranslationItem] = Field(..., min_length=1)


class ImpactExampleCreateRequest(BaseModel):
    """Submission of a concrete cause impact example."""

    locale: ContentLocale = ContentLocale.EN
    title: str = Field(..., min_length=2, max_length=255)
    description: str = Field(..., min_length=5, max_length=2000)
    amount_paise: int = Field(..., gt=0)


class ImpactExampleReviewRequest(BaseModel):
    """Admin moderation action for an impact example."""

    status: ImpactExampleStatus


class ImpactExampleResponse(BaseModel):
    """Serialized cause impact example."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    cause_id: uuid.UUID
    locale: ContentLocale
    title: str
    description: str
    amount_paise: int
    status: ImpactExampleStatus
    reviewed_by_user_id: uuid.UUID | None
    reviewed_at: datetime | None
    created_at: datetime


class CauseCreateRequest(BaseModel):
    """Create a welfare cause."""

    title: str = Field(..., min_length=3, max_length=255)
    description: str = Field(..., min_length=10, max_length=4000)
    category: str = Field(..., min_length=2, max_length=100)
    min_allocation_paise: int = Field(default=100, gt=0)
    goal_paise: int = Field(default=50000000, gt=0)
    image_url: str | None = Field(default=None, max_length=1024)


class CauseUpdateRequest(BaseModel):
    """Update a welfare cause, image, target goal, or lifecycle status."""

    title: str | None = Field(default=None, min_length=3, max_length=255)
    description: str | None = Field(default=None, min_length=10, max_length=4000)
    category: str | None = Field(default=None, min_length=2, max_length=100)
    min_allocation_paise: int | None = Field(default=None, gt=0)
    goal_paise: int | None = Field(default=None, gt=0)
    image_url: str | None = Field(default=None, max_length=1024)
    status: CauseStatus | None = None
    status_remarks: str | None = Field(default=None, max_length=1000)


class CauseStatusHistoryRead(BaseModel):
    """Audit record of cause status changes."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    cause_id: uuid.UUID
    previous_status: CauseStatus | None
    new_status: CauseStatus
    changed_by: uuid.UUID
    remarks: str | None
    created_at: datetime


class UtilizationReportCreateRequest(BaseModel):
    """Submit proof of fund utilization for a cause."""

    report_title: str = Field(..., min_length=3, max_length=255)
    description: str = Field(..., min_length=5, max_length=4000)
    amount_spent_paise: int = Field(..., gt=0)
    evidence_reference: str = Field(..., min_length=3, max_length=512)


class UtilizationReportVerifyRequest(BaseModel):
    """Admin verification status for a utilization report."""

    status: UtilizationReportStatus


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


class CauseRead(BaseModel):
    """Serialized welfare cause with live fund metrics, image, goal, and translations."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    organization_user_id: uuid.UUID
    title: str
    description: str
    category: str
    image_url: str | None = None
    goal_paise: int = 50000000
    status: CauseStatus
    min_allocation_paise: int
    created_at: datetime
    updated_at: datetime
    locale: ContentLocale = ContentLocale.EN
    category_label: str = ""
    total_collected_paise: int = 0
    total_utilized_paise: int = 0
    available_balance_paise: int = 0
    translations: list[CauseTranslationResponse] = Field(default_factory=list)
    approved_impact_examples: list[ImpactExampleResponse] = Field(default_factory=list)
    verified_utilization_reports: list[UtilizationReportRead] = Field(default_factory=list)


class CauseDetailResponse(BaseModel):
    """Detailed welfare cause view with status history and utilization reports."""

    cause: CauseRead
    status_history: list[CauseStatusHistoryRead]
    utilization_reports: list[UtilizationReportRead]
