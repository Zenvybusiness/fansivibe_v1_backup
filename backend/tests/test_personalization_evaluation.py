"""Focused verification suite for Module 4 D4.1 — Shared Personalization Intelligence."""

from __future__ import annotations

import ast
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from uuid import UUID, uuid4

import pytest

from app.application.combined_appearance_evaluation import evaluate_combined_appearance_internal
from app.application.decision_composition import SharedDecisionSession
from app.application.fashion_evaluation import evaluate_fashion_candidates_internal
from app.application.knowledge_gates import inspect_guidance_gate_dormancy
from app.application.knowledge_resolution import resolve_domain_knowledge
from app.application.personalization_evaluation import evaluate_personalization_internal
from app.data.ffo.corpus import load_documents
from app.domain.learning_controls import LearningControls
from app.domain.ports.repositories import SavedLookRecord, WardrobeItemRecord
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
    VALID_DIMENSION_STATUSES,
)
from app.domain.services.combined_appearance_evaluation import CombinedAppearanceRequest
from app.domain.services.complete_looks_consumer import evaluate_complete_looks_from_combined_input
from app.domain.services.context_builder import ContextBuilder, OwnerIsolationError
from app.domain.services.decision_context import OwnerScope, RequestContext
from app.domain.services.fashion_evaluation import FashionCandidateInput
from app.domain.services.grooming_consumer import evaluate_grooming_from_combined_input
from app.domain.services.hairstyle_consumer import evaluate_hairstyle_from_combined_input
from app.domain.services.look_feed_consumer import evaluate_look_feed_from_combined_input
from app.domain.services.outfit_consumer import evaluate_outfit_from_combined_input
from app.domain.services.personalization_evaluation import (
    PERSONALIZATION_DIMENSIONS,
    PersonalizationCandidateInput,
    build_personalization_candidate_for_look,
    build_personalization_input,
    evaluate_personalization,
)
from app.domain.services.product_consumer import evaluate_product_personalization_from_combined_input
from app.infrastructure.external.knowledge import CatalogKnowledgeSource

_NOW = datetime(2026, 12, 10, 12, 0, tzinfo=timezone.utc)
_CUTOFF = datetime(2026, 12, 5, 12, 0, tzinfo=timezone.utc)
_BEFORE_CUTOFF = datetime(2026, 12, 1, 12, 0, tzinfo=timezone.utc)
_AFTER_CUTOFF = datetime(2026, 12, 8, 12, 0, tzinfo=timezone.utc)
_OWNER_ID = str(uuid4())
_OTHER_OWNER_ID = str(uuid4())


def _build_ctx(
    *,
    is_authenticated: bool = True,
    owner_id: str | None = _OWNER_ID,
    preferences: dict | None = None,
    style_profile: dict | None = None,
    request_context: RequestContext | None = None,
    learning_controls: LearningControls | None = None,
    feedback_signals: list[dict] | None = None,
    saved_look_ids: list[str] | None = None,
    favorite_product_ids: list[str] | None = None,
    wardrobe_item_ids: list[str] | None = None,
    attribute_history_enabled: bool = False,
):
    owner = (
        OwnerScope.authenticated(owner_id=owner_id or _OWNER_ID)
        if is_authenticated
        else OwnerScope.guest()
    )
    prefs = dict(preferences or {})
    return ContextBuilder.build(
        owner=owner,
        preferences=prefs,
        style_profile=style_profile or {},
        preferred_look_ids=prefs.get("preferred_look_ids", ()),
        excluded_look_ids=prefs.get("excluded_look_ids", ()),
        request_context=request_context,
        learning_controls=learning_controls,
        feedback_signals=feedback_signals,
        saved_look_ids=saved_look_ids,
        favorite_product_ids=favorite_product_ids,
        wardrobe_item_ids=wardrobe_item_ids,
        attribute_history_enabled=attribute_history_enabled,
        evaluation_time=_NOW,
    )


# ---------------------------------------------------------------------------
# 1. Pure-Domain AST Boundary
# ---------------------------------------------------------------------------


def test_personalization_evaluation_pure_domain_ast_boundary():
    path = (
        Path(__file__).resolve().parents[1]
        / "app"
        / "domain"
        / "services"
        / "personalization_evaluation.py"
    )
    tree = ast.parse(path.read_text(encoding="utf-8"))
    forbidden_prefixes = ("fastapi", "sqlalchemy", "httpx", "requests", "app.application", "app.infrastructure")
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                assert not alias.name.startswith(forbidden_prefixes), f"Forbidden import: {alias.name}"
        elif isinstance(node, ast.ImportFrom) and node.module:
            assert not node.module.startswith(forbidden_prefixes), f"Forbidden import: {node.module}"


