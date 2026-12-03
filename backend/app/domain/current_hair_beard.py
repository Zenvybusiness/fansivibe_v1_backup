"""Manual current-appearance fields, independent of recommendation inputs."""

from datetime import datetime, timezone
from typing import Any

from app.api.errors import validation
from app.domain.skin_body_profile import MEASUREMENTS, positive_cm

COLORS = (
    "black", "dark_brown", "brown", "light_brown", "blonde", "red",
    "gray", "white", "multicolor", "other",
)
FIELDS = {
    "hairTexture": "hair_texture",
    "hairLengthCategory": "hair_length_category",
    "hairCoveragePattern": "hair_coverage_pattern",
    "hairGrowthDirection": "hair_growth_direction",
    "cowlickPresent": "cowlick_present",
    "hairLengthCm": "hair_length_cm",
    "hairColor": "hair_color",
    "hairlineBoundaryShape": "hairline_boundary_shape",
    "foreheadHeightCategory": "forehead_height_category",
    "jawlineShape": "jawline_shape",
    "chinShape": "chin_shape",
    "cheekboneProminence": "cheekbone_prominence",
    "currentHairstyleId": "current_hairstyle_id",
    "beardPresent": "beard_present",
    "currentBeardStyleId": "current_beard_style_id",
    "beardCoveragePattern": "beard_coverage_pattern",
    "beardGrowthDirection": "beard_growth_direction",
    "beardLengthCm": "beard_length_cm",
    "beardDensity": "beard_density",
    "beardColor": "beard_color",
    "beardLengthCategory": "beard_length_category",
}
DB_TO_WIRE = {db: wire for wire, db in FIELDS.items()}
CHOICES = {
    "hairTexture": ("fine", "medium", "coarse"),
    "hairLengthCategory": ("very_short", "short", "medium", "long", "very_long"),
    "hairCoveragePattern": (
        "even", "front_less_dense", "crown_less_dense",
        "temples_less_dense", "multiple_areas_less_dense", "other",
    ),
    "hairGrowthDirection": ("forward", "backward", "sideways", "mixed", "other"),
    "hairColor": COLORS,
    "hairlineBoundaryShape": ("straight", "rounded", "m_shaped", "other"),
    "foreheadHeightCategory": ("short", "medium", "tall"),
    "jawlineShape": ("rounded", "angular", "tapered", "other"),
    "chinShape": ("rounded", "pointed", "square", "other"),
    "cheekboneProminence": ("low", "moderate", "high"),
    "beardCoveragePattern": (
        "even", "patchy", "cheeks_less_dense",
        "chin_less_dense", "moustache_less_dense", "other",
    ),
    "beardGrowthDirection": ("downward", "sideways", "mixed", "other"),
    "beardDensity": ("sparse", "medium", "dense"),
    "beardColor": COLORS,
    "beardLengthCategory": ("stubble", "short", "medium", "long"),
}
BOOLEAN_FIELDS = ("beardPresent", "cowlickPresent")
LENGTH_LIMITS = {"hairLengthCm": 300.0, "beardLengthCm": 150.0}
LENGTH_FIELDS = frozenset(FIELDS[wire] for wire in LENGTH_LIMITS)
BEARD_DETAILS = (
    "current_beard_style_id", "beard_coverage_pattern", "beard_growth_direction",
    "beard_length_cm", "beard_density", "beard_color", "beard_length_category",
)


def manual_length(wire: str, value: object) -> float | None:
    number = positive_cm(value)
    if number is None or number > LENGTH_LIMITS[wire]:
        return None
    return number


def prepare_manual_patch(
    current: dict, requested: dict[str, Any], *,
    accepted_evidence: dict[str, dict] | None = None,
    review_confirmed_beard_clear: bool | None = None,
) -> dict:
    """Reconcile against the locked owner state before any profile write."""
    requested = dict(requested)
    if requested.get("beard_present", current.get("beard_present")) is False:
        if any(requested.get(key) is not None for key in BEARD_DETAILS):
            raise validation([{
                "field": "styleProfile.beardPresent",
                "error": "Current beard details require beard presence to be yes or unknown",
            }])
        if requested.get("beard_present") is False:
            if review_confirmed_beard_clear is False and any(
                current.get(key) is not None for key in BEARD_DETAILS
            ):
                raise validation([{
                    "field": "hairBeardReview.confirmBeardClear",
                    "error": "Confirm removal of current beard details",
                }])
            requested.update(dict.fromkeys(BEARD_DETAILS))

    observed_at = datetime.now(timezone.utc).isoformat()
    patch = {}
    for key, value in requested.items():
        evidence_key = f"_provenance_{key}"
        evidence = current.get(evidence_key)
        accepted = (accepted_evidence or {}).get(key)
        if value is None:
            if key in current or evidence_key in current:
                patch[key] = patch[evidence_key] = None
        elif accepted is not None:
            if current.get(key) != value or not isinstance(evidence, dict) or any(
                evidence.get(field) != item for field, item in accepted.items()
                if field != "accepted_at"
            ):
                patch[key] = value
                patch[evidence_key] = accepted
        elif not (
            current.get(key) == value
            and isinstance(evidence, dict)
            and evidence.get("value") == value
            and evidence.get("source") == "user"
        ):
            patch[key] = value
            patch[evidence_key] = {
                "value": value,
                "source": "user",
                "observed_at": observed_at,
                "confidence": None,
                "confirmed_by_user": False,
            }
            if key in MEASUREMENTS or key in LENGTH_FIELDS:
                patch[evidence_key]["measurement_method"] = "self_reported_cm"
    return patch
