"""Create cause_translations and impact_examples tables for M4.

Revision ID: m4_0001
Revises: m3_0001
Create Date: 2026-12-10 16:25:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "m4_0001"
down_revision: str | Sequence[str] | None = "m3_0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

content_locale_enum = postgresql.ENUM(
    "en",
    "mr",
    "hi",
    name="content_locale_enum",
    create_type=False,
)
impact_example_status_enum = postgresql.ENUM(
    "PENDING",
    "APPROVED",
    "REJECTED",
    name="impact_example_status_enum",
    create_type=False,
)


def upgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        content_locale_enum.create(bind, checkfirst=True)
        impact_example_status_enum.create(bind, checkfirst=True)

    op.create_table(
        "cause_translations",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("cause_id", sa.Uuid(), nullable=False),
        sa.Column("locale", content_locale_enum, nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("category_label", sa.String(length=100), nullable=False),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["cause_id"],
            ["causes.id"],
            name=op.f("fk_cause_translations_cause_id_causes"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_cause_translations")),
        sa.UniqueConstraint("cause_id", "locale", name="uq_cause_translations_cause_locale"),
    )
    op.create_index("ix_cause_translations_cause_id", "cause_translations", ["cause_id"])
    op.create_index("ix_cause_translations_locale", "cause_translations", ["locale"])

    op.create_table(
        "impact_examples",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("cause_id", sa.Uuid(), nullable=False),
        sa.Column(
            "locale",
            content_locale_enum,
            nullable=False,
            server_default="en",
        ),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("amount_paise", sa.BigInteger(), nullable=False),
        sa.Column(
            "status",
            impact_example_status_enum,
            nullable=False,
            server_default="PENDING",
        ),
        sa.Column("reviewed_by_user_id", sa.Uuid(), nullable=True),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint("amount_paise > 0", name="positive_impact_amount"),
        sa.ForeignKeyConstraint(
            ["cause_id"],
            ["causes.id"],
            name=op.f("fk_impact_examples_cause_id_causes"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["reviewed_by_user_id"],
            ["users.id"],
            name=op.f("fk_impact_examples_reviewed_by_user_id_users"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_impact_examples")),
    )
    op.create_index("ix_impact_examples_cause_id", "impact_examples", ["cause_id"])
    op.create_index("ix_impact_examples_status", "impact_examples", ["status"])
    op.create_index("ix_impact_examples_locale", "impact_examples", ["locale"])


def downgrade() -> None:
    op.drop_index("ix_impact_examples_locale", table_name="impact_examples")
    op.drop_index("ix_impact_examples_status", table_name="impact_examples")
    op.drop_index("ix_impact_examples_cause_id", table_name="impact_examples")
    op.drop_table("impact_examples")

    op.drop_index("ix_cause_translations_locale", table_name="cause_translations")
    op.drop_index("ix_cause_translations_cause_id", table_name="cause_translations")
    op.drop_table("cause_translations")

    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        impact_example_status_enum.drop(bind, checkfirst=True)
        content_locale_enum.drop(bind, checkfirst=True)
