from dataclasses import replace
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.api.errors import ApiError
from app.application.learning_controls import update_learning_controls
from app.application.for_you import PersonalizeForYou
from app.application.preference_suggestions import PreferenceSuggestions
from app.domain.learning_controls import KEY, REMOVALS_KEY, LearningControls
from app.domain.preference_suggestions import DISMISSALS_KEY, FavoriteTransition, removed_preferences
from app.domain.services.analysis_rules import build_feedback_context
from app.domain.services.personalization import build_wardrobe_affinity_context
from app.domain.style_preferences import STORAGE_KEY
from app.main import _load_authoritative_saved_looks
from tests.test_preference_suggestions import Profiles

NOW = datetime(2026, 12, 3, tzinfo=timezone.utc)
LATER = NOW + timedelta(minutes=1)
EARLIER = NOW - timedelta(minutes=1)


class State(Profiles):
    def update_profile(self, **kwargs):
        assert super().update_profile(**kwargs)
        self.profile = replace(
            self.profile,
            preferences={k: v for k, v in self.profile.preferences.items() if v is not None},
        )
        return True

    def apply(self, action, stamp=NOW, version=None):
        return update_learning_controls(
            self, owner=self.profile.user_id, action=action,
            expected_version=self.profile.version if version is None else version,
            clock=lambda: stamp,
        )


def test_learning_controls_preserve_explicit_and_unrelated_preferences():
    state = State(uuid4())
    state.profile.preferences.update({
        STORAGE_KEY: {
            "preferredColors": ["navy"], "preferredAesthetics": [],
            "preferredPatterns": ["stripe"], "excludedGarmentCategories": ["footwear"],
        },
        DISMISSALS_KEY: {"preferredMaterials": ["cotton"]},
        REMOVALS_KEY: {"preferredColors": ["black"]},
    })
    original = dict(state.profile.preferences)
    assert LearningControls.from_preferences(original).allows_undated
    state.apply("enable")
    assert state.writes == 0
    disabled = state.apply("disable")
    assert disabled.preferences[KEY] == {"enabled": False, "cutoff_at": None}
    assert state.apply("disable").version == disabled.version
    reset = state.apply("resetEvidence")
    assert reset.preferences[KEY] == {"enabled": False, "cutoff_at": NOW.isoformat()}
    enabled = state.apply("enable", LATER)
    assert enabled.preferences[KEY] == {"enabled": True, "cutoff_at": LATER.isoformat()}
    assert {k: enabled.preferences[k] for k in original} == original
    dismissed = state.apply("resetDismissals")
    assert DISMISSALS_KEY not in dismissed.preferences
    assert dismissed.preferences[STORAGE_KEY] == original[STORAGE_KEY]
    assert dismissed.preferences[REMOVALS_KEY] == original[REMOVALS_KEY]
    assert state.apply("resetDismissals").version == dismissed.version
    with pytest.raises(ApiError) as error:
        state.apply("disable", version=disabled.version)
    assert error.value.status_code == 409


def test_suggestion_revalidation_excludes_old_replayed_and_delayed_evidence():
    state = State(uuid4())
    owner = state.profile.user_id
    rows = [FavoriteTransition(uuid4(), True, EARLIER, {"color": "navy"}, EARLIER)
            for _ in range(3)]
    evidence = SimpleNamespace(favorite_transitions=lambda **_: rows)
    service = PreferenceSuggestions(state, evidence, lambda: LATER)
    version, candidates, _ = service.list(owner)
    assert len(candidates) == 1
    state.apply("disable", EARLIER)
    assert service.list(owner)[1] == []
    with pytest.raises(ApiError) as error:
        service.review(owner, candidates[0].id, "accept", version)
    assert error.value.status_code == 409
    state.apply("enable")
    rows[0] = replace(rows[0], recorded_at=LATER)
    rows[1] = replace(rows[1], observed_at=NOW, recorded_at=LATER)
    rows[2] = replace(rows[2], observed_at=LATER, recorded_at=EARLIER)
    assert service.list(owner)[1] == []
    rows[:] = [replace(row, observed_at=LATER, recorded_at=LATER) for row in rows]
    assert len(service.list(owner)[1]) == 1
    state.apply("resetEvidence", LATER)
    assert service.list(owner)[1] == []
    with pytest.raises(ApiError) as error:
        service.review(owner, candidates[0].id, "accept", state.profile.version)
    assert error.value.status_code == 409
    assert state.profile.preferences[STORAGE_KEY] == {
        "preferredPatterns": ["stripe"], "excludedGarmentCategories": ["footwear"],
    }


def test_explicit_removal_keeps_other_choices_and_remains_separate_from_dismissal():
    prefs = {STORAGE_KEY: {"preferredColors": ["navy", "black"]}}
    merged = {"preferredColors": ["black"], "dislikedColors": ["navy"]}
    assert removed_preferences(prefs, merged) == {"preferredColors": ["navy"]}


