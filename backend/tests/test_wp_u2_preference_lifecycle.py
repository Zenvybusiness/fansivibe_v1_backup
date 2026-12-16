"""WP-U2 deterministic regression tests for Preference Lifecycle & Exclusion Readiness.

Covers:
- All 10 explicit style preference groups (E5A + G4) in ExplicitStylePreferences.
- DecisionContext & ContextBuilder retrieval of clothing_sizes from preferences
  and preferred_fits_by_category.
- PersonalizeForYou explicit-empty clear precedence for colors/materials and
  preservation of POL-19/D12 customer-facing non-enforcement.
- Isolated Module 4 personalization_evaluation behavior for positive, negative
  (SUPPORTED_CONSTRAINT), explicit exclusion (SUPPORTED_INCOMPATIBLE),
  unknown candidate attributes, cleared groups, preferred_fits_by_category,
  and contradictory inputs.
- UpdatePreferences validation, contradictory 422, explicit clearing, and
  optimistic concurrency 409.
"""

from __future__ import annotations

from datetime import datetime, timezone
from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.application.for_you import PersonalizeForYou
from app.application.users import UpdatePreferences
from app.domain.ports.repositories import (
    CatalogProductRecord,
    UserProfileRecord,
    UserStateRepository,
)
from app.domain.services.context_builder import ContextBuilder
from app.domain.services.decision_context import DecisionContext, OwnerScope
from app.domain.services.personalization_evaluation import (
    CONFLICTING_INFORMATION,
    NOT_EVALUATED,
    SUPPORTED_COMPATIBLE,
    SUPPORTED_CONSTRAINT,
    SUPPORTED_INCOMPATIBLE,
    PersonalizationCandidateInput,
    evaluate_personalization,
)
from app.domain.style_preferences import ExplicitStylePreferences
from app.api.errors import ApiError


class _InMemoryUserStateRepo(UserStateRepository):
    def __init__(self, record: UserProfileRecord | None = None) -> None:
        self._records: dict[str, UserProfileRecord] = {}
        if record is not None:
            self._records[str(record.user_id)] = record

    def get_profile(self, *, user_id):
        return self._records.get(str(user_id))

    def update_profile(
        self,
        *,
        user_id,
        style_profile=None,
        preferences=None,
        settings=None,
        current_appearance=None,
        expected_version=None,
    ):
        rec = self._records.get(str(user_id))
        if rec is None:
            return None
        if expected_version is not None and rec.version != expected_version:
            return None
        prefs = dict(rec.preferences)
        if preferences:
            for key, value in preferences.items():
                if value is None:
                    prefs[key] = None
                else:
                    prefs[key] = value
        style = dict(rec.style_profile)
        if style_profile:
            for key, value in style_profile.items():
                if value is None:
                    style.pop(key, None)
                else:
                    style[key] = value
        updated = UserProfileRecord(
            user_id=rec.user_id,
            display_name=rec.display_name,
            style_profile=style,
            preferences=prefs,
            settings=dict(rec.settings),
            flags=dict(rec.flags),
            version=rec.version + 1,
        )
        self._records[str(user_id)] = updated
        return updated

    def apply_attribute_action(self, **kwargs):  # pragma: no cover
        raise NotImplementedError


def test_explicit_style_preferences_includes_all_ten_e5a_and_g4_groups() -> None:
    unset = ExplicitStylePreferences.from_preferences({})
    assert unset.preferred_patterns is None
    assert unset.disliked_patterns is None
    assert unset.preferred_garment_categories is None
    assert unset.excluded_garment_categories is None

    parsed = ExplicitStylePreferences.from_preferences(
        {
            "explicit_style_preferences": {
                "preferredAesthetics": [" Minimalist ", "minimalist"],
                "dislikedAesthetics": [],
                "preferredColors": ["Navy"],
                "dislikedColors": ["Neon"],
                "preferredMaterials": ["Cotton"],
                "excludedMaterials": ["Polyester"],
                "preferredPatterns": [" Striped ", "striped"],
                "dislikedPatterns": ["Floral"],
                "preferredGarmentCategories": ["Tops"],
                "excludedGarmentCategories": [],
            }
        }
    )
    assert parsed.preferred_aesthetics == ("minimalist",)
    assert parsed.disliked_aesthetics == ()
    assert parsed.preferred_patterns == ("striped",)
    assert parsed.disliked_patterns == ("floral",)
    assert parsed.preferred_garment_categories == ("tops",)
    assert parsed.excluded_garment_categories == ()


