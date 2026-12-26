"""Focused executable tests for D3.5 — Accessory Intelligence."""

from __future__ import annotations

import ast
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

import pytest

from app.application.body_evaluation import evaluate_body_appearance_internal
from app.application.face_evaluation import evaluate_face_relationships_internal
from app.application.fashion_evaluation import evaluate_fashion_candidates_internal
from app.application.knowledge_gates import inspect_guidance_gate_dormancy
from app.data.ffo.approval_receipts import ReceiptBundleResult
from app.data.ffo.corpus import build_index, load_documents
from app.domain.learning_controls import LearningControls
from app.domain.ports.repositories import CatalogProductRecord, WardrobeItemRecord
from app.domain.services.accessory_evaluation import (
    ACCESSORY_EVALUATION_DIMENSIONS,
    M4_8_ACCESSORY_CONSTRUCTION_LIMITATION,
    REL_BELT_COMPLEMENTS_TROUSERS_ID,
    RULE_EYEWEAR_DISPENSING_FIT_ID,
    RULE_K11_ACCESSORIES_ID,
    TERM_CANVAS_TOTE_ID,
    TERM_GOLD_HOOPS_ID,
    TERM_LEATHER_BELT_ID,
    TERM_LEATHER_BRIEFCASE_ID,
    TERM_SILK_TIE_ID,
    TERM_WAYFARER_SUNGLASSES_ID,
    evaluate_accessory_candidate,
)
from app.domain.services.appearance_evaluation import (
    CONFLICTING_INFORMATION,
    INELIGIBLE_KNOWLEDGE,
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
    evaluate_fashion_candidates,
)
from app.domain.services.knowledge_resolver import (
    CombinedDecisionInput,
    EligibilityOutcome,
    IdentityResolutionRecord,
    KnowledgeResolutionResult,
    ResolvedKnowledgeItem,
)
from app.domain.services.outfit_compatibility import LookItem, evaluate_look_compatibility


def _sample_product(
    *,
    category: str = "accessory",
    subcategory: str = "Leather Belt",
    brand: str = "Atelier",
    price: float = 95.0,
    currency: str = "USD",
    attributes: dict | None = None,
) -> CatalogProductRecord:
    return CatalogProductRecord(
        id=uuid4(),
        brand=brand,
        title=f"{brand} {subcategory}",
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
    category: str = "accessory",
    color: str | None = "black",
    material: str | None = None,
) -> WardrobeItemRecord:
    now = datetime.now(timezone.utc)
    return WardrobeItemRecord(
        id=uuid4(),
        user_id=uuid4() if owner_id == "other" else owner_id,  # type: ignore[arg-type]
        name="Wardrobe Accessory",
        category=category,
        color=color,
        material=material,
        is_favorite=False,
        image_ref=None,
        created_at=now,
        updated_at=now,
        fit=None,
    )


def test_pure_domain_ast_boundary():
    """Verify accessory_evaluation.py obeys BA-3 pure-domain boundary."""
    path = Path(__file__).resolve().parents[1] / "app" / "domain" / "services" / "accessory_evaluation.py"
    tree = ast.parse(path.read_text(encoding="utf-8"))
    forbidden_prefixes = (
        "fastapi",
        "sqlalchemy",
        "httpx",
        "requests",
        "os",
        "sys",
        "pathlib",
        "app.application",
        "app.infrastructure",
    )
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                assert not alias.name.startswith(forbidden_prefixes), alias.name
        elif isinstance(node, ast.ImportFrom) and node.module:
            assert not node.module.startswith(forbidden_prefixes), node.module


