"""Add unified catalogue tables and extend visual_assets to 1:N (VC-03A).

Revision ID: 0053
Revises: 0052
Create Date: 2026-12-29

Additive, backward-compatible migration:
- Creates catalogue_import_batches, catalogue_entries,
  catalogue_knowledge_mappings, look_components, catalogue_revisions,
  catalogue_audit_events.
- Extends visual_assets with catalogue_entry_id, asset_role, sort_order,
  alt_text, collected_at and relaxes uq_visual_assets_visual_item_id so
  multiple images can attach to one entry without losing existing rows.
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0053"
down_revision = "0052"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "catalogue_import_batches",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False, server_default=sa.text("gen_random_uuid()")),
        sa.Column("source_filename", sa.Text(), nullable=False),
        sa.Column("file_sha256", sa.String(length=64), nullable=False),
        sa.Column("dry_run", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("status", sa.Text(), nullable=False, server_default=sa.text("'validated'")),
        sa.Column("actor_id", sa.Text(), nullable=False),
        sa.Column("report_json", sa.JSON().with_variant(postgresql.JSONB(), "postgresql"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_catalogue_import_batches_file_sha256", "catalogue_import_batches", ["file_sha256"])

    op.create_table(
        "catalogue_entries",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False, server_default=sa.text("gen_random_uuid()")),
        sa.Column("collection_code", sa.Text(), nullable=False),
        sa.Column("content_family", sa.String(length=1), nullable=False),
        sa.Column("primary_category", sa.Text(), nullable=False),
        sa.Column("primary_subcategory", sa.Text(), nullable=False),
        sa.Column("secondary_tags", sa.JSON().with_variant(postgresql.JSONB(), "postgresql"), nullable=False),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column("subtitle", sa.Text(), nullable=True),
        sa.Column("short_description", sa.Text(), nullable=False),
        sa.Column("surface_targets", sa.JSON().with_variant(postgresql.JSONB(), "postgresql"), nullable=False),
        sa.Column("source_layer", sa.Text(), nullable=False, server_default=sa.text("'editorial_judgment'")),
        sa.Column("review_status", sa.Text(), nullable=False, server_default=sa.text("'pending_review'")),
        sa.Column("publication_status", sa.Text(), nullable=False, server_default=sa.text("'not_published'")),
        sa.Column("version", sa.Integer(), nullable=False, server_default=sa.text("1")),
        sa.Column("extension_payload", sa.JSON().with_variant(postgresql.JSONB(), "postgresql"), nullable=False),
        sa.Column("target_product_id", sa.Uuid(), sa.ForeignKey("products.id", ondelete="SET NULL"), nullable=True),
        sa.Column("target_visual_item_id", sa.Uuid(), sa.ForeignKey("visual_items.id", ondelete="SET NULL"), nullable=True),
        sa.Column("target_look_code", sa.Text(), sa.ForeignKey("looks.code", ondelete="SET NULL"), nullable=True),
        sa.Column("import_batch_id", sa.Uuid(), sa.ForeignKey("catalogue_import_batches.id", ondelete="SET NULL"), nullable=True),
        sa.Column("created_by", sa.Text(), nullable=False),
        sa.Column("updated_by", sa.Text(), nullable=False),
        sa.Column("reviewed_by", sa.Text(), nullable=True),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("unpublished_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("collection_code", name="uq_catalogue_entries_collection_code"),
        sa.CheckConstraint("content_family IN ('A', 'B', 'C', 'D', 'E')", name="ck_catalogue_entries_family"),
        sa.CheckConstraint("review_status IN ('pending_review', 'approved', 'rejected', 'rights_check_required')", name="ck_catalogue_entries_review_status"),
        sa.CheckConstraint("publication_status IN ('not_published', 'published', 'unpublished', 'archived')", name="ck_catalogue_entries_publication_status"),
        sa.CheckConstraint("version >= 1", name="ck_catalogue_entries_version_pos"),
    )
    op.create_index(
        "ix_catalogue_entries_filter",
        "catalogue_entries",
        ["content_family", "primary_category", "publication_status", "review_status"],
    )

    op.create_table(
        "catalogue_knowledge_mappings",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False, server_default=sa.text("gen_random_uuid()")),
        sa.Column("entry_id", sa.Uuid(), sa.ForeignKey("catalogue_entries.id", ondelete="CASCADE"), nullable=False),
        sa.Column("canonical_doc_id", sa.Text(), nullable=False),
        sa.Column("mapping_role", sa.Text(), nullable=False, server_default=sa.text("'primary'")),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_by", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("entry_id", "canonical_doc_id", name="uq_catalogue_knowledge_mapping"),
    )
    op.create_index("ix_catalogue_knowledge_doc_id", "catalogue_knowledge_mappings", ["canonical_doc_id"])

    op.create_table(
        "look_components",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False, server_default=sa.text("gen_random_uuid()")),
        sa.Column("look_entry_id", sa.Uuid(), sa.ForeignKey("catalogue_entries.id", ondelete="CASCADE"), nullable=False),
        sa.Column("component_entry_id", sa.Uuid(), sa.ForeignKey("catalogue_entries.id", ondelete="SET NULL"), nullable=True),
        sa.Column("slot_name", sa.Text(), nullable=False),
        sa.Column("is_required", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("sort_order", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("placeholder_label", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("look_entry_id", "slot_name", "component_entry_id", name="uq_look_components_slot_entry"),
    )
    op.create_index("ix_look_components_look", "look_components", ["look_entry_id", "sort_order"])

    op.create_table(
        "catalogue_revisions",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False, server_default=sa.text("gen_random_uuid()")),
        sa.Column("entry_id", sa.Uuid(), sa.ForeignKey("catalogue_entries.id", ondelete="CASCADE"), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("action", sa.Text(), nullable=False),
        sa.Column("actor_id", sa.Text(), nullable=False),
        sa.Column("diff_summary", sa.Text(), nullable=False, server_default=sa.text("''")),
        sa.Column("snapshot_json", sa.JSON().with_variant(postgresql.JSONB(), "postgresql"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_catalogue_revisions_entry", "catalogue_revisions", ["entry_id", "version"])

    op.create_table(
        "catalogue_audit_events",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False, server_default=sa.text("gen_random_uuid()")),
        sa.Column("actor_id", sa.Text(), nullable=False),
        sa.Column("action", sa.Text(), nullable=False),
        sa.Column("target_type", sa.Text(), nullable=False),
        sa.Column("target_id", sa.Text(), nullable=False),
        sa.Column("details_json", sa.JSON().with_variant(postgresql.JSONB(), "postgresql"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_catalogue_audit_created", "catalogue_audit_events", ["created_at"])
    op.create_index("ix_catalogue_audit_target", "catalogue_audit_events", ["target_type", "target_id"])

    # Extend visual_assets backward-compatibly from 1:1 to 1:N.
    with op.batch_alter_table("visual_assets") as batch_op:
        batch_op.drop_constraint("uq_visual_assets_visual_item_id", type_="unique")
        batch_op.add_column(sa.Column("catalogue_entry_id", sa.Uuid(), nullable=True))
        batch_op.add_column(sa.Column("asset_role", sa.Text(), nullable=False, server_default=sa.text("'primary'")))
        batch_op.add_column(sa.Column("sort_order", sa.Integer(), nullable=False, server_default=sa.text("0")))
        batch_op.add_column(sa.Column("alt_text", sa.Text(), nullable=True))
        batch_op.add_column(sa.Column("collected_at", sa.DateTime(timezone=True), nullable=True))
        batch_op.create_foreign_key(
            "fk_visual_assets_catalogue_entry_id",
            "catalogue_entries",
            ["catalogue_entry_id"],
            ["id"],
            ondelete="SET NULL",
        )
        batch_op.create_index(
            "ix_visual_assets_catalogue_entry",
            ["catalogue_entry_id", "sort_order"],
        )


def downgrade() -> None:
    with op.batch_alter_table("visual_assets") as batch_op:
        batch_op.drop_index("ix_visual_assets_catalogue_entry")
        batch_op.drop_constraint("fk_visual_assets_catalogue_entry_id", type_="foreignkey")
        batch_op.drop_column("collected_at")
        batch_op.drop_column("alt_text")
        batch_op.drop_column("sort_order")
        batch_op.drop_column("asset_role")
        batch_op.drop_column("catalogue_entry_id")
        batch_op.create_unique_constraint("uq_visual_assets_visual_item_id", ["visual_item_id"])

    op.drop_index("ix_catalogue_audit_target", table_name="catalogue_audit_events")
    op.drop_index("ix_catalogue_audit_created", table_name="catalogue_audit_events")
    op.drop_table("catalogue_audit_events")
    op.drop_index("ix_catalogue_revisions_entry", table_name="catalogue_revisions")
    op.drop_table("catalogue_revisions")
    op.drop_index("ix_look_components_look", table_name="look_components")
    op.drop_table("look_components")
    op.drop_index("ix_catalogue_knowledge_doc_id", table_name="catalogue_knowledge_mappings")
    op.drop_table("catalogue_knowledge_mappings")
    op.drop_index("ix_catalogue_entries_filter", table_name="catalogue_entries")
    op.drop_table("catalogue_entries")
    op.drop_index("ix_catalogue_import_batches_file_sha256", table_name="catalogue_import_batches")
    op.drop_table("catalogue_import_batches")
