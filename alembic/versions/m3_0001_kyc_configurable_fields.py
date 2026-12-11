"""Add submitted_data to kyc_submissions and create kyc_field_configs table.

Revision ID: m3_0001
Revises: 900c98342389
Create Date: 2026-12-10 16:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "m3_0001"
down_revision: str | Sequence[str] | None = "900c98342389"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "kyc_submissions",
        sa.Column(
            "submitted_data",
            sa.JSON().with_variant(postgresql.JSONB(), "postgresql"),
            nullable=False,
            server_default=sa.text("'{}'"),
        ),
    )

    op.create_table(
        "kyc_field_configs",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("field_key", sa.String(length=64), nullable=False),
        sa.Column("label", sa.String(length=128), nullable=False),
        sa.Column("field_type", sa.String(length=32), nullable=False, server_default="text"),
        sa.Column("required", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("display_order", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("validation_regex", sa.String(length=256), nullable=True),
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
        sa.PrimaryKeyConstraint("id", name=op.f("pk_kyc_field_configs")),
        sa.UniqueConstraint("field_key", name=op.f("uq_kyc_field_configs_field_key")),
    )
    op.create_index("ix_kyc_field_configs_is_active", "kyc_field_configs", ["is_active"])
    op.create_index("ix_kyc_field_configs_display_order", "kyc_field_configs", ["display_order"])


def downgrade() -> None:
    op.drop_index("ix_kyc_field_configs_display_order", table_name="kyc_field_configs")
    op.drop_index("ix_kyc_field_configs_is_active", table_name="kyc_field_configs")
    op.drop_table("kyc_field_configs")
    op.drop_column("kyc_submissions", "submitted_data")