def test_accessory_identity_categories_and_non_exact_mappings():
    """Cover accessory categories, exact/narrower/unknown mappings, and tote-bag semantics."""
    ctx = ContextBuilder.build(owner=OwnerScope(is_authenticated=True, owner_id="u-d35-id"))

    tote_product = _sample_product(
        category="bag",
        subcategory="Tote Bag",
        attributes={"color": "black"},
    )
    tote_cand = build_fashion_candidate_from_product(
        tote_product, fashion_category="accessory"
    )
    watch_cand = FashionCandidateInput(
        candidate_id="watch-1",
        fashion_category="accessory",
        source_kind="catalog_product",
        category="accessory",
        subcategory="wristwatch",
        accessory_family="watch",
    )
    scarf_cand = FashionCandidateInput(
        candidate_id="scarf-1",
        fashion_category="accessory",
        source_kind="catalog_product",
        category="accessory",
        subcategory="wool scarf",
        accessory_family="scarf",
        material="wool",
    )
    headwear_cand = FashionCandidateInput(
        candidate_id="hat-1",
        fashion_category="accessory",
        source_kind="catalog_product",
        category="accessory",
        subcategory="baseball cap",
        accessory_family="headwear",
    )
    belt_cand = FashionCandidateInput(
        candidate_id="belt-exact",
        fashion_category="accessory",
        canonical_id="leather-belt",
    )

    result = evaluate_fashion_candidates_internal(
        ctx, [tote_cand, watch_cand, scarf_cand, headwear_cand, belt_cand]
    )
    ev_tote, ev_watch, ev_scarf, ev_hat, ev_belt = result.evaluations

    # Narrower "Tote Bag" -> canvas-tote must NOT transfer canvas material
    assert ev_tote.accessory_evaluation is not None
    assert ev_tote.accessory_evaluation.identity_evaluation.resolution_kind == "narrower"
    assert ev_tote.accessory_evaluation.identity_evaluation.mapping_restricted is True
    assert ev_tote.accessory_evaluation.attribute_states["material"].verified_for_candidate is False
    assert ev_tote.accessory_evaluation.attribute_states["material"].source == "unknown"

    # Unresolved watch/scarf/headwear concepts stay unknown without inventing FFO identities
    assert ev_watch.accessory_evaluation is not None
    assert ev_watch.accessory_evaluation.identity_evaluation.accessory_family == "watch"
    assert ev_watch.accessory_evaluation.accessory_identity_resolution.status == UNKNOWN

    assert ev_scarf.accessory_evaluation is not None
    assert ev_scarf.accessory_evaluation.identity_evaluation.accessory_family == "scarf"
    assert ev_scarf.accessory_evaluation.attribute_states["material"].verified_for_candidate is True
    assert ev_scarf.accessory_evaluation.attribute_states["material"].normalized_value == "wool"

    assert ev_hat.accessory_evaluation is not None
    assert ev_hat.accessory_evaluation.identity_evaluation.accessory_family == "headwear"

    # Exact published belt identity
    assert ev_belt.accessory_evaluation is not None
    assert ev_belt.accessory_evaluation.identity_evaluation.resolution_kind == "exact"
    assert ev_belt.accessory_evaluation.identity_evaluation.doc_id == TERM_LEATHER_BELT_ID
    assert ev_belt.accessory_evaluation.accessory_identity_resolution.status == SUPPORTED_FEASIBLE


