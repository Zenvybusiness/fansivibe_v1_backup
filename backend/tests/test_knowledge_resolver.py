"""Focused verification for Module 4 D1.3 — Shared Knowledge Resolution & Eligibility."""

from __future__ import annotations

import dataclasses
import json
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path

import pytest

from app.application.knowledge_gates import inspect_guidance_gate_dormancy
from app.application.knowledge_resolution import resolve_domain_knowledge
from app.data import catalog
from app.data.ffo import FFO_VERSION, corpus
from app.data.ffo.approval_receipts import (
    TrustAnchor,
    sign_bundle_for_tests,
    verify_receipt_bundle_data,
)
from app.domain.services.context_builder import ContextBuilder
from app.domain.services.decision_context import KnowledgeMetadataSnapshot, OwnerScope
from app.domain.services.knowledge_resolver import (
    CombinedDecisionInput,
    KnowledgeQuery,
    KnowledgeResolver,
    TrustedKnowledgeAuthorization,
)
from app.domain.value_objects import HairstyleRecommendation
from app.infrastructure.external.knowledge import CatalogKnowledgeSource

ROOT = Path(__file__).resolve().parents[2]
_NOW = datetime(2026, 12, 9, 12, 0, 0, tzinfo=timezone.utc)
_TEST_HMAC_SECRET = b"isolated-test-only-hmac-secret-not-for-production"

_STAGING_BATCHES = (
    ROOT / "docs/validation/knowledge_expansion/pilot/kp2_batch01/staging/932a938a4d95f755",
    ROOT / "docs/validation/knowledge_expansion/pilot/kp2_batch02/staging/de370fcf6137573a",
    ROOT / "docs/validation/knowledge_expansion/pilot/kp2_batch03/staging/ca001a24e54c78b3",
    ROOT / "docs/validation/knowledge_expansion/pilot/kp5/staging_A/5855f391319b9591",
    ROOT / "docs/validation/knowledge_expansion/pilot/kp5/staging_B/4a47eb0c50985288",
)


@pytest.fixture(scope="module")
def authoritative_corpus():
    docs = corpus.load_documents()
    return docs, corpus.build_index(docs), corpus.content_digest(docs)


def _guest_context(metadata: KnowledgeMetadataSnapshot | None = None):
    return ContextBuilder.build(
        owner=OwnerScope.guest(),
        knowledge=metadata or KnowledgeMetadataSnapshot(
            catalog_knowledge_version=catalog.KNOWLEDGE_VERSION,
            ffo_version=FFO_VERSION,
        ),
        evaluation_time=_NOW,
    )


