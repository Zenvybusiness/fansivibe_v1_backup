"""Add owner-scoped scalar attribute history. No backfill.

Revision ID: 0042
Revises: 0041
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "0042"
down_revision = "0041"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_unique_constraint("uq_analysis_runs_owner_id", "analysis_runs", ["user_id", "id"])
    op.create_table(
        "user_attribute_history",
        sa.Column("id", sa.Uuid(), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("attribute_key", sa.Text(), nullable=False),
        sa.Column("event_kind", sa.Text(), nullable=False),
        sa.Column("outcome", sa.Text(), nullable=False),
        sa.Column("reason_code", sa.Text()),
        sa.Column("previous_value", sa.Text()),
        sa.Column("candidate_value", sa.Text()),
        sa.Column("accepted_value", sa.Text()),
        sa.Column("evidence", JSONB(none_as_null=True)),
        sa.Column("source_run_id", sa.Uuid()),
        sa.Column("profile_version_before", sa.Integer(), nullable=False),
        sa.Column("profile_version_after", sa.Integer(), nullable=False),
        sa.Column("operation_key", sa.Uuid(), nullable=False),
        sa.Column("event_ordinal", sa.Integer(), nullable=False),
        sa.Column("recorded_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(
            ("user_id", "source_run_id"), ("analysis_runs.user_id", "analysis_runs.id"),
            name="fk_user_attribute_history_owner_run", ondelete="SET NULL (source_run_id)",
        ),
        sa.UniqueConstraint(
            "user_id", "operation_key", "event_ordinal", name="uq_user_attribute_history_operation",
        ),
        sa.CheckConstraint(
            "attribute_key IN ('face_shape', 'skin_tone', 'body_type', 'hair_type', "
            "'hair_density', 'style_type')",
            name="ck_user_attribute_history_attribute",
        ),
        sa.CheckConstraint(
            "(event_kind = 'clear' AND candidate_value IS NULL AND ( outcome = 'rejected' OR "
            '(previous_value IS NOT NULL AND accepted_value IS NULL) )) OR (event_kind <> '
            "'clear' AND ( outcome = 'rejected' OR ( candidate_value IS NOT NULL AND "
            'accepted_value IS NOT DISTINCT FROM candidate_value ) ))',
            name="ck_user_attribute_history_event_values",
        ),
        sa.CheckConstraint(
            "evidence IS NULL OR (jsonb_typeof(evidence) = 'object' AND evidence - "
            "ARRAY['source', 'status', 'confidence', 'observed_at', 'analysis_timestamp', "
            "'confirmed_by_user', 'confirmed_at', 'model_version', 'algorithm_version', "
            "'evidence_quality', 'limitations'] = '{}'::jsonb AND "
            "COALESCE(jsonb_typeof(evidence->'source'), 'null') IN ('null', 'string') AND "
            "COALESCE(jsonb_typeof(evidence->'status'), 'null') IN ('null', 'string') AND "
            "COALESCE(jsonb_typeof(evidence->'confidence'), 'null') IN ('null', 'number') AND "
            "COALESCE(jsonb_typeof(evidence->'observed_at'), 'null') IN ('null', 'string') AND "
            "COALESCE(jsonb_typeof(evidence->'analysis_timestamp'), 'null') IN ('null', "
            "'string') AND COALESCE(jsonb_typeof(evidence->'confirmed_by_user'), 'null') IN "
            "('null', 'boolean') AND COALESCE(jsonb_typeof(evidence->'confirmed_at'), 'null') "
            "IN ('null', 'string') AND COALESCE(jsonb_typeof(evidence->'model_version'), "
            "'null') IN ('null', 'string') AND "
            "COALESCE(jsonb_typeof(evidence->'algorithm_version'), 'null') IN ('null', "
            "'string') AND COALESCE(jsonb_typeof(evidence->'evidence_quality'), 'null') IN "
            "('null', 'string') AND COALESCE(jsonb_typeof(evidence->'limitations'), 'null') IN "
            "('null', 'array') AND (evidence->>'source' IS NULL OR evidence->>'source' ~ "
            "'^[A-Za-z0-9][A-Za-z0-9_.:+-]{0,79}$') AND (evidence->>'model_version' IS NULL OR "
            "evidence->>'model_version' ~ '^[A-Za-z0-9][A-Za-z0-9_.:+-]{0,79}$') AND "
            "(evidence->>'algorithm_version' IS NULL OR evidence->>'algorithm_version' ~ "
            "'^[A-Za-z0-9][A-Za-z0-9_.:+-]{0,79}$') AND (evidence->>'status' IS NULL OR "
            "evidence->>'status' IN ('confirmed', 'estimated', 'inferred', "
            "'insufficient_evidence', 'outdated', 'unknown')) AND "
            "(evidence->>'evidence_quality' IS NULL OR evidence->>'evidence_quality' IN "
            "('high', 'limited', 'moderate', 'poor', 'unknown')) AND (evidence->>'observed_at' "
            "IS NULL OR (evidence->>'observed_at' ~ "
            "'^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}([.][0-9]{1,6})?(Z|[+-][0-9]{2}:[0-9]{2})$' "
            "AND pg_input_is_valid(evidence->>'observed_at', 'timestamp with time zone'))) AND "
            "(evidence->>'analysis_timestamp' IS NULL OR (evidence->>'analysis_timestamp' ~ "
            "'^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}([.][0-9]{1,6})?(Z|[+-][0-9]{2}:[0-9]{2})$' "
            "AND pg_input_is_valid(evidence->>'analysis_timestamp', 'timestamp with time "
            "zone'))) AND (evidence->>'confirmed_at' IS NULL OR (evidence->>'confirmed_at' ~ "
            "'^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}([.][0-9]{1,6})?(Z|[+-][0-9]{2}:[0-9]{2})$' "
            "AND pg_input_is_valid(evidence->>'confirmed_at', 'timestamp with time zone'))) AND "
            "(evidence->>'confirmed_at' IS NULL OR evidence->'confirmed_by_user' IS NOT "
            "DISTINCT FROM 'true'::jsonb) AND COALESCE(jsonb_typeof(evidence->'limitations'), "
            "'array') = 'array' AND (evidence->>'confidence' IS NULL OR (evidence->'confidence' "
            ">= '0'::jsonb AND evidence->'confidence' <= '1'::jsonb)) AND "
            "(evidence->>'limitations' IS NULL OR evidence->'limitations' <@ "
            "to_jsonb(ARRAY['lighting', 'pose', 'occlusion', 'image_quality', "
            "'uncalibrated_confidence', 'experimental'])))",
            name="ck_user_attribute_history_evidence",
        ),
        sa.CheckConstraint(
            "event_kind IN ('observation', 'submission', 'correction', 'confirmation', 'clear', "
            "'reprocessing')",
            name="ck_user_attribute_history_kind",
        ),
        sa.CheckConstraint(
            'event_ordinal >= 0',
            name="ck_user_attribute_history_ordinal",
        ),
        sa.CheckConstraint(
            "outcome IN ('accepted', 'rejected')",
            name="ck_user_attribute_history_outcome",
        ),
        sa.CheckConstraint(
            "reason_code IN ('user_protected', 'lower_confidence', 'insufficient_evidence', "
            "'superseded')",
            name="ck_user_attribute_history_reason",
        ),
        sa.CheckConstraint(
            "(outcome = 'rejected' AND accepted_value IS NOT DISTINCT FROM previous_value AND "
            "profile_version_after = profile_version_before) OR (outcome = 'accepted' AND ( "
            'accepted_value IS NOT DISTINCT FROM previous_value OR profile_version_after > '
            'profile_version_before ))',
            name="ck_user_attribute_history_reconciliation",
        ),
        sa.CheckConstraint(
            'profile_version_before >= 0 AND profile_version_after >= profile_version_before',
            name="ck_user_attribute_history_versions",
        ),
    )
    op.create_index(
        "ix_user_attribute_history_timeline", "user_attribute_history",
        ["user_id", "attribute_key", "recorded_at", "id"],
    )
    op.create_index(
        "ix_user_attribute_history_owner_run", "user_attribute_history",
        ["user_id", "source_run_id"], postgresql_where=sa.text("source_run_id IS NOT NULL"),
    )


def downgrade() -> None:
    # History is intentionally dropped. This is not a lossless production rollback.
    op.drop_table("user_attribute_history")
    op.drop_constraint("uq_analysis_runs_owner_id", "analysis_runs", type_="unique")