def test_candidate_precedence_generic_material_non_promotion_and_m4_8():
    """Verify generic FFO leather/gold never promote to product, conflicts surface, and M4-8 holds."""
    ctx = ContextBuilder.build(
        owner=OwnerScope(is_authenticated=True, owner_id="u-d35-mat"),
        preferences={"practical_restrictions": "no_leather"},
    )
    # Product mapped to leather-belt, but product itself has NO verified material
    belt_no_mat = _sample_product(
        category="accessory",
        subcategory="Leather Belt",
        attributes={"color": "brown"},
    )
    # Product mapped to leather-briefcase, but explicitly canvas -> conflict with FFO leather
    briefcase_canvas = _sample_product(
        category="bag",
        subcategory="Leather Briefcase",
        attributes={"material": "canvas"},
    )
    # Jewellery mapped to gold-hoops, but product metal/material missing
    hoops_no_metal = _sample_product(
        category="jewelry",
        subcategory="Gold Hoops",
        attributes={"color": "gold"},
    )
    c1 = build_fashion_candidate_from_product(belt_no_mat, fashion_category="accessory")
    c2 = build_fashion_candidate_from_product(briefcase_canvas, fashion_category="accessory")
    c3 = build_fashion_candidate_from_product(hoops_no_metal, fashion_category="accessory")

    res = evaluate_fashion_candidates_internal(ctx, [c1, c2, c3])
    ev1, ev2, ev3 = res.evaluations

    # Generic FFO leather does NOT prove product contains leather -> practical is UNKNOWN
    assert ev1.accessory_evaluation is not None
    assert ev1.accessory_evaluation.attribute_states["material"].verified_for_candidate is False
    assert ev1.accessory_evaluation.attribute_states["material"].generic_ffo_value == "leather"
    assert ev1.practical_suitability.status == UNKNOWN
    # M4-8 construction & physical feasibility remain UNSUPPORTED_KNOWLEDGE
    assert ev1.physical_feasibility.status == UNSUPPORTED_KNOWLEDGE
    assert M4_8_ACCESSORY_CONSTRUCTION_LIMITATION in ev1.physical_feasibility.policy_blockers

    # Explicit candidate canvas vs FFO leather -> CONFLICTING_INFORMATION
    assert ev2.accessory_evaluation is not None
    assert ev2.accessory_evaluation.attribute_states["material"].normalized_value == "canvas"
    assert ev2.accessory_evaluation.accessory_construction_and_attributes.status == CONFLICTING_INFORMATION

    # Generic FFO gold does NOT promote to verified precious metal composition
    assert ev3.accessory_evaluation is not None
    assert ev3.accessory_evaluation.attribute_states["metal"].verified_for_candidate is False
    assert ev3.accessory_evaluation.attribute_states["metal"].generic_ffo_value == "gold"


def test_published_accessory_knowledge_consumption_and_counterfactuals():
    """Verify actual published FFO accessory consumption and counterfactual change."""
    ctx_casual = ContextBuilder.build(
        owner=OwnerScope(is_authenticated=True, owner_id="u-d35-know"),
        request_context=RequestContext(occasion="casual"),
    )
    ctx_work = ContextBuilder.build(
        owner=OwnerScope(is_authenticated=True, owner_id="u-d35-know"),
        request_context=RequestContext(occasion="work"),
    )
    tie_cand = FashionCandidateInput(
        candidate_id="tie-ffo",
        fashion_category="accessory",
        canonical_id="silk-tie",
    )
    briefcase_cand = FashionCandidateInput(
        candidate_id="briefcase-ffo",
        fashion_category="accessory",
        canonical_id="leather-briefcase",
    )

    res_casual = evaluate_fashion_candidates_internal(ctx_casual, [tie_cand])
    ev_tie = res_casual.evaluations[0]
    assert ev_tie.internal_eligible is True
    assert ev_tie.customer_eligible is False  # K8-K14 gates dormant
    assert TERM_SILK_TIE_ID in ev_tie.trace.rules_or_concepts_consumed
    assert ev_tie.aesthetic_compatibility.status == SUPPORTED_INCOMPATIBLE

    res_work = evaluate_fashion_candidates_internal(ctx_work, [briefcase_cand])
    ev_brief = res_work.evaluations[0]
    assert TERM_LEATHER_BRIEFCASE_ID in ev_brief.trace.rules_or_concepts_consumed
    assert ev_brief.aesthetic_compatibility.status == SUPPORTED_COMPATIBLE

    # Counterfactual: remove published formality/use_case from knowledge -> becomes UNKNOWN
    empty_knowledge = KnowledgeResolutionResult(
        decision_task="counterfactual",
        domain="accessory",
        usage_purpose="decision_evaluation",
        ffo_version="0.1",
        catalog_knowledge_version="1",
        snapshot_digest="d",
        items=(),
        trace=(),
    )
    combined_empty = CombinedDecisionInput(
        context_result=ctx_casual,
        knowledge_result=empty_knowledge,
        decision_task="counterfactual",
    )
    cf_res = evaluate_fashion_candidates(combined_empty, [tie_cand])
    assert cf_res.evaluations[0].aesthetic_compatibility.status == UNKNOWN
    assert cf_res.evaluations[0].trace.rules_or_concepts_consumed == ()