def _synthetic_rule_and_bundle(
    *, state: str = "active", purpose: str = "ranking", expires_at: str | None = None,
    claim_support: str = "supported", schema_version: int = 1,
):
    source = next(doc for doc in corpus.load_documents() if doc["doc_id"] == "term-denim")
    source = deepcopy(source)
    source["provenance"]["confidence"] = 0
    rule = {
        "doc_id": "rule-synthetic-d13-denim",
        "doc_type": "rule",
        "status": "published",
        "version": 2,
        "language": "en",
        "provenance": {
            "source": "Synthetic D1.3 fixture",
            "source_type": "INFERRED",
            "confidence": None,
        },
        "payload": {"when": {"fabric": "denim"}, "effect": "Visible denim fold"},
        "claims": [
            {
                "claim_id": "fold",
                "claim_type": "observable_characteristic",
                "statement": "Visible denim fold",
                "support": claim_support,
                "evidence": [
                    {"kind": "local", "doc_id": "term-denim"},
                    {
                        "kind": "external",
                        "reference": "https://example.invalid/fixture",
                        "locator": "Figure A",
                    },
                ],
                "applicability": {
                    "scope": "Visible fold geometry",
                    "conditions": {"fabric": "denim"},
                },
                "limitations": ["Lighting can obscure the fold."],
                "review": {
                    "reviewer": "reviewer-a",
                    "document_version": 2,
                    "reviewed_at": "2026-12-08T10:00:00Z",
                },
            }
        ],
    }
    docs = [source, rule]
    by_id = {d["doc_id"]: d for d in docs}
    review_digest = corpus.qualitative_rule_digest(rule, by_id, release=False)
    release_digest = corpus.qualitative_rule_digest(rule, by_id, release=True)
    c_digest = corpus.content_digest(docs)
    anchor = TrustAnchor(
        authority_id="test-authority-1",
        trusted_reviewers=frozenset({"reviewer-a"}),
        trusted_usage_approvers=frozenset({"usage-approver-b"}),
        trusted_release_authorizers=frozenset({"release-owner-c"}),
        trusted_withdrawers=frozenset({"release-owner-c"}),
        hmac_secret=_TEST_HMAC_SECRET,
        require_hmac=True,
        test_only=True,
    )
    receipt = {
        "receipt_id": "rcpt-d13-1",
        "schema_version": schema_version,
        "doc_id": "rule-synthetic-d13-denim",
        "version": 2,
        "purpose": purpose,
        "state": state,
        "corpus_digest": c_digest,
        "review": {
            "decision": "approved",
            "digest": review_digest,
            "claims": [
                {
                    "claim_id": "fold",
                    "k4_reviewer": "reviewer-a",
                    "reviewed_at": "2026-12-08T10:00:00Z",
                    "qualification_ref": "qual-1",
                    "approval_event": "evt-1",
                }
            ],
        },
        "usage": {
            "decision": "approved",
            "digest": review_digest,
            "actor": "usage-approver-b",
            "decided_at": "2026-12-08T11:00:00Z",
            "scope": "Visible fold geometry",
            "usage_purpose": purpose,
            "sources": [
                {"kind": "local", "reference": "term-denim", "locator": None},
                {"kind": "external", "reference": "https://example.invalid/fixture", "locator": "Figure A"},
            ],
            "approval_event": "evt-1",
        },
        "release": {
            "decision": "authorized",
            "digest": release_digest,
            "actor": "release-owner-c",
            "decided_at": "2026-12-08T11:30:00Z",
            "approval_event": "evt-1",
        },
    }
    if state == "withdrawn":
        receipt["withdrawal"] = {
            "actor": "release-owner-c",
            "withdrawn_at": "2026-12-09T09:00:00Z",
            "reason": "test withdrawal",
            "approval_event": "evt-2",
        }
    if expires_at is not None:
        receipt["expires_at"] = expires_at
    signed = sign_bundle_for_tests(
        {"format_version": 1, "bundle_id": "bundle-d13", "receipts": [receipt]},
        authority_id="test-authority-1",
        hmac_secret=_TEST_HMAC_SECRET,
    )
    bundle = verify_receipt_bundle_data(signed, documents=docs, trust_anchor=anchor, now=_NOW)
    return docs, corpus.build_index(docs), c_digest, bundle


# ---------------------------------------------------------------------------
# 1. Identity Resolution (Task D & Q)
# ---------------------------------------------------------------------------