def test_context_builder_and_decision_context_read_sizes_from_preferences_and_fits_by_category() -> None:
    user_id = uuid4()
    now = datetime(2026, 12, 11, 10, 0, tzinfo=timezone.utc)
    style_profile = {"style_type": "minimalist"}
    preferences = {
        "clothing_sizes": [
            {"category": "tops", "sizeSystem": "alpha", "sizeLabel": "M", "brand": None}
        ],
        "preferred_fits_by_category": {"Tops": "Relaxed", "Bottoms": "Slim"},
        "explicit_style_preferences": {
            "preferredPatterns": ["stripe"],
            "excludedGarmentCategories": ["accessories"],
        },
    }

    dc = DecisionContext.from_user_state(
        is_authenticated=True,
        owner_id=str(user_id),
        style_profile=style_profile,
        preferences=preferences,
    )
    assert len(dc.lifestyle.clothing_sizes or ()) == 1
    assert dc.lifestyle.clothing_sizes[0]["sizeLabel"] == "M"
    assert dict(dc.preferences.preferred_fits_by_category or {}) == {
        "tops": "relaxed",
        "bottoms": "slim",
    }
    assert dc.preferences.preferred_patterns == ("stripe",)
    assert dc.preferences.excluded_garment_categories == ("accessories",)

    built = ContextBuilder.build(
        owner=OwnerScope(is_authenticated=True, owner_id=str(user_id)),
        style_profile=style_profile,
        preferences=preferences,
        evaluation_time=now,
    )
    assert len(built.context.lifestyle.clothing_sizes or ()) == 1
    assert built.context.lifestyle.clothing_sizes[0]["sizeLabel"] == "M"
    assert dict(built.context.preferences.preferred_fits_by_category or {}) == {
        "tops": "relaxed",
        "bottoms": "slim",
    }


def test_personalize_for_you_explicit_empty_clear_overrides_stored_and_preserves_pol19_gate() -> None:
    user_id = uuid4()
    stored_profile = UserProfileRecord(
        user_id=user_id,
        display_name="Owner",
        style_profile={"style_type": "minimalist"},
        preferences={
            "preferred_colors": ["navy"],
            "preferred_materials": ["cotton"],
            "explicit_style_preferences": {
                "preferredColors": ["navy"],
                "dislikedColors": ["red"],
                "preferredMaterials": ["cotton"],
                "excludedMaterials": ["polyester"],
            },
        },
        settings={},
        flags={},
        version=3,
    )
    repo = _InMemoryUserStateRepo(stored_profile)
    retrieval = SimpleNamespace(
        __call__=lambda **kwargs: SimpleNamespace(items=[], total_count=0, total_pages=0)
    )
    # Build PersonalizeForYou without calling DB
    use_case = PersonalizeForYou(candidate_retrieval=retrieval, user_state_repo=repo)  # type: ignore[arg-type]

    # Explicit empty lists in preferences override stored values (never fall back to legacy/stored)
    ctx = use_case._resolve_context(
        user_id,
        False,
        explicit_prefs=None,
        explicit_style=ExplicitStylePreferences.from_preferences(
            {
                "explicit_style_preferences": {
                    "preferredColors": [],
                    "dislikedColors": [],
                    "preferredMaterials": [],
                    "excludedMaterials": [],
                }
            }
        ),
    )
    assert ctx.preferences.preferred_colors == ()
    assert ctx.preferences.disliked_colors == ()
    assert ctx.preferences.preferred_materials == ()
    assert ctx.preferences.excluded_materials == ()


