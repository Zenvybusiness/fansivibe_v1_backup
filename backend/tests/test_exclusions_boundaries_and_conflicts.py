"""Focused tests for D4.4 — Exclusions, Dislikes, Boundaries, and Preference Conflict Intelligence."""

from __future__ import annotations

import ast
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.application.fashion_evaluation import (
    build_queries_for_fashion_candidates,
    evaluate_fashion_candidates_internal,
)
from app.application.personalization_evaluation import evaluate_personalization_internal
from app.domain.learning_controls import LearningControls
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
from app.application.combined_appearance_evaluation import evaluate_combined_appearance_internal
from app.application.knowledge_gates import inspect_guidance_gate_dormancy
from app.application.knowledge_resolution import resolve_domain_knowledge
from app.data.ffo.corpus import load_documents
from app.domain.services.combined_appearance_evaluation import CombinedAppearanceRequest
from app.domain.services.complete_looks_consumer import evaluate_complete_looks_from_combined_input
from app.domain.services.grooming_consumer import evaluate_grooming_from_combined_input
from app.domain.services.hairstyle_consumer import evaluate_hairstyle_from_combined_input
from app.domain.services.look_feed_consumer import evaluate_look_feed_from_combined_input
from app.domain.services.outfit_consumer import evaluate_outfit_from_combined_input
from app.domain.services.product_consumer import evaluate_product_personalization_from_combined_input
from app.infrastructure.external.knowledge import CatalogKnowledgeSource
from app.domain.services.context_builder import (
    ContextBuildResult,
    ContextBuilder,
    OwnerIsolationError,
)
from app.domain.services.decision_context import (
    OwnerScope,
    RequestContext,
)
from app.domain.services.fashion_evaluation import (
    FashionCandidateInput,
    OutfitComponentInput,
)
from app.domain.services.knowledge_resolver import (
    EligibilityOutcome,
    IdentityResolutionRecord,
    KnowledgeResolutionResult,
    ResolvedKnowledgeItem,
)
from app.domain.services.personalization_evaluation import (
    PersonalizationCandidateInput,
    evaluate_personalization,
)


BACKEND_ROOT = Path(__file__).resolve().parents[1]


_NOW = datetime(2026, 12, 10, 12, 0, tzinfo=timezone.utc)
_OWNER_ID = str(uuid4())


def _build_ctx(
    *,
    owner_id: str | None = _OWNER_ID,
    is_authenticated: bool = True,
    preferences: dict | None = None,
    style_profile: dict | None = None,
    learning_controls: LearningControls | None = None,
    wardrobe_item_ids: tuple[str, ...] | None = None,
    saved_look_ids: tuple[str, ...] | None = None,
    request_context: RequestContext | None = None,
    attribute_evidence: dict | None = None,
    explicit_corrections: dict | None = None,
) -> ContextBuildResult:
    owner = (
        OwnerScope.authenticated(owner_id=owner_id or _OWNER_ID)
        if is_authenticated
        else OwnerScope.guest()
    )
    prefs = dict(preferences or {})
    if explicit_corrections is not None:
        prefs["explicit_corrections"] = explicit_corrections
    return ContextBuilder.build(
        owner=owner,
        preferences=prefs,
        style_profile=style_profile,
        learning_controls=learning_controls or LearningControls(enabled=True, cutoff=None),
        preferred_look_ids=prefs.get("preferred_look_ids", prefs.get("preferredLookIds", ())),
        excluded_look_ids=prefs.get("excluded_look_ids", prefs.get("excludedLookIds", ())),
        wardrobe_item_ids=wardrobe_item_ids,
        saved_look_ids=saved_look_ids,
        request_context=request_context or RequestContext(),
        evaluation_time=_NOW,
    )


def _knowledge_result(*items: ResolvedKnowledgeItem) -> KnowledgeResolutionResult:
    return KnowledgeResolutionResult(
        decision_task="d44_test",
        domain="fashion",
        usage_purpose="internal_evaluation",
        ffo_version="1.0",
        catalog_knowledge_version="1.0",
        snapshot_digest="d44_test_digest",
        items=tuple(items),
        trace=(),
    )


