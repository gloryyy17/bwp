"""Add image_url and goal_paise columns to causes table.

Revision ID: m5_0001
Revises: m4_0001
Create Date: 2026-12-14 11:30:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "m5_0001"
down_revision: str | Sequence[str] | None = "m4_0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("causes", sa.Column("image_url", sa.String(length=1024), nullable=True))
    op.add_column(
        "causes",
        sa.Column("goal_paise", sa.BigInteger(), nullable=False, server_default="50000000"),
    )


def downgrade() -> None:
    op.drop_column("causes", "goal_paise")
    op.drop_column("causes", "image_url")
