"""Add natcash provider and hpop.payment_proofs table.

Revision ID: 006
Revises: 005
Create Date: 2026-12-22
"""
from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from config.config import settings

revision: str = "006"
down_revision: str | Sequence[str] | None = "005"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

SCHEMA = settings.database_schema


def upgrade() -> None:
    op.drop_constraint(
        op.f("ck_payments_valid_provider"),
        "payments",
        schema=SCHEMA,
        type_="check",
    )
    op.create_check_constraint(
        "valid_provider",
        "payments",
        "provider IN ('moncash', 'lajancash', 'natcash', 'manual')",
        schema=SCHEMA,
    )

    op.create_table(
        "payment_proofs",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("payment_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("application_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("provider", sa.String(length=32), nullable=False),
        sa.Column("submitted_by", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("transaction_reference", sa.String(length=128), nullable=False),
        sa.Column("bucket_name", sa.String(length=100), nullable=False),
        sa.Column("storage_key", sa.String(length=512), nullable=False),
        sa.Column("content_type", sa.String(length=100), nullable=False),
        sa.Column("size_bytes", sa.BigInteger(), nullable=False),
        sa.Column("sha256_checksum", sa.String(length=64), nullable=False),
        sa.Column(
            "status",
            sa.String(length=32),
            server_default=sa.text("'pending_review'"),
            nullable=False,
        ),
        sa.Column("reviewed_by", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("rejection_reason", sa.Text(), nullable=True),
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
            "provider IN ('moncash', 'lajancash', 'natcash', 'manual')",
            name=op.f("ck_payment_proofs_valid_provider"),
        ),
        sa.CheckConstraint(
            "status IN ('pending_review', 'verified', 'rejected')",
            name=op.f("ck_payment_proofs_valid_status"),
        ),
        sa.CheckConstraint(
            "size_bytes >= 0",
            name=op.f("ck_payment_proofs_non_negative_size"),
        ),
        sa.CheckConstraint(
            "char_length(sha256_checksum) = 64",
            name=op.f("ck_payment_proofs_sha256_length"),
        ),
        sa.ForeignKeyConstraint(
            ["payment_id"],
            [f"{SCHEMA}.payments.id"],
            name=op.f("fk_payment_proofs_payment_id_payments"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["application_id"],
            [f"{SCHEMA}.applications.id"],
            name=op.f("fk_payment_proofs_application_id_applications"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_payment_proofs")),
        sa.UniqueConstraint("storage_key", name=op.f("uq_payment_proofs_storage_key")),
        sa.UniqueConstraint(
            "provider",
            "transaction_reference",
            name="uq_payment_proofs_provider_ref",
        ),
        schema=SCHEMA,
    )
    op.create_index(
        "ix_payment_proofs_payment_created",
        "payment_proofs",
        ["payment_id", sa.text("created_at DESC")],
        unique=False,
        schema=SCHEMA,
    )
    op.create_index(
        "ix_payment_proofs_status_created",
        "payment_proofs",
        ["status", sa.text("created_at DESC")],
        unique=False,
        schema=SCHEMA,
    )
    # Default-deny RLS: receipt proofs are staff-reviewed and never exposed directly via PostgREST.
    op.execute(f'ALTER TABLE "{SCHEMA}"."payment_proofs" ENABLE ROW LEVEL SECURITY')


def downgrade() -> None:
    op.drop_index(
        "ix_payment_proofs_status_created",
        table_name="payment_proofs",
        schema=SCHEMA,
    )
    op.drop_index(
        "ix_payment_proofs_payment_created",
        table_name="payment_proofs",
        schema=SCHEMA,
    )
    op.drop_table("payment_proofs", schema=SCHEMA)
    op.drop_constraint(
        op.f("ck_payments_valid_provider"),
        "payments",
        schema=SCHEMA,
        type_="check",
    )
    op.create_check_constraint(
        "valid_provider",
        "payments",
        "provider IN ('moncash', 'lajancash', 'manual')",
        schema=SCHEMA,
    )
