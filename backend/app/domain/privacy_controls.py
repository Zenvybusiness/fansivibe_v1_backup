"""Separate permissions for supported persisted recommendation context."""
from dataclasses import dataclass
from dataclasses import replace

KEY = "privacy_controls"


@dataclass(frozen=True)
class PrivacyControls:
    persistent: bool = True
    cross_tab: bool = True

    @classmethod
    def from_preferences(cls, preferences):
        raw = preferences.get(KEY)
        if raw is None:
            return cls()
        if not isinstance(raw, dict):
            return cls(False, False)
        return cls(raw.get("persistentPersonalization") is True,
                   raw.get("crossTabPersonalization") is True)

    @property
    def allows_shared_context(self):
        return self.persistent and self.cross_tab


def owner_allows_shared_context(repository, owner):
    try:
        profile = repository.get_profile(user_id=owner)
        return profile is not None and PrivacyControls.from_preferences(profile.preferences).allows_shared_context
    except AttributeError:
        return not hasattr(repository, "get_profile")
    except Exception:
        return False


def recommendation_profile(profile):
    if profile is None or PrivacyControls.from_preferences(profile.preferences).allows_shared_context:
        return profile
    return replace(profile, style_profile={}, preferences={
        KEY: profile.preferences.get(KEY),
        "behavioral_learning": profile.preferences.get("behavioral_learning"),
    }, settings={})
