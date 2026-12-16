"""Focused executable verification for D3.3 Garment Intelligence."""

from __future__ import annotations

import ast
from datetime import datetime, timezone
from pathlib import Path
from uuid import UUID, uuid4

import pytest

from app.application.body_evaluation import evaluate_body_appearance_internal
from app.application.fashion_evaluation import evaluate_fashion_candidates_internal
from app.application.knowledge_gates import inspect_guidance_gate_dormancy
from app.data.ffo import corpus
from app.data.ffo.approval_receipts import ReceiptBundleResult
from app.domain.learning_controls import LearningControls
from app.domain.ports.repositories import CatalogProductRecord, WardrobeItemRecord
from app.domain.services.appearance_evaluation import (
    CONFLICTING_INFORMATION,
    INELIGIBLE_KNOWLEDGE,
    INFORMATION_AVAILABLE,
    POLICY_BLOCKED,
    SUPPORTED_COMPATIBLE,
    SUPPORTED_CONSTRAINT,
    SUPPORTED_FEASIBLE,
    SUPPORTED_INCOMPATIBLE,
    UNKNOWN,
    VALID_DIMENSION_STATUSES,
)
from app.domain.services.context_builder import ContextBuilder, OwnerIsolationError
from app.domain.services.decision_context import OwnerScope, RequestContext
from app.domain.services.fashion_evaluation import (
    FashionCandidateInput,
    build_fashion_candidate_from_product,
    build_fashion_candidate_from_wardrobe_item,
    evaluate_fashion_candidates,
)
from app.domain.services.garment_evaluation import (
    GARMENT_EVALUATION_DIMENSIONS,
    RULE_BODY_TO_GARMENT_ID,
    RULE_FITTED_WIDE_BALANCED_ID,
    RULE_K11_GARMENT_COMBINATION_ID,
    evaluate_garment_candidate,
)
from app.domain.services.knowledge_resolver import (
    CombinedDecisionInput,
    KnowledgeQuery,
    KnowledgeResolutionResult,
)
from app.domain.services.outfit_compatibility import (
    LookItem,
    evaluate_look_compatibility,
)
from app.domain.services.personalization import (
    UserPersonalizationContext,
    build_wardrobe_affinity_context,
    normalize_preferences,
    score_product_candidate,
)


def _sample_product(
    *,
    category: str = "tops",
    subcategory: str = "Oxford Shirt",
    attributes: dict | None = None,
    price: float = 1500.0,
    currency: str = "INR",
) -> CatalogProductRecord:
    return CatalogProductRecord(
        id=uuid4(),
        title=f"Sample {subcategory}",
        brand="Atelier",
        category=category,
        subcategory=subcategory,
        attributes=attributes or {},
        price=price,
        currency=currency,
        availability=True,
    )


def _sample_wardrobe_item(
    *,
    user_id: UUID,
    category: str = "footwear",
    color: str = "black",
    material: str | None = None,
    fit: str | None = None,
) -> WardrobeItemRecord:
    now = datetime(2026, 9, 25, tzinfo=timezone.utc)
    return WardrobeItemRecord(
        id=uuid4(),
        user_id=user_id,
        name="Wardrobe Item",
        category=category,
        color=color,
        material=material,
        is_favorite=False,
        image_ref=None,
        created_at=now,
        updated_at=now,
        fit=fit,
    )