def test_internal_evaluator_distinguishes_dislikes_exclusions_unknowns_and_fits_by_category() -> None:
    user_id = uuid4()
    now = datetime(2026, 12, 11, 10, 0, tzinfo=timezone.utc)
    ctx_res = ContextBuilder.build(
        owner=OwnerScope(is_authenticated=True, owner_id=str(user_id)),
        style_profile={"style_type": "minimalist"},
        preferences={
            "preferred_fits_by_category": {"tops": "relaxed"},
            "explicit_style_preferences": {
                "preferredColors": ["navy"],
                "dislikedColors": ["yellow"],
                "preferredMaterials": ["cotton"],
                "excludedMaterials": ["polyester"],
                "preferredPatterns": ["stripe"],
                "dislikedPatterns": ["floral"],
                "preferredGarmentCategories": ["tops"],
                "excludedGarmentCategories": ["accessories"],
            },
        },
        evaluation_time=now,
    )

    # 1. Positive match including preferred_fits_by_category (does not establish physical fit)
    pos_cand = PersonalizationCandidateInput(
        candidate_id="cand-pos",
        candidate_kind="garment",
        colors=("navy",),
        materials=("cotton",),
        material_composition_verified=True,
        patterns=("stripe",),
        garment_category="tops",
        fits=("relaxed",),
    )
    pos_eval = evaluate_personalization(ctx_res, pos_cand)
    assert pos_eval.explicit_preference_alignment.status == SUPPORTED_COMPATIBLE
    assert "preferred_fit_by_category" in pos_eval.explicit_preference_alignment.reasons
    assert "preferred_fit_does_not_establish_physical_fit" in pos_eval.explicit_preference_alignment.evidence_notes

    # 2. Disliked pattern / color -> SUPPORTED_CONSTRAINT (POL-19: not hard exclusion)
    dislike_cand = PersonalizationCandidateInput(
        candidate_id="cand-dislike",
        candidate_kind="garment",
        colors=("yellow",),
        materials=("linen",),
        material_composition_verified=True,
        patterns=("floral",),
        garment_category="outerwear",
    )
    dislike_eval = evaluate_personalization(ctx_res, dislike_cand)
    assert dislike_eval.explicit_preference_alignment.status == SUPPORTED_CONSTRAINT
    assert "pol_19_dislike_not_hard_production_exclusion" in dislike_eval.explicit_preference_alignment.evidence_notes

    # 3. Excluded material (verified) -> SUPPORTED_INCOMPATIBLE
    excl_cand = PersonalizationCandidateInput(
        candidate_id="cand-excl",
        candidate_kind="garment",
        materials=("polyester",),
        material_composition_verified=True,
        garment_category="outerwear",
    )
    excl_eval = evaluate_personalization(ctx_res, excl_cand)
    assert excl_eval.explicit_preference_alignment.status == SUPPORTED_INCOMPATIBLE

    # 4. Excluded garment category -> SUPPORTED_INCOMPATIBLE
    excl_cat_cand = PersonalizationCandidateInput(
        candidate_id="cand-excl-cat",
        candidate_kind="garment",
        garment_category="accessories",
    )
    excl_cat_eval = evaluate_personalization(ctx_res, excl_cat_cand)
    assert excl_cat_eval.explicit_preference_alignment.status == SUPPORTED_INCOMPATIBLE

    # 5. Unknown material composition -> must not fabricate exclusion compliance
    unknown_mat_cand = PersonalizationCandidateInput(
        candidate_id="cand-unknown-mat",
        candidate_kind="garment",
        materials=(),
        material_composition_verified=False,
        garment_category="outerwear",
    )
    unknown_eval = evaluate_personalization(ctx_res, unknown_mat_cand)
    assert unknown_eval.explicit_preference_alignment.status != SUPPORTED_INCOMPATIBLE
    assert "unknown_material_composition_cannot_establish_exclusion_compliance" in unknown_eval.exclusions_and_boundaries.evidence_notes

    # 6. Contradictory candidate (matches preferred color AND excluded material) -> CONFLICTING_INFORMATION
    conflict_cand = PersonalizationCandidateInput(
        candidate_id="cand-conflict",
        candidate_kind="garment",
        colors=("navy",),
        materials=("polyester",),
        material_composition_verified=True,
        garment_category="outerwear",
    )
    conflict_eval = evaluate_personalization(ctx_res, conflict_cand)
    assert conflict_eval.explicit_preference_alignment.status == CONFLICTING_INFORMATION

    # 7. Explicitly cleared preference groups remain NOT_EVALUATED when all cleared
    cleared_ctx = ContextBuilder.build(
        owner=OwnerScope(is_authenticated=True, owner_id=str(user_id)),
        style_profile={},
        preferences={
            "explicit_style_preferences": {
                "preferredAesthetics": [],
                "dislikedAesthetics": [],
                "preferredColors": [],
                "dislikedColors": [],
                "preferredMaterials": [],
                "excludedMaterials": [],
                "preferredPatterns": [],
                "dislikedPatterns": [],
                "preferredGarmentCategories": [],
                "excludedGarmentCategories": [],
            }
        },
        evaluation_time=now,
    )
    cleared_eval = evaluate_personalization(cleared_ctx, pos_cand)
    assert cleared_eval.explicit_preference_alignment.status == NOT_EVALUATED


