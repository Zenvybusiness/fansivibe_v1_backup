"""Focused tests for Module 4 D1.4A Hairstyle Consumer Integration & Parity."""

from __future__ import annotations

from copy import deepcopy
import dataclasses
from datetime import datetime, timezone
from types import SimpleNamespace
from uuid import UUID

import pytest

from app.application.hairstyle_consumer import evaluate_hairstyle_internal
from app.application.knowledge_gates import inspect_guidance_gate_dormancy
from app.application.knowledge_resolution import resolve_domain_knowledge
from app.data import catalog
from app.data.ffo import corpus
from app.data.ffo.approval_receipts import (
    TrustAnchor,
    sign_bundle_for_tests,
    verify_receipt_bundle_data,
)
from app.domain.learning_controls import LearningControls
from app.domain.ports.external import KnowledgeError
from app.domain.ports.repositories import SavedLookRecord
from app.domain.services import analysis_rules, grooming_rules
from app.domain.services.context_builder import ContextBuilder, OwnerIsolationError
from app.domain.services.decision_context import KnowledgeMetadataSnapshot, OwnerScope
from app.domain.services.hairstyle_consumer import (
    HairstyleConsumerResult,
    evaluate_hairstyle_from_combined_input,
)
from app.domain.services.knowledge_resolver import (
    CombinedDecisionInput,
    KnowledgeQuery,
    KnowledgeResolver,
    TrustedKnowledgeAuthorization,
)
from app.domain.value_objects import AppearanceProfile, HairstylePreferences, HairstyleResult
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


def _guest_ctx(
    *,
    face_shape: str = "oval",
    skin_tone: str = "w02",
    body_type: str = "slim",
    style_type: str = "smart_casual",
    preferred_look_ids: tuple[str, ...] = (),
    excluded_look_ids: tuple[str, ...] = (),
    extra_kwargs: dict | None = None,
):
    legacy = AppearanceProfile(
        faceShape=face_shape,
        skinTone=skin_tone,
        bodyType=body_type,
        styleType=style_type,
        sourceRunId="ephemeral-run-1",
    )
    kwargs = dict(
        owner=OwnerScope.guest(),
        legacy_appearance=legacy,
        preferred_look_ids=preferred_look_ids,
        excluded_look_ids=excluded_look_ids,
        evaluation_time=_NOW,
    )
    if extra_kwargs:
        kwargs.update(extra_kwargs)
    return ContextBuilder.build(**kwargs)


def _auth_ctx(
    *,
    owner_id: str = _OWNER_A,
    face_shape: str | None = "round",
    skin_tone: str = "w02",
    body_type: str = "slim",
    style_type: str = "classic",
    preferred_look_ids: tuple[str, ...] = (),
    excluded_look_ids: tuple[str, ...] = (),
    saved_look_ids: tuple[str, ...] | None = None,
    learning_enabled: bool = True,
    learning_cutoff: datetime | None = None,
    facial_profile: dict | None = None,
    observations: dict | None = None,
    feedback_signals: list[dict] | None = None,
    preferences_extra: dict | None = None,
    knowledge_meta: KnowledgeMetadataSnapshot | None = None,
):
    sp: dict = {
        "skin_tone": skin_tone,
        "body_type": body_type,
        "style_type": style_type,
        "source_run_id": "run-auth-1",
    }
    if face_shape is not None:
        sp["face_shape"] = face_shape
    bl: dict = {"enabled": learning_enabled}
    if learning_cutoff is not None:
        bl["cutoff_at"] = learning_cutoff.isoformat()
    prefs: dict = {"behavioral_learning": bl}
    if preferences_extra:
        prefs.update(preferences_extra)
    return ContextBuilder.build(
        owner=OwnerScope.authenticated(owner_id),
        style_profile=sp,
        preferences=prefs,
        facial_profile=facial_profile,
        observations=observations,
        preferred_look_ids=preferred_look_ids,
        excluded_look_ids=excluded_look_ids,
        saved_look_ids=saved_look_ids,
        feedback_signals=feedback_signals,
        knowledge=knowledge_meta,
        evaluation_time=_NOW,
    )


