"""Deterministic pilot rules for reviewable style preferences."""

from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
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
PROVENANCE_KEY = "style_preference_provenance"
GROUPS = {positive: negative for positive, negative, _ in PAIRS}
ALL_GROUPS = {
    **GROUPS,
    **{negative: positive for positive, negative, _ in PAIRS},
}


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


def read_preference_provenance(preferences: dict) -> dict[str, dict[str, dict]]:
    """Return a copy of stored per-value explicit-preference provenance."""
    raw = preferences.get(PROVENANCE_KEY)
    if not isinstance(raw, dict):
        return {}
    out: dict[str, dict[str, dict]] = {}
    for group, entries in raw.items():
        if isinstance(group, str) and isinstance(entries, dict):
            group_entries = {
                val: dict(meta)
                for val, meta in entries.items()
                if isinstance(val, str) and isinstance(meta, dict)
            }
            if group_entries:
                out[group] = group_entries
    return out


def record_suggestion_provenance(
    preferences: dict,
    *,
    group: str,
    value: str,
    suggestion_id: UUID,
    accepted_at: datetime,
) -> dict[str, dict[str, dict]]:
    """Record per-value acceptance provenance for an accepted E7B suggestion (POL-20)."""
    stamp = accepted_at.astimezone(timezone.utc).isoformat()
    provenance = read_preference_provenance(preferences)
    group_entries = dict(provenance.get(group) or {})
    group_entries[value] = {
        "source": "accepted_suggestion",
        "suggestion_id": str(suggestion_id),
        "accepted_at": stamp,
        "updated_at": stamp,
    }
    provenance[group] = group_entries
    return provenance


def reconcile_manual_preference_provenance(
    preferences: dict,
    merged: dict[str, list[str]],
    *,
    now: datetime,
) -> dict[str, dict[str, dict]]:
    """Update per-value provenance after a manual PATCH (POL-20).

    - Newly added values get ``direct_declaration`` (or ``user_correction`` if
      moved from the opposite polarity group).
    - Existing values keep their prior provenance (e.g. ``accepted_suggestion``).
    - Removed values are pruned from that group's provenance.
    """
    stamp = now.astimezone(timezone.utc).isoformat()
    prior_groups = current_groups(preferences)
    provenance = read_preference_provenance(preferences)
    for group, values in merged.items():
        if not isinstance(values, list):
            continue
        existing = dict(provenance.get(group) or {})
        prior_set = set(prior_groups.get(group, ()))
        opposite = ALL_GROUPS.get(group)
        opposite_prior = set(prior_groups.get(opposite, ())) if opposite else set()
        updated_group: dict[str, dict] = {}
        for val in values:
            if val in existing:
                updated_group[val] = existing[val]
            elif val in prior_set:
                updated_group[val] = {
                    "source": "manual_edit",
                    "accepted_at": stamp,
                    "updated_at": stamp,
                }
            else:
                updated_group[val] = {
                    "source": "user_correction" if val in opposite_prior else "direct_declaration",
                    "accepted_at": stamp,
                    "updated_at": stamp,
                }
        if updated_group:
            provenance[group] = updated_group
        else:
            provenance.pop(group, None)
    return provenance
