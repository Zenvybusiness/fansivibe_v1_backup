"""Focused tests for Module 4 D2.1 Shared Appearance Evaluation & Pilot."""

from __future__ import annotations

import dataclasses
from datetime import datetime, timezone

import pytest

from app.application.appearance_evaluation import (
    evaluate_grooming_pilot_internal,
    evaluate_hairstyle_pilot_internal,
)
from app.application.grooming_consumer import evaluate_grooming_internal
from app.application.hairstyle_consumer import evaluate_hairstyle_internal
from app.application.knowledge_gates import inspect_guidance_gate_dormancy
from app.data.ffo import corpus
from app.data.ffo.approval_receipts import (
    TrustAnchor,
    sign_bundle_for_tests,
    verify_receipt_bundle_data,
)
from app.domain.facial_profile import FacialAttributeEvidence
from app.domain.services import analysis_rules, grooming_rules
from app.domain.services.appearance_evaluation import (
    CONDITIONAL_FEASIBILITY,
    CONFLICTING_INFORMATION,
    INELIGIBLE_KNOWLEDGE,
    NOT_EVALUATED,
    POLICY_BLOCKED,
    SUPPORTED_COMPATIBLE,
    SUPPORTED_CONSTRAINT,
    SUPPORTED_FEASIBLE,
    UNKNOWN,
    UNSUPPORTED_KNOWLEDGE,
    SyntheticConstraintSpec,
)
from app.domain.services.context_builder import ContextBuilder, OwnerIsolationError
from app.domain.services.decision_context import OwnerScope
from app.domain.services.knowledge_resolver import (
    KnowledgeQuery,
    KnowledgeResolver,
    TrustedKnowledgeAuthorization,
)
from app.domain.value_objects import AppearanceProfile, HairstylePreferences
from app.infrastructure.external.knowledge import CatalogKnowledgeSource

_NOW = datetime(2026, 6, 1, 12, 0, tzinfo=timezone.utc)
_OWNER_A = "11111111-1111-1111-1111-111111111111"
_OWNER_B = "22222222-2222-2222-2222-222222222222"


@pytest.fixture(scope="module")
def authoritative_corpus():
    docs = corpus.load_documents()
    idx = corpus.build_index(docs)
    digest = corpus.content_digest(docs)
    return docs, idx, digest


def _build_ctx(
    *,
    owner: OwnerScope | None = None,
    face_shape: str = "oval",
    style_profile: dict | None = None,
    observations: dict | None = None,
    preferred_look_ids: tuple[str, ...] = (),
    excluded_look_ids: tuple[str, ...] = (),
    saved_look_ids: tuple[str, ...] | None = None,
):
    legacy = AppearanceProfile(
        faceShape=face_shape,
        skinTone="w02",
        bodyType="slim",
        styleType="smart_casual",
        sourceRunId="run-d21",
    )
    return ContextBuilder.build(
        owner=owner or OwnerScope.guest(),
        legacy_appearance=legacy,
        style_profile=style_profile,
        observations=observations,
        preferred_look_ids=preferred_look_ids,
        excluded_look_ids=excluded_look_ids,
        saved_look_ids=saved_look_ids,
        evaluation_time=_NOW,
    )


def test_contract_immutability_and_no_score_or_ranking_influence(authoritative_corpus):
    docs, _, _ = authoritative_corpus
    ctx_res = _build_ctx(face_shape="oval", style_profile={"hair_length_cm": 8.0})
    pilot = evaluate_hairstyle_pilot_internal(ctx_res, corpus_documents=docs)

    assert pilot.domain == "hair"
    assert pilot.synthetic_fixtures_used == ()
    first = pilot.candidate_evaluations[0]
    with pytest.raises(dataclasses.FrozenInstanceError):
        first.overall_outcome = "hacked"  # type: ignore[misc]
    with pytest.raises(TypeError):
        first.candidate_info["extra"] = "bad"  # type: ignore[index]

    assert first.trace.score_influence is False
    assert first.trace.ranking_influence is False
    assert first.trace.explanation_influence is False
    # FFO retrieved items remain unconsumed in real knowledge mode
    for entry in first.trace.knowledge_resolution_trace:
        if entry.source == "ffo_corpus":
            assert entry.consumed_by_evaluator is False


