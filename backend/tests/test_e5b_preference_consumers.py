"""E5B shared explicit-preference consumption tests."""

from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from app.ai.engine import _context_summary
from app.application.candidate_retrieval import RetrieveProductCandidates
from app.application.for_you import PersonalizeForYou
from app.domain.ports.repositories import UserProfileRecord
from app.domain.services.ffo_bridge import map_product_attributes_to_ffo
from app.domain.services.personalization import (
    PersonalizationPreferences,
    UserPersonalizationContext,
    normalize_preferences,
    score_product_candidate,
)
from app.domain.style_preferences import STORAGE_KEY, ExplicitStylePreferences
from app.main import _resolve_assistant_profile_preferences
from app.models.schemas import UserContext
from tests.test_for_you_personalization import (
    FakeCandidateRepository,
    FakeUserStateRepository,
    _make_sample_product,
)


def _profile(user_id, preferences: dict) -> UserProfileRecord:
    return UserProfileRecord(
        user_id=user_id,
        display_name="Owner",
        style_profile={},
        preferences=preferences,
        settings={},
        flags={},
        version=1,
    )


def test_explicit_groups_keep_unknown_and_cleared_distinct() -> None:
    explicit = ExplicitStylePreferences.from_preferences(
        {
            STORAGE_KEY: {
                "preferredColors": [],
                "dislikedColors": [" Black ", "black"],
                "preferredMaterials": ["suede"],
            }
        }
    )
    assert explicit.preferred_colors == ()
    assert explicit.disliked_colors == ("black",)
    assert explicit.preferred_materials == ("suede",)
    assert explicit.preferred_aesthetics is None
    assert explicit.excluded_materials is None


def test_normalize_preferences_reads_all_six_explicit_groups() -> None:
    prefs = normalize_preferences(
        {
            STORAGE_KEY: {
                "preferredAesthetics": ["minimalist"],
                "dislikedAesthetics": ["punk"],
                "preferredColors": ["black"],
                "dislikedColors": ["beige"],
                "preferredMaterials": ["cotton"],
                "excludedMaterials": ["suede"],
            }
        }
    )
    assert prefs.preferred_aesthetics == ("minimalist",)
    assert prefs.disliked_aesthetics == ("punk",)
    assert prefs.preferred_colors == ("black",)
    assert prefs.disliked_colors == ("beige",)
    assert prefs.preferred_materials == ("cotton",)
    assert prefs.excluded_materials == ("suede",)


def test_explicit_group_wins_over_legacy_and_clear_does_not_fall_back() -> None:
    prefs = normalize_preferences(
        {
            "preferred_colors": ["navy"],
            "preferred_materials": ["linen"],
            "preferred_aesthetics": ["classic"],
            STORAGE_KEY: {
                "preferredColors": ["black"],
                "preferredMaterials": [],
                "preferredAesthetics": ["minimalist"],
            },
        }
    )
    assert prefs.preferred_colors == ("black",)
    assert prefs.preferred_materials == ()
    assert prefs.preferred_aesthetics == ("minimalist",)

    # An absent explicit group still permits the legacy representation.
    legacy_only = normalize_preferences({"preferred_colors": ["navy"]})
    assert legacy_only.preferred_colors == ("navy",)


def test_discovery_context_is_owner_scoped_and_does_not_mutate_preferences() -> None:
    owner, other = uuid4(), uuid4()
    state = FakeUserStateRepository()
    state.profiles[owner] = _profile(
        owner,
        {
            STORAGE_KEY: {
                "preferredColors": ["black"],
                "dislikedColors": ["beige"],
                "excludedMaterials": ["suede"],
            }
        },
    )
    state.profiles[other] = _profile(
        other,
        {STORAGE_KEY: {"preferredColors": ["navy"]}},
    )
    black = _make_sample_product(color="black", material="cotton")
    navy = _make_sample_product(color="navy", material="cotton")
    use_case = PersonalizeForYou(
        candidate_retrieval=RetrieveProductCandidates(
            FakeCandidateRepository([black, navy])
        ),
        user_state_repo=state,
    )

    before = dict(state.profiles[owner].preferences)
    result = use_case(user_id=owner)
    assert result.applied_context.user_id == owner
    assert result.applied_context.preferences.preferred_colors == ("black",)
    assert result.applied_context.preferences.disliked_colors == ("beige",)
    assert result.applied_context.preferences.excluded_materials == ("suede",)
    assert result.items[0].product.color == "black"
    assert state.profiles[owner].preferences == before

    isolated = use_case(user_id=other)
    assert isolated.applied_context.preferences.preferred_colors == ("navy",)
    assert isolated.applied_context.preferences.disliked_colors == ()
    assert isolated.applied_context.preferences.excluded_materials == ()


