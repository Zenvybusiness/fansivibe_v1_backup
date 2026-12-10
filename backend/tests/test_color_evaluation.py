"""Focused executable verification for D3.2 Color and Palette Intelligence."""

from __future__ import annotations

import ast
from datetime import datetime, timezone
from pathlib import Path
from uuid import UUID, uuid4

from app.application.fashion_evaluation import evaluate_fashion_candidates_internal
from app.application.knowledge_gates import inspect_guidance_gate_dormancy
from app.application.skin_evaluation import evaluate_skin_appearance_internal
from app.data.ffo import corpus
from app.data.ffo.approval_receipts import ReceiptBundleResult
from app.domain.learning_controls import LearningControls
from app.domain.ports.repositories import CatalogProductRecord, WardrobeItemRecord
from app.domain.services.appearance_evaluation import (
    CONFLICTING_INFORMATION,
    INELIGIBLE_KNOWLEDGE,
    INFORMATION_AVAILABLE,
    NOT_EVALUATED,
    POLICY_BLOCKED,
    SUPPORTED_COMPATIBLE,
    SUPPORTED_INCOMPATIBLE,
    UNKNOWN,
    UNSUPPORTED_KNOWLEDGE,
    VALID_DIMENSION_STATUSES,
)
from app.domain.services.color_evaluation import (
    COLOR_EVALUATION_DIMENSIONS,
    COLOR_RELATIONSHIPS_RULE_ID,
    PALETTE_VOCABULARY_RULE_ID,
    evaluate_color_candidate,
)
from app.domain.services.context_builder import ContextBuilder
from app.domain.services.decision_context import OwnerScope
from app.domain.services.fashion_evaluation import (
    FashionCandidateInput,
    build_fashion_candidate_from_product,
    build_fashion_candidate_from_wardrobe_item,
    evaluate_fashion_candidates,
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


def test_color_evaluation_pure_domain_ast_boundary():
    """Verify color_evaluation.py is pure Python (BA-3)."""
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
    tree = ast.parse((base / "color_evaluation.py").read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                assert alias.name.split(".")[0] not in forbidden
        elif isinstance(node, ast.ImportFrom) and node.module:
            assert not any(
                node.module == f or node.module.startswith(f"{f}.") for f in forbidden
            )


def test_exact_color_alias_and_characteristics_resolution():
    """Verify canonical, alias (wine->burgundy), temperature, relationships, and draft fail-closed."""
    ctx = ContextBuilder.build(
        owner=OwnerScope(is_authenticated=True, owner_id="u-d32-id"),
        preferences={"explicit_style_preferences": {"preferredColors": ["burgundy"]}},
    )
    candidates = [
        FashionCandidateInput(
            candidate_id="c-wine",
            fashion_category="color_palette",
            color="wine",
        ),
        FashionCandidateInput(
            candidate_id="c-olive",
            fashion_category="color_palette",
            color="olive",
        ),
        FashionCandidateInput(
            candidate_id="c-beige",
            fashion_category="color_palette",
            color="beige",
        ),
        FashionCandidateInput(
            candidate_id="c-black-draft",
            fashion_category="color_palette",
            color="black",
        ),
    ]
    res = evaluate_fashion_candidates_internal(ctx, candidates)
    ev_wine, ev_olive, ev_beige, ev_black = res.evaluations

    # wine -> burgundy via published alias-wine
    assert ev_wine.color_evaluation is not None
    wine_id = ev_wine.color_evaluation.color_identities[0]
    assert wine_id.canonical_id == "burgundy"
    assert wine_id.resolution_kind == "equivalent"
    assert wine_id.alias_used == "wine"
    assert wine_id.semantic_family == "red"
    assert wine_id.temperature == "warm"
    assert wine_id.saturation is None
    assert wine_id.lightness_value is None
    assert ev_wine.color_evaluation.preference_match_kind == "alias"
    assert ev_wine.personal_preference_alignment.status == SUPPORTED_COMPATIBLE
    assert "matches_preferred_color_alias" in ev_wine.personal_preference_alignment.reasons
    assert ev_wine.customer_eligible is False

    # olive -> published temperature="warm", semantic_family="green"
    olive_id = ev_olive.color_evaluation.color_identities[0]
    assert olive_id.canonical_id == "olive"
    assert olive_id.temperature == "warm"
    assert olive_id.semantic_family == "green"

    # beige -> published relationships=("NEUTRAL", "EARTH_TONE")
    beige_id = ev_beige.color_evaluation.color_identities[0]
    assert beige_id.canonical_id == "beige"
    assert "NEUTRAL" in beige_id.relationships
    assert "EARTH_TONE" in beige_id.relationships

    # black -> draft doc fails closed as INELIGIBLE_KNOWLEDGE
    assert ev_black.color_evaluation.color_identity_resolution.status == INELIGIBLE_KNOWLEDGE
    assert ev_black.knowledge_eligibility.status == INELIGIBLE_KNOWLEDGE
    assert ev_black.internal_eligible is False
    assert ev_black.customer_eligible is False


def test_exact_vs_broad_family_and_conflicting_preferences():
    """Preserve exact vs family distinction; never let family override explicit dislike."""
    # 1. Broad family preference ("blue") vs exact ("navy")
    ctx_family = ContextBuilder.build(
        owner=OwnerScope(is_authenticated=True, owner_id="u-d32-fam"),
        preferences={"explicit_style_preferences": {"preferredColors": ["blue"]}},
    )
    navy_cand = FashionCandidateInput(
        candidate_id="c-navy",
        fashion_category="color_palette",
        canonical_id="navy",
        color="navy",
    )
    emerald_cand = FashionCandidateInput(
        candidate_id="c-emerald",
        fashion_category="color_palette",
        canonical_id="emerald",
        color="emerald",
    )
    res_fam = evaluate_fashion_candidates_internal(ctx_family, [navy_cand, emerald_cand])
    ev_navy, ev_emerald = res_fam.evaluations
    assert ev_navy.personal_preference_alignment.status == SUPPORTED_COMPATIBLE
    assert "matches_preferred_color_family" in ev_navy.personal_preference_alignment.reasons
    assert (
        "broad_color_family_match_does_not_imply_all_shades"
        in ev_navy.personal_preference_alignment.evidence_notes
    )
    assert ev_navy.color_evaluation.preference_match_kind == "family"
    assert ev_emerald.personal_preference_alignment.status == UNKNOWN

    # 2. Exact preference ("navy") vs broad family ("blue")
    ctx_exact = ContextBuilder.build(
        owner=OwnerScope(is_authenticated=True, owner_id="u-d32-ex"),
        preferences={"explicit_style_preferences": {"preferredColors": ["navy"]}},
    )
    res_exact = evaluate_fashion_candidates_internal(ctx_exact, [navy_cand])
    ev_exact = res_exact.evaluations[0]
    assert ev_exact.personal_preference_alignment.status == SUPPORTED_COMPATIBLE
    assert "matches_preferred_color" in ev_exact.personal_preference_alignment.reasons
    assert ev_exact.color_evaluation.preference_match_kind == "exact"

    # 3. Broad family preference ("blue") MUST NOT override explicit dislike ("navy")
    ctx_dislike_overrides = ContextBuilder.build(
        owner=OwnerScope(is_authenticated=True, owner_id="u-d32-dis"),
        preferences={
            "explicit_style_preferences": {
                "preferredColors": ["blue"],
                "dislikedColors": ["navy"],
            }
        },
    )
    res_dis = evaluate_fashion_candidates_internal(ctx_dislike_overrides, [navy_cand])
    ev_dis = res_dis.evaluations[0]
    assert ev_dis.personal_preference_alignment.status == SUPPORTED_INCOMPATIBLE
    assert "matches_disliked_color" in ev_dis.personal_preference_alignment.reasons
    assert ev_dis.color_evaluation.preference_match_kind == "disliked_exact"

    # 4. Exact preference ("navy") + broad family dislike ("blue") -> CONFLICTING_INFORMATION
    ctx_conflict = ContextBuilder.build(
        owner=OwnerScope(is_authenticated=True, owner_id="u-d32-conf"),
        preferences={
            "explicit_style_preferences": {
                "preferredColors": ["navy"],
                "dislikedColors": ["blue"],
            }
        },
    )
    res_conf = evaluate_fashion_candidates_internal(ctx_conflict, [navy_cand])
    ev_conf = res_conf.evaluations[0]
    assert ev_conf.personal_preference_alignment.status == CONFLICTING_INFORMATION
    assert ev_conf.color_evaluation.preference_match_kind == "conflict"


def test_unknown_colors_and_palette_eligibility_boundaries():
    """Verify unknown colors, draft palette rule fail-closed, and operational palette parity."""
    ctx = ContextBuilder.build(
        owner=OwnerScope(is_authenticated=True, owner_id="u-d32-pal"),
    )
    unknown_cand = FashionCandidateInput(
        candidate_id="c-unk",
        fashion_category="color_palette",
        color="chartreuse",
    )
    res_unk = evaluate_fashion_candidates_internal(ctx, [unknown_cand])
    ev_unk = res_unk.evaluations[0]
    assert ev_unk.color_evaluation.color_identity_resolution.status == UNKNOWN
    assert ev_unk.knowledge_eligibility.status == UNKNOWN

    # Draft FFO palette rule (rule-color-palette-vocabulary) fails closed as INELIGIBLE_KNOWLEDGE
    pal_cand = FashionCandidateInput(
        candidate_id="c-pal-draft",
        fashion_category="color_palette",
        colors=("burgundy", "olive"),
        requested_palette="warm",
    )
    res_pal_draft = evaluate_fashion_candidates_internal(ctx, [pal_cand])
    assert res_pal_draft.evaluations[0].aesthetic_compatibility.status == INELIGIBLE_KNOWLEDGE

    # Operational palette membership without querying draft FFO rule
    res_op = evaluate_fashion_candidates_internal(
        ctx,
        [
            FashionCandidateInput(
                candidate_id="c-op-warm",
                fashion_category="color_palette",
                colors=("burgundy", "olive"),
                requested_palette="warm",
            ),
            FashionCandidateInput(
                candidate_id="c-op-unsupported",
                fashion_category="color_palette",
                colors=("burgundy", "olive"),
                requested_palette="autumn",
            ),
            FashionCandidateInput(
                candidate_id="c-op-neutral-pair",
                fashion_category="outfit",
                colors=("navy", "burgundy"),
            ),
            FashionCandidateInput(
                candidate_id="c-op-clash-pair",
                fashion_category="outfit",
                colors=("burgundy", "olive"),
            ),
        ],
        explicit_queries=[
            KnowledgeQuery(domain="color", concept="burgundy"),
            KnowledgeQuery(domain="color", concept="olive"),
            KnowledgeQuery(domain="color", concept="navy"),
        ],
    )
    ev_warm, ev_unsup, ev_pair_ok, ev_pair_clash = res_op.evaluations
    assert ev_warm.aesthetic_compatibility.status == SUPPORTED_COMPATIBLE
    assert "operational_palette_set_c02_p1_non_ffo" in ev_warm.aesthetic_compatibility.evidence_notes
    assert ev_unsup.aesthetic_compatibility.status == UNSUPPORTED_KNOWLEDGE
    assert ev_pair_ok.aesthetic_compatibility.status == SUPPORTED_COMPATIBLE
    assert "term-navy.relationships" in ev_pair_ok.aesthetic_compatibility.consumed_knowledge_fields
    assert ev_pair_clash.aesthetic_compatibility.status == SUPPORTED_INCOMPATIBLE


def test_knowledge_counterfactuals_and_unrelated_isolation():
    """Removing or changing FFO knowledge changes the result; unrelated docs do not."""
    ctx = ContextBuilder.build(
        owner=OwnerScope(is_authenticated=True, owner_id="u-d32-cf"),
        preferences={"explicit_style_preferences": {"preferredColors": ["blue"]}},
    )
    navy_cand = FashionCandidateInput(
        candidate_id="c-navy",
        fashion_category="color_palette",
        canonical_id="navy",
        color="navy",
    )

    with_navy = evaluate_fashion_candidates_internal(ctx, [navy_cand])
    assert with_navy.evaluations[0].personal_preference_alignment.status == SUPPORTED_COMPATIBLE
    assert with_navy.evaluations[0].color_evaluation.color_identity_resolution.status == INFORMATION_AVAILABLE

    # Unrelated knowledge only (emerald) -> navy stays UNKNOWN
    with_unrelated = evaluate_fashion_candidates_internal(
        ctx,
        [navy_cand],
        explicit_queries=[KnowledgeQuery(domain="color", concept="emerald")],
    )
    assert with_unrelated.evaluations[0].personal_preference_alignment.status == UNKNOWN
    assert with_unrelated.evaluations[0].color_evaluation.color_identity_resolution.status == UNKNOWN

    # Empty knowledge counterfactual -> UNKNOWN
    empty_combined = CombinedDecisionInput(
        context_result=ctx,
        knowledge_result=KnowledgeResolutionResult(
            decision_task="empty",
            domain="color",
            usage_purpose="decision_evaluation",
            ffo_version="0.1",
            catalog_knowledge_version="1",
            snapshot_digest="",
            items=(),
            trace=(),
        ),
        decision_task="empty",
    )
    without_k = evaluate_fashion_candidates(empty_combined, [navy_cand])
    assert without_k.evaluations[0].personal_preference_alignment.status == UNKNOWN


def test_candidate_specific_material_preserved_over_generic_chelsea_boots():
    """Candidate-specific material ('canvas') must not be overridden by generic term-chelsea-boots ('leather')."""
    ctx = ContextBuilder.build(
        owner=OwnerScope(is_authenticated=True, owner_id="u-d32-mat"),
        preferences={
            "explicit_style_preferences": {"excludedMaterials": ["leather"]},
            "practical_restrictions": "no_leather",
        },
        request_context=None,
    )
    vegan_boots = FashionCandidateInput(
        candidate_id="boots-canvas",
        fashion_category="footwear",
        canonical_id="chelsea-boots",
        material="canvas",
    )
    generic_boots = FashionCandidateInput(
        candidate_id="boots-generic",
        fashion_category="footwear",
        canonical_id="chelsea-boots",
    )
    res = evaluate_fashion_candidates_internal(ctx, [vegan_boots, generic_boots])
    ev_canvas, ev_generic = res.evaluations

    assert ev_canvas.personal_preference_alignment.status != SUPPORTED_INCOMPATIBLE
    assert ev_canvas.practical_suitability.status != SUPPORTED_INCOMPATIBLE
    assert ev_generic.personal_preference_alignment.status == SUPPORTED_INCOMPATIBLE
    assert ev_generic.practical_suitability.status == SUPPORTED_INCOMPATIBLE


def test_skin_appearance_integration_and_non_medical_boundary():
    """Reuse D2.5 SkinAppearanceResult without inventing seasonal or skin-tone tables."""
    ctx = ContextBuilder.build(
        owner=OwnerScope(is_authenticated=True, owner_id="u-d32-skin"),
        style_profile={"skin_tone": "w02", "skin_undertone": "warm"},
    )
    skin_res = evaluate_skin_appearance_internal(ctx)
    navy_cand = FashionCandidateInput(
        candidate_id="c-navy-skin",
        fashion_category="color_palette",
        canonical_id="navy",
        color="navy",
    )
    res = evaluate_fashion_candidates_internal(ctx, [navy_cand], skin_evaluation=skin_res)
    ev = res.evaluations[0]
    assert ev.aesthetic_compatibility.status in (POLICY_BLOCKED, INELIGIBLE_KNOWLEDGE)
    assert ev.color_evaluation.skin_color_relationship.status in (POLICY_BLOCKED, INELIGIBLE_KNOWLEDGE)
    assert "d2_5_skin_evaluation.skin_color_relationship" in ev.trace.d2_connections_used


def test_explicit_clear_learning_controls_and_test_only_isolation():
    """Verify explicit clear, learning_controls.enabled=False, and test_only receipt isolation."""
    # Explicit clear: empty preferredColors/dislikedColors must not fall back to legacy
    ctx_cleared = ContextBuilder.build(
        owner=OwnerScope(is_authenticated=True, owner_id="u-d32-clr"),
        preferences={
            "preferredColors": ["navy"],
            "explicit_style_preferences": {"preferredColors": [], "dislikedColors": []},
        },
        learning_controls=LearningControls(enabled=False),
    )
    navy_cand = FashionCandidateInput(
        candidate_id="c-navy",
        fashion_category="color_palette",
        canonical_id="navy",
        color="navy",
    )
    res_clr = evaluate_fashion_candidates_internal(ctx_cleared, [navy_cand])
    ev_clr = res_clr.evaluations[0]
    assert ev_clr.personal_preference_alignment.status == UNKNOWN
    assert "explicit_color_preferences_cleared" in ev_clr.personal_preference_alignment.reasons

    # Test-only receipt isolation: customer_eligible must remain False
    bundle = ReceiptBundleResult(
        bundle_status="verified",
        is_trusted=True,
        test_only=True,
        approvals={"term-navy": object()},  # type: ignore[dict-item]
        diagnostics=(),
        bundle_digest="test-digest",
    )
    res_test = evaluate_fashion_candidates_internal(
        ctx_cleared,
        [navy_cand],
        receipt_bundles_by_domain={"color": bundle},
        allow_test_only=True,
        isolated_inspection=True,
    )
    assert res_test.evaluations[0].classification == "isolated_test_only"
    assert res_test.evaluations[0].customer_eligible is False


def test_product_wardrobe_outfit_reusability_parity_and_corpus_integrity():
    """Verify product, wardrobe, and outfit reuse, legacy parity, dormant gates, and corpus digest."""
    owner = OwnerScope(
        is_authenticated=True,
        owner_id=str(UUID("aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa")),
    )
    now = datetime(2026, 9, 21, tzinfo=timezone.utc)
    product = CatalogProductRecord(
        id=UUID("11111111-1111-1111-1111-111111111111"),
        title="Burgundy Silk Shirt",
        category="tops",
        subcategory="oxford shirt",
        brand="Atelier",
        price=1500.0,
        currency="INR",
        attributes={"color": "burgundy", "material": "silk"},
        created_at=now,
    )
    wardrobe_item = WardrobeItemRecord(
        id=uuid4(),
        user_id=UUID("aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa"),
        name="Navy Trousers",
        category="bottoms",
        color="navy",
        material="cotton",
        is_favorite=True,
        image_ref=None,
        created_at=now,
        updated_at=now,
    )
    ctx = ContextBuilder.build(
        owner=owner,
        preferences={"explicit_style_preferences": {"preferredColors": ["wine"]}},
    )
    prod_cand = build_fashion_candidate_from_product(product, fashion_category="garment")
    ward_cand = build_fashion_candidate_from_wardrobe_item(
        wardrobe_item, owner=owner, fashion_category="garment"
    )
    res = evaluate_fashion_candidates_internal(ctx, [prod_cand, ward_cand])
    assert len(res.evaluations) == 2
    # wine (preferred) -> burgundy (product color) via alias-wine!
    assert res.evaluations[0].personal_preference_alignment.status == SUPPORTED_COMPATIBLE
    assert res.evaluations[0].color_evaluation.preference_match_kind == "alias"
    for ev in res.evaluations:
        assert ev.customer_eligible is False
        for dim in ev.as_dimension_map().values():
            assert dim.status in VALID_DIMENSION_STATUSES

    # Legacy product & outfit parity untouched
    prod_eval = score_product_candidate(
        product,
        prod_cand.ffo_bridge_result,
        UserPersonalizationContext(
            preferences=normalize_preferences({"preferred_colors": ["burgundy"]}),
        ),
    )
    assert prod_eval.total_score > 0.0
    look = evaluate_look_compatibility(
        {
            "top": LookItem(
                item_id=product.id,
                source="catalog",
                title=product.title,
                category="tops",
                color="burgundy",
                material="silk",
            ),
            "bottom": LookItem(
                item_id=wardrobe_item.id,
                source="wardrobe",
                title=wardrobe_item.name,
                category="bottoms",
                color="navy",
                material="cotton",
            ),
        }
    )
    assert look.color_harmony > 0.0

    # K8-K14 gates remain dormant
    dormancy = inspect_guidance_gate_dormancy()
    assert len(dormancy) == 7
    assert all(not g.active and g.reason == "dormant_fail_closed" for g in dormancy)

    # Authoritative corpus intact
    docs = corpus.load_documents()
    assert len(docs) == 489
    assert sum(1 for d in docs if d["status"] == "published") == 66
    assert sum(1 for d in docs if d["status"] == "reviewed") == 9
    assert sum(1 for d in docs if d["status"] == "draft") == 414
