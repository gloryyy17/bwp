"""Pydantic v2 schemas for welfare causes, content, status history, and reports."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.cause import (
    CauseStatus,
    ContentLocale,
    ImpactExampleStatus,
    UtilizationReportStatus,
)


class CauseCreateRequest(BaseModel):
    """Payload to create a welfare cause."""

    title: str = Field(min_length=3, max_length=255)
    description: str = Field(min_length=10, max_length=10000)
    category: str = Field(min_length=2, max_length=100)
    min_allocation_paise: int = Field(default=100, gt=0)
    goal_paise: int = Field(default=50000000, gt=0)
    image_url: str | None = Field(default=None, max_length=1024)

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
    goal_paise: int | None = Field(default=None, gt=0)
    image_url: str | None = Field(default=None, max_length=1024)
    status: CauseStatus | None = None
    status_remarks: str | None = Field(default=None, max_length=1000)


class CauseTranslationItem(BaseModel):
    """Localized display copy for a cause."""

    locale: ContentLocale
    title: str = Field(min_length=2, max_length=255)
    description: str = Field(min_length=5, max_length=4000)
    category_label: str = Field(min_length=2, max_length=100)

    @field_validator("title", "description", "category_label")
    @classmethod
    def strip_translation_text(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("Translation fields must not be blank.")
        return stripped


class CauseTranslationRead(CauseTranslationItem):
    """Serialized cause translation."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    cause_id: uuid.UUID
    updated_at: datetime


class CauseTranslationsUpdateRequest(BaseModel):
    """Translations submitted together for a cause."""

    translations: list[CauseTranslationItem] = Field(min_length=1)

    @field_validator("translations")
    @classmethod
    def require_unique_locales(
        cls,
        translations: list[CauseTranslationItem],
    ) -> list[CauseTranslationItem]:
        locales = [translation.locale for translation in translations]
        if len(locales) != len(set(locales)):
            raise ValueError("Each locale may appear only once.")
        return translations


class ImpactExampleCreateRequest(BaseModel):
    """Create a donation-impact example for a cause."""

    locale: ContentLocale = ContentLocale.EN
    title: str = Field(min_length=2, max_length=255)
    description: str = Field(min_length=5, max_length=2000)
    amount_paise: int = Field(gt=0)

    @field_validator("title", "description")
    @classmethod
    def strip_impact_text(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("Impact example text must not be blank.")
        return stripped


class ImpactExampleReviewRequest(BaseModel):
    """Approve or reject an impact example."""

    status: Literal[ImpactExampleStatus.APPROVED, ImpactExampleStatus.REJECTED]


class ImpactExampleRead(BaseModel):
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


class CauseRead(BaseModel):
    """Serialized welfare cause."""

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
    translations: list[CauseTranslationRead] = Field(default_factory=list)
    approved_impact_examples: list[ImpactExampleRead] = Field(default_factory=list)
    verified_utilization_reports: list[UtilizationReportRead] = Field(default_factory=list)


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


class TransparencyBreakdownRead(BaseModel):
    """Per-cause financial summary for public transparency reporting."""

    cause_id: uuid.UUID
    title: str
    category: str
    image_url: str | None = None
    goal_paise: int
    min_allocation_paise: int
    collected_paise: int
    utilized_paise: int
    remaining_paise: int


class TransparencySummaryRead(BaseModel):
    """Aggregated collected, utilized, and remaining funds across active causes."""

    total_collected_paise: int
    total_utilized_paise: int
    total_remaining_paise: int
    cause_breakdowns: list[TransparencyBreakdownRead]
    recent_verified_reports: list[UtilizationReportRead]


class CauseDetailResponse(BaseModel):
    """Detailed cause payload including status history and utilization reports."""

    cause: CauseRead
    status_history: list[CauseStatusHistoryRead]
    utilization_reports: list[UtilizationReportRead]
