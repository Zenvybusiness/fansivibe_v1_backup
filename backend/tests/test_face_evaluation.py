"""Focused tests for Module 4 D2.2 Face Intelligence & Supported Facial Relationships."""

from __future__ import annotations

import dataclasses
from datetime import datetime, timezone

import pytest

from app.application.appearance_evaluation import evaluate_hairstyle_pilot_internal
from app.application.face_evaluation import evaluate_face_relationships_internal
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
    POLICY_BLOCKED,
    SUPPORTED_COMPATIBLE,
    SUPPORTED_FEASIBLE,
    SUPPORTED_INCOMPATIBLE,
    UNKNOWN,
    UNSUPPORTED_KNOWLEDGE,
    SyntheticConstraintSpec,
)
from app.domain.services.context_builder import ContextBuilder
from app.domain.services.decision_context import KnowledgeMetadataSnapshot, OwnerScope
from app.domain.services.face_evaluation import (
    FacialRelationshipQuery,
    SyntheticFacialRelationshipSpec,
)
from app.domain.services.knowledge_resolver import (
    KnowledgeQuery,
    KnowledgeResolver,
    TrustedKnowledgeAuthorization,
)
from app.domain.value_objects import AppearanceProfile
from app.infrastructure.external.knowledge import CatalogKnowledgeSource

_NOW = datetime(2026, 6, 1, 12, 0, tzinfo=timezone.utc)
_OWNER_A = "11111111-1111-1111-1111-111111111111"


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
    knowledge_metadata: KnowledgeMetadataSnapshot | None = None,
):
    legacy = AppearanceProfile(
        faceShape=face_shape,
        skinTone="w02",
        bodyType="slim",
        styleType="smart_casual",
        sourceRunId="run-d22",
    )
    return ContextBuilder.build(
        owner=owner or OwnerScope.guest(),
        legacy_appearance=legacy,
        style_profile=style_profile,
        observations=observations,
        knowledge=knowledge_metadata,
        evaluation_time=_NOW,
    )


def test_facial_input_boundary_proportions_and_immutability(authoritative_corpus):
    docs, _, _ = authoritative_corpus
    ctx = _build_ctx(
        owner=OwnerScope.authenticated(_OWNER_A),
        face_shape="rectangle",
        style_profile={
            "face_shape": "rectangle",
            "forehead_height_category": "tall",
            "jawline_shape": "angular",
            "chin_shape": "rounded",
            "cheekbone_prominence": "moderate",
            "hairline_boundary_shape": "straight",
            "facial_profile": {
                "face_proportions": {
                    "value": {"classification": "balanced", "upper_to_face_width_ratio": 0.78},
                    "status": "estimated",
                    "source": "mediapipe-face-landmarker-v1",
                    "experimental": True,
                }
            },
        },
    )
    res = evaluate_face_relationships_internal(ctx, corpus_documents=docs)
    fi = res.facial_input

    assert fi.fields["face_shape"].normalized_value == "rectangular"
    assert fi.fields["forehead_height_category"].normalized_value == "tall"
    assert fi.fields["jawline_shape"].normalized_value == "angular"
    assert fi.fields["chin_shape"].normalized_value == "rounded"
    assert fi.fields["cheekbone_prominence"].normalized_value == "moderate"
    assert fi.fields["hairline_boundary_shape"].normalized_value == "straight"
    assert fi.fields["forehead_height_category"].confidence is None
    assert fi.proportion_summary.explicitly_supplied_measurements == ()
    assert fi.proportion_summary.experimental_only is True
    assert fi.proportion_summary.calibrated is False
    assert "face_proportions" in fi.proportion_summary.derived_supported_ratios
    assert "face_width_length" in fi.proportion_summary.unsupported_or_missing_proportions

    with pytest.raises(dataclasses.FrozenInstanceError):
        res.evaluations[0].trace.score_influence = True  # type: ignore[misc]


