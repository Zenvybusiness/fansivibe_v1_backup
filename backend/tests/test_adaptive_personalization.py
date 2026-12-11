"""Focused tests for D4.6 — Adaptive Personalization and Changing Preferences."""

from __future__ import annotations

import ast
from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import uuid4

import pytest

from app.application.combined_appearance_evaluation import evaluate_combined_appearance_internal
from app.application.decision_composition import SharedDecisionSession
from app.application.fashion_evaluation import (
    build_queries_for_fashion_candidates,
    evaluate_fashion_candidates_internal,
)
from app.application.knowledge_gates import inspect_guidance_gate_dormancy
from app.application.knowledge_resolution import resolve_domain_knowledge
from app.application.personalization_evaluation import evaluate_personalization_internal
from app.data.ffo.corpus import load_documents
from app.domain.learning_controls import LearningControls
from app.domain.ports.repositories import (
    DiscoveryEventRecord,
    FeedbackEventRecord,
    SavedLookRecord,
    WardrobeItemRecord,
    WearEventRecord,
)
from app.domain.preference_suggestions import (
    FRESHNESS,
    MAX_TRANSITIONS,
    MIN_TARGETS,
    FavoriteTransition,
)
from app.domain.services.appearance_evaluation import (
    CONFLICTING_INFORMATION,
    INFORMATION_AVAILABLE,
    NOT_EVALUATED,
    POLICY_BLOCKED,
    SUPPORTED_COMPATIBLE,
    SUPPORTED_CONSTRAINT,
    SUPPORTED_FEASIBLE,
    SUPPORTED_INCOMPATIBLE,
    UNKNOWN,
)
from app.domain.services.combined_appearance_evaluation import CombinedAppearanceRequest
from app.domain.services.complete_looks_consumer import evaluate_complete_looks_from_combined_input
from app.domain.services.context_builder import (
    ContextBuildResult,
    ContextBuilder,
    OwnerIsolationError,
)
from app.domain.services.decision_context import OwnerScope, RequestContext
from app.domain.services.fashion_evaluation import FashionCandidateInput
from app.domain.services.goal_evaluation import SyntheticGoalEvaluationSpec
from app.domain.services.grooming_consumer import evaluate_grooming_from_combined_input
from app.domain.services.hairstyle_consumer import evaluate_hairstyle_from_combined_input
from app.domain.services.look_feed_consumer import evaluate_look_feed_from_combined_input
from app.domain.services.outfit_consumer import evaluate_outfit_from_combined_input
from app.domain.services.personalization_evaluation import (
    PersonalizationCandidateInput,
    evaluate_personalization,
)
from app.domain.services.product_consumer import evaluate_product_personalization_from_combined_input
from app.domain.value_objects import WeatherContext
from app.infrastructure.external.knowledge import CatalogKnowledgeSource


BACKEND_ROOT = Path(__file__).resolve().parents[1]
_NOW = datetime(2026, 12, 10, 12, 0, tzinfo=timezone.utc)
_OWNER_UUID = uuid4()
_OWNER_ID = str(_OWNER_UUID)


def _build_ctx(
    *,
    owner_id: str | None = _OWNER_ID,
    is_authenticated: bool = True,
    session_id: str | None = None,
    preferences: dict | None = None,
    style_profile: dict | None = None,
    learning_controls: LearningControls | None = None,
    wardrobe_item_ids: tuple[str, ...] | None = None,
    saved_look_ids: tuple[str, ...] | None = None,
    favorite_product_ids: tuple[str, ...] | None = None,
    feedback_signals: tuple[dict, ...] | None = None,
    request_context: RequestContext | None = None,
    attribute_history_enabled: bool = False,
    evaluation_time: datetime | None = _NOW,
    weather_max_age_seconds: int | None = None,
) -> ContextBuildResult:
    owner = (
        OwnerScope.authenticated(owner_id=owner_id or _OWNER_ID)
        if is_authenticated
        else OwnerScope.guest(session_id=session_id)
    )
    prefs = dict(preferences or {})
    return ContextBuilder.build(
        owner=owner,
        preferences=prefs,
        style_profile=style_profile,
        learning_controls=learning_controls or LearningControls(enabled=True, cutoff=None),
        preferred_look_ids=prefs.get("preferred_look_ids", prefs.get("preferredLookIds", ())),
        excluded_look_ids=prefs.get("excluded_look_ids", prefs.get("excludedLookIds", ())),
        wardrobe_item_ids=wardrobe_item_ids,
        saved_look_ids=saved_look_ids,
        favorite_product_ids=favorite_product_ids,
        feedback_signals=feedback_signals,
        attribute_history_enabled=attribute_history_enabled,
        request_context=request_context or RequestContext(),
        evaluation_time=evaluation_time,
        weather_max_age_seconds=weather_max_age_seconds,
    )