def test_disliked_and_excluded_values_do_not_add_new_ranking_effects() -> None:
    """Updated per POL-DQR-01 (DQR-01 Batch 3): ordinary disliked aesthetics apply -10.0."""
    product = _make_sample_product(color="black", material="suede")
    bridge = map_product_attributes_to_ffo(product)
    neutral = UserPersonalizationContext(
        user_id=uuid4(),
        preferences=PersonalizationPreferences(preferred_colors=("black",)),
    )
    negative = UserPersonalizationContext(
        user_id=uuid4(),
        preferences=PersonalizationPreferences(
            preferred_colors=("black",),
            disliked_colors=("black",),
            disliked_aesthetics=("minimalist",),
            excluded_materials=("suede",),
        ),
    )
    from dataclasses import replace

    neutral_score = score_product_candidate(product, bridge, neutral)
    negative_score = score_product_candidate(product, bridge, negative)
    assert negative_score.total_score == neutral_score.total_score - 10.0
    assert replace(
        negative_score,
        match_reasons=neutral_score.match_reasons,
        total_score=neutral_score.total_score,
    ) == neutral_score
    assert negative_score.match_reasons == (
        "Matches preferred color 'black'",
        "Matches ordinary disliked aesthetic 'minimalist' (-10 pts soft preference penalty)",
        "In stock and available",
    )


def test_excluded_materials_remain_context_not_a_hard_filter() -> None:
    owner = uuid4()
    state = FakeUserStateRepository()
    state.profiles[owner] = _profile(
        owner,
        {STORAGE_KEY: {"excludedMaterials": ["suede"]}},
    )
    excluded = _make_sample_product(color="black", material="suede")
    allowed = _make_sample_product(color="black", material="cotton")
    use_case = PersonalizeForYou(
        candidate_retrieval=RetrieveProductCandidates(
            FakeCandidateRepository([excluded, allowed])
        ),
        user_state_repo=state,
    )
    result = use_case(user_id=owner)
    assert {item.product.material for item in result.items} == {"suede", "cotton"}
    assert result.applied_context.preferences.excluded_materials == ("suede",)


def test_ai_stylist_preferences_are_separate_and_cleared_groups_do_not_fall_back() -> None:
    record = _profile(
        uuid4(),
        {
            "preferred_colors": ["navy"],
            "appearance_goals": "Refine work outfits",
            STORAGE_KEY: {
                "preferredColors": [],
                "dislikedColors": ["black"],
                "excludedMaterials": ["suede"],
            },
        },
    )
    resolved = _resolve_assistant_profile_preferences(record)
    assert resolved is not None
    assert resolved.appearanceGoals == "Refine work outfits"
    assert resolved.preferredColors == []
    assert resolved.dislikedColors == ["black"]
    assert resolved.excludedMaterials == ["suede"]
    assert resolved.preferredMaterials is None

    summary = _context_summary(
        UserContext(profilePreferences=resolved)
    )
    assert "Refine work outfits" in summary
    assert "Disliked colors: Black." in summary
    assert "Excluded materials: Suede." in summary
    assert "Preferred colors" not in summary
    assert "navy" not in summary


def test_ai_stylist_context_uses_canonical_labels_only() -> None:
    from app.models.schemas import ProfilePreferences

    summary = _context_summary(
        UserContext(
            profilePreferences=ProfilePreferences(
                preferredColors=["black", "not-a-canonical-color"],
                preferredAesthetics=["minimalist"],
            )
        )
    )
    assert "Preferred colors: Black." in summary
    assert "Preferred aesthetics: Minimalist." in summary
    assert "not-a-canonical-color" not in summary


def test_guest_context_keeps_request_local_preferences_only() -> None:
    owner = uuid4()
    state = FakeUserStateRepository()
    state.profiles[owner] = _profile(
        owner, {STORAGE_KEY: {"preferredColors": ["black"]}}
    )
    use_case = PersonalizeForYou(
        candidate_retrieval=RetrieveProductCandidates(
            FakeCandidateRepository([_make_sample_product()])
        ),
        user_state_repo=state,
    )
    guest = use_case(
        user_id=owner,
        is_guest=True,
        preferences=PersonalizationPreferences(preferred_colors=("navy",)),
    )
    assert guest.applied_context.is_guest is True
    assert guest.applied_context.user_id is None
    assert guest.applied_context.preferences.preferred_colors == ("navy",)
    assert guest.applied_context.preferences.disliked_colors == ()


def test_appearance_paths_do_not_read_style_preferences() -> None:
    """Clothing preferences are not part of hairstyle, beard or grooming inputs."""
    from app.application import analysis

    source = analysis.__file__
    with open(source, encoding="utf-8") as handle:
        text = handle.read()
    assert "explicit_style_preferences" not in text
    assert "preferredColors" not in text
    assert "excludedMaterials" not in text