def test_hairstyle_pilot_real_knowledge_ineligible_and_unsupported(authoritative_corpus):
    docs, _, _ = authoritative_corpus
    ctx_res = _build_ctx(
        face_shape="oval",
        style_profile={"hair_length_cm": 6.0, "hair_density": "medium"},
        preferred_look_ids=("textured_quiff",),
    )
    pilot = evaluate_hairstyle_pilot_internal(ctx_res, corpus_documents=docs)
    by_id = {ev.candidate_id: ev for ev in pilot.candidate_evaluations}

    quiff = by_id["textured_quiff"]
    assert quiff.aesthetic_compatibility.status == SUPPORTED_COMPATIBLE
    assert quiff.preference_alignment.status == SUPPORTED_COMPATIBLE
    # Draft FFO hair profile must not drive customer evaluation
    assert quiff.physical_feasibility.status == INELIGIBLE_KNOWLEDGE
    assert quiff.maintenance_feasibility.status == POLICY_BLOCKED
    assert "POL-18" in quiff.unresolved_policy_dependencies
    assert quiff.is_synthetic_evaluation is False

    # side_part has no FFO doc in default queries -> unsupported_knowledge
    side_part = by_id["side_part"]
    assert side_part.physical_feasibility.status == UNSUPPORTED_KNOWLEDGE


def test_hairstyle_pilot_counterfactual_synthetic_dimensions(authoritative_corpus):
    docs, _, _ = authoritative_corpus
    fixture = SyntheticConstraintSpec(
        fixture_id="syn-hair-quiff-v1",
        candidate_code="textured_quiff",
        domain="hair",
        min_hair_length_cm=7.0,
        allowed_hair_densities=("medium", "thick"),
        allowed_hair_textures=("fine", "medium"),
        max_daily_minutes=10,
    )
    fixtures = {"textured_quiff": fixture}

    # 1. Feasible
    ctx_ok = _build_ctx(
        style_profile={
            "hair_length_cm": 9.0,
            "hair_density": "medium",
            "hair_texture": "medium",
        }
    )
    res_ok = evaluate_hairstyle_pilot_internal(
        ctx_ok,
        corpus_documents=docs,
        available_daily_minutes=15,
        synthetic_constraints=fixtures,
    )
    ev_ok = next(e for e in res_ok.candidate_evaluations if e.candidate_id == "textured_quiff")
    assert ev_ok.is_synthetic_evaluation is True
    assert ev_ok.physical_feasibility.status == SUPPORTED_FEASIBLE
    assert ev_ok.maintenance_feasibility.status == SUPPORTED_FEASIBLE
    assert "appearance.hair.hair_length_cm" in ev_ok.trace.actual_reads

    # 2. Short hair -> constraint, transformation unknown (never permanent impossibility)
    ctx_short = _build_ctx(
        style_profile={
            "hair_length_cm": 3.0,
            "hair_density": "medium",
            "hair_texture": "medium",
        }
    )
    res_short = evaluate_hairstyle_pilot_internal(
        ctx_short,
        corpus_documents=docs,
        available_daily_minutes=0,  # Zero is valid!
        synthetic_constraints=fixtures,
    )
    ev_short = next(
        e for e in res_short.candidate_evaluations if e.candidate_id == "textured_quiff"
    )
    assert ev_short.physical_feasibility.status == SUPPORTED_CONSTRAINT
    assert ev_short.transformation_feasibility.status == UNKNOWN
    assert ev_short.maintenance_feasibility.status == SUPPORTED_CONSTRAINT
    # Compatible aesthetically even when physically constrained
    assert ev_short.aesthetic_compatibility.status == SUPPORTED_COMPATIBLE

    # 3. Unknown hair & unknown maintenance minutes -> UNKNOWN (never penalized as incompatible)
    ctx_unknown = _build_ctx(style_profile={})
    res_unk = evaluate_hairstyle_pilot_internal(
        ctx_unknown,
        corpus_documents=docs,
        available_daily_minutes=None,
        synthetic_constraints=fixtures,
    )
    ev_unk = next(
        e for e in res_unk.candidate_evaluations if e.candidate_id == "textured_quiff"
    )
    assert ev_unk.physical_feasibility.status == UNKNOWN
    assert ev_unk.maintenance_feasibility.status == UNKNOWN


