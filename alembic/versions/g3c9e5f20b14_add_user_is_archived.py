"""Add is_archived soft-removal flag to users table.

Revision ID: g3c9e5f20b14
Revises: e1a7c4d93f12
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "g3c9e5f20b14"
down_revision: str | Sequence[str] | None = "e1a7c4d93f12"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column(
            "is_archived",
            sa.Boolean(),
            nullable=False,
            server_default=sa.false(),
        ),
    )
    op.create_index("ix_users_is_archived", "users", ["is_archived"])


def downgrade() -> None:
    op.drop_index("ix_users_is_archived", table_name="users")
    op.drop_column("users", "is_archived")
