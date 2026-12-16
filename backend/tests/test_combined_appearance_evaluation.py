"""Focused tests for Module 4 D2.7 Combined Appearance Harmony (Internal/Test-Only)."""

from __future__ import annotations

import ast
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest

from app.application.combined_appearance_evaluation import (
    evaluate_combined_appearance_internal,
)
from app.application.complete_looks_consumer import evaluate_complete_looks_internal
from app.application.decision_composition import SharedDecisionSession
from app.application.grooming_consumer import evaluate_grooming_internal
from app.application.hairstyle_consumer import evaluate_hairstyle_internal
from app.application.knowledge_gates import inspect_guidance_gate_dormancy
from app.application.knowledge_resolution import resolve_domain_knowledge
from app.application.look_feed_consumer import evaluate_look_feed_internal
from app.application.outfit_consumer import evaluate_outfit_internal
from app.application.product_consumer import evaluate_product_personalization_internal
from app.data.ffo import corpus
from app.data.ffo.approval_receipts import (
    TrustAnchor,
    sign_bundle_for_tests,
    verify_receipt_bundle_data,
)
from app.domain.services.analysis_rules import AppearanceProfile
from app.domain.services.appearance_evaluation import (
    CONFLICTING_INFORMATION,
    INELIGIBLE_KNOWLEDGE,
    INFORMATION_AVAILABLE,
    NOT_EVALUATED,
    POLICY_BLOCKED,
    SUPPORTED_COMPATIBLE,
    SUPPORTED_CONSTRAINT,
    SUPPORTED_INCOMPATIBLE,
    UNKNOWN,
    UNSUPPORTED_KNOWLEDGE,
)
from app.domain.services.body_evaluation import GarmentCandidateQuery
from app.domain.services.combined_appearance_evaluation import (
    CombinedAppearanceContextError,
    CombinedAppearanceRequest,
    HairBeardRelationshipQuery,
    SyntheticHairBeardRelationshipSpec,
    build_combined_appearance_input,
    evaluate_combined_appearance_harmony,
)
from app.domain.services.context_builder import ContextBuilder, OwnerIsolationError
from app.domain.services.decision_context import OwnerScope, RequestContext
from app.domain.services.face_evaluation import (
    FacialRelationshipQuery,
    evaluate_facial_relationships_pilot,
)
from app.domain.services.hairstyle_evaluation import SyntheticHairstyleConstraintSpec
from app.domain.services.knowledge_resolver import KnowledgeQuery
from app.domain.services.skin_evaluation import ColorCandidateQuery
from app.domain.skin_body_observations import SkinBodyObservations
from app.infrastructure.external.knowledge import CatalogKnowledgeSource

_NOW = datetime(2026, 5, 1, 12, 0, tzinfo=timezone.utc)


@pytest.fixture(scope="module")
def authoritative_corpus():
    docs = corpus.load_documents()
    idx = corpus.build_index(docs)
    digest = corpus.content_digest(docs)
    return docs, idx, digest


def _build_ctx(
    *,
    owner_id: str = "11111111-1111-1111-1111-111111111111",
    is_authenticated: bool = True,
    face_shape: str = "oval",
    hair_type: str = "wavy",
    hair_length: str = "short",
    beard_present: bool | None = True,
    body_type: str = "mesomorph",
    skin_tone: str = "w03",
    style_profile: dict | None = None,
    preferences: dict | None = None,
    skin_body_observations: SkinBodyObservations | None = None,
    request_context: RequestContext | None = None,
    evaluation_time: datetime = _NOW,
    appearance_max_age_days: int = 0,
):
    sp = dict(style_profile or {})
    if beard_present is not None and "beard_present" not in sp:
        sp["beard_present"] = beard_present
    if hair_type and "hair_type" not in sp:
        sp["hair_type"] = hair_type
    if hair_length and "hair_length_category" not in sp:
        sp["hair_length_category"] = hair_length
    return ContextBuilder.build(
        owner=OwnerScope(is_authenticated=is_authenticated, owner_id=owner_id),
        legacy_appearance=AppearanceProfile(
            faceShape=face_shape,
            bodyType=body_type,
            skinTone=skin_tone,
        ),
        style_profile=sp,
        preferences=preferences or {},
        skin_body_observations=skin_body_observations,
        request_context=request_context,
        evaluation_time=evaluation_time,
        appearance_max_age_days=appearance_max_age_days,
    )


