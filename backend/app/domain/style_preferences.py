"""Explicit style preference values and their existing catalog vocabularies.

Stored under ``UserState.preferences.explicit_style_preferences`` as
``{wireField: [canonicalId, ...]}``. The canonical identifiers reuse the
existing FFO color and material schemas, published aesthetic and pattern
terms, the wardrobe category schema, and shared vibe identifiers.
"""

from collections.abc import Mapping
from dataclasses import dataclass
from functools import lru_cache
import json
from pathlib import Path

from app.api.errors import validation
from app.data.ffo.corpus import load_documents
from app.domain.services.vibe_mapping import vibe_labels

STORAGE_KEY = "explicit_style_preferences"
PAIRS = (
    ("preferredAesthetics", "dislikedAesthetics", "aesthetic"),
    ("preferredColors", "dislikedColors", "color"),
    ("preferredMaterials", "excludedMaterials", "material"),
)
# The learning pilot uses PAIRS. These groups are only owner-editable.
G4_PAIRS = (
    ("preferredPatterns", "dislikedPatterns", "pattern"),
    ("preferredGarmentCategories", "excludedGarmentCategories", "garment_category"),
)

FIELDS = tuple(
    field for positive, negative, _ in (*PAIRS, *G4_PAIRS)
    for field in (positive, negative)
)


@dataclass(frozen=True)
class ExplicitStylePreferences:
    """The ten explicit groups (E5A + G4) with unknown and explicitly-cleared kept apart.

    ``None`` means the owner never set the group. An empty tuple means the
    owner explicitly cleared it. Consumers must not fall back to legacy or
    cached values for a cleared group.
    """

    preferred_aesthetics: tuple[str, ...] | None = None
    disliked_aesthetics: tuple[str, ...] | None = None
    preferred_colors: tuple[str, ...] | None = None
    disliked_colors: tuple[str, ...] | None = None
    preferred_materials: tuple[str, ...] | None = None
    excluded_materials: tuple[str, ...] | None = None
    preferred_patterns: tuple[str, ...] | None = None
    disliked_patterns: tuple[str, ...] | None = None
    preferred_garment_categories: tuple[str, ...] | None = None
    excluded_garment_categories: tuple[str, ...] | None = None

    @classmethod
    def from_preferences(cls, preferences: object) -> "ExplicitStylePreferences":
        raw = preferences.get(STORAGE_KEY) if isinstance(preferences, Mapping) else None
        if not isinstance(raw, Mapping):
            return cls()

        def group(field: str) -> tuple[str, ...] | None:
            values = raw.get(field)
            if not isinstance(values, list):
                return None
            seen: set[str] = set()
            cleaned: list[str] = []
            for value in values:
                if isinstance(value, str):
                    canonical = value.strip().lower()
                    if canonical and canonical not in seen:
                        seen.add(canonical)
                        cleaned.append(canonical)
            return tuple(cleaned)

        return cls(
            preferred_aesthetics=group("preferredAesthetics"),
            disliked_aesthetics=group("dislikedAesthetics"),
            preferred_colors=group("preferredColors"),
            disliked_colors=group("dislikedColors"),
            preferred_materials=group("preferredMaterials"),
            excluded_materials=group("excludedMaterials"),
            preferred_patterns=group("preferredPatterns"),
            disliked_patterns=group("dislikedPatterns"),
            preferred_garment_categories=group("preferredGarmentCategories"),
            excluded_garment_categories=group("excludedGarmentCategories"),
        )


@lru_cache(maxsize=1)
def catalog() -> dict[str, dict[str, str]]:
    schemas = Path(__file__).resolve().parents[1] / "data" / "ffo" / "schemas"
    choices = {}
    for kind in ("color", "material"):
        codes = json.loads((schemas / f"{kind}.schema.json").read_text())["x-canonical-codes"]
        choices[kind] = {code: code.replace("_", " ").title() for code in codes}
    documents = load_documents()
    for kind in ("aesthetic", "pattern"):
        choices[kind] = {
            doc["canonical_id"]: doc["canonical_id"].replace("-", " ").title()
            for doc in documents
            if doc["doc_type"] == "term" and doc["entity_kind"] == kind
            and doc["status"] == "published"
        }
    wardrobe = json.loads((schemas / "wardrobe_item.schema.json").read_text())
    choices["garment_category"] = {
        code: code.replace("_", " ").title()
        for code in wardrobe["properties"]["category"]["enum"]
    }
    choices["aesthetic"].update(vibe_labels())
    return {
        field: dict(sorted(choices[kind].items()))
        for positive, negative, kind in (*PAIRS, *G4_PAIRS)
        for field in (positive, negative)
    }


def merge_preferences(current: object, patch: dict) -> dict[str, list[str]]:
    """Merge one sparse patch into the stored preference object.

    Omitted fields keep their stored values. ``None`` and ``[]`` clear the
    selected collection. Values are trimmed, lower-cased, deduplicated and
    sorted. Contradictions are checked against the merged result so a value
    can be moved between groups in one update but never held by both.
    """
    options = catalog()
    result = dict(current) if isinstance(current, dict) else {}
    errors = []
    for field, values in patch.items():
        allowed = options.get(field)
        if allowed is None:
            errors.append({"field": f"stylePreferences.{field}", "error": "Unknown preference"})
            continue
        if values is None:
            values = []
        if not isinstance(values, list):
            errors.append({"field": f"stylePreferences.{field}",
                           "error": "Use a list of supported catalog identifiers"})
            continue
        if any(not isinstance(value, str) for value in values):
            errors.append({"field": f"stylePreferences.{field}",
                           "error": "Use supported catalog identifiers"})
            continue
        canonical = sorted({value.strip().lower() for value in values})
        if not set(canonical) <= allowed.keys():
            errors.append({"field": f"stylePreferences.{field}",
                           "error": "Use supported catalog identifiers"})
            continue
        result[field] = canonical
    if errors:
        raise validation(errors)
    for positive, negative, _ in (*PAIRS, *G4_PAIRS):
        positive_values = result.get(positive)
        negative_values = result.get(negative)
        overlap = (
            set(positive_values) & set(negative_values)
            if isinstance(positive_values, list) and isinstance(negative_values, list)
            else set()
        )
        if overlap:
            errors.append({"field": f"stylePreferences.{negative}",
                           "error": f"Remove conflicting selections: {', '.join(sorted(overlap))}"})
    if errors:
        raise validation(errors)
    return result
