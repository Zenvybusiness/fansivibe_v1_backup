"""Persist individual appearance gallery roles and pixel dimensions.

Revision ID: 0054b_appearance_asset_roles
Revises: 0054
Create Date: 2026-12-30
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa


revision = "0054b_appearance_asset_roles"
down_revision = "0054"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("visual_assets", sa.Column("view_role", sa.Text(), nullable=True))
    op.add_column("visual_assets", sa.Column("pixel_width", sa.Integer(), nullable=True))
    op.add_column("visual_assets", sa.Column("pixel_height", sa.Integer(), nullable=True))
    op.create_check_constraint(
        "ck_visual_assets_pixel_dimensions",
        "visual_assets",
        "(pixel_width IS NULL AND pixel_height IS NULL) OR "
        "(pixel_width > 0 AND pixel_height > 0)",
    )


def downgrade() -> None:
    op.drop_constraint("ck_visual_assets_pixel_dimensions", "visual_assets", type_="check")
    op.drop_column("visual_assets", "pixel_height")
    op.drop_column("visual_assets", "pixel_width")
    op.drop_column("visual_assets", "view_role")