def test_real_mode_policy_blocked_ineligible_and_unsupported_fail_closed(authoritative_corpus):
    docs, _, _ = authoritative_corpus
    ctx = _build_ctx(
        style_profile={
            "forehead_height_category": "tall",
            "jawline_shape": "angular",
            "cheekbone_prominence": "high",
        }
    )

    # 1. Default queries have APP-01..04 -> POLICY_BLOCKED
    res_policy = evaluate_face_relationships_internal(ctx, corpus_documents=docs)
    assert res_policy.is_synthetic_evaluation is False
    assert all(e.overall_outcome == POLICY_BLOCKED for e in res_policy.evaluations)
    assert all(e.trace.score_influence is False for e in res_policy.evaluations)
    assert all(e.trace.ranking_influence is False for e in res_policy.evaluations)
    assert all(e.trace.explanation_influence is False for e in res_policy.evaluations)

    # 2. Without APP policy block, draft K6 rules fail closed as INELIGIBLE_KNOWLEDGE,
    #    and missing rules fail closed as UNSUPPORTED_KNOWLEDGE.
    queries = (
        FacialRelationshipQuery(
            relationship_category="face_hairstyle_construction",
            candidate_id="textured_quiff",
            target_facial_attribute="forehead_height_category",
            rule_id="rule-hair-fringe-brow-coverage",
            requires_app_policies=(),
        ),
        FacialRelationshipQuery(
            relationship_category="face_beard_construction",
            candidate_id="full_beard",
            target_facial_attribute="jawline_shape",
            rule_id="rule-grooming-facial-visual-effects",
            requires_app_policies=(),
        ),
        FacialRelationshipQuery(
            relationship_category="facial_contour_visual_balance",
            candidate_id="textured_quiff",
            target_facial_attribute="cheekbone_prominence",
            rule_id=None,
            requires_app_policies=(),
        ),
    )
    res_no_policy = evaluate_face_relationships_internal(
        ctx,
        corpus_documents=docs,
        relationship_queries=queries,
    )
    by_attr = {e.target_facial_attribute: e for e in res_no_policy.evaluations}
    assert by_attr["forehead_height_category"].overall_outcome == INELIGIBLE_KNOWLEDGE
    assert by_attr["jawline_shape"].overall_outcome == INELIGIBLE_KNOWLEDGE
    assert by_attr["cheekbone_prominence"].overall_outcome == UNSUPPORTED_KNOWLEDGE
    assert by_attr["forehead_height_category"].trace.consumed_personal_fields == ()


