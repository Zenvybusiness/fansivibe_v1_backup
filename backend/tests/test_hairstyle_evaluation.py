"""Focused verification tests for Module 4 D2.3 Hairstyle Intelligence."""

from __future__ import annotations

import ast
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

import pytest

from app.application.hairstyle_consumer import evaluate_hairstyle_internal
from app.application.hairstyle_evaluation import evaluate_hairstyle_intelligence_internal
from app.application.knowledge_gates import inspect_guidance_gate_dormancy
from app.application.knowledge_resolution import resolve_domain_knowledge
from app.data.ffo import corpus
from app.data.ffo.approval_receipts import TrustAnchor, sign_bundle_for_tests, verify_receipt_bundle_data
from app.domain.facial_profile import FacialAttributeEvidence
from app.domain.hair_beard_observations import HairBeardObservations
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
    SUPPORTED_INCOMPATIBLE,
    UNKNOWN,
    UNSUPPORTED_KNOWLEDGE,
)
from app.domain.services.context_builder import ContextBuilder, OwnerIsolationError
from app.domain.services.decision_context import (
    KnowledgeMetadataSnapshot,
    LearningControls,
    OwnerScope,
)
from app.domain.services.face_evaluation import FacialRelationshipQuery
from app.domain.services.grooming_consumer import evaluate_grooming_from_combined_input
from app.domain.services.hairstyle_evaluation import (
    HAIR_ATTRIBUTE_FIELDS,
    SyntheticHairstyleConstraintSpec,
)
from app.domain.services.knowledge_resolver import (
    KnowledgeQuery,
    KnowledgeResolver,
    TrustedKnowledgeAuthorization,
)
from app.domain.value_objects import AppearanceProfile, HairstylePreferences
from app.infrastructure.external.knowledge import CatalogKnowledgeSource

_NOW = datetime(2026, 12, 9, 12, 0, tzinfo=timezone.utc)
_OWNER_A = "11111111-1111-1111-1111-111111111111"
_BACKEND_ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def authoritative_corpus():
    docs = corpus.load_documents()
    idx = corpus.build_index(docs)
    digest = corpus.content_digest(docs)
    return docs, idx, digest


def _build_ctx(
    *,
    face_shape: str | None = "oval",
    style_profile: dict | None = None,
    observations: dict | None = None,
    preferred_looks: frozenset[str] = frozenset(),
    excluded_looks: frozenset[str] = frozenset(),
    structured_goals: tuple[dict, ...] = (),
    learning_enabled: bool = True,
    authenticated: bool = True,
    owner: OwnerScope | None = None,
    knowledge_metadata: KnowledgeMetadataSnapshot | None = None,
):
    app = AppearanceProfile(
        faceShape=face_shape or "",
        skinTone="w02",
        bodyType="slim",
        styleType="smart_casual",
        sourceRunId="run-d23",
    )
    resolved_owner = owner or (
        OwnerScope.authenticated(_OWNER_A) if authenticated else OwnerScope.guest()
    )
    return ContextBuilder.build(
        owner=resolved_owner,
        legacy_appearance=app,
        preferences={"structured_goals": list(structured_goals)} if structured_goals else None,
        preferred_look_ids=preferred_looks,
        excluded_look_ids=excluded_looks,
        style_profile=style_profile,
        observations=observations,
        learning_controls=LearningControls(enabled=learning_enabled),
        knowledge=knowledge_metadata,
        evaluation_time=_NOW,
    )


def test_pure_domain_boundary_and_contract_reuse(authoritative_corpus):
    """D2.3 domain module has 0 forbidden imports and reuses D2.1/D2.2 contracts."""
    target = _BACKEND_ROOT / "app/domain/services/hairstyle_evaluation.py"
    tree = ast.parse(target.read_text())
    forbidden: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name.startswith(("fastapi", "sqlalchemy", "httpx", "app.application", "app.infrastructure")):
                    forbidden.append(alias.name)
        elif isinstance(node, ast.ImportFrom) and node.module:
            if node.module.startswith(("fastapi", "sqlalchemy", "httpx", "app.application", "app.infrastructure")):
                forbidden.append(node.module)
    assert forbidden == []

    docs, _, _ = authoritative_corpus
    ctx = _build_ctx(face_shape="oval", style_profile={"face_shape": "oval"})
    res = evaluate_hairstyle_intelligence_internal(ctx, corpus_documents=docs)
    assert len(res.candidate_evaluations) == 4
    ev = next(e for e in res.candidate_evaluations if e.candidate_id == "textured_quiff")
    assert ev.operational_face_shape_compatibility.status == SUPPORTED_COMPATIBLE
    assert ev.detailed_facial_relationship.status == POLICY_BLOCKED
    assert ev.texture_feasibility.status == INELIGIBLE_KNOWLEDGE
    assert ev.maintenance_feasibility.status == POLICY_BLOCKED
    assert ev.identity_mapping.mapping_kind == "related"
    assert ev.identity_mapping.exact_construction_equivalent is False
    assert ev.trace.score_influence is False
    assert ev.trace.ranking_influence is False
    assert ev.trace.explanation_influence is False
    assert ev.customer_eligible is False