def _snapshot_summary(res: HairstyleResult) -> dict:
    return {
        "top_id": res.top.id,
        "top_score": res.top.matchScore,
        "top_reasons": list(res.top.reasons),
        "alternatives": [
            {"id": a.id, "score": a.matchScore, "reasons": list(a.reasons)}
            for a in res.alternatives
        ],
        "confidence": res.confidence,
        "needs_more_data": res.needs_more_data,
        "appearance": {
            "faceShape": res.appearance.faceShape,
            "skinTone": res.appearance.skinTone,
            "bodyType": res.appearance.bodyType,
            "styleType": res.appearance.styleType,
        },
    }


# ---------------------------------------------------------------------------
# 1. Integration & Immutability (Cases 1-6)
# ---------------------------------------------------------------------------


def test_integration_preserves_combined_input_and_immutability(authoritative_corpus):
    docs, _, _ = authoritative_corpus
    ctx_res = _guest_ctx(face_shape="oval")
    before_ctx = ctx_res.context
    before_trace = ctx_res.trace

    consumer_res = evaluate_hairstyle_internal(ctx_res, corpus_documents=docs, evaluation_time=_NOW)
    assert isinstance(consumer_res, HairstyleConsumerResult)
    assert isinstance(consumer_res.recommendation, HairstyleResult)
    assert consumer_res.context_result.context is before_ctx
    assert consumer_res.context_result.trace is before_trace
    assert consumer_res.trace.original_resolution_trace is before_trace

    with pytest.raises((dataclasses.FrozenInstanceError, TypeError, AttributeError)):
        consumer_res.trace.resolved_personal_fields["face_shape"] = "square"  # type: ignore[index]


# ---------------------------------------------------------------------------
# 2. Existing Behavioral Parity (Cases 7-17)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("face_shape", ["oval", "round", "square", "rectangular", "rectangle", ""])
def test_parity_guest_and_face_shapes(authoritative_corpus, face_shape):
    docs, _, _ = authoritative_corpus
    source = CatalogKnowledgeSource()
    legacy_app = AppearanceProfile(
        faceShape=face_shape,
        skinTone="w02",
        bodyType="slim",
        styleType="smart_casual",
        sourceRunId="ephemeral-run-1",
    )
    legacy_res = analysis_rules.recommend_hairstyle(source, legacy_app)

    ctx_res = _guest_ctx(face_shape=face_shape)
    integrated_res = evaluate_hairstyle_internal(
        ctx_res, operational_source=source, corpus_documents=docs, evaluation_time=_NOW
    )
    int_sum = _snapshot_summary(integrated_res.recommendation)
    leg_sum = _snapshot_summary(legacy_res)
    if face_shape == "rectangle":
        assert int_sum["appearance"]["faceShape"] == "rectangular"
        int_sum["appearance"]["faceShape"] = "rectangle"
    assert int_sum == leg_sum


def test_parity_authenticated_preferences_and_saved_looks(authoritative_corpus):
    docs, _, _ = authoritative_corpus
    source = CatalogKnowledgeSource()
    prefs = HairstylePreferences(
        preferredLookIds=frozenset({"side_part"}),
        excludedLookIds=frozenset({"brushed_up_undercut"}),
    )
    legacy_app = AppearanceProfile(
        faceShape="round",
        skinTone="w02",
        bodyType="slim",
        styleType="classic",
        sourceRunId="run-auth-1",
    )
    pctx = analysis_rules.PersonalizationContext(
        appearance=legacy_app,
        saved_looks=[
            SavedLookRecord(
                id=UUID(int=1),
                look_id="textured_quiff",
                title="Textured Quiff",
                snapshot={},
                source_run_id=None,
                created_at=_NOW,
                source_context="hairstyle",
            )
        ],
    )
    legacy_res = analysis_rules.recommend_hairstyle(
        source, legacy_app, prefs, personalization_context=pctx
    )

    ctx_res = _auth_ctx(
        face_shape="round",
        preferred_look_ids=("side_part",),
        excluded_look_ids=("brushed_up_undercut",),
        saved_look_ids=("textured_quiff",),
        learning_enabled=True,
    )
    integrated_res = evaluate_hairstyle_internal(
        ctx_res, operational_source=source, corpus_documents=docs, evaluation_time=_NOW
    )
    assert _snapshot_summary(integrated_res.recommendation) == _snapshot_summary(legacy_res)
    assert integrated_res.personalization_used is True
    assert integrated_res.saved_look_ids_applied == ("textured_quiff",)


