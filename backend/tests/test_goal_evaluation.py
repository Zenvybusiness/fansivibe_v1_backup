"""Focused verification suite for Module 4 D4.2 — Goals and Desired Appearance Intelligence."""

from __future__ import annotations

import ast
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

import pytest

from app.application.combined_appearance_evaluation import evaluate_combined_appearance_internal
from app.application.decision_composition import SharedDecisionSession
from app.application.fashion_evaluation import evaluate_fashion_candidates_internal
from app.application.knowledge_gates import inspect_guidance_gate_dormancy
from app.application.knowledge_resolution import resolve_domain_knowledge
from app.application.personalization_evaluation import evaluate_personalization_internal
from app.data.ffo.corpus import load_documents
from app.domain.ports.repositories import WardrobeItemRecord
from app.domain.services.appearance_evaluation import (
    CONFLICTING_INFORMATION,
    INELIGIBLE_KNOWLEDGE,
    NOT_EVALUATED,
    POLICY_BLOCKED,
    SUPPORTED_COMPATIBLE,
    SUPPORTED_CONSTRAINT,
    SUPPORTED_INCOMPATIBLE,
    UNKNOWN,
)
from app.domain.services.combined_appearance_evaluation import CombinedAppearanceRequest
from app.domain.services.complete_looks_consumer import evaluate_complete_looks_from_combined_input
from app.domain.services.context_builder import ContextBuilder, OwnerIsolationError
from app.domain.services.decision_context import OwnerScope, RequestContext
from app.domain.services.fashion_evaluation import FashionCandidateInput
from app.domain.services.goal_evaluation import (
    GoalCandidateContext,
    SyntheticGoalEvaluationSpec,
    build_goal_evaluation_boundary,
    evaluate_goals,
)
from app.domain.services.grooming_consumer import evaluate_grooming_from_combined_input
from app.domain.services.hairstyle_consumer import evaluate_hairstyle_from_combined_input
from app.domain.services.look_feed_consumer import evaluate_look_feed_from_combined_input
from app.domain.services.outfit_consumer import evaluate_outfit_from_combined_input
from app.domain.services.personalization_evaluation import (
    PersonalizationCandidateInput,
    evaluate_personalization,
)
from app.domain.services.product_consumer import evaluate_product_personalization_from_combined_input
from app.infrastructure.external.knowledge import CatalogKnowledgeSource

_NOW = datetime(2026, 12, 10, 14, 0, tzinfo=timezone.utc)
_OWNER_ID = str(uuid4())
_OTHER_OWNER_ID = str(uuid4())


def _build_ctx(
    *,
    is_authenticated: bool = True,
    owner_id: str | None = _OWNER_ID,
    preferences: dict | None = None,
    style_profile: dict | None = None,
    request_context: RequestContext | None = None,
    saved_look_ids: list[str] | None = None,
    favorite_product_ids: list[str] | None = None,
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
        saved_look_ids=saved_look_ids,
        favorite_product_ids=favorite_product_ids,
        evaluation_time=_NOW,
    )


# ---------------------------------------------------------------------------
# 1. Pure-Domain AST Boundary
# ---------------------------------------------------------------------------


def test_goal_evaluation_pure_domain_ast_boundary():
    path = (
        Path(__file__).resolve().parents[1]
        / "app"
        / "domain"
        / "services"
        / "goal_evaluation.py"
    )
    tree = ast.parse(path.read_text(encoding="utf-8"))
    forbidden_prefixes = (
        "fastapi",
        "sqlalchemy",
        "httpx",
        "requests",
        "app.application",
        "app.infrastructure",
    )
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                assert not alias.name.startswith(forbidden_prefixes), f"Forbidden import: {alias.name}"
        elif isinstance(node, ast.ImportFrom) and node.module:
            assert not node.module.startswith(forbidden_prefixes), f"Forbidden import: {node.module}"


# ---------------------------------------------------------------------------
# 2. Structured Goal Resolution, Scope, Priority, Cleared vs Missing & Corrections
# ---------------------------------------------------------------------------