def test_grooming_pilot_beard_presence_atomic_clear_and_journeys(authoritative_corpus):
    docs, _, _ = authoritative_corpus
    fixture = SyntheticConstraintSpec(
        fixture_id="syn-beard-full-v1",
        candidate_code="full_beard",
        domain="grooming",
        required_beard_coverage=("even",),
        min_beard_length_cm=1.5,
        requires_beard_growth_capable=True,
    )
    fixtures = {"full_beard": fixture}

    # beard_present=True with even coverage and sufficient length -> feasible
    ctx_true = _build_ctx(
        style_profile={
            "beard_present": True,
            "beard_coverage_pattern": "even",
            "beard_length_cm": 2.0,
        }
    )
    res_true = evaluate_grooming_pilot_internal(
        ctx_true, corpus_documents=docs, journey="beard", synthetic_constraints=fixtures
    )
    ev_true = next(e for e in res_true.candidate_evaluations if e.candidate_id == "full_beard")
    assert ev_true.physical_feasibility.status == SUPPORTED_FEASIBLE

    # beard_present=False atomically clears 7 beard details and does NOT prove inability to grow
    ctx_false = _build_ctx(
        style_profile={
            "beard_present": False,
            "beard_coverage_pattern": "even",
            "beard_length_cm": 2.0,
        }
    )
    assert ctx_false.context.appearance.beard.beard_coverage_pattern is None
    assert ctx_false.context.appearance.beard.beard_length_cm is None
    res_false = evaluate_grooming_pilot_internal(
        ctx_false, corpus_documents=docs, journey="beard", synthetic_constraints=fixtures
    )
    ev_false = next(
        e for e in res_false.candidate_evaluations if e.candidate_id == "full_beard"
    )
    assert ev_false.physical_feasibility.status == CONDITIONAL_FEASIBILITY
    assert ev_false.transformation_feasibility.status == UNKNOWN

    # beard_present=None -> UNKNOWN
    ctx_none = _build_ctx(style_profile={"beard_present": None})
    res_none = evaluate_grooming_pilot_internal(
        ctx_none, corpus_documents=docs, journey="beard", synthetic_constraints=fixtures
    )
    ev_none = next(
        e for e in res_none.candidate_evaluations if e.candidate_id == "full_beard"
    )
    assert ev_none.physical_feasibility.status == UNKNOWN

    # journey="grooming" -> NOT_EVALUATED for beard-specific requirements
    res_general = evaluate_grooming_pilot_internal(
        ctx_true, corpus_documents=docs, journey="grooming", synthetic_constraints=fixtures
    )
    ev_gen = next(
        e for e in res_general.candidate_evaluations if e.candidate_id == "full_beard"
    )
    assert ev_gen.physical_feasibility.status == NOT_EVALUATED


def test_g1_facial_boundary_and_conflict_preservation(authoritative_corpus):
    docs, _, _ = authoritative_corpus
    ctx_res = _build_ctx(
        face_shape="oval",
        style_profile={
            "forehead_height_category": "medium",
            "jawline_shape": "angular",
            "chin_shape": "rounded",
        },
        observations={
            "jawlineShape": FacialAttributeEvidence(
                value="tapered",
                status="estimated",
                source="vision",
                confidence=0.6,
            )
        },
    )
    pilot = evaluate_hairstyle_pilot_internal(ctx_res, corpus_documents=docs)
    ev = pilot.candidate_evaluations[0]
    assert ev.facial_attribute_boundary.status == CONFLICTING_INFORMATION
    assert "APP-01..04" in ev.facial_attribute_boundary.policy_blockers
    assert "KE5_face_entities" in ev.facial_attribute_boundary.missing_candidate_fields
    assert ev.current_appearance.jawline_shape == "angular"


