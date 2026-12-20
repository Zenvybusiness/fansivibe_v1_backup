"""Customer-authored Style DNA detail fields stored in UserState preferences.

Values are free text with explicit limits: no appearance classification is
invented. A stored ``None`` is an intentional removal marker, distinct from a
key that was never set.
"""

from math import isfinite

from app.api.errors import validation

STORAGE_KEY = "style_dna_details"
TEXT_LIMITS = {
    "hairCondition": 200,
    "stylingBehaviour": 200,
    "changeTolerance": 200,
    "moustacheCharacteristics": 200,
    "eyeColour": 100,
    "groomingRoutine": 500,
    "haircarePractices": 500,
    "beardCarePractices": 500,
    "currentProducts": 500,
    "fitDifficulties": 500,
}
# Canonical numeric storage: weight is always kilograms.
NUMERIC_LIMITS = {"weightKg": (20.0, 400.0)}
FIELDS = (*TEXT_LIMITS, *NUMERIC_LIMITS)


def merge_details(current: object, patch: dict) -> dict:
    """Merge a sparse patch, keeping explicit removals as ``None``."""
    result = dict(current) if isinstance(current, dict) else {}
    errors: list[dict[str, str]] = []
    for field, value in patch.items():
        if field not in FIELDS:
            errors.append(
                {"field": f"styleDnaDetails.{field}", "error": "Unknown field"}
            )
            continue
        if field in NUMERIC_LIMITS:
            low, high = NUMERIC_LIMITS[field]
            if value is None:
                result[field] = None
            elif (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not isfinite(value)
                or not low <= value <= high
            ):
                errors.append(
                    {
                        "field": f"styleDnaDetails.{field}",
                        "error": f"must be a number between {low:g} and {high:g}",
                    }
                )
            else:
                result[field] = round(float(value), 2)
            continue
        if value is None:
            result[field] = None
            continue
        if not isinstance(value, str):
            errors.append(
                {
                    "field": f"styleDnaDetails.{field}",
                    "error": "must be a string or null to remove",
                }
            )
            continue
        clean = value.strip()
        if not clean:
            errors.append(
                {
                    "field": f"styleDnaDetails.{field}",
                    "error": "must not be blank; use null to remove",
                }
            )
            continue
        if len(clean) > TEXT_LIMITS[field]:
            errors.append(
                {
                    "field": f"styleDnaDetails.{field}",
                    "error": f"must be at most {TEXT_LIMITS[field]} characters",
                }
            )
            continue
        result[field] = clean
    if errors:
        raise validation(errors)
    return result
