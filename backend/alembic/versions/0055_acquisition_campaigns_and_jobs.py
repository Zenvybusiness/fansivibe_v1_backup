"""AFC-10.1 — Persistent PostgreSQL-backed acquisition campaigns and jobs (DEC-085).

Revision ID: 0055_acquisition_orchestration
Revises: 0054b_appearance_asset_roles
Create Date: 2026-12-31

Note: downgrade() drops both new tables and is destructive for any stored campaign/job rows.
Approved strictly for repository implementation and disposable PostgreSQL 16 testing.
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision = "0055_acquisition_orchestration"
down_revision = "0054b_appearance_asset_roles"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "acquisition_campaigns",
        sa.Column("id", sa.Uuid(), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("campaign_code", sa.Text(), nullable=False, unique=True),
        sa.Column("status", sa.Text(), nullable=False, server_default=sa.text("'pending'")),
        sa.Column("content_family", sa.Text(), nullable=False, server_default=sa.text("'A'")),
        sa.Column("primary_category", sa.Text(), nullable=False),
        sa.Column("primary_subcategory", sa.Text(), nullable=True),
        sa.Column("target_quantity", sa.Integer(), nullable=False),
        sa.Column("budget_min", sa.Numeric(12, 2), nullable=True),
        sa.Column("budget_max", sa.Numeric(12, 2), nullable=True),
        sa.Column("source_id", sa.Text(), nullable=False),
        sa.Column("source_authorization_ref", sa.Text(), nullable=True),
        sa.Column("automation_mode", sa.Text(), nullable=False, server_default=sa.text("'mode_2'")),
        sa.Column("constraints_json", postgresql.JSONB(), nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column("priority", sa.Integer(), nullable=False, server_default=sa.text("100")),
        sa.Column("created_by", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint(
            "status IN ('pending','queued','running','paused','awaiting_source_authorization',"
            "'completed','failed','cancelled','blocked')",
            name="ck_acq_campaigns_status",
        ),
        sa.CheckConstraint("target_quantity > 0", name="ck_acq_campaigns_target_qty_pos"),
        sa.CheckConstraint("automation_mode IN ('mode_1','mode_2')", name="ck_acq_campaigns_mode"),
    )
    op.create_index(
        "ix_acq_campaigns_status_prio",
        "acquisition_campaigns",
        ["status", "priority", "created_at"],
    )

    op.create_table(
        "acquisition_jobs",
        sa.Column("id", sa.Uuid(), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column(
            "campaign_id",
            sa.Uuid(),
            sa.ForeignKey("acquisition_campaigns.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("idempotency_key", sa.Text(), nullable=False, unique=True),
        sa.Column("source_id", sa.Text(), nullable=False),
        sa.Column("source_product_id", sa.Text(), nullable=True),
        sa.Column("status", sa.Text(), nullable=False, server_default=sa.text("'pending'")),
        sa.Column("checkpoint_stage", sa.Text(), nullable=False, server_default=sa.text("'planned'")),
        sa.Column("attempt_count", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("max_attempts", sa.Integer(), nullable=False, server_default=sa.text("3")),
        sa.Column("next_retry_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("is_permanent_failure", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("last_error_code", sa.Text(), nullable=True),
        sa.Column("last_error_summary", sa.Text(), nullable=True),
        sa.Column("lease_owner", sa.Text(), nullable=True),
        sa.Column("lease_token", sa.Uuid(), nullable=True),
        sa.Column("lease_expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "catalogue_entry_id",
            sa.Uuid(),
            sa.ForeignKey("catalogue_entries.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("payload_json", postgresql.JSONB(), nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint(
            "status IN ('pending','queued','running','paused','retry_scheduled',"
            "'awaiting_evidence','awaiting_source_authorization','awaiting_founder_review',"
            "'completed','failed','cancelled','blocked')",
            name="ck_acq_jobs_status",
        ),
        sa.CheckConstraint(
            "checkpoint_stage IN ('planned','acquired','visual_checked','identity_resolved',"
            "'enriched','quality_assessed','draft_saved','reviewed')",
            name="ck_acq_jobs_checkpoint",
        ),
        sa.CheckConstraint("attempt_count >= 0", name="ck_acq_jobs_attempt_nonneg"),
        sa.CheckConstraint("max_attempts >= 1", name="ck_acq_jobs_max_attempt_pos"),
        sa.CheckConstraint(
            "last_error_summary IS NULL OR char_length(last_error_summary) <= 2000",
            name="ck_acq_jobs_err_len",
        ),
    )
    op.create_index("ix_acq_jobs_campaign_status", "acquisition_jobs", ["campaign_id", "status"])
    op.create_index(
        "ix_acq_jobs_claimable",
        "acquisition_jobs",
        ["status", "next_retry_at", "lease_expires_at"],
    )


def downgrade() -> None:
    # Destructive rollback: drops all stored campaign and job rows.
    op.drop_index("ix_acq_jobs_claimable", table_name="acquisition_jobs")
    op.drop_index("ix_acq_jobs_campaign_status", table_name="acquisition_jobs")
    op.drop_table("acquisition_jobs")
    op.drop_index("ix_acq_campaigns_status_prio", table_name="acquisition_campaigns")
    op.drop_table("acquisition_campaigns")
