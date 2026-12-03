"""Request-scoped view of explicit lifestyle and practical preferences."""

from dataclasses import dataclass
from math import isfinite

from app.domain.lifestyle import CHOICES, COLLECTION_FIELDS, STORAGE_KEY
from app.domain.practical_constraints import CURRENCIES


@dataclass(frozen=True)
class OwnerContext:
    daily_routine: str | None = None
    work_environment: tuple[str, ...] | None = None
    regular_activities: tuple[str, ...] | None = None
    comfort_requirements: tuple[str, ...] | None = None
    dress_requirements: tuple[str, ...] | None = None
    lifestyle_note: str | None = None
    min_budget: float | None = None
    max_budget: float | None = None
    budget_currency: str | None = None
    daily_styling_minutes: int | None = None
    weekly_maintenance_minutes: int | None = None

    @classmethod
    def from_preferences(cls, preferences: dict) -> "OwnerContext":
        raw = preferences.get(STORAGE_KEY)
        lifestyle = raw if isinstance(raw, dict) else {}

        def choices(field: str) -> tuple[str, ...] | None:
            values = lifestyle.get(field)
            if not isinstance(values, list):
                return None
            valid = tuple(value for value in values if isinstance(value, str) and value in CHOICES[field])
            return valid if valid or not values else None

        def amount(field: str) -> float | None:
            value = preferences.get(field)
            if type(value) in (int, float) and 0 <= value <= 1_000_000 and isfinite(value):
                return value
            return None

        def minutes(field: str, maximum: int) -> int | None:
            value = preferences.get(field)
            return value if type(value) is int and 0 <= value <= maximum else None

        routine = lifestyle.get("dailyRoutine")
        note = lifestyle.get("lifestyleNote")
        currency = preferences.get("budget_currency")
        return cls(
            daily_routine=routine if isinstance(routine, str) and routine in CHOICES["dailyRoutine"] else None,
            work_environment=choices("workEnvironment"),
            regular_activities=choices("regularActivities"),
            comfort_requirements=choices("comfortRequirements"),
            dress_requirements=choices("dressRequirements"),
            lifestyle_note=note if isinstance(note, str) and note.strip() else None,
            min_budget=amount("min_budget"),
            max_budget=amount("max_budget"),
            budget_currency=currency if isinstance(currency, str) and currency in CURRENCIES else None,
            daily_styling_minutes=minutes("daily_styling_minutes", 1440),
            weekly_maintenance_minutes=minutes("weekly_maintenance_minutes", 10080),
        )

    def lifestyle_labels(self) -> dict:
        labels = {}
        if self.daily_routine is not None:
            labels["dailyRoutine"] = CHOICES["dailyRoutine"][self.daily_routine]
        for field, values in zip(COLLECTION_FIELDS, (
            self.work_environment, self.regular_activities,
            self.comfort_requirements, self.dress_requirements,
        )):
            if values is not None:
                labels[field] = [CHOICES[field][value] for value in values]
        if self.lifestyle_note is not None:
            labels["lifestyleNote"] = self.lifestyle_note
        return labels