def _eligible_knowledge_item(
    *,
    doc_id: str,
    requested_concept: str,
    canonical_id: str,
    entity_kind: str,
    resolution_kind: str = "exact",
    alias_used: str | None = None,
    attributes: dict | None = None,
    domain: str = "fashion",
) -> ResolvedKnowledgeItem:
    return ResolvedKnowledgeItem(
        requested_concept=requested_concept,
        identity=IdentityResolutionRecord(
            raw_query=requested_concept,
            resolution_kind=resolution_kind,
            canonical_id=canonical_id,
            entity_kind=entity_kind,
            alias_used=alias_used,
        ),
        resolution_status="resolved",
        domain=domain,
        knowledge_source="test_ffo",
        doc_id=doc_id,
        doc_type="concept",
        doc_version=1,
        attributes=attributes or {},
        rules=(),
        relationships=(),
        claims=(),
        evidence_available=True,
        lifecycle_status="published",
        usage_purpose="internal_evaluation",
        eligibility=EligibilityOutcome(
            requested_purpose="internal_evaluation",
            eligible=True,
            customer_eligible=False,
            rankable=False,
            explanation_eligible=False,
            internal_inspection_allowed=True,
            gate_active=False,
            receipt_verified=False,
            reason="internal_published_eligible",
            restrictions=("internal_only",),
        ),
    )


# ---------------------------------------------------------------------------
# 1. Pure-domain AST boundary
# ---------------------------------------------------------------------------


def test_d44_pure_domain_ast_boundary():
    """Verify personalization_evaluation.py and goal_evaluation.py stay pure domain."""
    forbidden_prefixes = ("fastapi", "sqlalchemy", "httpx", "requests", "os", "app.application", "app.infrastructure")
    for rel in (
        "app/domain/services/personalization_evaluation.py",
        "app/domain/services/goal_evaluation.py",
    ):
        src = (BACKEND_ROOT / rel).read_text(encoding="utf-8")
        tree = ast.parse(src)
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    assert not alias.name.startswith(forbidden_prefixes), (
                        f"Forbidden import {alias.name!r} in {rel}"
                    )
            elif isinstance(node, ast.ImportFrom) and node.module:
                assert not node.module.startswith(forbidden_prefixes), (
                    f"Forbidden import-from {node.module!r} in {rel}"
                )


# ---------------------------------------------------------------------------
# 2. Explicit dislike vs exclusion & semantic identity distinctions
# ---------------------------------------------------------------------------


