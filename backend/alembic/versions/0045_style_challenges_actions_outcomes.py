"""H05.5-D: style_challenges, style_real_world_actions, and style_outcome_records.

Revision ID: 0045
Revises: 0044
Create Date: 2026-12-15

Note: Prepared for founder/shared-contract owner review. Not executed without
explicit authorization.
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0045"
down_revision = "0044"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "style_challenges",
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("challenge_key", sa.Text(), nullable=False),
        sa.Column("challenge_revision", sa.Integer(), server_default=sa.text("1"), nullable=False),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column("domain", sa.Text(), nullable=False),
        sa.Column("status", sa.Text(), server_default=sa.text("'active'"), nullable=False),
        sa.Column("explicitly_accepted", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("goal_id", sa.Uuid(), nullable=True),
        sa.Column("linked_resource_id", sa.Text(), nullable=True),
        sa.Column("linked_resource_type", sa.Text(), nullable=True),
        sa.Column("linked_resource_revision", sa.Text(), nullable=True),
        sa.Column("activities_state", postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'[]'::jsonb"), nullable=False),
        sa.Column("progress_completed", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("progress_total", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("customer_confirmation_note", sa.Text(), nullable=True),
        sa.Column("accepted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("paused_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("withdrawn_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("version", sa.Integer(), server_default=sa.text("1"), nullable=False),
        sa.Column("idempotency_key", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.UniqueConstraint("id", "user_id", name="uq_style_challenges_id_user"),
        sa.CheckConstraint(
            "status IN ('suggested', 'active', 'paused', 'completed', 'withdrawn')",
            name="ck_style_challenges_status",
        ),
        sa.CheckConstraint("challenge_revision >= 1", name="ck_style_challenges_revision"),
        sa.CheckConstraint("progress_completed >= 0", name="ck_style_challenges_prog_done"),
        sa.CheckConstraint("progress_total >= progress_completed", name="ck_style_challenges_prog_total"),
        sa.CheckConstraint("version >= 1", name="ck_style_challenges_version"),
        sa.CheckConstraint(
            "status = 'suggested' OR status = 'withdrawn' OR explicitly_accepted = true",
            name="ck_style_challenges_explicit_accept",
        ),
    )
    op.create_index("ix_style_challenges_user_status", "style_challenges", ["user_id", "status", "created_at"])
    op.create_index(
        "uq_style_challenges_user_idempotency",
        "style_challenges",
        ["user_id", "idempotency_key"],
        unique=True,
        postgresql_where=sa.text("idempotency_key IS NOT NULL"),
    )

    op.create_table(
        "style_real_world_actions",
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("action_type", sa.Text(), nullable=False),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column("goal_id", sa.Uuid(), nullable=True),
        sa.Column("challenge_id", sa.Uuid(), nullable=True),
        sa.Column("decision_id", sa.Text(), nullable=True),
        sa.Column("linked_resource_id", sa.Text(), nullable=True),
        sa.Column("linked_resource_type", sa.Text(), nullable=True),
        sa.Column("linked_resource_revision", sa.Text(), nullable=True),
        sa.Column("occurred_on", sa.Date(), nullable=True),
        sa.Column("date_precision", sa.Text(), server_default=sa.text("'unknown'"), nullable=False),
        sa.Column("approximate_period", sa.Text(), nullable=True),
        sa.Column("explicitly_confirmed", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("source", sa.Text(), server_default=sa.text("'customer_reported'"), nullable=False),
        sa.Column("lifecycle_state", sa.Text(), server_default=sa.text("'active'"), nullable=False),
        sa.Column("correction_reason", sa.Text(), nullable=True),
        sa.Column("corrected_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("withdrawn_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("recorded_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("version", sa.Integer(), server_default=sa.text("1"), nullable=False),
        sa.Column("idempotency_key", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(
            ["challenge_id", "user_id"],
            ["style_challenges.id", "style_challenges.user_id"],
            name="fk_style_actions_challenge_owner",
        ),
        sa.UniqueConstraint("id", "user_id", name="uq_style_actions_id_user"),
        sa.CheckConstraint("char_length(btrim(title)) BETWEEN 1 AND 200", name="ck_style_actions_title_len"),
        sa.CheckConstraint(
            "action_type IN ('received_haircut', 'wore_selected_outfit', 'completed_occasion_prep', 'tried_grooming_change', 'used_new_outfit_combo', 'other_appearance_action')",
            name="ck_style_actions_type",
        ),
        sa.CheckConstraint(
            "date_precision IN ('exact', 'approximate', 'unknown')",
            name="ck_style_actions_date_precision",
        ),
        sa.CheckConstraint(
            "(date_precision = 'exact' AND occurred_on IS NOT NULL) OR (date_precision != 'exact' AND occurred_on IS NULL)",
            name="ck_style_actions_date_consistency",
        ),
        sa.CheckConstraint("explicitly_confirmed = true", name="ck_style_actions_confirmed"),
        sa.CheckConstraint("source = 'customer_reported'", name="ck_style_actions_source"),
        sa.CheckConstraint(
            "lifecycle_state IN ('active', 'corrected', 'withdrawn')",
            name="ck_style_actions_lifecycle",
        ),
        sa.CheckConstraint("version >= 1", name="ck_style_actions_version"),
    )
    op.create_index("ix_style_actions_user_lifecycle", "style_real_world_actions", ["user_id", "lifecycle_state", "recorded_at"])
    op.create_index(
        "uq_style_actions_user_idempotency",
        "style_real_world_actions",
        ["user_id", "idempotency_key"],
        unique=True,
        postgresql_where=sa.text("idempotency_key IS NOT NULL"),
    )

    op.create_table(
        "style_outcome_records",
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("action_id", sa.Uuid(), nullable=False),
        sa.Column("outcome", sa.Text(), nullable=False),
        sa.Column("feedback_note", sa.Text(), nullable=True),
        sa.Column("purpose", sa.Text(), server_default=sa.text("'personal_progress_reflection'"), nullable=False),
        sa.Column("provenance", sa.Text(), server_default=sa.text("'customer_reported'"), nullable=False),
        sa.Column("lifecycle_state", sa.Text(), server_default=sa.text("'active'"), nullable=False),
        sa.Column("correction_reason", sa.Text(), nullable=True),
        sa.Column("corrected_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("withdrawn_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("recorded_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("version", sa.Integer(), server_default=sa.text("1"), nullable=False),
        sa.Column("idempotency_key", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(
            ["action_id", "user_id"],
            ["style_real_world_actions.id", "style_real_world_actions.user_id"],
            ondelete="CASCADE",
            name="fk_style_outcomes_action_owner",
        ),
        sa.CheckConstraint(
            "outcome IN ('satisfied', 'partially_satisfied', 'unsatisfied', 'prefer_not_to_answer')",
            name="ck_style_outcomes_choice",
        ),
        sa.CheckConstraint(
            "feedback_note IS NULL OR char_length(feedback_note) <= 500",
            name="ck_style_outcomes_feedback_len",
        ),
        sa.CheckConstraint(
            "lifecycle_state IN ('active', 'corrected', 'withdrawn')",
            name="ck_style_outcomes_lifecycle",
        ),
        sa.CheckConstraint("version >= 1", name="ck_style_outcomes_version"),
    )
    op.create_index("ix_style_outcomes_user_action", "style_outcome_records", ["user_id", "action_id", "recorded_at"])
    op.create_index(
        "uq_style_outcomes_active_action",
        "style_outcome_records",
        ["user_id", "action_id"],
        unique=True,
        postgresql_where=sa.text("lifecycle_state != 'withdrawn'"),
    )
    op.create_index(
        "uq_style_outcomes_user_idempotency",
        "style_outcome_records",
        ["user_id", "idempotency_key"],
        unique=True,
        postgresql_where=sa.text("idempotency_key IS NOT NULL"),
    )


def downgrade() -> None:
    op.drop_index("uq_style_outcomes_user_idempotency", table_name="style_outcome_records")
    op.drop_index("uq_style_outcomes_active_action", table_name="style_outcome_records")
    op.drop_index("ix_style_outcomes_user_action", table_name="style_outcome_records")
    op.drop_table("style_outcome_records")

    op.drop_index("uq_style_actions_user_idempotency", table_name="style_real_world_actions")
    op.drop_index("ix_style_actions_user_lifecycle", table_name="style_real_world_actions")
    op.drop_table("style_real_world_actions")

    op.drop_index("uq_style_challenges_user_idempotency", table_name="style_challenges")
    op.drop_index("ix_style_challenges_user_status", table_name="style_challenges")
    op.drop_table("style_challenges")