def test_outfit_behavior_and_discovery_affinity_use_learning_boundaries():
    owner, look, group = uuid4(), uuid4(), uuid4()
    items = (str(uuid4()), str(uuid4()))
    feedback = SimpleNamespace(list_for_user=lambda **_: [
        SimpleNamespace(id=uuid4(), target_saved_look_id=look, rating="like", occurred_at=EARLIER),
    ])
    saved = SimpleNamespace(get_for_user=lambda **_: SimpleNamespace(snapshot={"selectedItemIds": list(items)}))
    wears = SimpleNamespace(list_for_user=lambda **_: ([
        SimpleNamespace(wear_group_id=group, wardrobe_item_id=item, worn_at=LATER,
                        created_at=LATER)
        for item in items
    ], 2))
    args = dict(user_id=owner, feedback=feedback, saved_looks=saved, wears=wears)
    legacy = build_feedback_context(**args, learning=LearningControls())
    assert legacy.liked_outfits and legacy.worn_combinations
    off = build_feedback_context(**args, learning=LearningControls(False))
    assert not off.liked_outfits and not off.worn_combinations
    reset = build_feedback_context(**args, learning=LearningControls(True, NOW))
    assert not reset.liked_outfits and reset.worn_combinations == legacy.worn_combinations
    wardrobe = [SimpleNamespace(category="tops", color="navy", material="cotton", is_favorite=True)]
    neutral = build_wardrobe_affinity_context(wardrobe, include_inferred=False)
    assert neutral.has_wardrobe and neutral.owned_categories == ("tops",)
    assert not neutral.favorite_colors and not neutral.frequent_colors


@pytest.mark.parametrize("value", [None, NOW, EARLIER, NOW.replace(tzinfo=None)])
def test_reset_boundary_fails_closed_for_unreliable_timestamps(value):
    assert not LearningControls(True, NOW).allows(value)


def test_for_you_look_feed_saved_look_boost_respects_learning_controls():
    from app.application.discover import GetForYouFeed

    looks = [
        SimpleNamespace(id="old", name="Old", description="", matchScore=0.80, reasons=[]),
        SimpleNamespace(id="saved", name="Saved", description="", matchScore=0.78, reasons=[]),
    ]
    knowledge = SimpleNamespace(
        retrieve_hairstyle_looks=lambda: looks, retrieve_grooming_looks=lambda: [],
        lookup_hairstyle_look=lambda look_id: look_id if look_id == "saved" else None,
        lookup_grooming_look=lambda _: None,
    )
    owner = uuid4()
    rows = [SimpleNamespace(look_id="saved", created_at=EARLIER)]
    feed = GetForYouFeed(
        knowledge=knowledge,
        saved_looks=SimpleNamespace(list_for_user=lambda **_: (rows, 1)),
        user_state=SimpleNamespace(get_profile=lambda **_: SimpleNamespace(preferences={})),
    )
    items, _, _, personalized = feed(user_id=owner)
    assert personalized
    assert [item["id"] for item in items] == ["saved", "old"]

    feed._user_state = SimpleNamespace(get_profile=lambda **_: SimpleNamespace(
        preferences={KEY: {"enabled": False}},
    ))
    items, _, _, personalized = feed(user_id=owner)
    assert not personalized
    assert [item["id"] for item in items] == ["old", "saved"]

    feed._user_state = SimpleNamespace(get_profile=lambda **_: SimpleNamespace(
        preferences={KEY: {"enabled": True, "cutoff_at": NOW.isoformat()}},
    ))
    assert feed(user_id=owner)[1:] == (None, False, False)


def test_discovery_and_stylist_preserve_explicit_and_filter_behavioral_context():
    owner = uuid4()
    prefs = {KEY: {"enabled": False}, STORAGE_KEY: {"preferredColors": ["navy"]}}
    state = SimpleNamespace(get_profile=lambda **_: SimpleNamespace(
        display_name="Owner", preferences=prefs, style_profile={"style_type": "classic"},
    ))
    wardrobe = SimpleNamespace(get_for_user=lambda **_: ([
        SimpleNamespace(category="tops", color="black", material="cotton", is_favorite=True),
    ], 1))
    context = PersonalizeForYou(None, state, wardrobe)._resolve_context(owner, False, None)
    assert context.preferences.preferred_colors == ("navy",)
    assert context.style_profile["style_type"] == "classic"
    assert context.wardrobe_context.owned_categories == ("tops",)
    assert not context.wardrobe_context.favorite_colors
    records = SimpleNamespace(list_for_user=lambda **_: ([
        SimpleNamespace(look_id=None, title="old", source_context="outfit", created_at=EARLIER),
        SimpleNamespace(look_id=None, title="new", source_context="outfit", created_at=LATER),
    ], 2))
    assert _load_authoritative_saved_looks(records, owner, None, LearningControls(False)) == ([], [])
    assert _load_authoritative_saved_looks(records, owner, None, LearningControls(True, NOW)) == (["new"], [])