def test_d44_explicit_dislike_vs_exclusion_and_semantic_identity():
    """Distinguish POL-19 dislikes from hard exclusions and exact/alias vs broader/related identities."""
    # A. Dislike (POL-19) -> SUPPORTED_CONSTRAINT, not hard exclusion
    ctx_dislike = _build_ctx(
        preferences={
            "explicit_style_preferences": {
                "dislikedColors": ["burgundy"],
                "dislikedPatterns": ["striped"],
                "dislikedAesthetics": ["punk"],
            }
        }
    )
    res_dislike = evaluate_personalization_internal(
        context_result=ctx_dislike,
        candidate=PersonalizationCandidateInput(
            candidate_id="cand-disliked-color",
            candidate_kind="garment",
            colors=("burgundy",),
            patterns=("striped",),
            aesthetics=("punk",),
        ),
    )
    assert res_dislike.explicit_preference_alignment.status == SUPPORTED_CONSTRAINT
    assert res_dislike.exclusions_and_boundaries.status == SUPPORTED_CONSTRAINT
    assert "pol_19_dislike_not_hard_production_exclusion" in res_dislike.exclusions_and_boundaries.evidence_notes

    # B. Explicit exclusion -> SUPPORTED_INCOMPATIBLE
    ctx_excl = _build_ctx(
        preferences={
            "explicit_style_preferences": {
                "excludedMaterials": ["silk"],
                "excludedGarmentCategories": ["blazer"],
            },
            "excluded_look_ids": ["look-excl-1"],
        }
    )
    res_excl = evaluate_personalization_internal(
        context_result=ctx_excl,
        candidate=PersonalizationCandidateInput(
            candidate_id="cand-excl",
            candidate_kind="garment",
            garment_category="blazer",
            materials=("silk",),
            material_composition_verified=True,
            look_id="look-excl-1",
        ),
    )
    assert res_excl.explicit_preference_alignment.status == SUPPORTED_INCOMPATIBLE
    assert res_excl.exclusions_and_boundaries.status == SUPPORTED_INCOMPATIBLE
    assert "excluded_material" in res_excl.exclusions_and_boundaries.reasons
    assert "excluded_garment_category" in res_excl.exclusions_and_boundaries.reasons
    assert "excluded_look:look-excl-1" in res_excl.exclusions_and_boundaries.reasons

    # C. Non-equivalent material identity (denim != cotton) & non-exact category restriction
    kr = _knowledge_result(
        _eligible_knowledge_item(
            doc_id="term-denim",
            requested_concept="denim",
            canonical_id="denim",
            entity_kind="textile",
            resolution_kind="exact",
        ),
        _eligible_knowledge_item(
            doc_id="term-cotton",
            requested_concept="cotton",
            canonical_id="cotton",
            entity_kind="material",
            resolution_kind="exact",
        ),
        _eligible_knowledge_item(
            doc_id="term-outerwear-narrow",
            requested_concept="trench-coat",
            canonical_id="outerwear",
            entity_kind="garment_category",
            resolution_kind="narrower",
        ),
    )
    ctx_non_ext = _build_ctx(
        preferences={
            "explicit_style_preferences": {
                "excludedMaterials": ["denim"],
                "excludedGarmentCategories": ["outerwear"],
            }
        }
    )
    res_non_ext = evaluate_personalization_internal(
        context_result=ctx_non_ext,
        candidate=PersonalizationCandidateInput(
            candidate_id="cand-cotton-trench",
            candidate_kind="garment",
            garment_category="trench-coat",
            materials=("cotton",),
            material_composition_verified=True,
        ),
        knowledge_result=kr,
    )
    assert res_non_ext.exclusions_and_boundaries.status == INFORMATION_AVAILABLE
    assert "non_exact_category_exclusion_not_extended" in res_non_ext.explicit_preference_alignment.evidence_notes


# ---------------------------------------------------------------------------
# 3. Verified, unknown, and partial material composition
# ---------------------------------------------------------------------------


def test_d44_material_composition_verified_unknown_and_partial():
    """Unknown or partial composition must never establish compliance with material exclusions."""
    ctx = _build_ctx(
        preferences={"explicit_style_preferences": {"excludedMaterials": ["polyester"]}}
    )

    # 1. Unknown / unverified composition (generic MADE_FROM only) -> UNKNOWN
    res_unknown = evaluate_personalization_internal(
        context_result=ctx,
        candidate=PersonalizationCandidateInput(
            candidate_id="cand-unverified",
            candidate_kind="garment",
            materials=("cotton",),
            material_composition_verified=False,
            generic_associated_materials=("cotton",),
        ),
    )
    assert res_unknown.exclusions_and_boundaries.status == UNKNOWN
    assert "material_composition" in res_unknown.exclusions_and_boundaries.missing_candidate_fields

    # 2. Partial composition without excluded material -> UNKNOWN
    res_partial_clean = evaluate_personalization_internal(
        context_result=ctx,
        candidate=PersonalizationCandidateInput(
            candidate_id="cand-partial-clean",
            candidate_kind="garment",
            materials=("cotton",),
            composition_percentages={"cotton": 60},
            is_partial_composition=True,
            material_composition_verified=True,
        ),
    )
    assert res_partial_clean.exclusions_and_boundaries.status == UNKNOWN
    assert (
        "partial_composition_cannot_establish_absence_of_excluded_material"
        in res_partial_clean.exclusions_and_boundaries.evidence_notes
    )

    # 3. Partial composition WITH excluded material present -> SUPPORTED_INCOMPATIBLE
    res_partial_hit = evaluate_personalization_internal(
        context_result=ctx,
        candidate=PersonalizationCandidateInput(
            candidate_id="cand-partial-hit",
            candidate_kind="garment",
            materials=("cotton", "polyester"),
            composition_percentages={"cotton": 60, "polyester": 20},
            is_partial_composition=True,
            material_composition_verified=True,
        ),
    )
    assert res_partial_hit.exclusions_and_boundaries.status == SUPPORTED_INCOMPATIBLE
    assert "excluded_material" in res_partial_hit.exclusions_and_boundaries.reasons

    # 4. Complete verified composition without excluded material -> INFORMATION_AVAILABLE
    res_verified_clean = evaluate_personalization_internal(
        context_result=ctx,
        candidate=PersonalizationCandidateInput(
            candidate_id="cand-verified-clean",
            candidate_kind="garment",
            materials=("cotton",),
            composition_percentages={"cotton": 100},
            is_partial_composition=False,
            material_composition_verified=True,
        ),
    )
    assert res_verified_clean.exclusions_and_boundaries.status == INFORMATION_AVAILABLE


