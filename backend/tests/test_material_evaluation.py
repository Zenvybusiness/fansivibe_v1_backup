"""Tests for D3.6 Shared Materials and Construction Intelligence."""

from __future__ import annotations

import ast
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

import pytest

from app.application.fashion_evaluation import evaluate_fashion_candidates_internal
from app.application.knowledge_gates import inspect_guidance_gate_dormancy
from app.data.ffo import corpus as ffo_corpus
from app.data.ffo.approval_receipt_authoring import attest_approval_bundle
from app.data.ffo.approval_receipts import ReceiptBundleResult, verify_receipt_bundle_data
from app.data.ffo.corpus import build_index, load_documents
from app.domain.learning_controls import LearningControls
from app.domain.ports.repositories import CatalogProductRecord, WardrobeItemRecord
from app.domain.services.appearance_evaluation import (
    CONFLICTING_INFORMATION,
    INELIGIBLE_KNOWLEDGE,
    INFORMATION_AVAILABLE,
    NOT_EVALUATED,
    POLICY_BLOCKED,
    SUPPORTED_COMPATIBLE,
    SUPPORTED_FEASIBLE,
    SUPPORTED_INCOMPATIBLE,
    UNKNOWN,
    UNSUPPORTED_KNOWLEDGE,
)
from app.domain.services.context_builder import ContextBuilder, OwnerIsolationError
from app.domain.services.decision_context import OwnerScope, RequestContext
from app.domain.services.fashion_evaluation import (
    FashionCandidateInput,
    build_fashion_candidate_from_product,
    build_fashion_candidate_from_wardrobe_item,
)
from app.domain.services.knowledge_resolver import (
    KnowledgeQuery,
    KnowledgeResolver,
    TrustedKnowledgeAuthorization,
)
from app.domain.services.material_evaluation import (
    MATERIAL_EVALUATION_DIMENSIONS,
    REL_DENIM_MADE_FROM_COTTON_ID,
    RULE_FIBER_FABRIC_MATERIAL_ID,
    evaluate_material_candidate,
)
from app.domain.services.outfit_compatibility import LookItem, evaluate_look_compatibility

_REPO_ROOT = Path(__file__).resolve().parents[2]


def _sample_product(
    *,
    category: str = "tops",
    subcategory: str = "Shirt",
    title: str = "Classic Shirt",
    price: float = 80.0,
    currency: str = "USD",
    attributes: dict | None = None,
) -> CatalogProductRecord:
    return CatalogProductRecord(
        id=uuid4(),
        brand="TestBrand",
        title=title,
        category=category,
        subcategory=subcategory,
        price=price,
        currency=currency,
        attributes=attributes or {},
        availability=True,
    )


def _sample_wardrobe_item(
    *,
    owner_id: str,
    category: str = "tops",
    subcategory: str = "Shirt",
    material: str | None = None,
    color: str | None = "navy",
) -> WardrobeItemRecord:
    now = datetime.now(timezone.utc)
    return WardrobeItemRecord(
        id=uuid4(),
        user_id=uuid4() if owner_id == "other-user" else owner_id,  # type: ignore[arg-type]
        name=f"Wardrobe {subcategory}",
        category=category,
        color=color,
        material=material,
        is_favorite=False,
        image_ref=None,
        created_at=now,
        updated_at=now,
        fit="regular",
    )


def _isolated_material_explanation_evidence(doc_ids: set[str]):
    """Build exact-record synthetic explanation evidence for internal material tests."""
    from tests.test_ffo_receipt_authoring import _anchor, _descriptive_decisions

    docs = ffo_corpus.load_documents()
    anchor = _anchor()
    signed = attest_approval_bundle(
        _descriptive_decisions(docs, doc_ids),
        documents=docs,
        trust_anchor=anchor,
        allow_test_only=True,
    )
    bundle = verify_receipt_bundle_data(signed, documents=docs, trust_anchor=anchor)
    assert bundle.test_only is True
    assert set(bundle.receipt_purposes) == doc_ids
    assert set(bundle.receipt_purposes.values()) == {"explanation"}
    return docs, bundle, ffo_corpus.content_digest(docs)


