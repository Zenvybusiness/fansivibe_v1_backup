"""Focused verification suite for Module 4 D4.3 — Personal Preferences and Style Identity Intelligence."""

from __future__ import annotations

import ast
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from uuid import UUID, uuid4

import pytest

from app.application.combined_appearance_evaluation import evaluate_combined_appearance_internal
from app.application.fashion_evaluation import evaluate_fashion_candidates_internal
from app.application.knowledge_gates import inspect_guidance_gate_dormancy
from app.application.knowledge_resolution import resolve_domain_knowledge
from app.application.personalization_evaluation import evaluate_personalization_internal
from app.data.ffo.corpus import load_documents
from app.data.ffo import corpus as ffo_corpus
from app.data.ffo.approval_receipt_authoring import attest_approval_bundle
from app.data.ffo.approval_receipts import verify_receipt_bundle_data
from app.domain.learning_controls import LearningControls
from app.domain.ports.repositories import SavedLookRecord, WardrobeItemRecord
from app.domain.services.appearance_evaluation import (
    CONFLICTING_INFORMATION,
    INFORMATION_AVAILABLE,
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
from app.domain.services.fashion_evaluation import (
    FashionCandidateInput,
    OutfitComponentInput,
)
from app.domain.services.grooming_consumer import evaluate_grooming_from_combined_input
from app.domain.services.hairstyle_consumer import evaluate_hairstyle_from_combined_input
from app.domain.services.knowledge_resolver import KnowledgeQuery
from app.domain.services.look_feed_consumer import evaluate_look_feed_from_combined_input
from app.domain.services.outfit_consumer import evaluate_outfit_from_combined_input
from app.domain.services.personalization_evaluation import (
    PersonalizationCandidateInput,
    StyleIdentityIntelligence,
    evaluate_personalization,
)
from app.domain.services.product_consumer import evaluate_product_personalization_from_combined_input
from app.infrastructure.external.knowledge import CatalogKnowledgeSource

_NOW = datetime(2026, 12, 10, 12, 0, tzinfo=timezone.utc)
_CUTOFF = datetime(2026, 12, 5, 12, 0, tzinfo=timezone.utc)
_BEFORE_CUTOFF = datetime(2026, 12, 1, 12, 0, tzinfo=timezone.utc)
_AFTER_CUTOFF = datetime(2026, 12, 8, 12, 0, tzinfo=timezone.utc)
_OWNER_ID = str(uuid4())
_OTHER_OWNER_ID = str(uuid4())


def _build_ctx(
    *,
    is_authenticated: bool = True,
    owner_id: str | None = _OWNER_ID,
    preferences: dict | None = None,
    style_profile: dict | None = None,
    request_context: RequestContext | None = None,
    learning_controls: LearningControls | None = None,
    saved_look_ids: list[str] | None = None,
    attribute_history_enabled: bool = False,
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
        style_profile=style_profile,
        request_context=request_context,
        learning_controls=learning_controls,
        preferred_look_ids=prefs.get("preferredLookIds", ()),
        excluded_look_ids=prefs.get("excludedLookIds", ()),
        saved_look_ids=saved_look_ids,
        attribute_history_enabled=attribute_history_enabled,
        evaluation_time=_NOW,
    )


def _resolve_knowledge(ctx, domain: str, queries: list[KnowledgeQuery]):
    return resolve_domain_knowledge(
        ctx,
        decision_task=f"d4_3_test:{domain}",
        domain=domain,
        queries=queries,
        operational_source=CatalogKnowledgeSource(),
    ).knowledge_result


def _resolve_isolated_explanation_knowledge(
    ctx, domain: str, queries: list[KnowledgeQuery], doc_ids: set[str]
):
    """Use exact-purpose synthetic receipts for internal semantic test evidence only."""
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
    return resolve_domain_knowledge(
        ctx,
        decision_task=f"d4_3_test:{domain}:isolated_explanation",
        domain=domain,
        queries=[
            KnowledgeQuery(
                domain=q.domain,
                entity_kind=q.entity_kind,
                concept=q.concept,
                usage_purpose="explanation",
            )
            for q in queries
        ],
        corpus_documents=docs,
        receipt_bundle=bundle,
        allow_test_only=True,
        isolated_inspection=True,
        expected_corpus_digest=ffo_corpus.content_digest(docs),
        usage_purpose="explanation",
        operational_source=CatalogKnowledgeSource(),
    ).knowledge_result


def test_d43_pure_domain_ast_boundary():
    """Verify personalization_evaluation.py and D3 modules remain pure-domain."""
    forbidden_prefixes = (
        "fastapi",
        "sqlalchemy",
        "httpx",
        "requests",
        "app.application",
        "app.infrastructure",
        "app.api",
    )
    base = Path(__file__).resolve().parents[1] / "app" / "domain" / "services"
    for fname in (
        "personalization_evaluation.py",
        "aesthetic_evaluation.py",
        "outfit_evaluation.py",
    ):
        tree = ast.parse((base / fname).read_text())
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    assert not alias.name.startswith(forbidden_prefixes), f"{fname}: {alias.name}"
            elif isinstance(node, ast.ImportFrom) and node.module:
                assert not node.module.startswith(forbidden_prefixes), f"{fname}: {node.module}"


def test_d43_exact_equivalent_and_broad_semantic_preference_alignment():
    """Verify exact, equivalent alias, broad color-family, and knowledge counterfactuals."""
    base_ctx = _build_ctx()
    color_k = _resolve_isolated_explanation_knowledge(
        base_ctx,
        "color",
        [
            KnowledgeQuery(domain="color", entity_kind="color", concept="navy"),
            KnowledgeQuery(domain="color", entity_kind="color", concept="wine"),
            KnowledgeQuery(domain="color", entity_kind="color", concept="burgundy"),
            KnowledgeQuery(domain="color", entity_kind="color", concept="blue"),
        ],
        {"alias-wine", "term-burgundy", "term-navy"},
    )
    assert color_k.test_only_authorization is True
    assert all(not item.eligibility.customer_eligible for item in color_k.items)
    assert all(not item.eligibility.rankable for item in color_k.items)

    # 1. Exact color match
    ctx_exact = _build_ctx(
        preferences={"explicit_style_preferences": {"preferredColors": ["navy"]}},
    )
    res_exact = evaluate_personalization_internal(
        context_result=ctx_exact,
        candidate=PersonalizationCandidateInput(
            candidate_id="c-navy", candidate_kind="garment", colors=("navy",)
        ),
        knowledge_result=color_k,
    )
    assert res_exact.explicit_preference_alignment.status == SUPPORTED_COMPATIBLE
    assert "exact_preferred_color" in res_exact.explicit_preference_alignment.reasons
    assert "broad_family_preferred_color" not in res_exact.explicit_preference_alignment.reasons

    # 2. Equivalent alias match (wine -> burgundy via alias-wine)
    ctx_alias = _build_ctx(
        preferences={"explicit_style_preferences": {"preferredColors": ["burgundy"]}},
    )
    res_alias = evaluate_personalization_internal(
        context_result=ctx_alias,
        candidate=PersonalizationCandidateInput(
            candidate_id="c-wine", candidate_kind="garment", colors=("wine",)
        ),
        knowledge_result=color_k,
    )
    assert res_alias.explicit_preference_alignment.status == SUPPORTED_COMPATIBLE
    assert "alias_preferred_color" in res_alias.explicit_preference_alignment.reasons

    # 3. Broad color-family match (navy -> blue via term-navy.semantic_family)
    ctx_family = _build_ctx(
        preferences={"explicit_style_preferences": {"preferredColors": ["blue"]}},
    )
    res_family_with_k = evaluate_personalization_internal(
        context_result=ctx_family,
        candidate=PersonalizationCandidateInput(
            candidate_id="c-navy", candidate_kind="garment", colors=("navy",)
        ),
        knowledge_result=color_k,
    )
    assert res_family_with_k.explicit_preference_alignment.status == SUPPORTED_COMPATIBLE
    assert "broad_family_preferred_color" in res_family_with_k.explicit_preference_alignment.reasons
    assert "broad_color_family_match" in res_family_with_k.explicit_preference_alignment.evidence_notes
    assert "exact_preferred_color" not in res_family_with_k.explicit_preference_alignment.reasons

    # Counterfactual: without color-family knowledge, navy does NOT match "blue"
    res_family_no_k = evaluate_personalization_internal(
        context_result=ctx_family,
        candidate=PersonalizationCandidateInput(
            candidate_id="c-navy", candidate_kind="garment", colors=("navy",)
        ),
        knowledge_result=None,
    )
    assert res_family_no_k.explicit_preference_alignment.status == INFORMATION_AVAILABLE
    assert "broad_family_preferred_color" not in res_family_no_k.explicit_preference_alignment.reasons

    # 4. Exact dislike overrides broad family preference (POL-19)
    ctx_conflict_family = _build_ctx(
        preferences={
            "explicit_style_preferences": {
                "preferredColors": ["blue"],
                "dislikedColors": ["navy"],
            }
        },
    )
    res_dislike_wins = evaluate_personalization_internal(
        context_result=ctx_conflict_family,
        candidate=PersonalizationCandidateInput(
            candidate_id="c-navy", candidate_kind="garment", colors=("navy",)
        ),
        knowledge_result=color_k,
    )
    assert res_dislike_wins.explicit_preference_alignment.status == SUPPORTED_CONSTRAINT
    assert "disliked_exact_color" in res_dislike_wins.explicit_preference_alignment.reasons

    # 5. Duplicate preference evaluation prevention: same color + color_families passed
    res_dedup = evaluate_personalization_internal(
        context_result=ctx_family,
        candidate=PersonalizationCandidateInput(
            candidate_id="c-navy-dup",
            candidate_kind="garment",
            colors=("navy", "navy"),
            color_families=("blue", "blue"),
        ),
        knowledge_result=color_k,
    )
    assert res_dedup.explicit_preference_alignment.reasons.count("broad_family_preferred_color") == 1
    assert (
        res_dedup.explicit_preference_alignment.consumed_personal_fields.count(
            "preferences.explicit_style_preferences.preferred_colors"
        )
        == 1
    )


def test_d43_style_identity_vs_aesthetic_compatibility_and_non_inference():
    """Verify style identity, aesthetic aliases, non-inference from single signal, & no scores."""
    base_ctx = _build_ctx()
    aes_k = _resolve_isolated_explanation_knowledge(
        base_ctx,
        "aesthetic",
        [
            KnowledgeQuery(domain="aesthetic", entity_kind="aesthetic", concept="quiet-luxury"),
            KnowledgeQuery(domain="aesthetic", entity_kind="aesthetic", concept="quiet-luxury-style"),
            KnowledgeQuery(domain="aesthetic", entity_kind="aesthetic", concept="minimalist"),
            KnowledgeQuery(domain="aesthetic", entity_kind="aesthetic", concept="streetwear"),
            KnowledgeQuery(domain="aesthetic", entity_kind="aesthetic", concept="y2k"),
            KnowledgeQuery(domain="aesthetic", entity_kind="aesthetic", concept="y2k-fashion"),
        ],
        {
            "term-quiet-luxury",
            "alias-quiet-luxury-style",
            "term-minimalist",
            "term-streetwear",
            "term-y2k",
            "alias-y2k-fashion",
        },
    )
    assert aes_k.test_only_authorization is True
    assert all(not item.eligibility.customer_eligible for item in aes_k.items)
    assert all(not item.eligibility.rankable for item in aes_k.items)

    # 1. Alias resolution (quiet-luxury-style -> quiet-luxury) + single saved look non-inference
    ctx = _build_ctx(
        style_profile={"style_type": "street_style"},  # operational vibe -> streetwear
        preferences={
            "explicit_style_preferences": {
                "preferredAesthetics": ["quiet-luxury-style"],
                "dislikedAesthetics": ["y2k-fashion"],
            },
        },
        saved_look_ids=["look-only-one"],
    )
    res = evaluate_personalization_internal(
        context_result=ctx,
        candidate=PersonalizationCandidateInput(
            candidate_id="c-ql",
            candidate_kind="aesthetic",
            aesthetics=("quiet-luxury",),
            aesthetic_characteristics_supported=False,
            outfit_aesthetic_compatible=False,
        ),
        knowledge_result=aes_k,
    )
    assert isinstance(res.style_identity, StyleIdentityIntelligence)
    assert res.style_identity.explicit_style_type == "street_style"
    assert res.style_identity.resolved_style_vibe == "streetwear"
    assert res.style_identity.style_identity_alignment == "exact_or_alias"
    assert "quiet-luxury" in res.style_identity.candidate_resolved_aesthetic_ids
    # Single saved look must NOT infer style identity
    assert res.style_identity.inferred_style_signals == ()
    assert "single_saved_look_does_not_establish_style_identity" in res.explicit_preference_alignment.evidence_notes
    # Unsupported aesthetic characteristics / outfit incompatibility preserved separately
    assert res.style_identity.candidate_aesthetic_characteristics_supported is False
    assert res.style_identity.candidate_outfit_aesthetic_compatible is False
    assert "candidate_aesthetic_characteristics_unsupported" in res.explicit_preference_alignment.evidence_notes
    assert "preferred_aesthetic_does_not_establish_outfit_compatibility" in res.explicit_preference_alignment.evidence_notes
    # No numerical style-identity scores
    assert not hasattr(res.style_identity, "score")

    # 2. Disliked aesthetic alias (y2k-fashion -> y2k)
    res_dis = evaluate_personalization_internal(
        context_result=ctx,
        candidate=PersonalizationCandidateInput(
            candidate_id="c-y2k", candidate_kind="aesthetic", aesthetics=("y2k",)
        ),
        knowledge_result=aes_k,
    )
    assert res_dis.explicit_preference_alignment.status == SUPPORTED_CONSTRAINT
    assert res_dis.style_identity.style_identity_alignment == "disliked"

    # 3. Operational vibe mapping from style_type (street_style -> streetwear)
    res_vibe = evaluate_personalization_internal(
        context_result=ctx,
        candidate=PersonalizationCandidateInput(
            candidate_id="c-street", candidate_kind="aesthetic", aesthetics=("streetwear",)
        ),
        knowledge_result=aes_k,
    )
    assert res_vibe.explicit_preference_alignment.status == SUPPORTED_COMPATIBLE
    assert res_vibe.style_identity.style_identity_alignment == "vibe_mapping_non_authoritative"
    assert "operational_vibe_mapping_non_authoritative" in res_vibe.style_identity.limitations


def test_d43_appearance_hairstyle_beard_and_general_grooming_isolation():
    """Verify D2 hairstyle/beard preferences and general grooming isolation from beard prefs."""
    # Beard journey: requested_beard_style matches beard candidate
    ctx_beard = _build_ctx(
        preferences={
            "preferredLookIds": ["textured_quiff"],
            "excludedLookIds": ["full_beard"],
        }
    )
    res_beard = evaluate_personalization_internal(
        context_result=ctx_beard,
        candidate=PersonalizationCandidateInput(
            candidate_id="classic_stubble",
            candidate_kind="beard",
            look_id="classic_stubble",
            grooming_journey="beard",
        ),
        requested_beard_style="stubble",
    )
    assert res_beard.explicit_preference_alignment.status == SUPPORTED_COMPATIBLE
    assert "requested_beard_style_match" in res_beard.explicit_preference_alignment.reasons

    # General grooming journey: must NOT consume requested_beard_style
    res_grooming = evaluate_personalization_internal(
        context_result=ctx_beard,
        candidate=PersonalizationCandidateInput(
            candidate_id="classic_stubble",
            candidate_kind="grooming",
            look_id="classic_stubble",
            grooming_journey="grooming",
        ),
        requested_beard_style="stubble",
    )
    assert "requested_beard_style_match" not in res_grooming.explicit_preference_alignment.reasons
    assert "request.requested_beard_style" not in res_grooming.explicit_preference_alignment.consumed_personal_fields
    assert (
        "general_grooming_isolated_from_beard_preferences"
        in res_grooming.explicit_preference_alignment.evidence_notes
    )

    # Combined D2 appearance integration passes hairstyle/grooming candidates to personalization
    d2_res = evaluate_combined_appearance_internal(
        ctx_beard,
        request=CombinedAppearanceRequest(
            decision_task="d4_3_d2_appearance",
            include_hairstyle=True,
            hairstyle_candidate_ids=("textured_quiff",),
            include_grooming=True,
            beard_candidate_ids=("full_beard",),
            grooming_journey="beard",
            requested_beard_style="",
        ),
    )
    assert d2_res.personalization_evaluation is not None
    # textured_quiff is preferred AND full_beard is excluded -> CONFLICTING_INFORMATION
    assert d2_res.personalization_evaluation.explicit_preference_alignment.status == CONFLICTING_INFORMATION
    assert d2_res.personalization_evaluation.exclusions_and_boundaries.status == SUPPORTED_INCOMPATIBLE


def test_d43_fashion_material_fit_and_complete_outfit_boundaries():
    """Verify garment/footwear/accessory prefs, material & fit boundaries, and partial outfit guard."""
    # 1. Generic material association never proves verified composition; preferred fit never proves physical fit
    ctx = _build_ctx(
        preferences={
            "explicit_style_preferences": {
                "preferredMaterials": ["cotton"],
                "excludedMaterials": ["wool"],
            },
            "preferred_fits": ["slim"],
            "preferred_patterns": ["solid"],
            "preferred_garment_categories": ["outerwear"],
        }
    )
    res_generic = evaluate_personalization_internal(
        context_result=ctx,
        candidate=PersonalizationCandidateInput(
            candidate_id="denim-jacket",
            candidate_kind="garment",
            garment_category="outerwear",
            materials=("cotton",),
            material_composition_verified=False,
            generic_associated_materials=("cotton",),
            fits=("slim",),
            patterns=("solid",),
        ),
    )
    assert "preferred_material" not in res_generic.explicit_preference_alignment.reasons
    assert (
        "generic_material_association_not_verified_composition"
        in res_generic.explicit_preference_alignment.evidence_notes
    )
    assert "preferred_fit" in res_generic.explicit_preference_alignment.reasons
    assert (
        "preferred_fit_does_not_establish_physical_fit"
        in res_generic.explicit_preference_alignment.evidence_notes
    )

    # 2. Complete outfit preference alignment: 1 preferred component + 1 unknown component != SUPPORTED_COMPATIBLE
    outfit_ctx = _build_ctx(
        preferences={"explicit_style_preferences": {"preferredColors": ["navy"]}},
    )
    partial_outfit = FashionCandidateInput(
        candidate_id="outfit-partial-pref",
        fashion_category="outfit",
        source_kind="outfit_combination",
        outfit_components=(
            OutfitComponentInput(
                component_id="top-1",
                slot="top",
                source_kind="catalog_product",
                category="top",
                color="navy",
            ),
            OutfitComponentInput(
                component_id="bottom-1",
                slot="bottom",
                source_kind="catalog_product",
                category="bottom",
                color="beige",
            ),
        ),
    )
    d3_out = evaluate_fashion_candidates_internal(outfit_ctx, [partial_outfit])
    ev = d3_out.evaluations[0]
    assert ev.outfit_evaluation is not None
    assert ev.outfit_evaluation.personal_outfit_preference_alignment.status == INFORMATION_AVAILABLE
    assert (
        "partial_component_preference_alignment_only"
        in ev.outfit_evaluation.personal_outfit_preference_alignment.reasons
    )
    assert ev.personalization_evaluation is not None
    assert ev.personalization_evaluation.explicit_preference_alignment.status == INFORMATION_AVAILABLE


def test_d43_corrections_clears_learning_controls_isolation_and_counterfactuals():
    """Verify corrections, clears, disabled learning/cutoff, guest isolation, and counterfactuals."""
    # 1. Explicit clear does not revive legacy value; counterfactual restores match when set
    ctx_cleared = _build_ctx(
        preferences={
            "explicit_style_preferences": {"preferredColors": []},
            "preferredColors": ["navy"],  # legacy key must NOT revive
        },
    )
    res_cleared = evaluate_personalization_internal(
        context_result=ctx_cleared,
        candidate=PersonalizationCandidateInput(
            candidate_id="c-navy", candidate_kind="garment", colors=("navy",)
        ),
    )
    assert "preferred_colors" in res_cleared.cleared_fields
    assert res_cleared.explicit_preference_alignment.status == NOT_EVALUATED

    # Counterfactual: explicit correction sets preferredColors -> ["navy"]
    ctx_corrected = _build_ctx(
        preferences={"explicit_style_preferences": {"preferredColors": ["navy"]}},
    )
    res_corrected = evaluate_personalization_internal(
        context_result=ctx_corrected,
        candidate=PersonalizationCandidateInput(
            candidate_id="c-navy", candidate_kind="garment", colors=("navy",)
        ),
    )
    assert res_corrected.explicit_preference_alignment.status == SUPPORTED_COMPATIBLE

    # 2. Disabled learning & cutoff: blocks inferred style signals, protects explicit preferences
    ctx_disabled = _build_ctx(
        preferences={"explicit_style_preferences": {"preferredColors": ["navy"]}},
        learning_controls=LearningControls(enabled=False),
        saved_look_ids=["look-1", "look-2"],
    )
    res_disabled = evaluate_personalization_internal(
        context_result=ctx_disabled,
        candidate=PersonalizationCandidateInput(
            candidate_id="c-navy", candidate_kind="garment", colors=("navy",)
        ),
    )
    assert res_disabled.behavioral_learning_applicability.status == POLICY_BLOCKED
    assert res_disabled.style_identity.inferred_style_signals == ()
    assert res_disabled.explicit_preference_alignment.status == SUPPORTED_COMPATIBLE

    # Cutoff excludes before-cutoff & undated saved looks
    ctx_cutoff = _build_ctx(
        learning_controls=LearningControls(enabled=True, cutoff=_CUTOFF),
        saved_look_ids=["look-undated"],
    )
    res_cutoff = evaluate_personalization_internal(
        context_result=ctx_cutoff,
        saved_look_records=[
            SavedLookRecord(
                id=uuid4(),
                look_id="look-old",
                title="Old",
                snapshot={},
                source_run_id=None,
                created_at=_BEFORE_CUTOFF,
            ),
            SavedLookRecord(
                id=uuid4(),
                look_id="look-new",
                title="New",
                snapshot={},
                source_run_id=None,
                created_at=_AFTER_CUTOFF,
            ),
        ],
    )
    assert res_cutoff.personal_input.eligible_saved_look_ids == ("look-new",)
    assert "look-old" in res_cutoff.personal_input.excluded_saved_look_ids

    # 3. Guest isolation
    ctx_guest = _build_ctx(is_authenticated=False)
    with pytest.raises(OwnerIsolationError):
        evaluate_personalization_internal(
            context_result=ctx_guest,
            wardrobe_items=[
                WardrobeItemRecord(
                    id=uuid4(),
                    user_id=UUID(_OTHER_OWNER_ID),
                    name="Navy Top",
                    category="top",
                    color="navy",
                    material="cotton",
                    is_favorite=False,
                    image_ref="img://navy-top",
                    created_at=_NOW,
                    updated_at=_NOW,
                )
            ],
        )


def test_d43_consumer_parity_dormant_gates_and_corpus_integrity():
    """Verify 6-consumer parity, dormant K8-K14 gates, and 489-doc authoritative corpus."""
    ctx = _build_ctx(
        preferences={"explicit_style_preferences": {"preferredColors": ["navy"]}},
    )
    source = CatalogKnowledgeSource()
    combined = resolve_domain_knowledge(
        ctx,
        decision_task="d43_parity",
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

    gate_statuses = inspect_guidance_gate_dormancy()
    assert len(gate_statuses) == 7
    for gate in gate_statuses:
        assert gate.active is False
        assert gate.reason == "dormant_fail_closed"

    docs = load_documents()
    assert len(docs) == 489