def test_reviewed_and_draft_relationships_fail_closed_and_test_only_isolated():
    """Verify rel-belt-complements-trousers (reviewed) & rule-k11-accessories (draft) fail closed."""
    ctx = ContextBuilder.build(owner=OwnerScope(is_authenticated=True, owner_id="u-d35-rel"))
    belt_with_trousers = FashionCandidateInput(
        candidate_id="belt-trousers",
        fashion_category="accessory",
        canonical_id="leather-belt",
        bottom_concept="pleated-trousers",
        companion_accessory_ids=("watch-1",),
        knowledge_rule_ids=(REL_BELT_COMPLEMENTS_TROUSERS_ID, RULE_K11_ACCESSORIES_ID),
    )

    # Real mode: reviewed relationship & draft K11 rule must NOT be treated as compatible
    real_res = evaluate_fashion_candidates_internal(ctx, [belt_with_trousers])
    ev_real = real_res.evaluations[0]
    assert ev_real.internal_eligible is False
    assert ev_real.customer_eligible is False
    assert ev_real.aesthetic_compatibility.status == INELIGIBLE_KNOWLEDGE
    assert (
        "independent_accessory_compatibility_does_not_prove_combined_accessory_compatibility"
        in ev_real.accessory_evaluation.accessory_outfit_compatibility.evidence_notes
    )

    # Isolated test-only receipt on rel-belt-complements-trousers
    reviewed_rel_item = ResolvedKnowledgeItem(
        requested_concept=REL_BELT_COMPLEMENTS_TROUSERS_ID,
        identity=IdentityResolutionRecord(
            raw_query=REL_BELT_COMPLEMENTS_TROUSERS_ID,
            resolution_kind="exact",
            canonical_id=REL_BELT_COMPLEMENTS_TROUSERS_ID,
            entity_kind="relationship",
        ),
        resolution_status="resolved",
        domain="accessory",
        knowledge_source="ffo",
        doc_id=REL_BELT_COMPLEMENTS_TROUSERS_ID,
        doc_type="relationship",
        doc_version=1,
        lifecycle_status="reviewed",
        attributes={"subject": "leather-belt", "object": "pleated-trousers", "rel_type": "COMPLEMENTS"},
        rules=(),
        relationships=(),
        claims=(),
        evidence_available=True,
        usage_purpose="decision_evaluation",
        eligibility=EligibilityOutcome(
            requested_purpose="decision_evaluation",
            eligible=True,
            customer_eligible=False,
            rankable=False,
            explanation_eligible=False,
            internal_inspection_allowed=True,
            gate_active=False,
            receipt_verified=True,
            reason="test_only_isolated_trust",
            restrictions=("test_only_isolated_trust",),
        ),
    )
    k_res = KnowledgeResolutionResult(
        decision_task="d35_test_only_rel",
        domain="accessory",
        usage_purpose="decision_evaluation",
        ffo_version="0.1",
        catalog_knowledge_version="1",
        snapshot_digest="d",
        items=(reviewed_rel_item,),
        trace=(),
        test_only_authorization=True,
    )
    combined_test = CombinedDecisionInput(
        context_result=ctx,
        knowledge_result=k_res,
        decision_task="d35_test_only_rel",
    )
    test_res = evaluate_fashion_candidates(combined_test, [belt_with_trousers])
    ev_test = test_res.evaluations[0]
    assert ev_test.classification == "isolated_test_only"
    assert ev_test.customer_eligible is False
    assert ev_test.aesthetic_compatibility.status == POLICY_BLOCKED
    assert ev_test.accessory_evaluation is not None
    assert ev_test.accessory_evaluation.accessory_outfit_compatibility.status == SUPPORTED_COMPATIBLE
    assert REL_BELT_COMPLEMENTS_TROUSERS_ID in ev_test.trace.rules_or_concepts_consumed