def test_identity_resolution_exact_alias_unknown_and_mismatch(authoritative_corpus):
    _, idx, digest = authoritative_corpus
    ctx = _guest_context()
    res = KnowledgeResolver.resolve(
        ctx,
        decision_task="outfit_check",
        queries=(
            KnowledgeQuery(domain="accessory", concept="canvas-tote"),
            KnowledgeQuery(domain="accessory", concept="tote-bag"),
            KnowledgeQuery(domain="aesthetic", concept="modernism"),
            KnowledgeQuery(domain="aesthetic", concept="hip-hop"),
            KnowledgeQuery(domain="garment", concept="navy"),
        ),
        corpus_index=idx,
        snapshot_digest=digest,
    )
    exact_item, alias_item, mod_item, hh_item, mismatch_item = res.items

    assert exact_item.identity.resolution_kind == "exact"
    assert exact_item.identity.canonical_id == "canvas-tote"
    assert exact_item.identity.alias_used is None

    # Alias must not be conflated with exact canonical term
    assert alias_item.identity.canonical_id == "canvas-tote"
    assert alias_item.identity.resolution_kind == "narrower"
    assert alias_item.identity.alias_used == "tote-bag"

    # Unresolved modernism & hip-hop preserved
    assert mod_item.resolution_status == "unresolved"
    assert mod_item.identity.resolution_kind == "unknown"
    assert hh_item.resolution_status == "unresolved"

    # Cross-domain mismatch (navy is color, queried in garment)
    assert mismatch_item.resolution_status == "cross_domain_mismatch"
    assert mismatch_item.identity.canonical_id is None
    assert mismatch_item.eligibility.eligible is False


def test_operational_catalog_mapping_and_unmapped_item(authoritative_corpus):
    _, idx, digest = authoritative_corpus
    ctx = _guest_context()

    class _FakeSource:
        knowledge_version = "1.1"

        def lookup_hairstyle_look(self, code: str):
            if code == "unmapped_cut":
                return HairstyleRecommendation(
                    id="unmapped_cut",
                    name="Unmapped Cut",
                    description="Test",
                    matchScore=0.8,
                    reasons=["test"],
                    stylingTips="tips",
                    maintenance="low",
                    bestFor="oval",
                )
            return CatalogKnowledgeSource().lookup_hairstyle_look(code)

        def retrieve_hairstyle_looks(self):
            return []

    res = KnowledgeResolver.resolve(
        ctx,
        decision_task="hair_check",
        queries=(
            KnowledgeQuery(domain="hair", catalog_code="textured_quiff"),
            KnowledgeQuery(domain="hair", catalog_code="unmapped_cut"),
        ),
        corpus_index=idx,
        operational_source=_FakeSource(),
        snapshot_digest=digest,
    )
    mapped, unmapped = res.items
    assert mapped.resolution_status == "resolved"
    assert mapped.identity.resolution_kind == "operational_mapping"
    assert mapped.identity.canonical_id == "hair-textured-quiff"
    assert mapped.identity.mapping_kind == "related"
    assert mapped.knowledge_source == "ffo_corpus+operational_catalog"

    assert unmapped.resolution_status == "resolved"
    assert unmapped.identity.resolution_kind == "operational_catalog"
    assert unmapped.identity.canonical_id is None
    assert "unmapped_operational_catalog_item" in unmapped.source_limitations


def test_deprecated_and_ambiguous_identity_resolution():
    docs = corpus.load_documents()
    sample = deepcopy(next(d for d in docs if d["doc_id"] == "term-navy"))
    sample["doc_id"] = "term-synthetic-deprecated-color"
    sample["canonical_id"] = "synthetic-deprecated-color"
    sample["status"] = "deprecated"
    sample["payload"]["name"] = "Deprecated Color"

    idx = corpus.build_index(docs + [sample])
    ctx = _guest_context()
    res = KnowledgeResolver.resolve(
        ctx,
        decision_task="color_check",
        queries=(KnowledgeQuery(domain="color", concept="synthetic-deprecated-color"),),
        corpus_index=idx,
    )
    dep = res.items[0]
    assert dep.resolution_status == "deprecated"
    assert dep.identity.resolution_kind == "deprecated"
    assert dep.eligibility.eligible is False
    assert dep.eligibility.reason == "deprecated_not_eligible"


# ---------------------------------------------------------------------------
# 2. Knowledge Retrieval, Rules, Relationships, Claims & Domain Coverage
# ---------------------------------------------------------------------------


