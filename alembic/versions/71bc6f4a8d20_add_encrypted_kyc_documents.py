"""Add metadata for encrypted KYC objects."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "71bc6f4a8d20"
down_revision: str | None = "4e2d9a1c7f31"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Create the encrypted-document metadata table without moving legacy records."""
    op.create_table(
        "kyc_documents",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("submission_id", sa.Uuid(), nullable=False),
        sa.Column("object_key", sa.String(length=512), nullable=False),
        sa.Column("encrypted_data_key", sa.LargeBinary(), nullable=False),
        sa.Column("kms_key_id", sa.String(length=255), nullable=False),
        sa.Column("nonce", sa.LargeBinary(length=12), nullable=False),
        sa.Column("content_type", sa.String(length=100), nullable=False),
        sa.Column("size_bytes", sa.Integer(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint("size_bytes > 0", name="positive_size"),
        sa.ForeignKeyConstraint(
            ["submission_id"],
            ["kyc_submissions.id"],
            name="fk_kyc_documents_submission_id_kyc_submissions",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_kyc_documents"),
        sa.UniqueConstraint("object_key", name="uq_kyc_documents_object_key"),
        sa.UniqueConstraint("submission_id", name="uq_kyc_documents_submission_id"),
    )


def downgrade() -> None:
    """Drop encrypted-document metadata without deleting S3 objects."""
    op.drop_table("kyc_documents")
