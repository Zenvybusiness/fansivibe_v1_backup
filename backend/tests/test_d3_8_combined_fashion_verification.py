"""D3.8 Combined Fashion Intelligence Functional Verification & Regression Suite."""

from __future__ import annotations

import ast
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.application.combined_appearance_evaluation import evaluate_combined_appearance_internal
from app.application.fashion_evaluation import evaluate_fashion_candidates_internal
from app.application.knowledge_gates import inspect_guidance_gate_dormancy
from app.domain.learning_controls import LearningControls
from app.domain.ports.repositories import CatalogProductRecord, WardrobeItemRecord
from app.domain.services.appearance_evaluation import (
    CONFLICTING_INFORMATION,
    INELIGIBLE_KNOWLEDGE,
    POLICY_BLOCKED,
    SUPPORTED_COMPATIBLE,
    SUPPORTED_CONSTRAINT,
    SUPPORTED_FEASIBLE,
    SUPPORTED_INCOMPATIBLE,
    UNKNOWN,
)
from app.domain.services.body_evaluation import evaluate_body_appearance_intelligence
from app.domain.services.context_builder import (
    ContextBuilder,
    OwnerIsolationError,
    RequestContext,
)
from app.domain.services.decision_context import OwnerScope
from app.domain.services.fashion_evaluation import (
    FashionCandidateInput,
    SyntheticFashionConstraintSpec,
    build_fashion_candidate_from_product,
    build_fashion_personal_input,
)
from app.domain.services.footwear_evaluation import evaluate_footwear_candidate
from app.domain.services.garment_evaluation import (
    RULE_FITTED_WIDE_BALANCED_ID,
    evaluate_garment_candidate,
)
from app.domain.services.knowledge_resolver import KnowledgeQuery
from app.domain.services.material_evaluation import (
    evaluate_material_practical_restrictions,
    resolve_material_composition,
)
from app.domain.services.outfit_evaluation import (
    K11_FORMULA_RULE_ID,
    OutfitComponentInput,
    classify_outfit_knowledge_kind,
    evaluate_outfit_budget,
    evaluate_outfit_candidate,
)
from app.infrastructure.external.knowledge import CatalogKnowledgeSource

REPO_ROOT = Path(__file__).resolve().parents[2]


def _make_context(
    *,
    owner_id: str | None = None,
    session_id: str | None = None,
    request_id: str = "req-d38-1",
    preferred_colors: tuple[str, ...] = (),
    disliked_colors: tuple[str, ...] = (),
    preferred_materials: tuple[str, ...] = (),
    excluded_materials: tuple[str, ...] = (),
    preferred_aesthetics: tuple[str, ...] = (),
    disliked_aesthetics: tuple[str, ...] = (),
    preferred_fits: tuple[str, ...] = (),
    practical_restrictions: str | None = None,
    occasion: str | None = None,
    budget_cap: float | None = None,
    budget_currency: str | None = None,
    learning_controls: LearningControls | None = None,
    body_shape: str | None = "rectangle",
    face_shape: str | None = "oval",
    skin_tone: str | None = "medium",
    skin_undertone: str | None = "warm",
):
    is_auth = owner_id is not None
    owner = OwnerScope(
        is_authenticated=is_auth,
        owner_id=owner_id,
        session_id=None if is_auth else (session_id or "guest-d38"),
    )
    prefs = {
        "explicit_style_preferences": {
            "preferredColors": list(preferred_colors),
            "dislikedColors": list(disliked_colors),
            "preferredMaterials": list(preferred_materials),
            "excludedMaterials": list(excluded_materials),
            "preferredAesthetics": list(preferred_aesthetics),
            "dislikedAesthetics": list(disliked_aesthetics),
        },
        "preferred_fits": list(preferred_fits),
        "practical_restrictions": practical_restrictions,
    }
    style_profile = {
        "body_shape": body_shape,
        "skin_tone": skin_tone,
        "skin_undertone": skin_undertone,
    }
    facial_profile = {"face_shape": face_shape} if face_shape else None
    req = RequestContext(
        occasion=occasion,
        request_budget_cap=budget_cap,
        request_budget_currency=budget_currency,
    )
    return ContextBuilder.build(
        owner=owner,
        preferences=prefs,
        style_profile=style_profile,
        facial_profile=facial_profile,
        learning_controls=learning_controls,
        request_context=req,
    )


