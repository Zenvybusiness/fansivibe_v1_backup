"""Focused executable tests for D3.4 — Footwear Intelligence."""

from __future__ import annotations

import ast
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

import pytest

from app.application.body_evaluation import evaluate_body_appearance_internal
from app.application.fashion_evaluation import evaluate_fashion_candidates_internal
from app.data.ffo.approval_receipts import ReceiptBundleResult
from app.data.ffo.corpus import build_index, load_documents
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
from app.domain.services.context_builder import ContextBuilder, OwnerIsolationError
from app.domain.services.decision_context import OwnerScope, RequestContext
from app.domain.services.fashion_evaluation import (
    FashionCandidateInput,
    build_fashion_candidate_from_product,
    build_fashion_candidate_from_wardrobe_item,
    evaluate_fashion_candidates,
)
from app.domain.services.footwear_evaluation import (
    REL_SNEAKERS_PAIR_DENIM_ID,
    RULE_K11_FOOTWEAR_ID,
    TERM_CHELSEA_BOOTS_ID,
    TERM_LOAFERS_ID,
    TERM_WHITE_SNEAKERS_ID,
    evaluate_footwear_candidate,
)
from app.domain.services.knowledge_resolver import (
    CombinedDecisionInput,
    EligibilityOutcome,
    IdentityResolutionRecord,
    KnowledgeResolutionResult,
    ResolvedKnowledgeItem,
)
from app.application.knowledge_gates import inspect_guidance_gate_dormancy
from app.domain.services.outfit_compatibility import LookItem, evaluate_look_compatibility