# ---------------------------------------------------------------------------
# 2. Shared Resolved Context, Actual Consumption & Counterfactuals
# ---------------------------------------------------------------------------


def test_actual_preference_consumption_and_counterfactuals():
    prefs = {
        "explicit_style_preferences": {
            "preferredColors": ["navy"],
            "preferredMaterials": ["cotton"],
            "preferredAesthetics": ["minimalist"],
            "preferredPatterns": ["solid"],
            "preferredGarmentCategories": ["shirt"],
        },
        "preferred_fits": ["tailored"],
        "preferred_occasions": ["office"],
    }
    ctx_res = _build_ctx(preferences=prefs)
    session = SharedDecisionSession(
        base_context_result=ctx_res,
        operational_source=CatalogKnowledgeSource(),
        evaluation_time=_NOW,
    )

    matching_cand = PersonalizationCandidateInput(
        candidate_id="cand-shirt-1",
        candidate_kind="garment",
        garment_category="shirt",
        colors=("navy",),
        materials=("cotton",),
        patterns=("solid",),
        fits=("tailored",),
        aesthetics=("minimalist",),
        occasions=("office",),
    )

    res = evaluate_personalization_internal(session=session, candidate=matching_cand)
    assert res.customer_eligible is False
    assert res.internal_eligible is True
    assert set(res.as_dimension_map().keys()) == set(PERSONALIZATION_DIMENSIONS)
    for dim in res.as_dimension_map().values():
        assert dim.status in VALID_DIMENSION_STATUSES

    assert res.explicit_preference_alignment.status == SUPPORTED_COMPATIBLE
    assert "preferences.explicit_style_preferences.preferred_colors" in res.trace.consumed_personal_fields
    assert res.explicit_wants["preferred_colors"] == ("navy",)

    # Counterfactual 1: change candidate color & clear preferred_colors -> no longer matches color
    ctx_cleared = _build_ctx(
        preferences={
            "explicit_style_preferences": {
                "preferredColors": [],
                "preferredMaterials": [],
                "preferredAesthetics": [],
                "preferredPatterns": [],
                "preferredGarmentCategories": [],
            },
        }
    )
    res_cleared = evaluate_personalization(ctx_cleared, matching_cand)
    assert res_cleared.explicit_preference_alignment.status == NOT_EVALUATED
    assert "preferred_colors" in res_cleared.cleared_fields

    # Counterfactual 2: unrelated personal fields (e.g. appearance_goals=None, preferred_look_ids={"other"})
    # do NOT change garment color/material alignment
    ctx_unrelated = _build_ctx(
        preferences={
            **prefs,
            "preferred_look_ids": ["unrelated-hairstyle-look"],
        }
    )
    res_unrelated = evaluate_personalization(ctx_unrelated, matching_cand)
    assert res_unrelated.explicit_preference_alignment.status == SUPPORTED_COMPATIBLE


def test_missing_personal_information_reports_unknown():
    ctx_res = _build_ctx(preferences={})
    cand = PersonalizationCandidateInput(
        candidate_id="cand-1",
        candidate_kind="garment",
        colors=("navy",),
    )
    res = evaluate_personalization(ctx_res, cand)
    assert res.explicit_preference_alignment.status == UNKNOWN
    assert res.evidence_and_uncertainty.status == UNKNOWN
    assert "preferred_colors" in res.unknown_fields


# ---------------------------------------------------------------------------
# 3. Conflicts, Broad vs Exact, Dislikes vs Exclusions, Practical Boundaries
# ---------------------------------------------------------------------------