def test_term_rule_relationship_claim_and_representation_limits(authoritative_corpus):
    _, idx, digest = authoritative_corpus
    ctx = _guest_context()
    res = KnowledgeResolver.resolve(
        ctx,
        decision_task="domain_coverage",
        queries=(
            KnowledgeQuery(domain="garment", concept="dark-denim-jeans"),
            KnowledgeQuery(domain="aesthetic", concept="minimalist"),
            KnowledgeQuery(domain="accessory", concept="leather-belt"),
            KnowledgeQuery(domain="face", rule_id="rule-general-grooming-facial-and-neck-boundaries"),
            KnowledgeQuery(domain="trend", subject="trend_fundamentals"),
        ),
        corpus_index=idx,
        snapshot_digest=digest,
    )
    jeans, minimalist, belt, face_rule, trend_rule = res.items

    assert jeans.resolution_status == "resolved"
    assert jeans.doc_id == "term-dark-denim-jeans"
    assert jeans.attributes["category"] == "bottoms"

    # Relationship endpoints: minimalist -> modernism (external/unresolved)
    assert any(r.doc_id == "rel-minimalist-inspired-modernism" and not r.endpoints_resolved for r in minimalist.relationships)

    # Accessory representation gap preserved
    assert "m4_8_accessory_construction_unrepresentable_in_schema" in belt.representation_limitations

    # Standalone face terms now have a dedicated representation; the old gap is gone.
    assert "ke5_face_has_zero_dedicated_canonical_entities" not in face_rule.representation_limitations

    # Trend draft rule has claims & is ineligible
    assert trend_rule.lifecycle_status == "draft"
    assert len(trend_rule.claims) >= 1
    assert trend_rule.eligibility.eligible is False
    assert trend_rule.eligibility.reason == "draft_not_eligible"


def test_face_term_retrieval_is_descriptive_and_draft_only():
    face = {
        "doc_id": "term-face-test-oval",
        "doc_type": "term",
        "entity_kind": "face",
        "canonical_id": "test-face-oval",
        "payload": {
            "name": "Oval face shape",
            "characteristic_description": "A stylist vocabulary label for an outline described as longer than wide.",
        },
        "status": "draft",
        "version": 1,
        "language": "en",
        "provenance": {"source": "test fixture", "source_type": "PROFESSIONAL", "confidence": None},
    }
    ctx = _guest_context()
    result = resolve_domain_knowledge(
        ctx,
        decision_task="face_description",
        domain="face",
        queries=(KnowledgeQuery(domain="face", concept="test-face-oval", usage_purpose="internal_inspection"),),
        corpus_documents=[face],
        isolated_inspection=True,
        usage_purpose="internal_inspection",
    )
    item = result.knowledge_result.items[0]
    assert item.resolution_status == "resolved"
    assert item.attributes["characteristic_description"].startswith("A stylist vocabulary")
    assert item.lifecycle_status == "draft"
    assert item.eligibility.customer_eligible is False


# ---------------------------------------------------------------------------
# 3. Metadata Safety, Gates, Receipts, Version & Digest Consistency
# ---------------------------------------------------------------------------


def test_non_authoritative_metadata_flags_cannot_grant_eligibility(authoritative_corpus):
    _, idx, digest = authoritative_corpus
    spoofed_meta = KnowledgeMetadataSnapshot(
        catalog_knowledge_version=catalog.KNOWLEDGE_VERSION,
        ffo_version=FFO_VERSION,
        corpus_digest="0" * 64,
        published_only_enforced=False,
        customer_guidance_eligible=True,
        receipt_verified=True,
    )
    ctx = _guest_context(spoofed_meta)
    res = KnowledgeResolver.resolve(
        ctx,
        decision_task="trend_check",
        queries=(KnowledgeQuery(domain="trend", rule_id="rule-k14-trend-fundamentals"),),
        corpus_index=idx,
        snapshot_digest=digest,
    )
    assert "non_authoritative_metadata_flag_ignored:receipt_verified" in res.metadata_warnings
    assert "non_authoritative_metadata_flag_ignored:customer_guidance_eligible" in res.metadata_warnings
    assert "non_authoritative_metadata_flag_ignored:published_only_enforced" in res.metadata_warnings
    assert "metadata_corpus_digest_mismatch" in res.metadata_warnings
    assert res.items[0].eligibility.eligible is False
    assert res.items[0].eligibility.receipt_verified is False


