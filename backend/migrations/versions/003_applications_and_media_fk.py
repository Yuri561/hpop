"""Create hpop.applications table, add FK from candidate_media, and add RLS policies.

Revision ID: 003
Revises: 002
Create Date: 2026-12-21
"""
from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from config.config import settings

revision: str = "003"
down_revision: str | Sequence[str] | None = "002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

SCHEMA = settings.database_schema


def upgrade() -> None:
    op.create_table(
        "applications",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("candidate_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("owner_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "competition_year",
            sa.Integer(),
            server_default=sa.text("2027"),
            nullable=False,
        ),
        sa.Column(
            "status",
            sa.String(length=32),
            server_default=sa.text("'draft'"),
            nullable=False,
        ),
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
            "status IN ('draft', 'submitted', 'under_review', 'accepted', 'rejected', 'withdrawn')",
            name=op.f("ck_applications_valid_status"),
        ),
        sa.ForeignKeyConstraint(
            ["candidate_id"],
            [f"{SCHEMA}.candidates.id"],
            name=op.f("fk_applications_candidate_id_candidates"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_applications")),
        sa.UniqueConstraint(
            "candidate_id",
            "competition_year",
            name="uq_applications_candidate_year",
        ),
        schema=SCHEMA,
    )
    op.create_index(
        "ix_applications_owner_id",
        "applications",
        ["owner_id"],
        unique=False,
        schema=SCHEMA,
    )

    op.create_foreign_key(
        op.f("fk_candidate_media_application_id_applications"),
        "candidate_media",
        "applications",
        ["application_id"],
        ["id"],
        source_schema=SCHEMA,
        referent_schema=SCHEMA,
        ondelete="CASCADE",
    )

    # Enable RLS on applications and add owner-scoped policies (defense in depth).
    # Note: privileged service-role keys bypass RLS, so FastAPI also enforces authz.
    op.execute(f'ALTER TABLE "{SCHEMA}"."applications" ENABLE ROW LEVEL SECURITY')
    op.execute(
        f'''
        CREATE POLICY "applications_owner_select"
        ON "{SCHEMA}"."applications"
        FOR SELECT
        USING (owner_id = auth.uid())
        '''
    )
    op.execute(
        f'''
        CREATE POLICY "applications_owner_insert"
        ON "{SCHEMA}"."applications"
        FOR INSERT
        WITH CHECK (owner_id = auth.uid())
        '''
    )
    op.execute(
        f'''
        CREATE POLICY "applications_owner_update"
        ON "{SCHEMA}"."applications"
        FOR UPDATE
        USING (owner_id = auth.uid())
        WITH CHECK (owner_id = auth.uid())
        '''
    )

    op.execute(
        f'''
        CREATE POLICY "candidate_media_owner_select"
        ON "{SCHEMA}"."candidate_media"
        FOR SELECT
        USING (
            EXISTS (
                SELECT 1 FROM "{SCHEMA}"."applications" a
                WHERE a.id = candidate_media.application_id
                  AND a.owner_id = auth.uid()
            )
        )
        '''
    )
    op.execute(
        f'''
        CREATE POLICY "candidate_media_owner_insert"
        ON "{SCHEMA}"."candidate_media"
        FOR INSERT
        WITH CHECK (
            EXISTS (
                SELECT 1 FROM "{SCHEMA}"."applications" a
                WHERE a.id = candidate_media.application_id
                  AND a.owner_id = auth.uid()
            )
        )
        '''
    )
    op.execute(
        f'''
        CREATE POLICY "candidate_media_owner_update"
        ON "{SCHEMA}"."candidate_media"
        FOR UPDATE
        USING (
            EXISTS (
                SELECT 1 FROM "{SCHEMA}"."applications" a
                WHERE a.id = candidate_media.application_id
                  AND a.owner_id = auth.uid()
            )
        )
        WITH CHECK (
            EXISTS (
                SELECT 1 FROM "{SCHEMA}"."applications" a
                WHERE a.id = candidate_media.application_id
                  AND a.owner_id = auth.uid()
            )
        )
        '''
    )
    op.execute(
        f'''
        CREATE POLICY "candidate_media_owner_delete"
        ON "{SCHEMA}"."candidate_media"
        FOR DELETE
        USING (
            EXISTS (
                SELECT 1 FROM "{SCHEMA}"."applications" a
                WHERE a.id = candidate_media.application_id
                  AND a.owner_id = auth.uid()
            )
        )
        '''
    )


def downgrade() -> None:
    for policy_name in (
        "candidate_media_owner_delete",
        "candidate_media_owner_update",
        "candidate_media_owner_insert",
        "candidate_media_owner_select",
    ):
        op.execute(f'DROP POLICY IF EXISTS "{policy_name}" ON "{SCHEMA}"."candidate_media"')

    for policy_name in (
        "applications_owner_update",
        "applications_owner_insert",
        "applications_owner_select",
    ):
        op.execute(f'DROP POLICY IF EXISTS "{policy_name}" ON "{SCHEMA}"."applications"')

    op.drop_constraint(
        op.f("fk_candidate_media_application_id_applications"),
        "candidate_media",
        schema=SCHEMA,
        type_="foreignkey",
    )
    op.drop_index(
        "ix_applications_owner_id",
        table_name="applications",
        schema=SCHEMA,
    )
    op.drop_table("applications", schema=SCHEMA)
