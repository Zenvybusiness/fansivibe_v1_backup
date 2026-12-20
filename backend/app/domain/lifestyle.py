"""Owner-authored lifestyle and everyday requirements.

Stored under ``UserState.preferences.lifestyle`` as
``{wireField: value}``. These are explicit descriptors, not fashion scoring
categories: they do not replace the FFO, occasion, fit or material
taxonomies and are not translated into them.
"""

from app.api.errors import validation

STORAGE_KEY = "lifestyle"
MAX_NOTE_LENGTH = 500

DAILY_ROUTINE = {
    "mostly_seated": "Mostly seated",
    "mostly_standing": "Mostly standing",
    "mixed": "Mixed",
    "physically_active": "Physically active",
    "variable": "Variable",
    "other": "Other",
}
WORK_ENVIRONMENT = {
    "office": "Office",
    "remote": "Remote",
    "outdoor": "Outdoor",
    "customer_facing": "Customer facing",
    "industrial": "Industrial",
    "education": "Education",
    "variable": "Variable",
    "other": "Other",
}
REGULAR_ACTIVITIES = {
    "commuting": "Commuting",
    "walking": "Walking",
    "exercise": "Exercise",
    "outdoor_activities": "Outdoor activities",
    "social_events": "Social events",
    "travel": "Travel",
    "other": "Other",
}
COMFORT_REQUIREMENTS = {
    "freedom_of_movement": "Freedom of movement",
    "breathable_clothing": "Breathable clothing",
    "lightweight_clothing": "Lightweight clothing",
    "warmth": "Warmth",
    "soft_fabrics": "Soft fabrics",
    "non_restrictive_fit": "Non-restrictive fit",
    "other": "Other",
}
CLIMATE_CONTEXT = {
    "hot_humid": "Hot and humid",
    "hot_dry": "Hot and dry",
    "temperate": "Temperate",
    "cold": "Cold",
    "seasonal": "Strong seasons",
    "variable": "Variable",
    "other": "Other",
}
DRESS_REQUIREMENTS = {
    "casual": "Casual",
    "smart_casual": "Smart casual",
    "business_casual": "Business casual",
    "business_formal": "Business formal",
    "uniform_required": "Uniform required",
    "protective_clothing_required": "Protective clothing required",
    "modest_coverage": "Modest coverage",
    "other": "Other",
}

CHOICES = {
    "dailyRoutine": DAILY_ROUTINE,
    "workEnvironment": WORK_ENVIRONMENT,
    "regularActivities": REGULAR_ACTIVITIES,
    "comfortRequirements": COMFORT_REQUIREMENTS,
    "dressRequirements": DRESS_REQUIREMENTS,
    "climateContext": CLIMATE_CONTEXT,
}
SINGLE_FIELDS = ("dailyRoutine",)
COLLECTION_FIELDS = (
    "workEnvironment",
    "regularActivities",
    "comfortRequirements",
    "dressRequirements",
    "climateContext",
)
FIELDS = (*SINGLE_FIELDS, *COLLECTION_FIELDS, "lifestyleNote", "culturalRequirements")
TEXT_FIELDS = ("lifestyleNote", "culturalRequirements")


def catalog() -> dict[str, dict[str, str]]:
    """Canonical identifiers and labels for the five choice fields."""
    return {field: dict(options) for field, options in CHOICES.items()}


def merge_lifestyle(current: object, patch: dict) -> dict:
    """Merge one sparse patch into the stored lifestyle object.

    Omitted fields keep their stored values. ``None`` clears a field: the
    single routine and the note remove their key (the existing scalar/note
    behaviour); collections store ``[]`` so an explicit clear stays
    distinguishable from a field that was never set. Collections are
    trimmed, lower-cased, deduplicated and sorted. Unknown fields, wrong
    types and unsupported identifiers are rejected atomically.
    """
    result = dict(current) if isinstance(current, dict) else {}
    errors: list[dict[str, str]] = []

    for field, value in patch.items():
        if field not in FIELDS:
            errors.append({"field": f"lifestyle.{field}", "error": "Unknown lifestyle field"})
            continue
        if field in TEXT_FIELDS:
            if value is None:
                result.pop(field, None)
            elif not isinstance(value, str):
                errors.append({"field": f"lifestyle.{field}", "error": "must be a string"})
            else:
                clean = value.strip()
                if len(clean) > MAX_NOTE_LENGTH:
                    errors.append({
                        "field": f"lifestyle.{field}",
                        "error": f"must be at most {MAX_NOTE_LENGTH} characters",
                    })
                elif clean:
                    result[field] = clean
                else:
                    result.pop(field, None)
            continue
        allowed = CHOICES[field]
        if field in SINGLE_FIELDS:
            if value is None:
                result.pop(field, None)
            elif not isinstance(value, str):
                errors.append({"field": f"lifestyle.{field}", "error": "must be a supported value"})
            else:
                canonical = _canonical(value)
                if canonical not in allowed:
                    errors.append({"field": f"lifestyle.{field}", "error": "must be a supported value"})
                else:
                    result[field] = canonical
            continue
        if value is None:
            value = []
        if not isinstance(value, list) or any(not isinstance(item, str) for item in value):
            errors.append({
                "field": f"lifestyle.{field}",
                "error": "Use a list of supported identifiers",
            })
            continue
        canonical = sorted({_canonical(item) for item in value})
        if not set(canonical) <= allowed.keys():
            errors.append({
                "field": f"lifestyle.{field}",
                "error": "Use supported identifiers",
            })
            continue
        result[field] = canonical

    if errors:
        raise validation(errors)
    return result


def _canonical(value: str) -> str:
    return value.strip().lower().replace(" ", "_").replace("-", "_")