def test_structured_goal_resolution_missing_cleared_and_corrections():
    # Missing goals -> unknown, NOT_EVALUATED, no POL-15 blocker
    ctx_missing = _build_ctx(
        style_profile={"hair_type": "wavy", "hair_texture": "coarse", "face_shape": "oval"},
        saved_look_ids=["look-99"],
        favorite_product_ids=["prod-99"],
    )
    b_missing = build_goal_evaluation_boundary(ctx_missing)
    assert b_missing.structured_goals_is_unknown is True
    assert b_missing.structured_goals_is_cleared is False
    assert b_missing.policy_blockers == ()
    res_missing = evaluate_goals(ctx_missing)
    assert res_missing.goal_alignment.status == NOT_EVALUATED
    assert res_missing.desired_change_alignment.status == NOT_EVALUATED
    # Saved looks, favorites, and current appearance never infer goals
    assert res_missing.boundary.desired_outcomes == ()
    assert res_missing.boundary.desired_changes == ()

    # Explicitly cleared goals -> structured_goals_is_cleared=True, NOT_EVALUATED
    ctx_cleared = _build_ctx(preferences={"structured_goals": []})
    b_cleared = build_goal_evaluation_boundary(ctx_cleared)
    assert b_cleared.structured_goals_is_cleared is True
    assert b_cleared.structured_goals_is_unknown is False
    res_cleared = evaluate_goals(ctx_cleared)
    assert res_cleared.goal_alignment.status == NOT_EVALUATED
    assert res_cleared.goal_alignment.reasons == ("structured_goals_explicitly_cleared",)

    # Active vs completed goals, priority, scope, request-specific overrides, and corrections
    ctx_active = _build_ctx(
        preferences={
            "appearance_goals": "clean tailored look",
            "structured_goals": [
                {
                    "goalId": "g-hair-1",
                    "category": "hair",
                    "targetSubject": "currentHairstyleId",
                    "desiredOutcome": "textured crop",
                    "desiredChanges": "shorter sides",
                    "preserveCharacteristics": "natural curl texture",
                    "acceptableTradeoffs": "slightly higher styling time",
                    "priority": "high",
                    "status": "in_progress",
                },
                {
                    "goalId": "g-wardrobe-old",
                    "category": "wardrobe",
                    "targetSubject": "wardrobe",
                    "desiredOutcome": "capsule wardrobe",
                    "status": "completed",
                },
            ],
        },
        style_profile={
            "attribute_evidence": {
                "g-hair-1": {
                    "value": "medium-short sides",
                    "source": "manual_correction",
                    "confirmed_by_user": True,
                    "status": "explicit",
                }
            }
        },
        request_context=RequestContext(
            occasion="interview",
            dress_requirement_override=("business_formal",),
        ),
    )
    b_active = build_goal_evaluation_boundary(ctx_active)
    assert len(b_active.active_goals) == 1
    assert len(b_active.inactive_goals) == 1
    assert b_active.active_goals[0].scope == "appearance"
    assert b_active.active_goals[0].priority == "high"
    assert b_active.active_goals[0].has_explicit_correction is True
    assert b_active.inactive_goals[0].scope == "fashion"
    assert "dress_requirement_override:business_formal" in b_active.request_specific_goals
    assert "occasion:interview" in b_active.request_specific_goals
    assert "POL-15" in b_active.policy_blockers

    # Real mode preserves POL-15 enforcement
    res_real = evaluate_goals(ctx_active)
    assert res_real.internal_eligible is False
    assert res_real.customer_eligible is False
    assert res_real.goal_alignment.status == POLICY_BLOCKED
    assert "POL-15" in res_real.goal_alignment.policy_blockers
    assert res_real.desired_change_alignment.status == POLICY_BLOCKED
    assert res_real.characteristics_to_preserve.status == POLICY_BLOCKED


# ---------------------------------------------------------------------------
# 3. Synthetic Goal-to-Candidate Evaluation, Preservation & Trade-offs
# ---------------------------------------------------------------------------


