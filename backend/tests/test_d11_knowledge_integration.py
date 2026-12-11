"""D11: Knowledge and Decision Engine integration, counterfactuals, and persisted verification."""

from __future__ import annotations

from copy import deepcopy
from dataclasses import replace
from datetime import datetime, timezone
from uuid import uuid4

import pytest

from app.application.decision_composition import build_shared_decision_session
from app.application.explanation_intelligence import explain_outfits_internal, explain_products_internal
from app.application.knowledge_gates import inspect_guidance_gate_dormancy
from app.application.knowledge_resolution import resolve_domain_knowledge
from app.application.recommendation_intelligence import (
    RetrieveProductCandidates,
    evaluate_product_recommendations_internal,
    recommend_outfits_internal,
)
from app.data.ffo import corpus, list_schemas
from app.data.ffo.approval_receipts import (
    ApprovalReceipt,
    ClaimReviewBinding,
    ReceiptBundleResult,
    ReleaseDecision,
    ReviewDecision,
    SourceBinding,
    UsageDecision,
)
from app.domain.learning_controls import LearningControls
from app.domain.services.appearance_evaluation import POLICY_BLOCKED, SUPPORTED_COMPATIBLE, UNKNOWN
from app.domain.services.color_evaluation import evaluate_color_preference_alignment, resolve_color_identities
from app.domain.services.context_builder import ContextBuilder
from app.domain.services.decision_context import KnowledgeMetadataSnapshot, OwnerScope, RequestContext
from app.domain.services.fashion_evaluation import FashionCandidateInput, evaluate_fashion_candidates
from app.domain.services.garment_evaluation import evaluate_garment_candidate
from app.domain.services.knowledge_resolver import (
    KnowledgeQuery,
    KnowledgeResolver,
    TrustedKnowledgeAuthorization,
)
from app.domain.services.material_evaluation import resolve_material_composition
from app.domain.style_preferences import STORAGE_KEY
from app.infrastructure.db.models import UserState, Users
from app.infrastructure.db.repositories import UserStateRepositorySQL
from app.infrastructure.external.knowledge import CatalogKnowledgeSource
from tests.test_explanation_intelligence import _catalog
from tests.test_recommendation_intelligence import Catalog, product

NOW = datetime(2026, 12, 10, 12, 0, tzinfo=timezone.utc)


def _published_digest_for(docs: list[dict]) -> str:
    return corpus.content_digest([d for d in docs if d.get("status") == "published"])


def test_d11_corpus_baseline_and_production_safeguards() -> None:
    docs = corpus.load_documents()
    published = [d for d in docs if d.get("status") == "published"]
    reviewed = [d for d in docs if d.get("status") == "reviewed"]
    draft = [d for d in docs if d.get("status") == "draft"]

    assert len(docs) == 489
    assert len(published) == 66
    assert len(reviewed) == 9
    assert len(draft) == 414
    assert len(list_schemas()) == 28
    assert sum(len(d.get("claims", [])) for d in docs) == 431

    assert _published_digest_for(docs) == (
        "88bbc3eaf39acd884c823d75912418d4fed3846ae1b9eb6054661c2bee3e8083"
    )
    assert corpus.content_digest(docs) == (
        "6836d8e7ac7ea78615930631030bc3f533e770b1a2afcc81993f45ec21fc9b98"
    )

    # Zero published docs in appearance/context/trend/outfit domains; all claims remain draft.
    published_kinds = {d.get("entity_kind") for d in published}
    for unpub_kind in ("face", "hair", "grooming", "occasion", "climate", "outfit", "trend", "user_style"):
        assert unpub_kind not in published_kinds
    assert all(len(d.get("claims", [])) == 0 for d in published + reviewed)

    gates = inspect_guidance_gate_dormancy()
    assert len(gates) == 7
    assert all(not g.active and g.reason == "dormant_fail_closed" for g in gates)