def test_eyewear_d2_2_face_integration_and_optical_boundaries():
    """Verify D2.2 face integration, APP-01..04, K11 optical-fit, and no invented frame rules."""
    ctx = ContextBuilder.build(
        owner=OwnerScope(is_authenticated=True, owner_id="u-d35-eye"),
        facial_profile={"face_shape": "oval"},
    )
    face_res = evaluate_face_relationships_internal(ctx)

    eyewear_cand = FashionCandidateInput(
        candidate_id="wayfarer-1",
        fashion_category="accessory",
        canonical_id="wayfarer-sunglasses",
        frame_shape="rectangular",
        frame_construction="acetate",
        knowledge_rule_ids=(RULE_EYEWEAR_DISPENSING_FIT_ID,),
    )
    rx_eyewear_cand = FashionCandidateInput(
        candidate_id="rx-frames",
        fashion_category="accessory",
        subcategory="eyeglasses",
        accessory_family="eyewear",
        frame_shape="round",
        optical_prescription_requested=True,
    )

    res = evaluate_fashion_candidates_internal(
        ctx,
        [eyewear_cand, rx_eyewear_cand],
        face_evaluation=face_res,
    )
    ev_sun, ev_rx = res.evaluations

    # Draft rule-eyewear-dispensing-fit fails closed as INELIGIBLE_KNOWLEDGE
    assert ev_sun.accessory_evaluation is not None
    eye_dim = ev_sun.accessory_evaluation.eyewear_and_face_compatibility
    assert eye_dim.status == INELIGIBLE_KNOWLEDGE
    assert "APP-01" in eye_dim.policy_blockers
    assert "d2_2_face_evaluation.facial_input" in ev_sun.accessory_evaluation.d2_connections_used

    # Without draft rule, still returns UNSUPPORTED_KNOWLEDGE (no invented face->frame rule)
    eyewear_no_rule = FashionCandidateInput(
        candidate_id="wayfarer-2",
        fashion_category="accessory",
        canonical_id="wayfarer-sunglasses",
        frame_shape="rectangular",
    )
    res2 = evaluate_fashion_candidates_internal(
        ctx, [eyewear_no_rule], face_evaluation=face_res
    )
    assert res2.evaluations[0].accessory_evaluation.eyewear_and_face_compatibility.status == UNSUPPORTED_KNOWLEDGE

    # Optical / prescription request is strictly POLICY_BLOCKED
    assert ev_rx.accessory_evaluation is not None
    assert ev_rx.accessory_evaluation.eyewear_and_face_compatibility.status == POLICY_BLOCKED
    assert ev_rx.physical_feasibility.status == POLICY_BLOCKED
    assert ev_rx.aesthetic_compatibility.status == POLICY_BLOCKED


