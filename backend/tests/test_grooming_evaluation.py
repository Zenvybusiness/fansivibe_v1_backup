"""Focused verification tests for Module 4 D2.4 Beard and Grooming Intelligence."""

from __future__ import annotations

import ast
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

import pytest

from app.application.grooming_consumer import evaluate_grooming_internal
from app.application.grooming_evaluation import evaluate_grooming_intelligence_internal
from app.application.knowledge_gates import inspect_guidance_gate_dormancy
from app.application.knowledge_resolution import resolve_domain_knowledge
from app.data.ffo import corpus
from app.data.ffo.approval_receipts import (
    TrustAnchor,
    sign_bundle_for_tests,
    verify_receipt_bundle_data,
)
from app.domain.services import grooming_rules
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
    evaluate_grooming_feasibility_pilot,
)
from app.domain.services.context_builder import ContextBuilder, OwnerIsolationError
from app.domain.services.decision_context import (
    KnowledgeMetadataSnapshot,
    LearningControls,
    OwnerScope,
)
from app.domain.services.face_evaluation import (
    FacialRelationshipQuery,
    SyntheticFacialRelationshipSpec,
)
from app.domain.services.grooming_evaluation import (
    BEARD_ATTRIBUTE_FIELDS,
    BEARD_DETAIL_FIELDS,
    SyntheticGroomingConstraintSpec,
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
        sourceRunId="run-d24",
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
    """D2.4 domain module has 0 forbidden imports and reuses D2.1/D2.2 contracts."""
    target = _BACKEND_ROOT / "app/domain/services/grooming_evaluation.py"
    tree = ast.parse(target.read_text())
    forbidden: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name.startswith(
                    ("fastapi", "sqlalchemy", "httpx", "app.application", "app.infrastructure")
                ):
                    forbidden.append(alias.name)
        elif isinstance(node, ast.ImportFrom) and node.module:
            if node.module.startswith(
                ("fastapi", "sqlalchemy", "httpx", "app.application", "app.infrastructure")
            ):
                forbidden.append(node.module)
    assert forbidden == []

    docs, _, _ = authoritative_corpus
    ctx = _build_ctx(face_shape="oval", style_profile={"face_shape": "oval"})
    res = evaluate_grooming_intelligence_internal(ctx, corpus_documents=docs)
    assert res.decision_task == "beard_recommendation"
    assert res.journey == "beard"
    assert len(res.candidate_evaluations) == 4
    assert res.score_influence is False
    assert res.ranking_influence is False
    assert res.explanation_influence is False
    for ev in res.candidate_evaluations:
        assert len(ev.dimensions) == 12
        assert ev.customer_eligible is False
        assert ev.is_synthetic_evaluation is False
        assert ev.trace.score_influence is False
        assert ev.trace.ranking_influence is False
        assert ev.trace.explanation_influence is False
        assert ev.detailed_facial_relationship.status in (POLICY_BLOCKED, INELIGIBLE_KNOWLEDGE, UNSUPPORTED_KNOWLEDGE)


def test_beard_presence_tristate_atomic_clear_and_stale_protection(authoritative_corpus):
    """Preserves beard_present=True/False/None, 7-field atomic clear, and stale protection."""
    docs, _, _ = authoritative_corpus

    # 1. beard_present=True preserves all 7 BEARD_DETAILS without fabricating confidence
    ctx_true = _build_ctx(
        style_profile={
            "face_shape": "oval",
            "beard_present": True,
            "current_beard_style_id": "classic_stubble",
            "beard_density": "medium",
            "beard_length_category": "short",
            "beard_length_cm": 1.2,
            "beard_color": "dark_brown",
            "beard_coverage_pattern": "even",
            "beard_growth_direction": "downward",
        }
    )
    res_true = evaluate_grooming_intelligence_internal(ctx_true, corpus_documents=docs)
    assert res_true.beard_input.beard_present is True
    assert res_true.beard_input.beard_details_cleared is False
    assert set(res_true.beard_input.fields.keys()) == set(BEARD_ATTRIBUTE_FIELDS)
    assert res_true.beard_input.fields["beard_density"].normalized_value == "medium"
    assert res_true.beard_input.fields["beard_density"].confidence is None
    assert res_true.candidate_evaluations[0].current_beard_state.status == SUPPORTED_FEASIBLE

    # 2. beard_present=False atomically clears all 7 BEARD_DETAILS even if stale data supplied
    ctx_false = _build_ctx(
        style_profile={
            "face_shape": "oval",
            "beard_present": False,
            "current_beard_style_id": "full_beard",
            "beard_density": "dense",
            "beard_length_category": "medium",
            "beard_length_cm": 3.5,
            "beard_color": "black",
            "beard_coverage_pattern": "even",
            "beard_growth_direction": "downward",
        }
    )
    res_false = evaluate_grooming_intelligence_internal(ctx_false, corpus_documents=docs)
    assert res_false.beard_input.beard_present is False
    assert res_false.beard_input.beard_details_cleared is True
    for field_name in BEARD_DETAIL_FIELDS:
        assert res_false.beard_input.fields[field_name].normalized_value is None
        assert res_false.beard_input.fields[field_name].status == "cleared"
    ev0 = res_false.candidate_evaluations[0]
    assert ev0.current_beard_state.status == CONDITIONAL_FEASIBILITY
    # Future beard candidates are NOT excluded just because beard_present=False
    assert len(res_false.candidate_evaluations) == 4
    assert ev0.transformation_feasibility.status == UNKNOWN

    # 3. beard_present=None preserves unknown without becoming False
    ctx_none = _build_ctx(style_profile={"face_shape": "oval"})
    res_none = evaluate_grooming_intelligence_internal(ctx_none, corpus_documents=docs)
    assert res_none.beard_input.beard_present is None
    assert res_none.beard_input.beard_details_cleared is False
    assert res_none.candidate_evaluations[0].current_beard_state.status == UNKNOWN


def test_synthetic_density_coverage_length_growth_and_maintenance(authoritative_corpus):
    """Isolated synthetic fixtures verify density, coverage, regional gaps, length, growth, and maintenance."""
    docs, _, _ = authoritative_corpus
    ctx = _build_ctx(
        style_profile={
            "face_shape": "oval",
            "beard_present": True,
            "beard_density": "sparse",
            "beard_coverage_pattern": "even",
            "beard_length_category": "short",
            "beard_length_cm": 1.0,
            "beard_growth_direction": "downward",
        }
    )

    spec_full = SyntheticGroomingConstraintSpec(
        fixture_id="synth-full-beard",
        required_density="dense",
        required_coverage="even",
        min_length_cm=2.5,
        required_growth_direction="downward",
        required_daily_minutes=10,
    )
    spec_regional = SyntheticGroomingConstraintSpec(
        fixture_id="synth-regional-gap",
        required_regions=("chin", "moustache"),
        requires_connected_regions=True,
        required_regional_lengths={"chin": 2.0, "cheeks": 0.5},
        required_daily_minutes=0,
    )

    res = evaluate_grooming_intelligence_internal(
        ctx,
        corpus_documents=docs,
        available_daily_minutes=0,
        synthetic_constraints={
            "full_beard": spec_full,
            "structured_goatee": spec_regional,
        },
    )
    by_id = {e.candidate_id: e for e in res.candidate_evaluations}

    full = by_id["full_beard"]
    assert full.is_synthetic_evaluation is True
    assert full.customer_eligible is False
    assert full.trace.synthetic_classification == "isolated_synthetic_fixture"
    assert full.density_feasibility.status == SUPPORTED_CONSTRAINT
    assert full.coverage_and_connectedness_feasibility.status == SUPPORTED_FEASIBLE
    assert full.length_and_construction_feasibility.status == SUPPORTED_CONSTRAINT
    assert full.growth_related_feasibility.status == SUPPORTED_FEASIBLE
    assert full.transformation_feasibility.status == CONDITIONAL_FEASIBILITY
    assert full.maintenance_feasibility.status == SUPPORTED_CONSTRAINT  # 0 < 10

    goatee = by_id["structured_goatee"]
    # General coverage/length cannot satisfy regional/connectedness requirements -> UNKNOWN
    assert goatee.coverage_and_connectedness_feasibility.status == UNKNOWN
    assert goatee.length_and_construction_feasibility.status == UNKNOWN
    # 0 available vs 0 demand -> SUPPORTED_FEASIBLE
    assert goatee.maintenance_feasibility.status == SUPPORTED_FEASIBLE

    # 0 available WITHOUT candidate demand -> POLICY_BLOCKED (POL-18), never SUPPORTED_CONSTRAINT
    stubble = by_id["classic_stubble"]
    assert stubble.maintenance_feasibility.status == POLICY_BLOCKED
    assert "POL-18" in stubble.maintenance_feasibility.policy_blockers


def test_journey_separation_and_explicit_preferences(authoritative_corpus):
    """General grooming ignores requested_beard_style and leaves beard dimensions not_evaluated."""
    docs, _, _ = authoritative_corpus
    ctx = _build_ctx(
        face_shape="oval",
        preferred_looks=frozenset({"classic_stubble"}),
        excluded_looks=frozenset({"full_beard"}),
        structured_goals=(
            {
                "category": "grooming",
                "subject": "beard",
                "desired_outcome": "neat stubble",
                "priority": "high",
                "status": "planned",
            },
        ),
    )

    # 1. General grooming journey ignores requested_beard_style and does not require beard fields
    res_gen = evaluate_grooming_intelligence_internal(
        ctx,
        journey="grooming",
        requested_beard_style="full_beard",
        corpus_documents=docs,
    )
    assert res_gen.journey == "grooming"
    assert res_gen.legacy_consumer_result.requested_beard_style_applied is None
    ev_stubble = next(e for e in res_gen.candidate_evaluations if e.candidate_id == "classic_stubble")
    assert ev_stubble.current_beard_state.status == NOT_EVALUATED
    assert ev_stubble.density_feasibility.status == NOT_EVALUATED
    assert ev_stubble.coverage_and_connectedness_feasibility.status == NOT_EVALUATED
    assert ev_stubble.length_and_construction_feasibility.status == NOT_EVALUATED
    assert ev_stubble.growth_related_feasibility.status == NOT_EVALUATED
    assert ev_stubble.transformation_feasibility.status == NOT_EVALUATED
    assert ev_stubble.general_grooming_applicability.status == POLICY_BLOCKED
    assert ev_stubble.explicit_preference_alignment.status == SUPPORTED_COMPATIBLE

    # 2. Beard journey applies requested_beard_style and blocks structured_goals under POL-15
    res_beard = evaluate_grooming_intelligence_internal(
        ctx,
        journey="beard",
        requested_beard_style="goatee",
        corpus_documents=docs,
    )
    assert res_beard.legacy_consumer_result.requested_beard_style_applied == "structured_goatee"
    ev_goatee = next(e for e in res_beard.candidate_evaluations if e.candidate_id == "structured_goatee")
    assert ev_goatee.explicit_preference_alignment.status == SUPPORTED_COMPATIBLE
    # Candidate without explicit preferred_look_id hits structured_goals -> POL-15 blocked
    ev_m = next(e for e in res_beard.candidate_evaluations if e.candidate_id == "goatee_with_mustache")
    assert ev_m.explicit_preference_alignment.status == POLICY_BLOCKED
    assert "POL-15" in ev_m.explicit_preference_alignment.policy_blockers


def test_authorization_classification_mixed_result_and_parity(authoritative_corpus):
    """Verifies D2.3 auth classification, mixed-result isolation, snapshot checks, and D1.4B/D2.1 parity."""
    docs, idx, digest = authoritative_corpus
    ctx = _build_ctx(
        face_shape="oval",
        style_profile={"face_shape": "oval", "beard_present": True, "beard_density": "medium"},
    )

    # Test-only receipt forces customer_eligible=False and explanation_eligible=False
    import copy

    test_docs = copy.deepcopy(docs)
    for d in test_docs:
        if d.get("doc_id") == "rule-grooming-facial-visual-effects":
            d["status"] = "published"
            test_rule = d
            break
    test_idx = corpus.build_index(test_docs)
    test_by_id = test_idx["by_id"]
    test_digest = corpus.content_digest(test_docs)
    anchor = TrustAnchor(
        authority_id="test-authority-d24",
        trusted_reviewers=frozenset({"reviewer-a"}),
        trusted_usage_approvers=frozenset({"usage-approver-b"}),
        trusted_release_authorizers=frozenset({"release-owner-c"}),
        trusted_withdrawers=frozenset({"release-owner-c"}),
        hmac_secret=b"test-secret-key-d24",
        require_hmac=True,
        test_only=True,
    )
    rev_d = corpus.qualitative_rule_digest(test_rule, test_by_id, release=False)
    rel_d = corpus.qualitative_rule_digest(test_rule, test_by_id, release=True)
    receipt = {
        "receipt_id": "rcpt-d24",
        "schema_version": 1,
        "doc_id": "rule-grooming-facial-visual-effects",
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
            "sources": [{"kind": "local", "reference": "rule-beard-volume-placement", "locator": None}],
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
        {"format_version": 1, "bundle_id": "bundle-d24", "receipts": [receipt]},
        authority_id="test-authority-d24",
        hmac_secret=b"test-secret-key-d24",
    )
    verified_bundle = verify_receipt_bundle_data(
        signed,
        documents=test_docs,
        trust_anchor=anchor,
        now=_NOW,
    )
    assert verified_bundle.bundle_status == "verified"
    res_test_auth = evaluate_grooming_intelligence_internal(
        ctx,
        corpus_documents=test_docs,
        receipt_bundle=verified_bundle,
        allow_test_only=True,
        expected_corpus_digest=test_digest,
        usage_purpose="ranking",
        queries=(
            KnowledgeQuery(domain="grooming", catalog_code="full_beard", usage_purpose="ranking"),
            KnowledgeQuery(domain="grooming", rule_id="rule-grooming-facial-visual-effects", usage_purpose="ranking"),
        ),
        facial_queries=(
            FacialRelationshipQuery(
                relationship_category="face_beard_construction",
                target_facial_attribute="jawline_shape",
                candidate_id="full_beard",
            ),
        ),
    )
    for ev in res_test_auth.candidate_evaluations:
        assert ev.test_only is True
        assert ev.customer_eligible is False
        assert ev.authorization_scope == "isolated_test_only_receipt"
        assert ev.trace.classification == "isolated_test_only"

    # Direct TrustedKnowledgeAuthorization construction is rejected fail-closed
    direct_auth = TrustedKnowledgeAuthorization(
        domain="grooming",
        purpose="ranking",
        gate_active=True,
        receipt_bundle=verified_bundle,
        allow_test_only=True,
    )
    direct_res = KnowledgeResolver.resolve(
        ctx,
        decision_task="beard_recommendation",
        queries=(KnowledgeQuery(domain="grooming", rule_id="rule-grooming-facial-visual-effects", usage_purpose="ranking"),),
        corpus_index=test_idx,
        operational_source=CatalogKnowledgeSource(),
        authorization=direct_auth,
    )
    assert direct_res.items[0].eligibility.eligible is False
    assert direct_res.items[0].eligibility.reason == "unverified_direct_authorization"

    # Missing snapshot binding fails closed
    missing_snap = resolve_domain_knowledge(
        ctx,
        decision_task="beard_recommendation",
        domain="grooming",
        queries=(KnowledgeQuery(domain="grooming", rule_id="rule-grooming-facial-visual-effects", usage_purpose="ranking"),),
        corpus_documents=test_docs,
        receipt_bundle=verified_bundle,
        allow_test_only=True,
        expected_corpus_digest=None,
        usage_purpose="ranking",
    )
    assert missing_snap.knowledge_result.items[0].eligibility.eligible is False
    assert missing_snap.knowledge_result.items[0].eligibility.reason in (
        "missing_snapshot_binding",
        "missing_trusted_gate",
    )

    # Incorrect receipt purpose and mismatched document revision fail closed
    wrong_purpose = resolve_domain_knowledge(
        ctx,
        decision_task="beard_recommendation",
        domain="grooming",
        queries=(KnowledgeQuery(domain="grooming", rule_id="rule-grooming-facial-visual-effects", usage_purpose="explanation"),),
        corpus_documents=test_docs,
        receipt_bundle=verified_bundle,
        allow_test_only=True,
        expected_corpus_digest=test_digest,
        usage_purpose="explanation",
    )
    assert wrong_purpose.knowledge_result.items[0].eligibility.eligible is False

    wrong_version = resolve_domain_knowledge(
        ctx,
        decision_task="beard_recommendation",
        domain="grooming",
        queries=(KnowledgeQuery(domain="grooming", rule_id="rule-grooming-facial-visual-effects", usage_purpose="ranking"),),
        corpus_documents=test_docs,
        receipt_bundle=verified_bundle,
        allow_test_only=True,
        expected_corpus_digest=test_digest,
        expected_doc_version=999,
        usage_purpose="ranking",
    )
    assert wrong_version.knowledge_result.items[0].eligibility.eligible is False

    # Legacy parity with D1.4B and D2.1
    source = CatalogKnowledgeSource()
    d14b = evaluate_grooming_internal(ctx, corpus_documents=docs, operational_source=source)
    d24 = evaluate_grooming_intelligence_internal(ctx, corpus_documents=docs, operational_source=source)
    assert d24.legacy_consumer_result.recommendation == d14b.recommendation

    d21_combined = resolve_domain_knowledge(
        ctx,
        decision_task="beard_recommendation",
        domain="grooming",
        queries=(KnowledgeQuery(domain="grooming", catalog_code="full_beard"),),
        corpus_documents=docs,
        operational_source=source,
    )
    d21 = evaluate_grooming_feasibility_pilot(d21_combined, knowledge_source=source)
    assert d21.legacy_consumer_result.recommendation == d24.legacy_consumer_result.recommendation

    # Owner/guest isolation
    other_owner_ctx = _build_ctx(owner=OwnerScope.authenticated(str(uuid4())))
    guest_ctx = _build_ctx(authenticated=False)
    assert other_owner_ctx.context.owner.owner_id != ctx.context.owner.owner_id
    assert guest_ctx.context.owner.is_authenticated is False
    with pytest.raises(OwnerIsolationError):
        ContextBuilder.build(
            owner=OwnerScope.authenticated(_OWNER_A),
            legacy_appearance=AppearanceProfile(faceShape="oval"),
            style_profile={"user_id": str(uuid4())},
            evaluation_time=_NOW,
        )

    # K8-K14 gates remain dormant
    dormancy = inspect_guidance_gate_dormancy()
    assert len(dormancy) == 7
    assert all(not g.active for g in dormancy)


def test_mixed_ffo_eligibility_preserves_per_item_boundaries(authoritative_corpus):
    """D2.4 Task A2: explicit mixed-FFO pair (1 eligible test-only FFO + 1 ineligible draft FFO) fails closed."""
    docs, _idx, _digest = authoritative_corpus
    ctx = _build_ctx(
        face_shape="oval",
        style_profile={"face_shape": "oval", "beard_present": True, "beard_density": "medium"},
    )

    import copy

    test_docs = copy.deepcopy(docs)
    test_rule = None
    for d in test_docs:
        if d.get("doc_id") == "rule-grooming-facial-visual-effects":
            d["status"] = "published"
            d["provenance"]["confidence"] = 0.85
            test_rule = d
            break
    assert test_rule is not None

    # Keep a second FFO item (term-grooming-anchor-beard) in its real draft state
    draft_term = next(d for d in test_docs if d.get("doc_id") == "term-grooming-anchor-beard")
    assert draft_term["status"] == "draft"

    test_idx = corpus.build_index(test_docs)
    test_by_id = test_idx["by_id"]
    test_digest = corpus.content_digest(test_docs)
    anchor = TrustAnchor(
        authority_id="test-authority-d24-mixed",
        trusted_reviewers=frozenset({"reviewer-a"}),
        trusted_usage_approvers=frozenset({"usage-approver-b"}),
        trusted_release_authorizers=frozenset({"release-owner-c"}),
        trusted_withdrawers=frozenset({"release-owner-c"}),
        hmac_secret=b"test-secret-key-d24-mixed",
        require_hmac=True,
        test_only=True,
    )
    rev_d = corpus.qualitative_rule_digest(test_rule, test_by_id, release=False)
    rel_d = corpus.qualitative_rule_digest(test_rule, test_by_id, release=True)
    sources = []
    seen = set()
    for c in test_rule["claims"]:
        for ev in c.get("evidence", []):
            key = (ev["kind"], ev.get("doc_id") or ev.get("reference"), ev.get("locator"))
            if key not in seen:
                seen.add(key)
                sources.append({"kind": key[0], "reference": key[1], "locator": key[2]})
    receipt = {
        "receipt_id": "rcpt-d24-mixed",
        "schema_version": 1,
        "doc_id": "rule-grooming-facial-visual-effects",
        "version": test_rule["version"],
        "purpose": "ranking",
        "state": "active",
        "corpus_digest": test_digest,
        "review": {
            "decision": "approved",
            "digest": rev_d,
            "claims": [
                {
                    "claim_id": c["claim_id"],
                    "k4_reviewer": "reviewer-a",
                    "reviewed_at": _NOW.isoformat(),
                    "qualification_ref": "qual-1",
                    "approval_event": "evt-1",
                }
                for c in test_rule["claims"]
            ],
        },
        "usage": {
            "decision": "approved",
            "digest": rev_d,
            "actor": "usage-approver-b",
            "decided_at": _NOW.isoformat(),
            "scope": test_rule["claims"][0]["applicability"]["scope"],
            "usage_purpose": "ranking",
            "sources": sources,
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
        {"format_version": 1, "bundle_id": "bundle-d24-mixed", "receipts": [receipt]},
        authority_id="test-authority-d24-mixed",
        hmac_secret=b"test-secret-key-d24-mixed",
    )
    verified_bundle = verify_receipt_bundle_data(
        signed,
        documents=test_docs,
        trust_anchor=anchor,
        now=_NOW,
    )
    assert verified_bundle.bundle_status == "verified"

    res_mixed = evaluate_grooming_intelligence_internal(
        ctx,
        corpus_documents=test_docs,
        receipt_bundle=verified_bundle,
        allow_test_only=True,
        expected_corpus_digest=test_digest,
        usage_purpose="ranking",
        queries=(
            KnowledgeQuery(domain="grooming", rule_id="rule-grooming-facial-visual-effects", usage_purpose="ranking"),
            KnowledgeQuery(domain="grooming", concept="anchor_beard", usage_purpose="ranking"),
        ),
        facial_queries=(
            FacialRelationshipQuery(
                relationship_category="face_beard_construction",
                target_facial_attribute="jawline_shape",
                candidate_id="full_beard",
            ),
        ),
    )

    # Per-item eligibility in KnowledgeResolver must remain distinct
    by_doc = {
        item.doc_id: item
        for item in res_mixed.legacy_consumer_result.knowledge_result.items
    }
    assert by_doc["rule-grooming-facial-visual-effects"].eligibility.eligible is True
    assert by_doc["rule-grooming-facial-visual-effects"].eligibility.customer_eligible is False
    assert by_doc["rule-grooming-facial-visual-effects"].eligibility.explanation_eligible is False
    assert by_doc["term-grooming-anchor-beard"].eligibility.eligible is False
    assert by_doc["term-grooming-anchor-beard"].eligibility.customer_eligible is False
    assert by_doc["term-grooming-anchor-beard"].eligibility.reason == "draft_not_eligible"

    # Mixed-FFO aggregate must fail closed: no customer/explanation eligibility, no consumption of ineligible draft term
    for ev in res_mixed.candidate_evaluations:
        assert ev.test_only is True
        assert ev.authorization_scope == "isolated_test_only_receipt"
        assert ev.customer_eligible is False
        assert ev.usage_eligible is False
        assert ev.density_feasibility.status == POLICY_BLOCKED
        assert "term-grooming-anchor-beard" not in ev.trace.consumed_knowledge_fields
        assert ev.trace.classification == "isolated_test_only"