def test_parity_empty_or_all_excluded_raises_knowledge_error(authoritative_corpus):
    docs, _, _ = authoritative_corpus
    source = CatalogKnowledgeSource()
    all_ids = tuple(look.id for look in source.retrieve_hairstyle_looks())
    legacy_app = AppearanceProfile(faceShape="oval", skinTone="", bodyType="", styleType="")
    with pytest.raises(KnowledgeError):
        analysis_rules.recommend_hairstyle(
            source, legacy_app, HairstylePreferences(excludedLookIds=frozenset(all_ids))
        )

    ctx_res = _guest_ctx(face_shape="oval", excluded_look_ids=all_ids)
    with pytest.raises(KnowledgeError):
        evaluate_hairstyle_internal(
            ctx_res, operational_source=source, corpus_documents=docs, evaluation_time=_NOW
        )


# ---------------------------------------------------------------------------
# 3. Actual Personal Information Consumption Counterfactuals (Cases 18-22)
# ---------------------------------------------------------------------------


def test_counterfactual_face_shape_preference_and_saved_look(authoritative_corpus):
    docs, _, _ = authoritative_corpus
    source = CatalogKnowledgeSource()

    # Face shape counterfactual: oval -> textured_quiff vs round -> classic_pompadour
    oval_res = evaluate_hairstyle_internal(
        _guest_ctx(face_shape="oval"), operational_source=source, corpus_documents=docs
    )
    round_res = evaluate_hairstyle_internal(
        _guest_ctx(face_shape="round"), operational_source=source, corpus_documents=docs
    )
    assert oval_res.recommendation.top.id == "textured_quiff"
    assert round_res.recommendation.top.id == "classic_pompadour"
    assert "face_shape_boost" in oval_res.trace.decision_factors_affected

    # Preference counterfactual: preferredLookIds boosts side_part by +0.03
    base_res = evaluate_hairstyle_internal(
        _guest_ctx(face_shape="oval"), operational_source=source, corpus_documents=docs
    )
    pref_res = evaluate_hairstyle_internal(
        _guest_ctx(face_shape="oval", preferred_look_ids=("side_part",)),
        operational_source=source,
        corpus_documents=docs,
    )
    base_sp = next(a for a in base_res.recommendation.alternatives if a.id == "side_part")
    pref_sp = next(a for a in pref_res.recommendation.alternatives if a.id == "side_part")
    assert round(pref_sp.matchScore - base_sp.matchScore, 2) == 0.03
    assert "preference_boost" in pref_res.trace.decision_factors_affected

    # Saved-look counterfactual: saved_look_ids boosts brushed_up_undercut by +0.03
    auth_base = evaluate_hairstyle_internal(
        _auth_ctx(face_shape="oval"), operational_source=source, corpus_documents=docs
    )
    auth_saved = evaluate_hairstyle_internal(
        _auth_ctx(face_shape="oval", saved_look_ids=("brushed_up_undercut",)),
        operational_source=source,
        corpus_documents=docs,
    )
    b_alt = next(a for a in auth_base.recommendation.alternatives if a.id == "brushed_up_undercut")
    s_alt = next(a for a in auth_saved.recommendation.alternatives if a.id == "brushed_up_undercut")
    assert round(s_alt.matchScore - b_alt.matchScore, 2) == 0.03
    assert "saved_look_boost" in auth_saved.trace.decision_factors_affected


def test_represented_unused_attributes_produce_no_new_influence(authoritative_corpus):
    docs, _, _ = authoritative_corpus
    source = CatalogKnowledgeSource()
    plain = evaluate_hairstyle_internal(
        _auth_ctx(face_shape="oval"), operational_source=source, corpus_documents=docs
    )
    enriched = evaluate_hairstyle_internal(
        _auth_ctx(
            face_shape="oval",
            preferences_extra={
                "structured_goals": [{"category": "hair", "status": "in_progress", "desiredOutcome": "low_maintenance"}],
                "style_preferences": {"preferred_vibes": ["minimal"]},
            },
        ),
        operational_source=source,
        corpus_documents=docs,
    )
    assert _snapshot_summary(plain.recommendation) == _snapshot_summary(enriched.recommendation)
    assert "structured_goals_not_consumed_by_legacy_evaluator" in enriched.trace.unsupported_mappings