def test_receipt_eligibility_happy_path_and_fail_closed_cases():
    docs, idx, c_digest, valid_bundle = _synthetic_rule_and_bundle(state="active", purpose="ranking")
    ctx = _guest_context()
    q = (KnowledgeQuery(domain="garment", rule_id="rule-synthetic-d13-denim", usage_purpose="ranking"),)

    # 1. Valid isolated test-only receipt with allow_test_only=True
    ok_res = resolve_domain_knowledge(
        ctx,
        decision_task="garment_eval",
        domain="garment",
        queries=q,
        corpus_documents=docs,
        receipt_bundle=valid_bundle,
        allow_test_only=True,
        expected_corpus_digest=c_digest,
        expected_doc_version=2,
        usage_purpose="ranking",
        evaluation_time=_NOW,
    )
    elig_ok = ok_res.knowledge_result.items[0].eligibility
    assert elig_ok.eligible is True
    assert elig_ok.receipt_verified is True
    assert elig_ok.gate_active is True

    # 2. Test-only receipt outside isolated scope (allow_test_only=False) -> fail closed
    no_test = resolve_domain_knowledge(
        ctx,
        decision_task="garment_eval",
        domain="garment",
        queries=q,
        corpus_documents=docs,
        receipt_bundle=valid_bundle,
        allow_test_only=False,
        usage_purpose="ranking",
    )
    assert no_test.knowledge_result.items[0].eligibility.eligible is False
    assert no_test.knowledge_result.items[0].eligibility.reason == "test_only_receipt_outside_isolated_scope"

    # 3. Wrong usage purpose
    wrong_purpose = resolve_domain_knowledge(
        ctx,
        decision_task="garment_eval",
        domain="garment",
        queries=(KnowledgeQuery(domain="garment", rule_id="rule-synthetic-d13-denim", usage_purpose="explanation"),),
        corpus_documents=docs,
        receipt_bundle=valid_bundle,
        allow_test_only=True,
        usage_purpose="ranking",
    )
    assert wrong_purpose.knowledge_result.items[0].eligibility.eligible is False
    assert wrong_purpose.knowledge_result.items[0].eligibility.reason == "usage_purpose_mismatch"

    # A ranking receipt cannot be reused with a matching explanation request.
    ranking_as_explanation = resolve_domain_knowledge(
        ctx,
        decision_task="garment_eval",
        domain="garment",
        queries=(KnowledgeQuery(domain="garment", rule_id="rule-synthetic-d13-denim", usage_purpose="explanation"),),
        corpus_documents=docs,
        receipt_bundle=valid_bundle,
        allow_test_only=True,
        usage_purpose="explanation",
    )
    assert ranking_as_explanation.knowledge_result.items[0].eligibility.reason == "receipt_purpose_mismatch"

    # An explanation receipt grants explanation only and does not become rankable.
    explanation_docs, _, _, explanation_bundle = _synthetic_rule_and_bundle(
        state="active", purpose="explanation", claim_support="limited"
    )
    explanation = resolve_domain_knowledge(
        ctx,
        decision_task="garment_eval",
        domain="garment",
        queries=(KnowledgeQuery(domain="garment", rule_id="rule-synthetic-d13-denim", usage_purpose="explanation"),),
        corpus_documents=explanation_docs,
        receipt_bundle=explanation_bundle,
        allow_test_only=True,
        usage_purpose="explanation",
    )
    explanation_eligibility = explanation.knowledge_result.items[0].eligibility
    assert explanation_eligibility.eligible is True
    assert explanation_eligibility.rankable is False
    assert explanation_eligibility.explanation_eligible is False  # test-only trust never grants customer use

    explanation_as_ranking = resolve_domain_knowledge(
        ctx,
        decision_task="garment_eval",
        domain="garment",
        queries=q,
        corpus_documents=explanation_docs,
        receipt_bundle=explanation_bundle,
        allow_test_only=True,
        usage_purpose="ranking",
    )
    assert explanation_as_ranking.knowledge_result.items[0].eligibility.reason == "receipt_purpose_mismatch"

    # Conditional receipts are separate, non-customer-eligible evaluator inputs.
    conditional_docs, _, _, conditional_bundle = _synthetic_rule_and_bundle(
        state="active", purpose="conditional_guidance", claim_support="limited", schema_version=2
    )
    conditional = resolve_domain_knowledge(
        ctx,
        decision_task="grooming_guidance",
        domain="grooming",
        queries=(KnowledgeQuery(domain="grooming", rule_id="rule-synthetic-d13-denim", usage_purpose="conditional_guidance"),),
        corpus_documents=conditional_docs,
        receipt_bundle=conditional_bundle,
        allow_test_only=True,
        usage_purpose="conditional_guidance",
    )
    conditional_eligibility = conditional.knowledge_result.items[0].eligibility
    assert conditional_eligibility.eligible is True
    assert conditional_eligibility.customer_eligible is False
    assert conditional_eligibility.conditional_guidance_eligible is True
    assert conditional_eligibility.rankable is False
    assert conditional_eligibility.explanation_eligible is False

    conditional_as_explanation = resolve_domain_knowledge(
        ctx,
        decision_task="grooming_guidance",
        domain="grooming",
        queries=(KnowledgeQuery(domain="grooming", rule_id="rule-synthetic-d13-denim", usage_purpose="explanation"),),
        corpus_documents=conditional_docs,
        receipt_bundle=conditional_bundle,
        allow_test_only=True,
        usage_purpose="explanation",
    )
    assert conditional_as_explanation.knowledge_result.items[0].eligibility.reason == "receipt_purpose_mismatch"

    # 4. Snapshot digest mismatch
    bad_digest = resolve_domain_knowledge(
        ctx,
        decision_task="garment_eval",
        domain="garment",
        queries=q,
        corpus_documents=docs,
        receipt_bundle=valid_bundle,
        allow_test_only=True,
        expected_corpus_digest="f" * 64,
        usage_purpose="ranking",
    )
    assert bad_digest.knowledge_result.items[0].eligibility.eligible is False
    assert bad_digest.knowledge_result.items[0].eligibility.reason == "snapshot_digest_mismatch"

    # 5. Document version mismatch
    bad_ver = resolve_domain_knowledge(
        ctx,
        decision_task="garment_eval",
        domain="garment",
        queries=q,
        corpus_documents=docs,
        receipt_bundle=valid_bundle,
        allow_test_only=True,
        expected_doc_version=99,
        usage_purpose="ranking",
    )
    assert bad_ver.knowledge_result.items[0].eligibility.eligible is False
    assert bad_ver.knowledge_result.items[0].eligibility.reason == "document_version_mismatch"

    # 6. Withdrawn receipt
    w_docs, _, _, withdrawn_bundle = _synthetic_rule_and_bundle(state="withdrawn", purpose="ranking")
    w_res = resolve_domain_knowledge(
        ctx,
        decision_task="garment_eval",
        domain="garment",
        queries=q,
        corpus_documents=w_docs,
        receipt_bundle=withdrawn_bundle,
        allow_test_only=True,
        usage_purpose="ranking",
    )
    assert w_res.knowledge_result.items[0].eligibility.eligible is False

    # 7. Expired receipt
    e_docs, _, _, expired_bundle = _synthetic_rule_and_bundle(
        state="active", purpose="ranking", expires_at="2026-12-01T00:00:00Z"
    )
    e_res = resolve_domain_knowledge(
        ctx,
        decision_task="garment_eval",
        domain="garment",
        queries=q,
        corpus_documents=e_docs,
        receipt_bundle=expired_bundle,
        allow_test_only=True,
        usage_purpose="ranking",
    )
    assert e_res.knowledge_result.items[0].eligibility.eligible is False


