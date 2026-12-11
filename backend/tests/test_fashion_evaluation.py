"""Focused executable verification for D3.1 Shared Fashion Evaluation Foundation."""

from __future__ import annotations

import ast
from datetime import datetime, timezone
from pathlib import Path
from uuid import UUID, uuid4

import pytest

from app.application.fashion_evaluation import evaluate_fashion_candidates_internal
from app.application.knowledge_gates import inspect_guidance_gate_dormancy
from app.data.ffo import corpus
from app.data.ffo.approval_receipts import ReceiptBundleResult
from app.domain.ports.repositories import CatalogProductRecord, WardrobeItemRecord
from app.domain.services.appearance_evaluation import (
    CONFLICTING_INFORMATION,
    INELIGIBLE_KNOWLEDGE,
    INFORMATION_AVAILABLE,
    NOT_EVALUATED,
    POLICY_BLOCKED,
    SUPPORTED_COMPATIBLE,
    SUPPORTED_CONSTRAINT,
    SUPPORTED_FEASIBLE,
    SUPPORTED_INCOMPATIBLE,
    UNKNOWN,
    UNSUPPORTED_KNOWLEDGE,
    VALID_DIMENSION_STATUSES,
)
from app.domain.services.context_builder import ContextBuilder, OwnerIsolationError
from app.domain.services.decision_context import (
    OwnerScope,
    RequestContext,
)
from app.domain.services.fashion_evaluation import (
    FASHION_EVALUATION_DIMENSIONS,
    SUPPORTED_FASHION_CATEGORIES,
    FashionCandidateInput,
    SyntheticFashionConstraintSpec,
    build_fashion_candidate_from_product,
    build_fashion_candidate_from_wardrobe_item,
    evaluate_fashion_candidates,
)
from app.domain.services.knowledge_resolver import (
    CombinedDecisionInput,
    KnowledgeResolutionResult,
)


def _sample_product(
    *,
    color: str | None = "navy",
    material: str | None = "cotton",
    fit: str | None = "slim",
    silhouette: str | None = None,
    price: float | None = 1200.0,
    currency: str | None = "INR",
) -> CatalogProductRecord:
    return CatalogProductRecord(
        id=UUID("11111111-1111-1111-1111-111111111111"),
        title="Slim Navy Cotton Oxford Shirt",
        category="tops",
        subcategory="oxford shirt",
        brand="Atelier",
        price=price,
        currency=currency,
        attributes={
            "color": color,
            "material": material,
            "fit": fit,
            "silhouette": silhouette,
            "style_tags": ["minimalist"],
            "occasions": ["office"],
            "seasons": ["all-season"],
        },
        created_at=datetime(2026, 9, 21, tzinfo=timezone.utc),
    )