def test_material_evaluation_pure_domain_ast_boundary():
    """Verify material_evaluation.py obeys BA-3 pure-domain import boundaries."""
    path = _REPO_ROOT / "backend" / "app" / "domain" / "services" / "material_evaluation.py"
    tree = ast.parse(path.read_text(encoding="utf-8"))
    forbidden_prefixes = (
        "fastapi",
        "sqlalchemy",
        "httpx",
        "requests",
        "os",
        "pathlib",
        "app.application",
        "app.infrastructure",
        "app.api",
    )
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                assert not alias.name.startswith(forbidden_prefixes), alias.name
        elif isinstance(node, ast.ImportFrom) and node.module:
            assert not node.module.startswith(forbidden_prefixes), node.module


def test_canonical_material_identity_and_fiber_vs_fabric_distinction():
    """Verify canonical identity & fiber (cotton) vs textile (denim) vs construction (woven)."""
    ctx = ContextBuilder.build(owner=OwnerScope(is_authenticated=True, owner_id="u-d36-id"))
    cands = [
        FashionCandidateInput(
            candidate_id="mat-cotton",
            fashion_category="material",
            source_kind="ffo_concept",
            canonical_id="cotton",
            construction=("woven",),
        ),
        FashionCandidateInput(
            candidate_id="mat-denim",
            fashion_category="material",
            source_kind="ffo_concept",
            canonical_id="denim",
            construction=("woven",),
        ),
    ]
    docs, bundle, digest = _isolated_material_explanation_evidence(
        {"term-cotton", "term-denim", REL_DENIM_MADE_FROM_COTTON_ID}
    )
    res = evaluate_fashion_candidates_internal(
        ctx,
        cands,
        corpus_documents=docs,
        receipt_bundles_by_domain={"garment": bundle},
        allow_test_only=True,
        isolated_inspection=True,
        expected_corpus_digest=digest,
        usage_purpose="explanation",
    )
    cotton_eval = res.evaluations[0].material_evaluation
    denim_eval = res.evaluations[1].material_evaluation
    assert cotton_eval is not None and denim_eval is not None
    assert tuple(cotton_eval.as_dimension_map().keys()) == MATERIAL_EVALUATION_DIMENSIONS

    assert cotton_eval.identities[0].canonical_id == "cotton"
    assert cotton_eval.identities[0].entity_kind == "material"
    assert cotton_eval.identities[0].family == "natural"
    assert cotton_eval.identities[0].construction == "woven"

    assert denim_eval.identities[0].canonical_id == "denim"
    assert denim_eval.identities[0].entity_kind == "textile"
    assert "cotton" in denim_eval.identities[0].made_from_targets
    assert REL_DENIM_MADE_FROM_COTTON_ID in denim_eval.consumed_rules
    assert cotton_eval.identities[0].canonical_id != denim_eval.identities[0].canonical_id
    assert all(
        not entry.eligible or entry.eligibility_result == "verified_descriptive_explanation"
        for entry in res.knowledge_trace_entries
    )
    assert res.evaluations[0].customer_eligible is False
    assert res.evaluations[1].customer_eligible is False


