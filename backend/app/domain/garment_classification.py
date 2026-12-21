"""Garment classification rules (WD-CLOSE-02A-R1, DB-W03).

One physical garment has one stable identity and one authoritative primary
category. Secondary classifications describe overlapping membership for
exploration only; they never create a second garment and never grant outfit
composition eligibility (composition uses the primary category).
"""

from __future__ import annotations

CANONICAL_GARMENT_CATEGORIES = frozenset(
    {"tops", "bottoms", "one_piece", "outerwear", "footwear", "accessories"}
)
MAX_SECONDARY_CATEGORIES = 5


class ClassificationError(ValueError):
    """Raised when secondary classifications are invalid."""


def validate_secondary_categories(
    primary: str, secondary: list[str] | None
) -> list[str] | None:
    """Validate membership against the canonical eligible categories.

    Rejects unknown codes, duplicates and repetition of the primary category.
    Empty input normalizes to ``None`` (no membership).
    """
    if secondary is None:
        return None
    if not isinstance(secondary, list):
        raise ClassificationError("secondaryCategories must be a list or null")
    if len(secondary) > MAX_SECONDARY_CATEGORIES:
        raise ClassificationError(
            f"secondaryCategories supports at most {MAX_SECONDARY_CATEGORIES} entries"
        )
    normalized: list[str] = []
    for entry in secondary:
        if not isinstance(entry, str) or not entry.strip():
            raise ClassificationError("secondaryCategories entries must be strings")
        code = entry.strip().lower()
        if code not in CANONICAL_GARMENT_CATEGORIES:
            raise ClassificationError(f"unknown category: {code}")
        if code == primary:
            raise ClassificationError(
                "the primary category cannot also be a secondary classification"
            )
        if code in normalized:
            raise ClassificationError(f"duplicate classification: {code}")
        normalized.append(code)
    return normalized or None


def reconcile_primary_change(
    new_primary: str,
    secondary: list[str] | None,
    previous_primary: str | None = None,
) -> list[str] | None:
    """Keep membership consistent when the primary category changes.

    The new primary is removed from the secondary list; no category is added
    automatically (the previous primary is not inferred as a classification).
    """
    if secondary is None:
        return None
    remaining = [code for code in secondary if code != new_primary]
    return remaining or None
