"""Owner-authored goals stored with UserState preferences."""

from datetime import datetime, timezone
from uuid import uuid4

from app.api.errors import not_found, validation

MAX_GOALS = 20
G4_TEXT_FIELDS = ("desiredChanges", "preserveCharacteristics", "acceptableTradeoffs")
SUBJECTS = {
    "personal_style": ("styleType",),
    # Approved I04 goal categories. Existing categories stay for
    # backward compatibility with stored goals.
    "professional_appearance": ("styleType", "clothingSizes", "preferredFits"),
    "hair_transformation": (
        "hairType", "hairDensity", "hairTexture", "hairLengthCategory",
        "hairColor", "currentHairstyleId",
    ),
    "grooming": (
        "beardPresent", "currentBeardStyleId", "beardDensity",
        "skinTone", "skinUndertone",
    ),
    "wardrobe_development": ("wardrobe",),
    "clothing_confidence": ("clothingSizes", "preferredFits", "styleType"),
    "colour_exploration": ("styleType",),
    "occasion_preparation": ("preferredOccasions",),
    "hair": ("hairType", "hairDensity", "hairTexture", "hairLengthCategory", "hairColor",
             "hairlineBoundaryShape", "currentHairstyleId"),
    "beard": ("beardPresent", "currentBeardStyleId", "beardDensity", "beardColor", "beardLengthCategory"),
    "skin_appearance": ("skinTone", "skinUndertone"),
    "clothing_fit": ("clothingSizes", "preferredFits"),
    "wardrobe": ("wardrobe",),
    "occasion": ("preferredOccasions",),
    "other": (),
}


def apply_goal_edit(goals: list[dict], edit: dict) -> list[dict]:
    action = edit["action"]
    if action == "create":
        if len(goals) >= MAX_GOALS:
            raise validation([{"field": "structuredGoalEdit", "error": "at most 20 goals are allowed"}])
        now = datetime.now(timezone.utc).isoformat()
        goal = {
            **edit["fields"], "goalId": str(uuid4()), "createdAt": now,
            "updatedAt": now, "source": "user",
        }
        if goal.get("status") == "completed":
            goal["completedAt"] = now
        _validate_subject(goal)
        return [*goals, goal]

    for index, original in enumerate(goals):
        if original["goalId"] != edit["goalId"]:
            continue
        if action == "remove":
            return [*goals[:index], *goals[index + 1:]]
        changes = {
            field: value for field, value in edit["fields"].items()
            if field not in G4_TEXT_FIELDS or value != original.get(field)
        }
        updated = {**original, **changes}
        _validate_subject(updated)
        if updated == original:
            return goals
        now_iso = datetime.now(timezone.utc).isoformat()
        updated["updatedAt"] = now_iso
        if updated.get("status") == "completed" and original.get("status") != "completed":
            updated["completedAt"] = now_iso
        elif updated.get("status") != "completed":
            updated.pop("completedAt", None)
        return [*goals[:index], updated, *goals[index + 1:]]
    raise not_found()


def _validate_subject(goal: dict) -> None:
    subject = goal.get("targetSubject")
    if subject is not None and subject not in SUBJECTS[goal["category"]]:
        raise validation([{
            "field": "structuredGoalEdit.fields.targetSubject",
            "error": "unsupported subject for this category",
        }])