# ---------------------------------------------------------------------------
# 4. Preference conflict intelligence & practical restriction non-masking
# ---------------------------------------------------------------------------


def test_d44_preference_conflicts_and_practical_non_masking():
    """Detect intrinsic, exact-vs-family, goal, practical, and unrelated non-conflict cases."""
    kr_navy = _knowledge_result(
        _eligible_knowledge_item(
            doc_id="term-navy",
            requested_concept="navy",
            canonical_id="navy",
            entity_kind="color",
            resolution_kind="exact",
            attributes={"semantic_family": "blue"},
            domain="color",
        ),
        _eligible_knowledge_item(
            doc_id="term-blue",
            requested_concept="blue",
            canonical_id="blue",
            entity_kind="color",
            resolution_kind="exact",
            attributes={"semantic_family": "blue"},
            domain="color",
        ),
    )

    # A. Intrinsic profile-level conflict + exact vs broad family conflict (even with candidate=None)
    ctx_intrinsic = _build_ctx(
        preferences={
            "explicit_style_preferences": {
                "preferredColors": ["navy"],
                "dislikedColors": ["blue"],
                "preferredMaterials": ["linen"],
                "excludedMaterials": ["linen"],
            }
        }
    )
    res_intrinsic = evaluate_personalization_internal(
        context_result=ctx_intrinsic,
        candidate=None,
        knowledge_result=kr_navy,
    )
    assert res_intrinsic.preference_conflicts.status == CONFLICTING_INFORMATION
    kinds = {d.conflict_kind for d in res_intrinsic.preference_conflict_details}
    assert "preferred_vs_excluded_material" in kinds
    assert "exact_vs_broad_family_color_preference_conflict" in kinds

    # B. Unrelated independent preferences do NOT create artificial conflicts
    ctx_unrelated = _build_ctx(
        preferences={
            "explicit_style_preferences": {
                "preferredColors": ["navy"],
                "dislikedColors": ["red"],
            }
        }
    )
    res_unrelated = evaluate_personalization_internal(
        context_result=ctx_unrelated,
        candidate=PersonalizationCandidateInput(
            candidate_id="cand-navy",
            candidate_kind="garment",
            colors=("navy",),
        ),
        knowledge_result=kr_navy,
    )
    assert res_unrelated.preference_conflicts.status == SUPPORTED_COMPATIBLE
    assert res_unrelated.preference_conflict_details == ()

    # C. Positive budget & preferred aesthetic never mask unknown/incompatible practical restriction
    ctx_prac = _build_ctx(
        preferences={
            "explicit_style_preferences": {"preferredAesthetics": ["minimalist"]},
            "practical_restrictions": "waterproof_required",
        },
        request_context=RequestContext(
            request_budget_cap=200.0,
            request_budget_currency="USD",
        ),
    )
    res_prac_unknown = evaluate_personalization_internal(
        context_result=ctx_prac,
        candidate=PersonalizationCandidateInput(
            candidate_id="cand-jacket",
            candidate_kind="garment",
            aesthetics=("minimalist",),
            materials=("cotton",),
            price=120.0,
            currency="USD",
        ),
    )
    assert res_prac_unknown.practical_preference_alignment.status == UNKNOWN
    assert res_prac_unknown.practical_preference_alignment.status != SUPPORTED_FEASIBLE

    res_prac_incompat = evaluate_personalization_internal(
        context_result=ctx_prac,
        candidate=PersonalizationCandidateInput(
            candidate_id="cand-jacket-not-wp",
            candidate_kind="garment",
            aesthetics=("minimalist",),
            materials=("cotton",),
            verified_functional_features={"waterproof": False},
            price=120.0,
            currency="USD",
        ),
    )
    assert res_prac_incompat.practical_preference_alignment.status == SUPPORTED_INCOMPATIBLE
    assert res_prac_incompat.preference_conflicts.status == CONFLICTING_INFORMATION


