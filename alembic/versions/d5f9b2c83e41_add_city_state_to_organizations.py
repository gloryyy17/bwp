"""Add city and state columns to organizations table.

Revision ID: d5f9b2c83e41
Revises: c4e8a1b92d30
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "d5f9b2c83e41"
down_revision: str | Sequence[str] | None = "c4e8a1b92d30"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("organizations", sa.Column("city", sa.String(length=100), nullable=True))
    op.add_column("organizations", sa.Column("state", sa.String(length=100), nullable=True))
    op.create_index("ix_organizations_city", "organizations", ["city"])
    op.create_index("ix_organizations_state", "organizations", ["state"])


def downgrade() -> None:
    op.drop_index("ix_organizations_state", table_name="organizations")
    op.drop_index("ix_organizations_city", table_name="organizations")
    op.drop_column("organizations", "state")
    op.drop_column("organizations", "city")
