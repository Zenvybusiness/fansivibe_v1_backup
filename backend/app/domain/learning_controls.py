"""Owner policy for using behavioral evidence, independent of collection."""

from dataclasses import dataclass
from datetime import datetime, timezone

KEY = "behavioral_learning"
REMOVALS_KEY = "removed_style_suggestions"


@dataclass(frozen=True)
class LearningControls:
    enabled: bool = True
    cutoff: datetime | None = None

    @classmethod
    def from_preferences(cls, preferences: dict, *, respect_privacy: bool = True) -> "LearningControls":
        from app.domain.privacy_controls import PrivacyControls
        if respect_privacy and not PrivacyControls.from_preferences(preferences).allows_shared_context:
            raw = dict(preferences)
            raw.pop("privacy_controls", None)
            current = cls.from_preferences(raw)
            return cls(False, current.cutoff)
        if KEY not in preferences:
            return cls()
        raw = preferences[KEY]
        if not isinstance(raw, dict) or type(raw.get("enabled")) is not bool:
            return cls(enabled=False)
        value = raw.get("cutoff_at")
        if value is None:
            return cls(raw["enabled"])
        try:
            cutoff = datetime.fromisoformat(value)
            if cutoff.utcoffset() is not None:
                return cls(raw["enabled"], cutoff.astimezone(timezone.utc))
        except (TypeError, ValueError, OverflowError):
            pass
        return cls(enabled=False)

    @property
    def allows_undated(self) -> bool:
        return self.enabled and self.cutoff is None

    def allows(self, *timestamps: datetime | None) -> bool:
        if self.cutoff is None:
            return self.enabled
        return self.enabled and bool(timestamps) and all(
            isinstance(stamp, datetime) and stamp.utcoffset() is not None and stamp > self.cutoff
            for stamp in timestamps
        )

    def to_storage(self) -> dict:
        return {
            "enabled": self.enabled,
            "cutoff_at": self.cutoff.isoformat() if self.cutoff is not None else None,
        }


def owner_learning_controls(repository, owner) -> LearningControls:
    try:
        profile = repository.get_profile(user_id=owner)
        return LearningControls.from_preferences(profile.preferences or {}) if profile else LearningControls()
    except AttributeError:
        # Older repository implementations lack the full profile projection.
        if not hasattr(repository, "get_profile"):
            return LearningControls()
        return LearningControls(enabled=False)
    except Exception:
        return LearningControls(enabled=False)
