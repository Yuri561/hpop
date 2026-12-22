"""Create hpop.payments table with idempotency, provider-reference constraints, and RLS.

Revision ID: 004
Revises: 003
Create Date: 2026-12-21
"""
from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from config.config import settings

revision: str = "004"
down_revision: str | Sequence[str] | None = "003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

SCHEMA = settings.database_schema


def upgrade() -> None:
    op.create_table(
        "payments",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("application_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("provider", sa.String(length=32), nullable=False),
        sa.Column("order_id", sa.String(length=128), nullable=False),
        sa.Column("provider_reference", sa.String(length=128), nullable=True),
        sa.Column("idempotency_key", sa.String(length=128), nullable=False),
        sa.Column("amount", sa.Integer(), nullable=False),
        sa.Column(
            "currency",
            sa.String(length=8),
            server_default=sa.text("'HTG'"),
            nullable=False,
        ),
        sa.Column(
            "status",
            sa.String(length=32),
            server_default=sa.text("'pending'"),
            nullable=False,
        ),
        sa.Column("redirect_url", sa.String(length=1024), nullable=True),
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
        sa.Column("paid_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "provider IN ('moncash', 'lajancash', 'manual')",
            name=op.f("ck_payments_valid_provider"),
        ),
        sa.CheckConstraint(
            "status IN ('pending', 'paid', 'failed', 'refunded')",
            name=op.f("ck_payments_valid_status"),
        ),
        sa.CheckConstraint("amount > 0", name=op.f("ck_payments_positive_amount")),
        sa.CheckConstraint("currency = 'HTG'", name=op.f("ck_payments_htg_currency")),
        sa.ForeignKeyConstraint(
            ["application_id"],
            [f"{SCHEMA}.applications.id"],
            name=op.f("fk_payments_application_id_applications"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_payments")),
        sa.UniqueConstraint("order_id", name=op.f("uq_payments_order_id")),
        sa.UniqueConstraint("idempotency_key", name=op.f("uq_payments_idempotency_key")),
        sa.UniqueConstraint(
            "provider",
            "provider_reference",
            name="uq_payments_provider_reference",
        ),
        schema=SCHEMA,
    )
    op.create_index(
        "ix_payments_app_status_created",
        "payments",
        ["application_id", "status", sa.text("created_at DESC")],
        unique=False,
        schema=SCHEMA,
    )

    # RLS: owners can read their own payment records; mutations happen server-side only.
    op.execute(f'ALTER TABLE "{SCHEMA}"."payments" ENABLE ROW LEVEL SECURITY')
    op.execute(
        f'''
        CREATE POLICY "payments_owner_select"
        ON "{SCHEMA}"."payments"
        FOR SELECT
        USING (
            EXISTS (
                SELECT 1 FROM "{SCHEMA}"."applications" a
                WHERE a.id = payments.application_id
                  AND a.owner_id = auth.uid()
            )
        )
        '''
    )


def downgrade() -> None:
    op.execute(f'DROP POLICY IF EXISTS "payments_owner_select" ON "{SCHEMA}"."payments"')
    op.drop_index(
        "ix_payments_app_status_created",
        table_name="payments",
        schema=SCHEMA,
    )
    op.drop_table("payments", schema=SCHEMA)
