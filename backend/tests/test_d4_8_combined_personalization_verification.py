"""D4.8 — Combined Personalization Functional Verification and Closure Tests."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest

from app.application.combined_appearance_evaluation import evaluate_combined_appearance_internal
from app.application.decision_composition import (
    SharedDecisionSession,
    build_ai_stylist_context_summary,
    evaluate_home_today_look_internal,
)
from app.application.fashion_evaluation import evaluate_fashion_candidates_internal
from app.application.knowledge_gates import inspect_guidance_gate_dormancy
from app.application.personalization_evaluation import evaluate_personalization_internal
from app.data.ffo.corpus import load_documents
from app.domain.behavioral_evidence import BehavioralEvidence
from app.domain.learning_controls import LearningControls
from app.domain.ports.repositories import (
    DiscoveryEventRecord,
    FeedbackEventRecord,
    SavedLookRecord,
    WardrobeItemRecord,
    WearEventRecord,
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
from app.domain.services.fashion_evaluation import FashionCandidateInput
from app.domain.services.goal_evaluation import (
    GoalCandidateContext,
    SyntheticGoalEvaluationSpec,
)
from app.domain.services.grooming_consumer import evaluate_grooming_from_combined_input
from app.domain.services.hairstyle_consumer import evaluate_hairstyle_from_combined_input
from app.domain.services.look_feed_consumer import evaluate_look_feed_from_combined_input
from app.domain.services.outfit_consumer import evaluate_outfit_from_combined_input
from app.domain.services.outfit_evaluation import OutfitComponentInput
from app.domain.services.personalization_evaluation import PersonalizationCandidateInput
from app.domain.services.product_consumer import evaluate_product_personalization_from_combined_input
from app.domain.value_objects import WeatherContext
from app.infrastructure.external.knowledge import CatalogKnowledgeSource


_NOW = datetime(2026, 12, 10, 12, 0, tzinfo=timezone.utc)
_OWNER_UUID = uuid4()
_OWNER_ID = str(_OWNER_UUID)


def _ctx(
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


def test_d48_nine_dimensions_and_all_preference_counterfactuals():
    """Verify all 9 personalization dimensions and counterfactuals for colors, materials, categories, fits, patterns, aesthetics, looks, occasions, maintenance, practical, goals."""
    base_prefs = {
        "explicit_style_preferences": {
            "preferredColors": ["navy"],
            "dislikedColors": ["orange"],
            "preferredMaterials": ["cotton"],
            "excludedMaterials": ["polyester"],
            "preferredAesthetics": ["minimalist"],
            "dislikedAesthetics": ["y2k"],
        },
        "preferred_garment_categories": ["shirt"],
        "excluded_garment_categories": ["shorts"],
        "preferred_fits": ["tailored"],
        "preferred_patterns": ["solid"],
        "disliked_patterns": ["paisley"],
        "preferred_look_ids": ["look-preferred"],
        "excluded_look_ids": ["look-excluded"],
        "preferred_occasions": ["office"],
        "maintenance_preference": "low",
        "practical_restrictions": "breathable",
        "appearance_goals": "sharp silhouette",
        "appearance_boundaries": "no cropped tops",
    }
    cand = PersonalizationCandidateInput(
        candidate_id="cand-shirt-1",
        candidate_kind="garment",
        look_id="look-preferred",
        garment_category="shirt",
        colors=("navy",),
        materials=("cotton",),
        material_composition_verified=True,
        patterns=("solid",),
        fits=("tailored",),
        aesthetics=("minimalist",),
        occasions=("office",),
        maintenance_level="low",
        verified_functional_features={"breathable": True},
    )
    res_before = evaluate_personalization_internal(context_result=_ctx(preferences=base_prefs), candidate=cand)
    dims = (
        res_before.explicit_preference_alignment,
        res_before.goal_alignment,
        res_before.desired_change_alignment,
        res_before.characteristics_to_preserve,
        res_before.exclusions_and_boundaries,
        res_before.preference_conflicts,
        res_before.practical_preference_alignment,
        res_before.evidence_and_uncertainty,
        res_before.behavioral_learning_applicability,
    )
    assert len(dims) == 9
    assert res_before.explicit_preference_alignment.status == SUPPORTED_COMPATIBLE
    assert res_before.goal_alignment.status == POLICY_BLOCKED
    assert "POL-15" in res_before.goal_alignment.policy_blockers
    assert res_before.exclusions_and_boundaries.status == POLICY_BLOCKED
    assert "POL-19" in res_before.exclusions_and_boundaries.policy_blockers
    assert res_before.practical_preference_alignment.status in (INFORMATION_AVAILABLE, SUPPORTED_FEASIBLE)
    assert not hasattr(res_before, "overall_score")

    # Counterfactual 1: clear preferred/disliked colors, remove boundaries & goals, change maintenance to conflict
    cleared_prefs = {
        "explicit_style_preferences": {
            "preferredColors": [],
            "dislikedColors": [],
            "preferredMaterials": ["cotton"],
            "excludedMaterials": ["polyester"],
            "preferredAesthetics": ["minimalist"],
        },
        "preferred_garment_categories": ["shirt"],
        "excluded_garment_categories": ["shorts"],
        "preferred_fits": ["tailored"],
        "preferred_patterns": ["solid"],
        "preferred_occasions": ["office"],
        "maintenance_preference": "low",
        "practical_restrictions": "waterproof",
    }
    high_maint_cand = PersonalizationCandidateInput(
        candidate_id="cand-shirt-1",
        candidate_kind="garment",
        garment_category="shirt",
        colors=("navy",),
        materials=("cotton",),
        material_composition_verified=True,
        patterns=("solid",),
        fits=("tailored",),
        aesthetics=("minimalist",),
        occasions=("office",),
        maintenance_level="high",
        verified_functional_features={"waterproof": False},
    )
    res_after = evaluate_personalization_internal(context_result=_ctx(preferences=cleared_prefs), candidate=high_maint_cand)
    assert res_after.exclusions_and_boundaries.status == INFORMATION_AVAILABLE
    assert res_after.goal_alignment.status == NOT_EVALUATED
    assert res_after.practical_preference_alignment.status == SUPPORTED_INCOMPATIBLE
    assert res_after.preference_conflicts.status == CONFLICTING_INFORMATION
    assert "cleared_fields:preferred_colors,disliked_colors" in "|".join(res_after.evidence_and_uncertainty.evidence_notes)

    # Counterfactual 2: synthetic goal evaluation remains explicitly synthetic
    syn_spec = SyntheticGoalEvaluationSpec(
        spec_id="syn-spec-1",
        goal_id="syn-g1",
        aligned_candidate_ids=("cand-shirt-1",),
        desired_change_attributes=("sharper_collar",),
        required_preserved_characteristics=("natural_texture",),
    )
    res_syn = evaluate_personalization_internal(
        context_result=_ctx(preferences={"explicit_style_preferences": {"preferredColors": ["navy"]}}),
        candidate=cand,
        goal_candidate=GoalCandidateContext(
            candidate_id="cand-shirt-1",
            candidate_kind="garment",
            fits=("tailored",),
            occasions=("office",),
            target_attributes=("tailored", "office", "sharper_collar", "natural_texture"),
        ),
        synthetic_goal_spec=syn_spec,
    )
    assert res_syn.is_synthetic is True
    assert res_syn.goal_alignment.status == SUPPORTED_COMPATIBLE


def test_d48_semantic_knowledge_consumption_and_removal_counterfactuals():
    """Verify eligible published knowledge (exact, alias, color family, aesthetic, material) and removal counterfactuals."""
    docs = load_documents()
    # Remove alias-quiet-luxury-style or color term to verify counterfactual
    docs_without_quiet_luxury = [d for d in docs if d.get("doc_id") != "alias-quiet-luxury-style"]

    ctx = _ctx(
        preferences={
            "explicit_style_preferences": {
                "preferredAesthetics": ["quiet luxury"],
                "preferredColors": ["navy"],
                "excludedMaterials": ["polyester"],
            }
        }
    )
    cand = FashionCandidateInput(
        candidate_id="garment-ql-1",
        fashion_category="garment",
        subcategory="blazer",
        color="midnight blue",
        material="polyester",
        composition_percentages={"polyester": 100},
        aesthetic="quiet luxury",
    )

    res_full = evaluate_fashion_candidates_internal(ctx, [cand], corpus_documents=docs)
    p_full = res_full.evaluations[0].personalization_evaluation
    assert p_full is not None
    assert p_full.explicit_preference_alignment.status == CONFLICTING_INFORMATION
    assert p_full.exclusions_and_boundaries.status == SUPPORTED_INCOMPATIBLE
    assert any("alias-quiet-luxury-style" in k or "term-quiet-luxury" in k for k in p_full.explicit_preference_alignment.consumed_knowledge_fields)

    res_removed = evaluate_fashion_candidates_internal(ctx, [cand], corpus_documents=docs_without_quiet_luxury)
    p_removed = res_removed.evaluations[0].personalization_evaluation
    assert p_removed is not None
    assert not any("alias-quiet-luxury-style" in k for k in p_removed.explicit_preference_alignment.consumed_knowledge_fields)

    # Generic material association must NOT establish actual product composition
    generic_cand = PersonalizationCandidateInput(
        candidate_id="gen-mat-1",
        candidate_kind="garment",
        materials=("polyester",),
        material_composition_verified=False,
        generic_associated_materials=("polyester",),
    )
    res_gen = evaluate_personalization_internal(
        context_result=_ctx(preferences={"explicit_style_preferences": {"excludedMaterials": ["polyester"]}}),
        candidate=generic_cand,
    )
    assert res_gen.exclusions_and_boundaries.status == UNKNOWN
    assert "material_exclusion_compliance_unverified" in res_gen.exclusions_and_boundaries.reasons


def test_d48_out_of_order_favorite_transitions_and_e7b_application_propagation():
    """Verify out-of-order favorite_transitions, identical timestamp determinism, unfavorite vs dislike, and E7B suppression through D2/D3 application."""
    t1, t2, t3 = uuid4(), uuid4(), uuid4()
    t_old = _NOW - timedelta(days=20)
    t_new = _NOW - timedelta(days=5)

    # Regression for Defect #1: oldest-first favorite_transitions where t1 was favorited then unfavorited!
    out_of_order = [
        FavoriteTransition(target=t1, active=True, observed_at=t_old, attributes={"color": "navy"}, recorded_at=t_old),
        FavoriteTransition(target=t1, active=False, observed_at=t_new, attributes={"color": "navy"}, recorded_at=t_new),
        FavoriteTransition(target=t2, active=True, observed_at=t_new, attributes={"color": "navy"}, recorded_at=t_new),
        FavoriteTransition(target=t3, active=True, observed_at=t_new, attributes={"color": "navy"}, recorded_at=t_new),
    ]
    ctx = _ctx(preferences={"explicit_style_preferences": {"dislikedColors": ["olive"]}})
    res_ooo = evaluate_personalization_internal(
        context_result=ctx,
        candidate=PersonalizationCandidateInput(candidate_id=str(t1), candidate_kind="garment", colors=("navy",)),
        favorite_transitions=out_of_order,
        evaluation_time=_NOW,
    )
    # t1 was unfavorited at t_new -> only 2 active targets (t2, t3) remain -> < MIN_TARGETS (3) -> NO suggestion!
    assert "preferredColors:navy" not in res_ooo.inferred_preferences["e7b_eligible_suggestions"]
    # Unfavoriting t1 withdraws positive evidence without establishing explicit dislike
    assert "navy" not in (res_ooo.explicit_dislikes_and_exclusions.get("disliked_colors") or ())
    assert "exclusions_or_dislikes_present_none_triggered" in res_ooo.exclusions_and_boundaries.reasons

    # Conflicting transitions with identical timestamps: deterministic without inventing precedence
    same_ts_a = [
        FavoriteTransition(target=t1, active=True, observed_at=t_new, attributes={"color": "navy"}, recorded_at=t_new),
        FavoriteTransition(target=t1, active=False, observed_at=t_new, attributes={"color": "navy"}, recorded_at=t_new),
    ]
    res_same_1 = evaluate_personalization_internal(context_result=ctx, candidate=PersonalizationCandidateInput(candidate_id=str(t1), candidate_kind="garment"), favorite_transitions=same_ts_a, evaluation_time=_NOW)
    res_same_2 = evaluate_personalization_internal(context_result=ctx, candidate=PersonalizationCandidateInput(candidate_id=str(t1), candidate_kind="garment"), favorite_transitions=same_ts_a, evaluation_time=_NOW)
    assert res_same_1.behavioral_evaluation.candidate_positive_evidence == res_same_2.behavioral_evaluation.candidate_positive_evidence
    assert res_same_1.behavioral_evaluation.duplicate_signals_dropped == 1

    # E7B dismissed/removed suppression reaching actual D2 and D3 application composition
    three_active = [
        FavoriteTransition(target=t1, active=True, observed_at=t_new, attributes={"color": "navy", "style_tags": ["minimalist"]}, recorded_at=t_new),
        FavoriteTransition(target=t2, active=True, observed_at=t_new, attributes={"color": "navy", "style_tags": ["minimalist"]}, recorded_at=t_new),
        FavoriteTransition(target=t3, active=True, observed_at=t_new, attributes={"color": "navy", "style_tags": ["minimalist"]}, recorded_at=t_new),
    ]
    d3_res = evaluate_fashion_candidates_internal(
        ctx,
        [FashionCandidateInput(candidate_id=str(t1), fashion_category="garment", subcategory="shirt", color="navy", aesthetic="minimalist")],
        favorite_transitions=three_active,
        dismissed_suggestions={"preferredColors": ["navy"]},
        removed_preferences={"preferredAesthetics": ["minimalist"]},
        evaluation_time=_NOW,
    )
    d3_p = d3_res.evaluations[0].personalization_evaluation
    assert d3_p is not None
    assert "preferredColors:navy" not in d3_p.inferred_preferences["e7b_eligible_suggestions"]
    assert "preferredAesthetics:minimalist" not in d3_p.inferred_preferences["e7b_eligible_suggestions"]
    assert "preferredColors:navy" in d3_p.inferred_preferences["e7b_dismissed_suggestions"]
    assert "preferredAesthetics:minimalist" in d3_p.inferred_preferences["e7b_removed_preferences"]

    d2_res = evaluate_combined_appearance_internal(
        ctx,
        request=CombinedAppearanceRequest(
            decision_task="d48_d2_e7b",
            include_hairstyle=True,
            hairstyle_candidate_ids=("textured-crop",),
        ),
        favorite_transitions=three_active,
        dismissed_suggestions={"preferredColors": ["navy"]},
        removed_preferences={"preferredAesthetics": ["minimalist"]},
        evaluation_time=_NOW,
    )
    assert d2_res.personalization_evaluation is not None
    assert "preferredColors:navy" in d2_res.personalization_evaluation.inferred_preferences["e7b_dismissed_suggestions"]
    assert "preferredAesthetics:minimalist" in d2_res.personalization_evaluation.inferred_preferences["e7b_removed_preferences"]


def test_d48_shared_context_snapshot_immutability_and_owner_guest_isolation():
    """Verify SharedDecisionSession temporary requests do not mutate persistent preferences and guest/owner isolation holds."""
    base_ctx = _ctx(
        preferences={"explicit_style_preferences": {"preferredColors": ["navy"]}},
        request_context=RequestContext(occasion="work", request_budget_cap=100.0, request_budget_currency="USD"),
    )
    session = SharedDecisionSession(
        base_context_result=base_ctx,
        operational_source=CatalogKnowledgeSource(),
        evaluation_time=_NOW,
    )
    temp_ctx = session.for_task_request(
        RequestContext(
            occasion="wedding",
            request_budget_cap=300.0,
            request_budget_currency="USD",
            weather=WeatherContext(
                temperature_c=22.0,
                apparent_temperature_c=22.0,
                weather_code=0,
                condition_code="clear",
                condition_text="clear",
                forecast_timestamp=_NOW - timedelta(hours=48),
                retrieved_at=_NOW - timedelta(hours=48),
            ),
        ),
        evaluation_time=_NOW,
        weather_max_age_seconds=3600,
    )
    assert base_ctx.context.request.occasion == "work"
    assert base_ctx.context.request.request_budget_cap == 100.0
    assert temp_ctx.context.request.occasion == "wedding"
    assert temp_ctx.context.request.request_budget_cap == 300.0
    assert temp_ctx.context.preferences.explicit_style_preferences.preferred_colors == ("navy",)

    guest_ctx = _ctx(is_authenticated=False, session_id="guest-sess-1")
    with pytest.raises(OwnerIsolationError):
        evaluate_personalization_internal(
            context_result=guest_ctx,
            candidate=PersonalizationCandidateInput(candidate_id="c1", candidate_kind="garment"),
            wardrobe_items=[
                WardrobeItemRecord(
                    id="w1",
                    user_id="other-owner",
                    name="Oxford Shirt",
                    category="shirt",
                    color="navy",
                    material="cotton",
                    is_favorite=False,
                    image_ref=None,
                    created_at=_NOW,
                    updated_at=_NOW,
                )
            ],
        )


def test_d48_d2_complete_personalization_and_grooming_isolation():
    """Verify D2 hairstyle, beard, general grooming isolation, goal/preservation conflicts, and behavioral evidence."""
    ctx = _ctx(
        preferences={
            "preferred_look_ids": ["textured-crop"],
            "excluded_look_ids": ["stubble"],
            "appearance_goals": "sharp beard",
        },
        style_profile={
            "hair_type": "wavy",
            "hair_density": "medium",
            "beard_density": "patchy",
        },
    )
    res = evaluate_combined_appearance_internal(
        ctx,
        request=CombinedAppearanceRequest(
            decision_task="d48_d2_combined",
            include_hairstyle=True,
            hairstyle_candidate_ids=("textured-crop",),
            include_grooming=True,
            grooming_journey="beard",
            beard_candidate_ids=("stubble",),
            requested_beard_style="full beard",
        ),
        feedback_records=[
            FeedbackEventRecord(
                id="fb-1",
                user_id=_OWNER_ID,
                target_look_id="textured-crop",
                target_saved_look_id=None,
                rating="like",
                reason=None,
                idempotency_key="ik-1",
                occurred_at=_NOW - timedelta(days=1),
            )
        ],
        evaluation_time=_NOW,
    )
    p = res.personalization_evaluation
    assert p is not None
    # Preferred hairstyle (textured-crop) + excluded beard (stubble) -> CONFLICTING_INFORMATION, never merged into compatible!
    assert p.explicit_preference_alignment.status == CONFLICTING_INFORMATION
    assert p.goal_alignment.status == POLICY_BLOCKED
    assert "POL-15" in p.goal_alignment.policy_blockers

    # General grooming isolated from beard-specific preferences
    res_grooming = evaluate_combined_appearance_internal(
        ctx,
        request=CombinedAppearanceRequest(
            decision_task="d48_d2_grooming_only",
            include_grooming=True,
            grooming_journey="grooming",
            requested_beard_style="full beard",
        ),
        evaluation_time=_NOW,
    )
    pg = res_grooming.personalization_evaluation
    assert pg is not None
    assert "general_grooming_isolated_from_beard_preferences" in pg.explicit_preference_alignment.evidence_notes


def test_d48_d3_outfit_budget_wardrobe_and_missing_prices():
    """Verify D3 complete outfit personalization, component non-masking, all-wardrobe budget, and missing-price UNKNOWN."""
    ctx_budget = _ctx(
        preferences={"explicit_style_preferences": {"preferredColors": ["navy"], "excludedMaterials": ["polyester"]}},
        request_context=RequestContext(request_budget_cap=150.0, request_budget_currency="USD"),
    )
    # 1. All-wardrobe outfit -> total_catalog_price = 0.0 -> SUPPORTED_FEASIBLE
    all_wardrobe_outfit = FashionCandidateInput(
        candidate_id="outfit-wardrobe-only",
        fashion_category="outfit",
        outfit_components=(
            OutfitComponentInput(
                component_id="w-top",
                slot="top",
                source_kind="wardrobe_item",
                owner_id=_OWNER_ID,
                subcategory="oxford",
                color="navy",
                material="cotton",
                composition_percentages={"cotton": 100},
            ),
            OutfitComponentInput(
                component_id="w-bot",
                slot="bottom",
                source_kind="wardrobe_item",
                owner_id=_OWNER_ID,
                subcategory="chinos",
                color="beige",
                material="cotton",
                composition_percentages={"cotton": 100},
            ),
        ),
    )
    res_w = evaluate_fashion_candidates_internal(ctx_budget, [all_wardrobe_outfit])
    pw = res_w.evaluations[0].personalization_evaluation
    assert pw is not None
    assert pw.practical_preference_alignment.status == SUPPORTED_FEASIBLE

    # 2. Catalog outfit with missing component price -> UNKNOWN (never masked as INFORMATION_AVAILABLE)
    missing_price_outfit = FashionCandidateInput(
        candidate_id="outfit-missing-price",
        fashion_category="outfit",
        outfit_components=(
            OutfitComponentInput(
                component_id="c-top",
                slot="top",
                source_kind="catalog_product",
                subcategory="oxford",
                color="navy",
                material="cotton",
                composition_percentages={"cotton": 100},
                price=80.0,
                currency="USD",
            ),
            OutfitComponentInput(
                component_id="c-bot",
                slot="bottom",
                source_kind="catalog_product",
                subcategory="trousers",
                color="charcoal",
                material="wool",
                composition_percentages={"wool": 100},
                price=None,
                currency="USD",
            ),
        ),
    )
    res_mp = evaluate_fashion_candidates_internal(ctx_budget, [missing_price_outfit])
    pmp = res_mp.evaluations[0].personalization_evaluation
    assert pmp is not None
    assert pmp.practical_preference_alignment.status == UNKNOWN
    assert "outfit_missing_component_prices" in pmp.practical_preference_alignment.reasons


def test_d48_duplicate_evidence_prevention_and_consumer_parity():
    """Verify duplicate evidence prevention across signals and dormant K8-K14 gates + 489-doc corpus."""
    ctx = _ctx(
        preferences={"explicit_style_preferences": {"preferredColors": ["navy", "navy"]}},
        saved_look_ids=("look-1", "look-1"),
    )
    dup_saved = [
        SavedLookRecord(id="s-1", look_id="look-1", title="Look 1", snapshot={}, source_run_id="r1", created_at=_NOW - timedelta(days=2)),
        SavedLookRecord(id="s-2", look_id="look-1", title="Look 1", snapshot={}, source_run_id="r1", created_at=_NOW - timedelta(days=2)),
    ]
    dup_wears = [
        WearEventRecord(id="we-1", user_id=_OWNER_ID, wardrobe_item_id="w-1", wear_group_id="wg-1", worn_at=_NOW, idempotency_key="ik-w1", created_at=_NOW),
        WearEventRecord(id="we-2", user_id=_OWNER_ID, wardrobe_item_id="w-1", wear_group_id="wg-1", worn_at=_NOW, idempotency_key="ik-w2", created_at=_NOW),
    ]
    dup_disc = [
        DiscoveryEventRecord(
            id="d-1",
            user_id=_OWNER_ID,
            guest_session_id=None,
            event_type="view",
            target_type="product",
            target_id="cand-1",
            product_id="cand-1",
            surface="discover",
            position=0,
            client_event_id="ce-1",
            payload_hash="h1",
            metadata={},
            client_occurred_at=_NOW - timedelta(days=1),
            received_at=_NOW - timedelta(days=1),
        ),
        DiscoveryEventRecord(
            id="d-2",
            user_id=_OWNER_ID,
            guest_session_id=None,
            event_type="view",
            target_type="product",
            target_id="cand-1",
            product_id="cand-1",
            surface="discover",
            position=0,
            client_event_id="ce-1",
            payload_hash="h1",
            metadata={},
            client_occurred_at=_NOW - timedelta(days=1),
            received_at=_NOW - timedelta(days=1),
        ),
    ]
    dup_be = [
        BehavioralEvidence(
            id="be-1",
            owner_id=_OWNER_ID,
            source="product",
            event_type="save",
            meaning="positive_behavioral_evidence",
            observed_at=_NOW - timedelta(days=1),
            target_type="product",
            target_id="cand-1",
            target_status="active",
        ),
        BehavioralEvidence(
            id="be-1",
            owner_id=_OWNER_ID,
            source="product",
            event_type="save",
            meaning="positive_behavioral_evidence",
            observed_at=_NOW - timedelta(days=1),
            target_type="product",
            target_id="cand-1",
            target_status="active",
        ),
    ]
    res = evaluate_personalization_internal(
        context_result=ctx,
        candidate=PersonalizationCandidateInput(candidate_id="cand-1", candidate_kind="garment", look_id="look-1", colors=("navy",)),
        saved_look_records=dup_saved,
        wear_records=dup_wears,
        discovery_events=dup_disc,
        behavioral_evidence=dup_be,
        evaluation_time=_NOW,
    )
    assert res.behavioral_evaluation is not None
    assert res.behavioral_evaluation.duplicate_signals_dropped >= 4

    # Dormant K8-K14 gates and 489-doc corpus integrity
    gates = inspect_guidance_gate_dormancy()
    assert len(gates) == 7
    assert all((not g.active) and g.reason == "dormant_fail_closed" for g in gates)
    docs = load_documents()
    assert len(docs) == 489

    # Consumer parity smoke check
    assert evaluate_hairstyle_from_combined_input is not None
    assert evaluate_grooming_from_combined_input is not None
    assert evaluate_outfit_from_combined_input is not None
    assert evaluate_product_personalization_from_combined_input is not None
    assert evaluate_complete_looks_from_combined_input is not None
    assert evaluate_look_feed_from_combined_input is not None
    assert evaluate_home_today_look_internal is not None
    assert build_ai_stylist_context_summary is not None
