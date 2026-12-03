"""Deterministic pilot rules for reviewable style preferences."""

from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timedelta
from uuid import UUID, uuid5

from app.domain.services.personalization import normalize_preferences
from app.domain.learning_controls import LearningControls, REMOVALS_KEY
from app.domain.style_preferences import PAIRS, ExplicitStylePreferences, catalog

MIN_TARGETS = 3
FRESHNESS = timedelta(days=90)
MAX_TRANSITIONS = 500
MAX_SUGGESTIONS = 12
POLICY_VERSION = "e7b-v1"
DISMISSALS_KEY = "dismissed_style_suggestions"
GROUPS = {positive: negative for positive, negative, _ in PAIRS}


@dataclass(frozen=True)
class FavoriteTransition:
    target: UUID
    active: bool
    observed_at: datetime
    attributes: dict | None
    recorded_at: datetime | None = None


@dataclass(frozen=True)
class PreferenceSuggestion:
    id: UUID
    group: str
    value: str
    label: str
    distinctTargets: int
    firstObservedAt: datetime
    lastObservedAt: datetime
    evidenceTypes: tuple[str, ...] = ("active_product_favorite",)
    limitation: str = "Uses current catalog labels for recorded favorites."


def candidate_id(owner: UUID, group: str, value: str) -> UUID:
    return uuid5(owner, f"style-preference:{group}:{value}")


def dismissals(preferences: dict, key: str = DISMISSALS_KEY) -> dict[str, list[str]]:
    stored = preferences.get(key)
    if not isinstance(stored, dict):
        return {}
    return {
        # Keep previously validated codes through temporary catalog changes.
        group: sorted({value for value in values if isinstance(value, str)})
        for group, values in stored.items()
        if group in GROUPS and isinstance(values, list)
    }


def removed_preferences(preferences: dict, merged: dict) -> dict[str, list[str]]:
    prior = current_groups(preferences)
    suppressed = dismissals(preferences, REMOVALS_KEY)
    for group in GROUPS:
        if group in merged:
            removed = set(prior[group]).intersection(catalog()[group]).difference(merged[group])
            if removed:
                suppressed[group] = sorted(set(suppressed.get(group, [])) | removed)
    return suppressed


def current_groups(preferences: dict) -> dict[str, tuple[str, ...]]:
    # E5B fallback values continue to count as existing values until the
    # owner supplies an E5A group. An accepted group must preserve them.
    current = normalize_preferences(preferences)
    return {
        "preferredAesthetics": current.preferred_aesthetics,
        "preferredColors": current.preferred_colors,
        "preferredMaterials": current.preferred_materials,
        "dislikedAesthetics": current.disliked_aesthetics,
        "dislikedColors": current.disliked_colors,
        "excludedMaterials": current.excluded_materials,
    }


def suggest(
    owner: UUID, preferences: dict, transitions: list[FavoriteTransition], now: datetime,
) -> list[PreferenceSuggestion]:
    if len(transitions) > MAX_TRANSITIONS:
        return []
    explicit = ExplicitStylePreferences.from_preferences(preferences)
    groups = current_groups(preferences)
    cleared = {
        field for field, values in (
            ("preferredAesthetics", explicit.preferred_aesthetics),
            ("preferredColors", explicit.preferred_colors),
            ("preferredMaterials", explicit.preferred_materials),
        ) if values == ()
    }
    labels = catalog()
    dismissed = dismissals(preferences)
    removed = dismissals(preferences, REMOVALS_KEY)
    control = LearningControls.from_preferences(preferences)
    support = defaultdict(list)
    seen = set()
    # The source orders newest first, with receipt time and row ID tie-breaks.
    for action in transitions:
        if action.target in seen:
            continue
        seen.add(action.target)
        stamp = action.observed_at
        if (not action.active or not action.attributes
                or not isinstance(stamp, datetime) or stamp.utcoffset() is None
                or not now - FRESHNESS <= stamp <= now
                or not control.allows(stamp, action.recorded_at)):
            continue
        attrs = action.attributes
        if attrs.get("synthetic") or attrs.get("fixture"):
            continue
        tags = attrs.get("style_tags")
        for group, raw_values in (
            ("preferredAesthetics", tags if isinstance(tags, list) else []),
            ("preferredColors", [attrs.get("color")]),
            ("preferredMaterials", [attrs.get("material")]),
        ):
            if group in cleared or any(value not in labels[group] for value in groups[group]):
                continue
            codes = {value.strip().lower() for value in raw_values if isinstance(value, str)}
            for value in codes:
                if (value in labels[group] and value not in groups[group]
                        and value not in groups[GROUPS[group]] and value not in dismissed.get(group, [])
                        and value not in removed.get(group, [])):
                    support[group, value].append(stamp)
    return sorted(
        (PreferenceSuggestion(candidate_id(owner, group, value), group, value,
                              labels[group][value], len(times), min(times), max(times))
         for (group, value), times in support.items() if len(times) >= MIN_TARGETS),
        key=lambda item: (-item.distinctTargets, item.group, item.value),
    )