def test_d11_canonical_identity_alias_and_relationship_preservation() -> None:
    docs = corpus.load_documents()
    idx = corpus.build_index(docs)
    digest = corpus.content_digest(docs)
    ctx = ContextBuilder.build(evaluation_time=NOW)
    src = CatalogKnowledgeSource()

    queries = (
        KnowledgeQuery(domain="color", concept="navy"),
        KnowledgeQuery(domain="color", concept="wine"),
        KnowledgeQuery(domain="aesthetic", concept="quiet luxury style"),
        KnowledgeQuery(domain="garment", concept="baggy jeans"),
        KnowledgeQuery(domain="accessory", concept="tote bag"),
        KnowledgeQuery(domain="hair", catalog_code="textured_quiff"),
        KnowledgeQuery(domain="grooming", catalog_code="classic_stubble"),
        KnowledgeQuery(domain="garment", concept="unknown_concept_d11"),
    )
    res = KnowledgeResolver.resolve(
        ctx,
        decision_task="d11_identity_check",
        queries=queries,
        corpus_index=idx,
        operational_source=src,
        snapshot_digest=digest,
        evaluation_time=NOW,
    )
    by_q = {item.requested_concept: item for item in res.items}

    assert by_q["navy"].identity.resolution_kind == "exact"
    assert by_q["navy"].identity.canonical_id == "navy"
    assert by_q["navy"].doc_id == "term-navy"

    assert by_q["wine"].identity.resolution_kind == "equivalent"
    assert by_q["wine"].identity.canonical_id == "burgundy"
    assert by_q["wine"].doc_id == "term-burgundy"

    assert by_q["quiet luxury style"].identity.resolution_kind == "equivalent"
    assert by_q["quiet luxury style"].identity.canonical_id == "quiet-luxury"

    # Related / narrower concepts do not collapse into exact equivalence.
    assert by_q["baggy jeans"].identity.resolution_kind == "related"
    assert by_q["baggy jeans"].identity.mapping_kind == "related"
    assert by_q["baggy jeans"].identity.canonical_id == "wide_leg_jeans"

    assert by_q["tote bag"].identity.resolution_kind == "narrower"
    assert by_q["tote bag"].identity.mapping_kind == "narrower"
    assert by_q["tote bag"].identity.canonical_id == "canvas-tote"

    assert by_q["textured_quiff"].identity.resolution_kind == "operational_mapping"
    assert by_q["textured_quiff"].doc_id is None
    assert by_q["classic_stubble"].identity.resolution_kind == "operational_mapping"
    assert by_q["classic_stubble"].doc_id is None

    assert by_q["unknown_concept_d11"].resolution_status == "unresolved"
    assert by_q["unknown_concept_d11"].eligibility.eligible is False