# ---------------------------------------------------------------------------
# 4. Lifecycle Isolation Across All Five Staging Batches
# ---------------------------------------------------------------------------


def test_five_staging_batches_isolated_and_authoritative_view_intact(authoritative_corpus):
    docs, idx_a, digest_a = authoritative_corpus
    assert len(docs) == 489
    assert len([d for d in docs if d["status"] == "published"]) == 66

    ctx = _guest_context()
    # View A: dark-denim-jeans is published without staged construction_notes
    res_a = KnowledgeResolver.resolve(
        ctx,
        decision_task="isolation_check",
        queries=(KnowledgeQuery(domain="garment", concept="dark-denim-jeans"),),
        corpus_index=idx_a,
        snapshot_digest=digest_a,
    )
    assert res_a.items[0].lifecycle_status == "published"
    assert "construction_notes" not in res_a.items[0].attributes

    # Verify all 5 staging batches exist, are draft-only, and are never customer-eligible
    for batch_dir in _STAGING_BATCHES:
        assert batch_dir.exists(), f"Missing staging batch: {batch_dir}"
        staged = [
            json.loads(p.read_text(encoding="utf-8"))
            for p in sorted((batch_dir / "records").glob("*.json"))
        ]
        assert staged and all(d["status"] == "draft" for d in staged)
        staged_ids = {d["doc_id"] for d in staged}
        view_b_docs = [d for d in docs if d["doc_id"] not in staged_ids] + staged
        idx_b = corpus.build_index(view_b_docs)
        first = staged[0]
        if first["doc_type"] == "term":
            q = KnowledgeQuery(
                domain="garment",
                concept=first["canonical_id"],
                entity_kind=first["entity_kind"],
                usage_purpose="decision_evaluation",
            )
            res_c = KnowledgeResolver.resolve(
                ctx, decision_task="isolation_check", queries=(q,), corpus_index=idx_b
            )
            assert res_c.items[0].eligibility.customer_eligible is False
            assert res_c.items[0].eligibility.eligible is False

            # View B isolated inspection allowed when explicitly authorized
            q_insp = KnowledgeQuery(
                domain="garment",
                concept=first["canonical_id"],
                entity_kind=first["entity_kind"],
                usage_purpose="internal_inspection",
            )
            res_b = KnowledgeResolver.resolve(
                ctx,
                decision_task="isolation_check",
                queries=(q_insp,),
                corpus_index=idx_b,
                authorization=TrustedKnowledgeAuthorization(
                    domain="garment", purpose="internal_inspection", isolated_inspection=True
                ),
            )
            assert res_b.items[0].eligibility.internal_inspection_allowed is True
            assert res_b.items[0].eligibility.customer_eligible is False


