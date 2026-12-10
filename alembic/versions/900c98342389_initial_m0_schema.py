"""initial_m0_schema

Revision ID: 900c98342389
Revises:
Create Date: 2026-12-10 14:25:00.000000

"""

from collections.abc import Sequence

from alembic import context, op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "900c98342389"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

kyc_status_enum = postgresql.ENUM(
    "PENDING",
    "SUBMITTED",
    "APPROVED",
    "REJECTED",
    "CORRECTION_REQUIRED",
    name="kyc_status_enum",
    create_type=False,
)
account_status_enum = postgresql.ENUM(
    "ACTIVE",
    "SUSPENDED",
    name="account_status_enum",
    create_type=False,
)
otp_purpose_enum = postgresql.ENUM(
    "EMAIL_VERIFICATION",
    "PHONE_VERIFICATION",
    "PASSWORD_RESET",
    "LOGIN_MFA",
    "DONATION_CONFIRMATION",
    name="otp_purpose_enum",
    create_type=False,
)
kyc_document_type_enum = postgresql.ENUM(
    "PAN",
    "AADHAAR_MASKED",
    "PASSPORT",
    "VOTER_ID",
    "DRIVING_LICENSE",
    "TRUST_REGISTRATION",
    "OTHER",
    name="kyc_document_type_enum",
    create_type=False,
)
kyc_review_action_enum = postgresql.ENUM(
    "APPROVE",
    "REJECT",
    "REQUEST_CORRECTION",
    name="kyc_review_action_enum",
    create_type=False,
)
cause_status_enum = postgresql.ENUM(
    "ACTIVE",
    "PAUSED",
    "CLOSED",
    name="cause_status_enum",
    create_type=False,
)
utilization_report_status_enum = postgresql.ENUM(
    "SUBMITTED",
    "VERIFIED",
    "REJECTED",
    name="utilization_report_status_enum",
    create_type=False,
)
donation_intent_status_enum = postgresql.ENUM(
    "CREATED",
    "PENDING_PAYMENT",
    "PAID",
    "FAILED",
    "CANCELLED",
    "REFUNDED",
    name="donation_intent_status_enum",
    create_type=False,
)
payment_provider_enum = postgresql.ENUM(
    "RAZORPAY",
    "STRIPE",
    "CASHFREE",
    "PAYU",
    "MOCK",
    name="payment_provider_enum",
    create_type=False,
)
payment_attempt_status_enum = postgresql.ENUM(
    "INITIATED",
    "PENDING",
    "SUCCEEDED",
    "FAILED",
    "EXPIRED",
    "REFUNDED",
    name="payment_attempt_status_enum",
    create_type=False,
)
refund_status_enum = postgresql.ENUM(
    "REQUESTED",
    "PROCESSING",
    "SUCCEEDED",
    "FAILED",
    name="refund_status_enum",
    create_type=False,
)
settlement_status_enum = postgresql.ENUM(
    "PENDING",
    "SETTLED",
    "FAILED",
    name="settlement_status_enum",
    create_type=False,
)
reconciliation_status_enum = postgresql.ENUM(
    "MATCHED",
    "MISMATCHED",
    "RESOLVED",
    name="reconciliation_status_enum",
    create_type=False,
)
mandate_frequency_enum = postgresql.ENUM(
    "WEEKLY",
    "MONTHLY",
    "QUARTERLY",
    "YEARLY",
    name="mandate_frequency_enum",
    create_type=False,
)
mandate_status_enum = postgresql.ENUM(
    "CREATED",
    "ACTIVE",
    "PAUSED",
    "CANCELLED",
    "EXPIRED",
    name="mandate_status_enum",
    create_type=False,
)
ledger_entry_type_enum = postgresql.ENUM(
    "CREDIT",
    "REVERSAL",
    "ADJUSTMENT",
    name="ledger_entry_type_enum",
    create_type=False,
)

_ENUM_TYPES = (
    kyc_status_enum,
    account_status_enum,
    otp_purpose_enum,
    kyc_document_type_enum,
    kyc_review_action_enum,
    cause_status_enum,
    utilization_report_status_enum,
    donation_intent_status_enum,
    payment_provider_enum,
    payment_attempt_status_enum,
    refund_status_enum,
    settlement_status_enum,
    reconciliation_status_enum,
    mandate_frequency_enum,
    mandate_status_enum,
    ledger_entry_type_enum,
)