def _sample_product(
    *,
    category: str = "footwear",
    subcategory: str = "Chelsea Boots",
    brand: str = "Atelier",
    price: float = 180.0,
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
    category: str = "footwear",
    color: str | None = "black",
    material: str | None = None,
) -> WardrobeItemRecord:
    now = datetime.now(timezone.utc)
    return WardrobeItemRecord(
        id=uuid4(),
        user_id=uuid4() if owner_id == "other" else owner_id,  # type: ignore[arg-type]
        name="Wardrobe Shoe",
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
    """Verify footwear_evaluation.py obeys BA-3 pure-domain boundary."""
    path = Path(__file__).resolve().parents[1] / "app" / "domain" / "services" / "footwear_evaluation.py"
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


def test_canonical_footwear_identity_and_non_exact_mapping_restrictions():
    """Verify exact/equivalent vs related/ambiguous/unknown identity mapping."""
    ctx = ContextBuilder.build(owner=OwnerScope(is_authenticated=True, owner_id="u-d34-id"))
    cand_equiv = FashionCandidateInput(
        candidate_id="fw-equiv",
        fashion_category="footwear",
        source_kind="ffo_concept",
        subcategory="chelsea boot",
    )
    res_equiv = evaluate_fashion_candidates_internal(ctx, [cand_equiv])
    ev_equiv = res_equiv.evaluations[0]
    assert ev_equiv.footwear_evaluation is not None
    assert ev_equiv.footwear_evaluation.identity_evaluation.canonical_id == "chelsea-boots"
    assert ev_equiv.footwear_evaluation.identity_evaluation.resolution_kind in ("exact", "equivalent")
    assert ev_equiv.footwear_evaluation.identity_evaluation.mapping_restricted is False
    assert ev_equiv.footwear_evaluation.footwear_identity_resolution.status == SUPPORTED_FEASIBLE

    # Non-exact ("related" and "ambiguous") must not transfer construction requirements
    related_item = ResolvedKnowledgeItem(
        requested_concept="ankle-boot",
        identity=IdentityResolutionRecord(
            raw_query="ankle-boot",
            canonical_id="chelsea-boots",
            entity_kind="footwear",
            resolution_kind="related",
        ),
        resolution_status="resolved",
        domain="footwear",
        knowledge_source="ffo_corpus",
        doc_id=TERM_CHELSEA_BOOTS_ID,
        doc_type="term",
        doc_version=1,
        attributes={"subcategory": "Chelsea boot", "material": "leather", "formality": "smart-casual"},
        rules=(),
        relationships=(),
        claims=(),
        evidence_available=True,
        lifecycle_status="published",
        usage_purpose="decision_evaluation",
        eligibility=EligibilityOutcome(
            requested_purpose="decision_evaluation",
            eligible=True,
            customer_eligible=False,
            rankable=False,
            explanation_eligible=False,
            internal_inspection_allowed=True,
            gate_active=False,
            receipt_verified=False,
            reason="internal_only",
        ),
    )
    ambig_item = ResolvedKnowledgeItem(
        requested_concept="boot",
        identity=IdentityResolutionRecord(
            raw_query="boot",
            canonical_id=None,
            entity_kind="footwear",
            resolution_kind="ambiguous",
        ),
        resolution_status="ambiguous",
        domain="footwear",
        knowledge_source="ffo_corpus",
        doc_id=None,
        doc_type="term",
        doc_version=None,
        attributes={"material": "leather"},
        rules=(),
        relationships=(),
        claims=(),
        evidence_available=False,
        lifecycle_status="published",
        usage_purpose="decision_evaluation",
        eligibility=EligibilityOutcome(
            requested_purpose="decision_evaluation",
            eligible=True,
            customer_eligible=False,
            rankable=False,
            explanation_eligible=False,
            internal_inspection_allowed=True,
            gate_active=False,
            receipt_verified=False,
            reason="internal_only",
        ),
    )
    empty_kr = KnowledgeResolutionResult(
        decision_task="d3_4_test",
        domain="footwear",
        usage_purpose="decision_evaluation",
        ffo_version="1.0",
        catalog_knowledge_version="1.0",
        snapshot_digest="d",
        items=(related_item, ambig_item),
        trace=(),
    )
    rel_eval = evaluate_footwear_candidate(
        candidate_id="fw-related",
        source_kind="ffo_concept",
        canonical_id=None,
        candidate_attrs={"subcategory": "ankle-boot"},
        knowledge_concept_queries=("ankle-boot",),
        matched_items=(related_item,),
        knowledge_result=empty_kr,
    )
    assert rel_eval.identity_evaluation.mapping_restricted is True
    assert rel_eval.footwear_identity_resolution.status == SUPPORTED_CONSTRAINT
    assert rel_eval.attribute_states["material"].normalized_value is None

    ambig_eval = evaluate_footwear_candidate(
        candidate_id="fw-ambig",
        source_kind="ffo_concept",
        canonical_id=None,
        candidate_attrs={"subcategory": "boot"},
        knowledge_concept_queries=("boot",),
        matched_items=(ambig_item,),
        knowledge_result=empty_kr,
    )
    assert ambig_eval.footwear_identity_resolution.status == CONFLICTING_INFORMATION
    assert ambig_eval.attribute_states["material"].normalized_value is None


def test_candidate_precedence_and_generic_leather_non_promotion():
    """Product/wardrobe attrs override generic FFO; missing material stays unknown."""
    ctx = ContextBuilder.build(
        owner=OwnerScope(is_authenticated=True, owner_id="u-d34-mat"),
        preferences={"practical_restrictions": "no_leather"},
    )
    # 1. Chelsea boot product with missing material -> must NOT promote leather from term-chelsea-boots
    missing_mat_boot = build_fashion_candidate_from_product(
        _sample_product(
            subcategory="Chelsea Boots",
            attributes={"sole_construction": "goodyear welt", "toe_shape": "almond"},
        ),
        fashion_category="footwear",
    )
    # 2. Vegan suede Chelsea boot product -> overrides generic leather
    vegan_boot = build_fashion_candidate_from_product(
        _sample_product(
            subcategory="Chelsea Boots",
            attributes={"material": "vegan microsuede", "upper_material": "vegan microsuede"},
        ),
        fashion_category="footwear",
    )
    # 3. Verified leather Chelsea boot product -> violates no_leather
    leather_boot = build_fashion_candidate_from_product(
        _sample_product(
            subcategory="Chelsea Boots",
            attributes={"material": "leather"},
        ),
        fashion_category="footwear",
    )

    res = evaluate_fashion_candidates_internal(ctx, [missing_mat_boot, vegan_boot, leather_boot])
    ev_missing, ev_vegan, ev_leather = res.evaluations

    assert ev_missing.footwear_evaluation is not None
    assert ev_missing.footwear_evaluation.attribute_states["material"].source == "unknown"
    assert ev_missing.footwear_evaluation.attribute_states["material"].generic_ffo_value == "leather"
    assert ev_missing.footwear_evaluation.attribute_states["sole_construction"].normalized_value == "goodyear welt"
    assert ev_missing.practical_suitability.status == UNKNOWN
    assert "candidate_material_unknown_cannot_verify_no_leather" in ev_missing.practical_suitability.reasons

    assert ev_vegan.footwear_evaluation is not None
    assert ev_vegan.footwear_evaluation.attribute_states["material"].source == "product"
    assert ev_vegan.footwear_evaluation.attribute_states["material"].conflict is True
    assert ev_vegan.practical_suitability.status != SUPPORTED_INCOMPATIBLE

    assert ev_leather.practical_suitability.status == SUPPORTED_INCOMPATIBLE
    assert "violates_practical_restriction_no_leather" in ev_leather.practical_suitability.reasons


def test_d33_denim_cotton_and_material_uncertainty_regression():
    """Verify rel-denim-made-from-cotton never proves every denim garment is cotton/pure cotton."""
    ctx_pref = ContextBuilder.build(
        owner=OwnerScope(is_authenticated=True, owner_id="u-d34-denim"),
        preferences={
            "practical_restrictions": "cotton_only",
            "explicit_style_preferences": {"preferredMaterials": ["cotton"]},
        },
    )
    generic_denim = build_fashion_candidate_from_product(
        _sample_product(category="bottoms", subcategory="Jeans", attributes={"material": "denim"}),
        fashion_category="garment",
    )
    res = evaluate_fashion_candidates_internal(ctx_pref, [generic_denim])
    ev = res.evaluations[0]
    assert ev.garment_evaluation is not None
    # Preferred cotton must NOT match generic denim via rel-denim-made-from-cotton
    assert ev.garment_evaluation.personal_garment_preference_alignment.status == UNKNOWN
    # Strict cotton_only restriction must NOT return SUPPORTED_FEASIBLE for generic denim
    assert ev.garment_evaluation.material_and_practical_suitability.status == UNKNOWN
    assert (
        "generic_composition_relationship_unverified_for_product"
        in ev.garment_evaluation.material_and_practical_suitability.reasons
    )


def test_published_footwear_knowledge_consumption_and_counterfactuals():
    """Verify term-chelsea-boots / term-loafers / term-white-sneakers consumption & counterfactuals."""
    ctx = ContextBuilder.build(
        owner=OwnerScope(is_authenticated=True, owner_id="u-d34-know"),
        request_context=RequestContext(occasion="office"),
    )
    chelsea_concept = FashionCandidateInput(
        candidate_id="concept-chelsea",
        fashion_category="footwear",
        source_kind="ffo_concept",
        canonical_id="chelsea-boots",
    )
    sneaker_concept = FashionCandidateInput(
        candidate_id="concept-white-sneakers",
        fashion_category="footwear",
        source_kind="ffo_concept",
        canonical_id="white-sneakers",
    )
    with_k = evaluate_fashion_candidates_internal(ctx, [chelsea_concept, sneaker_concept])
    ev_chelsea, ev_sneaker = with_k.evaluations

    assert ev_chelsea.footwear_evaluation is not None
    assert TERM_CHELSEA_BOOTS_ID in ev_chelsea.trace.rules_or_concepts_consumed
    assert ev_chelsea.practical_suitability.status == SUPPORTED_FEASIBLE
    assert ev_chelsea.footwear_evaluation.attribute_states["formality"].normalized_value == "smart-casual"

    assert ev_sneaker.footwear_evaluation is not None
    assert TERM_WHITE_SNEAKERS_ID in ev_sneaker.trace.rules_or_concepts_consumed
    assert ev_sneaker.footwear_evaluation.attribute_states["color"].normalized_value == "white"
    assert ev_sneaker.footwear_evaluation.attribute_states["formality"].normalized_value == "casual"

    # Counterfactual: empty knowledge -> reverts to UNKNOWN
    empty_combined = CombinedDecisionInput(
        context_result=ctx,
        knowledge_result=KnowledgeResolutionResult(
            decision_task="empty",
            domain="footwear",
            usage_purpose="decision_evaluation",
            ffo_version="0",
            catalog_knowledge_version="0",
            snapshot_digest="",
            items=(),
            trace=(),
        ),
        decision_task="empty",
    )
    without_k = evaluate_fashion_candidates(empty_combined, [chelsea_concept])
    assert without_k.evaluations[0].practical_suitability.status == UNKNOWN
    assert TERM_CHELSEA_BOOTS_ID not in without_k.evaluations[0].trace.rules_or_concepts_consumed


def test_footwear_compatibility_and_draft_reviewed_isolation():
    """Verify draft/reviewed footwear rules fail closed unless isolated test_only receipt permits."""
    ctx = ContextBuilder.build(owner=OwnerScope(is_authenticated=True, owner_id="u-d34-compat"))
    sneakers_with_denim = FashionCandidateInput(
        candidate_id="sneakers-denim",
        fashion_category="footwear",
        source_kind="ffo_concept",
        canonical_id="white-sneakers",
        bottom_concept="dark-denim-jeans",
        knowledge_rule_ids=(RULE_K11_FOOTWEAR_ID, REL_SNEAKERS_PAIR_DENIM_ID),
    )

    # Without test_only receipt -> draft & reviewed fail closed
    res_real = evaluate_fashion_candidates_internal(ctx, [sneakers_with_denim])
    ev_real = res_real.evaluations[0]
    assert ev_real.customer_eligible is False
    assert ev_real.footwear_evaluation is not None
    assert ev_real.footwear_evaluation.footwear_outfit_compatibility.status == INELIGIBLE_KNOWLEDGE

    # With isolated test_only receipt for rel-sneakers-pair-denim -> internal isolated_test_only only
    bundle = ReceiptBundleResult(
        bundle_status="verified",
        is_trusted=True,
        test_only=True,
        approvals={
            TERM_WHITE_SNEAKERS_ID: object(),  # type: ignore[dict-item]
            REL_SNEAKERS_PAIR_DENIM_ID: object(),  # type: ignore[dict-item]
        },
        diagnostics=(),
        bundle_digest="test-digest",
    )
    res_test = evaluate_fashion_candidates_internal(
        ctx,
        [sneakers_with_denim],
        receipt_bundles_by_domain={"footwear": bundle},
        allow_test_only=True,
    )
    ev_test = res_test.evaluations[0]
    assert ev_test.classification == "isolated_test_only"
    assert ev_test.customer_eligible is False
    assert ev_test.footwear_evaluation is not None
    assert ev_test.footwear_evaluation.footwear_outfit_compatibility.status == SUPPORTED_COMPATIBLE
    assert "isolated_test_only_receipt" in ev_test.footwear_evaluation.footwear_outfit_compatibility.evidence_notes


def test_physical_fit_pol14_cross_brand_and_comfort_boundaries():
    """Verify POL-14: no shoe-size inference from body, no cross-brand equivalence, no comfort inference."""
    ctx_body_only = ContextBuilder.build(
        owner=OwnerScope(is_authenticated=True, owner_id="u-d34-fit"),
        style_profile={
            "body_type": "athletic",
            "chest_circumference_cm": 100.0,
            "waist_circumference_cm": 82.0,
        },
        clothing_sizes=[{"category": "tops", "size": "M"}],
    )
    body_eval = evaluate_body_appearance_internal(ctx_body_only)
    boot = build_fashion_candidate_from_product(
        _sample_product(
            subcategory="Chelsea Boots",
            brand="BrandA",
            attributes={"size_label": "UK 9"},
        ),
        fashion_category="footwear",
    )
    res_no_shoe_size = evaluate_fashion_candidates_internal(
        ctx_body_only, [boot], body_evaluation=body_eval
    )
    ev_no_size = res_no_shoe_size.evaluations[0]
    assert ev_no_size.physical_feasibility.status == UNKNOWN
    assert "shoe_size_not_inferred_from_body_measurements" in ev_no_size.physical_feasibility.evidence_notes
    assert "comfort_not_inferred_from_footwear_category" in ev_no_size.physical_feasibility.evidence_notes

    # Cross-brand size label match must be POLICY_BLOCKED under POL-14
    ctx_cross_brand = ContextBuilder.build(
        owner=OwnerScope(is_authenticated=True, owner_id="u-d34-brand"),
        clothing_sizes=[{"category": "footwear", "size": "UK 9", "brand": "BrandB"}],
    )
    res_cross = evaluate_fashion_candidates_internal(ctx_cross_brand, [boot])
    ev_cross = res_cross.evaluations[0]
    assert ev_cross.physical_feasibility.status == POLICY_BLOCKED
    assert "POL-14" in ev_cross.physical_feasibility.policy_blockers


def test_practical_capabilities_never_assumed_and_preferences_budget():
    """Never assume waterproof/slip-resistant/breathable/medical support; check budget & prefs."""
    ctx = ContextBuilder.build(
        owner=OwnerScope(is_authenticated=True, owner_id="u-d34-prac"),
        request_context=RequestContext(request_budget_cap=150.0, request_budget_currency="USD"),
        preferences={
            "practical_restrictions": "waterproof_required",
            "explicit_style_preferences": {"preferredColors": ["white"], "preferredMaterials": ["canvas"]},
        },
    )
    unverified_sneaker = build_fashion_candidate_from_product(
        _sample_product(
            subcategory="White Sneakers",
            price=120.0,
            currency="USD",
            attributes={"color": "white", "material": "canvas"},
        ),
        fashion_category="footwear",
    )
    verified_waterproof_boot = build_fashion_candidate_from_product(
        _sample_product(
            subcategory="Chelsea Boots",
            price=220.0,
            currency="USD",
            attributes={"practical_features": {"waterproof": True}},
        ),
        fashion_category="footwear",
    )
    res = evaluate_fashion_candidates_internal(ctx, [unverified_sneaker, verified_waterproof_boot])
    ev_unver, ev_over_budget = res.evaluations

    assert ev_unver.practical_suitability.status == UNKNOWN
    assert "candidate_waterproof_unverified" in ev_unver.practical_suitability.reasons
    assert ev_unver.personal_preference_alignment.status == SUPPORTED_COMPATIBLE

    assert ev_over_budget.practical_suitability.status == SUPPORTED_INCOMPATIBLE
    assert "exceeds_request_budget_cap" in ev_over_budget.practical_suitability.reasons


def test_owner_isolation_parity_dormant_gates_and_corpus_integrity():
    """Verify wardrobe owner isolation, Complete Looks parity, dormant K8-K14 gates, and corpus."""
    with pytest.raises(OwnerIsolationError):
        build_fashion_candidate_from_wardrobe_item(
            _sample_wardrobe_item(owner_id="other"),
            owner=OwnerScope(is_authenticated=True, owner_id=str(uuid4())),
            fashion_category="footwear",
        )

    # Complete Looks / outfit compatibility parity intact
    look = evaluate_look_compatibility(
        {
            "top": LookItem(item_id="t1", source="catalog", title="Shirt", category="tops", color="white", fit="fitted"),
            "bottom": LookItem(item_id="b1", source="catalog", title="Trousers", category="bottoms", color="navy", silhouette="wide"),
            "footwear": LookItem(item_id="f1", source="catalog", title="Loafers", category="footwear", subcategory="loafers", color="beige"),
        }
    )
    assert look.total_score > 0

    # All K8-K14 gates remain dormant
    dormancy = inspect_guidance_gate_dormancy()
    assert len(dormancy) == 7
    assert all(not g.active for g in dormancy)

    # Corpus integrity (489 docs: 66 published, 9 reviewed, 414 draft)
    docs = load_documents()
    assert len(docs) == 489
    idx = build_index(docs)
    assert idx["by_id"][TERM_LOAFERS_ID]["status"] == "published"