# ---------------------------------------------------------------------------
# 4. Knowledge Boundaries & D1.3 Safety Verification (Cases 23-32)
# ---------------------------------------------------------------------------


def test_knowledge_identity_eligibility_and_unconsumed_separation(authoritative_corpus):
    docs, _, _ = authoritative_corpus
    ctx_res = _guest_ctx(face_shape="oval")
    queries = (
        KnowledgeQuery(domain="hair", catalog_code="textured_quiff"),
        KnowledgeQuery(domain="hair", catalog_code="side_part"),
        KnowledgeQuery(domain="hair", concept="hair-textured-quiff"),
        KnowledgeQuery(domain="hair", concept="hair-caesar"),  # draft in corpus
    )
    res = evaluate_hairstyle_internal(ctx_res, queries=queries, corpus_documents=docs)
    items = {it.requested_concept: it for it in res.knowledge_result.items}
    traces = {tr.requested_knowledge: tr for tr in res.trace.knowledge_entries}

    # Related non-exact mapping preserved for textured_quiff; unmapped for side_part
    assert items["textured_quiff"].identity.mapping_kind == "related"
    assert items["side_part"].identity.mapping_kind is None
    assert "unmapped_operational_catalog_item" in items["side_part"].source_limitations
    # Canonical FFO concept retrieved but unconsumed and customer_eligible=False
    assert items["hair-textured-quiff"].identity.canonical_id == "hair-textured-quiff"
    assert items["hair-textured-quiff"].eligibility.customer_eligible is False
    assert traces["hair-textured-quiff"].consumed_by_evaluator is False
    # Draft concept remains ineligible
    assert items["hair-caesar"].lifecycle_status == "draft"
    assert items["hair-caesar"].eligibility.eligible is False
    assert items["hair-caesar"].eligibility.customer_eligible is False


