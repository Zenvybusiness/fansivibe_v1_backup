"""Focused tests for D4.7 — Combined Personalization Intelligence."""

from __future__ import annotations

import ast
from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import uuid4

import pytest

from app.application.combined_appearance_evaluation import evaluate_combined_appearance_internal
from app.application.decision_composition import (
    SharedDecisionSession,
    build_ai_stylist_context_summary,
    evaluate_home_today_look_internal,
)
from app.application.fashion_evaluation import (
    evaluate_fashion_candidates_internal,
)
from app.application.knowledge_gates import inspect_guidance_gate_dormancy
from app.application.knowledge_resolution import resolve_domain_knowledge
from app.application.personalization_evaluation import evaluate_personalization_internal
from app.data.ffo.corpus import load_documents
from app.domain.learning_controls import LearningControls
from app.domain.ports.repositories import (
    FeedbackEventRecord,
    SavedLookRecord,
    WardrobeItemRecord,
)
from app.domain.preference_suggestions import FavoriteTransition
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
from app.domain.services.fashion_evaluation import (
    FashionCandidateInput,
    SyntheticFashionConstraintSpec,
)
from app.domain.services.goal_evaluation import (
    GoalCandidateContext,
    SyntheticGoalEvaluationSpec,
)
from app.domain.services.grooming_consumer import evaluate_grooming_from_combined_input
from app.domain.services.hairstyle_consumer import evaluate_hairstyle_from_combined_input
from app.domain.services.look_feed_consumer import evaluate_look_feed_from_combined_input
from app.domain.services.outfit_consumer import evaluate_outfit_from_combined_input
from app.domain.services.outfit_evaluation import OutfitComponentInput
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