def test_d11_knowledge_lifecycle_evidence_and_authorization_boundaries() -> None:
    docs = corpus.load_documents()
    # Caller-provided KnowledgeMetadataSnapshot cannot activate authorization.
    ctx = ContextBuilder.build(
        knowledge=KnowledgeMetadataSnapshot(
            catalog_knowledge_version="1.0",
            corpus_digest="f" * 64,
            published_only_enforced=True,
            customer_guidance_eligible=True,
            receipt_verified=True,
        ),
        evaluation_time=NOW,
    )

    # Draft & reviewed docs remain ineligible for decision_evaluation.
    draft_res = resolve_domain_knowledge(
        ctx,
        decision_task="d11_draft_check",
        domain="hair",
        queries=(KnowledgeQuery(domain="hair", concept="hair-textured-quiff"),),
        corpus_documents=docs,
    )
    assert draft_res.knowledge_result.items[0].lifecycle_status == "draft"
    assert draft_res.knowledge_result.items[0].eligibility.eligible is False
    assert draft_res.knowledge_result.items[0].eligibility.reason == "draft_not_eligible"

    reviewed_res = resolve_domain_knowledge(
        ctx,
        decision_task="d11_reviewed_check",
        domain="outfit",
        queries=(KnowledgeQuery(domain="outfit", rule_id="rule-cropped-highrise-legline"),),
        corpus_documents=docs,
    )
    assert reviewed_res.knowledge_result.items[0].lifecycle_status == "reviewed"
    assert reviewed_res.knowledge_result.items[0].eligibility.eligible is False
    assert reviewed_res.knowledge_result.items[0].eligibility.reason == "reviewed_not_published"

    # Null confidence doc remains unassessed / non-rankable.
    null_conf_doc = next(d for d in docs if d.get("provenance", {}).get("confidence") is None)
    assert not corpus.has_numeric_confidence(null_conf_doc)
    assert not corpus.is_rankable(null_conf_doc, corpus.build_index(docs)["by_id"], None)

    # Direct TrustedKnowledgeAuthorization construction without trusted token fails closed.
    forged = TrustedKnowledgeAuthorization(domain="garment", purpose="ranking", gate_active=True)
    idx = corpus.build_index(docs)
    forged_res = KnowledgeResolver.resolve(
        ctx,
        decision_task="d11_forged",
        queries=(KnowledgeQuery(domain="garment", rule_id="rule-fitted-wide-balanced", usage_purpose="ranking"),),
        corpus_index=idx,
        operational_source=CatalogKnowledgeSource(),
        authorization=forged,
        snapshot_digest=corpus.content_digest(docs),
    )
    assert forged_res.items[0].eligibility.gate_active is False
    assert forged_res.items[0].eligibility.customer_eligible is False
    assert forged_res.items[0].eligibility.reason in ("missing_trusted_gate", "unverified_direct_authorization")

    # Test-only receipt bundle isolates customer_eligible=False and rejects wrong digest/purpose.
    rule_doc = next(d for d in docs if d["doc_id"] == "rule-fitted-wide-balanced")
    rule_digest = corpus.content_digest([rule_doc])
    receipt = ApprovalReceipt(
        receipt_id="rcpt-d11-test",
        schema_version=1,
        doc_id="rule-fitted-wide-balanced",
        version=rule_doc["version"],
        purpose="ranking",
        state="active",
        corpus_digest=corpus.content_digest(docs),
        review=ReviewDecision(
            decision="approved",
            digest=rule_digest,
            claims=(
                ClaimReviewBinding(
                    claim_id="c1",
                    k4_reviewer="k4-test",
                    reviewed_at="2026-12-10T00:00:00Z",
                    qualification_ref="qual-1",
                    approval_event="ev-1",
                ),
            ),
        ),
        usage=UsageDecision(
            decision="approved",
            digest=rule_digest,
            actor="k4-test",
            decided_at="2026-12-10T00:00:00Z",
            scope="internal",
            usage_purpose="ranking",
            sources=(SourceBinding(kind="local", reference="term-fitted-top"),),
            approval_event="ev-2",
        ),
        release=ReleaseDecision(
            decision="authorized",
            digest=rule_digest,
            actor="rel-test",
            decided_at="2026-12-10T00:00:00Z",
            approval_event="ev-3",
        ),
    )
    bundle = ReceiptBundleResult(
        bundle_status="verified",
        is_trusted=True,
        bundle_digest=corpus.content_digest(docs),
        test_only=True,
        approvals={"rule-fitted-wide-balanced": receipt},
        diagnostics=(),
    )
    blocked_test_only = resolve_domain_knowledge(
        ctx,
        decision_task="d11_test_only_blocked",
        domain="garment",
        queries=(KnowledgeQuery(domain="garment", rule_id="rule-fitted-wide-balanced", usage_purpose="ranking"),),
        corpus_documents=docs,
        receipt_bundle=bundle,
        allow_test_only=False,
        usage_purpose="ranking",
    )
    assert blocked_test_only.knowledge_result.items[0].eligibility.gate_active is False
    assert blocked_test_only.knowledge_result.items[0].eligibility.customer_eligible is False
    assert blocked_test_only.knowledge_result.items[0].eligibility.reason == "test_only_receipt_outside_isolated_scope"