def upgrade() -> None:
    """Create all M0 tables, enums, constraints, indexes, and PostgreSQL triggers."""
    bind = op.get_bind()
    checkfirst = not context.is_offline_mode()
    for enum_type in _ENUM_TYPES:
        enum_type.create(bind, checkfirst=checkfirst)

    op.create_table(
        "provider_settlements",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("provider", payment_provider_enum, nullable=False),
        sa.Column("settlement_reference", sa.String(length=128), nullable=False),
        sa.Column("gross_amount_paise", sa.BigInteger(), nullable=False),
        sa.Column("fees_paise", sa.BigInteger(), nullable=False),
        sa.Column("net_amount_paise", sa.BigInteger(), nullable=False),
        sa.Column("settlement_date", sa.Date(), nullable=False),
        sa.Column("status", settlement_status_enum, server_default="PENDING", nullable=False),
        sa.CheckConstraint("fees_paise >= 0", name=op.f("ck_provider_settlements_non_negative_fees")),
        sa.CheckConstraint(
            "gross_amount_paise - fees_paise = net_amount_paise",
            name=op.f("ck_provider_settlements_net_equals_gross_minus_fees"),
        ),
        sa.CheckConstraint(
            "gross_amount_paise >= 0",
            name=op.f("ck_provider_settlements_non_negative_gross"),
        ),
        sa.CheckConstraint(
            "net_amount_paise >= 0",
            name=op.f("ck_provider_settlements_non_negative_net"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_provider_settlements")),
        sa.UniqueConstraint(
            "provider",
            "settlement_reference",
            name="uq_provider_settlements_provider_ref",
        ),
    )
    op.create_index(
        "ix_provider_settlements_settlement_date",
        "provider_settlements",
        ["settlement_date"],
        unique=False,
    )
    op.create_index(
        "ix_provider_settlements_status",
        "provider_settlements",
        ["status"],
        unique=False,
    )

    op.create_table(
        "roles",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(length=64), nullable=False),
        sa.Column("description", sa.String(length=500), nullable=True),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_roles")),
        sa.UniqueConstraint("name", name=op.f("uq_roles_name")),
    )

    op.create_table(
        "users",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("full_name", sa.String(length=255), nullable=False),
        sa.Column("email", sa.String(length=320), nullable=False),
        sa.Column("phone", sa.String(length=20), nullable=True),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("kyc_status", kyc_status_enum, server_default="PENDING", nullable=False),
        sa.Column("account_status", account_status_enum, server_default="ACTIVE", nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_users")),
        sa.UniqueConstraint("email", name=op.f("uq_users_email")),
        sa.UniqueConstraint("phone", name=op.f("uq_users_phone")),
    )
    op.create_index("ix_users_account_status", "users", ["account_status"], unique=False)
    op.create_index("ix_users_created_at", "users", ["created_at"], unique=False)
    op.create_index("ix_users_kyc_status", "users", ["kyc_status"], unique=False)

    op.create_table(
        "audit_events",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("actor_user_id", sa.Uuid(), nullable=True),
        sa.Column("entity_type", sa.String(length=100), nullable=False),
        sa.Column("entity_id", sa.String(length=128), nullable=False),
        sa.Column("action", sa.String(length=100), nullable=False),
        sa.Column(
            "old_values",
            sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), "postgresql"),
            nullable=True,
        ),
        sa.Column(
            "new_values",
            sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), "postgresql"),
            nullable=True,
        ),
        sa.Column("ip_address", sa.String(length=45), nullable=True),
        sa.Column("user_agent", sa.String(length=512), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["actor_user_id"],
            ["users.id"],
            name=op.f("fk_audit_events_actor_user_id_users"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_audit_events")),
    )
    op.create_index("ix_audit_events_action", "audit_events", ["action"], unique=False)
    op.create_index(
        "ix_audit_events_actor_user_id",
        "audit_events",
        ["actor_user_id"],
        unique=False,
    )
    op.create_index("ix_audit_events_created_at", "audit_events", ["created_at"], unique=False)
    op.create_index(
        "ix_audit_events_entity",
        "audit_events",
        ["entity_type", "entity_id"],
        unique=False,
    )

    op.create_table(
        "causes",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_user_id", sa.Uuid(), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("category", sa.String(length=100), nullable=False),
        sa.Column("status", cause_status_enum, server_default="ACTIVE", nullable=False),
        sa.Column(
            "min_allocation_paise",
            sa.BigInteger(),
            server_default="100",
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "min_allocation_paise > 0",
            name=op.f("ck_causes_positive_min_allocation"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_user_id"],
            ["users.id"],
            name=op.f("fk_causes_organization_user_id_users"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_causes")),
    )
    op.create_index("ix_causes_category", "causes", ["category"], unique=False)
    op.create_index("ix_causes_created_at", "causes", ["created_at"], unique=False)
    op.create_index(
        "ix_causes_organization_user_id",
        "causes",
        ["organization_user_id"],
        unique=False,
    )
    op.create_index("ix_causes_status", "causes", ["status"], unique=False)

    op.create_table(
        "donation_intents",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("idempotency_key", sa.String(length=128), nullable=False),
        sa.Column("amount_paise", sa.BigInteger(), nullable=False),
        sa.Column("currency", sa.String(length=3), server_default="INR", nullable=False),
        sa.Column("status", donation_intent_status_enum, server_default="CREATED", nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint("amount_paise > 0", name=op.f("ck_donation_intents_positive_amount")),
        sa.CheckConstraint(
            "char_length(currency) = 3",
            name=op.f("ck_donation_intents_iso_currency_length"),
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_donation_intents_user_id_users"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_donation_intents")),
        sa.UniqueConstraint("idempotency_key", name=op.f("uq_donation_intents_idempotency_key")),
    )
    op.create_index(
        "ix_donation_intents_created_at",
        "donation_intents",
        ["created_at"],
        unique=False,
    )
    op.create_index("ix_donation_intents_status", "donation_intents", ["status"], unique=False)
    op.create_index("ix_donation_intents_user_id", "donation_intents", ["user_id"], unique=False)

    op.create_table(
        "kyc_submissions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("document_type", kyc_document_type_enum, nullable=False),
        sa.Column("document_reference", sa.String(length=512), nullable=False),
        sa.Column("status", kyc_status_enum, server_default="SUBMITTED", nullable=False),
        sa.Column(
            "submitted_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "reviewed_at IS NULL OR reviewed_at >= submitted_at",
            name=op.f("ck_kyc_submissions_reviewed_after_submitted"),
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_kyc_submissions_user_id_users"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_kyc_submissions")),
    )
    op.create_index("ix_kyc_submissions_status", "kyc_submissions", ["status"], unique=False)
    op.create_index(
        "ix_kyc_submissions_submitted_at",
        "kyc_submissions",
        ["submitted_at"],
        unique=False,
    )
    op.create_index("ix_kyc_submissions_user_id", "kyc_submissions", ["user_id"], unique=False)

    op.create_table(
        "otp_verifications",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=True),
        sa.Column("destination", sa.String(length=320), nullable=False),
        sa.Column("otp_hash", sa.String(length=128), nullable=False),
        sa.Column("purpose", otp_purpose_enum, nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("verified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "expires_at > created_at",
            name=op.f("ck_otp_verifications_expires_after_created"),
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_otp_verifications_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_otp_verifications")),
    )
    op.create_index(
        "ix_otp_verifications_created_at",
        "otp_verifications",
        ["created_at"],
        unique=False,
    )
    op.create_index(
        "ix_otp_verifications_destination",
        "otp_verifications",
        ["destination"],
        unique=False,
    )
    op.create_index(
        "ix_otp_verifications_expires_at",
        "otp_verifications",
        ["expires_at"],
        unique=False,
    )
    op.create_index("ix_otp_verifications_user_id", "otp_verifications", ["user_id"], unique=False)

    op.create_table(
        "recurring_mandates",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("provider", payment_provider_enum, nullable=False),
        sa.Column("provider_mandate_id", sa.String(length=128), nullable=False),
        sa.Column("amount_paise", sa.BigInteger(), nullable=False),
        sa.Column("frequency", mandate_frequency_enum, nullable=False),
        sa.Column("status", mandate_status_enum, server_default="CREATED", nullable=False),
        sa.Column("next_charge_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint("amount_paise > 0", name=op.f("ck_recurring_mandates_positive_amount")),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_recurring_mandates_user_id_users"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_recurring_mandates")),
        sa.UniqueConstraint(
            "provider_mandate_id",
            name=op.f("uq_recurring_mandates_provider_mandate_id"),
        ),
    )
    op.create_index(
        "ix_recurring_mandates_created_at",
        "recurring_mandates",
        ["created_at"],
        unique=False,
    )
    op.create_index(
        "ix_recurring_mandates_next_charge_at",
        "recurring_mandates",
        ["next_charge_at"],
        unique=False,
    )
    op.create_index("ix_recurring_mandates_status", "recurring_mandates", ["status"], unique=False)
    op.create_index("ix_recurring_mandates_user_id", "recurring_mandates", ["user_id"], unique=False)

    op.create_table(
        "referral_codes",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("code", sa.String(length=32), nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default="true", nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_referral_codes_user_id_users"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_referral_codes")),
        sa.UniqueConstraint("code", name=op.f("uq_referral_codes_code")),
    )
    op.create_index("ix_referral_codes_created_at", "referral_codes", ["created_at"], unique=False)
    op.create_index("ix_referral_codes_is_active", "referral_codes", ["is_active"], unique=False)
    op.create_index("ix_referral_codes_user_id", "referral_codes", ["user_id"], unique=False)

    op.create_table(
        "refresh_tokens",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("token_hash", sa.String(length=128), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "expires_at > created_at",
            name=op.f("ck_refresh_tokens_expires_after_created"),
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_refresh_tokens_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_refresh_tokens")),
        sa.UniqueConstraint("token_hash", name=op.f("uq_refresh_tokens_token_hash")),
    )
    op.create_index("ix_refresh_tokens_expires_at", "refresh_tokens", ["expires_at"], unique=False)
    op.create_index("ix_refresh_tokens_user_id", "refresh_tokens", ["user_id"], unique=False)

    op.create_table(
        "user_roles",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("role_id", sa.Uuid(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["role_id"],
            ["roles.id"],
            name=op.f("fk_user_roles_role_id_roles"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_user_roles_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_user_roles")),
        sa.UniqueConstraint("user_id", "role_id", name="uq_user_roles_user_id_role_id"),
    )
    op.create_index("ix_user_roles_role_id", "user_roles", ["role_id"], unique=False)
    op.create_index("ix_user_roles_user_id", "user_roles", ["user_id"], unique=False)

    op.create_table(
        "cause_status_history",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("cause_id", sa.Uuid(), nullable=False),
        sa.Column("previous_status", cause_status_enum, nullable=True),
        sa.Column("new_status", cause_status_enum, nullable=False),
        sa.Column("changed_by", sa.Uuid(), nullable=False),
        sa.Column("remarks", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["cause_id"],
            ["causes.id"],
            name=op.f("fk_cause_status_history_cause_id_causes"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["changed_by"],
            ["users.id"],
            name=op.f("fk_cause_status_history_changed_by_users"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_cause_status_history")),
    )
    op.create_index(
        "ix_cause_status_history_cause_id",
        "cause_status_history",
        ["cause_id"],
        unique=False,
    )
    op.create_index(
        "ix_cause_status_history_changed_by",
        "cause_status_history",
        ["changed_by"],
        unique=False,
    )
    op.create_index(
        "ix_cause_status_history_created_at",
        "cause_status_history",
        ["created_at"],
        unique=False,
    )

    op.create_table(
        "donation_allocations",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("donation_intent_id", sa.Uuid(), nullable=False),
        sa.Column("cause_id", sa.Uuid(), nullable=False),
        sa.Column("amount_paise", sa.BigInteger(), nullable=False),
        sa.Column(
            "allocated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "amount_paise > 0",
            name=op.f("ck_donation_allocations_positive_amount"),
        ),
        sa.ForeignKeyConstraint(
            ["cause_id"],
            ["causes.id"],
            name=op.f("fk_donation_allocations_cause_id_causes"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["donation_intent_id"],
            ["donation_intents.id"],
            name=op.f("fk_donation_allocations_donation_intent_id_donation_intents"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_donation_allocations")),
        sa.UniqueConstraint(
            "donation_intent_id",
            "cause_id",
            name="uq_donation_allocations_intent_cause",
        ),
    )
    op.create_index(
        "ix_donation_allocations_allocated_at",
        "donation_allocations",
        ["allocated_at"],
        unique=False,
    )
    op.create_index(
        "ix_donation_allocations_cause_id",
        "donation_allocations",
        ["cause_id"],
        unique=False,
    )
    op.create_index(
        "ix_donation_allocations_donation_intent_id",
        "donation_allocations",
        ["donation_intent_id"],
        unique=False,
    )

    op.create_table(
        "kyc_review_events",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("submission_id", sa.Uuid(), nullable=False),
        sa.Column("reviewer_user_id", sa.Uuid(), nullable=False),
        sa.Column("action", kyc_review_action_enum, nullable=False),
        sa.Column("remarks", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["reviewer_user_id"],
            ["users.id"],
            name=op.f("fk_kyc_review_events_reviewer_user_id_users"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["submission_id"],
            ["kyc_submissions.id"],
            name=op.f("fk_kyc_review_events_submission_id_kyc_submissions"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_kyc_review_events")),
    )
    op.create_index(
        "ix_kyc_review_events_created_at",
        "kyc_review_events",
        ["created_at"],
        unique=False,
    )
    op.create_index(
        "ix_kyc_review_events_reviewer_user_id",
        "kyc_review_events",
        ["reviewer_user_id"],
        unique=False,
    )
    op.create_index(
        "ix_kyc_review_events_submission_id",
        "kyc_review_events",
        ["submission_id"],
        unique=False,
    )

    op.create_table(
        "payment_attempts",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("donation_intent_id", sa.Uuid(), nullable=False),
        sa.Column("provider", payment_provider_enum, nullable=False),
        sa.Column("provider_order_id", sa.String(length=128), nullable=True),
        sa.Column("provider_payment_id", sa.String(length=128), nullable=True),
        sa.Column("amount_paise", sa.BigInteger(), nullable=False),
        sa.Column(
            "status",
            payment_attempt_status_enum,
            server_default="INITIATED",
            nullable=False,
        ),
        sa.Column("failure_reason", sa.String(length=512), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint("amount_paise > 0", name=op.f("ck_payment_attempts_positive_amount")),
        sa.ForeignKeyConstraint(
            ["donation_intent_id"],
            ["donation_intents.id"],
            name=op.f("fk_payment_attempts_donation_intent_id_donation_intents"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_payment_attempts")),
        sa.UniqueConstraint("provider_order_id", name=op.f("uq_payment_attempts_provider_order_id")),
        sa.UniqueConstraint(
            "provider_payment_id",
            name=op.f("uq_payment_attempts_provider_payment_id"),
        ),
    )
    op.create_index(
        "ix_payment_attempts_created_at",
        "payment_attempts",
        ["created_at"],
        unique=False,
    )
    op.create_index(
        "ix_payment_attempts_donation_intent_id",
        "payment_attempts",
        ["donation_intent_id"],
        unique=False,
    )
    op.create_index(
        "ix_payment_attempts_provider_order_id",
        "payment_attempts",
        ["provider_order_id"],
        unique=False,
    )
    op.create_index(
        "ix_payment_attempts_provider_payment_id",
        "payment_attempts",
        ["provider_payment_id"],
        unique=False,
    )
    op.create_index("ix_payment_attempts_status", "payment_attempts", ["status"], unique=False)

    op.create_table(
        "referral_redemptions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("referral_code_id", sa.Uuid(), nullable=False),
        sa.Column("referred_user_id", sa.Uuid(), nullable=False),
        sa.Column(
            "redeemed_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["referral_code_id"],
            ["referral_codes.id"],
            name=op.f("fk_referral_redemptions_referral_code_id_referral_codes"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["referred_user_id"],
            ["users.id"],
            name=op.f("fk_referral_redemptions_referred_user_id_users"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_referral_redemptions")),
        sa.UniqueConstraint("referred_user_id", name="uq_referral_redemptions_referred_user_id"),
    )
    op.create_index(
        "ix_referral_redemptions_redeemed_at",
        "referral_redemptions",
        ["redeemed_at"],
        unique=False,
    )
    op.create_index(
        "ix_referral_redemptions_referral_code_id",
        "referral_redemptions",
        ["referral_code_id"],
        unique=False,
    )

    op.create_table(
        "utilization_reports",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("cause_id", sa.Uuid(), nullable=False),
        sa.Column("report_title", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("amount_spent_paise", sa.BigInteger(), nullable=False),
        sa.Column("evidence_reference", sa.String(length=512), nullable=False),
        sa.Column(
            "submitted_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("verified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "status",
            utilization_report_status_enum,
            server_default="SUBMITTED",
            nullable=False,
        ),
        sa.CheckConstraint(
            "amount_spent_paise > 0",
            name=op.f("ck_utilization_reports_positive_amount_spent"),
        ),
        sa.CheckConstraint(
            "verified_at IS NULL OR verified_at >= submitted_at",
            name=op.f("ck_utilization_reports_verified_after_submitted"),
        ),
        sa.ForeignKeyConstraint(
            ["cause_id"],
            ["causes.id"],
            name=op.f("fk_utilization_reports_cause_id_causes"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_utilization_reports")),
    )
    op.create_index(
        "ix_utilization_reports_cause_id",
        "utilization_reports",
        ["cause_id"],
        unique=False,
    )
    op.create_index("ix_utilization_reports_status", "utilization_reports", ["status"], unique=False)
    op.create_index(
        "ix_utilization_reports_submitted_at",
        "utilization_reports",
        ["submitted_at"],
        unique=False,
    )

    op.create_table(
        "ledger_entries",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("donation_intent_id", sa.Uuid(), nullable=False),
        sa.Column("payment_attempt_id", sa.Uuid(), nullable=True),
        sa.Column("original_entry_id", sa.Uuid(), nullable=True),
        sa.Column("entry_type", ledger_entry_type_enum, nullable=False),
        sa.Column("amount_paise", sa.BigInteger(), nullable=False),
        sa.Column("reference", sa.String(length=255), nullable=False),
        sa.Column("adjustment_reason", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "entry_type != 'ADJUSTMENT' OR "
            "(adjustment_reason IS NOT NULL AND char_length(btrim(adjustment_reason)) > 0)",
            name=op.f("ck_ledger_entries_adjustment_requires_reason"),
        ),
        sa.CheckConstraint(
            "entry_type != 'REVERSAL' OR original_entry_id IS NOT NULL",
            name=op.f("ck_ledger_entries_reversal_requires_original_entry"),
        ),
        sa.CheckConstraint("amount_paise > 0", name=op.f("ck_ledger_entries_positive_amount")),
        sa.CheckConstraint(
            "original_entry_id IS NULL OR original_entry_id != id",
            name=op.f("ck_ledger_entries_no_self_reversal"),
        ),
        sa.ForeignKeyConstraint(
            ["donation_intent_id"],
            ["donation_intents.id"],
            name=op.f("fk_ledger_entries_donation_intent_id_donation_intents"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["original_entry_id"],
            ["ledger_entries.id"],
            name=op.f("fk_ledger_entries_original_entry_id_ledger_entries"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["payment_attempt_id"],
            ["payment_attempts.id"],
            name=op.f("fk_ledger_entries_payment_attempt_id_payment_attempts"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_ledger_entries")),
        sa.UniqueConstraint("reference", name=op.f("uq_ledger_entries_reference")),
    )
    op.create_index("ix_ledger_entries_created_at", "ledger_entries", ["created_at"], unique=False)
    op.create_index(
        "ix_ledger_entries_donation_intent_id",
        "ledger_entries",
        ["donation_intent_id"],
        unique=False,
    )
    op.create_index("ix_ledger_entries_entry_type", "ledger_entries", ["entry_type"], unique=False)
    op.create_index(
        "ix_ledger_entries_original_entry_id",
        "ledger_entries",
        ["original_entry_id"],
        unique=False,
    )
    op.create_index(
        "ix_ledger_entries_payment_attempt_id",
        "ledger_entries",
        ["payment_attempt_id"],
        unique=False,
    )

    op.create_table(
        "reconciliation_records",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("provider_settlement_id", sa.Uuid(), nullable=False),
        sa.Column("payment_attempt_id", sa.Uuid(), nullable=False),
        sa.Column("expected_amount_paise", sa.BigInteger(), nullable=False),
        sa.Column("actual_amount_paise", sa.BigInteger(), nullable=False),
        sa.Column("difference_paise", sa.BigInteger(), nullable=False),
        sa.Column("status", reconciliation_status_enum, server_default="MATCHED", nullable=False),
        sa.Column(
            "reconciled_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "actual_amount_paise >= 0",
            name=op.f("ck_reconciliation_records_non_negative_actual"),
        ),
        sa.CheckConstraint(
            "difference_paise = actual_amount_paise - expected_amount_paise",
            name=op.f("ck_reconciliation_records_difference_matches_actual_minus_expected"),
        ),
        sa.CheckConstraint(
            "expected_amount_paise >= 0",
            name=op.f("ck_reconciliation_records_non_negative_expected"),
        ),
        sa.ForeignKeyConstraint(
            ["payment_attempt_id"],
            ["payment_attempts.id"],
            name=op.f("fk_reconciliation_records_payment_attempt_id_payment_attempts"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["provider_settlement_id"],
            ["provider_settlements.id"],
            name=op.f("fk_reconciliation_records_provider_settlement_id_provider_settlements"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_reconciliation_records")),
        sa.UniqueConstraint(
            "provider_settlement_id",
            "payment_attempt_id",
            name="uq_reconciliation_settlement_payment",
        ),
    )
    op.create_index(
        "ix_reconciliation_records_payment_attempt_id",
        "reconciliation_records",
        ["payment_attempt_id"],
        unique=False,
    )
    op.create_index(
        "ix_reconciliation_records_provider_settlement_id",
        "reconciliation_records",
        ["provider_settlement_id"],
        unique=False,
    )
    op.create_index(
        "ix_reconciliation_records_reconciled_at",
        "reconciliation_records",
        ["reconciled_at"],
        unique=False,
    )
    op.create_index(
        "ix_reconciliation_records_status",
        "reconciliation_records",
        ["status"],
        unique=False,
    )

    op.create_table(
        "refunds",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("payment_attempt_id", sa.Uuid(), nullable=False),
        sa.Column("amount_paise", sa.BigInteger(), nullable=False),
        sa.Column("reason", sa.String(length=500), nullable=False),
        sa.Column("status", refund_status_enum, server_default="REQUESTED", nullable=False),
        sa.Column("provider_refund_id", sa.String(length=128), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("amount_paise > 0", name=op.f("ck_refunds_positive_amount")),
        sa.CheckConstraint(
            "completed_at IS NULL OR completed_at >= created_at",
            name=op.f("ck_refunds_completed_after_created"),
        ),
        sa.ForeignKeyConstraint(
            ["payment_attempt_id"],
            ["payment_attempts.id"],
            name=op.f("fk_refunds_payment_attempt_id_payment_attempts"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_refunds")),
        sa.UniqueConstraint("provider_refund_id", name=op.f("uq_refunds_provider_refund_id")),
    )
    op.create_index("ix_refunds_created_at", "refunds", ["created_at"], unique=False)
    op.create_index(
        "ix_refunds_payment_attempt_id",
        "refunds",
        ["payment_attempt_id"],
        unique=False,
    )
    op.create_index("ix_refunds_status", "refunds", ["status"], unique=False)

    op.create_table(
        "verified_payments",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("payment_attempt_id", sa.Uuid(), nullable=False),
        sa.Column("provider_payment_id", sa.String(length=128), nullable=False),
        sa.Column("verified_amount_paise", sa.BigInteger(), nullable=False),
        sa.Column(
            "verified_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("verification_reference", sa.String(length=255), nullable=False),
        sa.CheckConstraint(
            "verified_amount_paise > 0",
            name=op.f("ck_verified_payments_positive_verified_amount"),
        ),
        sa.ForeignKeyConstraint(
            ["payment_attempt_id"],
            ["payment_attempts.id"],
            name=op.f("fk_verified_payments_payment_attempt_id_payment_attempts"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_verified_payments")),
        sa.UniqueConstraint(
            "payment_attempt_id",
            name=op.f("uq_verified_payments_payment_attempt_id"),
        ),
        sa.UniqueConstraint(
            "provider_payment_id",
            name=op.f("uq_verified_payments_provider_payment_id"),
        ),
        sa.UniqueConstraint(
            "verification_reference",
            name=op.f("uq_verified_payments_verification_reference"),
        ),
    )
    op.create_index(
        "ix_verified_payments_verified_at",
        "verified_payments",
        ["verified_at"],
        unique=False,
    )

    op.execute(
        """
        CREATE OR REPLACE FUNCTION prevent_self_referral()
        RETURNS TRIGGER AS $$
        DECLARE
            code_owner_id UUID;
        BEGIN
            SELECT user_id INTO code_owner_id
            FROM referral_codes
            WHERE id = NEW.referral_code_id;

            IF code_owner_id IS NOT NULL AND code_owner_id = NEW.referred_user_id THEN
                RAISE EXCEPTION 'Self-referral is not allowed';
            END IF;
            RETURN NEW;
        END;
        $$ LANGUAGE plpgsql;
        """
    )
    op.execute(
        """
        CREATE TRIGGER trg_prevent_self_referral
        BEFORE INSERT OR UPDATE ON referral_redemptions
        FOR EACH ROW
        EXECUTE FUNCTION prevent_self_referral();
        """
    )
    op.execute(
        """
        CREATE OR REPLACE FUNCTION prevent_ledger_mutation()
        RETURNS TRIGGER AS $$
        BEGIN
            RAISE EXCEPTION 'ledger_entries is append-only; % operations are prohibited', TG_OP;
        END;
        $$ LANGUAGE plpgsql;
        """
    )
    op.execute(
        """
        CREATE TRIGGER trg_ledger_entries_immutable
        BEFORE UPDATE OR DELETE ON ledger_entries
        FOR EACH ROW
        EXECUTE FUNCTION prevent_ledger_mutation();
        """
    )


def downgrade() -> None:
    """Drop triggers, all M0 tables, and enum types."""
    op.execute("DROP TRIGGER IF EXISTS trg_ledger_entries_immutable ON ledger_entries;")
    op.execute("DROP FUNCTION IF EXISTS prevent_ledger_mutation();")
    op.execute("DROP TRIGGER IF EXISTS trg_prevent_self_referral ON referral_redemptions;")
    op.execute("DROP FUNCTION IF EXISTS prevent_self_referral();")

    op.drop_index("ix_verified_payments_verified_at", table_name="verified_payments")
    op.drop_table("verified_payments")
    op.drop_index("ix_refunds_status", table_name="refunds")
    op.drop_index("ix_refunds_payment_attempt_id", table_name="refunds")
    op.drop_index("ix_refunds_created_at", table_name="refunds")
    op.drop_table("refunds")
    op.drop_index("ix_reconciliation_records_status", table_name="reconciliation_records")
    op.drop_index("ix_reconciliation_records_reconciled_at", table_name="reconciliation_records")
    op.drop_index(
        "ix_reconciliation_records_provider_settlement_id",
        table_name="reconciliation_records",
    )
    op.drop_index(
        "ix_reconciliation_records_payment_attempt_id",
        table_name="reconciliation_records",
    )
    op.drop_table("reconciliation_records")
    op.drop_index("ix_ledger_entries_payment_attempt_id", table_name="ledger_entries")
    op.drop_index("ix_ledger_entries_original_entry_id", table_name="ledger_entries")
    op.drop_index("ix_ledger_entries_entry_type", table_name="ledger_entries")
    op.drop_index("ix_ledger_entries_donation_intent_id", table_name="ledger_entries")
    op.drop_index("ix_ledger_entries_created_at", table_name="ledger_entries")
    op.drop_table("ledger_entries")
    op.drop_index("ix_utilization_reports_submitted_at", table_name="utilization_reports")
    op.drop_index("ix_utilization_reports_status", table_name="utilization_reports")
    op.drop_index("ix_utilization_reports_cause_id", table_name="utilization_reports")
    op.drop_table("utilization_reports")
    op.drop_index("ix_referral_redemptions_referral_code_id", table_name="referral_redemptions")
    op.drop_index("ix_referral_redemptions_redeemed_at", table_name="referral_redemptions")
    op.drop_table("referral_redemptions")
    op.drop_index("ix_payment_attempts_status", table_name="payment_attempts")
    op.drop_index("ix_payment_attempts_provider_payment_id", table_name="payment_attempts")
    op.drop_index("ix_payment_attempts_provider_order_id", table_name="payment_attempts")
    op.drop_index("ix_payment_attempts_donation_intent_id", table_name="payment_attempts")
    op.drop_index("ix_payment_attempts_created_at", table_name="payment_attempts")
    op.drop_table("payment_attempts")
    op.drop_index("ix_kyc_review_events_submission_id", table_name="kyc_review_events")
    op.drop_index("ix_kyc_review_events_reviewer_user_id", table_name="kyc_review_events")
    op.drop_index("ix_kyc_review_events_created_at", table_name="kyc_review_events")
    op.drop_table("kyc_review_events")
    op.drop_index("ix_donation_allocations_donation_intent_id", table_name="donation_allocations")
    op.drop_index("ix_donation_allocations_cause_id", table_name="donation_allocations")
    op.drop_index("ix_donation_allocations_allocated_at", table_name="donation_allocations")
    op.drop_table("donation_allocations")
    op.drop_index("ix_cause_status_history_created_at", table_name="cause_status_history")
    op.drop_index("ix_cause_status_history_changed_by", table_name="cause_status_history")
    op.drop_index("ix_cause_status_history_cause_id", table_name="cause_status_history")
    op.drop_table("cause_status_history")
    op.drop_index("ix_user_roles_user_id", table_name="user_roles")
    op.drop_index("ix_user_roles_role_id", table_name="user_roles")
    op.drop_table("user_roles")
    op.drop_index("ix_refresh_tokens_user_id", table_name="refresh_tokens")
    op.drop_index("ix_refresh_tokens_expires_at", table_name="refresh_tokens")
    op.drop_table("refresh_tokens")
    op.drop_index("ix_referral_codes_user_id", table_name="referral_codes")
    op.drop_index("ix_referral_codes_is_active", table_name="referral_codes")
    op.drop_index("ix_referral_codes_created_at", table_name="referral_codes")
    op.drop_table("referral_codes")
    op.drop_index("ix_recurring_mandates_user_id", table_name="recurring_mandates")
    op.drop_index("ix_recurring_mandates_status", table_name="recurring_mandates")
    op.drop_index("ix_recurring_mandates_next_charge_at", table_name="recurring_mandates")
    op.drop_index("ix_recurring_mandates_created_at", table_name="recurring_mandates")
    op.drop_table("recurring_mandates")
    op.drop_index("ix_otp_verifications_user_id", table_name="otp_verifications")
    op.drop_index("ix_otp_verifications_expires_at", table_name="otp_verifications")
    op.drop_index("ix_otp_verifications_destination", table_name="otp_verifications")
    op.drop_index("ix_otp_verifications_created_at", table_name="otp_verifications")
    op.drop_table("otp_verifications")
    op.drop_index("ix_kyc_submissions_user_id", table_name="kyc_submissions")
    op.drop_index("ix_kyc_submissions_submitted_at", table_name="kyc_submissions")
    op.drop_index("ix_kyc_submissions_status", table_name="kyc_submissions")
    op.drop_table("kyc_submissions")
    op.drop_index("ix_donation_intents_user_id", table_name="donation_intents")
    op.drop_index("ix_donation_intents_status", table_name="donation_intents")
    op.drop_index("ix_donation_intents_created_at", table_name="donation_intents")
    op.drop_table("donation_intents")
    op.drop_index("ix_causes_status", table_name="causes")
    op.drop_index("ix_causes_organization_user_id", table_name="causes")
    op.drop_index("ix_causes_created_at", table_name="causes")
    op.drop_index("ix_causes_category", table_name="causes")
    op.drop_table("causes")
    op.drop_index("ix_audit_events_entity", table_name="audit_events")
    op.drop_index("ix_audit_events_created_at", table_name="audit_events")
    op.drop_index("ix_audit_events_actor_user_id", table_name="audit_events")
    op.drop_index("ix_audit_events_action", table_name="audit_events")
    op.drop_table("audit_events")
    op.drop_index("ix_users_kyc_status", table_name="users")
    op.drop_index("ix_users_created_at", table_name="users")
    op.drop_index("ix_users_account_status", table_name="users")
    op.drop_table("users")
    op.drop_table("roles")
    op.drop_index("ix_provider_settlements_status", table_name="provider_settlements")
    op.drop_index("ix_provider_settlements_settlement_date", table_name="provider_settlements")
    op.drop_table("provider_settlements")

    bind = op.get_bind()
    checkfirst = not context.is_offline_mode()
    for enum_type in reversed(_ENUM_TYPES):
        enum_type.drop(bind, checkfirst=checkfirst)
