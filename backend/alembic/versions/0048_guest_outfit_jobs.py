"""Expiring, token-owned guest outfit jobs with temporary private input bytes."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0048"
down_revision = "0047"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "guest_outfit_jobs",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("token_hash", sa.String(64), nullable=False),
        sa.Column("request_key", sa.String(100), nullable=False),
        sa.Column("content_hash", sa.String(64), nullable=False),
        sa.Column("content_type", sa.String(32), nullable=False),
        sa.Column("image_bytes", sa.LargeBinary(), nullable=True),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("result", postgresql.JSONB(), nullable=True),
        sa.Column("answers", postgresql.JSONB(), nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column("version", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("token_hash", "request_key", name="uq_guest_outfit_request"),
        sa.CheckConstraint("status IN ('pending', 'completed', 'failed')", name="ck_guest_outfit_status"),
    )
    op.create_index("ix_guest_outfit_expires", "guest_outfit_jobs", ["expires_at"])


def downgrade():
    bind = op.get_bind()
    if bind.execute(sa.text("SELECT 1 FROM guest_outfit_jobs LIMIT 1")).first():
        raise RuntimeError("Guest jobs must expire before downgrade.")
    op.drop_index("ix_guest_outfit_expires", table_name="guest_outfit_jobs")
    op.drop_table("guest_outfit_jobs")