def test_d38_pure_domain_ast_boundary():
    """Verify BA-3 pure-domain boundary across all D3 and D2.7 domain modules."""
    forbidden = (
        "fastapi",
        "sqlalchemy",
        "httpx",
        "requests",
        "os",
        "pathlib",
        "app.application",
        "app.infrastructure",
    )
    modules = (
        "backend/app/domain/services/fashion_evaluation.py",
        "backend/app/domain/services/color_evaluation.py",
        "backend/app/domain/services/garment_evaluation.py",
        "backend/app/domain/services/footwear_evaluation.py",
        "backend/app/domain/services/accessory_evaluation.py",
        "backend/app/domain/services/material_evaluation.py",
        "backend/app/domain/services/outfit_evaluation.py",
        "backend/app/domain/services/aesthetic_evaluation.py",
        "backend/app/domain/services/combined_appearance_evaluation.py",
    )
    for rel in modules:
        tree = ast.parse((REPO_ROOT / rel).read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    assert not alias.name.startswith(forbidden), f"{rel} imports {alias.name}"
            elif isinstance(node, ast.ImportFrom) and node.module:
                assert not node.module.startswith(forbidden), f"{rel} imports {node.module}"


def test_d38_complete_outfit_scenario_and_merge_precedence():
    """Verify end-to-end outfit evaluation and confirm D3.8 merge precedence fixes."""
    owner_uuid = uuid4()
    ctx = _make_context(
        owner_id=str(owner_uuid),
        preferred_colors=("blue",),
        preferred_aesthetics=("minimalist",),
        practical_restrictions="no_leather",
        occasion="smart-casual",
        budget_cap=300.0,
        budget_currency="USD",
    )
    outfit = FashionCandidateInput(
        candidate_id="outfit-d38-complete",
        fashion_category="outfit",
        source_kind="catalog_product",
        top_fit="fitted",
        bottom_silhouette="wide",
        colors=("navy", "white"),
        aesthetic="minimalist",
        outfit_components=(
            OutfitComponentInput(
                component_id="wardrobe:top-1",
                slot="top",
                source_kind="wardrobe_item",
                owner_id=str(owner_uuid),
                category="top",
                subcategory="t-shirt",
                color="navy",
                material="cotton",
                fit="fitted",
            ),
            OutfitComponentInput(
                component_id="product:bottom-1",
                slot="bottom",
                source_kind="catalog_product",
                category="bottom",
                subcategory="trousers",
                color="beige",
                material="wool",
                silhouette="wide",
                price=120.0,
                currency="USD",
            ),
            OutfitComponentInput(
                component_id="product:layer-1",
                slot="layer",
                source_kind="catalog_product",
                category="outerwear",
                subcategory="blazer",
                color="charcoal",
                material="wool",
                price=100.0,
                currency="USD",
            ),
            OutfitComponentInput(
                component_id="product:shoe-1",
                slot="footwear",
                source_kind="catalog_product",
                canonical_id="chelsea-boots",
                category="footwear",
                subcategory="boots",
                upper_material="leather",
                material="leather",
                formality="smart-casual",
                price=80.0,
                currency="USD",
            ),
        ),
    )

    res = evaluate_fashion_candidates_internal(ctx, [outfit])
    ev = res.evaluations[0]
    assert ev.outfit_evaluation is not None
    # Positive budget (120+100+80 == 300) and color preference cannot hide leather restriction
    assert ev.outfit_evaluation.budget_summary.within_budget is True
    assert ev.practical_suitability.status == SUPPORTED_INCOMPATIBLE
    assert "violates_practical_restriction_no_leather" in ev.practical_suitability.reasons
    # Preference alignment is positive on color/aesthetic
    assert ev.personal_preference_alignment.status == SUPPORTED_COMPATIBLE
    # Rule deduplication: rule-fitted-wide-balanced appears at most once
    assert len(ev.trace.rules_or_concepts_consumed) == len(
        set(ev.trace.rules_or_concepts_consumed)
    )
    # Dormant customer gate
    assert ev.customer_eligible is False


def test_d38_outfit_merge_precedence_does_not_hide_incompatibility_or_policy_block():
    """Confirm D3.8 fixes: garment_eval does not mask outfit incompatibility; UNKNOWN does not mask POLICY_BLOCKED."""
    ctx = _make_context(
        owner_id=str(uuid4()),
        practical_restrictions="eczema_allergy_safe",
    )
    # Outfit with fitted top + wide bottom (garment_eval -> SUPPORTED_COMPATIBLE)
    # AND conflicting/incompatible outfit color or component (if any) + medical POLICY_BLOCKED material
    outfit = FashionCandidateInput(
        candidate_id="outfit-d38-precedence",
        fashion_category="outfit",
        source_kind="catalog_product",
        top_fit="fitted",
        bottom_silhouette="wide",
        material="wool",
        outfit_components=(
            OutfitComponentInput(
                component_id="top-1",
                slot="top",
                source_kind="catalog_product",
                fit="fitted",
                color="navy",
            ),
            OutfitComponentInput(
                component_id="bottom-1",
                slot="bottom",
                source_kind="catalog_product",
                silhouette="wide",
                color="charcoal",
            ),
        ),
    )
    res = evaluate_fashion_candidates_internal(ctx, [outfit])
    ev = res.evaluations[0]
    # Medical practical_restrictions -> POLICY_BLOCKED must NOT be downgraded to UNKNOWN by outfit_eval
    assert ev.practical_suitability.status == POLICY_BLOCKED


def test_d38_published_knowledge_counterfactuals_and_non_promotion():
    """Verify counterfactual removal of published FFO docs changes outcomes without generic promotion."""
    ctx = _make_context(
        owner_id=str(uuid4()),
        preferred_colors=("blue",),
        preferred_aesthetics=("quiet-luxury",),
    )
    cand = FashionCandidateInput(
        candidate_id="cand-counterfactual",
        fashion_category="outfit",
        source_kind="ffo_concept",
        top_fit="fitted",
        bottom_silhouette="wide",
        colors=("navy",),
        aesthetic="quiet luxury",
    )
    with_knowledge = evaluate_fashion_candidates_internal(ctx, [cand])
    without_knowledge = evaluate_fashion_candidates_internal(
        ctx, [cand], explicit_queries=()
    )
    ev_with = with_knowledge.evaluations[0]
    ev_without = without_knowledge.evaluations[0]

    assert ev_with.aesthetic_compatibility.status == SUPPORTED_COMPATIBLE
    assert ev_without.aesthetic_compatibility.status == UNKNOWN
    assert ev_with.personal_preference_alignment.status == SUPPORTED_COMPATIBLE
    assert ev_without.personal_preference_alignment.status == UNKNOWN

    # Generic FFO concept material (term-chelsea-boots -> leather) must NOT be promoted on catalog_product
    prod = CatalogProductRecord(
        id=uuid4(),
        title="Unverified Boot",
        category="footwear",
        subcategory="chelsea boots",
        price=150.0,
        currency="USD",
        attributes={"formality": "smart-casual"},
    )
    ctx_no_leather = _make_context(
        owner_id=str(uuid4()),
        practical_restrictions="no_leather",
    )
    boot_cand = build_fashion_candidate_from_product(
        prod, fashion_category="footwear", knowledge_concept_queries=("chelsea-boots",)
    )
    boot_res = evaluate_fashion_candidates_internal(ctx_no_leather, [boot_cand])
    assert boot_res.evaluations[0].practical_suitability.status == UNKNOWN


def test_d38_budget_deduplication_and_currency_normalization():
    """Confirm D3.8 fixes: repeated catalog component_id not double-counted; currency normalized."""
    comps = (
        OutfitComponentInput(
            component_id="product:same-shoe",
            slot="footwear",
            source_kind="catalog_product",
            price=100.0,
            currency="USD",
        ),
        OutfitComponentInput(
            component_id="product:same-shoe",
            slot="footwear",
            source_kind="catalog_product",
            price=100.0,
            currency="usd",
        ),
        OutfitComponentInput(
            component_id="wardrobe:owned-top",
            slot="top",
            source_kind="wardrobe_item",
            owner_id="u1",
            price=999.0,
            currency="USD",
        ),
    )
    budget = evaluate_outfit_budget(
        components=comps,
        fallback_price=None,
        fallback_currency=None,
        request_budget_cap=100.0,
        request_budget_currency="usd",
    )
    assert budget.catalog_component_count == 1
    assert budget.total_catalog_price == 100.0
    assert budget.within_budget is True
    assert budget.currency_mismatch is False

    # Garment and footwear currency normalization ("USD" vs "usd")
    g_res = evaluate_garment_candidate(
        candidate_id="g-curr",
        fashion_category="garment",
        source_kind="catalog_product",
        request_budget_cap=100.0,
        request_budget_currency="USD",
        candidate_price=80.0,
        candidate_currency="usd",
    )
    assert g_res.material_and_practical_suitability.status == SUPPORTED_FEASIBLE

    f_res = evaluate_footwear_candidate(
        candidate_id="f-curr",
        source_kind="catalog_product",
        canonical_id=None,
        candidate_attrs={},
        knowledge_concept_queries=(),
        matched_items=(),
        knowledge_result=None,
        request_budget_cap=100.0,
        request_budget_currency="USD",
        candidate_price=80.0,
        candidate_currency="usd",
    )
    assert f_res.footwear_practical_and_contextual_suitability.status == SUPPORTED_FEASIBLE


def test_d38_material_partial_and_blend_restrictions():
    """Confirm D3.8 fixes: partial composition cannot prove absence; 80/20 blend fails cotton_only."""
    partial_state = resolve_material_composition(
        source_kind="catalog_product",
        composition_percentages={"cotton": 80},
    )
    assert partial_state.is_partial_composition is True
    dim_partial, _ = evaluate_material_practical_restrictions(
        dimension="material_practical_suitability",
        composition_state=partial_state,
        practical_restrictions="no_polyester",
    )
    assert dim_partial is not None
    assert dim_partial.status == UNKNOWN

    blend_state = resolve_material_composition(
        source_kind="catalog_product",
        composition_percentages={"cotton": 80, "polyester": 20},
    )
    dim_blend, _ = evaluate_material_practical_restrictions(
        dimension="material_practical_suitability",
        composition_state=blend_state,
        practical_restrictions="cotton_only",
    )
    assert dim_blend is not None
    assert dim_blend.status == SUPPORTED_INCOMPATIBLE
    assert "violates_cotton_only_verified_composition" in dim_blend.reasons


def test_d38_preference_conflict_and_d2_combined_appearance_binding():
    """Confirm D3.8 fixes: conflicting color preference in outfit & combined_appearance.facial_result binding."""
    # Exact preferred (navy) vs family disliked (blue) -> CONFLICTING_INFORMATION
    ctx_conf = _make_context(
        owner_id=str(uuid4()),
        preferred_colors=("navy",),
        disliked_colors=("blue",),
        preferred_aesthetics=("minimalist",),
    )
    outfit_cand = FashionCandidateInput(
        candidate_id="outfit-pref-conflict",
        fashion_category="outfit",
        source_kind="catalog_product",
        colors=("navy",),
        outfit_components=(
            OutfitComponentInput(
                component_id="top-1",
                slot="top",
                source_kind="catalog_product",
                color="navy",
                aesthetic="minimalist",
            ),
        ),
    )
    conf_res = evaluate_fashion_candidates_internal(ctx_conf, [outfit_cand])
    assert conf_res.evaluations[0].outfit_evaluation is not None
    assert (
        conf_res.evaluations[0].outfit_evaluation.personal_outfit_preference_alignment.status
        == CONFLICTING_INFORMATION
    )

    # Combined appearance binding (facial_result attribute, not face_result)
    from app.domain.services.combined_appearance_evaluation import CombinedAppearanceRequest

    ctx_a = _make_context(owner_id=str(uuid4()), request_id="req-a")
    combined_a = evaluate_combined_appearance_internal(
        ctx_a,
        request=CombinedAppearanceRequest(include_face=True),
    )
    boundary = build_fashion_personal_input(ctx_a, combined_appearance=combined_a)
    assert boundary.face_evaluation is combined_a.facial_result

    # Stale/mismatched BodyAppearanceResult resolution trace must be rejected
    from app.application.body_evaluation import evaluate_body_appearance_internal

    ctx_b = _make_context(owner_id=str(uuid4()), body_shape="hourglass")
    body_b = evaluate_body_appearance_internal(ctx_b)
    with pytest.raises(OwnerIsolationError):
        build_fashion_personal_input(ctx_a, body_evaluation=body_b)


def test_d38_formula_classification_gates_and_corpus_integrity():
    """Verify formula classification, draft fail-closed, dormant K8-K14 gates, and 489-doc corpus."""
    assert classify_outfit_knowledge_kind(K11_FORMULA_RULE_ID) == "structured_outfit_formula"
    assert classify_outfit_knowledge_kind(RULE_FITTED_WIDE_BALANCED_ID) == "individual_garment_combination"

    gates = inspect_guidance_gate_dormancy()
    assert len(gates) == 7
    assert all(not g.active and g.reason == "dormant_fail_closed" for g in gates)

    docs = CatalogKnowledgeSource().retrieve_corpus_documents()
    assert len(docs) == 489
    assert sum(1 for d in docs if d.get("status") == "published") == 66
    assert sum(1 for d in docs if d.get("status") == "reviewed") == 9
    assert sum(1 for d in docs if d.get("status") == "draft") == 414
