"""Store optional outfit stylist answers alongside immutable analysis runs."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0047"
down_revision = "0046"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "scan_stylist_context",
        sa.Column("run_id", sa.Uuid(), primary_key=True),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("answers", postgresql.JSONB(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.ForeignKeyConstraint(["user_id", "run_id"], ["analysis_runs.user_id", "analysis_runs.id"], ondelete="CASCADE"),
        sa.CheckConstraint("jsonb_typeof(answers) = 'object'", name="ck_scan_stylist_answers"),
        sa.CheckConstraint("version > 0", name="ck_scan_stylist_version"),
    )


def downgrade():
    bind = op.get_bind()
    if bind.execute(sa.text("SELECT 1 FROM scan_stylist_context LIMIT 1")).first():
        raise RuntimeError("Archive or remove scan stylist answers before downgrade.")
    op.drop_table("scan_stylist_context")
