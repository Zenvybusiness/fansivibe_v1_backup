"""Focused tests for Module 4 D1.4B Grooming Consumer Integration & Parity."""

from __future__ import annotations

from datetime import datetime, timezone
from uuid import UUID

import pytest

from app.application.grooming_consumer import evaluate_grooming_internal
from app.application.knowledge_gates import inspect_guidance_gate_dormancy
from app.application.knowledge_resolution import resolve_domain_knowledge
from app.data.ffo import corpus
from app.data.ffo.approval_receipts import (
    TrustAnchor,
    sign_bundle_for_tests,
    verify_receipt_bundle_data,
)
from app.domain.current_hair_beard import BEARD_DETAILS
from app.domain.learning_controls import LearningControls
from app.domain.ports.external import KnowledgeError
from app.domain.ports.repositories import SavedLookRecord
from app.domain.services import grooming_rules
from app.domain.services.context_builder import ContextBuilder, OwnerIsolationError
from app.domain.services.decision_context import KnowledgeMetadataSnapshot, OwnerScope
from app.domain.services.grooming_consumer import (
    GroomingConsumerResult,
    evaluate_grooming_from_combined_input,
)
from app.domain.services.knowledge_resolver import (
    CombinedDecisionInput,
    KnowledgeQuery,
    TrustedKnowledgeAuthorization,
)
from app.domain.value_objects import AppearanceProfile, GroomingResult, HairstylePreferences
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
        sourceRunId="ephemeral-grooming-1",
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
    face_shape: str | None = "oval",
    skin_tone: str = "w02",
    body_type: str = "slim",
    style_type: str = "classic",
    preferred_look_ids: tuple[str, ...] = (),
    excluded_look_ids: tuple[str, ...] = (),
    saved_look_ids: tuple[str, ...] | None = None,
    learning_enabled: bool = True,
    learning_cutoff: datetime | None = None,
    style_profile_extra: dict | None = None,
    facial_profile: dict | None = None,
    observations: dict | None = None,
    feedback_signals: list[dict] | None = None,
    preferences_extra: dict | None = None,
    knowledge_meta: KnowledgeMetadataSnapshot | None = None,
    legacy_appearance: AppearanceProfile | None = None,
):
    sp: dict = {
        "skin_tone": skin_tone,
        "body_type": body_type,
        "style_type": style_type,
        "source_run_id": "run-grooming-auth-1",
    }
    if face_shape is not None:
        sp["face_shape"] = face_shape
    if style_profile_extra:
        sp.update(style_profile_extra)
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
        legacy_appearance=legacy_appearance,
        preferred_look_ids=preferred_look_ids,
        excluded_look_ids=excluded_look_ids,
        saved_look_ids=saved_look_ids,
        feedback_signals=feedback_signals,
        knowledge=knowledge_meta,
        evaluation_time=_NOW,
    )


def _snapshot_summary(res: GroomingResult) -> dict:
    return res.to_snapshot()


# ---------------------------------------------------------------------------
# 1. Integration & Parity
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "face_shape,expected_top",
    [
        ("oval", "structured_goatee"),
        ("round", "structured_goatee"),
        ("square", "structured_goatee"),
        ("rectangular", "structured_goatee"),
        ("rectangle", "structured_goatee"),
        ("", "structured_goatee"),
    ],
)
def test_guest_parity_across_face_shapes(authoritative_corpus, face_shape: str, expected_top: str):
    docs, _, _ = authoritative_corpus
    source = CatalogKnowledgeSource()

    legacy_app = AppearanceProfile(
        faceShape=face_shape,
        skinTone="w02",
        bodyType="slim",
        styleType="smart_casual",
        sourceRunId="ephemeral-grooming-1",
    )
    legacy_res = grooming_rules.recommend_grooming(source, legacy_app, HairstylePreferences())

    ctx_res = _guest_ctx(face_shape=face_shape)
    integrated_res = evaluate_grooming_internal(
        ctx_res,
        journey="beard",
        operational_source=source,
        corpus_documents=docs,
    )

    assert isinstance(integrated_res, GroomingConsumerResult)
    assert integrated_res.recommendation.top.id == expected_top
    assert integrated_res.recommendation.confidence == legacy_res.confidence
    assert integrated_res.recommendation.needs_more_data == legacy_res.needs_more_data
    assert [a.id for a in integrated_res.recommendation.alternatives] == [
        a.id for a in legacy_res.alternatives
    ]
    assert [a.matchScore for a in integrated_res.recommendation.alternatives] == [
        a.matchScore for a in legacy_res.alternatives
    ]
    assert integrated_res.recommendation.top.reasons == legacy_res.top.reasons
    if face_shape != "rectangle":
        assert _snapshot_summary(integrated_res.recommendation) == _snapshot_summary(legacy_res)
    else:
        assert integrated_res.recommendation.appearance.faceShape == "rectangular"