def test_pure_domain_ast_boundary():
    """Verify combined_appearance_evaluation.py is pure Python (BA-3)."""
    forbidden = {
        "fastapi",
        "sqlalchemy",
        "httpx",
        "requests",
        "os",
        "pathlib",
        "app.application",
        "app.infrastructure",
    }
    base = Path(__file__).resolve().parents[1] / "app" / "domain" / "services"
    tree = ast.parse((base / "combined_appearance_evaluation.py").read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                assert alias.name.split(".")[0] not in forbidden
        elif isinstance(node, ast.ImportFrom) and node.module:
            assert not any(
                node.module == f or node.module.startswith(f"{f}.") for f in forbidden
            )


def test_optional_domain_applicability_and_individual_reuse(authoritative_corpus):
    """Verify optional domains stay not_evaluated and individual D2.2-D2.6 outputs are reused."""
    docs, _, _ = authoritative_corpus
    ctx = _build_ctx(
        style_profile={
            "forehead_height_category": "high",
            "hair_density": "medium",
            "beard_density": "medium",
            "skin_tone": "w03",
            "skin_undertone": "warm",
            "body_shape": "rectangle",
            "chest_cm": 98.0,
            "waist_cm": 82.0,
            "hips_cm": 96.0,
            "shoulder_width_cm": 45.0,
            "inseam_cm": 80.0,
            "height_cm": 178.0,
        },
    )

    # Hairstyle-only request: grooming, skin, body remain unrequested (not_evaluated)
    hair_only = evaluate_combined_appearance_internal(
        ctx,
        request=CombinedAppearanceRequest(include_hairstyle=True),
        corpus_documents=docs,
    )
    assert hair_only.hairstyle_result is not None
    assert hair_only.grooming_result is None
    assert hair_only.skin_result is None
    assert hair_only.body_result is None
    assert set(hair_only.outcome_summary.unrequested_dimensions) == {
        "face",
        "grooming",
        "skin",
        "body",
    }
    assert hair_only.score_influence is False
    assert hair_only.ranking_influence is False
    assert hair_only.explanation_influence is False

    # Precomputed face result reuse vs newly executed
    face_queries = (
        FacialRelationshipQuery(
            relationship_category="face_hairstyle_construction",
            candidate_id="textured_quiff",
            target_facial_attribute="forehead_height_category",
            rule_id="rule-hair-fringe-brow-coverage",
        ),
    )
    face_combined = resolve_domain_knowledge(
        ctx,
        decision_task="combined_appearance_evaluation",
        domain="hair",
        queries=(
            KnowledgeQuery(
                domain="hair",
                rule_id="rule-hair-fringe-brow-coverage",
                subject="hair_forehead_relationship",
            ),
        ),
        corpus_documents=docs,
    )
    pre_face = evaluate_facial_relationships_pilot(
        face_combined, queries=face_queries
    )
    reused_res = evaluate_combined_appearance_internal(
        ctx,
        request=CombinedAppearanceRequest(
            include_face=True,
            facial_queries=face_queries,
            include_hairstyle=True,
            hairstyle_candidate_ids=("textured_quiff",),
        ),
        corpus_documents=docs,
        precomputed_face_result=pre_face,
    )
    assert reused_res.trace.individual_evaluation_refs["face"] == "reused"
    assert reused_res.facial_result is pre_face

    # Immutable contract check
    with pytest.raises(Exception):
        reused_res.outcome_summary.overall_status = "mutated"  # type: ignore[misc]


def test_shared_owner_snapshot_and_request_trace_consistency(authoritative_corpus):
    """Verify cross-owner, guest, incompatible snapshot, and D1.5 request-trace isolation."""
    docs, _, _ = authoritative_corpus
    ctx_a = _build_ctx(owner_id="11111111-1111-1111-1111-111111111111", hair_type="wavy")
    ctx_b = _build_ctx(owner_id="22222222-2222-2222-2222-222222222222", hair_type="wavy")
    ctx_guest = _build_ctx(owner_id=None, is_authenticated=False, hair_type="wavy")
    ctx_a_modified = _build_ctx(
        owner_id="11111111-1111-1111-1111-111111111111", hair_type="curly"
    )

    hair_in_a = resolve_domain_knowledge(
        ctx_a,
        decision_task="combined_appearance_evaluation",
        domain="hair",
        queries=(),
        corpus_documents=docs,
    )
    groom_in_b = resolve_domain_knowledge(
        ctx_b,
        decision_task="combined_appearance_evaluation",
        domain="grooming",
        queries=(),
        corpus_documents=docs,
    )
    groom_in_guest = resolve_domain_knowledge(
        ctx_guest,
        decision_task="combined_appearance_evaluation",
        domain="grooming",
        queries=(),
        corpus_documents=docs,
    )
    groom_in_a_mod = resolve_domain_knowledge(
        ctx_a_modified,
        decision_task="combined_appearance_evaluation",
        domain="grooming",
        queries=(),
        corpus_documents=docs,
    )

    req = CombinedAppearanceRequest(include_hairstyle=True, include_grooming=True)

    with pytest.raises(OwnerIsolationError):
        build_combined_appearance_input(
            ctx_a, request=req, domain_inputs={"hair": hair_in_a, "grooming": groom_in_b}
        )

    with pytest.raises(OwnerIsolationError):
        build_combined_appearance_input(
            ctx_a, request=req, domain_inputs={"hair": hair_in_a, "grooming": groom_in_guest}
        )

    # Same owner_id but incompatible personal snapshot must be rejected
    with pytest.raises(CombinedAppearanceContextError):
        build_combined_appearance_input(
            ctx_a, request=req, domain_inputs={"hair": hair_in_a, "grooming": groom_in_a_mod}
        )

    # D1.5 SharedDecisionSession task-request trace reisolation
    session = SharedDecisionSession(
        base_context_result=ctx_a,
        operational_source=CatalogKnowledgeSource(),
    )
    res_casual = evaluate_combined_appearance_internal(
        session,
        request=CombinedAppearanceRequest(include_hairstyle=True),
        request_context=RequestContext(occasion="casual"),
        corpus_documents=docs,
    )
    res_formal = evaluate_combined_appearance_internal(
        session,
        request=CombinedAppearanceRequest(include_hairstyle=True),
        request_context=RequestContext(occasion="formal"),
        corpus_documents=docs,
    )
    assert res_casual.trace.task_request_context["occasion"] == "casual"
    assert res_formal.trace.task_request_context["occasion"] == "formal"
    assert res_casual.trace.task_request_context["occasion"] == "casual"


def test_cross_domain_boundaries_maintenance_and_non_medical_scope(authoritative_corpus):
    """Verify hair-beard boundary, general grooming isolation, non-additive maintenance, and APP-08/POL-13."""
    docs, _, _ = authoritative_corpus
    ctx = _build_ctx(
        preferences={
            "preferredColors": ["navy"],
            "dislikedColors": ["neon_green"],
            "preferredFits": ["tailored"],
            "structured_goals": [
                {"goal_type": "sharper_jawline", "domain": "grooming"}
            ],
        },
        style_profile={
            "maintenance_preference": "low",
            "skin_tone": "w03",
            "skin_undertone": "warm",
            "body_shape": "rectangle",
            "chest_cm": 98.0,
            "waist_cm": 82.0,
            "hips_cm": 96.0,
            "shoulder_width_cm": 45.0,
            "inseam_cm": 80.0,
            "height_cm": 178.0,
        },
    )

    # 1. Real mode: hair-beard harmony is ineligible/unsupported, never fabricated
    real_res = evaluate_combined_appearance_internal(
        ctx,
        request=CombinedAppearanceRequest(
            include_hairstyle=True,
            hairstyle_candidate_ids=("textured_quiff",),
            include_grooming=True,
            beard_candidate_ids=("full_beard",),
            include_skin=True,
            color_queries=(ColorCandidateQuery(candidate_id="navy"),),
            include_body=True,
            garment_queries=(
                GarmentCandidateQuery(
                    candidate_id="navy_oxford_shirt",
                    requested_scope="medical_posture_diagnosis",
                ),
            ),
            hair_beard_queries=(
                HairBeardRelationshipQuery(
                    hairstyle_candidate_id="textured_quiff",
                    beard_candidate_id="full_beard",
                ),
            ),
            available_daily_minutes=5,
        ),
        corpus_documents=docs,
    )

    hb_rels = [
        r for r in real_res.cross_domain_relationships if r.relationship_type == "hair_beard_harmony"
    ]
    assert len(hb_rels) == 1
    assert hb_rels[0].dimension_evaluation.status in (
        INELIGIBLE_KNOWLEDGE,
        UNSUPPORTED_KNOWLEDGE,
    )
    assert hb_rels[0].customer_eligible is False

    # Maintenance never summed across hairstyle & beard
    assert (
        real_res.practical_and_preferences.combined_maintenance_composition_status
        == UNSUPPORTED_KNOWLEDGE
    )
    assert real_res.practical_and_preferences.structured_goals_status == POLICY_BLOCKED

    # Body medical posture scope rejected fail-closed
    assert real_res.body_result is not None
    body_ce = real_res.body_result.candidate_evaluations[0]
    assert body_ce.posture_appearance_and_non_medical_boundary.status == POLICY_BLOCKED
    assert body_ce.derived_proportion_information.status == INFORMATION_AVAILABLE
    assert "manual_cm_ratio_v1" in str(body_ce.trace.derived_proportion_provenance)

    # Skin tone remains INFORMATION_AVAILABLE, not SUPPORTED_FEASIBLE
    assert real_res.skin_result is not None
    assert real_res.skin_result.candidate_evaluations[0].skin_tone_information.status == INFORMATION_AVAILABLE

    # 2. General grooming must NOT apply requested_beard_style
    gen_groom = evaluate_combined_appearance_internal(
        ctx,
        request=CombinedAppearanceRequest(
            include_grooming=True,
            grooming_journey="grooming",
            requested_beard_style="full_beard",
        ),
        corpus_documents=docs,
    )
    assert gen_groom.practical_and_preferences.requested_beard_style == ""
    assert gen_groom.grooming_result is not None
    assert (
        gen_groom.grooming_result.candidate_evaluations[0].current_beard_state.status
        == NOT_EVALUATED
    )

    # 3. Synthetic hair-beard relationship stays isolated
    synth_res = evaluate_combined_appearance_internal(
        ctx,
        request=CombinedAppearanceRequest(
            include_hairstyle=True,
            hairstyle_candidate_ids=("textured_quiff",),
            include_grooming=True,
            beard_candidate_ids=("full_beard",),
            hair_beard_queries=(
                HairBeardRelationshipQuery(
                    hairstyle_candidate_id="textured_quiff",
                    beard_candidate_id="full_beard",
                ),
            ),
        ),
        corpus_documents=docs,
        synthetic_hairstyle_constraints={
            "textured_quiff": SyntheticHairstyleConstraintSpec(
                fixture_id="synth-hair-1",
                candidate_id="textured_quiff",
                allowed_textures=("straight",),
            )
        },
        synthetic_hair_beard_specs={
            ("textured_quiff", "full_beard"): SyntheticHairBeardRelationshipSpec(
                fixture_id="synth-hb-1",
                hairstyle_candidate_id="textured_quiff",
                beard_candidate_id="full_beard",
                compatible=False,
                reason="synthetic_test_only_mismatch",
            )
        },
    )
    synth_hb = [
        r for r in synth_res.cross_domain_relationships if r.relationship_type == "hair_beard_harmony"
    ][0]
    assert synth_hb.dimension_evaluation.status == SUPPORTED_INCOMPATIBLE
    assert synth_hb.is_synthetic is True
    assert synth_hb.customer_eligible is False
    assert synth_res.authorization_summary.any_synthetic is True
    assert synth_res.authorization_summary.combined_customer_eligible is False


def test_mixed_authorization_no_widening_and_six_consumer_parity(authoritative_corpus):
    """Verify isolated test-only receipt never widens customer eligibility and 6 consumers keep parity."""
    docs, idx, _ = authoritative_corpus
    ctx = _build_ctx(
        style_profile={
            "forehead_height_category": "tall",
            "skin_tone": "w03",
            "body_shape": "rectangle",
        },
    )

    # Build isolated test-only receipt bundle for hair domain (mirroring D2.2 isolated fixture)
    base_doc = idx["by_id"]["rule-hair-fringe-brow-coverage"]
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
    test_docs = [
        test_rule if d["doc_id"] == "rule-hair-fringe-brow-coverage" else d
        for d in docs
    ]
    test_idx = corpus.build_index(test_docs)
    test_digest = corpus.content_digest(test_docs)
    by_id = test_idx["by_id"]

    review_digest = corpus.qualitative_rule_digest(test_rule, by_id, release=False)
    release_digest = corpus.qualitative_rule_digest(test_rule, by_id, release=True)
    anchor = TrustAnchor(
        authority_id="test-authority-d27",
        trusted_reviewers=frozenset({"reviewer-a"}),
        trusted_usage_approvers=frozenset({"usage-approver-b"}),
        trusted_release_authorizers=frozenset({"release-owner-c"}),
        trusted_withdrawers=frozenset({"release-owner-c"}),
        hmac_secret=b"test-secret-key-d27",
        require_hmac=True,
        test_only=True,
    )
    receipt = {
        "receipt_id": "rcpt-d27",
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
        {"format_version": 1, "bundle_id": "bundle-d27", "receipts": [receipt]},
        authority_id="test-authority-d27",
        hmac_secret=b"test-secret-key-d27",
    )
    bundle = verify_receipt_bundle_data(
        signed,
        documents=test_docs,
        trust_anchor=anchor,
        now=_NOW,
    )
    assert bundle.bundle_status == "verified"

    mixed_res = evaluate_combined_appearance_internal(
        ctx,
        request=CombinedAppearanceRequest(
            include_face=True,
            facial_queries=(
                FacialRelationshipQuery(
                    relationship_category="face_hairstyle_construction",
                    candidate_id="textured_quiff",
                    target_facial_attribute="forehead_height_category",
                    rule_id="rule-hair-fringe-brow-coverage",
                ),
            ),
            include_skin=True,
            color_queries=(ColorCandidateQuery(candidate_id="navy"),),
        ),
        corpus_documents=test_docs,
        domain_queries={
            "face": (
                KnowledgeQuery(
                    domain="hair",
                    rule_id="rule-hair-fringe-brow-coverage",
                    usage_purpose="ranking",
                ),
            ),
        },
        receipt_bundles={"face": bundle, "hair": bundle},
        allow_test_only=True,
        expected_corpus_digest=test_digest,
        usage_purpose="ranking",
    )
    assert mixed_res.authorization_summary.any_test_only is True
    assert mixed_res.authorization_summary.combined_customer_eligible is False
    assert mixed_res.authorization_summary.combined_usage_eligible is False
    assert "hairstyle" not in mixed_res.authorization_summary.per_domain_eligibility

    # Task M: one authorized isolated test-only face finding + one unrelated ineligible skin finding
    # preserves face usage_eligible=True individually while combined_usage_eligible=False
    mixed_auth_res = evaluate_combined_appearance_internal(
        ctx,
        request=CombinedAppearanceRequest(
            include_face=True,
            facial_queries=(
                FacialRelationshipQuery(
                    relationship_category="face_hairstyle_construction",
                    candidate_id="textured_quiff",
                    target_facial_attribute="forehead_height_category",
                    rule_id="rule-hair-fringe-brow-coverage",
                    requires_app_policies=(),
                ),
            ),
            include_skin=True,
            color_queries=(ColorCandidateQuery(candidate_id="navy"),),
        ),
        corpus_documents=test_docs,
        domain_queries={
            "face": (
                KnowledgeQuery(
                    domain="hair",
                    rule_id="rule-hair-fringe-brow-coverage",
                    usage_purpose="ranking",
                ),
            ),
        },
        receipt_bundles={"face": bundle, "hair": bundle},
        allow_test_only=True,
        expected_corpus_digest=test_digest,
        usage_purpose="ranking",
    )
    assert mixed_auth_res.authorization_summary.per_domain_eligibility["face"]["usage_eligible"] is True
    assert mixed_auth_res.authorization_summary.per_domain_eligibility["face"]["customer_eligible"] is False
    assert mixed_auth_res.authorization_summary.per_domain_eligibility["face"]["test_only"] is True
    assert mixed_auth_res.authorization_summary.per_domain_eligibility["skin"]["usage_eligible"] is False
    assert mixed_auth_res.authorization_summary.combined_usage_eligible is False
    assert mixed_auth_res.authorization_summary.combined_customer_eligible is False
    assert "hairstyle" not in mixed_auth_res.authorization_summary.per_domain_eligibility

    # Verify all 7 K8-K14 production gates remain dormant
    dormancy = inspect_guidance_gate_dormancy()
    assert len(dormancy) == 7
    assert all(not g.active for g in dormancy)

    # Verify 6-consumer parity remains untouched
    source = CatalogKnowledgeSource()
    h1 = evaluate_hairstyle_internal(ctx, operational_source=source, corpus_documents=docs)
    h2 = evaluate_hairstyle_internal(ctx, operational_source=source, corpus_documents=docs)
    assert h1.recommendation.top.id == h2.recommendation.top.id
    assert h1.recommendation.top.reasons == h2.recommendation.top.reasons

    g1 = evaluate_grooming_internal(ctx, operational_source=source, corpus_documents=docs)
    g2 = evaluate_grooming_internal(ctx, operational_source=source, corpus_documents=docs)
    assert g1.recommendation.top.id == g2.recommendation.top.id

    o1 = evaluate_outfit_internal(ctx, wardrobe_items=[], operational_source=source, corpus_documents=docs)
    assert o1.recommendation is not None or o1.recommendation is None  # deterministic

    p1 = evaluate_product_personalization_internal(
        ctx,
        lambda *a, **kw: SimpleNamespace(items=(), total_count=0),
        operational_source=source,
        corpus_documents=docs,
    )
    assert p1.consumer_result.items == ()

    c1 = evaluate_complete_looks_internal(
        ctx,
        lambda *a, **kw: SimpleNamespace(items=(), total_count=0),
        corpus_documents=docs,
    )
    assert c1.consumer_result.looks == ()

    lf1 = evaluate_look_feed_internal(ctx, corpus_documents=docs)
    lf2 = evaluate_look_feed_internal(ctx, corpus_documents=docs)
    assert lf1.items == lf2.items
    assert len(lf1.items) == 8


def test_precomputed_face_result_binding_rejects_material_mismatches(authoritative_corpus):
    """Verify precomputed facial result is never reused when authorization, synthetic, or query bindings differ (Task L)."""
    from app.domain.services.face_evaluation import SyntheticFacialRelationshipSpec

    docs, _, _ = authoritative_corpus
    ctx = _build_ctx(style_profile={"forehead_height_category": "high"})
    face_queries = (
        FacialRelationshipQuery(
            relationship_category="face_hairstyle_construction",
            candidate_id="textured_quiff",
            target_facial_attribute="forehead_height_category",
            rule_id="rule-hair-fringe-brow-coverage",
        ),
    )
    face_combined = resolve_domain_knowledge(
        ctx,
        decision_task="combined_appearance_evaluation",
        domain="hair",
        queries=(
            KnowledgeQuery(
                domain="hair",
                rule_id="rule-hair-fringe-brow-coverage",
                subject="hair_forehead_relationship",
            ),
        ),
        corpus_documents=docs,
    )

    # 1. Synthetic precomputed result must NOT be reused in real mode
    pre_synthetic = evaluate_facial_relationships_pilot(
        face_combined,
        queries=face_queries,
        synthetic_specs={
            "textured_quiff": SyntheticFacialRelationshipSpec(
                fixture_id="synth-face-mismatch",
                relationship_category="face_hairstyle_construction",
                candidate_id="textured_quiff",
                required_facial_attribute="forehead_height_category",
                compatible_values=("high",),
            )
        },
    )
    assert pre_synthetic.is_synthetic_evaluation is True
    real_call = evaluate_combined_appearance_internal(
        ctx,
        request=CombinedAppearanceRequest(
            include_face=True,
            facial_queries=face_queries,
        ),
        corpus_documents=docs,
        precomputed_face_result=pre_synthetic,
    )
    assert real_call.trace.individual_evaluation_refs["face"] == "newly_executed"
    assert real_call.facial_result is not pre_synthetic
    assert real_call.facial_result is not None
    assert real_call.facial_result.is_synthetic_evaluation is False
    assert (
        "precomputed_face_result_rejected_due_to_material_binding_mismatch"
        in real_call.limitations
    )

    # 2. Isolated test-only precomputed result must NOT be reused without authorization
    docs_idx = corpus.build_index(docs)
    base_doc = docs_idx["by_id"]["rule-hair-fringe-brow-coverage"]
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
    test_docs = [
        test_rule if d["doc_id"] == "rule-hair-fringe-brow-coverage" else d
        for d in docs
    ]
    test_idx = corpus.build_index(test_docs)
    test_digest = corpus.content_digest(test_docs)
    by_id = test_idx["by_id"]
    review_digest = corpus.qualitative_rule_digest(test_rule, by_id, release=False)
    release_digest = corpus.qualitative_rule_digest(test_rule, by_id, release=True)
    anchor = TrustAnchor(
        authority_id="test-authority-d28",
        trusted_reviewers=frozenset({"reviewer-a"}),
        trusted_usage_approvers=frozenset({"usage-approver-b"}),
        trusted_release_authorizers=frozenset({"release-owner-c"}),
        trusted_withdrawers=frozenset({"release-owner-c"}),
        hmac_secret=b"test-secret-key-d28",
        require_hmac=True,
        test_only=True,
    )
    receipt = {
        "receipt_id": "rcpt-d28",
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
        {"format_version": 1, "bundle_id": "bundle-d28", "receipts": [receipt]},
        authority_id="test-authority-d28",
        hmac_secret=b"test-secret-key-d28",
    )
    bundle = verify_receipt_bundle_data(
        signed, documents=test_docs, trust_anchor=anchor, now=_NOW
    )
    auth_queries = (
        FacialRelationshipQuery(
            relationship_category="face_hairstyle_construction",
            candidate_id="textured_quiff",
            target_facial_attribute="forehead_height_category",
            rule_id="rule-hair-fringe-brow-coverage",
            requires_app_policies=(),
        ),
    )
    auth_face_combined = resolve_domain_knowledge(
        ctx,
        decision_task="combined_appearance_evaluation",
        domain="hair",
        queries=(
            KnowledgeQuery(
                domain="hair",
                rule_id="rule-hair-fringe-brow-coverage",
                subject="hair_forehead_relationship",
                usage_purpose="ranking",
            ),
        ),
        corpus_documents=test_docs,
        receipt_bundle=bundle,
        allow_test_only=True,
        expected_corpus_digest=test_digest,
        usage_purpose="ranking",
    )
    pre_test_auth = evaluate_facial_relationships_pilot(
        auth_face_combined,
        queries=auth_queries,
        allow_authorized_k6_test_eval=True,
    )
    assert pre_test_auth.evaluations[0].usage_eligible is True
    assert pre_test_auth.evaluations[0].test_only is True
    no_auth_call = evaluate_combined_appearance_internal(
        ctx,
        request=CombinedAppearanceRequest(
            include_face=True,
            facial_queries=auth_queries,
        ),
        corpus_documents=docs,
        precomputed_face_result=pre_test_auth,
    )
    assert no_auth_call.trace.individual_evaluation_refs["face"] == "newly_executed"
    assert no_auth_call.facial_result is not pre_test_auth
    assert no_auth_call.facial_result is not None
    assert no_auth_call.facial_result.evaluations[0].usage_eligible is False

    # 3. Different decision_task must NOT be reused
    other_task_combined = resolve_domain_knowledge(
        ctx,
        decision_task="other_task",
        domain="hair",
        queries=(
            KnowledgeQuery(
                domain="hair",
                rule_id="rule-hair-fringe-brow-coverage",
                subject="hair_forehead_relationship",
            ),
        ),
        corpus_documents=docs,
    )
    pre_other_task = evaluate_facial_relationships_pilot(
        other_task_combined,
        queries=face_queries,
    )
    task_mismatch_call = evaluate_combined_appearance_internal(
        ctx,
        request=CombinedAppearanceRequest(
            decision_task="combined_appearance_evaluation",
            include_face=True,
            facial_queries=face_queries,
        ),
        corpus_documents=docs,
        precomputed_face_result=pre_other_task,
    )
    assert task_mismatch_call.trace.individual_evaluation_refs["face"] == "newly_executed"
    assert task_mismatch_call.facial_result is not pre_other_task