def test_d46_pure_domain_ast_boundary():
    """Verify domain personalization modules remain pure Python without app/infra leaks."""
    for rel in (
        "app/domain/services/personalization_evaluation.py",
        "app/domain/services/behavioral_evaluation.py",
        "app/domain/services/goal_evaluation.py",
    ):
        src = (BACKEND_ROOT / rel).read_text(encoding="utf-8")
        tree = ast.parse(src)
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    assert not alias.name.startswith(
                        ("fastapi", "sqlalchemy", "httpx", "requests", "os", "app.application", "app.infrastructure")
                    ), f"Forbidden import {alias.name!r} in {rel}"
            elif isinstance(node, ast.ImportFrom) and node.module:
                assert not node.module.startswith(
                    ("fastapi", "sqlalchemy", "httpx", "requests", "os", "app.application", "app.infrastructure")
                ), f"Forbidden import {node.module!r} in {rel}"


def test_d46_adaptive_explicit_preferences_and_counterfactuals():
    """Verify before-and-after counterfactuals across explicit preference, practical, and goal updates."""
    cand = PersonalizationCandidateInput(
        candidate_id="garment-linen-navy",
        candidate_kind="garment",
        look_id="look-tailored-1",
        garment_category="shirt",
        colors=("navy",),
        materials=("linen",),
        patterns=("solid",),
        fits=("relaxed",),
        aesthetics=("minimalist",),
        occasions=("casual",),
        maintenance_level="high",
        price=120.0,
        currency="USD",
        target_attributes=("minimalist",),
    )
    unrelated_cand = PersonalizationCandidateInput(
        candidate_id="garment-wool-olive",
        candidate_kind="garment",
        look_id="look-other-2",
        garment_category="trousers",
        colors=("olive",),
        materials=("wool",),
        patterns=("striped",),
        fits=("slim",),
        aesthetics=("punk",),
        occasions=("formal",),
        maintenance_level="low",
    )

    # 1. Preferred & disliked colors
    raw_prefs_before = {"explicit_style_preferences": {"preferredColors": ["black"]}}
    ctx_before = _build_ctx(preferences=raw_prefs_before)
    res_before = evaluate_personalization(ctx_before, cand)
    assert res_before.explicit_preference_alignment.status == INFORMATION_AVAILABLE
    assert "preferred_color" not in res_before.explicit_preference_alignment.reasons

    raw_prefs_after = {"explicit_style_preferences": {"preferredColors": ["navy"]}}
    ctx_after = _build_ctx(preferences=raw_prefs_after)
    res_after = evaluate_personalization(ctx_after, cand)
    assert res_after.explicit_preference_alignment.status == SUPPORTED_COMPATIBLE
    assert "exact_preferred_color" in res_after.explicit_preference_alignment.reasons
    # Unrelated candidate remains unaffected
    assert "exact_preferred_color" not in evaluate_personalization(ctx_after, unrelated_cand).explicit_preference_alignment.reasons
    # Stored dict was not mutated
    assert raw_prefs_before["explicit_style_preferences"]["preferredColors"] == ["black"]

    # Disliked color added (POL-19 soft constraint, not hard exclusion)
    res_disliked = evaluate_personalization(
        _build_ctx(preferences={"explicit_style_preferences": {"dislikedColors": ["navy"]}}),
        cand,
    )
    assert res_disliked.explicit_preference_alignment.status == SUPPORTED_CONSTRAINT
    assert res_disliked.exclusions_and_boundaries.status == SUPPORTED_CONSTRAINT

    # 2. Preferred & excluded materials
    res_mat_excl = evaluate_personalization(
        _build_ctx(preferences={"explicit_style_preferences": {"excludedMaterials": ["linen"]}}),
        cand,
    )
    assert res_mat_excl.exclusions_and_boundaries.status == SUPPORTED_INCOMPATIBLE

    # 3. Garment categories, fits, patterns, aesthetics, looks
    for prefs_dict, expected_status in (
        ({"explicit_style_preferences": {"preferredGarmentCategories": ["shirt"]}}, SUPPORTED_COMPATIBLE),
        ({"explicit_style_preferences": {"excludedGarmentCategories": ["shirt"]}}, SUPPORTED_INCOMPATIBLE),
        ({"explicit_style_preferences": {"preferredPatterns": ["solid"]}}, SUPPORTED_COMPATIBLE),
        ({"explicit_style_preferences": {"dislikedPatterns": ["solid"]}}, SUPPORTED_CONSTRAINT),
        ({"preferred_fits": ["relaxed"]}, SUPPORTED_COMPATIBLE),
        ({"explicit_style_preferences": {"preferredAesthetics": ["minimalist"]}}, SUPPORTED_COMPATIBLE),
        ({"explicit_style_preferences": {"dislikedAesthetics": ["minimalist"]}}, SUPPORTED_CONSTRAINT),
        ({"preferred_look_ids": ["look-tailored-1"]}, SUPPORTED_COMPATIBLE),
        ({"excluded_look_ids": ["look-tailored-1"]}, SUPPORTED_INCOMPATIBLE),
    ):
        res = evaluate_personalization(_build_ctx(preferences=prefs_dict), cand)
        assert res.explicit_preference_alignment.status == expected_status

    # 4. Maintenance preference & practical restrictions
    res_maint_low = evaluate_personalization(
        _build_ctx(preferences={"maintenance_preference": "low"}),
        cand,
    )
    assert res_maint_low.practical_preference_alignment.status == SUPPORTED_INCOMPATIBLE
    res_maint_high = evaluate_personalization(
        _build_ctx(preferences={"maintenance_preference": "high"}),
        cand,
    )
    assert res_maint_high.practical_preference_alignment.status == INFORMATION_AVAILABLE

    res_prac_before = evaluate_personalization(_build_ctx(preferences={}), cand)
    assert res_prac_before.practical_preference_alignment.status == NOT_EVALUATED
    res_prac_after = evaluate_personalization(
        _build_ctx(preferences={"practical_restrictions": "allergy to linen"}),
        cand,
    )
    assert res_prac_after.practical_preference_alignment.status == POLICY_BLOCKED

    # 5. Goals & desired changes (POL-15 preserved + isolated synthetic goal counterfactual)
    res_goal_real = evaluate_personalization(
        _build_ctx(preferences={"appearance_goals": "look sharper"}),
        cand,
    )
    assert res_goal_real.goal_alignment.status == POLICY_BLOCKED
    assert "POL-15" in res_goal_real.policy_blocked_fields.get("goal_alignment", ())

    syn_spec = SyntheticGoalEvaluationSpec(
        spec_id="d46-syn-goal-1",
        aligned_candidate_ids=(cand.candidate_id,),
        desired_change_attributes=("minimalist",),
        required_preserved_characteristics=("relaxed",),
    )
    res_goal_syn = evaluate_personalization(_build_ctx(), cand, synthetic_goal_spec=syn_spec)
    assert res_goal_syn.is_synthetic is True
    assert res_goal_syn.goal_alignment.status == SUPPORTED_COMPATIBLE