def test_legacy_parity_and_safety_boundaries(authoritative_corpus):
    docs, idx, digest = authoritative_corpus
    assert len(docs) == 489
    assert digest == "6836d8e7ac7ea78615930631030bc3f533e770b1a2afcc81993f45ec21fc9b98"

    ctx_res = _build_ctx(
        owner=OwnerScope.authenticated(_OWNER_A),
        face_shape="round",
        preferred_look_ids=("side_part",),
    )
    d1_hair = evaluate_hairstyle_internal(ctx_res, corpus_documents=docs)
    d2_hair = evaluate_hairstyle_pilot_internal(ctx_res, corpus_documents=docs)
    assert d2_hair.legacy_consumer_result.recommendation == d1_hair.recommendation

    d1_groom = evaluate_grooming_internal(ctx_res, corpus_documents=docs, journey="beard")
    d2_groom = evaluate_grooming_pilot_internal(ctx_res, corpus_documents=docs, journey="beard")
    assert d2_groom.legacy_consumer_result.recommendation == d1_groom.recommendation

    # Direct TrustedKnowledgeAuthorization construction is rejected (fail-closed)
    direct_auth = TrustedKnowledgeAuthorization(
        domain="hair", purpose="decision_evaluation", gate_active=True
    )
    k_res = KnowledgeResolver.resolve(
        ctx_res,
        decision_task="hairstyle_recommendation",
        queries=(KnowledgeQuery(domain="hair", concept="hair-textured-quiff"),),
        corpus_index=idx,
        operational_source=CatalogKnowledgeSource(),
        authorization=direct_auth,
        snapshot_digest=digest,
        evaluation_time=_NOW,
    )
    assert k_res.items[0].eligibility.eligible is False
    assert k_res.items[0].eligibility.reason == "draft_not_eligible"

    # Direct TrustedKnowledgeAuthorization on a published doc is still rejected
    direct_color_auth = TrustedKnowledgeAuthorization(
        domain="color", purpose="decision_evaluation", gate_active=True
    )
    k_pub = KnowledgeResolver.resolve(
        ctx_res,
        decision_task="outfit_recommendation",
        queries=(KnowledgeQuery(domain="color", concept="navy"),),
        corpus_index=idx,
        operational_source=CatalogKnowledgeSource(),
        authorization=direct_color_auth,
        snapshot_digest=digest,
        evaluation_time=_NOW,
    )
    assert k_pub.items[0].eligibility.customer_eligible is False
    assert k_pub.items[0].eligibility.receipt_verified is False
    assert k_pub.items[0].eligibility.reason == "unverified_direct_authorization"

    # Missing snapshot binding rejected even when gate is active
    k_no_snap = KnowledgeResolver.resolve(
        ctx_res,
        decision_task="outfit_recommendation",
        queries=(KnowledgeQuery(domain="color", concept="navy"),),
        corpus_index=idx,
        operational_source=CatalogKnowledgeSource(),
        authorization=TrustedKnowledgeAuthorization(domain="color"),
        snapshot_digest=None,
        evaluation_time=_NOW,
    )
    assert k_no_snap.items[0].eligibility.customer_eligible is False

    # All 7 K8-K14 production gates remain dormant
    dormancy = inspect_guidance_gate_dormancy()
    assert all(not d.active for d in dormancy)

    # Guest isolation preserved
    with pytest.raises(OwnerIsolationError):
        guest_bad = _build_ctx(owner=OwnerScope.guest(), saved_look_ids=("textured_quiff",))
        evaluate_hairstyle_pilot_internal(guest_bad, corpus_documents=docs)


