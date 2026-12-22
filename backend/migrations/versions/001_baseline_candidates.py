"""Baseline hpop.candidates table.

Revision ID: 001
Revises:
Create Date: 2026-12-21

Note: On an existing Supabase database where hpop.candidates already exists,
mark this revision as applied instead of re-creating the table:
    python -m alembic stamp 001
"""
from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from config.config import settings

revision: str = "001"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

SCHEMA = settings.database_schema


def upgrade() -> None:
    op.create_table(
        "candidates",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("full_name", sa.String(length=150), nullable=False),
        sa.Column("age", sa.Integer(), nullable=False),
        sa.Column("gender", sa.String(length=50), nullable=True),
        sa.Column("city_commune", sa.String(length=100), nullable=False),
        sa.Column("talent_category", sa.String(length=50), nullable=False),
        sa.Column("height_cm", sa.Integer(), nullable=True),
        sa.Column("weight_kg", sa.Float(), nullable=True),
        sa.Column("talent_description", sa.Text(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint("age >= 12 AND age <= 25", name=op.f("ck_candidates_age_range")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_candidates")),
        schema=SCHEMA,
    )


def downgrade() -> None:
    op.drop_table("candidates", schema=SCHEMA)
