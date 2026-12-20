from collections.abc import Callable
from datetime import datetime, timezone
from typing import Literal
from uuid import UUID

from app.api.errors import conflict, not_found
from app.application.preference_suggestions import ProfileRepository
from app.domain.learning_controls import KEY, LearningControls
from app.domain.ports.repositories import UserProfileRecord
from app.domain.preference_suggestions import DISMISSALS_KEY


def update_learning_controls(
    profiles: ProfileRepository, *, owner: UUID, expected_version: int,
    action: Literal["enable", "disable", "resetEvidence", "resetDismissals"],
    clock: Callable[[], datetime] = lambda: datetime.now(timezone.utc),
) -> UserProfileRecord:
    profile = profiles.get_profile_for_update(user_id=owner)
    if profile is None:
        raise not_found()
    if profile.version != expected_version:
        raise conflict("stale_profile")
    preferences = profile.preferences
    current = LearningControls.from_preferences(preferences, respect_privacy=False)
    if action == "resetDismissals":
        if not preferences.get(DISMISSALS_KEY):
            return profile
        patch = {DISMISSALS_KEY: None}
    else:
        enabled = current.enabled if action == "resetEvidence" else action == "enable"
        if action != "resetEvidence" and enabled == current.enabled:
            return profile
        cutoff = current.cutoff
        if action == "resetEvidence" or (enabled and not current.enabled):
            now = clock().astimezone(timezone.utc)
            cutoff = max(cutoff, now) if cutoff is not None else now
        patch = {KEY: LearningControls(enabled, cutoff).to_storage()}
        if preferences.get(KEY) == patch[KEY]:
            return profile
    if not profiles.update_profile(user_id=owner, preferences=patch, expected_version=expected_version):
        raise not_found()
    updated = profiles.get_profile(user_id=owner)
    if updated is None:
        raise not_found()
    return updated