def test_conflicts_dislikes_vs_exclusions_and_practical_non_masking():
    # Positive color + broad family dislike -> CONFLICTING_INFORMATION
    ctx_conflict = _build_ctx(
        preferences={
            "explicit_style_preferences": {
                "preferredColors": ["navy"],
                "dislikedColors": ["blue"],
            }
        }
    )
    cand = PersonalizationCandidateInput(
        candidate_id="cand-navy",
        candidate_kind="garment",
        colors=("navy",),
        color_families=("blue",),
    )
    res_conflict = evaluate_personalization(ctx_conflict, cand)
    assert res_conflict.explicit_preference_alignment.status == CONFLICTING_INFORMATION
    assert res_conflict.preference_conflicts.status == CONFLICTING_INFORMATION

    # Disliked color (POL-19) -> SUPPORTED_CONSTRAINT (not hard production exclusion)
    ctx_dislike = _build_ctx(
        preferences={"explicit_style_preferences": {"dislikedColors": ["red"]}}
    )
    res_dislike = evaluate_personalization(
        ctx_dislike,
        PersonalizationCandidateInput(candidate_id="c-red", candidate_kind="garment", colors=("red",)),
    )
    assert res_dislike.explicit_preference_alignment.status == SUPPORTED_CONSTRAINT
    assert res_dislike.customer_eligible is False

    # Excluded material -> SUPPORTED_INCOMPATIBLE
    ctx_excl = _build_ctx(
        preferences={"explicit_style_preferences": {"excludedMaterials": ["polyester"]}}
    )
    res_excl = evaluate_personalization(
        ctx_excl,
        PersonalizationCandidateInput(candidate_id="c-poly", candidate_kind="garment", materials=("polyester",)),
    )
    assert res_excl.explicit_preference_alignment.status == SUPPORTED_INCOMPATIBLE
    assert res_excl.exclusions_and_boundaries.status == SUPPORTED_INCOMPATIBLE

    # Positive color alignment NEVER hides incompatible practical restriction (budget cap exceeded)
    ctx_budget = _build_ctx(
        preferences={"explicit_style_preferences": {"preferredColors": ["navy"]}},
        request_context=RequestContext(request_budget_cap=100.0, request_budget_currency="USD"),
    )
    res_budget = evaluate_personalization(
        ctx_budget,
        PersonalizationCandidateInput(
            candidate_id="c-expensive",
            candidate_kind="product",
            colors=("navy",),
            price=250.0,
            currency="USD",
        ),
    )
    assert res_budget.explicit_preference_alignment.status == SUPPORTED_COMPATIBLE
    assert res_budget.practical_preference_alignment.status == SUPPORTED_INCOMPATIBLE
    assert res_budget.preference_conflicts.status == CONFLICTING_INFORMATION


# ---------------------------------------------------------------------------
# 4. POL-15 Goals & Desired Changes and POL-19 Appearance Boundaries
# ---------------------------------------------------------------------------


def test_pol15_structured_goals_and_pol19_appearance_boundaries():
    ctx_res = _build_ctx(
        preferences={
            "appearance_goals": "sharper professional silhouette",
            "structured_goals": [
                {
                    "goalId": "g-1",
                    "category": "wardrobe",
                    "targetSubject": "silhouette",
                    "desiredOutcome": "structured shoulders",
                    "desiredChanges": "more structured blazers",
                    "preserveCharacteristics": "comfort and natural drape",
                    "acceptableTradeoffs": "slightly higher budget",
                    "status": "active",
                }
            ],
            "appearance_boundaries": "no sleeveless tops",
        },
        style_profile={"face_shape": "oval", "hair_type": "wavy"},
    )
    res = evaluate_personalization(ctx_res)
    assert res.goal_alignment.status == POLICY_BLOCKED
    assert "POL-15" in res.goal_alignment.policy_blockers
    assert res.desired_change_alignment.status == POLICY_BLOCKED
    assert "POL-15" in res.desired_change_alignment.policy_blockers
    assert res.characteristics_to_preserve.status == POLICY_BLOCKED
    assert "POL-15" in res.characteristics_to_preserve.policy_blockers
    assert res.exclusions_and_boundaries.status == POLICY_BLOCKED
    assert "POL-19" in res.exclusions_and_boundaries.policy_blockers

    # Presence of appearance attributes alone never creates a desired change
    ctx_no_goals = _build_ctx(style_profile={"face_shape": "oval", "hair_type": "wavy"})
    res_no_goals = evaluate_personalization(ctx_no_goals)
    assert res_no_goals.desired_change_alignment.status == NOT_EVALUATED
    assert res_no_goals.goal_alignment.status == NOT_EVALUATED


# ---------------------------------------------------------------------------
# 5. Learning Controls, Cutoff, Explicit Protection & Owner/Guest Isolation
# ---------------------------------------------------------------------------