def test_authenticated_parity_with_preferences_saved_looks_and_exclusions(authoritative_corpus):
    docs, _, _ = authoritative_corpus
    source = CatalogKnowledgeSource()

    legacy_app = AppearanceProfile(
        faceShape="oval",
        skinTone="w02",
        bodyType="slim",
        styleType="classic",
        sourceRunId="run-grooming-auth-1",
    )
    legacy_prefs = HairstylePreferences(
        preferredLookIds=frozenset({"full_beard", "classic_stubble"}),
        excludedLookIds=frozenset({"structured_goatee"}),
    )
    legacy_res = grooming_rules.recommend_grooming(source, legacy_app, legacy_prefs)

    ctx_res = _auth_ctx(
        face_shape="oval",
        preferred_look_ids=("full_beard",),
        excluded_look_ids=("structured_goatee",),
        saved_look_ids=("classic_stubble", "textured_quiff"),  # hairstyle ID ignored
    )
    integrated_res = evaluate_grooming_internal(
        ctx_res,
        journey="beard",
        operational_source=source,
        corpus_documents=docs,
    )

    assert _snapshot_summary(integrated_res.recommendation) == _snapshot_summary(legacy_res)
    assert integrated_res.personalization_used is True
    assert integrated_res.saved_look_ids_applied == ("classic_stubble",)
    assert integrated_res.recommendation.top.id == "classic_stubble"


def test_all_excluded_candidates_raises_knowledge_error(authoritative_corpus):
    docs, _, _ = authoritative_corpus
    source = CatalogKnowledgeSource()
    all_ids = tuple(look.id for look in source.retrieve_grooming_looks())

    with pytest.raises(KnowledgeError, match="no grooming looks after filtering"):
        grooming_rules.recommend_grooming(
            source,
            AppearanceProfile(faceShape="oval"),
            HairstylePreferences(excludedLookIds=frozenset(all_ids)),
        )

    ctx_res = _guest_ctx(face_shape="oval", excluded_look_ids=all_ids)
    with pytest.raises(KnowledgeError, match="no grooming looks after filtering"):
        evaluate_grooming_internal(ctx_res, operational_source=source, corpus_documents=docs)


# ---------------------------------------------------------------------------
# 2. Beard Presence, Atomic Clearing & Journey Preservation
# ---------------------------------------------------------------------------