def test_d46_explicit_corrections_clears_immutability_and_stale_prevention():
    """Verify corrections, clears, immutable prior snapshots, and stale context prevention."""
    # 1. Explicit correction affects subsequent evaluations, while previous snapshot stays immutable
    sp_before = {"hair_type": "straight", "beard_present": False}
    ctx_before = _build_ctx(style_profile=sp_before)
    snap_before = evaluate_personalization(ctx_before)

    sp_after = {
        "hair_type": "wavy",
        "_provenance_hair_type": {
            "value": "wavy",
            "source": "manual_correction",
            "confirmed_by_user": True,
        },
        "beard_present": False,
    }
    ctx_after = _build_ctx(style_profile=sp_after)
    snap_after = evaluate_personalization(
        ctx_after,
        feedback_records=[
            FeedbackEventRecord(
                id=uuid4(),
                user_id=_OWNER_UUID,
                target_look_id="look-1",
                target_saved_look_id=None,
                rating="like",
                reason=None,
                idempotency_key="d46-corr-fb",
                occurred_at=_NOW - timedelta(days=10),
            )
        ],
    )
    # Previous snapshot remains unchanged
    assert snap_before.trace.corrected_fields == ()
    assert snap_before.personal_input.explicit_corrections == {}
    assert ctx_before.context.appearance.hair.hair_type == "straight"
    # Updated snapshot reflects explicit correction and protects it over behavioral evidence
    assert snap_after.trace.corrected_fields == ("hair_type",)
    assert "explicit_correction_protected_over_behavioral_evidence" in snap_after.trace.limitations

    # 2. Explicitly cleared field does NOT revive legacy style_type or erase unrelated preferences
    ctx_cleared = _build_ctx(
        preferences={
            "style_type": "streetwear",
            "explicit_style_preferences": {
                "preferredAesthetics": [],
                "preferredMaterials": ["linen"],
            },
        }
    )
    res_cleared = evaluate_personalization(
        ctx_cleared,
        PersonalizationCandidateInput(
            candidate_id="c-streetwear-linen",
            candidate_kind="garment",
            aesthetics=("streetwear",),
            materials=("linen",),
        ),
    )
    assert res_cleared.explicit_wants["preferred_aesthetics"] == ()
    assert "preferred_aesthetics" in res_cleared.cleared_fields
    assert res_cleared.explicit_wants["preferred_materials"] == ("linen",)
    assert res_cleared.explicit_preference_alignment.status == SUPPORTED_COMPATIBLE
    assert "preferred_material" in res_cleared.explicit_preference_alignment.reasons
    assert "preferred_aesthetic" not in res_cleared.explicit_preference_alignment.reasons

    # 3. Missing (None) remains distinct from explicitly cleared (())
    ctx_missing = _build_ctx(preferences={"explicit_style_preferences": {"preferredMaterials": ["linen"]}})
    res_missing = evaluate_personalization(ctx_missing)
    assert res_missing.explicit_wants["preferred_aesthetics"] is None
    assert "preferred_aesthetics" in res_missing.unknown_fields
    assert "preferred_aesthetics" not in res_missing.cleared_fields

    # 4. Stale weather & SharedDecisionSession.for_task_request stripping prior request.* traces
    stale_time = _NOW - timedelta(hours=12)
    weather_stale = WeatherContext(
        temperature_c=18.0,
        apparent_temperature_c=17.0,
        weather_code=1,
        condition_code="clear",
        condition_text="Clear",
        forecast_timestamp=stale_time,
        retrieved_at=stale_time,
    )
    ctx_stale = _build_ctx(
        request_context=RequestContext(
            occasion="work",
            weather=weather_stale,
            weather_freshness_timestamp=stale_time,
        ),
        weather_max_age_seconds=3600,
    )
    res_stale = evaluate_personalization(ctx_stale)
    assert res_stale.personal_input.weather_is_stale is True
    assert "stale_weather_context" in res_stale.evidence_and_uncertainty.evidence_notes

    session = SharedDecisionSession(
        base_context_result=ctx_stale,
        operational_source=CatalogKnowledgeSource(),
        evaluation_time=_NOW,
        weather_max_age_seconds=3600,
    )
    fresh_time = _NOW - timedelta(minutes=5)
    weather_fresh = WeatherContext(
        temperature_c=19.0,
        apparent_temperature_c=18.5,
        weather_code=1,
        condition_code="clear",
        condition_text="Clear",
        forecast_timestamp=fresh_time,
        retrieved_at=fresh_time,
    )
    fresh_ctx = session.for_task_request(
        RequestContext(
            occasion="evening",
            weather=weather_fresh,
            weather_freshness_timestamp=fresh_time,
        ),
        evaluation_time=_NOW,
    )
    res_fresh = evaluate_personalization(fresh_ctx)
    assert res_fresh.personal_input.weather_is_stale is False
    assert res_stale.personal_input.weather_is_stale is True  # prior snapshot unchanged