# ---------------------------------------------------------------------------
# 5. Context Preservation, Immutability, Determinism & Dormant Gates
# ---------------------------------------------------------------------------


def test_context_preserved_immutable_deterministic_and_gates_dormant(authoritative_corpus):
    docs, idx, digest = authoritative_corpus
    ctx_result = _guest_context()
    before_context = ctx_result.context
    before_trace = ctx_result.trace

    combined = resolve_domain_knowledge(
        ctx_result,
        decision_task="outfit_check",
        domain="garment",
        queries=(KnowledgeQuery(domain="garment", concept="dark-denim-jeans"),),
        corpus_documents=docs,
        evaluation_time=_NOW,
    )
    assert isinstance(combined, CombinedDecisionInput)
    assert combined.context_result.context is before_context
    assert combined.context_result.trace is before_trace
    assert combined.knowledge_result.trace[0].consumed_by_evaluator is False

    # Immutability check
    with pytest.raises((dataclasses.FrozenInstanceError, TypeError, AttributeError)):
        combined.knowledge_result.items[0].attributes["name"] = "mutated"  # type: ignore[index]

    # Determinism check
    combined_2 = resolve_domain_knowledge(
        ctx_result,
        decision_task="outfit_check",
        domain="garment",
        queries=(KnowledgeQuery(domain="garment", concept="dark-denim-jeans"),),
        corpus_documents=docs,
        evaluation_time=_NOW,
    )
    assert combined == combined_2

    # All 7 K8-K14 production gates remain dormant
    statuses = inspect_guidance_gate_dormancy()
    assert len(statuses) == 7
    assert all(not s.active and s.reason == "dormant_fail_closed" for s in statuses)