def test_beard_presence_states_and_atomic_clearing(authoritative_corpus):
    docs, _, _ = authoritative_corpus
    source = CatalogKnowledgeSource()

    # 1. beard_present=False atomically clears all 7 BEARD_DETAILS
    ctx_absent = _auth_ctx(
        face_shape="oval",
        style_profile_extra={
            "beard_present": False,
            "current_beard_style_id": "full_beard",
            "beard_density": "dense",
            "beard_color": "black",
            "beard_length_category": "medium",
            "beard_length_cm": 15.0,
            "beard_coverage_pattern": "full",
            "beard_growth_direction": "downward",
        },
        legacy_appearance=AppearanceProfile(
            faceShape="oval",
            skinTone="w02",
            bodyType="slim",
            styleType="classic",
            sourceRunId="stale-run",
        ),
    )
    for key in BEARD_DETAILS:
        assert getattr(ctx_absent.context.appearance.beard, key) is None
        assert ctx_absent.trace.fields[key].status == "cleared"
        assert ctx_absent.trace.fields[key].precedence_rule == "beard_present_false_atomic_clear"

    res_absent = evaluate_grooming_internal(
        ctx_absent, journey="beard", operational_source=source, corpus_documents=docs
    )
    assert res_absent.trace.resolved_personal_fields["beard_present"] is False
    for key in BEARD_DETAILS:
        assert res_absent.trace.resolved_personal_fields[key] is None
    assert "beard_present_false_atomic_clear_preserved" in res_absent.trace.unsupported_mappings
    # Future beard styles are NOT excluded merely because beard_present=False
    assert len(res_absent.recommendation.alternatives) == 3

    # 2. beard_present=True preserves details
    ctx_present = _auth_ctx(
        face_shape="oval",
        style_profile_extra={
            "beard_present": True,
            "current_beard_style_id": "full_beard",
            "beard_density": "dense",
        },
    )
    res_present = evaluate_grooming_internal(
        ctx_present, journey="beard", operational_source=source, corpus_documents=docs
    )
    assert res_present.trace.resolved_personal_fields["beard_present"] is True
    assert res_present.trace.resolved_personal_fields["current_beard_style_id"] == "full_beard"
    assert res_present.trace.resolved_personal_fields["beard_density"] == "dense"

    # 3. beard_present=None stays unknown (distinct from False and True)
    ctx_unknown = _auth_ctx(face_shape="oval")
    res_unknown = evaluate_grooming_internal(
        ctx_unknown, journey="beard", operational_source=source, corpus_documents=docs
    )
    assert res_unknown.trace.resolved_personal_fields["beard_present"] is None
    assert _snapshot_summary(res_absent.recommendation)["recommendations"] == _snapshot_summary(res_present.recommendation)["recommendations"]
    assert _snapshot_summary(res_absent.recommendation)["recommendations"] == _snapshot_summary(res_unknown.recommendation)["recommendations"]


def test_beard_vs_general_grooming_journey_semantics(authoritative_corpus):
    docs, _, _ = authoritative_corpus
    source = CatalogKnowledgeSource()
    ctx_res = _auth_ctx(face_shape="oval")

    # Beard journey applies requested_beard_style ("full_beard" -> +0.03 boost)
    res_beard = evaluate_grooming_internal(
        ctx_res,
        journey="beard",
        requested_beard_style="full_beard",
        operational_source=source,
        corpus_documents=docs,
    )
    assert res_beard.journey == "beard"
    assert res_beard.trace.decision_task == "beard_recommendation"
    assert res_beard.requested_beard_style_applied == "full_beard"
    beard_full = next(a for a in res_beard.recommendation.alternatives if a.id == "full_beard")
    assert beard_full.matchScore == 0.86  # 0.75 + 0.08 (oval) + 0.03 (requested)

    # General grooming journey works without beard inputs and does NOT apply requested_beard_style
    res_general = evaluate_grooming_internal(
        ctx_res,
        journey="grooming",
        requested_beard_style="full_beard",
        operational_source=source,
        corpus_documents=docs,
    )
    assert res_general.journey == "grooming"
    assert res_general.trace.decision_task == "general_grooming_recommendation"
    assert res_general.requested_beard_style_applied is None
    assert "requested_beard_style_not_applied_for_general_grooming_journey" in res_general.trace.unsupported_mappings
    gen_full = next(a for a in res_general.recommendation.alternatives if a.id == "full_beard")
    assert gen_full.matchScore == 0.83  # 0.75 + 0.08 (oval), no beard boost


# ---------------------------------------------------------------------------
# 3. Counterfactuals & Precedence
# ---------------------------------------------------------------------------