def test_synthetic_hairstyle_goal_preservation_tradeoffs_and_counterfactual():
    ctx_hair = _build_ctx(
        preferences={
            "structured_goals": [
                {
                    "goalId": "g-hair-tex",
                    "category": "hair",
                    "targetSubject": "hairTexture",
                    "desiredOutcome": "textured layered crop",
                    "desiredChanges": "shorter sides and layered top",
                    "preserveCharacteristics": "natural curl texture",
                    "acceptableTradeoffs": "higher maintenance",
                    "status": "in_progress",
                }
            ]
        },
        style_profile={"hair_type": "curly", "hair_texture": "coarse"},
    )
    spec = SyntheticGoalEvaluationSpec(
        spec_id="syn-hair-1",
        goal_id="g-hair-tex",
        aligned_candidate_ids=("look-layered-crop", "look-layered-crop-high-maint"),
        misaligned_candidate_ids=("look-flat-buzz",),
        desired_change_attributes=("shorter_sides", "layered_top"),
        incompatible_change_attributes=("buzz_cut",),
        required_preserved_characteristics=("natural_curl_texture",),
        acceptable_tradeoff_attributes=("higher_maintenance",),
    )

    # 1. Aligned + desired changes + preserves natural texture
    cand_good = GoalCandidateContext(
        candidate_id="look-layered-crop",
        candidate_kind="hairstyle",
        changed_characteristics=("shorter_sides", "layered_top"),
        preserved_characteristics=("natural_curl_texture",),
        physical_feasibility_status="supported_feasible",
    )
    res_good = evaluate_personalization(
        ctx_hair,
        PersonalizationCandidateInput(candidate_id="look-layered-crop", candidate_kind="hairstyle"),
        goal_candidate=cand_good,
        synthetic_goal_spec=spec,
    )
    assert res_good.is_synthetic is True
    assert res_good.customer_eligible is False
    assert res_good.goal_alignment.status == SUPPORTED_COMPATIBLE
    assert res_good.desired_change_alignment.status == SUPPORTED_COMPATIBLE
    assert res_good.characteristics_to_preserve.status == SUPPORTED_COMPATIBLE
    assert "synthetic_goal_evaluation_isolated" in res_good.trace.limitations

    # 2. Acceptable trade-off applied (higher maintenance permitted while curl texture preserved)
    cand_tradeoff = GoalCandidateContext(
        candidate_id="look-layered-crop-high-maint",
        candidate_kind="hairstyle",
        changed_characteristics=("shorter_sides", "layered_top"),
        preserved_characteristics=("natural_curl_texture",),
    )
    spec_tradeoff = SyntheticGoalEvaluationSpec(
        spec_id="syn-hair-tradeoff",
        goal_id="g-hair-tex",
        aligned_candidate_ids=("look-layered-crop-high-maint",),
        desired_change_attributes=("shorter_sides", "layered_top"),
        required_preserved_characteristics=("natural_curl_texture",),
        violated_preserved_characteristics=("higher_maintenance",),
        acceptable_tradeoff_attributes=("higher_maintenance",),
    )
    res_tradeoff = evaluate_goals(ctx_hair, cand_tradeoff, synthetic_spec=spec_tradeoff)
    assert res_tradeoff.characteristics_to_preserve.status == SUPPORTED_CONSTRAINT

    # 3. Counterfactual: violating natural curl texture -> SUPPORTED_INCOMPATIBLE
    cand_bad_preserve = GoalCandidateContext(
        candidate_id="look-layered-crop",
        candidate_kind="hairstyle",
        changed_characteristics=("shorter_sides", "layered_top"),
        preserved_characteristics=(),
    )
    spec_violated = SyntheticGoalEvaluationSpec(
        spec_id="syn-hair-violated",
        goal_id="g-hair-tex",
        aligned_candidate_ids=("look-layered-crop",),
        desired_change_attributes=("shorter_sides", "layered_top"),
        required_preserved_characteristics=("natural_curl_texture",),
        violated_preserved_characteristics=("chemically_straightened",),
    )
    res_violated = evaluate_goals(ctx_hair, cand_bad_preserve, synthetic_spec=spec_violated)
    assert res_violated.characteristics_to_preserve.status == SUPPORTED_INCOMPATIBLE


# ---------------------------------------------------------------------------
# 4. Conflicts: Change vs Preservation, Competing Goals, Material Exclusion, Feasibility
# ---------------------------------------------------------------------------


