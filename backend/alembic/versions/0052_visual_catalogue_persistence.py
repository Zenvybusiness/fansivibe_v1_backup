"""Add visual_items, visual_assets, and visual_provenance tables.

Revision ID: 0052
Revises: 0051
Create Date: 2026-12-27

Creates production persistence tables for curated visual catalogue assets.
Does not seed or publish any records.
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision = "0052"
down_revision = "0051"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "visual_items",
        sa.Column(
            "id",
            sa.Uuid(),
            primary_key=True,
            nullable=False,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column("provider", sa.Text(), nullable=False),
        sa.Column("provider_asset_id", sa.Text(), nullable=False),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column(
            "categories",
            sa.JSON().with_variant(postgresql.JSONB(), "postgresql"),
            nullable=False,
        ),
        sa.Column(
            "tags",
            sa.JSON().with_variant(postgresql.JSONB(), "postgresql"),
            nullable=False,
        ),
        sa.Column("creator", sa.Text(), nullable=False),
        sa.Column("quality_score", sa.Integer(), nullable=False),
        sa.Column(
            "review_status",
            sa.Text(),
            nullable=False,
            server_default=sa.text("'pending_review'"),
        ),
        sa.Column(
            "publication_status",
            sa.Text(),
            nullable=False,
            server_default=sa.text("'not_published'"),
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.UniqueConstraint(
            "provider", "provider_asset_id", name="uq_visual_items_provider_asset"
        ),
        sa.CheckConstraint(
            "review_status IN ('pending_review', 'approved', 'rejected', 'rights_check_required')",
            name="ck_visual_items_review_status",
        ),
        sa.CheckConstraint(
            "publication_status IN ('not_published', 'published', 'unpublished')",
            name="ck_visual_items_publication_status",
        ),
        sa.CheckConstraint(
            "quality_score >= 0", name="ck_visual_items_quality_score_nonneg"
        ),
    )
    op.create_index(
        "ix_visual_items_status",
        "visual_items",
        ["review_status", "publication_status"],
    )

    op.create_table(
        "visual_assets",
        sa.Column(
            "id",
            sa.Uuid(),
            primary_key=True,
            nullable=False,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column(
            "visual_item_id",
            sa.Uuid(),
            sa.ForeignKey("visual_items.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("object_key", sa.Text(), nullable=True),
        sa.Column("thumbnail_key", sa.Text(), nullable=True),
        sa.Column("content_type", sa.Text(), nullable=False),
        sa.Column(
            "byte_size",
            sa.Integer().with_variant(sa.BigInteger(), "postgresql"),
            nullable=False,
        ),
        sa.Column("checksum_sha256", sa.String(length=64), nullable=False),
        sa.Column(
            "storage_status",
            sa.Text(),
            nullable=False,
            server_default=sa.text("'not_stored'"),
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.UniqueConstraint("visual_item_id", name="uq_visual_assets_visual_item_id"),
        sa.UniqueConstraint("object_key", name="uq_visual_assets_object_key"),
        sa.CheckConstraint(
            "storage_status IN ('not_stored', 'available', 'failed', 'removed')",
            name="ck_visual_assets_storage_status",
        ),
        sa.CheckConstraint(
            "byte_size >= 0", name="ck_visual_assets_byte_size_nonneg"
        ),
    )
    op.create_index("ix_visual_assets_storage_status", "visual_assets", ["storage_status"])

    op.create_table(
        "visual_provenance",
        sa.Column(
            "id",
            sa.Uuid(),
            primary_key=True,
            nullable=False,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column(
            "visual_item_id",
            sa.Uuid(),
            sa.ForeignKey("visual_items.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("source_page_url", sa.Text(), nullable=False),
        sa.Column("provider", sa.Text(), nullable=False),
        sa.Column("license_label", sa.Text(), nullable=False),
        sa.Column("license_source_url", sa.Text(), nullable=False),
        sa.Column("attribution_text", sa.Text(), nullable=False),
        sa.Column("rights_status", sa.Text(), nullable=False),
        sa.Column("rights_notes", sa.Text(), nullable=True),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.UniqueConstraint(
            "visual_item_id", name="uq_visual_provenance_visual_item_id"
        ),
    )


def downgrade() -> None:
    op.drop_table("visual_provenance")
    op.drop_index("ix_visual_assets_storage_status", table_name="visual_assets")
    op.drop_table("visual_assets")
    op.drop_index("ix_visual_items_status", table_name="visual_items")
    op.drop_table("visual_items")