def test_explicit_face_shape_correction_overrides_stale_legacy(authoritative_corpus):
    docs, _, _ = authoritative_corpus
    source = CatalogKnowledgeSource()

    ctx_res = _auth_ctx(
        face_shape="oval",
        style_profile_extra={
            "_provenance_face_shape": {
                "value": "oval",
                "source": "user",
                "confirmed_by_user": True,
            }
        },
        facial_profile={
            "face_shape": {
                "value": "square",
                "source": "vision",
                "status": "inferred",
                "confirmed_by_user": False,
            }
        },
        legacy_appearance=AppearanceProfile(
            faceShape="rectangular",
            skinTone="w02",
            bodyType="slim",
            styleType="classic",
        ),
    )
    assert ctx_res.context.appearance.face.face_shape == "oval"
    res = evaluate_grooming_internal(ctx_res, operational_source=source, corpus_documents=docs)
    assert res.recommendation.appearance.faceShape == "oval"
    assert res.recommendation.top.matchScore == 0.98


def test_represented_unused_attributes_produce_no_new_influence(authoritative_corpus):
    docs, _, _ = authoritative_corpus
    source = CatalogKnowledgeSource()
    plain = evaluate_grooming_internal(
        _auth_ctx(face_shape="oval"), operational_source=source, corpus_documents=docs
    )
    enriched = evaluate_grooming_internal(
        _auth_ctx(
            face_shape="oval",
            style_profile_extra={
                "beard_present": True,
                "beard_density": "dense",
                "beard_growth_direction": "downward",
            },
            preferences_extra={
                "structured_goals": [
                    {"category": "grooming", "status": "in_progress", "desiredOutcome": "low_maintenance"}
                ],
                "style_preferences": {"preferred_vibes": ["minimal"]},
            },
        ),
        operational_source=source,
        corpus_documents=docs,
    )
    assert _snapshot_summary(plain.recommendation) == _snapshot_summary(enriched.recommendation)
    assert "beard_profile_attributes_not_consumed_by_legacy_evaluator" in enriched.trace.unsupported_mappings
    assert "structured_goals_not_consumed_by_legacy_evaluator" in enriched.trace.unsupported_mappings


# ---------------------------------------------------------------------------
# 4. Learning Cutoff & Owner Isolation
# ---------------------------------------------------------------------------


def test_learning_disabled_and_active_cutoff_safeguards(authoritative_corpus):
    docs, _, _ = authoritative_corpus
    source = CatalogKnowledgeSource()
    cutoff = datetime(2026, 5, 15, 0, 0, tzinfo=timezone.utc)

    # 1. Learning disabled excludes saved_look_ids
    res_disabled = evaluate_grooming_internal(
        _auth_ctx(
            face_shape="oval",
            learning_enabled=False,
            saved_look_ids=("full_beard",),
            preferred_look_ids=("classic_stubble",),
        ),
        operational_source=source,
        corpus_documents=docs,
    )
    assert res_disabled.saved_look_ids_applied == ()
    assert "saved_look_ids_excluded_by_learning_controls" in res_disabled.trace.unsupported_mappings
    # Explicit preference remains protected
    assert "classic_stubble" in res_disabled.legacy_context.preferences.preferredLookIds

    # 2. Identifier-only saved_look_ids CANNOT bypass active cutoff
    res_id_only_cutoff = evaluate_grooming_internal(
        _auth_ctx(
            face_shape="oval",
            learning_enabled=True,
            learning_cutoff=cutoff,
            saved_look_ids=("full_beard",),
        ),
        operational_source=source,
        corpus_documents=docs,
    )
    assert res_id_only_cutoff.saved_look_ids_applied == ()
    assert res_id_only_cutoff.personalization_used is False
    assert (
        "saved_look_ids_excluded_under_active_e7c_cutoff_without_timestamps"
        in res_id_only_cutoff.trace.unsupported_mappings
    )
    assert "saved_look_ids_lack_per_item_timestamps_under_e7c_cutoff" in res_id_only_cutoff.limitations

    # 3. Timestamped SavedLookRecords: after cutoff eligible, at/before cutoff excluded
    rows = [
        SavedLookRecord(
            id=UUID(int=1),
            look_id="full_beard",
            title="Full Beard",
            snapshot={},
            source_run_id=None,
            created_at=datetime(2026, 5, 20, 0, 0, tzinfo=timezone.utc),  # after cutoff
            source_context="grooming",
        ),
        SavedLookRecord(
            id=UUID(int=2),
            look_id="classic_stubble",
            title="Classic Stubble",
            snapshot={},
            source_run_id=None,
            created_at=cutoff,  # at cutoff -> excluded
            source_context="grooming",
        ),
    ]
    res_ts = evaluate_grooming_internal(
        _auth_ctx(face_shape="oval", learning_enabled=True, learning_cutoff=cutoff),
        operational_source=source,
        corpus_documents=docs,
        saved_look_records=rows,
    )
    assert res_ts.saved_look_ids_applied == ("full_beard",)
    assert res_ts.personalization_used is True