def test_confirmed_precedence_conflict_and_missing_uncertainty_handling(authoritative_corpus):
    docs, _, _ = authoritative_corpus
    # Confirmed jawline_shape='square' vs contradictory AI observation 'round'
    # Missing chin_shape -> UNKNOWN (never incompatibility)
    ctx = _build_ctx(
        owner=OwnerScope.authenticated(_OWNER_A),
        style_profile={
            "jawline_shape": "angular",
            "forehead_height_category": "medium",
            "attribute_evidence": {
                "jawline_shape": {
                    "value": "angular",
                    "source": "user",
                    "confirmed_by_user": True,
                    "status": "confirmed",
                }
            },
        },
        observations={
            "jawline_shape": FacialAttributeEvidence(
                value="rounded",
                status="estimated",
                source="ai_vision",
                confidence=0.65,
            )
        },
    )

    spec_jaw = SyntheticFacialRelationshipSpec(
        fixture_id="syn-jaw",
        relationship_category="face_beard_construction",
        candidate_id="full_beard",
        required_facial_attribute="jawline_shape",
        compatible_values=("angular",),
        incompatible_values=("rounded",),
    )
    spec_chin = SyntheticFacialRelationshipSpec(
        fixture_id="syn-chin",
        relationship_category="face_beard_construction",
        candidate_id="full_beard",
        required_facial_attribute="chin_shape",
        compatible_values=("rounded",),
        incompatible_values=("pointed",),
    )
    spec_forehead = SyntheticFacialRelationshipSpec(
        fixture_id="syn-forehead",
        relationship_category="face_hairstyle_construction",
        candidate_id="textured_quiff",
        required_facial_attribute="forehead_height_category",
        compatible_values=("medium",),
    )

    queries = (
        FacialRelationshipQuery(
            relationship_category="face_beard_construction",
            candidate_id="full_beard",
            target_facial_attribute="jawline_shape",
            requires_app_policies=(),
        ),
        FacialRelationshipQuery(
            relationship_category="face_beard_construction",
            candidate_id="full_beard",
            target_facial_attribute="chin_shape",
            requires_app_policies=(),
        ),
        FacialRelationshipQuery(
            relationship_category="face_hairstyle_construction",
            candidate_id="textured_quiff",
            target_facial_attribute="forehead_height_category",
            requires_app_policies=(),
        ),
    )
    specs = {
        "face_beard_construction:full_beard:jawline_shape": spec_jaw,
        "face_beard_construction:full_beard:chin_shape": spec_chin,
        "face_hairstyle_construction:textured_quiff:forehead_height_category": spec_forehead,
    }

    res = evaluate_face_relationships_internal(
        ctx,
        corpus_documents=docs,
        relationship_queries=queries,
        synthetic_specs=specs,
    )
    by_attr = {e.target_facial_attribute: e for e in res.evaluations}

    # Confirmed value preserved, conflict also surfaced honestly
    assert res.facial_input.fields["jawline_shape"].normalized_value == "angular"
    assert res.facial_input.fields["jawline_shape"].confirmed_by_user is True
    assert by_attr["jawline_shape"].overall_outcome == CONFLICTING_INFORMATION
    # Missing chin_shape -> UNKNOWN, not SUPPORTED_INCOMPATIBLE
    assert by_attr["chin_shape"].overall_outcome == UNKNOWN
    # Unrelated forehead_height_category is NOT discarded by jawline conflict
    assert by_attr["forehead_height_category"].overall_outcome == SUPPORTED_COMPATIBLE
    assert by_attr["forehead_height_category"].trace.consumed_personal_fields == (
        "appearance.face.forehead_height_category",
    )
    assert by_attr["forehead_height_category"].is_synthetic_evaluation is True
    assert by_attr["forehead_height_category"].synthetic_classification == "isolated_synthetic_fixture"
    assert by_attr["forehead_height_category"].trace.classification == "synthetic"


def test_caller_metadata_cannot_grant_eligibility_and_k6_restrictions(authoritative_corpus):
    docs, idx, digest = authoritative_corpus
    # Caller tries to pass metadata via KnowledgeMetadataSnapshot (descriptive only)
    ctx = _build_ctx(
        style_profile={"forehead_height_category": "tall"},
        knowledge_metadata=KnowledgeMetadataSnapshot(
            catalog_knowledge_version="v-test",
        ),
    )
    res = evaluate_face_relationships_internal(
        ctx,
        corpus_documents=docs,
        relationship_queries=(
            FacialRelationshipQuery(
                relationship_category="face_hairstyle_construction",
                candidate_id="textured_quiff",
                target_facial_attribute="forehead_height_category",
                rule_id="rule-hair-fringe-brow-coverage",
                requires_app_policies=(),
            ),
        ),
    )
    assert res.evaluations[0].overall_outcome == INELIGIBLE_KNOWLEDGE

    # Direct TrustedKnowledgeAuthorization construction is rejected
    direct_auth = TrustedKnowledgeAuthorization(
        domain="hair",
        purpose="decision_evaluation",
        gate_active=True,
    )
    direct_res = KnowledgeResolver.resolve(
        ctx,
        decision_task="facial_relationship_evaluation",
        queries=(
            KnowledgeQuery(
                domain="hair",
                rule_id="rule-hair-fringe-brow-coverage",
            ),
        ),
        corpus_index=idx,
        operational_source=CatalogKnowledgeSource(),
        authorization=direct_auth,
    )
    assert direct_res.items[0].eligibility.reason == "draft_not_eligible"

    # Direct TrustedKnowledgeAuthorization on a published doc is also rejected
    direct_pub = KnowledgeResolver.resolve(
        ctx,
        decision_task="facial_relationship_evaluation",
        queries=(KnowledgeQuery(domain="color", concept="navy"),),
        corpus_index=idx,
        operational_source=CatalogKnowledgeSource(),
        authorization=TrustedKnowledgeAuthorization(
            domain="color",
            purpose="decision_evaluation",
            gate_active=True,
        ),
    )
    assert direct_pub.items[0].eligibility.reason == "unverified_direct_authorization"


