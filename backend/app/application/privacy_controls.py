from datetime import datetime, timezone

from app.api.errors import conflict, not_found
from app.domain.privacy_controls import KEY, PrivacyControls


def update_privacy_controls(profiles, *, owner, expected_version, persistent, cross_tab):
    profile = profiles.get_profile_for_update(user_id=owner)
    if profile is None:
        raise not_found()
    if profile.version != expected_version:
        raise conflict("stale_profile")
    current = PrivacyControls.from_preferences(profile.preferences)
    if current.persistent == persistent and current.cross_tab == cross_tab:
        return profile
    patch = {KEY: {
        "persistentPersonalization": persistent,
        "crossTabPersonalization": cross_tab,
        "updatedAt": datetime.now(timezone.utc).isoformat(),
    }}
    if not profiles.update_profile(user_id=owner, preferences=patch, expected_version=expected_version):
        raise not_found()
    updated = profiles.get_profile(user_id=owner)
    if updated is None:
        raise not_found()
    return updated