def test_learning_controls_cutoff_explicit_protection_and_isolation():
    wardrobe_item = WardrobeItemRecord(
        id=uuid4(),
        user_id=UUID(_OWNER_ID),
        name="Red Tee",
        category="tops",
        color="red",
        material="polyester",
        is_favorite=True,
        image_ref=None,
        created_at=_NOW,
        updated_at=_NOW,
    )
    saved_old = SavedLookRecord(
        id=uuid4(),
        look_id="look-old",
        title="Old Look",
        snapshot={},
        source_run_id=None,
        created_at=_BEFORE_CUTOFF,
    )
    saved_new = SavedLookRecord(
        id=uuid4(),
        look_id="look-new",
        title="New Look",
        snapshot={},
        source_run_id=None,
        created_at=_AFTER_CUTOFF,
    )

    # 1. Learning disabled -> POLICY_BLOCKED, inferred signals suppressed, explicit protected
    ctx_disabled = _build_ctx(
        preferences={"explicit_style_preferences": {"dislikedColors": ["red"]}},
        learning_controls=LearningControls(enabled=False),
        saved_look_ids=["look-old"],
        feedback_signals=[{"signal": "like", "observed_at": _AFTER_CUTOFF.isoformat()}],
    )
    res_disabled = evaluate_personalization(
        ctx_disabled,
        wardrobe_items=[wardrobe_item],
        saved_look_records=[saved_old, saved_new],
    )
    assert res_disabled.behavioral_learning_applicability.status == POLICY_BLOCKED
    assert res_disabled.inferred_preferences["wardrobe_frequent_colors"] == ()
    assert res_disabled.inferred_preferences["eligible_saved_look_ids"] == ()
    assert res_disabled.explicit_dislikes_and_exclusions["disliked_colors"] == ("red",)

    # 2. Cutoff active -> timestamped after cutoff allowed, before cutoff & undated suppressed
    ctx_cutoff = _build_ctx(
        preferences={"explicit_style_preferences": {"dislikedColors": ["red"]}},
        learning_controls=LearningControls(enabled=True, cutoff=_CUTOFF),
        feedback_signals=[
            {"signal": "old", "observed_at": _BEFORE_CUTOFF.isoformat()},
            {"signal": "new", "observed_at": _AFTER_CUTOFF.isoformat()},
            {"signal": "undated"},
        ],
    )
    res_cutoff = evaluate_personalization(
        ctx_cutoff,
        wardrobe_items=[wardrobe_item],
        saved_look_records=[saved_old, saved_new],
    )
    assert res_cutoff.behavioral_learning_applicability.status == INFORMATION_AVAILABLE
    assert res_cutoff.inferred_preferences["eligible_saved_look_ids"] == ("look-new",)
    assert res_cutoff.inferred_preferences["eligible_feedback_signal_count"] == 1
    assert res_cutoff.inferred_preferences["wardrobe_frequent_colors"] == ()

    # 3. Learning enabled without cutoff -> inferred wardrobe colors surfaced, but explicit dislike still wins conflict check
    ctx_enabled = _build_ctx(
        preferences={"explicit_style_preferences": {"dislikedColors": ["red"]}},
        learning_controls=LearningControls(enabled=True, cutoff=None),
    )
    res_enabled = evaluate_personalization(
        ctx_enabled,
        candidate=PersonalizationCandidateInput(candidate_id="c1", candidate_kind="garment", colors=("red",)),
        wardrobe_items=[wardrobe_item],
    )
    assert res_enabled.inferred_preferences["wardrobe_frequent_colors"] == ("red",)
    assert res_enabled.preference_conflicts.status == CONFLICTING_INFORMATION
    assert "inferred_wardrobe_color_overridden_by_explicit_dislike" in res_enabled.preference_conflicts.reasons

    # 4. Guest & cross-owner isolation
    ctx_guest = _build_ctx(is_authenticated=False)
    with pytest.raises(OwnerIsolationError):
        build_personalization_input(ctx_guest, wardrobe_items=[wardrobe_item])

    ctx_other = _build_ctx(is_authenticated=True, owner_id=_OTHER_OWNER_ID)
    with pytest.raises(OwnerIsolationError):
        build_personalization_input(ctx_other, wardrobe_items=[wardrobe_item])


# ---------------------------------------------------------------------------
# 6. D2 and D3 Evaluator Integration
# ---------------------------------------------------------------------------


