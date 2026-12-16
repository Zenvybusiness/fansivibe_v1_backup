"""Owner-scoped suggestion review over the existing profile transaction."""

from collections.abc import Callable
from datetime import datetime, timezone
from typing import Literal, Protocol
from uuid import UUID

from app.api.errors import conflict, not_found
from app.domain.ports.repositories import UserProfileRecord
from app.domain.learning_controls import LearningControls
from app.domain.preference_suggestions import (
    DISMISSALS_KEY, FRESHNESS, GROUPS, MAX_SUGGESTIONS, MAX_TRANSITIONS, PROVENANCE_KEY,
    FavoriteTransition, PreferenceSuggestion, candidate_id, current_groups, dismissals,
    record_suggestion_provenance, suggest,
)
from app.domain.style_preferences import STORAGE_KEY, catalog, merge_preferences


class ProfileRepository(Protocol):
    def get_profile(self, *, user_id: UUID) -> UserProfileRecord | None: ...
    def get_profile_for_update(self, *, user_id: UUID) -> UserProfileRecord | None: ...
    def update_profile(self, *, user_id: UUID, preferences: dict, expected_version: int) -> bool: ...


class FavoriteEvidence(Protocol):
    def favorite_transitions(self, *, owner_id: UUID, since: datetime) -> list[FavoriteTransition]: ...


class PreferenceSuggestions:
    def __init__(
        self, profiles: ProfileRepository, evidence: FavoriteEvidence,
        clock: Callable[[], datetime] = lambda: datetime.now(timezone.utc),
    ) -> None:
        self._profiles = profiles
        self._evidence = evidence
        self._clock = clock

    def _read(self, profile: UserProfileRecord) -> tuple[list[PreferenceSuggestion], bool]:
        control = LearningControls.from_preferences(profile.preferences)
        if not control.enabled:
            return [], False
        now = self._clock()
        since = max(now - FRESHNESS, control.cutoff) if control.cutoff else now - FRESHNESS
        transitions = self._evidence.favorite_transitions(owner_id=profile.user_id, since=since)
        return suggest(profile.user_id, profile.preferences, transitions, now), len(transitions) > MAX_TRANSITIONS

    def list(self, owner: UUID) -> tuple[int, list[PreferenceSuggestion], bool]:
        profile = self._profiles.get_profile(user_id=owner)
        if profile is None:
            raise not_found()
        items, truncated = self._read(profile)
        return profile.version, items[:MAX_SUGGESTIONS], truncated

    def review(
        self, owner: UUID, suggestion_id: UUID, action: Literal["accept", "dismiss"],
        expected_version: int,
    ) -> UserProfileRecord:
        # Resolve against the finite canonical vocabulary, never against client values.
        candidate = next(
            ((group, value) for group in GROUPS for value in catalog()[group]
             if candidate_id(owner, group, value) == suggestion_id),
            None,
        )
        if candidate is None:
            raise not_found()
        group, value = candidate
        profile = self._profiles.get_profile_for_update(user_id=owner)
        if profile is None:
            raise not_found()
        dismissed = dismissals(profile.preferences)
        if action == "dismiss" and value in dismissed.get(group, []):
            return profile
        if profile.version != expected_version:
            raise conflict("stale_profile")
        items, _ = self._read(profile)
        if not any(item.id == suggestion_id for item in items):
            raise conflict("suggestion_unavailable")

        if action == "accept":
            accepted_at = self._clock()
            patch = {
                STORAGE_KEY: merge_preferences(
                    profile.preferences.get(STORAGE_KEY),
                    {group: [*current_groups(profile.preferences)[group], value]},
                ),
                PROVENANCE_KEY: record_suggestion_provenance(
                    profile.preferences,
                    group=group,
                    value=value,
                    suggestion_id=suggestion_id,
                    accepted_at=accepted_at,
                ),
            }
        else:
            dismissed[group] = sorted({*dismissed.get(group, []), value})
            patch = {DISMISSALS_KEY: dismissed}
        if not self._profiles.update_profile(user_id=owner, preferences=patch, expected_version=expected_version):
            raise not_found()
        updated = self._profiles.get_profile(user_id=owner)
        if updated is None:
            raise not_found()
        return updated
