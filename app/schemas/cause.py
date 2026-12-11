"""Pydantic schemas for M4 welfare causes, localized content (en/mr/hi), and impact examples."""

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.cause import (
    CauseStatus,
    ContentLocale,
    ImpactExampleStatus,
    UtilizationReportStatus,
)


class CauseTranslationPayload(BaseModel):
    """Localized cause content for en, mr, or hi."""

    model_config = ConfigDict(from_attributes=True)

    locale: ContentLocale
    title: str = Field(..., min_length=1, max_length=255)
    description: str = Field(..., min_length=1)
    category_label: str = Field(..., min_length=1, max_length=100)


class CauseCreateRequest(BaseModel):
    """Admin request to create a welfare cause with optional translations."""

    organization_user_id: uuid.UUID
    title: str = Field(..., min_length=1, max_length=255)
    description: str = Field(..., min_length=1)
    category: str = Field(..., min_length=1, max_length=100)
    min_allocation_paise: int = Field(default=100, gt=0)
    status: CauseStatus = CauseStatus.ACTIVE
    translations: list[CauseTranslationPayload] = Field(default_factory=list)


class CauseUpdateRequest(BaseModel):
    """Admin request to update cause metadata or status."""

    title: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = Field(default=None, min_length=1)
    category: str | None = Field(default=None, min_length=1, max_length=100)
    min_allocation_paise: int | None = Field(default=None, gt=0)
    status: CauseStatus | None = None
    remarks: str | None = Field(default=None, max_length=1000)


class CauseTranslationUpsertRequest(BaseModel):
    """Upsert localized content for a cause in en, mr, or hi."""

    title: str = Field(..., min_length=1, max_length=255)
    description: str = Field(..., min_length=1)
    category_label: str = Field(..., min_length=1, max_length=100)


class ImpactExampleCreateRequest(BaseModel):
    """Create a paise-denominated impact example (starts as PENDING unless approved)."""

    locale: ContentLocale = ContentLocale.EN
    title: str = Field(..., min_length=1, max_length=255)
    description: str = Field(..., min_length=1)
    amount_paise: int = Field(..., gt=0)


class ImpactExampleDecideRequest(BaseModel):
    """Admin decision to approve or reject an impact example."""

    status: ImpactExampleStatus


class ImpactExampleResponse(BaseModel):
    """Serialized impact example."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    cause_id: uuid.UUID
    locale: ContentLocale
    title: str
    description: str
    amount_paise: int
    status: ImpactExampleStatus
    reviewed_at: datetime | None
    created_at: datetime


class UtilizationReportCreateRequest(BaseModel):
    """Submit a cause fund utilization report (starts as SUBMITTED)."""

    report_title: str = Field(..., min_length=1, max_length=255)
    description: str = Field(..., min_length=1)
    amount_spent_paise: int = Field(..., gt=0)
    evidence_reference: str = Field(..., min_length=3, max_length=512)


class UtilizationReportDecideRequest(BaseModel):
    """Admin/Finance decision to verify or reject a utilization report."""

    status: UtilizationReportStatus


class UtilizationReportResponse(BaseModel):
    """Serialized utilization report (no donor PII)."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    cause_id: uuid.UUID
    report_title: str
    description: str
    amount_spent_paise: int
    evidence_reference: str
    status: UtilizationReportStatus
    submitted_at: datetime
    verified_at: datetime | None


class CauseResponse(BaseModel):
    """Localized cause item with aggregate financials and verified reports."""

    id: uuid.UUID
    organization_user_id: uuid.UUID
    locale: ContentLocale
    title: str
    description: str
    category: str
    status: CauseStatus
    min_allocation_paise: int
    total_collected_paise: int
    total_utilized_paise: int
    available_balance_paise: int
    available_locales: list[ContentLocale]
    approved_impact_examples: list[ImpactExampleResponse]
    verified_utilization_reports: list[UtilizationReportResponse]
    created_at: datetime
    updated_at: datetime


class CauseListResponse(BaseModel):
    """Paginated list of causes."""

    items: list[CauseResponse]
    total: int


class CauseAdminDetailResponse(CauseResponse):
    """Admin detail view including all translations, impact examples, and utilization reports."""

    translations: list[CauseTranslationPayload]
    all_impact_examples: list[ImpactExampleResponse]
    all_utilization_reports: list[UtilizationReportResponse]