def test_authorization_snapshot_purpose_revision_and_test_only_safeguards(
    authoritative_corpus,
):
    docs, idx, digest = authoritative_corpus
    ctx_res = _build_ctx(face_shape="oval")
    anchor = TrustAnchor(
        authority_id="test-authority-d21",
        trusted_reviewers=frozenset({"reviewer-a"}),
        trusted_usage_approvers=frozenset({"usage-approver-b"}),
        trusted_release_authorizers=frozenset({"release-owner-c"}),
        trusted_withdrawers=frozenset({"release-owner-c"}),
        hmac_secret=b"test-secret-key",
        require_hmac=True,
        test_only=True,
    )
    rule_doc = {
        "doc_id": "rule-synthetic-d21-hair",
        "doc_type": "rule",
        "status": "published",
        "version": 1,
        "language": "en",
        "provenance": {
            "source": "Synthetic test fixture",
            "source_type": "PROFESSIONAL",
            "confidence": 0.9,
        },
        "payload": {"when": {"face_shape": "oval"}, "effect": "Recommend volume"},
        "claims": [
            {
                "claim_id": "c1",
                "claim_type": "observable_characteristic",
                "statement": "Synthetic test hair rule",
                "support": "supported",
                "evidence": [{"kind": "local", "doc_id": "term-navy"}],
                "applicability": {"scope": "Hair volume", "conditions": {"face_shape": "oval"}},
                "limitations": ["Lighting can affect perception."],
                "review": {
                    "reviewer": "reviewer-a",
                    "document_version": 1,
                    "reviewed_at": _NOW.isoformat(),
                },
            }
        ],
    }
    docs_plus = docs + [rule_doc]
    idx_plus = corpus.build_index(docs_plus)
    digest_plus = corpus.content_digest(docs_plus)
    rev_digest = corpus.qualitative_rule_digest(rule_doc, idx_plus["by_id"], release=False)
    rel_digest = corpus.qualitative_rule_digest(rule_doc, idx_plus["by_id"], release=True)

    receipt = {
        "receipt_id": "rcpt-d21",
        "schema_version": 1,
        "doc_id": "rule-synthetic-d21-hair",
        "version": 1,
        "purpose": "ranking",
        "state": "active",
        "corpus_digest": digest_plus,
        "review": {
            "decision": "approved",
            "digest": rev_digest,
            "claims": [
                {
                    "claim_id": "c1",
                    "k4_reviewer": "reviewer-a",
                    "reviewed_at": _NOW.isoformat(),
                    "qualification_ref": "qual-1",
                    "approval_event": "evt-1",
                }
            ],
        },
        "usage": {
            "decision": "approved",
            "digest": rev_digest,
            "actor": "usage-approver-b",
            "decided_at": _NOW.isoformat(),
            "scope": "Hair volume",
            "usage_purpose": "ranking",
            "sources": [{"kind": "local", "reference": "term-navy", "locator": None}],
            "approval_event": "evt-1",
        },
        "release": {
            "decision": "authorized",
            "digest": rel_digest,
            "actor": "release-owner-c",
            "decided_at": _NOW.isoformat(),
            "approval_event": "evt-1",
        },
    }
    signed = sign_bundle_for_tests(
        {"format_version": 1, "bundle_id": "bundle-d21", "receipts": [receipt]},
        authority_id="test-authority-d21",
        hmac_secret=b"test-secret-key",
    )
    verified = verify_receipt_bundle_data(
        signed, documents=docs_plus, trust_anchor=anchor, now=_NOW
    )

    from app.domain.services.knowledge_resolver import issue_verified_authorization

    # Test-only bundle rejected without allow_test_only=True
    with pytest.raises(ValueError, match="test_only"):
        issue_verified_authorization(
            domain="hair",
            purpose="ranking",
            receipt_bundle=verified,
            allow_test_only=False,
        )

    # Mismatched snapshot rejected
    auth_mismatch = issue_verified_authorization(
        domain="hair",
        purpose="ranking",
        receipt_bundle=verified,
        allow_test_only=True,
        expected_corpus_digest="0" * 64,
        expected_doc_version=1,
    )
    res_mismatch = KnowledgeResolver.resolve(
        ctx_res,
        decision_task="hairstyle_recommendation",
        queries=(KnowledgeQuery(domain="hair", rule_id="rule-synthetic-d21-hair", usage_purpose="ranking"),),
        corpus_index=idx_plus,
        operational_source=CatalogKnowledgeSource(),
        authorization=auth_mismatch,
        snapshot_digest=digest_plus,
        evaluation_time=_NOW,
    )
    assert res_mismatch.items[0].eligibility.customer_eligible is False
    assert "snapshot" in res_mismatch.items[0].eligibility.reason

    # Wrong purpose rejected
    auth_wrong_purpose = issue_verified_authorization(
        domain="hair",
        purpose="explanation",
        receipt_bundle=verified,
        allow_test_only=True,
        expected_corpus_digest=digest_plus,
        expected_doc_version=1,
    )
    res_purpose = KnowledgeResolver.resolve(
        ctx_res,
        decision_task="hairstyle_recommendation",
        queries=(KnowledgeQuery(domain="hair", rule_id="rule-synthetic-d21-hair", usage_purpose="ranking"),),
        corpus_index=idx_plus,
        operational_source=CatalogKnowledgeSource(),
        authorization=auth_wrong_purpose,
        snapshot_digest=digest_plus,
        evaluation_time=_NOW,
    )
    assert res_purpose.items[0].eligibility.customer_eligible is False

    # Wrong document revision rejected
    auth_wrong_ver = issue_verified_authorization(
        domain="hair",
        purpose="ranking",
        receipt_bundle=verified,
        allow_test_only=True,
        expected_corpus_digest=digest_plus,
        expected_doc_version=99,
    )
    res_ver = KnowledgeResolver.resolve(
        ctx_res,
        decision_task="hairstyle_recommendation",
        queries=(KnowledgeQuery(domain="hair", rule_id="rule-synthetic-d21-hair", usage_purpose="ranking"),),
        corpus_index=idx_plus,
        operational_source=CatalogKnowledgeSource(),
        authorization=auth_wrong_ver,
        snapshot_digest=digest_plus,
        evaluation_time=_NOW,
    )
    assert res_ver.items[0].eligibility.customer_eligible is False
