"""Add registered organizations and encrypted organization documents tables.

Revision ID: c4e8a1b92d30
Revises: b6c4a9d21f70
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "c4e8a1b92d30"
down_revision: str | Sequence[str] | None = "b6c4a9d21f70"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

organization_status_enum = postgresql.ENUM(
    "ACTIVE",
    "SUSPENDED",
    name="organization_status_enum",
    create_type=False,
)
organization_document_kind_enum = postgresql.ENUM(
    "CERTIFICATE",
    "LOGO",
    "PAN_CARD",
    name="organization_document_kind_enum",
    create_type=False,
)


def upgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        organization_status_enum.create(bind, checkfirst=True)
        organization_document_kind_enum.create(bind, checkfirst=True)

    op.create_table(
        "organizations",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("owner_user_id", sa.Uuid(), nullable=True),
        sa.Column("organization_name", sa.String(length=255), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("phone", sa.String(length=32), nullable=False),
        sa.Column("concerned_person", sa.String(length=255), nullable=False),
        sa.Column("address", sa.Text(), nullable=False),
        sa.Column("country", sa.String(length=100), nullable=False, server_default="India"),
        sa.Column("pan_number", sa.String(length=32), nullable=True),
        sa.Column(
            "status",
            organization_status_enum,
            nullable=False,
            server_default="ACTIVE",
        ),
        sa.Column("created_by_user_id", sa.Uuid(), nullable=False),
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
        sa.ForeignKeyConstraint(
            ["created_by_user_id"],
            ["users.id"],
            name=op.f("fk_organizations_created_by_user_id_users"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["owner_user_id"],
            ["users.id"],
            name=op.f("fk_organizations_owner_user_id_users"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_organizations")),
        sa.UniqueConstraint("email", name="uq_organizations_email"),
    )
    op.create_index("ix_organizations_organization_name", "organizations", ["organization_name"])
    op.create_index("ix_organizations_country", "organizations", ["country"])
    op.create_index("ix_organizations_status", "organizations", ["status"])
    op.create_index("ix_organizations_created_at", "organizations", ["created_at"])

    op.create_table(
        "organization_documents",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("document_kind", organization_document_kind_enum, nullable=False),
        sa.Column("object_key", sa.String(length=512), nullable=False),
        sa.Column("encrypted_data_key", sa.LargeBinary(), nullable=False),
        sa.Column("nonce", sa.LargeBinary(length=12), nullable=False),
        sa.Column("content_type", sa.String(length=100), nullable=False),
        sa.Column("size_bytes", sa.Integer(), nullable=False),
        sa.Column("original_filename", sa.String(length=255), nullable=True),
        sa.Column("uploaded_by_user_id", sa.Uuid(), nullable=False),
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
        sa.CheckConstraint("size_bytes > 0", name="positive_org_doc_size"),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_organization_documents_organization_id_organizations"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["uploaded_by_user_id"],
            ["users.id"],
            name=op.f("fk_organization_documents_uploaded_by_user_id_users"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_organization_documents")),
        sa.UniqueConstraint("object_key", name="uq_organization_documents_object_key"),
        sa.UniqueConstraint(
            "organization_id",
            "document_kind",
            name="uq_organization_documents_org_kind",
        ),
    )
    op.create_index(
        "ix_organization_documents_organization_id",
        "organization_documents",
        ["organization_id"],
    )


def downgrade() -> None:
    op.drop_index("ix_organization_documents_organization_id", table_name="organization_documents")
    op.drop_table("organization_documents")

    op.drop_index("ix_organizations_created_at", table_name="organizations")
    op.drop_index("ix_organizations_status", table_name="organizations")
    op.drop_index("ix_organizations_country", table_name="organizations")
    op.drop_index("ix_organizations_organization_name", table_name="organizations")
    op.drop_table("organizations")

    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        organization_document_kind_enum.drop(bind, checkfirst=True)
        organization_status_enum.drop(bind, checkfirst=True)