def test_hair_boundary_evidence_unknowns_and_no_inferences(authoritative_corpus):
    """All 11 hair fields preserve evidence, conflicts, cowlick=False vs None, and no fabrication."""
    docs, _, _ = authoritative_corpus
    ctx = _build_ctx(
        style_profile={
            "hair_color": "black",
            "hair_type": "straight",
            "hair_length_category": "short",
            "hair_texture": "medium",
            "cowlick_present": False,
        },
        observations={
            "hair_texture": FacialAttributeEvidence(
                value="fine",
                status="estimated",
                source="ai_vision",
                confidence=0.65,
            )
        },
    )
    res = evaluate_hairstyle_intelligence_internal(ctx, corpus_documents=docs)
    fields = res.hair_input.fields
    assert set(fields.keys()) == set(HAIR_ATTRIBUTE_FIELDS)
    assert fields["hair_texture"].normalized_value == "medium"
    assert fields["hair_texture"].has_conflict is True
    assert fields["hair_length_cm"].is_missing is True
    assert fields["cowlick_present"].value is False
    assert fields["cowlick_present"].is_missing is False
    assert fields["hair_growth_direction"].is_missing is True

    # Missing cowlick (None) must stay is_missing=True
    ctx_none = _build_ctx(style_profile={"hair_type": "straight"})
    res_none = evaluate_hairstyle_intelligence_internal(ctx_none, corpus_documents=docs)
    assert res_none.hair_input.fields["cowlick_present"].value is None
    assert res_none.hair_input.fields["cowlick_present"].is_missing is True
    assert res_none.hair_input.fields["hair_texture"].is_missing is True
    assert res_none.hair_input.fields["hair_density"].is_missing is True


def test_synthetic_construction_maintenance_transformation_and_preferences(authoritative_corpus):
    """Isolated synthetic fixtures verify texture, density, length, regional length, cowlick, maintenance, and preferences."""
    docs, _, _ = authoritative_corpus
    ctx = _build_ctx(
        face_shape="oval",
        style_profile={
            "face_shape": "oval",
            "hair_texture": "fine",
            "hair_density": "medium",
            "hair_length_cm": 5.0,
            "cowlick_present": True,
            "current_hairstyle_id": "french_crop",
        },
        preferred_looks=frozenset({"textured_quiff"}),
        excluded_looks=frozenset({"side_part"}),
        structured_goals=({"category": "hair", "desiredChanges": "more volume"},),
    )

    spec_quiff = SyntheticHairstyleConstraintSpec(
        fixture_id="syn-quiff",
        candidate_id="textured_quiff",
        allowed_textures=("coarse",),
        allowed_densities=("medium", "dense"),
        min_length_cm=8.0,
        incompatible_cowlick=True,
        required_daily_minutes=5,
    )
    spec_pomp = SyntheticHairstyleConstraintSpec(
        fixture_id="syn-pomp-regional",
        candidate_id="classic_pompadour",
        regional_length_requirements={"front": 10.0, "sides": 3.0},
        required_volume="high",
        required_daily_minutes=0,
    )

    res = evaluate_hairstyle_intelligence_internal(
        ctx,
        corpus_documents=docs,
        available_daily_minutes=0,
        synthetic_constraints={"textured_quiff": spec_quiff, "classic_pompadour": spec_pomp},
    )
    by_id = {e.candidate_id: e for e in res.candidate_evaluations}

    quiff = by_id["textured_quiff"]
    assert quiff.is_synthetic_evaluation is True
    assert quiff.customer_eligible is False
    assert quiff.trace.classification == "synthetic"
    assert quiff.authorization_scope == "synthetic_only"
    assert quiff.texture_feasibility.status == SUPPORTED_CONSTRAINT
    assert quiff.density_and_volume_feasibility.status == SUPPORTED_FEASIBLE
    assert quiff.length_construction_feasibility.status == SUPPORTED_CONSTRAINT
    assert quiff.hairline_and_growth_feasibility.status == SUPPORTED_CONSTRAINT
    assert quiff.transformation_feasibility.status == UNKNOWN
    assert quiff.maintenance_feasibility.status == SUPPORTED_CONSTRAINT
    assert quiff.preference_alignment.status == SUPPORTED_COMPATIBLE

    pomp = by_id["classic_pompadour"]
    assert pomp.length_construction_feasibility.status == UNKNOWN
    assert "appearance.hair.regional_lengths" in pomp.length_construction_feasibility.missing_personal_fields
    assert pomp.density_and_volume_feasibility.status == UNSUPPORTED_KNOWLEDGE
    assert pomp.maintenance_feasibility.status == SUPPORTED_FEASIBLE
    assert pomp.preference_alignment.status == POLICY_BLOCKED

    # Zero minutes without candidate demand -> POLICY_BLOCKED (POL-18), never SUPPORTED_CONSTRAINT
    undercut = by_id["brushed_up_undercut"]
    assert undercut.maintenance_feasibility.status == POLICY_BLOCKED
    assert "side_part" not in by_id  # excluded by legacy filter_candidates