def test_goal_conflicts_exclusions_and_physical_feasibility_guardrails():
    # A. Requested change conflicts with preservation requirement -> conflict + POL-15
    ctx_change_conflict = _build_ctx(
        preferences={
            "structured_goals": [
                {
                    "goalId": "g-conflict-1",
                    "category": "hair",
                    "targetSubject": "hairTexture",
                    "desiredChanges": "straighten hair texture",
                    "preserveCharacteristics": "natural curl texture",
                    "status": "active",
                }
            ]
        }
    )
    res_cc = evaluate_personalization(ctx_change_conflict)
    assert res_cc.goal_alignment.status == POLICY_BLOCKED
    assert "POL-15" in res_cc.goal_alignment.policy_blockers
    assert res_cc.preference_conflicts.status == CONFLICTING_INFORMATION
    assert any(c.conflict_kind == "change_vs_preservation" for c in res_cc.goal_evaluation.goal_conflicts)

    # B. Multiple competing goals on same subject -> conflict + POL-15 (no invented precedence)
    ctx_multi_conflict = _build_ctx(
        preferences={
            "structured_goals": [
                {
                    "goalId": "g-style-1",
                    "category": "personal_style",
                    "targetSubject": "styleType",
                    "desiredOutcome": "formal tailored look",
                    "status": "active",
                },
                {
                    "goalId": "g-style-2",
                    "category": "personal_style",
                    "targetSubject": "styleType",
                    "desiredOutcome": "relaxed casual look",
                    "status": "active",
                },
            ]
        }
    )
    res_mc = evaluate_personalization(ctx_multi_conflict)
    assert res_mc.goal_alignment.status == POLICY_BLOCKED
    assert res_mc.preference_conflicts.status == CONFLICTING_INFORMATION
    assert any(c.conflict_kind == "goal_vs_goal" for c in res_mc.goal_evaluation.goal_conflicts)

    # C. Fashion goal conflicts with explicit material exclusion -> goal cannot override exclusion
    ctx_excl = _build_ctx(
        preferences={
            "structured_goals": [
                {
                    "goalId": "g-mat-1",
                    "category": "wardrobe",
                    "desiredOutcome": "polished wool blazer",
                    "status": "active",
                }
            ],
            "explicit_style_preferences": {"excludedMaterials": ["wool"]},
        }
    )
    cand_wool = PersonalizationCandidateInput(
        candidate_id="cand-wool-blazer",
        candidate_kind="garment",
        garment_category="blazer",
        materials=("wool",),
    )
    res_excl = evaluate_personalization(
        ctx_excl,
        cand_wool,
        synthetic_goal_spec=SyntheticGoalEvaluationSpec(
            spec_id="syn-excl",
            aligned_candidate_ids=("cand-wool-blazer",),
        ),
    )
    assert res_excl.exclusions_and_boundaries.status == SUPPORTED_INCOMPATIBLE
    assert res_excl.goal_alignment.status == CONFLICTING_INFORMATION
    assert res_excl.preference_conflicts.status == CONFLICTING_INFORMATION

    # D. Desired appearance exceeds verified candidate physical feasibility
    cand_infeasible = GoalCandidateContext(
        candidate_id="cand-infeasible-cut",
        candidate_kind="hairstyle",
        physical_feasibility_status=SUPPORTED_INCOMPATIBLE,
    )
    res_inf = evaluate_goals(
        ctx_excl,
        cand_infeasible,
        synthetic_spec=SyntheticGoalEvaluationSpec(
            spec_id="syn-feas",
            aligned_candidate_ids=("cand-infeasible-cut",),
        ),
    )
    assert res_inf.goal_alignment.status == SUPPORTED_INCOMPATIBLE
    assert any(c.conflict_kind == "goal_vs_physical_feasibility" for c in res_inf.goal_conflicts)

    # E. Ineligible knowledge cannot promote goal alignment
    cand_inelig = GoalCandidateContext(
        candidate_id="cand-draft-rule",
        candidate_kind="garment",
        knowledge_eligibility_status=INELIGIBLE_KNOWLEDGE,
    )
    res_inelig = evaluate_goals(
        ctx_excl,
        cand_inelig,
        synthetic_spec=SyntheticGoalEvaluationSpec(
            spec_id="syn-inelig",
            aligned_candidate_ids=("cand-draft-rule",),
        ),
    )
    assert res_inelig.goal_alignment.status == INELIGIBLE_KNOWLEDGE


# ---------------------------------------------------------------------------
# 5. Snapshot Immutability, Owner/Guest Isolation, D2 & D3 Integration
# ---------------------------------------------------------------------------


