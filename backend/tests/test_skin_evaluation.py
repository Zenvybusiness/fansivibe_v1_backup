"""Focused tests for D2.5 Skin Appearance Intelligence & Non-Medical Boundaries."""

from __future__ import annotations

import ast
import copy
from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import uuid4

import pytest

from app.application.grooming_consumer import evaluate_grooming_internal
from app.application.hairstyle_consumer import evaluate_hairstyle_internal
from app.application.knowledge_gates import inspect_guidance_gate_dormancy
from app.application.knowledge_resolution import resolve_domain_knowledge
from app.application.outfit_consumer import evaluate_outfit_internal
from app.application.product_consumer import evaluate_product_personalization_internal
from app.application.skin_evaluation import evaluate_skin_appearance_internal
from app.data.ffo import corpus
from app.data.ffo.approval_receipts import (
    TrustAnchor,
    sign_bundle_for_tests,
    verify_receipt_bundle_data,
)
from app.domain.services.appearance_evaluation import (
    CONFLICTING_INFORMATION,
    INELIGIBLE_KNOWLEDGE,
    INFORMATION_AVAILABLE,
    NOT_EVALUATED,
    POLICY_BLOCKED,
    SUPPORTED_COMPATIBLE,
    SUPPORTED_FEASIBLE,
    SUPPORTED_INCOMPATIBLE,
    UNKNOWN,
    UNSUPPORTED_KNOWLEDGE,
)
from app.domain.services.context_builder import ContextBuilder, OwnerIsolationError
from app.domain.services.decision_context import OwnerScope
from app.domain.services.knowledge_resolver import (
    KnowledgeQuery,
    KnowledgeResolver,
    TrustedKnowledgeAuthorization,
)
from app.domain.services.skin_evaluation import (
    SKIN_ATTRIBUTE_FIELDS,
    ColorCandidateQuery,
    SyntheticSkinColorConstraintSpec,
    evaluate_skin_appearance_intelligence,
)
from app.domain.skin_body_observations import SkinBodyObservations
from app.domain.value_objects import AppearanceProfile
from app.infrastructure.external.knowledge import CatalogKnowledgeSource

_NOW = datetime(2026, 12, 9, 12, 0, 0, tzinfo=timezone.utc)
_OWNER_A = str(uuid4())


@pytest.fixture(scope="module")
def authoritative_corpus():
    docs = corpus.load_documents()
    return docs, corpus.build_index(docs), corpus.content_digest(docs)


def _build_ctx(
    *,
    owner: OwnerScope | None = None,
    authenticated: bool = True,
    skin_tone: str = "",
    style_profile: dict | None = None,
    preferences: dict | None = None,
    skin_body_observations: SkinBodyObservations | None = None,
    appearance_max_age_days: int = 0,
):
    scope = (
        owner
        if owner is not None
        else (OwnerScope.authenticated(_OWNER_A) if authenticated else OwnerScope.guest())
    )
    return ContextBuilder.build(
        owner=scope,
        legacy_appearance=AppearanceProfile(faceShape="oval", skinTone=skin_tone),
        style_profile=style_profile or {},
        preferences=preferences or {},
        skin_body_observations=skin_body_observations,
        appearance_max_age_days=appearance_max_age_days,
        evaluation_time=_NOW,
    )