def test_d11_fashion_and_personalization_knowledge_boundaries() -> None:
    docs = corpus.load_documents()
    ctx = ContextBuilder.build(
        style_profile={
            "body_type": "average",
            "skin_tone": "w02",
            "skin_undertone": "warm",
        },
        preferences={
            STORAGE_KEY: {
                "preferredColors": ["wine"],
                "excludedMaterials": ["wool"],
                "dislikedAesthetics": ["punk"],
                "preferredFits": ["slim-fit"],
            },
            "appearance_goals": "sharper jawline",
        },
        evaluation_time=NOW,
    )

    # Color alias wine -> burgundy resolves to red family via published FFO knowledge.
    kr = resolve_domain_knowledge(
        ctx,
        decision_task="d11_color_eval",
        domain="color",
        queries=(
            KnowledgeQuery(domain="color", concept="burgundy"),
            KnowledgeQuery(domain="color", concept="wine"),
            KnowledgeQuery(domain="color", concept="navy"),
        ),
        corpus_documents=docs,
    ).knowledge_result

    idents = resolve_color_identities(("burgundy", "navy"), kr)
    assert any(i.canonical_id == "burgundy" and i.semantic_family == "red" for i in idents)
    assert any(i.canonical_id == "navy" and i.semantic_family == "blue" for i in idents)
    color_pref = evaluate_color_preference_alignment(
        idents,
        preferred_colors=("wine",),
        disliked_colors=(),
        knowledge_result=kr,
    )
    assert color_pref.dimension.status == SUPPORTED_COMPATIBLE

    # Generic MADE_FROM (denim -> cotton) does NOT promote to verified product composition.
    mat_comp = resolve_material_composition(
        source_kind="catalog_product",
        generic_ffo_materials=(("cotton", "rel-denim-made-from-cotton"),),
    )
    assert mat_comp.composition_state == "unknown_composition"
    assert "cotton" not in mat_comp.verified_tokens

    # Size label alone cannot establish physical fit (POL-14).
    garment_eval = evaluate_garment_candidate(
        candidate_id="g1",
        fashion_category="garment",
        source_kind="catalog_product",
        candidate_attrs={
            "subcategory": "oxford-shirt",
            "fit": "slim-fit",
            "size_label": "M",
        },
        clothing_sizes=({"category": "tops", "size": "M"},),
    )
    assert garment_eval.body_and_physical_fit.status == POLICY_BLOCKED
    assert "POL-14" in garment_eval.body_and_physical_fit.policy_blockers

    # Structured/appearance goals remain POLICY_BLOCKED under POL-15.
    combined_input = KnowledgeResolver.build_combined_input(ctx, kr)
    fashion_eval = evaluate_fashion_candidates(
        combined_input,
        (
            FashionCandidateInput(
                candidate_id="g2",
                source_kind="catalog_product",
                fashion_category="garment",
                color="burgundy",
                aesthetic="classic",
            ),
        ),
    ).evaluations[0]
    assert fashion_eval.personalization_evaluation is not None
    assert fashion_eval.personalization_evaluation.goal_alignment.status == POLICY_BLOCKED
    assert "POL-15" in fashion_eval.personalization_evaluation.goal_alignment.policy_blockers