def test_authorization_safety_direct_construction_and_missing_digest(authoritative_corpus):
    docs, idx, digest = authoritative_corpus
    ctx_res = _auth_ctx(
        face_shape="oval",
        knowledge_meta=KnowledgeMetadataSnapshot(
            receipt_verified=True,
            customer_guidance_eligible=True,
            published_only_enforced=False,
            corpus_digest="0" * 64,
        ),
    )
    # Build a valid test-only bundle for a synthetic published hair rule
    rule_doc = {
        "doc_id": "rule-synthetic-d14a-hair",
        "doc_type": "rule",
        "status": "published",
        "version": 1,
        "language": "en",
        "provenance": {
            "source": "Synthetic D1.4A fixture",
            "source_type": "INFERRED",
            "confidence": None,
        },
        "payload": {"when": {"face_shape": "oval"}, "effect": "Recommend volume"},
        "claims": [
            {
                "claim_id": "c1",
                "claim_type": "observable_characteristic",
                "statement": "Test hair claim",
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
    review_digest = corpus.qualitative_rule_digest(rule_doc, idx_plus["by_id"], release=False)
    release_digest = corpus.qualitative_rule_digest(rule_doc, idx_plus["by_id"], release=True)

    anchor = TrustAnchor(
        authority_id="test-authority-1",
        trusted_reviewers=frozenset({"reviewer-a"}),
        trusted_usage_approvers=frozenset({"usage-approver-b"}),
        trusted_release_authorizers=frozenset({"release-owner-c"}),
        trusted_withdrawers=frozenset({"release-owner-c"}),
        hmac_secret=b"test-secret-key",
        require_hmac=True,
        test_only=True,
    )
    receipt = {
        "receipt_id": "rcpt-1",
        "schema_version": 1,
        "doc_id": "rule-synthetic-d14a-hair",
        "version": 1,
        "purpose": "ranking",
        "state": "active",
        "corpus_digest": digest_plus,
        "review": {
            "decision": "approved",
            "digest": review_digest,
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
            "digest": review_digest,
            "actor": "usage-approver-b",
            "decided_at": _NOW.isoformat(),
            "scope": "Hair volume",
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
        {"format_version": 1, "bundle_id": "bundle-d14a", "receipts": [receipt]},
        authority_id="test-authority-1",
        hmac_secret=b"test-secret-key",
    )
    bundle = verify_receipt_bundle_data(signed, documents=docs_plus, trust_anchor=anchor, now=_NOW)
    q = (KnowledgeQuery(domain="hair", rule_id="rule-synthetic-d14a-hair", usage_purpose="ranking"),)

    # 1. Directly constructed TrustedKnowledgeAuthorization cannot bypass trusted boundary
    forged_auth = TrustedKnowledgeAuthorization(
        domain="hair",
        purpose="ranking",
        gate_active=True,
        receipt_bundle=bundle,
        allow_test_only=True,
        expected_corpus_digest=digest_plus,
    )
    res_forged = KnowledgeResolver.resolve(
        _auth_ctx(face_shape="oval"),
        decision_task="hair_eval",
        queries=q,
        corpus_index=idx_plus,
        authorization=forged_auth,
        snapshot_digest=digest_plus,
        evaluation_time=_NOW,
    )
    assert res_forged.items[0].eligibility.eligible is False
    assert res_forged.items[0].eligibility.reason == "unverified_direct_authorization"

    # 2. Missing snapshot_digest fails closed even with verified gate
    res_no_digest = KnowledgeResolver.resolve(
        _auth_ctx(face_shape="oval"),
        decision_task="hair_eval",
        queries=q,
        corpus_index=idx_plus,
        authorization=forged_auth,
        snapshot_digest=None,
        evaluation_time=_NOW,
    )
    assert res_no_digest.items[0].eligibility.eligible is False

    # 3. Forged descriptive metadata produces warnings and disables gate
    res_meta = resolve_domain_knowledge(
        ctx_res,
        decision_task="hair_eval",
        domain="hair",
        queries=q,
        corpus_documents=docs_plus,
        receipt_bundle=bundle,
        allow_test_only=True,
        usage_purpose="ranking",
        evaluation_time=_NOW,
    )
    assert "metadata_corpus_digest_mismatch" in res_meta.knowledge_result.metadata_warnings
    assert res_meta.knowledge_result.items[0].eligibility.eligible is False

    # 4. Test-only bundle with allow_test_only=False fails closed
    res_no_test = resolve_domain_knowledge(
        _auth_ctx(face_shape="oval"),
        decision_task="hair_eval",
        domain="hair",
        queries=q,
        corpus_documents=docs_plus,
        receipt_bundle=bundle,
        allow_test_only=False,
        usage_purpose="ranking",
        evaluation_time=_NOW,
    )
    assert res_no_test.knowledge_result.items[0].eligibility.eligible is False
    assert (
        res_no_test.knowledge_result.items[0].eligibility.reason
        == "test_only_receipt_outside_isolated_scope"
    )


# ---------------------------------------------------------------------------
# 5. Personal Information Safety & Learning Controls (Cases 33-39)
# ---------------------------------------------------------------------------


def test_explicit_correction_and_clear_preserved_over_legacy_appearance(authoritative_corpus):
    docs, _, _ = authoritative_corpus
    source = CatalogKnowledgeSource()

    # Explicit correction overrides AI inference & stale legacy_appearance
    corrected_ctx = ContextBuilder.build(
        owner=OwnerScope.authenticated(_OWNER_A),
        legacy_appearance=AppearanceProfile(
            faceShape="oval", skinTone="warm", bodyType="athletic", styleType="classic"
        ),
        facial_profile={
            "face_shape": {
                "value": "round",
                "status": "confirmed",
                "source": "user_correction",
                "confidence": 1.0,
            }
        },
        evaluation_time=_NOW,
    )
    corrected_res = evaluate_hairstyle_internal(
        corrected_ctx, operational_source=source, corpus_documents=docs
    )
    assert corrected_res.recommendation.appearance.faceShape == "round"
    assert corrected_res.recommendation.top.id == "classic_pompadour"

    # Explicit clear / unknown face_shape -> faceShape becomes "" (not fabricated),
    # and explicitly cleared preferred_colors stays () (not resurrected).
    cleared_ctx = ContextBuilder.build(
        owner=OwnerScope.authenticated(_OWNER_A),
        style_profile={"skin_tone": "w02"},
        preferences={"explicit_style_preferences": {"preferredPatterns": []}},
        facial_profile={
            "face_shape": {
                "value": None,
                "status": "unknown",
                "source": "user_cleared",
                "confidence": 0.0,
            }
        },
        evaluation_time=_NOW,
    )
    cleared_res = evaluate_hairstyle_internal(
        cleared_ctx, operational_source=source, corpus_documents=docs
    )
    assert cleared_res.recommendation.appearance.faceShape == ""
    assert cleared_ctx.context.preferences.preferred_patterns == ()


def test_guest_and_cross_owner_isolation_and_learning_controls(authoritative_corpus):
    docs, _, _ = authoritative_corpus
    with pytest.raises(OwnerIsolationError):
        ContextBuilder.build(owner=OwnerScope.guest(), saved_look_ids=("textured_quiff",))

    with pytest.raises(OwnerIsolationError):
        ContextBuilder.build(
            owner=OwnerScope.authenticated(_OWNER_A),
            style_profile={"owner_id": _OWNER_B, "face_shape": "oval"},
        )

    # Disabled learning controls exclude saved_look_ids and feedback_signals
    ctx_disabled = _auth_ctx(
        face_shape="oval",
        saved_look_ids=("brushed_up_undercut",),
        learning_enabled=False,
        feedback_signals=[
            {
                "signal_type": "look_saved",
                "look_id": "side_part",
                "created_at": _NOW.isoformat(),
            }
        ],
    )
    res_disabled = evaluate_hairstyle_internal(ctx_disabled, corpus_documents=docs)
    assert res_disabled.personalization_used is False
    assert res_disabled.saved_look_ids_applied == ()
    assert "saved_look_ids_excluded_by_learning_controls" in res_disabled.trace.unsupported_mappings


def test_identifier_only_saved_looks_blocked_under_active_cutoff_and_timestamped_allowed(authoritative_corpus):
    docs, _, _ = authoritative_corpus
    source = CatalogKnowledgeSource()
    cutoff = datetime(2026, 5, 15, 0, 0, tzinfo=timezone.utc)

    res_id_only = evaluate_hairstyle_internal(
        _auth_ctx(
            face_shape="oval",
            learning_enabled=True,
            learning_cutoff=cutoff,
            saved_look_ids=("brushed_up_undercut",),
        ),
        operational_source=source,
        corpus_documents=docs,
    )
    assert res_id_only.saved_look_ids_applied == ()
    assert res_id_only.personalization_used is False
    assert (
        "saved_look_ids_excluded_under_active_e7c_cutoff_without_timestamps"
        in res_id_only.trace.unsupported_mappings
    )

    rows = [
        SavedLookRecord(
            id=UUID(int=1),
            look_id="brushed_up_undercut",
            title="Brushed Up Undercut",
            snapshot={},
            source_run_id=None,
            created_at=datetime(2026, 5, 20, 0, 0, tzinfo=timezone.utc),
            source_context="hairstyle",
        ),
    ]
    res_ts = evaluate_hairstyle_internal(
        _auth_ctx(face_shape="oval", learning_enabled=True, learning_cutoff=cutoff),
        operational_source=source,
        corpus_documents=docs,
        saved_look_records=rows,
    )
    assert res_ts.saved_look_ids_applied == ("brushed_up_undercut",)
    assert res_ts.personalization_used is True


# ---------------------------------------------------------------------------
# 6. Regression & Corpus Integrity (Cases 40-43)
# ---------------------------------------------------------------------------


def test_regression_grooming_gates_and_corpus_unchanged(authoritative_corpus):
    docs, _, digest = authoritative_corpus
    source = CatalogKnowledgeSource()

    # Existing hairstyle & grooming evaluators work unchanged
    h_res = analysis_rules.recommend_hairstyle(
        source, AppearanceProfile(faceShape="oval", skinTone="warm", bodyType="slim", styleType="classic")
    )
    g_res = grooming_rules.recommend_grooming(
        source, AppearanceProfile(faceShape="oval", skinTone="warm", bodyType="slim", styleType="classic")
    )
    assert h_res.top.id == "textured_quiff"
    assert g_res.top.id is not None

    # All 7 K8-K14 production gates remain dormant
    statuses = inspect_guidance_gate_dormancy()
    assert len(statuses) == 7
    assert all(not s.active and s.reason == "dormant_fail_closed" for s in statuses)

    # Authoritative corpus integrity
    assert len(docs) == 489
    assert digest == "6836d8e7ac7ea78615930631030bc3f533e770b1a2afcc81993f45ec21fc9b98"