# ---------------------------------------------------------------------------
# 5. Appearance boundaries, POL-15, POL-19 & general grooming isolation
# ---------------------------------------------------------------------------


def test_d44_appearance_boundaries_pol15_pol19_and_grooming_isolation():
    """Verify POL-19 appearance boundaries, POL-15 goal/preservation conflicts, and grooming isolation."""
    ctx_boundary = _build_ctx(
        preferences={
            "appearance_boundaries": "no_short_haircuts",
            "excluded_look_ids": ["buzz-cut"],
            "appearance_goals": "grow longer wavy hair",
            "structured_goals": [
                {
                    "goalId": "g-hair-1",
                    "category": "hair",
                    "desiredChanges": "cut hair shorter",
                    "preserveCharacteristics": "keep hair length",
                    "status": "active",
                }
            ],
        }
    )
    res_boundary = evaluate_personalization_internal(
        context_result=ctx_boundary,
        candidate=PersonalizationCandidateInput(
            candidate_id="buzz-cut",
            candidate_kind="hairstyle",
            look_id="buzz-cut",
        ),
    )
    assert res_boundary.exclusions_and_boundaries.status == POLICY_BLOCKED
    assert "POL-19" in res_boundary.exclusions_and_boundaries.policy_blockers
    assert "excluded_look:buzz-cut" in res_boundary.exclusions_and_boundaries.reasons
    assert res_boundary.goal_alignment.status == POLICY_BLOCKED
    assert "POL-15" in res_boundary.goal_alignment.policy_blockers
    assert res_boundary.preference_conflicts.status == CONFLICTING_INFORMATION
    assert "goal_conflict:change_vs_preservation" in res_boundary.preference_conflicts.reasons

    # General grooming remains isolated from beard-specific requirements
    ctx_grooming = _build_ctx(
        preferences={"preferred_look_ids": ["beard-short-boxed"]},
    )
    res_grooming = evaluate_personalization_internal(
        context_result=ctx_grooming,
        candidate=PersonalizationCandidateInput(
            candidate_id="facial-cleanser-routine",
            candidate_kind="grooming",
            look_id="facial-cleanser-routine",
            grooming_journey="grooming",
        ),
        requested_beard_style="short_boxed",
    )
    assert (
        "general_grooming_isolated_from_beard_preferences"
        in res_grooming.explicit_preference_alignment.evidence_notes
    )
    assert "requested_beard_style_match" not in res_grooming.explicit_preference_alignment.reasons


# ---------------------------------------------------------------------------
# 6. Complete outfit restrictions & independent component outcomes
# ---------------------------------------------------------------------------