def test_d46_changing_behavioral_evidence_and_learning_controls():
    """Verify saved looks, favorite transitions, feedback, wear/wardrobe, learning toggle, and cutoff."""
    p1 = uuid4()
    p2 = uuid4()
    cand = PersonalizationCandidateInput(
        candidate_id=str(p1),
        candidate_kind="garment",
        look_id="look-sav-1",
        colors=("navy",),
        materials=("cotton",),
    )

    # 1. Saved look added
    res_no_save = evaluate_personalization(_build_ctx(), cand)
    assert res_no_save.behavioral_evaluation.candidate_positive_evidence == ()
    res_with_save = evaluate_personalization(
        _build_ctx(),
        cand,
        saved_look_records=[
            SavedLookRecord(
                id=uuid4(),
                look_id="look-sav-1",
                title="Navy Cotton",
                snapshot={"item_ids": [str(p1)]},
                source_run_id=None,
                created_at=_NOW - timedelta(days=2),
            )
        ],
    )
    assert any("saved_look:saved_look:look-sav-1" in e for e in res_with_save.behavioral_evaluation.candidate_positive_evidence)

    # 2. Item favorited -> unfavorited
    res_fav = evaluate_personalization(
        _build_ctx(),
        cand,
        favorite_transitions=[
            FavoriteTransition(target=p1, active=True, observed_at=_NOW - timedelta(days=1), attributes={"color": "navy"})
        ],
        evaluation_time=_NOW,
    )
    assert any("product_save" in e for e in res_fav.behavioral_evaluation.candidate_positive_evidence)

    res_unfav = evaluate_personalization(
        _build_ctx(),
        cand,
        favorite_transitions=[
            FavoriteTransition(target=p1, active=False, observed_at=_NOW, attributes={"color": "navy"}),
            FavoriteTransition(target=p1, active=True, observed_at=_NOW - timedelta(days=1), attributes={"color": "navy"}),
        ],
        evaluation_time=_NOW,
    )
    assert any("product_unsave" in e for e in res_unfav.behavioral_evaluation.candidate_negative_evidence)
    assert res_unfav.behavioral_evaluation.duplicate_signals_dropped >= 1

    # 3. Positive / negative feedback & wear / wardrobe evidence
    res_fb_neg = evaluate_personalization(
        _build_ctx(),
        cand,
        feedback_records=[
            FeedbackEventRecord(
                id=uuid4(),
                user_id=_OWNER_UUID,
                target_look_id="look-sav-1",
                target_saved_look_id=None,
                rating="dislike",
                reason=None,
                idempotency_key="d46-neg-fb",
                occurred_at=_NOW - timedelta(hours=3),
            )
        ],
    )
    assert any("feedback_dislike" in e for e in res_fb_neg.behavioral_evaluation.candidate_negative_evidence)

    res_wear_wardrobe = evaluate_personalization(
        _build_ctx(),
        cand,
        wardrobe_items=[
            WardrobeItemRecord(id=p1, user_id=_OWNER_UUID, name="Navy Tee", category="tops", color="navy", material="cotton", image_ref="w/1.jpg", is_favorite=True, created_at=_NOW - timedelta(days=5), updated_at=_NOW - timedelta(days=5)),
            WardrobeItemRecord(id=p2, user_id=_OWNER_UUID, name="Navy Trousers", category="bottoms", color="navy", material="cotton", image_ref="w/2.jpg", is_favorite=False, created_at=_NOW - timedelta(days=5), updated_at=_NOW - timedelta(days=5)),
        ],
        wear_records=[
            WearEventRecord(id=uuid4(), user_id=_OWNER_UUID, wardrobe_item_id=p1, wear_group_id=uuid4(), idempotency_key="d46-w-1", worn_at=_NOW - timedelta(days=1), created_at=_NOW - timedelta(days=1)),
        ],
    )
    assert any("wear:wear_event" in e for e in res_wear_wardrobe.behavioral_evaluation.candidate_repeated_usage_evidence)
    assert any("wardrobe_favorite" in e for e in res_wear_wardrobe.behavioral_evaluation.candidate_positive_evidence)

    # 4. Learning disabled -> reenabled, and cutoff transitions
    fb = [
        FeedbackEventRecord(
            id=uuid4(),
            user_id=_OWNER_UUID,
            target_look_id="look-sav-1",
            target_saved_look_id=None,
            rating="like",
            reason=None,
            idempotency_key="d46-lc-fb",
            occurred_at=_NOW - timedelta(days=5),
        )
    ]
    res_disabled = evaluate_personalization(
        _build_ctx(learning_controls=LearningControls(enabled=False)),
        cand,
        feedback_records=fb,
    )
    assert res_disabled.behavioral_learning_applicability.status == POLICY_BLOCKED
    assert res_disabled.behavioral_evaluation.signal_eligible_count == 0

    res_cutoff_excl = evaluate_personalization(
        _build_ctx(learning_controls=LearningControls(enabled=True, cutoff=_NOW - timedelta(days=2))),
        cand,
        feedback_records=fb,
    )
    assert res_cutoff_excl.behavioral_evaluation.signal_eligible_count == 0

    res_cutoff_incl = evaluate_personalization(
        _build_ctx(learning_controls=LearningControls(enabled=True, cutoff=_NOW - timedelta(days=10))),
        cand,
        feedback_records=fb,
    )
    assert res_cutoff_incl.behavioral_evaluation.signal_eligible_count == 1