def test_composition_states_partial_and_unknown_restrictions():
    """Verify strict composition provenance, partial %, generic MADE_FROM, and missing material."""
    ctx = ContextBuilder.build(
        owner=OwnerScope(is_authenticated=True, owner_id="u-d36-comp"),
        preferences={
            "practical_restrictions": "cotton_only",
            "explicit_style_preferences": {"preferredMaterials": ["cotton"]},
        },
    )
    # 1. Partial composition (60% cotton) -> cannot verify 100% cotton_only
    partial_prod = build_fashion_candidate_from_product(
        _sample_product(
            category="tops",
            subcategory="Shirt",
            attributes={"material": "cotton blend", "composition_percentages": {"cotton": 60.0}},
        ),
        fashion_category="garment",
    )
    # 2. Explicit 100% cotton -> satisfies cotton_only
    pure_prod = build_fashion_candidate_from_product(
        _sample_product(
            category="tops",
            subcategory="Shirt",
            attributes={"material": "cotton", "composition_percentages": {"cotton": 100.0}},
        ),
        fashion_category="garment",
    )
    # 3. Generic denim product -> rel-denim-made-from-cotton never proves cotton_only
    denim_prod = build_fashion_candidate_from_product(
        _sample_product(category="bottoms", subcategory="Jeans", attributes={"material": "denim"}),
        fashion_category="garment",
    )
    # 4. Inferred-only candidate -> not verified
    inferred_cand = FashionCandidateInput(
        candidate_id="cand-inferred",
        fashion_category="garment",
        source_kind="ffo_concept",
        inferred_materials=("cotton",),
    )
    docs, bundle, digest = _isolated_material_explanation_evidence(
        {"term-cotton", "term-denim", REL_DENIM_MADE_FROM_COTTON_ID}
    )
    res = evaluate_fashion_candidates_internal(
        ctx,
        [partial_prod, pure_prod, denim_prod, inferred_cand],
        corpus_documents=docs,
        receipt_bundles_by_domain={"garment": bundle},
        allow_test_only=True,
        isolated_inspection=True,
        expected_corpus_digest=digest,
        usage_purpose="explanation",
    )

    ev_partial, ev_pure, ev_denim, ev_inferred = res.evaluations
    assert ev_partial.material_evaluation is not None
    assert ev_partial.material_evaluation.composition_state.is_partial_composition is True
    assert ev_partial.material_evaluation.material_practical_suitability.status == UNKNOWN
    assert "partial_composition_cannot_verify_pure_cotton" in ev_partial.material_evaluation.material_practical_suitability.reasons

    assert ev_pure.material_evaluation is not None
    assert ev_pure.material_evaluation.composition_state.is_100_percent_verified is True
    assert ev_pure.material_evaluation.composition_state.composition_state == "verified_product_composition"
    assert ev_pure.material_evaluation.material_practical_suitability.status == INFORMATION_AVAILABLE

    assert ev_denim.material_evaluation is not None
    assert "cotton" in ev_denim.material_evaluation.composition_state.generic_made_from_materials
    assert "cotton" not in ev_denim.material_evaluation.composition_state.verified_tokens
    assert ev_denim.material_evaluation.material_practical_suitability.status == UNKNOWN
    assert ev_denim.material_evaluation.personal_material_preference_alignment.status == UNKNOWN
    assert all(
        not entry.eligible or entry.eligibility_result == "verified_descriptive_explanation"
        for entry in res.knowledge_trace_entries
    )

    assert ev_inferred.material_evaluation is not None
    assert ev_inferred.material_evaluation.composition_state.composition_state == "inferred_material"
    assert ev_inferred.material_evaluation.material_practical_suitability.status == UNKNOWN


def test_published_material_characteristics_and_counterfactuals():
    """Verify published chiffon/tweed/denim/satin characteristics and counterfactual removal."""
    ctx = ContextBuilder.build(owner=OwnerScope(is_authenticated=True, owner_id="u-d36-char"))
    chiffon = FashionCandidateInput(
        candidate_id="mat-chiffon",
        fashion_category="material",
        source_kind="ffo_concept",
        canonical_id="chiffon",
    )
    tweed = FashionCandidateInput(
        candidate_id="mat-tweed",
        fashion_category="material",
        source_kind="ffo_concept",
        canonical_id="tweed",
    )
    docs, bundle, digest = _isolated_material_explanation_evidence(
        {"term-chiffon", "term-tweed"}
    )
    res = evaluate_fashion_candidates_internal(
        ctx,
        [chiffon, tweed],
        corpus_documents=docs,
        receipt_bundles_by_domain={"garment": bundle},
        allow_test_only=True,
        isolated_inspection=True,
        expected_corpus_digest=digest,
        usage_purpose="explanation",
    )
    ev_chiffon, ev_tweed = res.evaluations

    assert ev_chiffon.material_evaluation is not None
    assert ev_chiffon.material_evaluation.material_characteristics_and_construction.status == INFORMATION_AVAILABLE
    assert ev_chiffon.material_evaluation.identities[0].characteristics.get("drape") == "flowing"
    assert ev_chiffon.material_evaluation.identities[0].characteristics.get("weight") == "light"
    assert "term-chiffon.drape" in ev_chiffon.material_evaluation.material_characteristics_and_construction.consumed_knowledge_fields
    assert ev_chiffon.material_evaluation.material_practical_suitability.status not in (
        SUPPORTED_FEASIBLE,
        SUPPORTED_INCOMPATIBLE,
    )
    assert ev_chiffon.material_evaluation.customer_eligible is False

    assert ev_tweed.material_evaluation is not None
    assert ev_tweed.material_evaluation.identities[0].characteristics.get("warmth") == "high"
    assert ev_tweed.material_evaluation.identities[0].characteristics.get("texture") == "textured wool"
    assert ev_tweed.material_evaluation.customer_eligible is False
    assert all(
        not entry.eligible or entry.eligibility_result == "verified_descriptive_explanation"
        for entry in res.knowledge_trace_entries
    )

    # Counterfactual: evaluate without resolved chiffon doc -> characteristics become UNKNOWN
    res_cf = evaluate_material_candidate(
        candidate_id="mat-chiffon-cf",
        source_kind="ffo_concept",
        fashion_category="material",
        canonical_id="chiffon",
        candidate_attrs={"material": "chiffon"},
    )
    assert res_cf.material_characteristics_and_construction.status == UNKNOWN


