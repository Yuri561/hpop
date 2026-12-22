"""Create hpop.candidate_media table.

Revision ID: 002
Revises: 001
Create Date: 2026-12-21
"""
from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from config.config import settings

revision: str = "002"
down_revision: str | Sequence[str] | None = "001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

SCHEMA = settings.database_schema


def upgrade() -> None:
    op.create_table(
        "candidate_media",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        # TODO: Add FK to hpop.applications(id) once the applications migration lands.
        sa.Column("application_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("kind", sa.String(length=32), nullable=False),
        sa.Column(
            "status",
            sa.String(length=32),
            server_default=sa.text("'pending_upload'"),
            nullable=False,
        ),
        sa.Column("bucket_name", sa.String(length=100), nullable=False),
        sa.Column("storage_key", sa.String(length=512), nullable=False),
        sa.Column("content_type", sa.String(length=100), nullable=False),
        sa.Column("size_bytes", sa.BigInteger(), nullable=False),
        sa.Column("sha256_checksum", sa.String(length=64), nullable=True),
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
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "kind IN ('photo', 'audition_video')",
            name=op.f("ck_candidate_media_valid_kind"),
        ),
        sa.CheckConstraint(
            "status IN ('pending_upload', 'uploaded', 'quarantined', 'ready', 'deleted')",
            name=op.f("ck_candidate_media_valid_status"),
        ),
        sa.CheckConstraint(
            "size_bytes >= 0",
            name=op.f("ck_candidate_media_non_negative_size"),
        ),
        sa.CheckConstraint(
            "sha256_checksum IS NULL OR char_length(sha256_checksum) = 64",
            name=op.f("ck_candidate_media_sha256_length"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_candidate_media")),
        sa.UniqueConstraint("storage_key", name=op.f("uq_candidate_media_storage_key")),
        schema=SCHEMA,
    )
    op.create_index(
        "ix_candidate_media_app_status_created",
        "candidate_media",
        ["application_id", "status", sa.text("created_at DESC")],
        unique=False,
        schema=SCHEMA,
    )
    # Default-deny RLS for direct PostgREST access; FastAPI must still enforce authz.
    op.execute(f'ALTER TABLE "{SCHEMA}"."candidate_media" ENABLE ROW LEVEL SECURITY')


def downgrade() -> None:
    op.drop_index(
        "ix_candidate_media_app_status_created",
        table_name="candidate_media",
        schema=SCHEMA,
    )
    op.drop_table("candidate_media", schema=SCHEMA)