def test_d46_preference_suggestions_accepted_vs_dismissed_vs_suggested():
    """Verify E7B suggestion semantics, non-promotion, acceptance, dismissal, thresholds, and POL-20."""
    cand = PersonalizationCandidateInput(
        candidate_id="garment-navy-1",
        candidate_kind="garment",
        colors=("navy",),
    )
    transitions = [
        FavoriteTransition(
            target=uuid4(),
            active=True,
            observed_at=_NOW - timedelta(days=i + 1),
            attributes={"color": "navy"},
        )
        for i in range(MIN_TARGETS)
    ]

    # 1. Supported E7B suggestion is NOT an accepted explicit preference
    res_suggested = evaluate_personalization(
        _build_ctx(),
        cand,
        favorite_transitions=transitions,
        evaluation_time=_NOW,
    )
    assert "preferredColors:navy" in res_suggested.behavioral_evaluation.e7b_eligible_suggestions
    assert res_suggested.explicit_wants["preferred_colors"] is None
    assert res_suggested.explicit_preference_alignment.status == UNKNOWN
    assert "e7b_suggestion_is_not_accepted_preference" in res_suggested.trace.limitations
    assert "preference_suggestion_acceptance_history_unavailable" in res_suggested.trace.limitations

    # 2. Explicitly accepted preference moves into User Model explicit_style_preferences
    res_accepted = evaluate_personalization(
        _build_ctx(preferences={"explicit_style_preferences": {"preferredColors": ["navy"]}}),
        cand,
        favorite_transitions=transitions,
        evaluation_time=_NOW,
    )
    assert "preferredColors:navy" not in res_accepted.behavioral_evaluation.e7b_eligible_suggestions
    assert res_accepted.explicit_wants["preferred_colors"] == ("navy",)
    assert res_accepted.explicit_preference_alignment.status == SUPPORTED_COMPATIBLE

    # 3. Dismissed or removed suggestion is suppressed
    res_dismissed = evaluate_personalization(
        _build_ctx(),
        cand,
        favorite_transitions=transitions,
        dismissed_suggestions={"preferredColors": ["navy"]},
        evaluation_time=_NOW,
    )
    assert "preferredColors:navy" not in res_dismissed.behavioral_evaluation.e7b_eligible_suggestions
    assert "preferredColors:navy" in res_dismissed.behavioral_evaluation.e7b_dismissed_suggestions
    assert res_dismissed.explicit_preference_alignment.status == UNKNOWN

    # 4. Freshness window (90 days) & threshold (< 3) & POL-20 attribute_history inactive
    stale_transitions = [
        FavoriteTransition(
            target=uuid4(),
            active=True,
            observed_at=_NOW - FRESHNESS - timedelta(days=1),
            attributes={"color": "navy"},
        )
        for _ in range(MIN_TARGETS)
    ]
    res_stale_sug = evaluate_personalization(
        _build_ctx(attribute_history_enabled=True),
        cand,
        favorite_transitions=stale_transitions,
        evaluation_time=_NOW,
    )
    assert res_stale_sug.behavioral_evaluation.e7b_eligible_suggestions == ()
    assert "attribute_history_not_activated_under_POL-20" in res_stale_sug.trace.limitations

    # Too many transitions (> MAX_TRANSITIONS)
    over_limit = [
        FavoriteTransition(
            target=uuid4(),
            active=True,
            observed_at=_NOW - timedelta(days=1),
            attributes={"color": "navy"},
        )
        for _ in range(MAX_TRANSITIONS + 1)
    ]
    res_over = evaluate_personalization(_build_ctx(), cand, favorite_transitions=over_limit, evaluation_time=_NOW)
    assert res_over.behavioral_evaluation.e7b_eligible_suggestions == ()
    assert "e7b_max_transitions_exceeded" in res_over.trace.limitations


