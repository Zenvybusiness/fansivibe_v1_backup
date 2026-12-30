"""Add nullable visual_assets.variant_id and product_match_candidates table (BHI-04 / WP-01).

Strictly minimal scope:
1. Nullable `visual_assets.variant_id` -> `product_variants.id` (ON DELETE SET NULL).
2. `product_match_candidates` table for uncertain cross-retailer matches awaiting founder review.
   Enforces uniqueness of pending review records per `(source_name, source_product_id, candidate_product_id)`.

Does NOT add optional retailer_offers columns or modify existing product data.
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0054"
down_revision = "0053"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "visual_assets",
        sa.Column(
            "variant_id",
            sa.Uuid(),
            sa.ForeignKey("product_variants.id", ondelete="SET NULL"),
            nullable=True,
        ),
    )
    op.create_index("ix_visual_assets_variant", "visual_assets", ["variant_id"])

    op.create_table(
        "product_match_candidates",
        sa.Column(
            "id",
            sa.Uuid(),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column("source_name", sa.Text(), nullable=False),
        sa.Column("source_product_id", sa.Text(), nullable=False),
        sa.Column(
            "candidate_product_id",
            sa.Uuid(),
            sa.ForeignKey("products.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "candidate_variant_id",
            sa.Uuid(),
            sa.ForeignKey("product_variants.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("match_status", sa.Text(), nullable=False),
        sa.Column("similarity_score", sa.Numeric(5, 4), nullable=False),
        sa.Column(
            "evidence_json",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column(
            "normalized_fields_json",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column(
            "conflict_reasons_json",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
        sa.Column(
            "review_status",
            sa.Text(),
            nullable=False,
            server_default=sa.text("'pending_review'"),
        ),
        sa.Column("reviewer_id", sa.Text(), nullable=True),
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
        sa.CheckConstraint(
            "match_status IN ('EXACT_MATCH','POSSIBLE_MATCH','SIMILAR_PRODUCT','NO_MATCH','CONFLICT')",
            name="ck_pmc_match_status",
        ),
        sa.CheckConstraint(
            "review_status IN ('pending_review','approved_exact','approved_similar','rejected')",
            name="ck_pmc_review_status",
        ),
        sa.CheckConstraint(
            "similarity_score >= 0 AND similarity_score <= 1",
            name="ck_pmc_similarity_range",
        ),
        sa.CheckConstraint(
            "char_length(source_name) BETWEEN 1 AND 100",
            name="ck_pmc_source_name_len",
        ),
        sa.CheckConstraint(
            "char_length(source_product_id) BETWEEN 1 AND 200",
            name="ck_pmc_source_product_id_len",
        ),
    )
    op.create_index("ix_pmc_review_status", "product_match_candidates", ["review_status", "created_at"])
    op.create_index("ix_pmc_candidate_product", "product_match_candidates", ["candidate_product_id"])
    op.create_index(
        "uq_pmc_pending_pair",
        "product_match_candidates",
        ["source_name", "source_product_id", "candidate_product_id"],
        unique=True,
        postgresql_where=sa.text("review_status = 'pending_review'"),
    )


def downgrade() -> None:
    op.drop_index("uq_pmc_pending_pair", table_name="product_match_candidates")
    op.drop_index("ix_pmc_candidate_product", table_name="product_match_candidates")
    op.drop_index("ix_pmc_review_status", table_name="product_match_candidates")
    op.drop_table("product_match_candidates")
    op.drop_index("ix_visual_assets_variant", table_name="visual_assets")
    op.drop_column("visual_assets", "variant_id")