def test_snapshot_immutability_owner_guest_isolation_and_d2_d3_integration():
    # Snapshot immutability across goal updates
    ctx_v1 = _build_ctx(
        preferences={
            "structured_goals": [
                {"goalId": "g-1", "category": "hair", "desiredOutcome": "short crop", "status": "active"}
            ]
        }
    )
    ctx_v2 = _build_ctx(preferences={"structured_goals": []})
    res_v1 = evaluate_goals(ctx_v1)
    res_v2 = evaluate_goals(ctx_v2)
    assert res_v1.goal_alignment.status == POLICY_BLOCKED
    assert res_v2.goal_alignment.status == NOT_EVALUATED

    # Guest isolation
    ctx_guest = _build_ctx(is_authenticated=False)
    foreign_wardrobe = WardrobeItemRecord(
        id=uuid4(),
        user_id=uuid4(),
        name="Jacket",
        category="outerwear",
        color="navy",
        material="cotton",
        is_favorite=False,
        image_ref=None,
        created_at=_NOW,
        updated_at=_NOW,
    )
    with pytest.raises(OwnerIsolationError):
        evaluate_personalization(ctx_guest, wardrobe_items=[foreign_wardrobe])

    # D2 Combined Appearance integration
    source = CatalogKnowledgeSource()
    ctx_d2 = _build_ctx(
        preferences={
            "appearance_goals": "sharp beard and hair balance",
            "structured_goals": [
                {"goalId": "g-beard", "category": "beard", "desiredOutcome": "boxed beard", "status": "active"}
            ],
        },
        style_profile={"face_shape": "oval", "hair_type": "wavy", "beard_present": True},
    )
    d2_res = evaluate_combined_appearance_internal(
        ctx_d2,
        request=CombinedAppearanceRequest(
            decision_task="d4_2_d2_goal_check",
            include_hairstyle=True,
            include_grooming=True,
            grooming_journey="beard",
            requested_beard_style="boxed beard",
        ),
        operational_source=source,
    )
    assert d2_res.personalization_evaluation is not None
    assert d2_res.personalization_evaluation.goal_evaluation is not None
    assert "requested_beard_style:boxed beard" in d2_res.personalization_evaluation.goal_evaluation.boundary.request_specific_goals
    assert d2_res.personalization_evaluation.goal_alignment.status == POLICY_BLOCKED

    # D3 Combined Fashion integration (goal "looking professional" does not auto-approve any formal garment)
    ctx_d3 = _build_ctx(
        preferences={
            "appearance_goals": "looking professional",
            "structured_goals": [
                {
                    "goalId": "g-prof",
                    "category": "occasion",
                    "desiredOutcome": "looking professional",
                    "status": "active",
                }
            ],
            "explicit_style_preferences": {"preferredColors": ["blue"], "excludedMaterials": ["polyester"]},
        }
    )
    cand_formal_poly = FashionCandidateInput(
        candidate_id="cand-formal-poly-suit",
        fashion_category="garment",
        source_kind="catalog_product",
        category="suit",
        color="navy",
        material="polyester",
        formality="formal",
    )
    d3_res = evaluate_fashion_candidates_internal(ctx_d3, [cand_formal_poly], operational_source=source)
    ev = d3_res.evaluations[0]
    assert ev.personalization_evaluation is not None
    assert ev.personalization_evaluation.goal_alignment.status == POLICY_BLOCKED
    assert ev.personalization_evaluation.exclusions_and_boundaries.status == SUPPORTED_INCOMPATIBLE
    assert ev.customer_eligible is False


# ---------------------------------------------------------------------------
# 6. D1-D3 Consumer Parity, Dormant Gates & Corpus Integrity
# ---------------------------------------------------------------------------


def test_consumer_parity_dormant_gates_and_corpus_integrity():
    ctx_res = _build_ctx(
        preferences={
            "structured_goals": [
                {"goalId": "g-1", "category": "personal_style", "desiredOutcome": "minimalist", "status": "active"}
            ]
        }
    )
    source = CatalogKnowledgeSource()
    combined = resolve_domain_knowledge(
        ctx_res,
        decision_task="d4_2_parity",
        domain="garment",
        queries=(),
        operational_source=source,
    )
    assert evaluate_hairstyle_from_combined_input(combined, knowledge_source=source).context_result is ctx_res
    assert evaluate_grooming_from_combined_input(combined, knowledge_source=source).context_result is ctx_res
    assert evaluate_outfit_from_combined_input(combined, wardrobe_items=(), explicit_occasion="casual").context_result is ctx_res
    assert evaluate_product_personalization_from_combined_input(combined, candidates=(), wardrobe_items=()).context_result is ctx_res
    assert evaluate_complete_looks_from_combined_input(combined, catalog_candidates_by_slot={}, wardrobe_items=()).context_result is ctx_res
    assert evaluate_look_feed_from_combined_input(combined, knowledge_source=source).context_result is ctx_res

    session = SharedDecisionSession(
        base_context_result=ctx_res,
        operational_source=source,
        evaluation_time=_NOW,
    )
    app_res = evaluate_personalization_internal(session=session)
    assert app_res.goal_alignment.status == POLICY_BLOCKED

    gate_statuses = inspect_guidance_gate_dormancy()
    assert len(gate_statuses) == 7
    assert all(not g.active and g.reason == "dormant_fail_closed" for g in gate_statuses)
    assert len(load_documents()) == 489
