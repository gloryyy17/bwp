"""Add organization verification states and review metadata columns.

Revision ID: e1a7c4d93f12
Revises: d5f9b2c83e41
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "e1a7c4d93f12"
down_revision: str | Sequence[str] | None = "d5f9b2c83e41"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        # ALTER TYPE ADD VALUE cannot run inside an uncommitted transaction block in PostgreSQL.
        with op.get_context().autocommit_block():
            op.execute("ALTER TYPE organization_status_enum ADD VALUE IF NOT EXISTS 'PENDING'")
            op.execute("ALTER TYPE organization_status_enum ADD VALUE IF NOT EXISTS 'APPROVED'")
            op.execute("ALTER TYPE organization_status_enum ADD VALUE IF NOT EXISTS 'REJECTED'")

    op.add_column("organizations", sa.Column("review_remarks", sa.Text(), nullable=True))
    op.add_column("organizations", sa.Column("reviewed_by", sa.Uuid(), nullable=True))
    op.add_column(
        "organizations",
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_foreign_key(
        op.f("fk_organizations_reviewed_by_users"),
        "organizations",
        "users",
        ["reviewed_by"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_index("ix_organizations_reviewed_by", "organizations", ["reviewed_by"])


def downgrade() -> None:
    op.drop_index("ix_organizations_reviewed_by", table_name="organizations")
    op.drop_constraint(
        op.f("fk_organizations_reviewed_by_users"),
        "organizations",
        type_="foreignkey",
    )
    op.drop_column("organizations", "reviewed_at")
    op.drop_column("organizations", "reviewed_by")
    op.drop_column("organizations", "review_remarks")
    # Note: PostgreSQL enums do not support dropping enum labels without recreating the type.