def test_guest_and_owner_isolation_and_no_state_writes(authoritative_corpus):
    docs, _, _ = authoritative_corpus

    with pytest.raises(OwnerIsolationError):
        ContextBuilder.build(owner=OwnerScope.guest(), saved_look_ids=("full_beard",))

    with pytest.raises(OwnerIsolationError):
        ContextBuilder.build(
            owner=OwnerScope.authenticated(_OWNER_A),
            style_profile={"user_id": _OWNER_B, "face_shape": "oval"},
        )

    # Pure construction/evaluation performs zero DB writes and keeps history disabled
    ctx_res = _auth_ctx(face_shape="oval")
    assert ctx_res.context.history_learning.attribute_history_enabled is False
    res = evaluate_grooming_internal(ctx_res, corpus_documents=docs)
    assert res.context_result.context.history_learning.attribute_history_records is None


# ---------------------------------------------------------------------------
# 5. Knowledge Boundaries & Authorization Safety
# ---------------------------------------------------------------------------


def test_grooming_knowledge_identity_eligibility_and_unconsumed(authoritative_corpus):
    docs, _, _ = authoritative_corpus
    ctx_res = _guest_ctx(face_shape="oval")
    queries = (
        KnowledgeQuery(domain="grooming", catalog_code="full_beard"),
        KnowledgeQuery(domain="grooming", catalog_code="unknown_beard"),
        KnowledgeQuery(domain="grooming", concept="grooming-full-beard"),
        KnowledgeQuery(domain="grooming", concept="grooming-anchor-beard"),
        KnowledgeQuery(domain="grooming", rule_id="rule-grooming-beard-construction"),
    )
    res = evaluate_grooming_internal(ctx_res, queries=queries, corpus_documents=docs)
    items = {it.requested_concept: it for it in res.knowledge_result.items}
    traces = {tr.requested_knowledge: tr for tr in res.trace.knowledge_entries}

    assert items["full_beard"].identity.mapping_kind == "related"
    assert items["unknown_beard"].identity.resolution_kind == "unknown"
    assert items["grooming-full-beard"].lifecycle_status == "draft"
    assert items["grooming-full-beard"].eligibility.customer_eligible is False
    assert items["grooming-anchor-beard"].lifecycle_status == "draft"
    assert items["rule-grooming-beard-construction"].lifecycle_status == "draft"
    assert len(items["rule-grooming-beard-construction"].claims) == 11
    assert traces["grooming-full-beard"].consumed_by_evaluator is False
    assert traces["rule-grooming-beard-construction"].consumed_by_evaluator is False


