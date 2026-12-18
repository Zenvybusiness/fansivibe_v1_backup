"""Add owner-scoped style_routines and style_routine_check_ins for H05.5-C.

Revision ID: 0044
Revises: 0043
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0044"
down_revision = "0043"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "style_routines",
        sa.Column("id", sa.Uuid(), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("goal_id", sa.Uuid(), nullable=True),
        sa.Column("linked_resource_id", sa.Text(), nullable=True),
        sa.Column("linked_resource_type", sa.Text(), nullable=True),
        sa.Column("linked_resource_revision", sa.Text(), nullable=True),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("domain", sa.Text(), nullable=False, server_default=sa.text("'general'")),
        sa.Column("source", sa.Text(), nullable=False, server_default=sa.text("'user'")),
        sa.Column("explicitly_accepted", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("lifecycle_state", sa.Text(), nullable=False, server_default=sa.text("'active'")),
        sa.Column("timezone", sa.Text(), nullable=False, server_default=sa.text("'UTC'")),
        sa.Column("current_schedule_revision", sa.Integer(), nullable=False, server_default=sa.text("1")),
        sa.Column(
            "schedule_revisions",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
        sa.Column(
            "pause_periods",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
        sa.Column("started_on", sa.Date(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False, server_default=sa.text("1")),
        sa.Column("idempotency_key", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("char_length(btrim(title)) BETWEEN 1 AND 200", name="ck_style_routines_title_len"),
        sa.CheckConstraint("description IS NULL OR char_length(description) <= 500", name="ck_style_routines_desc_len"),
        sa.CheckConstraint("lifecycle_state IN ('active', 'paused', 'archived')", name="ck_style_routines_lifecycle"),
        sa.CheckConstraint("source IN ('user', 'accepted_suggestion')", name="ck_style_routines_source"),
        sa.CheckConstraint("current_schedule_revision >= 1", name="ck_style_routines_sched_rev"),
        sa.CheckConstraint("version >= 1", name="ck_style_routines_version"),
        sa.UniqueConstraint("id", "user_id", name="uq_style_routines_id_user"),
    )
    op.create_index(
        "ix_style_routines_user_lifecycle",
        "style_routines",
        ["user_id", "lifecycle_state", "created_at"],
    )
    op.create_index(
        "uq_style_routines_user_idempotency",
        "style_routines",
        ["user_id", "idempotency_key"],
        unique=True,
        postgresql_where=sa.text("idempotency_key IS NOT NULL"),
    )

    op.create_table(
        "style_routine_check_ins",
        sa.Column("id", sa.Uuid(), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("routine_id", sa.Uuid(), sa.ForeignKey("style_routines.id", ondelete="CASCADE"), nullable=False),
        sa.Column("scheduled_date", sa.Date(), nullable=False),
        sa.Column("schedule_revision", sa.Integer(), nullable=False),
        sa.Column("status", sa.Text(), nullable=False, server_default=sa.text("'completed'")),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("corrected_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("correction_reason", sa.Text(), nullable=True),
        sa.Column("version", sa.Integer(), nullable=False, server_default=sa.text("1")),
        sa.Column("idempotency_key", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("status IN ('completed', 'undone')", name="ck_style_routine_checkins_status"),
        sa.CheckConstraint("schedule_revision >= 1", name="ck_style_routine_checkins_sched_rev"),
        sa.CheckConstraint("version >= 1", name="ck_style_routine_checkins_version"),
        sa.CheckConstraint(
            "correction_reason IS NULL OR char_length(correction_reason) <= 300",
            name="ck_style_routine_checkins_reason_len",
        ),
        sa.UniqueConstraint("user_id", "routine_id", "scheduled_date", name="uq_style_routine_checkins_period"),
        sa.ForeignKeyConstraint(
            ["routine_id", "user_id"],
            ["style_routines.id", "style_routines.user_id"],
            ondelete="CASCADE",
            name="fk_style_routine_checkins_routine_owner",
        ),
    )
    op.create_index(
        "ix_style_routine_checkins_routine_date",
        "style_routine_check_ins",
        ["user_id", "routine_id", "scheduled_date"],
    )
    op.create_index(
        "uq_style_routine_checkins_user_idempotency",
        "style_routine_check_ins",
        ["user_id", "idempotency_key"],
        unique=True,
        postgresql_where=sa.text("idempotency_key IS NOT NULL"),
    )


def downgrade() -> None:
    op.drop_index("uq_style_routine_checkins_user_idempotency", table_name="style_routine_check_ins")
    op.drop_index("ix_style_routine_checkins_routine_date", table_name="style_routine_check_ins")
    op.drop_table("style_routine_check_ins")
    op.drop_index("uq_style_routines_user_idempotency", table_name="style_routines")
    op.drop_index("ix_style_routines_user_lifecycle", table_name="style_routines")
    op.drop_table("style_routines")