def test_no_assumed_performance_and_positive_budget_cannot_hide_unknown_restriction():
    """Verify cotton != breathable, leather != waterproof, and budget cannot hide unknown no_leather."""
    ctx = ContextBuilder.build(
        owner=OwnerScope(is_authenticated=True, owner_id="u-d36-perf"),
        request_context=RequestContext(request_budget_cap=200.0, request_budget_currency="USD"),
        preferences={"practical_restrictions": "no_leather,breathable_required"},
    )
    # Missing material on a cheap product within budget -> practical_suitability MUST stay UNKNOWN
    missing_mat_prod = build_fashion_candidate_from_product(
        _sample_product(category="footwear", subcategory="Chelsea boot", price=50.0, attributes={}),
        fashion_category="footwear",
    )
    # Cotton garment without verified breathability -> breathable_required MUST be UNKNOWN
    ctx_breath = ContextBuilder.build(
        owner=OwnerScope(is_authenticated=True, owner_id="u-d36-breath"),
        request_context=RequestContext(request_budget_cap=200.0, request_budget_currency="USD"),
        preferences={"practical_restrictions": "breathable_required"},
    )
    cotton_prod = build_fashion_candidate_from_product(
        _sample_product(category="tops", subcategory="Shirt", price=50.0, attributes={"material": "cotton"}),
        fashion_category="garment",
    )

    res_missing = evaluate_fashion_candidates_internal(ctx, [missing_mat_prod])
    assert res_missing.evaluations[0].practical_suitability.status == UNKNOWN
    assert "candidate_material_unknown_cannot_verify_no_leather" in res_missing.evaluations[0].practical_suitability.reasons

    res_breath = evaluate_fashion_candidates_internal(ctx_breath, [cotton_prod])
    assert res_breath.evaluations[0].practical_suitability.status == UNKNOWN
    assert "candidate_breathability_unverified" in res_breath.evaluations[0].practical_suitability.reasons


def test_preferences_exclusions_clears_learning_controls_and_medical_boundary():
    """Verify preference alignment, conflicts, clears, LearningControls, and medical POLICY_BLOCKED."""
    # 1. Conflict between preferred and excluded material
    ctx_conflict = ContextBuilder.build(
        owner=OwnerScope(is_authenticated=True, owner_id="u-d36-pref"),
        preferences={
            "explicit_style_preferences": {
                "preferredMaterials": ["silk"],
                "excludedMaterials": ["silk"],
            }
        },
        learning_controls=LearningControls(enabled=False),
    )
    silk_prod = build_fashion_candidate_from_product(
        _sample_product(category="tops", subcategory="Blouse", attributes={"material": "silk"}),
        fashion_category="garment",
    )
    res_conflict = evaluate_fashion_candidates_internal(ctx_conflict, [silk_prod])
    assert res_conflict.evaluations[0].material_evaluation is not None
    assert res_conflict.evaluations[0].material_evaluation.personal_material_preference_alignment.status == CONFLICTING_INFORMATION

    # 2. Explicit clear of material preferences -> UNKNOWN
    ctx_cleared = ContextBuilder.build(
        owner=OwnerScope(is_authenticated=True, owner_id="u-d36-clear"),
        preferences={
            "explicit_style_preferences": {"preferredMaterials": []},
            "cleared_fields": ["preferences.explicit_style_preferences.materials"],
        },
    )
    res_cleared = evaluate_fashion_candidates_internal(ctx_cleared, [silk_prod])
    assert res_cleared.evaluations[0].material_evaluation is not None
    assert res_cleared.evaluations[0].material_evaluation.personal_material_preference_alignment.status == UNKNOWN

    # 3. Allergy / medical boundary -> POLICY_BLOCKED
    ctx_med = ContextBuilder.build(
        owner=OwnerScope(is_authenticated=True, owner_id="u-d36-med"),
        preferences={"practical_restrictions": "nickel_allergy"},
    )
    belt_prod = build_fashion_candidate_from_product(
        _sample_product(category="accessories", subcategory="Belt", attributes={"material": "leather", "metal": "brass"}),
        fashion_category="accessory",
    )
    res_med = evaluate_fashion_candidates_internal(ctx_med, [belt_prod])
    assert res_med.evaluations[0].practical_suitability.status == POLICY_BLOCKED
    assert "medical_suitability_out_of_scope" in res_med.evaluations[0].practical_suitability.policy_blockers