def test_reviewed_not_published_excluded_and_remaining_domains(authoritative_corpus):
    docs, idx, digest = authoritative_corpus
    ctx = _guest_context()
    reviewed_doc = next(d for d in docs if d["status"] == "reviewed" and d["doc_type"] == "relationship")
    # Build a synthetic reviewed term to verify term-level reviewed exclusion
    reviewed_term = deepcopy(next(d for d in docs if d["doc_id"] == "term-navy"))
    reviewed_term["doc_id"] = "term-synthetic-reviewed-color"
    reviewed_term["canonical_id"] = "synthetic-reviewed-color"
    reviewed_term["status"] = "reviewed"
    reviewed_term["payload"]["name"] = "Reviewed Color"
    idx_rev = corpus.build_index(docs + [reviewed_term])

    res = KnowledgeResolver.resolve(
        ctx,
        decision_task="all_domains_check",
        queries=(
            KnowledgeQuery(domain="color", concept="synthetic-reviewed-color"),
            KnowledgeQuery(domain="color", concept="navy"),
            KnowledgeQuery(domain="grooming", concept="grooming-classic-goatee"),
            KnowledgeQuery(domain="footwear", concept="chelsea-boots"),
            KnowledgeQuery(domain="outfit", rule_id="rule-k11-outfit-templates"),
            KnowledgeQuery(domain="occasion", catalog_code="office"),
        ),
        corpus_index=idx_rev,
        snapshot_digest=digest,
    )
    rev_item, navy_item, goatee_item, boots_item, outfit_rule, office_occ = res.items

    assert reviewed_doc["status"] == "reviewed"
    assert rev_item.lifecycle_status == "reviewed"
    assert rev_item.eligibility.eligible is False
    assert rev_item.eligibility.reason == "reviewed_not_published"

    assert navy_item.resolution_status == "resolved"
    assert "palette_structured_member_lists_not_in_corpus" in navy_item.representation_limitations

    assert goatee_item.resolution_status == "resolved"
    assert "family" in goatee_item.attributes

    assert boots_item.resolution_status == "resolved"
    assert "m4_3_footwear_payload_unused_by_k11_subtypes" in boots_item.representation_limitations

    assert outfit_rule.doc_id == "rule-k11-outfit-templates"
    assert office_occ.resolution_status == "resolved"
    assert office_occ.identity.canonical_id == "office"


def test_unknown_user_info_does_not_fabricate_knowledge(authoritative_corpus):
    _, idx, digest = authoritative_corpus
    ctx_result = _guest_context()
    res = KnowledgeResolver.resolve(
        ctx_result,
        decision_task="unknown_check",
        queries=(KnowledgeQuery(domain="garment", concept="nonexistent-garment-xyz"),),
        corpus_index=idx,
        snapshot_digest=digest,
    )
    combined = KnowledgeResolver.build_combined_input(ctx_result, res)
    assert res.items[0].resolution_status == "unresolved"
    assert res.items[0].eligibility.eligible is False
    assert "knowledge:garment:nonexistent-garment-xyz" in combined.missing_information