def test_d44_complete_outfit_restrictions_and_component_isolation():
    """Compatible components must not erase another component's exclusion or unverified material."""
    ctx_outfit = _build_ctx(
        preferences={
            "explicit_style_preferences": {
                "preferredColors": ["navy"],
                "excludedMaterials": ["wool"],
            }
        }
    )
    outfit_with_excluded_component = FashionCandidateInput(
        candidate_id="outfit-mixed-excl",
        fashion_category="outfit",
        source_kind="outfit_combination",
        outfit_components=(
            OutfitComponentInput(
                component_id="top-navy-cotton",
                slot="top",
                source_kind="catalog_product",
                category="top",
                color="navy",
                material="cotton",
            ),
            OutfitComponentInput(
                component_id="bottom-wool",
                slot="bottom",
                source_kind="catalog_product",
                category="bottom",
                color="beige",
                material="wool",
            ),
        ),
    )
    d3_res = evaluate_fashion_candidates_internal(ctx_outfit, [outfit_with_excluded_component])
    p_eval = d3_res.evaluations[0].personalization_evaluation
    assert p_eval is not None
    assert p_eval.exclusions_and_boundaries.status == SUPPORTED_INCOMPATIBLE
    assert p_eval.preference_conflicts.status == CONFLICTING_INFORMATION

    # Outfit with 1 verified cotton component + 1 unverified component -> UNKNOWN for material exclusion
    outfit_with_unverified_component = FashionCandidateInput(
        candidate_id="outfit-unverified-comp",
        fashion_category="outfit",
        source_kind="outfit_combination",
        outfit_components=(
            OutfitComponentInput(
                component_id="top-cotton",
                slot="top",
                source_kind="catalog_product",
                category="top",
                color="navy",
                material="cotton",
            ),
            OutfitComponentInput(
                component_id="bottom-unknown-mat",
                slot="bottom",
                source_kind="catalog_product",
                category="bottom",
                color="beige",
                material=None,
            ),
        ),
    )
    d3_unverified = evaluate_fashion_candidates_internal(ctx_outfit, [outfit_with_unverified_component])
    p_unv = d3_unverified.evaluations[0].personalization_evaluation
    assert p_unv is not None
    assert p_unv.exclusions_and_boundaries.status == UNKNOWN


# ---------------------------------------------------------------------------
# 7. Explicit corrections, clears, learning restrictions, isolation & counterfactuals
# ---------------------------------------------------------------------------


def test_d44_corrections_clears_learning_isolation_and_counterfactuals():
    """Verify explicit preference protection, clears, learning cutoff, isolation, and counterfactuals."""
    # A. Explicit clears (() vs None) and personal counterfactuals
    ctx_active = _build_ctx(
        preferences={"explicit_style_preferences": {"excludedMaterials": ["leather"]}},
        explicit_corrections={"excluded_materials": {"corrected_to": ["leather"]}},
    )
    cand = PersonalizationCandidateInput(
        candidate_id="cand-leather",
        candidate_kind="footwear",
        materials=("leather",),
        material_composition_verified=True,
    )
    res_active = evaluate_personalization_internal(context_result=ctx_active, candidate=cand)
    assert res_active.exclusions_and_boundaries.status == SUPPORTED_INCOMPATIBLE

    # Counterfactual: explicitly clear excludedMaterials -> []
    ctx_cleared = _build_ctx(
        preferences={"explicit_style_preferences": {"excludedMaterials": []}},
    )
    res_cleared = evaluate_personalization_internal(context_result=ctx_cleared, candidate=cand)
    assert "excluded_materials" in res_cleared.cleared_fields
    assert res_cleared.exclusions_and_boundaries.status == NOT_EVALUATED

    # B. Inferred wardrobe affinity vs explicit dislike under LearningControls
    wardrobe = [
        SimpleNamespace(id="w1", user_id=_OWNER_ID, category="top", color="red", material="cotton", fit="regular", is_favorite=False, created_at=None),
        SimpleNamespace(id="w2", user_id=_OWNER_ID, category="top", color="red", material="cotton", fit="regular", is_favorite=False, created_at=None),
    ]
    ctx_inferred = _build_ctx(
        preferences={"explicit_style_preferences": {"dislikedColors": ["red"]}},
        learning_controls=LearningControls(enabled=True, cutoff=None),
    )
    res_inferred_conflict = evaluate_personalization_internal(
        context_result=ctx_inferred,
        wardrobe_items=wardrobe,
        candidate=None,
    )
    assert res_inferred_conflict.preference_conflicts.status == CONFLICTING_INFORMATION
    assert (
        "inferred_wardrobe_color_overridden_by_explicit_dislike"
        in res_inferred_conflict.preference_conflicts.reasons
    )

    # Learning disabled suppresses inferred signals & conflict while keeping explicit dislike intact
    ctx_disabled = _build_ctx(
        preferences={"explicit_style_preferences": {"dislikedColors": ["red"]}},
        learning_controls=LearningControls(enabled=False, cutoff=None),
    )
    res_disabled = evaluate_personalization_internal(
        context_result=ctx_disabled,
        wardrobe_items=wardrobe,
        candidate=PersonalizationCandidateInput(
            candidate_id="cand-red",
            candidate_kind="garment",
            colors=("red",),
        ),
    )
    assert res_disabled.behavioral_learning_applicability.status == POLICY_BLOCKED
    assert res_disabled.exclusions_and_boundaries.status == SUPPORTED_CONSTRAINT
    assert "inferred_wardrobe_color_overridden_by_explicit_dislike" not in res_disabled.preference_conflicts.reasons

    # C. Guest isolation
    ctx_guest = _build_ctx(owner_id=None, is_authenticated=False)
    with pytest.raises(OwnerIsolationError):
        evaluate_personalization(ctx_guest, wardrobe_items=wardrobe)

    # D. Knowledge counterfactual (alias-wine -> burgundy)
    kr_wine = _knowledge_result(
        _eligible_knowledge_item(
            doc_id="alias-wine",
            requested_concept="wine",
            canonical_id="burgundy",
            entity_kind="color",
            resolution_kind="equivalent",
            alias_used="wine",
            domain="color",
        ),
    )
    ctx_wine = _build_ctx(
        preferences={"explicit_style_preferences": {"dislikedColors": ["burgundy"]}}
    )
    cand_wine = PersonalizationCandidateInput(
        candidate_id="cand-wine",
        candidate_kind="garment",
        colors=("wine",),
    )
    res_with_k = evaluate_personalization_internal(
        context_result=ctx_wine, candidate=cand_wine, knowledge_result=kr_wine
    )
    res_no_k = evaluate_personalization_internal(
        context_result=ctx_wine, candidate=cand_wine, knowledge_result=None
    )
    assert res_with_k.exclusions_and_boundaries.status == SUPPORTED_CONSTRAINT
    assert res_no_k.exclusions_and_boundaries.status == INFORMATION_AVAILABLE


