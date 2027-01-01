"""Focused executable tests for D3.7 Outfit and Aesthetic Intelligence."""

from __future__ import annotations

import ast
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from uuid import UUID, uuid4

import pytest

from app.application.complete_looks_consumer import evaluate_complete_looks_internal
from app.application.fashion_evaluation import evaluate_fashion_candidates_internal
from app.application.knowledge_gates import inspect_guidance_gate_dormancy
from app.application.look_feed_consumer import evaluate_look_feed_internal
from app.application.outfit_consumer import evaluate_outfit_internal
from app.data.ffo.approval_receipts import ReceiptBundleResult
from app.domain.learning_controls import LearningControls
from app.domain.ports.repositories import CatalogProductRecord, WardrobeItemRecord
from app.domain.services.aesthetic_evaluation import (
    K12_OUTFIT_AESTHETIC_RULE_ID,
    K12_VISUAL_CHARACTERISTICS_RULE_ID,
)
from app.domain.services.appearance_evaluation import (
    INELIGIBLE_KNOWLEDGE,
    NOT_EVALUATED,
    POLICY_BLOCKED,
    SUPPORTED_COMPATIBLE,
    SUPPORTED_CONSTRAINT,
    SUPPORTED_FEASIBLE,
    SUPPORTED_INCOMPATIBLE,
    UNKNOWN,
)
from app.domain.services.outfit_compatibility import DEFAULT_OUTFIT_SLOTS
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
    build_fashion_candidate_from_wardrobe_item,
)
from app.domain.services.garment_evaluation import RULE_FITTED_WIDE_BALANCED_ID
from app.domain.services.knowledge_resolver import KnowledgeQuery
from app.domain.services.outfit_evaluation import (
    K11_EVIDENCE_RULE_ID,
    K11_FOOTWEAR_RULE_ID,
    K11_FORMULA_RULE_ID,
    K11_FUNDAMENTALS_RULE_ID,
    OutfitComponentInput,
    classify_outfit_knowledge_kind,
)
from app.infrastructure.external.knowledge import CatalogKnowledgeSource

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_pure_domain_ast_boundary_for_d37_modules():
    """Verify BA-3 pure-domain boundary on aesthetic_evaluation.py and outfit_evaluation.py."""
    forbidden_prefixes = (
        "fastapi",
        "sqlalchemy",
        "httpx",
        "requests",
        "os",
        "pathlib",
        "app.application",
        "app.infrastructure",
    )
    for rel in (
        "backend/app/domain/services/aesthetic_evaluation.py",
        "backend/app/domain/services/outfit_evaluation.py",
    ):
        tree = ast.parse((REPO_ROOT / rel).read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    assert not any(
                        alias.name == p or alias.name.startswith(f"{p}.")
                        for p in forbidden_prefixes
                    ), f"Forbidden import {alias.name!r} in {rel}"
            elif isinstance(node, ast.ImportFrom) and node.module:
                assert not any(
                    node.module == p or node.module.startswith(f"{p}.")
                    for p in forbidden_prefixes
                ), f"Forbidden import {node.module!r} in {rel}"


def test_outfit_component_composition_optional_and_missing_components():
    """Verify required vs optional slots, one-piece support, and duplicate-slot guard."""
    ctx = ContextBuilder.build(owner=OwnerScope(is_authenticated=True, owner_id="u-comp"))

    # 1. Top + bottom without accessories or layer -> valid composition
    separates = FashionCandidateInput(
        candidate_id="outfit-separates",
        fashion_category="outfit",
        source_kind="outfit_combination",
        outfit_components=(
            OutfitComponentInput(
                component_id="top-1",
                slot="top",
                canonical_id="fitted-top",
                fit="fitted",
                color="navy",
            ),
            OutfitComponentInput(
                component_id="bot-1",
                slot="bottom",
                canonical_id="wide-leg-trousers",
                silhouette="wide",
                color="beige",
            ),
        ),
    )
    # 2. One-piece without top/bottom -> valid composition
    one_piece = FashionCandidateInput(
        candidate_id="outfit-one-piece",
        fashion_category="outfit",
        source_kind="outfit_combination",
        outfit_components=(
            OutfitComponentInput(
                component_id="dress-1",
                slot="one_piece",
                canonical_id="wrap-dress",
                color="navy",
            ),
        ),
    )
    # 3. Missing required bottom -> UNKNOWN composition completeness
    incomplete = FashionCandidateInput(
        candidate_id="outfit-incomplete",
        fashion_category="outfit",
        source_kind="outfit_combination",
        outfit_components=(
            OutfitComponentInput(
                component_id="top-only",
                slot="top",
                canonical_id="fitted-top",
                fit="fitted",
            ),
        ),
    )
    # 4. Duplicate single slot (2 tops) -> SUPPORTED_INCOMPATIBLE
    duplicate = FashionCandidateInput(
        candidate_id="outfit-duplicate",
        fashion_category="outfit",
        source_kind="outfit_combination",
        outfit_components=(
            OutfitComponentInput(component_id="t1", slot="top", canonical_id="t-shirt"),
            OutfitComponentInput(component_id="t2", slot="top", canonical_id="oxford-shirt"),
            OutfitComponentInput(component_id="b1", slot="bottom", canonical_id="jeans"),
        ),
    )

    res = evaluate_fashion_candidates_internal(
        ctx, [separates, one_piece, incomplete, duplicate]
    )
    by_id = {e.candidate_id: e for e in res.evaluations}

    assert by_id["outfit-separates"].outfit_evaluation is not None
    assert by_id["outfit-separates"].outfit_evaluation.outfit_composition_completeness.status == SUPPORTED_FEASIBLE
    assert by_id["outfit-separates"].outfit_evaluation.operational_skeleton_slots == tuple(
        s.name for s in DEFAULT_OUTFIT_SLOTS
    )
    assert by_id["outfit-one-piece"].outfit_evaluation.outfit_composition_completeness.status == SUPPORTED_FEASIBLE
    assert by_id["outfit-incomplete"].outfit_evaluation.outfit_composition_completeness.status == UNKNOWN
    assert by_id["outfit-duplicate"].outfit_evaluation.outfit_composition_completeness.status == SUPPORTED_INCOMPATIBLE


def test_component_owner_and_guest_isolation():
    """Verify wardrobe components enforce owner/guest isolation."""
    guest_ctx = ContextBuilder.build(owner=OwnerScope(is_authenticated=False, session_id="guest-1"))
    wrong_owner_ctx = ContextBuilder.build(owner=OwnerScope(is_authenticated=True, owner_id="u-real"))

    wardrobe_outfit = FashionCandidateInput(
        candidate_id="outfit-wardrobe",
        fashion_category="outfit",
        source_kind="outfit_combination",
        outfit_components=(
            OutfitComponentInput(
                component_id="w-top",
                slot="top",
                source_kind="wardrobe_item",
                owner_id="u-other",
                wardrobe_item_id="wi-1",
                canonical_id="oxford-shirt",
            ),
            OutfitComponentInput(
                component_id="w-bot",
                slot="bottom",
                canonical_id="trousers",
            ),
        ),
    )

    with pytest.raises(OwnerIsolationError):
        evaluate_fashion_candidates_internal(guest_ctx, [wardrobe_outfit])
    with pytest.raises(OwnerIsolationError):
        evaluate_fashion_candidates_internal(wrong_owner_ctx, [wardrobe_outfit])


def test_published_outfit_rule_condition_mismatch_and_counterfactual():
    """Verify rule-fitted-wide-balanced consumption, mismatch, and counterfactual."""
    ctx = ContextBuilder.build(owner=OwnerScope(is_authenticated=True, owner_id="u-rules"))

    matched = FashionCandidateInput(
        candidate_id="outfit-match",
        fashion_category="outfit",
        source_kind="outfit_combination",
        outfit_components=(
            OutfitComponentInput(
                component_id="top-m",
                slot="top",
                canonical_id="fitted-top",
                fit="fitted",
                color="navy",
            ),
            OutfitComponentInput(
                component_id="bot-m",
                slot="bottom",
                canonical_id="wide-leg-trousers",
                silhouette="wide",
                color="beige",
            ),
        ),
    )
    mismatched = FashionCandidateInput(
        candidate_id="outfit-mismatch",
        fashion_category="outfit",
        source_kind="outfit_combination",
        outfit_components=(
            OutfitComponentInput(
                component_id="top-mm",
                slot="top",
                canonical_id="oversized-shirt",
                fit="oversized",
            ),
            OutfitComponentInput(
                component_id="bot-mm",
                slot="bottom",
                canonical_id="wide-leg-trousers",
                silhouette="wide",
            ),
        ),
    )

    with_rule = evaluate_fashion_candidates_internal(ctx, [matched, mismatched])
    by_id = {e.candidate_id: e for e in with_rule.evaluations}

    assert by_id["outfit-match"].aesthetic_compatibility.status == SUPPORTED_COMPATIBLE
    assert RULE_FITTED_WIDE_BALANCED_ID in by_id["outfit-match"].trace.rules_or_concepts_consumed
    assert by_id["outfit-mismatch"].outfit_evaluation.outfit_component_compatibility.status == UNKNOWN

    # Counterfactual: without rule-fitted-wide-balanced queried, match drops to UNKNOWN
    without_rule = evaluate_fashion_candidates_internal(
        ctx,
        [matched],
        explicit_queries=(
            KnowledgeQuery(domain="color", concept="navy"),
            KnowledgeQuery(domain="color", concept="beige"),
        ),
    )
    assert (
        without_rule.evaluations[0].outfit_evaluation.outfit_component_compatibility.status
        == UNKNOWN
    )
    assert RULE_FITTED_WIDE_BALANCED_ID not in without_rule.evaluations[0].trace.rules_or_concepts_consumed


def test_outfit_formulas_versus_general_principles_and_test_only_execution():
    """Distinguish structured formulas from combinations/principles & enforce draft fail-closed."""
    assert classify_outfit_knowledge_kind(K11_FORMULA_RULE_ID) == "structured_outfit_formula"
    assert classify_outfit_knowledge_kind(RULE_FITTED_WIDE_BALANCED_ID) == "individual_garment_combination"
    assert classify_outfit_knowledge_kind(K11_FUNDAMENTALS_RULE_ID) == "qualitative_outfit_principle"
    assert classify_outfit_knowledge_kind(K11_EVIDENCE_RULE_ID) == "general_decision_principle"
    assert classify_outfit_knowledge_kind(K12_OUTFIT_AESTHETIC_RULE_ID) == "aesthetic_description"

    ctx = ContextBuilder.build(owner=OwnerScope(is_authenticated=True, owner_id="u-formula"))
    cand = FashionCandidateInput(
        candidate_id="outfit-formula",
        fashion_category="outfit",
        source_kind="outfit_combination",
        requested_formula_id="everyday-separates",
        outfit_components=(
            OutfitComponentInput(
                component_id="t1", slot="top", canonical_id="oxford-shirt", fit="fitted"
            ),
            OutfitComponentInput(
                component_id="b1", slot="bottom", canonical_id="trousers", silhouette="wide"
            ),
        ),
    )

    # Real mode: structured formula blocked (draft), operational rule-fitted-wide-balanced preserved
    real_res = evaluate_fashion_candidates_internal(ctx, [cand])
    ev = real_res.evaluations[0]
    assert ev.outfit_evaluation.outfit_formula_evaluation.status == INELIGIBLE_KNOWLEDGE
    assert ev.outfit_evaluation.outfit_component_compatibility.status == SUPPORTED_COMPATIBLE
    assert ev.customer_eligible is False

    # Draft rule-k11-outfit-templates remains ineligible even with test_only receipt (strict draft guard)
    bundle = ReceiptBundleResult(
        bundle_status="verified",
        is_trusted=True,
        test_only=True,
        approvals={K11_FORMULA_RULE_ID: object()},  # type: ignore[dict-item]
        diagnostics=(),
        bundle_digest="test-digest-d37",
    )
    test_res = evaluate_fashion_candidates_internal(
        ctx,
        [cand],
        receipt_bundles_by_domain={"outfit": bundle},
        allow_test_only=True,
    )
    t_ev = test_res.evaluations[0]
    assert t_ev.outfit_evaluation.outfit_formula_evaluation.status == INELIGIBLE_KNOWLEDGE
    assert t_ev.customer_eligible is False

    # Reviewed relationship (rel-sneakers-pair-denim) requires explanation-scoped descriptive receipt
    fw_cand = FashionCandidateInput(
        candidate_id="outfit-fw-rel",
        fashion_category="outfit",
        source_kind="outfit_combination",
        outfit_components=(
            OutfitComponentInput(component_id="t1", slot="top", canonical_id="fitted-top", fit="fitted"),
            OutfitComponentInput(component_id="b1", slot="bottom", canonical_id="denim-jeans", silhouette="wide"),
            OutfitComponentInput(component_id="fw1", slot="footwear", canonical_id="white-sneakers"),
        ),
    )
    fw_bundle = ReceiptBundleResult(
        bundle_status="verified",
        is_trusted=True,
        test_only=True,
        approvals={
            "term-white-sneakers": object(),  # type: ignore[dict-item]
            "rel-sneakers-pair-denim": object(),  # type: ignore[dict-item]
        },
        receipt_purposes={
            "term-white-sneakers": "explanation",
            "rel-sneakers-pair-denim": "explanation",
        },
        diagnostics=(),
        bundle_digest="test-digest-fw",
    )
    fw_real = evaluate_fashion_candidates_internal(
        ctx,
        [fw_cand],
        explicit_queries=(
            KnowledgeQuery(domain="footwear", concept="white-sneakers"),
        ),
    )
    assert fw_real.evaluations[0].outfit_evaluation.outfit_component_compatibility.status == INELIGIBLE_KNOWLEDGE

    # Explanation-only descriptive receipt must NOT authorize decision_evaluation / ranking
    fw_decision = evaluate_fashion_candidates_internal(
        ctx,
        [fw_cand],
        explicit_queries=(
            KnowledgeQuery(domain="footwear", concept="white-sneakers", usage_purpose="decision_evaluation"),
        ),
        receipt_bundles_by_domain={"footwear": fw_bundle},
        allow_test_only=True,
        usage_purpose="decision_evaluation",
    )
    assert fw_decision.evaluations[0].outfit_evaluation.outfit_component_compatibility.status == INELIGIBLE_KNOWLEDGE
    assert fw_decision.evaluations[0].customer_eligible is False

    # Purpose-matched explanation request supports descriptive compatibility without customer eligibility
    fw_test = evaluate_fashion_candidates_internal(
        ctx,
        [fw_cand],
        explicit_queries=(
            KnowledgeQuery(domain="footwear", concept="white-sneakers", usage_purpose="explanation"),
        ),
        receipt_bundles_by_domain={"footwear": fw_bundle},
        allow_test_only=True,
        usage_purpose="explanation",
    )
    assert fw_test.evaluations[0].outfit_evaluation.outfit_component_compatibility.status == SUPPORTED_COMPATIBLE
    assert fw_test.evaluations[0].customer_eligible is False


def test_component_compatibility_does_not_establish_outfit_and_unrelated_blocker_isolated():
    """Individual component feasibility never auto-promotes outfit compatibility."""
    ctx = ContextBuilder.build(owner=OwnerScope(is_authenticated=True, owner_id="u-iso"))
    cand = FashionCandidateInput(
        candidate_id="outfit-sep",
        fashion_category="outfit",
        source_kind="outfit_combination",
        outfit_components=(
            OutfitComponentInput(
                component_id="t1",
                slot="top",
                canonical_id="fitted-top",
                fit="fitted",
                material="cotton",
            ),
            OutfitComponentInput(
                component_id="b1",
                slot="bottom",
                canonical_id="wide-leg-trousers",
                silhouette="wide",
                material="wool",
            ),
            OutfitComponentInput(
                component_id="fw1",
                slot="footwear",
                canonical_id="chelsea-boots",
            ),
        ),
    )
    # Query rule-fitted-wide-balanced (published) + rule-k11-footwear (draft) together
    res = evaluate_fashion_candidates_internal(
        ctx,
        [cand],
        explicit_queries=(
            KnowledgeQuery(domain="outfit", rule_id=RULE_FITTED_WIDE_BALANCED_ID),
            KnowledgeQuery(domain="outfit", rule_id=K11_FOOTWEAR_RULE_ID),
        ),
    )
    o_eval = res.evaluations[0].outfit_evaluation
    assert o_eval is not None
    # Unrelated draft footwear rule must NOT invalidate independent supported rule-fitted-wide-balanced
    assert o_eval.outfit_component_compatibility.status == SUPPORTED_COMPATIBLE
    rel_map = {r.relationship_kind: r for r in o_eval.cross_component_relationships}
    assert rel_map["garment_to_garment_silhouette"].dimension.status == SUPPORTED_COMPATIBLE
    assert rel_map["garment_to_footwear"].dimension.status == INELIGIBLE_KNOWLEDGE


def test_aesthetic_identity_characteristics_and_preference_distinction():
    """Verify single-component label non-classification, draft K12 block, and preference != compatibility."""
    ctx = ContextBuilder.build(
        owner=OwnerScope(is_authenticated=True, owner_id="u-aes"),
        preferences={"explicit_style_preferences": {"preferredAesthetics": ["minimalist"]}},
    )
    single_label_outfit = FashionCandidateInput(
        candidate_id="outfit-single-label",
        fashion_category="outfit",
        source_kind="outfit_combination",
        outfit_components=(
            OutfitComponentInput(
                component_id="t1",
                slot="top",
                canonical_id="oxford-shirt",
                aesthetic="minimalist",
                color="navy",
            ),
            OutfitComponentInput(
                component_id="b1",
                slot="bottom",
                canonical_id="trousers",
                color="beige",
            ),
        ),
    )
    aes_cand = FashionCandidateInput(
        candidate_id="aes-minimalist",
        fashion_category="aesthetic",
        canonical_id="minimalist",
        aesthetic="minimalist",
        knowledge_rule_ids=(K12_VISUAL_CHARACTERISTICS_RULE_ID,),
    )

    res = evaluate_fashion_candidates_internal(ctx, [single_label_outfit, aes_cand])
    by_id = {e.candidate_id: e for e in res.evaluations}

    # Single component label must NOT classify the whole outfit as minimalist
    o_aes = by_id["outfit-single-label"].outfit_evaluation.aesthetic_evaluation
    assert o_aes.characteristics_summary.single_component_label_only is True
    assert o_aes.characteristics_summary.inferred_aesthetic_id is None
    assert o_aes.outfit_aesthetic_compatibility.status == UNKNOWN

    # Preferred aesthetic does NOT prove outfit aesthetic compatibility
    assert by_id["aes-minimalist"].personal_preference_alignment.status == SUPPORTED_COMPATIBLE
    assert by_id["aes-minimalist"].aesthetic_evaluation.aesthetic_characteristics_coverage.status == INELIGIBLE_KNOWLEDGE
    assert by_id["aes-minimalist"].aesthetic_compatibility.status == INELIGIBLE_KNOWLEDGE


def test_combined_budget_missing_price_mixed_currency_material_and_d2_integration():
    """Verify combined budget semantics, material restrictions, clears, learning controls, & D2."""
    ctx = ContextBuilder.build(
        owner=OwnerScope(is_authenticated=True, owner_id="u-budget"),
        preferences={
            "explicit_style_preferences": {
                "excludedMaterials": ["wool"],
                "preferredAesthetics": ["classic"],
            },
        },
        request_context=RequestContext(
            request_budget_cap=100.0,
            request_budget_currency="USD",
        ),
    )

    # 1. Missing price on catalog component -> UNKNOWN (never treated as $0)
    missing_price = FashionCandidateInput(
        candidate_id="outfit-missing-price",
        fashion_category="outfit",
        source_kind="outfit_combination",
        outfit_components=(
            OutfitComponentInput(
                component_id="t1", slot="top", source_kind="catalog_product", price=50.0, currency="USD"
            ),
            OutfitComponentInput(
                component_id="b1", slot="bottom", source_kind="catalog_product", price=None, currency="USD"
            ),
        ),
    )
    # 2. Mixed currencies -> UNKNOWN currency_mismatch
    mixed_cur = FashionCandidateInput(
        candidate_id="outfit-mixed-cur",
        fashion_category="outfit",
        source_kind="outfit_combination",
        outfit_components=(
            OutfitComponentInput(
                component_id="t1", slot="top", source_kind="catalog_product", price=40.0, currency="USD"
            ),
            OutfitComponentInput(
                component_id="b1", slot="bottom", source_kind="catalog_product", price=40.0, currency="EUR"
            ),
        ),
    )
    # 3. Wardrobe ($0) + catalog ($80) <= $100, BUT excluded material wool -> budget must not hide constraint
    wardrobe_plus_wool = FashionCandidateInput(
        candidate_id="outfit-wardrobe-wool",
        fashion_category="outfit",
        source_kind="outfit_combination",
        outfit_components=(
            OutfitComponentInput(
                component_id="t1",
                slot="top",
                source_kind="wardrobe_item",
                owner_id="u-budget",
                material="cotton",
            ),
            OutfitComponentInput(
                component_id="b1",
                slot="bottom",
                source_kind="catalog_product",
                price=80.0,
                currency="USD",
                material="wool",
            ),
        ),
    )

    res = evaluate_fashion_candidates_internal(
        ctx,
        [missing_price, mixed_cur, wardrobe_plus_wool],
        include_d2_appearance=True,
    )
    by_id = {e.candidate_id: e for e in res.evaluations}

    assert by_id["outfit-missing-price"].practical_suitability.status == UNKNOWN
    assert by_id["outfit-mixed-cur"].practical_suitability.status == UNKNOWN
    assert by_id["outfit-mixed-cur"].outfit_evaluation.budget_summary.mixed_currencies is True
    assert by_id["outfit-wardrobe-wool"].outfit_evaluation.budget_summary.within_budget is True
    assert by_id["outfit-wardrobe-wool"].personal_preference_alignment.status == SUPPORTED_INCOMPATIBLE

    # LearningControls disabled + cleared aesthetic preferences
    paused_ctx = ContextBuilder.build(
        owner=OwnerScope(is_authenticated=True, owner_id="u-paused"),
        learning_controls=LearningControls(enabled=False),
        preferences={
            "explicit_style_preferences": {
                "preferredAesthetics": [],
                "dislikedAesthetics": [],
            }
        },
    )
    paused_res = evaluate_fashion_candidates_internal(
        paused_ctx,
        [
            FashionCandidateInput(
                candidate_id="aes-paused",
                fashion_category="aesthetic",
                canonical_id="classic",
                aesthetic="classic",
            )
        ],
    )
    assert paused_res.evaluations[0].personal_preference_alignment.status == UNKNOWN


def test_synthetic_isolation_parity_dormant_gates_and_corpus_integrity():
    """Verify synthetic isolation, legacy Complete Looks / Outfit parity, dormant gates, and corpus."""
    ctx = ContextBuilder.build(
        owner=OwnerScope(
            is_authenticated=True,
            owner_id="00000000-0000-0000-0000-000000000001",
        )
    )

    # Synthetic isolation
    syn_spec = SyntheticFashionConstraintSpec(
        fixture_id="syn-outfit-1",
        candidate_id="syn-outfit",
        fashion_category="outfit",
        compatible_aesthetics=("minimalist",),
    )
    syn_cand = FashionCandidateInput(
        candidate_id="syn-outfit",
        fashion_category="outfit",
        source_kind="synthetic_fixture",
        aesthetic="minimalist",
        is_synthetic=True,
    )
    syn_res = evaluate_fashion_candidates_internal(ctx, [syn_cand], synthetic_specs=[syn_spec])
    assert syn_res.evaluations[0].classification == "synthetic"
    assert syn_res.evaluations[0].customer_eligible is False
    assert syn_res.evaluations[0].outfit_evaluation.knowledge_eligibility.status == NOT_EVALUATED

    # Dormant K8-K14 gates
    gates = inspect_guidance_gate_dormancy()
    assert len(gates) == 7
    assert all(not g.active for g in gates)

    # Legacy Complete Looks & Outfit consumer parity
    top = CatalogProductRecord(
        id=uuid4(),
        title="Fitted Navy Tee",
        category="tops",
        subcategory="T-Shirts",
        attributes={"color": "navy", "material": "cotton", "fit": "fitted"},
        price=40.0,
        currency="USD",
    )
    bottom = CatalogProductRecord(
        id=uuid4(),
        title="Wide Beige Trousers",
        category="bottoms",
        subcategory="Trousers",
        attributes={"color": "beige", "material": "cotton", "silhouette": "wide"},
        price=70.0,
        currency="USD",
    )
    cl_res = evaluate_complete_looks_internal(
        ctx,
        lambda **kw: SimpleNamespace(
            items=[
                SimpleNamespace(product=p, ffo_bridge=None)
                for p in (top, bottom)
                if p.category in kw["criteria"].categories
            ]
        ),
    )
    assert cl_res.consumer_result.total_looks >= 1

    now = datetime.now(timezone.utc)
    wardrobe_items = [
        WardrobeItemRecord(
            id=uuid4(),
            user_id=UUID("00000000-0000-0000-0000-000000000001"),
            name="White Shirt",
            category="tops",
            color="white",
            material="cotton",
            fit="slim",
            is_favorite=False,
            image_ref=None,
            created_at=now,
            updated_at=now,
        ),
        WardrobeItemRecord(
            id=uuid4(),
            user_id=UUID("00000000-0000-0000-0000-000000000001"),
            name="Navy Chinos",
            category="bottoms",
            color="navy",
            material="cotton",
            fit="slim",
            is_favorite=False,
            image_ref=None,
            created_at=now,
            updated_at=now,
        ),
    ]
    out_ctx = ContextBuilder.build(
        owner=OwnerScope(
            is_authenticated=True,
            owner_id="00000000-0000-0000-0000-000000000001",
        )
    )
    out_res = evaluate_outfit_internal(out_ctx, wardrobe_items=wardrobe_items)
    assert out_res.consumer_result.winner is not None
    lf_res = evaluate_look_feed_internal(out_ctx, saved_look_records=[])
    assert len(lf_res.consumer_result.ranked_rows) > 0

    # Corpus integrity: 489 docs (66 published / 9 reviewed / 414 draft)
    docs = CatalogKnowledgeSource().retrieve_corpus_documents()
    assert len(docs) == 489
    assert sum(1 for d in docs if d.get("status") == "published") == 66
    assert sum(1 for d in docs if d.get("status") == "reviewed") == 9
    assert sum(1 for d in docs if d.get("status") == "draft") == 414