def test_d11_knowledge_counterfactuals_and_persisted_user_decision_flow(db) -> None:
    with db() as session_db:
        user = Users(
            auth_provider="dev",
            auth_subject=f"d11-{uuid4()}",
            display_name="D11 Synthetic User",
        )
        session_db.add(user)
        session_db.flush()
        state = UserState(
            user_id=user.id,
            style_profile={
                "face_shape": "oval",
                "skin_tone": "w02",
                "skin_undertone": "warm",
                "body_type": "average",
                "style_type": "classic",
                "current_hairstyle_id": "textured_quiff",
            },
            preferences={
                STORAGE_KEY: {
                    "preferredColors": ["navy"],
                    "preferredAesthetics": ["classic"],
                }
            },
        )
        session_db.add(state)
        session_db.commit()
        session_db.expire_all()

        # Fresh repository retrieval -> D1 -> D2-D5 -> D6 -> D7 -> D8.
        repo = UserStateRepositorySQL(session_db)
        reloaded = UserStateRepositorySQL(session_db).get_profile(user_id=user.id)
    assert reloaded is not None
    prefs = reloaded.preferences or {}
    session = build_shared_decision_session(
        owner=OwnerScope.authenticated(str(reloaded.user_id)),
        display_name=reloaded.display_name,
        style_profile=reloaded.style_profile,
        preferences=prefs,
        learning_controls=LearningControls.from_preferences(prefs),
        evaluation_time=NOW,
    )

    # Product preference counterfactual using persisted preferredColors=["navy"].
    navy_shirt = product(101, "tops", "navy", "cotton", 60)
    white_shirt = product(102, "tops", "white", "cotton", 50)
    prod_rec = evaluate_product_recommendations_internal(
        session,
        RetrieveProductCandidates(Catalog([white_shirt, navy_shirt])),
        evaluation_time=NOW,
    )
    prod_exp = explain_products_internal(
        session,
        RetrieveProductCandidates(Catalog([white_shirt, navy_shirt])),
        evaluation_time=NOW,
    )
    assert prod_rec.ranked[0].product.id == navy_shirt.id
    top_prod_exp = next(c for c in prod_exp.candidates if c.rank == 1)
    assert top_prod_exp.candidate_id == f"product:{navy_shirt.id}"
    assert any(
        ref.document_id == "term-navy" for ref in top_prod_exp.knowledge_attribution
    )

    # Classic association counterfactual in D6/D7 (style_concept_match 15 -> 7.5).
    plain_top = product(201, "tops", "white", "cotton", 40)
    base_top = product(202, "tops", "white", "cotton", 50)
    classic_top = replace(base_top, attributes={**base_top.attributes, "style_tags": ["classic"]})
    navy_bottom = product(203, "bottoms", "navy", "cotton", 30)

    before_rec = recommend_outfits_internal(
        session,
        _catalog(plain_top, classic_top, navy_bottom),
        target_aesthetic="classic",
        evaluation_time=NOW,
    )
    after_rec = recommend_outfits_internal(
        session,
        _catalog(plain_top, base_top, navy_bottom),
        target_aesthetic="classic",
        evaluation_time=NOW,
    )
    assert before_rec.ranked[0].look.slots["top"].item_id == classic_top.id
    assert after_rec.ranked[0].look.slots["top"].item_id == plain_top.id

    before_exp = explain_outfits_internal(
        session,
        _catalog(plain_top, classic_top, navy_bottom),
        target_aesthetic="classic",
        evaluation_time=NOW,
    )
    after_exp = explain_outfits_internal(
        session,
        _catalog(plain_top, base_top, navy_bottom),
        target_aesthetic="classic",
        evaluation_time=NOW,
    )
    sel_before = next(c for c in before_exp.decisions.candidates if c.rank == 1)
    sel_after = next(c for c in after_exp.decisions.candidates if c.rank == 1)
    assert next(f.contribution for f in sel_before.score.factors if f.name == "style_concept_match") == 15
    assert next(f.contribution for f in sel_after.score.factors if f.name == "style_concept_match") == 7.5
    assert any(
        ref.document_id == "term-classic" and ref.influence == "operational_style_factor"
        for ref in sel_before.knowledge_attribution
    )
    assert all(ref.influence != "operational_style_factor" for ref in sel_after.knowledge_attribution)

    # Unrelated knowledge change does not alter independent color evaluation.
    docs = corpus.load_documents()
    modified_docs = deepcopy(docs)
    for d in modified_docs:
        if d["doc_id"] == "term-wool":
            d["payload"]["family"] = "synthetic"
    kr_orig = resolve_domain_knowledge(
        session.base_context_result,
        decision_task="d11_unrelated_orig",
        domain="color",
        queries=(KnowledgeQuery(domain="color", concept="navy"),),
        corpus_documents=docs,
    ).knowledge_result
    kr_mod = resolve_domain_knowledge(
        session.base_context_result,
        decision_task="d11_unrelated_mod",
        domain="color",
        queries=(KnowledgeQuery(domain="color", concept="navy"),),
        corpus_documents=modified_docs,
    ).knowledge_result
    assert (
        evaluate_color_preference_alignment(
            resolve_color_identities(("navy",), kr_orig),
            preferred_colors=("navy",),
            disliked_colors=(),
            knowledge_result=kr_orig,
        ).dimension.status
        == evaluate_color_preference_alignment(
            resolve_color_identities(("navy",), kr_mod),
            preferred_colors=("navy",),
            disliked_colors=(),
            knowledge_result=kr_mod,
        ).dimension.status
    )