def test_d46_persistent_vs_temporary_request_personalization():
    """Verify SharedDecisionSession.for_task_request keeps temporary requests separate from persistent prefs."""
    base_ctx = _build_ctx(
        preferences={
            "explicit_style_preferences": {"preferredColors": ["navy"]},
            "preferred_occasions": ["casual"],
        }
    )
    session = SharedDecisionSession(
        base_context_result=base_ctx,
        operational_source=CatalogKnowledgeSource(),
        evaluation_time=_NOW,
    )
    cand = PersonalizationCandidateInput(
        candidate_id="beard-boxed",
        candidate_kind="beard",
        look_id="boxed-beard",
        colors=("navy",),
        occasions=("formal",),
        price=150.0,
        currency="USD",
    )

    res_task_1 = evaluate_personalization_internal(
        session=session,
        request_context=RequestContext(occasion="formal", request_budget_cap=100.0, request_budget_currency="USD"),
        evaluation_time=_NOW,
        candidate=cand,
        requested_beard_style="boxed-beard",
        requested_palette="cool-navy",
    )
    assert res_task_1.practical_preference_alignment.status == SUPPORTED_INCOMPATIBLE
    assert "requested_beard_style_match" in res_task_1.explicit_preference_alignment.reasons
    # Persistent preferences remain untouched
    assert res_task_1.explicit_wants["preferred_occasions"] == ("casual",)
    assert res_task_1.explicit_wants["preferred_colors"] == ("navy",)

    # Second task with different budget and no requested_beard_style does not inherit task 1 temporary state
    res_task_2 = evaluate_personalization_internal(
        session=session,
        request_context=RequestContext(occasion="casual", request_budget_cap=200.0, request_budget_currency="USD"),
        evaluation_time=_NOW,
        candidate=cand,
    )
    assert res_task_2.practical_preference_alignment.status == SUPPORTED_FEASIBLE
    assert "requested_beard_style_match" not in res_task_2.explicit_preference_alignment.reasons
    assert session.base_context_result.context.request.occasion is None


