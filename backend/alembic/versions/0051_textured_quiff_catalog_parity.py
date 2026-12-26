"""Align seeded textured_quiff reasons with backend/app/data/catalog.py.

Revision ID: 0051
Revises: 0050
Create Date: 2026-12-26

Removes two legacy hardcoded personalization strings from the seeded
`looks` row for `textured_quiff` (migration 0001) so DB content matches
the authoritative catalog definition without altering historical 0001.
"""

from __future__ import annotations

import json

from alembic import op
import sqlalchemy as sa


revision = "0051"
down_revision = "0050"
branch_labels = None
depends_on = None

_CODE = "textured_quiff"
_CANONICAL_REASONS = [
    "Oval face shapes benefit from volume on top, which the quiff provides naturally",
    "Textured finish softens the structured silhouette for a modern, approachable look",
]
_LEGACY_REASONS = [
    *_CANONICAL_REASONS,
    "Works exceptionally well with warm medium skin tones and adds contrast",
    "Aligns with your Modern Classic Style DNA for a cohesive appearance",
]


def _set_reasons(reasons: list[str]) -> None:
    op.execute(
        sa.text(
            "UPDATE looks "
            "SET payload = jsonb_set(payload, '{reasons}', CAST(:reasons AS jsonb), false) "
            "WHERE code = :code"
        ).bindparams(code=_CODE, reasons=json.dumps(reasons))
    )


def upgrade() -> None:
    _set_reasons(_CANONICAL_REASONS)


def downgrade() -> None:
    _set_reasons(_LEGACY_REASONS)