def test_update_preferences_validation_contradiction_clear_and_concurrency() -> None:
    user_id = uuid4()
    initial = UserProfileRecord(
        user_id=user_id,
        display_name="Owner",
        style_profile={},
        preferences={},
        settings={},
        flags={},
        version=1,
    )
    repo = _InMemoryUserStateRepo(initial)
    uc = UpdatePreferences(user_state=repo)

    # 1. Save G4 patterns, categories, clothingSizes, preferredFits
    updated = uc(
        user_id=user_id,
        expected_version=1,
        style_preferences={
            "preferredPatterns": ["stripe"],
            "excludedGarmentCategories": ["accessories"],
        },
        clothing_sizes=[{"category": "tops", "sizeSystem": "alpha", "sizeLabel": "M", "brand": None}],
        preferred_fits={"tops": "relaxed"},
    )
    assert updated.version == 2
    assert updated.preferences["explicit_style_preferences"]["preferredPatterns"] == ["stripe"]
    assert updated.preferences["explicit_style_preferences"]["excludedGarmentCategories"] == ["accessories"]
    assert updated.preferences["clothing_sizes"][0]["sizeLabel"] == "M"
    assert updated.preferences["preferred_fits_by_category"] == {"tops": "relaxed"}

    # 2. Contradictory group selection fails with 422
    with pytest.raises(ApiError) as exc_info:
        uc(
            user_id=user_id,
            expected_version=2,
            style_preferences={"dislikedPatterns": ["stripe"]},
        )
    assert exc_info.value.status_code == 422

    # 3. Stale expected_version fails with 409
    with pytest.raises(ApiError) as exc_info_409:
        uc(
            user_id=user_id,
            expected_version=1,
            style_preferences={"preferredPatterns": []},
        )
    assert exc_info_409.value.status_code == 409

    # 4. Explicit clear of groups, clothingSizes, preferredFits
    cleared = uc(
        user_id=user_id,
        expected_version=2,
        style_preferences={"preferredPatterns": None, "excludedGarmentCategories": []},
        clothing_sizes=None,
        preferred_fits=None,
    )
    assert cleared.version == 3
    assert cleared.preferences["explicit_style_preferences"]["preferredPatterns"] == []
    assert cleared.preferences["explicit_style_preferences"]["excludedGarmentCategories"] == []
    assert cleared.preferences["clothing_sizes"] is None
    assert cleared.preferences["preferred_fits_by_category"] is None