def test_pure_domain_ast_boundary():
    """Verify fashion_evaluation.py is pure Python (BA-3)."""
    forbidden = {
        "fastapi",
        "sqlalchemy",
        "httpx",
        "requests",
        "os",
        "pathlib",
        "app.application",
        "app.infrastructure",
    }
    base = Path(__file__).resolve().parents[1] / "app" / "domain" / "services"
    tree = ast.parse((base / "fashion_evaluation.py").read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                assert alias.name.split(".")[0] not in forbidden
        elif isinstance(node, ast.ImportFrom) and node.module:
            assert not any(
                node.module == f or node.module.startswith(f"{f}.") for f in forbidden
            )


def test_actual_fashion_evaluation_all_seven_categories():
    """Verify non-scored 6-dimension contract across all 7 fashion categories."""
    ctx = ContextBuilder.build(
        owner=OwnerScope(is_authenticated=True, owner_id="u-d3-1"),
        preferences={
            "preferredColors": ["blue"],
            "preferredMaterials": ["cotton"],
            "preferredAesthetics": ["minimalist"],
            "preferredFits": ["slim"],
            "preferredOccasions": ["smart-casual"],
        },
        request_context=RequestContext(occasion="smart-casual"),
    )
    candidates = [
        FashionCandidateInput(
            candidate_id="c-color",
            fashion_category="color_palette",
            canonical_id="navy",
            color="navy",
        ),
        FashionCandidateInput(
            candidate_id="c-garment",
            fashion_category="garment",
            canonical_id="oxford-shirt",
            fit="slim",
            material="cotton",
        ),
        FashionCandidateInput(
            candidate_id="c-footwear",
            fashion_category="footwear",
            canonical_id="chelsea-boots",
        ),
        FashionCandidateInput(
            candidate_id="c-accessory",
            fashion_category="accessory",
            canonical_id="leather-belt",
        ),
        FashionCandidateInput(
            candidate_id="c-material",
            fashion_category="material",
            canonical_id="cotton",
            material="cotton",
        ),
        FashionCandidateInput(
            candidate_id="c-outfit",
            fashion_category="outfit",
            top_fit="fitted",
            bottom_silhouette="wide",
            knowledge_rule_ids=("rule-fitted-wide-balanced",),
        ),
        FashionCandidateInput(
            candidate_id="c-aesthetic",
            fashion_category="aesthetic",
            canonical_id="minimalist",
            aesthetic="minimalist",
        ),
    ]
    assert len(candidates) == len(SUPPORTED_FASHION_CATEGORIES)

    result = evaluate_fashion_candidates_internal(ctx, candidates)
    assert len(result.evaluations) == 7
    for ev in result.evaluations:
        dim_map = ev.as_dimension_map()
        assert tuple(dim_map.keys()) == FASHION_EVALUATION_DIMENSIONS
        for dim in dim_map.values():
            assert dim.status in VALID_DIMENSION_STATUSES
        # No customer-eligible output while K9-K13 production gates are dormant
        assert ev.customer_eligible is False


def test_knowledge_to_evaluator_consumption_influences_outcome():
    """Verify actual published FFO knowledge changes evaluation outcomes vs no-knowledge."""
    ctx = ContextBuilder.build(
        owner=OwnerScope(is_authenticated=True, owner_id="u-d3-k"),
        preferences={
            "explicit_style_preferences": {"preferredColors": ["blue"]},
            "practical_restrictions": "no_leather",
        },
        request_context=RequestContext(occasion="smart-casual"),
    )
    outfit_cand = FashionCandidateInput(
        candidate_id="outfit-1",
        fashion_category="outfit",
        top_fit="fitted",
        bottom_silhouette="wide",
        knowledge_rule_ids=("rule-fitted-wide-balanced",),
    )
    navy_cand = FashionCandidateInput(
        candidate_id="color-navy",
        fashion_category="color_palette",
        canonical_id="navy",
        color="navy",
    )
    boots_cand = FashionCandidateInput(
        candidate_id="boots-1",
        fashion_category="footwear",
        canonical_id="chelsea-boots",
    )

    # 1. With actual FFO knowledge resolved
    with_ffo = evaluate_fashion_candidates_internal(
        ctx, [outfit_cand, navy_cand, boots_cand]
    )
    ev_outfit, ev_navy, ev_boots = with_ffo.evaluations

    assert ev_outfit.aesthetic_compatibility.status == SUPPORTED_COMPATIBLE
    assert ev_outfit.aesthetic_compatibility.rule_id == "rule-fitted-wide-balanced"
    assert "rule-fitted-wide-balanced" in ev_outfit.trace.rules_or_concepts_consumed

    # term-navy semantic_family="blue" bridges candidate color="navy" -> preferredColors=["blue"]
    assert ev_navy.personal_preference_alignment.status == SUPPORTED_COMPATIBLE
    assert ev_navy.personal_preference_alignment.rule_id == "term-navy"
    assert "term-navy.semantic_family" in ev_navy.personal_preference_alignment.consumed_knowledge_fields

    # term-chelsea-boots material="leather" + formality="smart-casual"
    assert ev_boots.practical_suitability.status == SUPPORTED_INCOMPATIBLE
    assert ev_boots.practical_suitability.rule_id == "term-chelsea-boots"
    assert "violates_practical_restriction_no_leather" in ev_boots.practical_suitability.reasons

    # 2. Counterfactual without knowledge: outcomes stay UNKNOWN
    empty_combined = CombinedDecisionInput(
        context_result=ctx,
        knowledge_result=KnowledgeResolutionResult(
            decision_task="no_knowledge",
            domain="fashion_multi_domain",
            usage_purpose="decision_evaluation",
            ffo_version="0.1",
            catalog_knowledge_version="1",
            snapshot_digest="",
            items=(),
            trace=(),
        ),
        decision_task="no_knowledge",
    )
    without_ffo = evaluate_fashion_candidates(
        empty_combined, [outfit_cand, navy_cand, boots_cand]
    )
    no_outfit, no_navy, no_boots = without_ffo.evaluations
    assert no_outfit.aesthetic_compatibility.status == UNKNOWN
    assert no_navy.personal_preference_alignment.status == UNKNOWN
    assert no_boots.practical_suitability.status == UNKNOWN


def test_candidate_identity_and_owner_isolation():
    """Verify ffo_bridge product mapping and wardrobe owner isolation."""
    owner = OwnerScope(is_authenticated=True, owner_id=str(UUID("aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa")))
    product = _sample_product()
    prod_cand = build_fashion_candidate_from_product(product, fashion_category="garment")
    assert prod_cand.source_kind == "catalog_product"
    assert prod_cand.operational_id == str(product.id)
    assert prod_cand.ffo_bridge_result is not None
    assert "navy" in prod_cand.ffo_bridge_result.exact_canonical_ids
    assert "cotton" in prod_cand.ffo_bridge_result.exact_canonical_ids

    now = datetime(2026, 9, 21, tzinfo=timezone.utc)
    own_item = WardrobeItemRecord(
        id=uuid4(),
        user_id=UUID("aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa"),
        name="Own Trench",
        category="outerwear",
        color="beige",
        material="cotton",
        is_favorite=False,
        image_ref=None,
        created_at=now,
        updated_at=now,
    )
    wardrobe_cand = build_fashion_candidate_from_wardrobe_item(
        own_item, owner=owner, fashion_category="garment"
    )
    assert wardrobe_cand.source_kind == "wardrobe_item"

    other_item = WardrobeItemRecord(
        id=uuid4(),
        user_id=UUID("bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb"),
        name="Other Trench",
        category="outerwear",
        color="black",
        material="wool",
        is_favorite=False,
        image_ref=None,
        created_at=now,
        updated_at=now,
    )
    with pytest.raises(OwnerIsolationError):
        build_fashion_candidate_from_wardrobe_item(
            other_item, owner=owner, fashion_category="garment"
        )


def test_personal_context_and_d2_appearance_integration():
    """Verify D2.5/D2.6 appearance connection, budget currency conflict, and owner isolation."""
    owner_ctx = ContextBuilder.build(
        owner=OwnerScope(is_authenticated=True, owner_id="u-d2-link"),
        style_profile={
            "skin_tone": "w02",
            "skin_undertone": "warm",
            "body_shape": "rectangle",
            "chest_circumference_cm": 96.0,
        },
        request_context=RequestContext(
            request_budget_cap=1000.0,
            request_budget_currency="USD",
        ),
    )
    prod = _sample_product(price=1200.0, currency="INR")
    garment_cand = build_fashion_candidate_from_product(prod, fashion_category="garment")
    color_cand = FashionCandidateInput(
        candidate_id="c-color-link",
        fashion_category="color_palette",
        canonical_id="navy",
        color="navy",
    )

    result = evaluate_fashion_candidates_internal(
        owner_ctx,
        [garment_cand, color_cand],
        include_d2_appearance=True,
    )
    ev_garment, ev_color = result.evaluations

    # Budget currency mismatch (USD vs INR) -> CONFLICTING_INFORMATION
    assert ev_garment.practical_suitability.status == CONFLICTING_INFORMATION
    assert "budget_currency_mismatch" in ev_garment.practical_suitability.reasons

    # D2.5 & D2.6 boundaries connected
    assert "d2_6_body_evaluation.silhouette_relationship" in ev_garment.trace.d2_connections_used
    assert "d2_6_body_evaluation.physical_garment_fit_feasibility" in ev_garment.trace.d2_connections_used
    assert "d2_5_skin_evaluation.skin_color_relationship" in ev_color.trace.d2_connections_used
    assert ev_color.aesthetic_compatibility.status == INELIGIBLE_KNOWLEDGE

    # Cross-owner D2 attachment rejected
    other_ctx = ContextBuilder.build(
        owner=OwnerScope(is_authenticated=True, owner_id="u-other"),
    )
    with pytest.raises(OwnerIsolationError):
        evaluate_fashion_candidates_internal(
            other_ctx,
            [color_cand],
            skin_evaluation=result.personal_input.skin_evaluation,
        )


def test_compatibility_versus_physical_feasibility_and_missing_info():
    """Verify aesthetic compatibility stays strictly separate from physical feasibility."""
    sparse_ctx = ContextBuilder.build(
        owner=OwnerScope(is_authenticated=False, session_id="guest-1"),
    )
    outfit_cand = FashionCandidateInput(
        candidate_id="outfit-compat-only",
        fashion_category="outfit",
        top_fit="fitted",
        bottom_silhouette="wide",
        knowledge_rule_ids=("rule-fitted-wide-balanced",),
    )
    accessory_cand = FashionCandidateInput(
        candidate_id="acc-belt",
        fashion_category="accessory",
        canonical_id="leather-belt",
    )
    result = evaluate_fashion_candidates_internal(
        sparse_ctx, [outfit_cand, accessory_cand]
    )
    ev_outfit, ev_acc = result.evaluations

    # Outfit is aesthetically compatible via rule-fitted-wide-balanced,
    # yet physical_feasibility remains UNKNOWN (missing measurements/sizing) — never conflated!
    assert ev_outfit.aesthetic_compatibility.status == SUPPORTED_COMPATIBLE
    assert ev_outfit.physical_feasibility.status == UNKNOWN
    assert ev_outfit.evidence_and_uncertainty.status == INFORMATION_AVAILABLE
    assert len(ev_outfit.evidence_and_uncertainty.missing_personal_fields) > 0

    # Accessory physical construction is explicitly UNSUPPORTED_KNOWLEDGE (M4-8)
    assert ev_acc.physical_feasibility.status == UNSUPPORTED_KNOWLEDGE


def test_knowledge_eligibility_draft_fail_closed():
    """Verify draft FFO rules fail closed as INELIGIBLE_KNOWLEDGE."""
    ctx = ContextBuilder.build(
        owner=OwnerScope(is_authenticated=True, owner_id="u-elig"),
    )
    draft_rule_cand = FashionCandidateInput(
        candidate_id="draft-color-rule",
        fashion_category="color_palette",
        canonical_id="navy",
        knowledge_rule_ids=("rule-color-palette-vocabulary",),
    )
    result = evaluate_fashion_candidates_internal(ctx, [draft_rule_cand])
    ev = result.evaluations[0]
    assert ev.internal_eligible is False
    assert ev.customer_eligible is False
    assert ev.knowledge_eligibility.status == INELIGIBLE_KNOWLEDGE
    assert ev.aesthetic_compatibility.status == INELIGIBLE_KNOWLEDGE


def test_synthetic_and_test_only_isolation():
    """Verify synthetic fixtures and test_only receipts never become customer_eligible."""
    ctx = ContextBuilder.build(
        owner=OwnerScope(is_authenticated=True, owner_id="u-iso"),
        style_profile={"chest_circumference_cm": 98.0},
    )
    garment_cand = FashionCandidateInput(
        candidate_id="syn-jacket",
        fashion_category="garment",
        aesthetic="minimalist",
        is_synthetic=True,
    )
    syn_spec = SyntheticFashionConstraintSpec(
        fixture_id="syn-spec-1",
        candidate_id="syn-jacket",
        fashion_category="garment",
        min_chest_cm=92.0,
        max_chest_cm=102.0,
        compatible_aesthetics=("minimalist",),
    )
    syn_res = evaluate_fashion_candidates_internal(
        ctx,
        [garment_cand],
        include_d2_appearance=True,
        synthetic_specs=[syn_spec],
    )
    ev_syn = syn_res.evaluations[0]
    assert ev_syn.classification == "synthetic"
    assert ev_syn.is_synthetic is True
    assert ev_syn.customer_eligible is False
    assert ev_syn.physical_feasibility.status == SUPPORTED_FEASIBLE
    assert ev_syn.physical_feasibility.is_synthetic is True
    assert ev_syn.aesthetic_compatibility.status == SUPPORTED_COMPATIBLE

    # Test-only receipt bundle isolation
    test_bundle = ReceiptBundleResult(
        bundle_status="verified",
        is_trusted=True,
        test_only=True,
        approvals={"term-navy": object()},  # type: ignore[dict-item]
        diagnostics=(),
        bundle_digest="test-digest",
    )
    navy_cand = FashionCandidateInput(
        candidate_id="test-navy",
        fashion_category="color_palette",
        canonical_id="navy",
        color="navy",
    )
    test_res = evaluate_fashion_candidates_internal(
        ctx,
        [navy_cand],
        receipt_bundles_by_domain={"color": test_bundle},
        allow_test_only=True,
    )
    ev_test = test_res.evaluations[0]
    assert ev_test.classification == "isolated_test_only"
    assert ev_test.customer_eligible is False
    assert ev_test.knowledge_eligibility.status == POLICY_BLOCKED
    assert ev_test.aesthetic_compatibility.status == POLICY_BLOCKED


def test_existing_consumer_parity_and_dormant_gates():
    """Verify all 7 K8-K14 production gates remain dormant."""
    statuses = inspect_guidance_gate_dormancy()
    assert len(statuses) == 7
    assert all(not s.active and s.reason == "dormant_fail_closed" for s in statuses)


def test_corpus_integrity():
    """Verify authoritative FFO corpus remains completely unmodified."""
    docs = corpus.load_documents()
    assert len(docs) == 489
    published = [d for d in docs if corpus.is_published(d)]
    assert len(published) == 66
    assert (
        corpus.content_digest(published)
        == "88bbc3eaf39acd884c823d75912418d4fed3846ae1b9eb6054661c2bee3e8083"
    )
    assert (
        corpus.content_digest(docs)
        == "6836d8e7ac7ea78615930631030bc3f533e770b1a2afcc81993f45ec21fc9b98"
    )