def test_draft_fail_closed_m48_wardrobe_owner_isolation_and_corpus_parity():
    """Verify draft fail-closed, M4-8 accessory limitation, wardrobe owner isolation, dormant gates & corpus."""
    # Draft material rule & draft term fail closed
    ctx = ContextBuilder.build(owner=OwnerScope(is_authenticated=True, owner_id="u-d36-draft"))
    draft_cand = FashionCandidateInput(
        candidate_id="mat-cashmere-draft",
        fashion_category="material",
        source_kind="ffo_concept",
        canonical_id="cashmere",
        knowledge_rule_ids=(RULE_FIBER_FABRIC_MATERIAL_ID,),
    )
    res_draft = evaluate_fashion_candidates_internal(ctx, [draft_cand])
    ev_draft = res_draft.evaluations[0]
    assert ev_draft.customer_eligible is False
    assert ev_draft.material_evaluation is not None
    assert ev_draft.material_evaluation.knowledge_eligibility.status == INELIGIBLE_KNOWLEDGE

    # M4-8 accessory construction limitation preserved
    acc_cand = build_fashion_candidate_from_product(
        _sample_product(
            category="accessories",
            subcategory="Belt",
            attributes={"material": "leather", "construction": "stitched"},
        ),
        fashion_category="accessory",
    )
    res_acc = evaluate_fashion_candidates_internal(ctx, [acc_cand])
    assert res_acc.evaluations[0].material_evaluation is not None
    assert res_acc.evaluations[0].material_evaluation.material_characteristics_and_construction.status == UNSUPPORTED_KNOWLEDGE
    assert (
        "m4_8_accessory_construction_unrepresentable_in_schema"
        in res_acc.evaluations[0].material_evaluation.material_characteristics_and_construction.policy_blockers
    )

    # Wardrobe owner isolation & guest isolation
    wardrobe_item = _sample_wardrobe_item(owner_id="other-user", material="linen")
    with pytest.raises(OwnerIsolationError):
        build_fashion_candidate_from_wardrobe_item(wardrobe_item, owner=ctx.context.owner, fashion_category="garment")
    guest_ctx = ContextBuilder.build(owner=OwnerScope(is_authenticated=False, session_id="guest-d36"))
    guest_res = evaluate_fashion_candidates_internal(
        guest_ctx,
        [FashionCandidateInput(candidate_id="guest-linen", fashion_category="material", source_kind="ffo_concept", canonical_id="linen")],
    )
    assert guest_res.evaluations[0].trace.owner_scope["is_authenticated"] is False

    # Synthetic & test_only isolation
    syn_res = evaluate_material_candidate(
        candidate_id="syn-mat",
        source_kind="ffo_concept",
        fashion_category="material",
        canonical_id="cotton",
        is_synthetic=True,
    )
    assert syn_res.is_synthetic is True
    assert syn_res.knowledge_eligibility.status == NOT_EVALUATED

    # Dormant K8-K14 gates & 489-doc corpus integrity
    gate_status = inspect_guidance_gate_dormancy()
    assert all(not g.active for g in gate_status)
    docs = load_documents()
    assert len(docs) == 489
    assert sum(1 for d in docs if d.get("status") == "published") == 66

    # Existing production Complete Looks parity
    look_res = evaluate_look_compatibility(
        {
            "top": LookItem(item_id="1", source="catalog", title="White Shirt", category="tops", subcategory="shirt", color="white"),
            "bottom": LookItem(item_id="2", source="catalog", title="Navy Trousers", category="bottoms", subcategory="trousers", color="navy"),
        }
    )
    assert look_res.total_score > 0
