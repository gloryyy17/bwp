"""Central registry of all SQLAlchemy ORM models and domain enums for Alembic."""

from app.models.access import OTPPurpose, OTPVerification, RefreshToken, Role, UserRole
from app.models.audit import AuditEvent
from app.models.cause import (
    Cause,
    CauseStatus,
    CauseStatusHistory,
    CauseTranslation,
    ContentLocale,
    ImpactExample,
    ImpactExampleStatus,
    UtilizationReport,
    UtilizationReportStatus,
)
from app.models.donation import DonationAllocation, DonationIntent, DonationIntentStatus
from app.models.kyc import (
    KYCDocument,
    KYCDocumentType,
    KYCReviewAction,
    KYCReviewEvent,
    KYCSubmission,
)
from app.models.ledger import LedgerEntry, LedgerEntryType
from app.models.organization import (
    Organization,
    OrganizationDocument,
    OrganizationDocumentKind,
    OrganizationStatus,
)
from app.models.payment import (
    MandateFrequency,
    MandateStatus,
    PaymentAttempt,
    PaymentAttemptStatus,
    PaymentProvider,
    ProviderSettlement,
    ReconciliationRecord,
    ReconciliationStatus,
    RecurringMandate,
    Refund,
    RefundStatus,
    SettlementStatus,
    VerifiedPayment,
)
from app.models.referral import ReferralCode, ReferralRedemption
from app.models.user import AccountStatus, KYCStatus, User

__all__ = [
    "AccountStatus",
    "AuditEvent",
    "Cause",
    "CauseStatus",
    "CauseStatusHistory",
    "CauseTranslation",
    "ContentLocale",
    "DonationAllocation",
    "DonationIntent",
    "DonationIntentStatus",
    "KYCDocumentType",
    "KYCReviewAction",
    "KYCReviewEvent",
    "KYCStatus",
    "KYCDocument",
    "KYCSubmission",
    "ImpactExample",
    "ImpactExampleStatus",
    "LedgerEntry",
    "LedgerEntryType",
    "MandateFrequency",
    "MandateStatus",
    "OTPPurpose",
    "OTPVerification",
    "Organization",
    "OrganizationDocument",
    "OrganizationDocumentKind",
    "OrganizationStatus",
    "PaymentAttempt",
    "PaymentAttemptStatus",
    "PaymentProvider",
    "ProviderSettlement",
    "ReconciliationRecord",
    "ReconciliationStatus",
    "RecurringMandate",
    "ReferralCode",
    "ReferralRedemption",
    "RefreshToken",
    "Refund",
    "RefundStatus",
    "Role",
    "SettlementStatus",
    "User",
    "UserRole",
    "UtilizationReport",
    "UtilizationReportStatus",
    "VerifiedPayment",
]