def test_isolated_receipt_classification_and_auth_safeguards(authoritative_corpus):
    """Isolated test-only receipt is never misrepresented as authoritative customer-ready evaluation."""
    docs, idx, _ = authoritative_corpus
    base_doc = next(d for d in docs if d["doc_id"] == "rule-hair-fringe-brow-coverage")
    test_rule = {
        **base_doc,
        "status": "published",
        "published_at": "2026-06-01T00:00:00Z",
        "claims": [
            {
                **c,
                "evidence": [{"kind": "local", "doc_id": "term-navy"}],
                "applicability": {**c["applicability"], "conditions": base_doc["payload"]["when"]},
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

    anchor = TrustAnchor(
        authority_id="test-authority-d23",
        trusted_reviewers=frozenset({"reviewer-a"}),
        trusted_usage_approvers=frozenset({"usage-approver-b"}),
        trusted_release_authorizers=frozenset({"release-owner-c"}),
        trusted_withdrawers=frozenset({"release-owner-c"}),
        hmac_secret=b"test-secret-key-d23",
        require_hmac=True,
        test_only=True,
    )
    rev_d = corpus.qualitative_rule_digest(test_rule, by_id, release=False)
    rel_d = corpus.qualitative_rule_digest(test_rule, by_id, release=True)
    receipt = {
        "receipt_id": "rcpt-d23",
        "schema_version": 1,
        "doc_id": "rule-hair-fringe-brow-coverage",
        "version": test_rule["version"],
        "purpose": "ranking",
        "state": "active",
        "corpus_digest": test_digest,
        "review": {
            "decision": "approved",
            "digest": rev_d,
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
            "digest": rev_d,
            "actor": "usage-approver-b",
            "decided_at": _NOW.isoformat(),
            "scope": test_rule["claims"][0]["applicability"]["scope"],
            "usage_purpose": "ranking",
            "sources": [{"kind": "local", "reference": "term-navy", "locator": None}],
            "approval_event": "evt-1",
        },
        "release": {
            "decision": "authorized",
            "digest": rel_d,
            "actor": "release-owner-c",
            "decided_at": _NOW.isoformat(),
            "approval_event": "evt-1",
        },
    }
    signed = sign_bundle_for_tests(
        {"format_version": 1, "bundle_id": "bundle-d23", "receipts": [receipt]},
        authority_id="test-authority-d23",
        hmac_secret=b"test-secret-key-d23",
    )
    bundle = verify_receipt_bundle_data(signed, documents=test_docs, trust_anchor=anchor, now=_NOW)
    assert bundle.bundle_status == "verified"

    ctx = _build_ctx(style_profile={"forehead_height_category": "tall"})
    res = evaluate_hairstyle_intelligence_internal(
        ctx,
        corpus_documents=test_docs,
        receipt_bundle=bundle,
        allow_test_only=True,
        expected_corpus_digest=test_digest,
        usage_purpose="ranking",
        queries=(
            KnowledgeQuery(domain="hair", catalog_code="textured_quiff", usage_purpose="ranking"),
            KnowledgeQuery(domain="hair", rule_id="rule-hair-fringe-brow-coverage", usage_purpose="ranking"),
        ),
        facial_queries=(
            FacialRelationshipQuery(
                relationship_category="face_hairstyle_construction",
                candidate_id="textured_quiff",
                target_facial_attribute="forehead_height_category",
                rule_id="rule-hair-fringe-brow-coverage",
                requires_app_policies=(),
            ),
        ),
    )
    quiff = next(e for e in res.candidate_evaluations if e.candidate_id == "textured_quiff")
    assert quiff.detailed_facial_relationship.status == CONDITIONAL_FEASIBILITY
    assert quiff.test_only is True
    assert quiff.customer_eligible is False
    assert quiff.evaluation_mode == "isolated_test_only"
    assert quiff.authorization_scope == "isolated_test_only_receipt"
    assert quiff.trace.classification == "isolated_test_only"
    assert quiff.trace.customer_eligible is False

    # Wrong snapshot binding, wrong purpose, wrong revision, and direct auth all fail closed
    bad_digest = resolve_domain_knowledge(
        ctx,
        decision_task="hairstyle_recommendation",
        domain="hair",
        queries=(KnowledgeQuery(domain="hair", rule_id="rule-hair-fringe-brow-coverage", usage_purpose="ranking"),),
        corpus_documents=test_docs,
        receipt_bundle=bundle,
        allow_test_only=True,
        expected_corpus_digest="0" * 64,
        usage_purpose="ranking",
    )
    assert bad_digest.knowledge_result.items[0].eligibility.eligible is False

    # Wrong purpose on qualitative rule receipt -> usage_purpose_mismatch
    bad_purpose = resolve_domain_knowledge(
        ctx,
        decision_task="hairstyle_recommendation",
        domain="hair",
        queries=(KnowledgeQuery(domain="hair", rule_id="rule-hair-fringe-brow-coverage", usage_purpose="explanation"),),
        corpus_documents=test_docs,
        receipt_bundle=bundle,
        allow_test_only=True,
        expected_corpus_digest=test_digest,
        usage_purpose="ranking",
    )
    assert bad_purpose.knowledge_result.items[0].eligibility.customer_eligible is False
    assert bad_purpose.knowledge_result.items[0].eligibility.eligible is False
    assert bad_purpose.knowledge_result.items[0].eligibility.reason == "usage_purpose_mismatch"

    direct_auth = TrustedKnowledgeAuthorization(domain="hair", purpose="ranking", gate_active=True)
    direct_res = KnowledgeResolver.resolve(
        ctx,
        decision_task="hairstyle_recommendation",
        queries=(KnowledgeQuery(domain="hair", rule_id="rule-hair-fringe-brow-coverage", usage_purpose="ranking"),),
        corpus_index=test_idx,
        operational_source=CatalogKnowledgeSource(),
        authorization=direct_auth,
    )
    assert direct_res.items[0].eligibility.eligible is False


def test_legacy_parity_owner_isolation_and_dormant_gates(authoritative_corpus):
    """Exact D1.4A/legacy parity, guest/owner isolation, and dormant K8-K14 gates."""
    docs, _, digest = authoritative_corpus
    assert len(docs) == 489
    assert digest == "6836d8e7ac7ea78615930631030bc3f533e770b1a2afcc81993f45ec21fc9b98"
    assert all(not g.active for g in inspect_guidance_gate_dormancy())

    ctx = _build_ctx(face_shape="square", style_profile={"face_shape": "square"})
    res = evaluate_hairstyle_intelligence_internal(ctx, corpus_documents=docs)
    d1_hair = evaluate_hairstyle_internal(ctx)
    legacy_hair = analysis_rules.recommend_hairstyle(
        CatalogKnowledgeSource(),
        AppearanceProfile(faceShape="square", skinTone="w02", bodyType="slim", styleType="smart_casual"),
    )

    assert res.legacy_consumer_result.recommendation.top.id == d1_hair.recommendation.top.id == legacy_hair.top.id
    assert [l.id for l in res.legacy_consumer_result.recommendation.alternatives] == [
        l.id for l in legacy_hair.alternatives
    ]

    # Grooming parity untouched
    legacy_groom = grooming_rules.recommend_grooming(
        CatalogKnowledgeSource(),
        AppearanceProfile(faceShape="square", skinTone="w02", bodyType="slim", styleType="smart_casual"),
    )
    combined_groom = resolve_domain_knowledge(
        ctx,
        decision_task="beard_recommendation",
        domain="grooming",
        queries=(),
        corpus_documents=docs,
    )
    d1_groom = evaluate_grooming_from_combined_input(
        combined_groom, knowledge_source=CatalogKnowledgeSource()
    )
    assert d1_groom.recommendation.top.id == legacy_groom.top.id

    # Guest isolation
    guest_ctx = _build_ctx(authenticated=False)
    guest_res = evaluate_hairstyle_intelligence_internal(guest_ctx, corpus_documents=docs)
    assert guest_res.legacy_consumer_result.personalization_used is False
    with pytest.raises(ValueError):
        OwnerScope(is_authenticated=False, owner_id=_OWNER_A)