def test_d47_pure_domain_ast_boundary_and_no_aggregate_score():
    """Verify domain personalization modules remain pure Python and never expose aggregate scores."""
    for rel in (
        "app/domain/services/personalization_evaluation.py",
        "app/domain/services/goal_evaluation.py",
        "app/domain/services/behavioral_evaluation.py",
        "app/domain/services/combined_appearance_evaluation.py",
        "app/domain/services/fashion_evaluation.py",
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

    ctx = _build_ctx(preferences={"explicit_style_preferences": {"preferredColors": ["navy"]}})
    res = evaluate_personalization_internal(
        context_result=ctx,
        candidate=PersonalizationCandidateInput(
            candidate_id="c1",
            candidate_kind="garment",
            colors=("navy",),
        ),
    )
    assert not hasattr(res, "overall_score")
    assert not hasattr(res, "personalization_score")
    assert len(res.as_dimension_map()) == 9


def test_d47_complete_d2_combined_personalization_and_isolation():
    """Verify complete D2 personalization: hairstyle, beard, grooming isolation, goals, behavioral, and no merging."""
    # 1. Preferred hairstyle + neutral beard: must NOT merge into undifferentiated SUPPORTED_COMPATIBLE
    ctx_d2 = _build_ctx(
        style_profile={"face_shape": "oval", "hair_type": "wavy", "beard_present": True},
        preferences={
            "preferred_look_ids": ["textured_quiff"],
            "excluded_look_ids": ["full_beard"],
            "appearance_goals": "sharper jawline framing",
            "desired_changes": ["sharper jawline"],
            "characteristics_to_preserve": ["natural wave"],
            "maintenance_preference": "low",
        },
        saved_look_ids=("textured_quiff",),
    )
    saved_rec = SavedLookRecord(
        id=uuid4(),
        look_id="textured_quiff",
        title="Textured Quiff",
        snapshot={"item_ids": []},
        source_run_id=None,
        created_at=_NOW - timedelta(days=2),
        source_context="discover",
    )
    res_partial = evaluate_combined_appearance_internal(
        ctx_d2,
        request=CombinedAppearanceRequest(
            decision_task="d47_d2_partial",
            include_hairstyle=True,
            hairstyle_candidate_ids=("textured_quiff",),
            include_grooming=True,
            beard_candidate_ids=("short_stubble",),
            grooming_journey="beard",
            saved_look_records=(saved_rec,),
        ),
        evaluation_time=_NOW,
    )
    p_partial = res_partial.personalization_evaluation
    assert p_partial is not None
    assert p_partial.explicit_preference_alignment.status == INFORMATION_AVAILABLE
    assert "partial_component_preference_alignment_only" in p_partial.explicit_preference_alignment.reasons
    assert p_partial.goal_alignment.status == POLICY_BLOCKED
    assert "POL-15" in p_partial.goal_alignment.policy_blockers
    assert p_partial.behavioral_evaluation is not None
    assert "saved_look:saved_look:textured_quiff" in p_partial.behavioral_evaluation.candidate_positive_evidence
    # Detailed facial compatibility, construction, maintenance remain separate
    assert res_partial.hairstyle_result is not None
    assert res_partial.grooming_result is not None
    assert res_partial.practical_and_preferences.hairstyle_maintenance_status == POLICY_BLOCKED

    # 2. General grooming isolation from beard-specific requirements
    res_grooming = evaluate_combined_appearance_internal(
        ctx_d2,
        request=CombinedAppearanceRequest(
            decision_task="d47_d2_grooming_isolated",
            include_grooming=True,
            grooming_journey="grooming",
            requested_beard_style="full_beard",
        ),
        evaluation_time=_NOW,
    )
    p_groom = res_grooming.personalization_evaluation
    assert p_groom is not None
    assert "general_grooming_isolated_from_beard_preferences" in p_groom.explicit_preference_alignment.evidence_notes
    assert "request.requested_beard_style" not in p_groom.explicit_preference_alignment.consumed_personal_fields

    # 3. Excluded look triggers SUPPORTED_INCOMPATIBLE even with positive hairstyle
    res_conflict = evaluate_combined_appearance_internal(
        ctx_d2,
        request=CombinedAppearanceRequest(
            decision_task="d47_d2_conflict",
            include_hairstyle=True,
            hairstyle_candidate_ids=("textured_quiff",),
            include_grooming=True,
            beard_candidate_ids=("full_beard",),
            grooming_journey="beard",
        ),
        evaluation_time=_NOW,
    )
    assert res_conflict.personalization_evaluation is not None
    assert res_conflict.personalization_evaluation.explicit_preference_alignment.status == CONFLICTING_INFORMATION
    assert res_conflict.personalization_evaluation.exclusions_and_boundaries.status == SUPPORTED_INCOMPATIBLE


def test_d47_complete_d3_outfit_personalization_and_material_guards():
    """Verify complete D3 outfit personalization: components, partial alignment, generic vs verified materials, budget."""
    ctx_d3 = _build_ctx(
        style_profile={"style_type": "minimalist", "body_type": "rectangle"},
        preferences={
            "explicit_style_preferences": {
                "preferredAesthetics": ["minimalist"],
                "preferredColors": ["navy"],
                "preferredMaterials": ["cotton"],
                "excludedMaterials": ["wool"],
            },
            "practical_restrictions": ["vegan_only"],
        },
        request_context=RequestContext(request_budget_cap=150.0, request_budget_currency="USD"),
    )

    # 1. Partial outfit: top matches navy/cotton, bottom is unverified material, total cost 180 > 150 cap
    outfit_cand = FashionCandidateInput(
        candidate_id="d47-outfit-1",
        fashion_category="outfit",
        source_kind="catalog_product",
        aesthetic="minimalist",
        outfit_components=(
            OutfitComponentInput(
                component_id="comp-top",
                slot="top",
                category="shirt",
                color="navy",
                material="cotton",
                aesthetic="minimalist",
                price=100.0,
                currency="USD",
            ),
            OutfitComponentInput(
                component_id="comp-bottom",
                slot="bottom",
                category="trousers",
                color="charcoal",
                material=None,
                price=80.0,
                currency="USD",
            ),
        ),
    )
    d3_res = evaluate_fashion_candidates_internal(ctx_d3, [outfit_cand], evaluation_time=_NOW)
    ev = d3_res.evaluations[0]
    p_eval = ev.personalization_evaluation
    assert p_eval is not None
    assert ev.customer_eligible is False
    # Budget exceeded (180 > 150) & practical restrictions -> SUPPORTED_INCOMPATIBLE, not masked by color/aesthetic
    assert p_eval.practical_preference_alignment.status == SUPPORTED_INCOMPATIBLE
    assert "candidate_price_exceeds_request_budget_cap" in p_eval.practical_preference_alignment.reasons
    # Partial component material uncertainty preserved
    assert p_eval.exclusions_and_boundaries.status == UNKNOWN
    assert p_eval.style_identity is not None
    assert p_eval.style_identity.explicit_style_type == "minimalist"

    # 2. Generic MADE_FROM denim must NOT prove cotton or mask excluded wool in blend
    denim_cand = FashionCandidateInput(
        candidate_id="d47-denim-generic",
        fashion_category="garment",
        category="jeans",
        color="navy",
        material=None,
        source_kind="catalog_product",
    )
    d3_denim = evaluate_fashion_candidates_internal(ctx_d3, [denim_cand], evaluation_time=_NOW)
    p_denim = d3_denim.evaluations[0].personalization_evaluation
    assert p_denim is not None
    assert p_denim.exclusions_and_boundaries.status == UNKNOWN

    # 3. Verified wool blend triggers SUPPORTED_INCOMPATIBLE even with preferred navy color
    wool_cand = FashionCandidateInput(
        candidate_id="d47-wool-shirt",
        fashion_category="garment",
        category="shirt",
        color="navy",
        material="wool",
        composition_percentages={"wool": 80, "cotton": 20},
        source_kind="catalog_product",
    )
    d3_wool = evaluate_fashion_candidates_internal(ctx_d3, [wool_cand], evaluation_time=_NOW)
    p_wool = d3_wool.evaluations[0].personalization_evaluation
    assert p_wool is not None
    assert p_wool.exclusions_and_boundaries.status == SUPPORTED_INCOMPATIBLE
    assert p_wool.explicit_preference_alignment.status == CONFLICTING_INFORMATION


def test_d47_behavioral_conflicts_unfavorite_vs_dislike_and_e7b_suggestions():
    """Verify explicit vs behavioral conflicts, unfavorite vs dislike, and E7B suggested vs accepted vs dismissed."""
    # 1. Explicit dislike + positive behavioral signal -> conflict, explicit protected
    ctx = _build_ctx(
        preferences={
            "explicit_style_preferences": {
                "preferredColors": ["navy"],
                "dislikedColors": ["red"],
                "excludedMaterials": ["wool"],
            },
            "appearance_boundaries": "no_tight_collars",
        },
        favorite_product_ids=("prod-red-wool",),
    )
    fb_like = FeedbackEventRecord(
        id=uuid4(),
        user_id=_OWNER_UUID,
        target_look_id="prod-red-wool",
        target_saved_look_id=None,
        rating="like",
        reason="liked style",
        occurred_at=_NOW - timedelta(days=1),
        idempotency_key="fb-like-1",
    )
    res_conflict = evaluate_personalization_internal(
        context_result=ctx,
        candidate=PersonalizationCandidateInput(
            candidate_id="prod-red-wool",
            candidate_kind="garment",
            colors=("red",),
            materials=("wool",),
        ),
        feedback_records=(fb_like,),
        knowledge_result=resolve_domain_knowledge(ctx, decision_task="d47_colors", domain="color", queries=()).knowledge_result,
        evaluation_time=_NOW,
    )
    assert res_conflict.exclusions_and_boundaries.status == POLICY_BLOCKED
    assert "POL-19" in res_conflict.exclusions_and_boundaries.policy_blockers
    assert "excluded_material" in res_conflict.exclusions_and_boundaries.reasons
    assert res_conflict.preference_conflicts.status == CONFLICTING_INFORMATION
    conflict_kinds = {c.conflict_kind for c in res_conflict.preference_conflict_details}
    assert "positive_behavioral_vs_explicit_dislike" in conflict_kinds
    assert "positive_behavioral_vs_explicit_exclusion" in conflict_kinds
    assert "positive_behavioral_vs_practical_or_boundary_restriction" in conflict_kinds

    # 2. Unfavoriting withdraws positive signal (even when passed oldest-first!) without establishing explicit dislike
    t_fav = FavoriteTransition(
        target="prod-unfav",
        active=True,
        observed_at=_NOW - timedelta(days=5),
        attributes={"color": "olive"},
    )
    t_unfav = FavoriteTransition(
        target="prod-unfav",
        active=False,
        observed_at=_NOW - timedelta(days=1),
        attributes={"color": "olive"},
    )
    ctx_unfav = _build_ctx(
        preferences={"explicit_style_preferences": {"preferredColors": ["navy"]}},
        favorite_product_ids=("prod-unfav",),
    )
    res_unfav = evaluate_personalization_internal(
        context_result=ctx_unfav,
        candidate=PersonalizationCandidateInput(
            candidate_id="prod-unfav",
            candidate_kind="garment",
            colors=("olive",),
        ),
        favorite_transitions=(t_fav, t_unfav),
        evaluation_time=_NOW,
    )
    assert res_unfav.behavioral_evaluation is not None
    assert "favorite_transition:product_save:prod-unfav" not in res_unfav.behavioral_evaluation.candidate_positive_evidence
    assert "favorite_transition:product_unsave:prod-unfav" in res_unfav.behavioral_evaluation.candidate_negative_evidence
    assert res_unfav.explicit_dislikes_and_exclusions["disliked_colors"] is None
    assert res_unfav.exclusions_and_boundaries.status != SUPPORTED_INCOMPATIBLE

    # 3. E7B suggested vs dismissed vs accepted preferences
    transitions = tuple(
        FavoriteTransition(
            target=f"prod-olive-{i}",
            active=True,
            observed_at=_NOW - timedelta(days=i + 1),
            attributes={"color": "olive"},
        )
        for i in range(3)
    )
    res_suggested = evaluate_personalization_internal(
        context_result=ctx_unfav,
        candidate=PersonalizationCandidateInput(candidate_id="c-olive", candidate_kind="garment", colors=("olive",)),
        favorite_transitions=transitions,
        evaluation_time=_NOW,
    )
    assert "preferredColors:olive" in res_suggested.inferred_preferences["e7b_eligible_suggestions"]
    # Unaccepted suggestion never mutates explicit_wants
    assert "olive" not in (res_suggested.explicit_wants["preferred_colors"] or ())

    res_dismissed = evaluate_personalization_internal(
        context_result=ctx_unfav,
        candidate=PersonalizationCandidateInput(candidate_id="c-olive", candidate_kind="garment", colors=("olive",)),
        favorite_transitions=transitions,
        dismissed_suggestions={"preferredColors": ["olive"]},
        removed_preferences={"preferredColors": ["navy"]},
        evaluation_time=_NOW,
    )
    assert "preferredColors:olive" not in res_dismissed.inferred_preferences["e7b_eligible_suggestions"]
    assert "preferredColors:olive" in res_dismissed.inferred_preferences["e7b_dismissed_suggestions"]
    assert "preferredColors:navy" in res_dismissed.inferred_preferences["e7b_removed_preferences"]


def test_d47_goal_preservation_and_physical_feasibility_boundaries():
    """Verify explicit goals cannot override physical feasibility, exclusions, or POL-15."""
    ctx_goal = _build_ctx(
        preferences={
            "explicit_style_preferences": {"excludedMaterials": ["wool"]},
            "appearance_goals": "structured winter silhouette",
            "structured_goals": [
                {
                    "goal_id": "g-wool",
                    "category": "fashion",
                    "status": "active",
                    "target": "structured winter silhouette",
                }
            ],
            "desired_changes": ["more structured shoulders"],
            "characteristics_to_preserve": ["soft drape"],
        }
    )
    cand = PersonalizationCandidateInput(
        candidate_id="g-wool-1",
        candidate_kind="garment",
        materials=("wool",),
    )
    spec = SyntheticGoalEvaluationSpec(
        spec_id="d47_goal_conflict",
        goal_id="g-wool",
        aligned_candidate_ids=("g-wool-1",),
        desired_change_attributes=("more structured shoulders",),
        required_preserved_characteristics=("soft drape",),
    )
    goal_cand = GoalCandidateContext(
        candidate_id="g-wool-1",
        candidate_kind="garment",
        materials=("wool",),
        physical_feasibility_status=SUPPORTED_INCOMPATIBLE,
        excluded_material_matches=("wool",),
    )
    res = evaluate_personalization_internal(
        context_result=ctx_goal,
        candidate=cand,
        goal_candidate=goal_cand,
        synthetic_goal_spec=spec,
        evaluation_time=_NOW,
    )
    assert res.exclusions_and_boundaries.status == SUPPORTED_INCOMPATIBLE
    assert res.preference_conflicts.status == CONFLICTING_INFORMATION
    assert res.goal_evaluation is not None
    conflict_kinds = {c.conflict_kind for c in res.goal_evaluation.goal_conflicts}
    assert "goal_vs_physical_feasibility" in conflict_kinds


def test_d47_adaptive_before_after_learning_controls_and_snapshot_immutability():
    """Verify before/after adaptation, learning controls, cutoff, clears, and immutable prior snapshots."""
    base_ctx_before = _build_ctx(
        preferences={
            "explicit_style_preferences": {"preferredColors": ["navy"]},
            "preferred_fits": ["slim"],
        },
        learning_controls=LearningControls(enabled=True, cutoff=None),
        evaluation_time=_NOW,
    )
    session_before = SharedDecisionSession(
        base_context_result=base_ctx_before,
        operational_source=CatalogKnowledgeSource(),
        evaluation_time=_NOW,
    )
    ctx_before = session_before.for_task_request(
        RequestContext(request_budget_cap=100.0, request_budget_currency="USD"),
        evaluation_time=_NOW,
    )
    cand = PersonalizationCandidateInput(
        candidate_id="adapt-1",
        candidate_kind="garment",
        colors=("olive",),
        fits=("relaxed",),
        materials=("wool",),
        price=90.0,
        currency="USD",
    )
    res_before = evaluate_personalization_internal(
        context_result=ctx_before,
        candidate=cand,
        evaluation_time=_NOW,
    )
    assert res_before.exclusions_and_boundaries.status != SUPPORTED_INCOMPATIBLE

    # After: update color/fit prefs, add wool exclusion, disable learning, and use temporary request context
    ctx_after = _build_ctx(
        preferences={
            "explicit_style_preferences": {
                "preferredColors": ["olive"],
                "excludedMaterials": ["wool"],
            },
            "preferred_fits": [],  # explicitly cleared
        },
        learning_controls=LearningControls(enabled=False, cutoff=_NOW - timedelta(days=1)),
        request_context=RequestContext(
            occasion="formal_dinner",
            weather=WeatherContext(
                temperature_c=5.0,
                apparent_temperature_c=3.0,
                weather_code=61,
                condition_code="rain",
                condition_text="Rain",
                forecast_timestamp=_NOW,
                retrieved_at=_NOW,
            ),
        ),
        attribute_history_enabled=True,
    )
    res_after = evaluate_personalization_internal(
        context_result=ctx_after,
        candidate=cand,
        evaluation_time=_NOW,
    )
    assert res_after.exclusions_and_boundaries.status == SUPPORTED_INCOMPATIBLE
    assert res_after.behavioral_learning_applicability.status == POLICY_BLOCKED
    assert "E7C_learning_disabled" in res_after.behavioral_learning_applicability.policy_blockers
    assert "preferred_fits" in res_after.cleared_fields
    assert "attribute_history_not_activated_under_POL-20" in res_after.trace.limitations
    # Earlier immutable snapshot remains unchanged
    assert res_before.exclusions_and_boundaries.status != SUPPORTED_INCOMPATIBLE
    assert res_before.explicit_wants["preferred_colors"] == ("navy",)


def test_d47_duplicate_evidence_prevention_and_owner_guest_isolation():
    """Verify duplicate signals/preferences are not double-counted and owner/guest boundaries hold."""
    ctx = _build_ctx(
        preferences={"explicit_style_preferences": {"preferredColors": ["navy", "navy"]}},
        saved_look_ids=("look-1", "look-1"),
        favorite_product_ids=("prod-1", "prod-1"),
        wardrobe_item_ids=("w-1",),
    )
    dup_saved = SavedLookRecord(
        id=uuid4(),
        look_id="look-1",
        title="Look 1",
        snapshot={"item_ids": []},
        source_run_id=None,
        created_at=_NOW - timedelta(days=1),
        source_context="discover",
    )
    dup_fb = FeedbackEventRecord(
        id=uuid4(),
        user_id=_OWNER_UUID,
        target_look_id="look-1",
        target_saved_look_id=None,
        rating="like",
        reason="liked",
        occurred_at=_NOW - timedelta(days=1),
        idempotency_key="same-idem",
    )
    res = evaluate_personalization_internal(
        context_result=ctx,
        candidate=PersonalizationCandidateInput(
            candidate_id="look-1",
            candidate_kind="look",
            look_id="look-1",
            colors=("navy",),
        ),
        saved_look_records=(dup_saved, dup_saved),
        feedback_records=(dup_fb, dup_fb),
        evaluation_time=_NOW,
    )
    assert res.behavioral_evaluation is not None
    assert res.behavioral_evaluation.duplicate_signals_dropped >= 2
    assert len(res.explicit_preference_alignment.reasons) == len(
        set(res.explicit_preference_alignment.reasons)
    )

    # Owner mismatch raises OwnerIsolationError
    other_owner_fb = FeedbackEventRecord(
        id=uuid4(),
        user_id=uuid4(),
        target_look_id="look-other",
        target_saved_look_id=None,
        rating="like",
        reason="other",
        occurred_at=_NOW,
        idempotency_key="other-1",
    )
    with pytest.raises(OwnerIsolationError):
        evaluate_personalization(ctx, feedback_records=(other_owner_fb,))

    # Guest context isolated from persisted learning
    guest_ctx = _build_ctx(owner_id=None, is_authenticated=False, session_id="guest-d47")
    guest_res = evaluate_personalization_internal(
        context_result=guest_ctx,
        candidate=PersonalizationCandidateInput(candidate_id="c-guest", candidate_kind="garment"),
        evaluation_time=_NOW,
    )
    assert guest_res.behavioral_learning_applicability.status == NOT_EVALUATED


def test_d47_existing_consumers_home_ai_stylist_gates_and_corpus_integrity():
    """Verify 6-consumer parity, Home/AI Stylist adapters, dormant K8-K14 gates, and 489-doc corpus."""
    ctx = _build_ctx(
        style_profile={"face_shape": "oval", "style_type": "minimalist"},
        preferences={"explicit_style_preferences": {"preferredColors": ["navy"]}},
    )
    source = CatalogKnowledgeSource()
    kr = resolve_domain_knowledge(
        ctx,
        decision_task="d47_parity",
        domain="garment",
        queries=(),
        operational_source=source,
    )

    assert evaluate_hairstyle_from_combined_input(kr, knowledge_source=source) is not None
    assert evaluate_grooming_from_combined_input(kr, knowledge_source=source, journey="beard") is not None
    assert evaluate_outfit_from_combined_input(kr, wardrobe_items=()) is not None
    assert evaluate_look_feed_from_combined_input(kr, knowledge_source=source) is not None
    assert evaluate_complete_looks_from_combined_input(kr, catalog_candidates_by_slot={}, wardrobe_items=()) is not None
    assert evaluate_product_personalization_from_combined_input(kr, candidates=(), wardrobe_items=()) is not None
    assert evaluate_home_today_look_internal(ctx, wardrobe_items=()) is not None
    assert "minimalist" in build_ai_stylist_context_summary(ctx.context).lower()

    dormancy = inspect_guidance_gate_dormancy()
    assert len(dormancy) == 7
    assert all((not d.active) and d.reason == "dormant_fail_closed" for d in dormancy)

    docs = load_documents()
    assert len(docs) == 489