def test_pure_domain_ast_boundary():
    """skin_evaluation.py must remain pure Python with zero application/infra/IO imports."""
    path = Path(__file__).resolve().parents[1] / "app" / "domain" / "services" / "skin_evaluation.py"
    tree = ast.parse(path.read_text(encoding="utf-8"))
    forbidden_prefixes = (
        "fastapi",
        "sqlalchemy",
        "httpx",
        "requests",
        "os",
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


def test_skin_input_boundary_evidence_conflicts_legacy_and_clear(authoritative_corpus):
    """Verifies 5 skin fields, immutability, legacy normalization, conflict, staleness, and clear."""
    docs, _idx, _digest = authoritative_corpus

    # 1. Normalized skin_tone (w02) + manual G3 fields, without undertone
    ctx = _build_ctx(
        skin_tone="w02",
        appearance_max_age_days=90,
        style_profile={
            "skin_tone": "w02",
            "skin_surface_appearance": "balanced",
            "skin_visible_texture": "mostly_smooth",
            "skin_tone_evenness": "mostly_even",
            "_provenance_skin_tone": {
                "value": "w02",
                "source": "manual_correction",
                "confirmed_by_user": True,
                "confidence": "high",
                "observed_at": (_NOW - timedelta(days=200)).isoformat(),
            },
        },
    )
    res = evaluate_skin_appearance_internal(ctx, corpus_documents=docs)
    assert res.score_influence is False
    assert res.ranking_influence is False
    assert res.explanation_influence is False
    assert tuple(res.skin_input.fields.keys()) == SKIN_ATTRIBUTE_FIELDS

    with pytest.raises(Exception):
        res.skin_input.fields["skin_tone"] = None  # type: ignore[index]

    ev = res.candidate_evaluations[0]
    assert ev.skin_tone_information.status == INFORMATION_AVAILABLE
    assert res.skin_input.fields["skin_tone"].normalized_value == "w02"
    assert res.skin_input.fields["skin_tone"].confirmed_by_user is True
    assert res.skin_input.fields["skin_tone"].explicit_correction is True
    # Protected manual_correction is not auto-staled; verify staleness via inferred SkinBodyObservations
    stale_obs = SkinBodyObservations(
        values=(("skinTone", "w02"),),
        source="vision_adapter",
        model_version="v1",
        analysis_timestamp=_NOW - timedelta(days=200),
    )
    ctx_stale = _build_ctx(
        appearance_max_age_days=90,
        skin_body_observations=stale_obs,
    )
    res_stale = evaluate_skin_appearance_internal(ctx_stale, corpus_documents=docs)
    assert res_stale.skin_input.fields["skin_tone"].is_stale is True
    assert res_stale.skin_input.fields["skin_tone"].confirmed_by_user is False
    # w02 must NEVER infer undertone
    assert ev.undertone_information.status == UNKNOWN
    assert res.skin_input.fields["skin_undertone"].normalized_value is None
    assert ev.surface_appearance_information.status == INFORMATION_AVAILABLE
    assert ev.visible_texture_information.status == INFORMATION_AVAILABLE
    assert ev.tone_evenness_information.status == INFORMATION_AVAILABLE

    # 2. Unsupported legacy skin_tone string ("medium"):
    # ContextBuilder drops unsupported legacy values to unknown/missing;
    # direct SkinProfileSnapshot("medium") is flagged as unsupported_legacy without normalization.
    ctx_legacy = _build_ctx(skin_tone="medium", style_profile={"skin_tone": "medium"})
    res_legacy = evaluate_skin_appearance_internal(ctx_legacy, corpus_documents=docs)
    assert res_legacy.skin_input.fields["skin_tone"].status == "missing"
    assert res_legacy.candidate_evaluations[0].skin_tone_information.status == UNKNOWN

    from dataclasses import replace as dc_replace
    from app.domain.services.decision_context import SkinProfileSnapshot
    from app.domain.services.knowledge_resolver import KnowledgeResolver as KR

    raw_ctx = dc_replace(
        ctx_legacy.context,
        appearance=dc_replace(ctx_legacy.context.appearance, skin=SkinProfileSnapshot(skin_tone="medium")),
    )
    raw_build = dc_replace(ctx_legacy, context=raw_ctx)
    raw_combined = KR.build_combined_input(
        raw_build,
        KR.resolve(
            raw_build,
            decision_task="skin_appearance_evaluation",
            queries=(),
            corpus_index=authoritative_corpus[1],
            operational_source=CatalogKnowledgeSource(),
        ),
    )
    res_raw_legacy = evaluate_skin_appearance_intelligence(raw_combined)
    assert res_raw_legacy.skin_input.fields["skin_tone"].status == "unsupported_legacy"
    assert res_raw_legacy.skin_input.fields["skin_tone"].is_unsupported_legacy is True
    assert res_raw_legacy.skin_input.fields["skin_tone"].normalized_value is None
    assert res_raw_legacy.skin_input.fields["skin_tone"].raw_value == "medium"
    assert res_raw_legacy.candidate_evaluations[0].skin_tone_information.status == UNKNOWN

    # 3. Conflicting observation between manual skin_tone and image observation
    obs = SkinBodyObservations(
        values=(("skinTone", "c03"),),
        source="vision_adapter",
        model_version="v1",
        analysis_timestamp=_NOW,
    )
    ctx_conflict = _build_ctx(
        skin_tone="w02",
        style_profile={"skin_tone": "w02"},
        skin_body_observations=obs,
    )
    res_conflict = evaluate_skin_appearance_internal(ctx_conflict, corpus_documents=docs)
    assert res_conflict.skin_input.fields["skin_tone"].has_conflict is True
    assert res_conflict.candidate_evaluations[0].skin_tone_information.status == CONFLICTING_INFORMATION
    assert res_conflict.candidate_evaluations[0].overall_status == CONFLICTING_INFORMATION

    # 4. Explicit clear semantics (FieldResolutionTrace.is_explicitly_cleared + cleared preferredColors=[])
    from app.domain.services.context_builder import FieldResolutionTrace, ResolutionTrace

    ctx_cleared_base = _build_ctx(
        preferences={"explicit_style_preferences": {"preferredColors": []}},
    )
    cleared_fields = dict(ctx_cleared_base.trace.fields)
    cleared_fields["skin_tone"] = FieldResolutionTrace(
        attribute_id="skin_tone",
        selected_value=None,
        selected_source="manual_correction",
        precedence_rule="explicit_clear",
        selection_reason="explicitly_cleared",
        status="cleared",
        is_unknown=False,
        is_explicitly_cleared=True,
    )
    ctx_cleared = dc_replace(
        ctx_cleared_base,
        trace=dc_replace(ctx_cleared_base.trace, fields=cleared_fields),
    )
    res_cleared = evaluate_skin_appearance_internal(ctx_cleared, corpus_documents=docs)
    assert res_cleared.skin_input.fields["skin_tone"].status == "cleared"
    assert res_cleared.skin_input.fields["skin_tone"].explicit_clear is True
    assert res_cleared.skin_input.preferred_colors == ()


def test_app08_non_medical_boundary_and_no_diagnosis(authoritative_corpus):
    """Medical, diagnostic, allergy, sensitivity, or treatment requests fail closed under APP-08."""
    docs, _idx, _digest = authoritative_corpus
    ctx = _build_ctx(
        skin_tone="c02",
        style_profile={
            "skin_tone": "c02",
            "skin_undertone": "cool",
            "skin_visible_texture": "visibly_textured",
            "skin_tone_evenness": "varied",
        },
    )
    res = evaluate_skin_appearance_internal(
        ctx,
        corpus_documents=docs,
        color_queries=(
            ColorCandidateQuery(candidate_id="navy", canonical_color_id="navy"),
            ColorCandidateQuery(
                candidate_id="acne_treatment",
                requested_scope="dermatology_skin_treatment",
                requested_medical_or_treatment=True,
            ),
        ),
    )
    # Real-mode color query: blocked under APP-08 and draft K9 rules
    ev_navy = res.candidate_evaluations[0]
    assert ev_navy.non_medical_boundary.status == POLICY_BLOCKED
    assert "APP-08" in ev_navy.non_medical_boundary.policy_blockers
    assert ev_navy.skin_color_relationship.status == INELIGIBLE_KNOWLEDGE
    # Visible texture & evenness remain neutral non-medical descriptors
    assert ev_navy.visible_texture_information.status == INFORMATION_AVAILABLE
    assert ev_navy.tone_evenness_information.status == INFORMATION_AVAILABLE

    # Medical query: strictly POLICY_BLOCKED with APP-08 & non_medical_boundary
    ev_med = res.candidate_evaluations[1]
    assert ev_med.non_medical_boundary.status == POLICY_BLOCKED
    assert "APP-08" in ev_med.non_medical_boundary.policy_blockers
    assert "non_medical_boundary" in ev_med.non_medical_boundary.policy_blockers
    assert ev_med.skin_color_relationship.status == POLICY_BLOCKED

    # O3: Unapproved scope without prohibited keywords is still structurally blocked even in synthetic mode
    res_unapproved_scope = evaluate_skin_appearance_internal(
        ctx,
        corpus_documents=docs,
        color_queries=(
            ColorCandidateQuery(
                candidate_id="color-test",
                canonical_color_id="navy",
                requested_scope="clinical_barrier_therapy",
            ),
        ),
        synthetic_constraints={
            "color-test": SyntheticSkinColorConstraintSpec(
                fixture_id="syn-unapproved-scope",
                candidate_id="color-test",
            )
        },
    )
    ev_unapproved = res_unapproved_scope.candidate_evaluations[0]
    assert ev_unapproved.non_medical_boundary.status == POLICY_BLOCKED
    assert "APP-08" in ev_unapproved.non_medical_boundary.policy_blockers
    assert ev_unapproved.skin_color_relationship.status == POLICY_BLOCKED


def test_explicit_color_preferences_and_synthetic_isolation(authoritative_corpus):
    """Explicit color preferences stay separate from skin compatibility; synthetic fixtures stay isolated."""
    docs, _idx, _digest = authoritative_corpus
    ctx = _build_ctx(
        skin_tone="w01",
        style_profile={
            "skin_tone": "w01",
            "skin_undertone": "warm",
            "_provenance_skin_undertone": {
                "value": "warm",
                "source": "user",
                "confirmed_by_user": False,
                "confidence": "low",
            },
        },
        preferences={
            "explicit_style_preferences": {
                "preferredColors": ["navy"],
                "dislikedColors": ["beige"],
            },
            "structured_goals": [{"category": "skin", "outcome": "preserve"}],
        },
    )
    specs = {
        "navy": SyntheticSkinColorConstraintSpec(
            fixture_id="syn-color-confirmed-undertone",
            candidate_id="navy",
            required_undertones=frozenset({"warm"}),
            require_confirmed_undertone=True,
        ),
        "beige": SyntheticSkinColorConstraintSpec(
            fixture_id="syn-color-tone-match",
            candidate_id="beige",
            required_skin_tones=frozenset({"w01"}),
        ),
    }
    res = evaluate_skin_appearance_internal(
        ctx,
        corpus_documents=docs,
        color_queries=(
            ColorCandidateQuery(candidate_id="navy", canonical_color_id="navy"),
            ColorCandidateQuery(candidate_id="beige", canonical_color_id="beige"),
            ColorCandidateQuery(candidate_id="olive", canonical_color_id="olive"),
        ),
        synthetic_constraints=specs,
    )
    assert res.is_synthetic_evaluation is True
    ev_navy, ev_beige, ev_olive = res.candidate_evaluations

    # Unconfirmed undertone fails synthetic require_confirmed_undertone=True, while preferred_colors matches independently
    assert ev_navy.skin_color_relationship.status == UNKNOWN
    assert ev_navy.explicit_preference_alignment.status == SUPPORTED_COMPATIBLE
    assert ev_navy.customer_eligible is False
    assert ev_navy.explanation_eligible is False
    assert ev_navy.trace.classification == "synthetic"

    # Disliked color is independent of synthetic tone match
    assert ev_beige.skin_color_relationship.status == SUPPORTED_COMPATIBLE
    assert ev_beige.explicit_preference_alignment.status == SUPPORTED_INCOMPATIBLE

    # Structured goals blocked by POL-15 when no color preference matches; draft K9 rules -> INELIGIBLE_KNOWLEDGE
    assert ev_olive.skin_color_relationship.status == INELIGIBLE_KNOWLEDGE
    assert ev_olive.explicit_preference_alignment.status == POLICY_BLOCKED
    assert "POL-15" in ev_olive.explicit_preference_alignment.policy_blockers

    # Missing knowledge (queries=()) -> UNSUPPORTED_KNOWLEDGE
    res_no_k = evaluate_skin_appearance_internal(
        ctx,
        queries=(),
        corpus_documents=docs,
        color_queries=(ColorCandidateQuery(candidate_id="olive", canonical_color_id="olive"),),
    )
    assert res_no_k.candidate_evaluations[0].skin_color_relationship.status == UNSUPPORTED_KNOWLEDGE


def test_authorization_mixed_ffo_and_legacy_parity(authoritative_corpus):
    """Verifies isolated receipt classification, mixed-FFO fail-closed, auth guards, parity, and dormancy."""
    docs, _idx, _digest = authoritative_corpus
    ctx = _build_ctx(skin_tone="w03", style_profile={"skin_tone": "w03", "face_shape": "oval"})

    # Mixed-FFO (1 published test-only K9 rule + 1 draft K9 rule)
    test_docs = copy.deepcopy(docs)
    test_rule = next(d for d in test_docs if d.get("doc_id") == "rule-color-appearance-coordination")
    test_rule["status"] = "published"
    test_rule["provenance"]["confidence"] = 0.85

    test_idx = corpus.build_index(test_docs)
    test_digest = corpus.content_digest(test_docs)
    anchor = TrustAnchor(
        authority_id="test-authority-d25",
        trusted_reviewers=frozenset({"reviewer-a"}),
        trusted_usage_approvers=frozenset({"usage-approver-b"}),
        trusted_release_authorizers=frozenset({"release-owner-c"}),
        trusted_withdrawers=frozenset({"release-owner-c"}),
        hmac_secret=b"test-secret-key-d25",
        require_hmac=True,
        test_only=True,
    )
    rev_d = corpus.qualitative_rule_digest(test_rule, test_idx["by_id"], release=False)
    rel_d = corpus.qualitative_rule_digest(test_rule, test_idx["by_id"], release=True)
    sources = []
    seen = set()
    for c in test_rule["claims"]:
        for ev in c.get("evidence", []):
            key = (ev["kind"], ev.get("doc_id") or ev.get("reference"), ev.get("locator"))
            if key not in seen:
                seen.add(key)
                sources.append({"kind": key[0], "reference": key[1], "locator": key[2]})
    receipt = {
        "receipt_id": "rcpt-d25",
        "schema_version": 1,
        "doc_id": "rule-color-appearance-coordination",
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
        {"format_version": 1, "bundle_id": "bundle-d25", "receipts": [receipt]},
        authority_id="test-authority-d25",
        hmac_secret=b"test-secret-key-d25",
    )
    verified_bundle = verify_receipt_bundle_data(
        signed,
        documents=test_docs,
        trust_anchor=anchor,
        now=_NOW,
    )
    assert verified_bundle.bundle_status == "verified"

    res_mixed = evaluate_skin_appearance_internal(
        ctx,
        corpus_documents=test_docs,
        receipt_bundle=verified_bundle,
        allow_test_only=True,
        expected_corpus_digest=test_digest,
        usage_purpose="ranking",
        queries=(
            KnowledgeQuery(domain="color", rule_id="rule-color-appearance-coordination", usage_purpose="ranking"),
            KnowledgeQuery(domain="color", rule_id="rule-color-personal-harmony", usage_purpose="ranking"),
        ),
        color_queries=(ColorCandidateQuery(candidate_id="navy", canonical_color_id="navy"),),
    )
    ev = res_mixed.candidate_evaluations[0]
    assert ev.test_only is True
    assert ev.customer_eligible is False
    assert ev.explanation_eligible is False
    assert ev.usage_eligible is False
    assert ev.authorization_scope == "isolated_test_only_receipt"
    assert ev.trace.classification == "isolated_test_only"
    assert ev.skin_color_relationship.status == INELIGIBLE_KNOWLEDGE

    # Direct TrustedKnowledgeAuthorization construction fails closed
    direct_auth = TrustedKnowledgeAuthorization(
        domain="color",
        purpose="ranking",
        gate_active=True,
        receipt_bundle=verified_bundle,
        allow_test_only=True,
    )
    direct_res = KnowledgeResolver.resolve(
        ctx,
        decision_task="skin_appearance_evaluation",
        queries=(KnowledgeQuery(domain="color", rule_id="rule-color-appearance-coordination", usage_purpose="ranking"),),
        corpus_index=test_idx,
        operational_source=CatalogKnowledgeSource(),
        authorization=direct_auth,
    )
    assert direct_res.items[0].eligibility.receipt_verified is False
    assert direct_res.items[0].eligibility.customer_eligible is False
    assert direct_res.items[0].eligibility.reason == "unverified_direct_authorization"

    # Legacy parity & owner/guest isolation & dormant gates
    source = CatalogKnowledgeSource()
    h1 = evaluate_hairstyle_internal(ctx, corpus_documents=docs, operational_source=source)
    g1 = evaluate_grooming_internal(ctx, corpus_documents=docs, operational_source=source)
    o1 = evaluate_outfit_internal(ctx, wardrobe_items=(), corpus_documents=docs, operational_source=source)
    from types import SimpleNamespace

    p1 = evaluate_product_personalization_internal(
        ctx,
        lambda *a, **kw: SimpleNamespace(items=(), total_count=0),
    )
    assert h1.recommendation.appearance.skinTone == "w03"
    assert g1.recommendation.appearance.skinTone == "w03"
    assert o1 is not None and p1 is not None

    guest_ctx = _build_ctx(authenticated=False, skin_tone="w03")
    assert guest_ctx.context.owner.is_authenticated is False
    with pytest.raises(OwnerIsolationError):
        ContextBuilder.build(
            owner=OwnerScope.authenticated(_OWNER_A),
            legacy_appearance=AppearanceProfile(faceShape="oval", skinTone="w03"),
            style_profile={"user_id": str(uuid4())},
            evaluation_time=_NOW,
        )

    dormancy = inspect_guidance_gate_dormancy()
    assert len(dormancy) == 7
    assert all(not g.active for g in dormancy)