def test_isolated_authorized_k6_qualitative_rule_evaluation(authoritative_corpus):
    docs, _, _ = authoritative_corpus
    # Create an isolated test-only published copy of rule-hair-fringe-brow-coverage
    base_doc = next(d for d in docs if d["doc_id"] == "rule-hair-fringe-brow-coverage")
    test_rule = {
        **base_doc,
        "status": "published",
        "published_at": "2026-06-01T00:00:00Z",
        "claims": [
            {
                **c,
                "evidence": [{"kind": "local", "doc_id": "term-navy"}],
                "applicability": {
                    **c["applicability"],
                    "conditions": base_doc["payload"]["when"],
                },
                "review": {
                    "document_version": base_doc["version"],
                    "reviewer": "reviewer-a",
                    "reviewed_at": _NOW.isoformat(),
                },
            }
            for c in base_doc["claims"]
        ],
    }
    test_docs = [test_rule if d["doc_id"] == "rule-hair-fringe-brow-coverage" else d for d in docs]
    test_idx = corpus.build_index(test_docs)
    test_digest = corpus.content_digest(test_docs)
    by_id = test_idx["by_id"]

    review_digest = corpus.qualitative_rule_digest(test_rule, by_id, release=False)
    release_digest = corpus.qualitative_rule_digest(test_rule, by_id, release=True)
    anchor = TrustAnchor(
        authority_id="test-authority-d22",
        trusted_reviewers=frozenset({"reviewer-a"}),
        trusted_usage_approvers=frozenset({"usage-approver-b"}),
        trusted_release_authorizers=frozenset({"release-owner-c"}),
        trusted_withdrawers=frozenset({"release-owner-c"}),
        hmac_secret=b"test-secret-key-d22",
        require_hmac=True,
        test_only=True,
    )
    receipt = {
        "receipt_id": "rcpt-d22",
        "schema_version": 1,
        "doc_id": "rule-hair-fringe-brow-coverage",
        "version": test_rule["version"],
        "purpose": "ranking",
        "state": "active",
        "corpus_digest": test_digest,
        "review": {
            "decision": "approved",
            "digest": review_digest,
            "claims": [
                {
                    "claim_id": test_rule["claims"][0]["claim_id"],
                    "k4_reviewer": "reviewer-a",
                    "reviewed_at": _NOW.isoformat(),
                    "qualification_ref": "qual-1",
                    "approval_event": "evt-1",
                }
            ],
        },
        "usage": {
            "decision": "approved",
            "digest": review_digest,
            "actor": "usage-approver-b",
            "decided_at": _NOW.isoformat(),
            "scope": test_rule["claims"][0]["applicability"]["scope"],
            "usage_purpose": "ranking",
            "sources": [{"kind": "local", "reference": "term-navy", "locator": None}],
            "approval_event": "evt-1",
        },
        "release": {
            "decision": "authorized",
            "digest": release_digest,
            "actor": "release-owner-c",
            "decided_at": _NOW.isoformat(),
            "approval_event": "evt-1",
        },
    }
    signed = sign_bundle_for_tests(
        {"format_version": 1, "bundle_id": "bundle-d22", "receipts": [receipt]},
        authority_id="test-authority-d22",
        hmac_secret=b"test-secret-key-d22",
    )
    bundle = verify_receipt_bundle_data(
        signed,
        documents=test_docs,
        trust_anchor=anchor,
        now=_NOW,
    )
    assert bundle.bundle_status == "verified"

    ctx = _build_ctx(style_profile={"forehead_height_category": "tall"})
    res = evaluate_face_relationships_internal(
        ctx,
        domain="hair",
        corpus_documents=test_docs,
        receipt_bundle=bundle,
        allow_test_only=True,
        expected_corpus_digest=test_digest,
        usage_purpose="ranking",
        knowledge_queries=(
            KnowledgeQuery(
                domain="hair",
                rule_id="rule-hair-fringe-brow-coverage",
                usage_purpose="ranking",
            ),
        ),
        relationship_queries=(
            FacialRelationshipQuery(
                relationship_category="face_hairstyle_construction",
                candidate_id="textured_quiff",
                target_facial_attribute="forehead_height_category",
                rule_id="rule-hair-fringe-brow-coverage",
                requires_app_policies=(),
            ),
        ),
    )
    ev = res.evaluations[0]
    assert ev.overall_outcome == CONDITIONAL_FEASIBILITY, f"eligibility={ev.trace.eligibility_result}"
    assert ev.is_synthetic_evaluation is False
    assert ev.test_only is True
    assert ev.usage_eligible is True
    assert ev.customer_eligible is False
    assert ev.knowledge_origin == "ffo_rule"
    assert ev.evaluation_mode == "isolated_test_only"
    assert ev.authorization_scope == "isolated_test_only_receipt"
    assert ev.synthetic_classification == "isolated_test_only_receipt"
    assert ev.trace.classification == "isolated_test_only"
    assert ev.trace.test_only is True
    assert ev.trace.customer_eligible is False
    assert ev.trace.usage_eligible is True
    assert ev.trace.knowledge_origin == "ffo_rule"
    assert ev.trace.evaluation_mode == "isolated_test_only"
    assert ev.trace.authorization_scope == "isolated_test_only_receipt"
    assert ev.trace.decision_influence == {"score": False, "ranking": False, "explanation": False}
    assert ev.trace.score_influence is False


