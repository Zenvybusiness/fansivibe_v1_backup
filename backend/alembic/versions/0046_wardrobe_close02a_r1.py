"""WD-CLOSE-02A-R1: wardrobe reference data and metadata columns.

Revision ID: 0046
Revises: 0045
Create Date: 2026-12-21

Adds the founder-approved canonical reference rows (brown colour, one-piece
category) and two nullable metadata columns on ``wardrobe_items``:
``attributes`` (versioned garment attribute envelope) and
``secondary_categories`` (overlapping classification membership).

Structural constraints validate only the envelope shape. Attribute keys,
source semantics, value types and confidence ranges are validated by the
application trust boundary (``app.domain.garment_attributes`` and the API
schemas).

Downgrade refuses to drop populated metadata: rollback must never silently
destroy customer attributes or classifications. Reference rows are removed
only when no garment references them.

Not executed in this Windows batch.
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0046"
down_revision = "0045"
branch_labels = None
depends_on = None

_ATTR_CHECK = (
    "attributes IS NULL OR (jsonb_typeof(attributes) = 'object' "
    "AND attributes->>'version' = '1')"
)
_SECONDARY_CHECK = (
    "secondary_categories IS NULL OR "
    "(jsonb_typeof(secondary_categories) = 'array' "
    "AND jsonb_array_length(secondary_categories) <= 5)"
)


def _count(sql: str) -> int:
    return int(op.get_bind().execute(sa.text(sql)).scalar_one())


def upgrade() -> None:
    # Additive reference data. Existing colours/categories and every existing
    # garment row are untouched; tan is never rewritten as brown.
    op.execute(
        "INSERT INTO colors (code, label, sort_order, active) "
        "VALUES ('brown', 'Brown', 0, true) "
        "ON CONFLICT (code) DO NOTHING"
    )
    op.execute(
        "INSERT INTO wardrobe_categories (code, label, sort_order, active) "
        "VALUES ('one_piece', 'One-piece', 0, true) "
        "ON CONFLICT (code) DO NOTHING"
    )

    op.add_column(
        "wardrobe_items",
        sa.Column(
            "attributes",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=True,
        ),
    )
    op.add_column(
        "wardrobe_items",
        sa.Column(
            "secondary_categories",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=True,
        ),
    )
    op.create_check_constraint(
        "ck_wardrobe_items_attributes_v1", "wardrobe_items", _ATTR_CHECK
    )
    op.create_check_constraint(
        "ck_wardrobe_items_secondary_categories",
        "wardrobe_items",
        _SECONDARY_CHECK,
    )


def downgrade() -> None:
    populated = _count(
        "SELECT count(*) FROM wardrobe_items WHERE attributes IS NOT NULL"
    )
    if populated:
        raise RuntimeError(
            "Refusing to drop wardrobe_items.attributes: "
            f"{populated} row(s) contain persisted garment attributes. "
            "Export them first (for example "
            "COPY (SELECT id, attributes FROM wardrobe_items "
            "WHERE attributes IS NOT NULL) TO STDOUT), or explicitly clear "
            "them, before downgrading. The migration transaction is rolled "
            "back; no data was dropped."
        )
    classified = _count(
        "SELECT count(*) FROM wardrobe_items "
        "WHERE secondary_categories IS NOT NULL"
    )
    if classified:
        raise RuntimeError(
            "Refusing to drop wardrobe_items.secondary_categories: "
            f"{classified} row(s) contain classification membership. "
            "Export or explicitly clear them before downgrading."
        )
    brown_refs = _count(
        "SELECT count(*) FROM wardrobe_items WHERE color_id = 'brown'"
    )
    if brown_refs:
        raise RuntimeError(
            "Refusing to delete the brown colour: "
            f"{brown_refs} garment(s) still reference it. Reassign them "
            "explicitly (never silently to tan) before downgrading."
        )
    one_piece_refs = _count(
        "SELECT count(*) FROM wardrobe_items WHERE category_id = 'one_piece'"
    )
    if one_piece_refs:
        raise RuntimeError(
            "Refusing to delete the one-piece category: "
            f"{one_piece_refs} garment(s) still reference it. Reclassify "
            "them explicitly before downgrading."
        )

    op.drop_constraint(
        "ck_wardrobe_items_secondary_categories",
        "wardrobe_items",
        type_="check",
    )
    op.drop_constraint(
        "ck_wardrobe_items_attributes_v1", "wardrobe_items", type_="check"
    )
    op.drop_column("wardrobe_items", "secondary_categories")
    op.drop_column("wardrobe_items", "attributes")
    op.execute("DELETE FROM colors WHERE code = 'brown'")
    op.execute("DELETE FROM wardrobe_categories WHERE code = 'one_piece'")
