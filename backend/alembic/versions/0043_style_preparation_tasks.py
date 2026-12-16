"""Add owner-scoped style preparation tasks for H05.5-B Style Progress.

Revision ID: 0043
Revises: 0042
"""

import sqlalchemy as sa
from alembic import op

revision = "0043"
down_revision = "0042"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "style_preparation_tasks",
        sa.Column("id", sa.Uuid(), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("goal_id", sa.Uuid(), nullable=False),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("lifecycle_state", sa.Text(), nullable=False, server_default=sa.text("'active'")),
        sa.Column("is_completed", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("source", sa.Text(), nullable=False, server_default=sa.text("'user'")),
        sa.Column("linked_resource_id", sa.Text(), nullable=True),
        sa.Column("linked_resource_type", sa.Text(), nullable=True),
        sa.Column("linked_resource_revision", sa.Text(), nullable=True),
        sa.Column("sort_order", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("version", sa.Integer(), nullable=False, server_default=sa.text("1")),
        sa.Column("idempotency_key", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("char_length(btrim(title)) BETWEEN 1 AND 200", name="ck_style_prep_tasks_title_len"),
        sa.CheckConstraint("description IS NULL OR char_length(description) <= 500", name="ck_style_prep_tasks_desc_len"),
        sa.CheckConstraint("lifecycle_state IN ('active', 'archived')", name="ck_style_prep_tasks_lifecycle"),
        sa.CheckConstraint("source IN ('user', 'qualified_template')", name="ck_style_prep_tasks_source"),
        sa.CheckConstraint("sort_order >= 0", name="ck_style_prep_tasks_sort_order"),
        sa.CheckConstraint("version >= 1", name="ck_style_prep_tasks_version"),
        sa.CheckConstraint(
            "(is_completed = false AND completed_at IS NULL) OR (is_completed = true AND completed_at IS NOT NULL)",
            name="ck_style_prep_tasks_completed_at",
        ),
    )
    op.create_index(
        "ix_style_preparation_tasks_user_goal",
        "style_preparation_tasks",
        ["user_id", "goal_id", "sort_order"],
    )
    op.create_index(
        "uq_style_preparation_tasks_user_idempotency",
        "style_preparation_tasks",
        ["user_id", "idempotency_key"],
        unique=True,
        postgresql_where=sa.text("idempotency_key IS NOT NULL"),
    )


def downgrade() -> None:
    op.drop_index("uq_style_preparation_tasks_user_idempotency", table_name="style_preparation_tasks")
    op.drop_index("ix_style_preparation_tasks_user_goal", table_name="style_preparation_tasks")
    op.drop_table("style_preparation_tasks")
