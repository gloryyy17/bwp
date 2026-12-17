"""Rename unused legacy KYC key metadata while retaining existing records."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "8d30c41a5f2b"
down_revision: str | None = "71bc6f4a8d20"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Preserve old key references without coupling the Supabase adapter to AWS."""
    op.alter_column(
        "kyc_documents",
        "kms_key_id",
        new_column_name="legacy_key_reference",
        existing_type=sa.String(length=255),
        nullable=True,
    )


def downgrade() -> None:
    """Restore the legacy name; keep nullable for rows created by Supabase storage."""
    op.alter_column(
        "kyc_documents",
        "legacy_key_reference",
        new_column_name="kms_key_id",
        existing_type=sa.String(length=255),
        nullable=True,
    )