# ---------------------------------------------------------------------------
# 8. Six-consumer parity, dormant K8-K14 gates & 489-doc corpus integrity
# ---------------------------------------------------------------------------


def test_d44_consumer_parity_dormant_gates_and_corpus_integrity():
    """Verify D1-D3 consumers, dormant K8-K14 gates, and 489-doc authoritative corpus."""
    ctx = _build_ctx(
        preferences={
            "explicit_style_preferences": {
                "preferredColors": ["navy"],
                "excludedMaterials": ["wool"],
            }
        }
    )
    source = CatalogKnowledgeSource()
    combined = resolve_domain_knowledge(
        ctx,
        decision_task="d44_parity",
        domain="garment",
        queries=(),
        operational_source=source,
    )
    assert evaluate_product_personalization_from_combined_input(combined, candidates=(), wardrobe_items=()).context_result is ctx
    assert evaluate_outfit_from_combined_input(combined, wardrobe_items=(), explicit_occasion="casual").context_result is ctx
    assert evaluate_hairstyle_from_combined_input(combined, knowledge_source=source).context_result is ctx
    assert evaluate_grooming_from_combined_input(combined, knowledge_source=source).context_result is ctx
    assert evaluate_complete_looks_from_combined_input(combined, catalog_candidates_by_slot={}, wardrobe_items=()).context_result is ctx
    assert evaluate_look_feed_from_combined_input(combined, knowledge_source=source).context_result is ctx

    # D2 Combined appearance
    d2_res = evaluate_combined_appearance_internal(
        ctx,
        request=CombinedAppearanceRequest(
            decision_task="d44_d2_parity",
            include_hairstyle=True,
            hairstyle_candidate_ids=("textured_quiff",),
        ),
    )
    assert d2_res.personalization_evaluation is not None

    # D3 Fashion
    d3_cand = FashionCandidateInput(
        candidate_id="d3-p1",
        fashion_category="garment",
        source_kind="catalog_product",
        category="shirt",
        color="navy",
        material="cotton",
    )
    d3_res = evaluate_fashion_candidates_internal(ctx, [d3_cand])
    assert d3_res.evaluations[0].personalization_evaluation is not None

    # Dormant K8-K14 gates
    gate_statuses = inspect_guidance_gate_dormancy()
    assert len(gate_statuses) == 7
    assert all(not g.active and g.reason == "dormant_fail_closed" for g in gate_statuses)

    # Authoritative corpus integrity (489 docs)
    docs = load_documents()
    assert len(docs) == 489