def test_d21_maintenance_zero_minutes_verification_and_legacy_parity(authoritative_corpus):
    docs, _, _ = authoritative_corpus
    ctx = _build_ctx(
        face_shape="oval",
        style_profile={"face_shape": "oval", "hair_length_cm": 10.0},
    )

    # Zero available minutes without candidate demand must NOT be incompatibility
    res_no_demand = evaluate_hairstyle_pilot_internal(
        ctx,
        corpus_documents=docs,
        available_daily_minutes=0,
    )
    ev_no_demand = next(
        e for e in res_no_demand.candidate_evaluations if e.candidate_id == "textured_quiff"
    )
    assert ev_no_demand.maintenance_feasibility.status == POLICY_BLOCKED

    # Zero available minutes with required_daily_minutes=0 -> SUPPORTED_FEASIBLE
    spec_zero = SyntheticConstraintSpec(
        fixture_id="zero-demand",
        candidate_code="textured_quiff",
        domain="hair",
        required_daily_minutes=0,
    )
    res_zero_demand = evaluate_hairstyle_pilot_internal(
        ctx,
        corpus_documents=docs,
        available_daily_minutes=0,
        synthetic_constraints={"textured_quiff": spec_zero},
    )
    ev_zero = next(
        e for e in res_zero_demand.candidate_evaluations if e.candidate_id == "textured_quiff"
    )
    assert ev_zero.maintenance_feasibility.status == SUPPORTED_FEASIBLE

    # Legacy parity & dormant gates
    src = CatalogKnowledgeSource()
    app = AppearanceProfile(
        faceShape="oval", skinTone="w02", bodyType="slim", styleType="smart_casual"
    )
    legacy_hair = analysis_rules.recommend_hairstyle(src, app)
    d1_hair = evaluate_hairstyle_internal(ctx)
    assert d1_hair.recommendation.top.id == legacy_hair.top.id
    assert [l.id for l in d1_hair.recommendation.alternatives] == [
        l.id for l in legacy_hair.alternatives
    ]

    legacy_groom = grooming_rules.recommend_grooming(src, app)
    d1_groom = evaluate_grooming_internal(ctx)
    assert d1_groom.recommendation.top.id == legacy_groom.top.id
    assert [l.id for l in d1_groom.recommendation.alternatives] == [
        l.id for l in legacy_groom.alternatives
    ]

    assert all(not g.active for g in inspect_guidance_gate_dormancy())