def test_color_d3_2_footwear_d3_4_medical_boundary_and_practical_suitability():
    """Verify D3.2 color, D3.4 medical_support_required POLICY_BLOCKED, and unknown practical props."""
    ctx = ContextBuilder.build(
        owner=OwnerScope(is_authenticated=True, owner_id="u-d35-prac"),
        preferences={
            "explicit_style_preferences": {
                "preferredColors": ["navy"],
                "dislikedColors": ["red"],
            },
            "practical_restrictions": "uv_protection_required",
        },
        clothing_sizes=[{"category": "tops", "size": "M"}],
        request_context=RequestContext(request_budget_cap=100.0, request_budget_currency="USD"),
    )
    body_res = evaluate_body_appearance_internal(ctx)

    sun_no_uv = FashionCandidateInput(
        candidate_id="sun-no-uv",
        fashion_category="accessory",
        canonical_id="wayfarer-sunglasses",
        color="navy",
        price=80.0,
        currency="USD",
    )
    bag_bad_currency = FashionCandidateInput(
        candidate_id="bag-eur",
        fashion_category="accessory",
        canonical_id="canvas-tote",
        price=80.0,
        currency="EUR",
    )

    res = evaluate_fashion_candidates_internal(
        ctx, [sun_no_uv, bag_bad_currency], body_evaluation=body_res
    )
    ev_sun, ev_bag = res.evaluations

    # D3.2 color preference alignment reused
    assert ev_sun.personal_preference_alignment.status == SUPPORTED_COMPATIBLE
    # UV protection is NEVER assumed from sunglasses appearance/use_case -> UNKNOWN
    assert ev_sun.practical_suitability.status == UNKNOWN
    assert "functional_characteristics.uv_protection" in ev_sun.practical_suitability.missing_candidate_fields
    # POL-14: clothing_sizes & body_evaluation never infer accessory fit
    assert ev_sun.physical_feasibility.status == UNSUPPORTED_KNOWLEDGE
    assert "POL-14" in ev_sun.physical_feasibility.policy_blockers
    # Currency mismatch
    assert ev_bag.practical_suitability.status == CONFLICTING_INFORMATION

    # Verify D3.4 medical_support_required boundary fix in footwear_evaluation
    ctx_med = ContextBuilder.build(
        owner=OwnerScope(is_authenticated=True, owner_id="u-d34-med"),
        preferences={"practical_restrictions": "medical_support_required"},
    )
    shoe_cand = FashionCandidateInput(
        candidate_id="shoe-med",
        fashion_category="footwear",
        canonical_id="white-sneakers",
        practical_features={"medical_support": True},
    )
    med_res = evaluate_fashion_candidates_internal(ctx_med, [shoe_cand])
    assert med_res.evaluations[0].practical_suitability.status == POLICY_BLOCKED


def test_preferences_clears_learning_controls_owner_isolation_parity_and_corpus():
    """Verify explicit clears, learning controls, owner isolation, Complete Looks parity, and corpus."""
    ctx_cleared = ContextBuilder.build(
        owner=OwnerScope(is_authenticated=True, owner_id="u-d35-owner"),
        preferences={
            "preferredColors": [],
            "dislikedColors": [],
            "explicit_style_preferences": {"preferredMaterials": ["silk"]},
        },
        learning_controls=LearningControls(enabled=False),
    )
    tie = FashionCandidateInput(
        candidate_id="tie-pref",
        fashion_category="accessory",
        canonical_id="silk-tie",
        material="silk",
        color="red",
    )
    res = evaluate_fashion_candidates_internal(ctx_cleared, [tie])
    ev = res.evaluations[0]
    assert ev.personal_preference_alignment.status == SUPPORTED_COMPATIBLE
    assert "history_learning_disabled" in ev.accessory_evaluation.personal_accessory_preference_alignment.evidence_notes

    # Guest / other owner isolation
    other_wardrobe = _sample_wardrobe_item(owner_id="other")
    with pytest.raises(OwnerIsolationError):
        build_fashion_candidate_from_wardrobe_item(
            other_wardrobe,
            owner=OwnerScope(is_authenticated=True, owner_id="u-d35-owner"),
            fashion_category="accessory",
        )

    # Complete Looks legacy parity & dormant K8-K14 gates
    look_compat = evaluate_look_compatibility(
        {
            "top": LookItem(item_id="top-1", source="catalog", title="Shirt", category="tops", color="white"),
            "bottom": LookItem(item_id="bot-1", source="catalog", title="Trousers", category="bottoms", color="navy"),
            "accessory": LookItem(item_id="acc-1", source="catalog", title="Belt", category="accessory", color="black"),
        }
    )
    assert look_compat is not None

    gate_states = inspect_guidance_gate_dormancy()
    assert len(gate_states) == 7
    assert all(not g.active for g in gate_states)

    docs = load_documents()
    assert len(docs) == 489
    idx = build_index(docs)
    assert len(idx["by_id"]) == 489