def test_d46_d2_appearance_and_d3_fashion_adaptation_and_conflicts():
    """Verify actual D2 appearance and D3 fashion reevaluation, conflict protection, and isolation."""
    source = CatalogKnowledgeSource()

    # 1. D2 appearance adaptation: updating hair_type / beard_present / preferred_look_ids
    ctx_d2_before = _build_ctx(
        style_profile={"face_shape": "oval", "hair_type": "straight", "beard_present": False},
        preferences={"preferred_look_ids": ["textured-crop"]},
    )
    res_d2_before = evaluate_combined_appearance_internal(
        ctx_d2_before,
        request=CombinedAppearanceRequest(
            decision_task="d46_d2_before",
            hairstyle_candidate_ids=("textured-crop",),
        ),
        evaluation_time=_NOW,
    )
    assert res_d2_before.personalization_evaluation is not None
    assert res_d2_before.personalization_evaluation.explicit_preference_alignment.status == SUPPORTED_COMPATIBLE

    ctx_d2_after = _build_ctx(
        style_profile={"face_shape": "oval", "hair_type": "curly", "beard_present": True, "beard_length": "short"},
        preferences={"excluded_look_ids": ["textured-crop"]},
    )
    res_d2_after = evaluate_combined_appearance_internal(
        ctx_d2_after,
        request=CombinedAppearanceRequest(
            decision_task="d46_d2_after",
            hairstyle_candidate_ids=("textured-crop",),
            beard_candidate_ids=("short-boxed-beard",),
        ),
        evaluation_time=_NOW,
    )
    assert res_d2_after.personalization_evaluation is not None
    assert res_d2_after.personalization_evaluation.exclusions_and_boundaries.status == SUPPORTED_INCOMPATIBLE

    # 2. D3 fashion adaptation: preferred color & material exclusion changes while physical feasibility stays independent
    f_cand = FashionCandidateInput(
        candidate_id="d3-shirt-navy-wool",
        fashion_category="garment",
        source_kind="catalog_product",
        category="tops",
        color="navy",
        material="wool",
        fit="relaxed",
        price=90.0,
        currency="USD",
    )
    ctx_d3_before = _build_ctx(preferences={"explicit_style_preferences": {"preferredColors": ["black"]}})
    d3_before = evaluate_fashion_candidates_internal(
        ctx_d3_before,
        [f_cand],
        operational_source=source,
        evaluation_time=_NOW,
    ).evaluations[0]
    assert d3_before.personalization_evaluation.explicit_preference_alignment.status == INFORMATION_AVAILABLE
    assert "exact_preferred_color" not in d3_before.personalization_evaluation.explicit_preference_alignment.reasons

    ctx_d3_after = _build_ctx(preferences={"explicit_style_preferences": {"preferredColors": ["navy"], "excludedMaterials": ["wool"]}})
    d3_after = evaluate_fashion_candidates_internal(
        ctx_d3_after,
        [f_cand],
        operational_source=source,
        evaluation_time=_NOW,
    ).evaluations[0]
    assert d3_after.personalization_evaluation.exclusions_and_boundaries.status == SUPPORTED_INCOMPATIBLE
    assert d3_after.personalization_evaluation.preference_conflicts.status == CONFLICTING_INFORMATION

    # 3. Conflict protection: behavioral positive evidence cannot override explicit exclusion
    p_excl = uuid4()
    res_conflict = evaluate_personalization(
        _build_ctx(preferences={"explicit_style_preferences": {"excludedMaterials": ["wool"]}}),
        PersonalizationCandidateInput(
            candidate_id=str(p_excl),
            candidate_kind="garment",
            materials=("wool",),
        ),
        favorite_transitions=[
            FavoriteTransition(target=p_excl, active=True, observed_at=_NOW - timedelta(days=1), attributes={"material": "wool"})
        ],
        evaluation_time=_NOW,
    )
    assert res_conflict.exclusions_and_boundaries.status == SUPPORTED_INCOMPATIBLE
    assert res_conflict.preference_conflicts.status == CONFLICTING_INFORMATION

    # 4. Owner & guest isolation
    other_owner_fb = [
        FeedbackEventRecord(
            id=uuid4(),
            user_id=uuid4(),
            target_look_id="look-1",
            target_saved_look_id=None,
            rating="like",
            reason=None,
            idempotency_key="d46-iso-fb",
            occurred_at=_NOW - timedelta(days=1),
        )
    ]
    with pytest.raises(OwnerIsolationError):
        evaluate_personalization(_build_ctx(is_authenticated=True), feedback_records=other_owner_fb)
    with pytest.raises(OwnerIsolationError):
        evaluate_personalization(_build_ctx(is_authenticated=False, session_id="guest-1"), feedback_records=other_owner_fb)