def test_authorization_fail_closed_and_dormant_gates(authoritative_corpus):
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
    # Direct construction of TrustedKnowledgeAuthorization fails closed even for published docs
    pub_rule = {
        "doc_id": "rule-synthetic-d14b-grooming",
        "doc_type": "rule",
        "status": "published",
        "version": 1,
        "language": "en",
        "provenance": {
            "source": "Synthetic D1.4B fixture",
            "source_type": "INFERRED",
            "confidence": None,
        },
        "payload": {"when": {"face_shape": "oval"}, "effect": "Synthetic beard rule"},
        "claims": [
            {
                "claim_id": "c1",
                "claim_type": "observable_characteristic",
                "statement": "Test grooming claim",
                "support": "supported",
                "evidence": [{"kind": "local", "doc_id": "term-navy"}],
                "applicability": {"scope": "Beard", "conditions": {"face_shape": "oval"}},
                "limitations": ["Lighting can affect perception."],
                "review": {
                    "reviewer": "reviewer-a",
                    "document_version": 1,
                    "reviewed_at": _NOW.isoformat(),
                },
            }
        ],
    }
    syn_docs = list(docs) + [pub_rule]
    syn_idx = corpus.build_index(syn_docs)
    syn_digest = corpus.content_digest(syn_docs)
    direct_auth = TrustedKnowledgeAuthorization(
        domain="grooming",
        purpose="decision_evaluation",
        gate_active=True,
        expected_corpus_digest=syn_digest,
    )
    from app.domain.services.knowledge_resolver import KnowledgeResolver

    res_direct = KnowledgeResolver.resolve(
        ctx_res,
        decision_task="beard_recommendation",
        queries=(KnowledgeQuery(domain="grooming", rule_id="rule-synthetic-d14b-grooming"),),
        corpus_index=syn_idx,
        snapshot_digest=syn_digest,
        authorization=direct_auth,
    )
    assert res_direct.items[0].eligibility.eligible is False
    assert res_direct.items[0].eligibility.reason == "missing_trusted_gate"

    # Even with a signed receipt_bundle, direct TrustedKnowledgeAuthorization fails closed
    anchor = TrustAnchor(
        authority_id="test-authority-d14b",
        trusted_reviewers=frozenset({"reviewer-a"}),
        trusted_usage_approvers=frozenset({"usage-approver-b"}),
        trusted_release_authorizers=frozenset({"release-owner-c"}),
        trusted_withdrawers=frozenset({"release-owner-c"}),
        hmac_secret=b"test-secret-d14b",
        require_hmac=True,
        test_only=True,
    )
    review_digest = corpus.qualitative_rule_digest(pub_rule, syn_idx["by_id"], release=False)
    release_digest = corpus.qualitative_rule_digest(pub_rule, syn_idx["by_id"], release=True)
    receipt = {
        "receipt_id": "rcpt-d14b-1",
        "schema_version": 1,
        "doc_id": "rule-synthetic-d14b-grooming",
        "version": 1,
        "purpose": "ranking",
        "state": "active",
        "corpus_digest": syn_digest,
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
            "scope": "Beard",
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
    bundle_data = sign_bundle_for_tests(
        {"format_version": 1, "bundle_id": "bundle-d14b", "receipts": [receipt]},
        authority_id="test-authority-d14b",
        hmac_secret=b"test-secret-d14b",
    )
    verified_bundle = verify_receipt_bundle_data(
        bundle_data,
        documents=syn_docs,
        trust_anchor=anchor,
        now=_NOW,
    )
    direct_auth_with_bundle = TrustedKnowledgeAuthorization(
        domain="grooming",
        purpose="ranking",
        gate_active=True,
        receipt_bundle=verified_bundle,
        allow_test_only=True,
        expected_corpus_digest=syn_digest,
    )
    res_direct_bundle = KnowledgeResolver.resolve(
        _auth_ctx(face_shape="oval"),
        decision_task="beard_recommendation",
        queries=(KnowledgeQuery(domain="grooming", rule_id="rule-synthetic-d14b-grooming", usage_purpose="ranking"),),
        corpus_index=syn_idx,
        snapshot_digest=syn_digest,
        authorization=direct_auth_with_bundle,
        evaluation_time=_NOW,
    )
    assert res_direct_bundle.items[0].eligibility.eligible is False
    assert res_direct_bundle.items[0].eligibility.reason == "unverified_direct_authorization"

    # CombinedDecisionInput rejects wrong type
    with pytest.raises(TypeError):
        evaluate_grooming_from_combined_input("not-a-combined-input", knowledge_source=CatalogKnowledgeSource())  # type: ignore[arg-type]

    # All K8-K14 production guidance gates remain dormant
    dormancy = inspect_guidance_gate_dormancy()
    assert len(dormancy) == 7
    assert all(not s.active and s.reason == "dormant_fail_closed" for s in dormancy)

    # Authoritative corpus integrity
    assert len(docs) == 489
    assert digest == "6836d8e7ac7ea78615930631030bc3f533e770b1a2afcc81993f45ec21fc9b98"