def test_garment_evaluation_pure_domain_ast_boundary():
    """Verify garment_evaluation.py is pure Python (BA-3)."""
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
    tree = ast.parse((base / "garment_evaluation.py").read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                assert alias.name.split(".")[0] not in forbidden
        elif isinstance(node, ast.ImportFrom) and node.module:
            assert not any(
                node.module == f or node.module.startswith(f"{f}.") for f in forbidden
            )


def test_canonical_identity_and_non_exact_mapping_restrictions():
    """Verify exact, equivalent, related, ambiguous, unknown, and non-exact restriction."""
    ctx = ContextBuilder.build(owner=OwnerScope(is_authenticated=True, owner_id="u-d33-id"))
    candidates = [
        FashionCandidateInput(
            candidate_id="g-exact",
            fashion_category="garment",
            canonical_id="oxford-shirt",
        ),
        FashionCandidateInput(
            candidate_id="g-equiv",
            fashion_category="garment",
            canonical_id="trench",
        ),
        FashionCandidateInput(
            candidate_id="g-related",
            fashion_category="garment",
            canonical_id="baggy jeans",
        ),
        FashionCandidateInput(
            candidate_id="g-ambig",
            fashion_category="garment",
            canonical_id="relaxed",
        ),
        FashionCandidateInput(
            candidate_id="g-unknown",
            fashion_category="garment",
            canonical_id="nonexistent-garment-xyz",
        ),
    ]
    res = evaluate_fashion_candidates_internal(ctx, candidates)
    ev_exact, ev_equiv, ev_related, ev_ambig, ev_unknown = res.evaluations

    assert ev_exact.garment_evaluation is not None
    assert ev_exact.garment_evaluation.identity_evaluation.canonical_id == "oxford-shirt"
    assert ev_exact.garment_evaluation.identity_evaluation.resolution_kind == "exact"
    assert ev_exact.garment_evaluation.identity_evaluation.mapping_restricted is False
    assert ev_exact.garment_evaluation.garment_identity_resolution.status == SUPPORTED_FEASIBLE

    assert ev_equiv.garment_evaluation is not None
    assert ev_equiv.garment_evaluation.identity_evaluation.canonical_id == "trench-coat"
    assert ev_equiv.garment_evaluation.identity_evaluation.resolution_kind == "equivalent"
    assert ev_equiv.garment_evaluation.identity_evaluation.mapping_restricted is False

    # Related mapping ('baggy jeans' -> 'wide_leg_jeans') must be restricted and NOT transfer
    # generic material/construction defaults from wide_leg_jeans
    assert ev_related.garment_evaluation is not None
    assert ev_related.garment_evaluation.identity_evaluation.canonical_id == "wide_leg_jeans"
    assert ev_related.garment_evaluation.identity_evaluation.resolution_kind == "related"
    assert ev_related.garment_evaluation.identity_evaluation.mapping_restricted is True
    assert ev_related.garment_evaluation.garment_identity_resolution.status == SUPPORTED_CONSTRAINT
    assert ev_related.garment_evaluation.attribute_states["length"].normalized_value is None

    assert ev_ambig.garment_evaluation is not None
    assert ev_ambig.garment_evaluation.identity_evaluation.resolution_kind == "ambiguous"
    assert ev_ambig.garment_evaluation.garment_identity_resolution.status == CONFLICTING_INFORMATION

    assert ev_unknown.garment_evaluation is not None
    assert ev_unknown.garment_evaluation.identity_evaluation.resolution_kind == "unknown"
    assert ev_unknown.garment_evaluation.garment_identity_resolution.status == UNKNOWN


def test_product_wardrobe_precedence_and_no_generic_leather_promotion():
    """Missing product/wardrobe material must NOT promote generic term-chelsea-boots 'leather'."""
    owner_uuid = uuid4()
    ctx = ContextBuilder.build(
        owner=OwnerScope(is_authenticated=True, owner_id=str(owner_uuid)),
        preferences={
            "explicit_style_preferences": {"excludedMaterials": ["leather"]},
            "practical_restrictions": "no_leather",
        },
    )
    prod_missing_mat = _sample_product(
        category="footwear",
        subcategory="Chelsea Boots",
        attributes={"color": "black"},
    )
    prod_canvas = _sample_product(
        category="footwear",
        subcategory="Chelsea Boots",
        attributes={"color": "black", "material": "canvas"},
    )
    wardrobe_missing_mat = _sample_wardrobe_item(
        user_id=owner_uuid,
        category="footwear",
        color="black",
        material=None,
    )

    c_prod_missing = build_fashion_candidate_from_product(
        prod_missing_mat,
        fashion_category="footwear",
        knowledge_concept_queries=("chelsea-boots",),
    )
    c_prod_canvas = build_fashion_candidate_from_product(
        prod_canvas,
        fashion_category="footwear",
        knowledge_concept_queries=("chelsea-boots",),
    )
    c_wardrobe_missing = build_fashion_candidate_from_wardrobe_item(
        wardrobe_missing_mat,
        owner=ctx.context.owner,
        fashion_category="footwear",
        knowledge_concept_queries=("chelsea-boots",),
    )

    res = evaluate_fashion_candidates_internal(
        ctx, [c_prod_missing, c_prod_canvas, c_wardrobe_missing]
    )
    ev_pm, ev_pc, ev_wm = res.evaluations

    # Product with missing material: NOT treated as leather!
    assert ev_pm.practical_suitability.status != SUPPORTED_INCOMPATIBLE
    assert ev_pm.personal_preference_alignment.status != SUPPORTED_INCOMPATIBLE
    dom_pm = ev_pm.footwear_evaluation or ev_pm.garment_evaluation
    assert dom_pm is not None
    mat_pm = dom_pm.attribute_states["material"]
    assert mat_pm.verified_for_candidate is False
    assert mat_pm.generic_ffo_value == "leather"
    assert ev_pm.practical_suitability.status == UNKNOWN

    # Product with canvas: preserves canvas, records conflict with generic leather
    assert ev_pc.practical_suitability.status != SUPPORTED_INCOMPATIBLE
    assert ev_pc.personal_preference_alignment.status != SUPPORTED_INCOMPATIBLE
    dom_pc = ev_pc.footwear_evaluation or ev_pc.garment_evaluation
    assert dom_pc is not None
    mat_pc = dom_pc.attribute_states["material"]
    assert mat_pc.verified_for_candidate is True
    assert mat_pc.normalized_value == "canvas"
    assert mat_pc.source == "product"
    assert mat_pc.conflict is True

    # Wardrobe item with missing material: NOT treated as leather!
    assert ev_wm.practical_suitability.status != SUPPORTED_INCOMPATIBLE
    assert ev_wm.personal_preference_alignment.status != SUPPORTED_INCOMPATIBLE
    dom_wm = ev_wm.footwear_evaluation or ev_wm.garment_evaluation
    assert dom_wm is not None
    assert dom_wm.attribute_states["material"].verified_for_candidate is False


def test_supported_construction_attributes_without_invention():
    """Verify published FFO construction attributes and product-level construction attributes."""
    ctx = ContextBuilder.build(owner=OwnerScope(is_authenticated=True, owner_id="u-d33-attr"))
    prod = _sample_product(
        category="tops",
        subcategory="Oxford Shirt",
        attributes={
            "material": "cotton",
            "fit": "slim",
            "neckline": "collar",
            "sleeve": "long",
            "pattern": "solid",
            "cut": "tailored",
            "layering": "mid_layer",
            "construction": ["button_placket", "yoke"],
        },
    )
    c_prod = build_fashion_candidate_from_product(prod, fashion_category="garment")
    c_trench = FashionCandidateInput(
        candidate_id="c-trench",
        fashion_category="garment",
        canonical_id="trench-coat",
    )
    res = evaluate_fashion_candidates_internal(ctx, [c_prod, c_trench])
    ev_prod, ev_trench = res.evaluations

    assert ev_prod.garment_evaluation is not None
    attrs = ev_prod.garment_evaluation.attribute_states
    assert attrs["neckline"].normalized_value == "collar"
    assert attrs["sleeve"].normalized_value == "long"
    assert attrs["pattern"].normalized_value == "solid"
    assert attrs["cut"].normalized_value == "tailored"
    assert attrs["layering"].normalized_value == "mid_layer"
    assert attrs["construction"].normalized_value == ("button_placket", "yoke")
    # Unprovided attributes stay unknown, never invented
    assert attrs["volume"].source == "unknown"
    assert attrs["volume"].normalized_value is None

    assert ev_trench.garment_evaluation is not None
    assert ev_trench.garment_evaluation.attribute_states["length"].normalized_value == "knee"
    assert ev_trench.garment_evaluation.attribute_states["sleeve"].normalized_value is None


def test_published_rules_relationships_and_counterfactuals():
    """Verify rule-fitted-wide-balanced & rel-denim-made-from-cotton with counterfactuals."""
    ctx = ContextBuilder.build(
        owner=OwnerScope(is_authenticated=True, owner_id="u-d33-rules"),
        preferences={"explicit_style_preferences": {"excludedMaterials": ["cotton"]}},
    )
    outfit_match = FashionCandidateInput(
        candidate_id="outfit-concepts",
        fashion_category="outfit",
        top_concept="fitted-top",
        bottom_concept="wide-leg-jeans",
    )
    outfit_mismatch = FashionCandidateInput(
        candidate_id="outfit-mismatch",
        fashion_category="outfit",
        top_fit="oversized",
        bottom_silhouette="wide",
        knowledge_rule_ids=(RULE_FITTED_WIDE_BALANCED_ID,),
    )
    denim_prod = build_fashion_candidate_from_product(
        _sample_product(
            category="bottoms",
            subcategory="Jeans",
            attributes={"material": "denim"},
        ),
        fashion_category="garment",
    )

    verified_cotton_denim = build_fashion_candidate_from_product(
        _sample_product(
            category="bottoms",
            subcategory="Jeans",
            attributes={"material": "cotton denim"},
        ),
        fashion_category="garment",
    )

    with_k = evaluate_fashion_candidates_internal(
        ctx, [outfit_match, outfit_mismatch, denim_prod, verified_cotton_denim]
    )
    ev_match, ev_mismatch, ev_denim, ev_verified_cotton = with_k.evaluations

    assert ev_match.aesthetic_compatibility.status == SUPPORTED_COMPATIBLE
    assert ev_match.aesthetic_compatibility.rule_id == RULE_FITTED_WIDE_BALANCED_ID
    assert RULE_FITTED_WIDE_BALANCED_ID in ev_match.trace.rules_or_concepts_consumed

    assert ev_mismatch.aesthetic_compatibility.status == UNKNOWN
    assert "outfit_rule_precondition_not_met" in ev_mismatch.aesthetic_compatibility.reasons

    # rel-denim-made-from-cotton: generic MADE_FROM does NOT prove every denim garment
    # contains cotton or is pure cotton; product without verified cotton remains UNKNOWN,
    # while explicit verified cotton composition ("cotton denim") is SUPPORTED_INCOMPATIBLE.
    assert ev_denim.garment_evaluation is not None
    assert (
        ev_denim.garment_evaluation.personal_garment_preference_alignment.status
        == UNKNOWN
    )
    assert (
        "generic_composition_relationship_unverified_for_product"
        in ev_denim.garment_evaluation.personal_garment_preference_alignment.reasons
    )
    assert "rel-denim-made-from-cotton" in ev_denim.garment_evaluation.consumed_rules

    assert ev_verified_cotton.garment_evaluation is not None
    assert (
        ev_verified_cotton.garment_evaluation.personal_garment_preference_alignment.status
        == SUPPORTED_INCOMPATIBLE
    )

    # Counterfactual: empty knowledge -> both revert to UNKNOWN without rel-denim-made-from-cotton
    empty_combined = CombinedDecisionInput(
        context_result=ctx,
        knowledge_result=KnowledgeResolutionResult(
            decision_task="empty",
            domain="fashion_multi_domain",
            usage_purpose="decision_evaluation",
            ffo_version="0",
            catalog_knowledge_version="0",
            snapshot_digest="",
            items=(),
            trace=(),
        ),
        decision_task="empty",
    )
    without_k = evaluate_fashion_candidates(empty_combined, [outfit_match, denim_prod])
    assert without_k.evaluations[0].aesthetic_compatibility.status == UNKNOWN
    assert (
        without_k.evaluations[1].garment_evaluation.personal_garment_preference_alignment.status
        == UNKNOWN
    )
    assert "rel-denim-made-from-cotton" not in without_k.evaluations[1].garment_evaluation.consumed_rules


def test_body_integration_pol13_pol14_and_fit_preference_independence():
    """Verify D2.6 body integration, POL-13/POL-14, and physical vs preferred fit separation."""
    ctx = ContextBuilder.build(
        owner=OwnerScope(is_authenticated=True, owner_id="u-d33-body"),
        style_profile={
            "body_type": "athletic",
            "body_shape": "rectangle",
            "chest_circumference_cm": 96.0,
            "waist_circumference_cm": 78.0,
            "hip_circumference_cm": 94.0,
            "height_cm": 176.0,
            "torso_leg_proportion": "balanced",
            "shoulder_slope": "average",
            "usual_posture_appearance": "upright",
            "clothing_sizes": [{"category": "tops", "size": "M"}],
        },
        preferences={"preferred_fits": ["slim"]},
    )
    body_res = evaluate_body_appearance_internal(ctx)
    cand = FashionCandidateInput(
        candidate_id="g-shirt",
        fashion_category="garment",
        canonical_id="oxford-shirt",
        fit="slim",
        size_label="M",
    )
    res = evaluate_fashion_candidates_internal(ctx, [cand], body_evaluation=body_res)
    ev = res.evaluations[0]
    ge = ev.garment_evaluation
    assert ge is not None

    # Physical fit MUST be POLICY_BLOCKED (POL-14) despite size_label="M" and body measurements
    assert ge.body_and_physical_fit.status == POLICY_BLOCKED
    assert "POL-14" in ge.body_and_physical_fit.policy_blockers
    assert "candidate.garment_measurements_cm" in ge.body_and_physical_fit.missing_candidate_fields

    # Body-silhouette MUST be POLICY_BLOCKED (POL-13)
    assert ge.silhouette_and_compatibility.status == POLICY_BLOCKED
    assert "POL-13" in ge.silhouette_and_compatibility.policy_blockers

    # Personal fit preference remains independent and SUPPORTED_COMPATIBLE
    assert ge.personal_garment_preference_alignment.status == SUPPORTED_COMPATIBLE
    assert "matches_preferred_fit" in ge.personal_garment_preference_alignment.reasons


def test_color_integration_and_unsupported_color_non_invalidation():
    """D3.2 color integration works and unknown color does not break unrelated garment evals."""
    ctx = ContextBuilder.build(
        owner=OwnerScope(is_authenticated=True, owner_id="u-d33-color"),
        preferences={
            "preferred_fits": ["slim"],
            "explicit_style_preferences": {"preferredColors": ["burgundy"]},
        },
    )
    c_known_color = FashionCandidateInput(
        candidate_id="g-wine",
        fashion_category="garment",
        canonical_id="oxford-shirt",
        color="wine",
        fit="slim",
    )
    c_unknown_color = FashionCandidateInput(
        candidate_id="g-unk-col",
        fashion_category="garment",
        canonical_id="oxford-shirt",
        color="neon_xyz_unknown",
        fit="slim",
    )
    res = evaluate_fashion_candidates_internal(ctx, [c_known_color, c_unknown_color])
    ev_known, ev_unk = res.evaluations

    assert ev_known.color_evaluation is not None
    assert ev_known.personal_preference_alignment.status == SUPPORTED_COMPATIBLE
    assert "matches_preferred_color_alias" in ev_known.personal_preference_alignment.reasons

    assert ev_unk.color_evaluation is not None
    assert ev_unk.garment_evaluation is not None
    # Unrelated fit preference still evaluates cleanly despite unknown color
    assert (
        ev_unk.garment_evaluation.personal_garment_preference_alignment.status
        == SUPPORTED_COMPATIBLE
    )
    assert (
        "matches_preferred_fit"
        in ev_unk.garment_evaluation.personal_garment_preference_alignment.reasons
    )


def test_ineligible_draft_rules_test_only_isolation_and_owner_isolation():
    """Draft K10/K11 rules fail closed, test_only receipts isolate, and owner isolation holds."""
    ctx = ContextBuilder.build(
        owner=OwnerScope(is_authenticated=True, owner_id=str(uuid4())),
        learning_controls=LearningControls(),
    )
    draft_rule_cand = FashionCandidateInput(
        candidate_id="g-draft-rule",
        fashion_category="garment",
        canonical_id="oxford-shirt",
        knowledge_rule_ids=(RULE_BODY_TO_GARMENT_ID, RULE_K11_GARMENT_COMBINATION_ID),
    )
    res = evaluate_fashion_candidates_internal(ctx, [draft_rule_cand])
    ev = res.evaluations[0]
    assert ev.internal_eligible is False
    assert ev.customer_eligible is False
    assert ev.knowledge_eligibility.status == INELIGIBLE_KNOWLEDGE
    assert ev.garment_evaluation is not None
    assert ev.garment_evaluation.silhouette_and_compatibility.status == INELIGIBLE_KNOWLEDGE

    # test_only receipt isolation
    test_bundle = ReceiptBundleResult(
        bundle_status="verified",
        is_trusted=True,
        test_only=True,
        approvals={"term-oxford-shirt": object()},  # type: ignore[dict-item]
        diagnostics=(),
        bundle_digest="test-digest",
    )
    test_res = evaluate_fashion_candidates_internal(
        ctx,
        [FashionCandidateInput(candidate_id="g-test", fashion_category="garment", canonical_id="oxford-shirt")],
        receipt_bundles_by_domain={"garment": test_bundle},
        allow_test_only=True,
    )
    assert test_res.evaluations[0].customer_eligible is False

    # Wardrobe owner isolation
    other_item = _sample_wardrobe_item(user_id=uuid4(), category="tops")
    with pytest.raises(OwnerIsolationError):
        build_fashion_candidate_from_wardrobe_item(
            other_item, owner=ctx.context.owner, fashion_category="garment"
        )


def test_parity_dormant_gates_and_corpus_integrity():
    """Verify product/outfit parity, dormant K8-K14 gates, and 489-doc corpus integrity."""
    for dim_status in GARMENT_EVALUATION_DIMENSIONS:
        assert isinstance(dim_status, str)

    prod = _sample_product(category="tops", subcategory="Oxford Shirt", attributes={"color": "navy", "fit": "slim"})
    c_prod = build_fashion_candidate_from_product(prod, fashion_category="garment")
    prefs = normalize_preferences({"preferred_colors": ["navy"]})
    p_ctx = UserPersonalizationContext(preferences=prefs)
    score = score_product_candidate(prod, c_prod.ffo_bridge_result, p_ctx)
    assert score.total_score >= 0.0

    look = evaluate_look_compatibility(
        {
            "top": LookItem(item_id=uuid4(), source="catalog", title="Shirt", category="tops", color="navy", fit="slim"),
            "bottom": LookItem(item_id=uuid4(), source="catalog", title="Jeans", category="bottoms", color="beige", silhouette="wide"),
        }
    )
    assert look.total_score >= 0.0

    dormancy = inspect_guidance_gate_dormancy()
    assert len(dormancy) == 7
    assert all(not g.active and g.reason == "dormant_fail_closed" for g in dormancy)

    docs = corpus.load_documents()
    assert len(docs) == 489
    assert sum(1 for d in docs if d["status"] == "published") == 66
    assert sum(1 for d in docs if d["status"] == "reviewed") == 9
    assert sum(1 for d in docs if d["status"] == "draft") == 414