def test_d2_and_d3_evaluator_integration_and_independence():
    ctx_res = _build_ctx(
        preferences={
            "explicit_style_preferences": {
                "preferredColors": ["navy"],
                "preferredMaterials": ["cotton"],
                "preferredAesthetics": ["minimalist"],
            },
            "structured_goals": [{"category": "style", "desiredChanges": "sharper look"}],
        },
        style_profile={
            "face_shape": "oval",
            "hair_type": "wavy",
            "skin_tone": "medium",
            "body_type": "athletic",
        },
        request_context=RequestContext(occasion="office"),
    )
    source = CatalogKnowledgeSource()

    # D2 Combined Appearance integration
    d2_res = evaluate_combined_appearance_internal(
        ctx_res,
        request=CombinedAppearanceRequest(
            decision_task="d4_1_d2_integration",
            include_hairstyle=True,
            include_grooming=True,
        ),
        operational_source=source,
    )
    assert d2_res.personalization_evaluation is not None
    assert d2_res.personalization_evaluation.goal_alignment.status == POLICY_BLOCKED
    assert d2_res.personalization_evaluation.customer_eligible is False

    # D3 Combined Fashion integration (preference never establishes physical feasibility)
    cand = FashionCandidateInput(
        candidate_id="cand-blazer",
        fashion_category="garment",
        source_kind="catalog_product",
        category="blazer",
        color="navy",
        material="cotton",
        aesthetic="minimalist",
    )
    d3_res = evaluate_fashion_candidates_internal(
        ctx_res,
        [cand],
        operational_source=source,
    )
    ev = d3_res.evaluations[0]
    assert ev.personalization_evaluation is not None
    assert ev.personalization_evaluation.explicit_preference_alignment.status == SUPPORTED_COMPATIBLE
    # Physical feasibility remains independent (not proven by preferred color/aesthetic)
    assert ev.physical_feasibility.status != SUPPORTED_FEASIBLE or "preferred_colors" not in ev.physical_feasibility.consumed_personal_fields
    assert ev.customer_eligible is False


# ---------------------------------------------------------------------------
# 7. Existing Six-Consumer Parity, Dormant Gates & Corpus Integrity
# ---------------------------------------------------------------------------


def test_six_consumer_parity_dormant_gates_and_corpus_integrity():
    ctx_res = _build_ctx(
        preferences={
            "preferred_look_ids": ["look-1"],
            "explicit_style_preferences": {
                "preferredColors": ["navy"],
                "preferredMaterials": ["cotton"],
            },
        },
        saved_look_ids=["look-1"],
    )
    source = CatalogKnowledgeSource()
    combined = resolve_domain_knowledge(
        ctx_res,
        decision_task="parity_check",
        domain="garment",
        queries=(),
        operational_source=source,
    )

    # All 6 consumers accept CombinedDecisionInput without any contract regression
    h_res = evaluate_hairstyle_from_combined_input(combined, knowledge_source=source)
    g_res = evaluate_grooming_from_combined_input(combined, knowledge_source=source)
    o_res = evaluate_outfit_from_combined_input(combined, wardrobe_items=(), explicit_occasion="casual")
    p_res = evaluate_product_personalization_from_combined_input(combined, candidates=(), wardrobe_items=())
    c_res = evaluate_complete_looks_from_combined_input(combined, catalog_candidates_by_slot={}, wardrobe_items=())
    l_res = evaluate_look_feed_from_combined_input(combined, knowledge_source=source)

    assert h_res.context_result is ctx_res
    assert g_res.context_result is ctx_res
    assert o_res.context_result is ctx_res
    assert p_res.context_result is ctx_res
    assert c_res.context_result is ctx_res
    assert l_res.context_result is ctx_res

    # Shared personalization works for a look from hairstyle/grooming/feed
    look_res = evaluate_personalization(
        ctx_res,
        build_personalization_candidate_for_look("look-1", candidate_kind="hairstyle"),
    )
    assert look_res.explicit_preference_alignment.status == SUPPORTED_COMPATIBLE

    # All 7 K8-K14 gates remain dormant
    gate_statuses = inspect_guidance_gate_dormancy()
    assert len(gate_statuses) == 7
    for gate in gate_statuses:
        assert gate.active is False
        assert gate.reason == "dormant_fail_closed"

    # Authoritative corpus intact (489 docs)
    docs = load_documents()
    assert len(docs) == 489
