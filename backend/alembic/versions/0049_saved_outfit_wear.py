"""Add nullable saved-look attribution to the wear-group ledger (OUT-03)."""
from alembic import op
import sqlalchemy as sa

revision = "0049"
down_revision = "0048"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "wardrobe_wear_groups",
        sa.Column("saved_look_id", sa.Uuid(), nullable=True),
    )
    op.create_foreign_key(
        "fk_wardrobe_wear_groups_saved_look",
        "wardrobe_wear_groups",
        "saved_looks",
        ["saved_look_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_index(
        "ix_wardrobe_wear_groups_user_saved_look_worn_at",
        "wardrobe_wear_groups",
        ["user_id", "saved_look_id", "worn_at"],
    )


def downgrade():
    bind = op.get_bind()
    if bind.execute(
        sa.text(
            "SELECT 1 FROM wardrobe_wear_groups "
            "WHERE saved_look_id IS NOT NULL LIMIT 1"
        )
    ).first():
        raise RuntimeError(
            "Populated saved-outfit wear links must be cleared before downgrade."
        )
    op.drop_index(
        "ix_wardrobe_wear_groups_user_saved_look_worn_at",
        table_name="wardrobe_wear_groups",
    )
    op.drop_constraint(
        "fk_wardrobe_wear_groups_saved_look",
        "wardrobe_wear_groups",
        type_="foreignkey",
    )
    op.drop_column("wardrobe_wear_groups", "saved_look_id")
