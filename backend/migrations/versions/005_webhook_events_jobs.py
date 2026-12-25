"""Create hpop.webhook_events and hpop.background_jobs tables.

Revision ID: 005
Revises: 004
Create Date: 2026-12-22
"""
from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from config.config import settings

revision: str = "005"
down_revision: str | Sequence[str] | None = "004"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

SCHEMA = settings.database_schema


def upgrade() -> None:
    op.create_table(
        "webhook_events",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("event_key", sa.String(length=64), nullable=False),
        sa.Column("provider", sa.String(length=32), nullable=False),
        sa.Column(
            "received_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_webhook_events")),
        sa.UniqueConstraint("event_key", name=op.f("uq_webhook_events_event_key")),
        schema=SCHEMA,
    )
    op.create_index(
        "ix_webhook_events_expires_at",
        "webhook_events",
        ["expires_at"],
        unique=False,
        schema=SCHEMA,
    )
    op.execute(f'ALTER TABLE "{SCHEMA}"."webhook_events" ENABLE ROW LEVEL SECURITY')

    op.create_table(
        "background_jobs",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("kind", sa.String(length=64), nullable=False),
        sa.Column("payload", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column(
            "status",
            sa.String(length=32),
            server_default=sa.text("'pending'"),
            nullable=False,
        ),
        sa.Column("attempt", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("max_attempts", sa.Integer(), server_default=sa.text("5"), nullable=False),
        sa.Column(
            "run_after",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("last_error", sa.Text(), nullable=True),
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
            "kind IN ('reconcile_payment', 'cleanup_orphan_media')",
            name=op.f("ck_background_jobs_valid_kind"),
        ),
        sa.CheckConstraint(
            "status IN ('pending', 'processing', 'done', 'dead_letter')",
            name=op.f("ck_background_jobs_valid_status"),
        ),
        sa.CheckConstraint(
            "attempt >= 0 AND max_attempts > 0",
            name=op.f("ck_background_jobs_valid_attempts"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_background_jobs")),
        schema=SCHEMA,
    )
    op.create_index(
        "ix_background_jobs_status_run_after",
        "background_jobs",
        ["status", "run_after"],
        unique=False,
        schema=SCHEMA,
    )
    op.execute(f'ALTER TABLE "{SCHEMA}"."background_jobs" ENABLE ROW LEVEL SECURITY')


def downgrade() -> None:
    op.drop_index(
        "ix_background_jobs_status_run_after",
        table_name="background_jobs",
        schema=SCHEMA,
    )
    op.drop_table("background_jobs", schema=SCHEMA)
    op.drop_index(
        "ix_webhook_events_expires_at",
        table_name="webhook_events",
        schema=SCHEMA,
    )
    op.drop_table("webhook_events", schema=SCHEMA)
