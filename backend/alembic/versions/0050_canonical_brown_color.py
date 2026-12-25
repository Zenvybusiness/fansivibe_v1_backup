"""Add canonical 'brown' color to the colors reference table (P01-R10).

Additive only: preserves all 17 existing colors from migration 0005.
Downgrade removes 'brown' only if unreferenced by wardrobe items.
"""
from alembic import op

revision = "0050"
down_revision = "0049"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        "INSERT INTO colors (code, label, sort_order, active) "
        "VALUES ('brown', 'Brown', 0, true) "
        "ON CONFLICT (code) DO NOTHING"
    )


def downgrade() -> None:
    op.execute(
        "DELETE FROM colors "
        "WHERE code = 'brown' "
        "AND NOT EXISTS (SELECT 1 FROM wardrobe_items WHERE color_id = 'brown')"
    )