def test_d46_consumer_parity_dormant_gates_and_corpus_integrity():
    """Verify 6-consumer parity, dormant K8-K14 gates, and 489-doc corpus integrity."""
    source = CatalogKnowledgeSource()
    ctx = _build_ctx(
        style_profile={"face_shape": "oval", "hair_type": "wavy", "beard_present": True, "beard_length": "short"},
        preferences={"explicit_style_preferences": {"preferredColors": ["navy"]}},
    )

    kr = resolve_domain_knowledge(
        context_result=ctx,
        decision_task="d46_parity",
        domain="fashion",
        usage_purpose="internal_evaluation",
        queries=(),
        evaluation_time=_NOW,
    )
    assert evaluate_hairstyle_from_combined_input(kr, knowledge_source=source) is not None
    assert evaluate_grooming_from_combined_input(kr, knowledge_source=source, journey="beard") is not None
    assert evaluate_outfit_from_combined_input(kr, wardrobe_items=()) is not None
    assert evaluate_look_feed_from_combined_input(kr, knowledge_source=source) is not None
    assert evaluate_complete_looks_from_combined_input(kr, catalog_candidates_by_slot={}, wardrobe_items=()) is not None
    assert evaluate_product_personalization_from_combined_input(kr, candidates=(), wardrobe_items=()) is not None

    dormancy = inspect_guidance_gate_dormancy()
    assert len(dormancy) == 7
    assert all((not d.active) and d.reason == "dormant_fail_closed" for d in dormancy)

    docs = load_documents()
    assert len(docs) == 489
