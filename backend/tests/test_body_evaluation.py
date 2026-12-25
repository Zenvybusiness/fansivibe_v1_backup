"""Focused tests for Module 4 D2.6 Body Appearance Intelligence."""

from __future__ import annotations

import ast
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest

from app.application.body_evaluation import evaluate_body_appearance_internal
from app.application.complete_looks_consumer import evaluate_complete_looks_internal
from app.application.grooming_consumer import evaluate_grooming_internal
from app.application.hairstyle_consumer import evaluate_hairstyle_internal
from app.application.knowledge_gates import inspect_guidance_gate_dormancy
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
    INFORMATION_AVAILABLE,
    POLICY_BLOCKED,
    SUPPORTED_COMPATIBLE,
    SUPPORTED_CONSTRAINT,
    SUPPORTED_FEASIBLE,
    UNKNOWN,
)
from app.domain.services.body_evaluation import (
    ALL_BODY_FIELDS,
    BODY_MEASUREMENT_FIELDS,
    GarmentCandidateQuery,
    SyntheticBodyGarmentConstraintSpec,
    build_body_appearance_input,
    evaluate_body_appearance_intelligence,
)
from app.domain.services.context_builder import ContextBuilder, OwnerIsolationError
from app.domain.services.decision_context import OwnerScope
from app.domain.services.knowledge_resolver import (
    KnowledgeQuery,
    KnowledgeResolver,
    TrustedKnowledgeAuthorization,
)
from app.domain.skin_body_observations import SkinBodyObservations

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
    body_type: str = "",
    style_profile: dict | None = None,
    preferences: dict | None = None,
    skin_body_observations: SkinBodyObservations | None = None,
    appearance_max_age_days: int = 0,
):
    return ContextBuilder.build(
        owner=OwnerScope(is_authenticated=True, owner_id=owner_id),
        legacy_appearance=AppearanceProfile(faceShape="oval", bodyType=body_type),
        style_profile=style_profile or {},
        preferences=preferences or {},
        skin_body_observations=skin_body_observations,
        evaluation_time=_NOW,
        appearance_max_age_days=appearance_max_age_days,
    )


def test_pure_domain_ast_boundary():
    """Verify body_evaluation.py, skin_evaluation.py, and appearance_evaluation.py are pure Python."""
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
    for fname in ("body_evaluation.py", "skin_evaluation.py", "appearance_evaluation.py"):
        tree = ast.parse((base / fname).read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    assert alias.name.split(".")[0] not in forbidden, f"{fname}: {alias.name}"
            elif isinstance(node, ast.ImportFrom) and node.module:
                top = node.module.split(".")[0]
                prefix = ".".join(node.module.split(".")[:2])
                assert top not in forbidden and prefix not in forbidden, f"{fname}: {node.module}"


def test_body_input_boundary_measurements_proportions_correction_and_clear(
    authoritative_corpus,
):
    """Verify 17 body fields, 12 positive-cm measurements (incl. foot_length_cm), derived proportions, correction & clear."""
    docs, _idx, _digest = authoritative_corpus
    assert len(BODY_MEASUREMENT_FIELDS) == 12
    assert "foot_length_cm" in BODY_MEASUREMENT_FIELDS
    assert len(ALL_BODY_FIELDS) == 17

    full_sp = {
        "body_type": "average",
        "body_shape": "rectangle",
        "height_cm": 178.0,
        "shoulder_width_cm": 44.5,
        "chest_circumference_cm": 98.0,
        "waist_circumference_cm": 80.0,
        "hip_circumference_cm": 96.0,
        "neck_circumference_cm": 38.0,
        "upper_arm_circumference_cm": 31.0,
        "thigh_circumference_cm": 54.0,
        "inseam_cm": 81.0,
        "arm_length_cm": 62.0,
        "torso_length_cm": 52.0,
        "foot_length_cm": 27.5,
        "torso_leg_proportion": "balanced",
        "shoulder_slope": "moderately_sloped",
        "usual_posture_appearance": "mostly_upright",
        "_provenance_waist_circumference_cm": {
            "value": 80.0,
            "source": "manual_correction",
            "confirmed_by_user": True,
            "confidence": "high",
            "observed_at": (_NOW - timedelta(days=5)).isoformat(),
        },
    }
    ctx_full = _build_ctx(body_type="average", style_profile=full_sp)
    res = evaluate_body_appearance_internal(ctx_full, corpus_documents=docs)

    assert res.score_influence is False
    assert res.ranking_influence is False
    assert res.explanation_influence is False
    assert tuple(res.body_input.fields.keys()) == ALL_BODY_FIELDS
    assert res.body_input.fields["foot_length_cm"].normalized_value == pytest.approx(27.5)

    with pytest.raises(Exception):
        res.body_input.fields["height_cm"] = None  # type: ignore[index]

    # All 3 derived proportions computed with manual_cm_ratio_v1 provenance
    props = res.body_input.derived_proportions
    assert props["waistToHipCircumference"].status == "available"
    assert props["waistToHipCircumference"].method == "manual_cm_ratio_v1"
    assert props["waistToHipCircumference"].value == pytest.approx(80.0 / 96.0)
    assert props["chestToWaistCircumference"].value == pytest.approx(98.0 / 80.0)
    assert props["shoulderWidthToHeight"].value == pytest.approx(44.5 / 178.0)

    # Explicit correction updates derived ratio while prior ctx_full remains unchanged
    sp_corrected = dict(full_sp)
    sp_corrected["waist_circumference_cm"] = 84.0
    sp_corrected["_provenance_waist_circumference_cm"] = {
        "value": 84.0,
        "source": "manual_correction",
        "confirmed_by_user": True,
    }
    ctx_corrected = _build_ctx(body_type="average", style_profile=sp_corrected)
    res_corrected = evaluate_body_appearance_internal(ctx_corrected, corpus_documents=docs)
    assert res_corrected.body_input.derived_proportions["waistToHipCircumference"].value == pytest.approx(
        84.0 / 96.0
    )
    assert res.body_input.derived_proportions["waistToHipCircumference"].value == pytest.approx(
        80.0 / 96.0
    )

    # Explicit clear / missing / invalid 0-cm measurement never coerces to 0 or fabricates ratio
    sp_cleared = dict(full_sp)
    sp_cleared["hip_circumference_cm"] = None
    sp_cleared["height_cm"] = 0
    ctx_cleared = ContextBuilder.build(
        owner=OwnerScope(is_authenticated=True, owner_id="11111111-1111-1111-1111-111111111111"),
        style_profile=sp_cleared,
        preferences={},
        evaluation_time=_NOW,
    )
    res_cleared = evaluate_body_appearance_internal(ctx_cleared, corpus_documents=docs)
    assert res_cleared.body_input.fields["hip_circumference_cm"].status == "missing"
    assert res_cleared.body_input.fields["height_cm"].normalized_value is None
    assert (
        res_cleared.body_input.derived_proportions["waistToHipCircumference"].status
        == "missing_input"
    )
    assert (
        res_cleared.body_input.derived_proportions["waistToHipCircumference"].value is None
    )
    assert (
        res_cleared.body_input.derived_proportions["shoulderWidthToHeight"].value is None
    )

    # Unsupported legacy body_type & conflicting/stale inferred observations
    obs_conflict = SkinBodyObservations(
        values=(("bodyType", "curvy"), ("bodyShape", "hourglass")),
        source="vision_adapter",
        model_version="v1",
        analysis_timestamp=_NOW - timedelta(days=180),
    )
    ctx_conflict = _build_ctx(
        style_profile={"body_type": "average", "body_shape": "pear_legacy"},
        skin_body_observations=obs_conflict,
        appearance_max_age_days=90,
    )
    res_conflict = evaluate_body_appearance_internal(ctx_conflict, corpus_documents=docs)
    assert res_conflict.body_input.fields["body_type"].status == "conflicting"
    assert res_conflict.body_input.fields["body_shape"].confirmed_by_user is False
    assert res_conflict.body_input.fields["body_shape"].is_stale is True
    assert res_conflict.candidate_evaluations[0].overall_status == CONFLICTING_INFORMATION


def test_non_medical_posture_boundary_and_pol13_pol14_enforcement(authoritative_corpus):
    """Verify non-medical posture guard, POL-13/14 fail-closed, and info-vs-fit separation."""
    docs, _idx, _digest = authoritative_corpus
    ctx = _build_ctx(
        body_type="average",
        style_profile={
            "body_type": "average",
            "body_shape": "rectangle",
            "chest_circumference_cm": 100.0,
            "waist_circumference_cm": 82.0,
            "usual_posture_appearance": "shoulders_forward",
        },
        preferences={"preferred_fits": ["regular"]},
    )
    res = evaluate_body_appearance_internal(
        ctx,
        corpus_documents=docs,
        garment_queries=(
            GarmentCandidateQuery(
                candidate_id="shirt-m",
                garment_category="tops",
                fit_classification="regular",
                size_label="M",
                size_system="alpha",
            ),
            GarmentCandidateQuery(
                candidate_id="posture-medical",
                requested_scope="scoliosis_spinal_assessment",
                requested_medical_or_treatment=True,
            ),
            GarmentCandidateQuery(
                candidate_id="unapproved-scope-no-keywords",
                requested_scope="clinical_biomechanical_correction",
            ),
        ),
    )
    ev_shirt, ev_med, ev_unapproved = res.candidate_evaluations

    # Information availability is strictly INFORMATION_AVAILABLE, never SUPPORTED_FEASIBLE
    assert ev_shirt.body_type_and_shape_information.status == INFORMATION_AVAILABLE
    assert ev_shirt.measurement_information.status == INFORMATION_AVAILABLE
    assert ev_shirt.posture_appearance_and_non_medical_boundary.status == INFORMATION_AVAILABLE

    # Physical fit & silhouette remain POLICY_BLOCKED under POL-13 & POL-14
    assert ev_shirt.physical_garment_fit_feasibility.status == POLICY_BLOCKED
    assert "POL-14" in ev_shirt.physical_garment_fit_feasibility.policy_blockers
    assert ev_shirt.silhouette_relationship_evaluation.status == POLICY_BLOCKED
    assert "POL-13" in ev_shirt.silhouette_relationship_evaluation.policy_blockers
    assert ev_shirt.explicit_fit_preference_alignment.status == SUPPORTED_COMPATIBLE

    # Medical and unapproved scopes fail closed
    assert ev_med.posture_appearance_and_non_medical_boundary.status == POLICY_BLOCKED
    assert "non_medical_boundary" in ev_med.policy_blockers
    assert ev_unapproved.posture_appearance_and_non_medical_boundary.status == POLICY_BLOCKED
    assert "non_medical_boundary" in ev_unapproved.policy_blockers


def test_isolated_synthetic_comparison_and_mixed_ffo_authorization(authoritative_corpus):
    """Verify synthetic fixture isolation, mixed-FFO receipt isolation, and auth guards."""
    docs, _idx, _digest = authoritative_corpus
    ctx = _build_ctx(
        style_profile={"waist_circumference_cm": 80.0, "hip_circumference_cm": 96.0}
    )

    # 1. Isolated synthetic generic measurement comparison
    res_syn = evaluate_body_appearance_internal(
        ctx,
        corpus_documents=docs,
        garment_queries=(
            GarmentCandidateQuery(candidate_id="syn-trousers-ok"),
            GarmentCandidateQuery(candidate_id="syn-trousers-tight"),
        ),
        synthetic_constraints={
            "syn-trousers-ok": SyntheticBodyGarmentConstraintSpec(
                fixture_id="syn-waist-ease-ok",
                candidate_id="syn-trousers-ok",
                measurement_point="waist_circumference_cm",
                candidate_garment_cm=84.0,
                min_ease_cm=2.0,
                max_ease_cm=6.0,
                target_silhouette="straight",
            ),
            "syn-trousers-tight": SyntheticBodyGarmentConstraintSpec(
                fixture_id="syn-waist-ease-tight",
                candidate_id="syn-trousers-tight",
                measurement_point="waist_circumference_cm",
                candidate_garment_cm=80.5,
                min_ease_cm=2.0,
                max_ease_cm=6.0,
            ),
        },
    )
    ev_ok, ev_tight = res_syn.candidate_evaluations
    assert ev_ok.trace.classification == "synthetic"
    assert ev_ok.customer_eligible is False
    assert ev_ok.explanation_eligible is False
    assert ev_ok.physical_garment_fit_feasibility.status == SUPPORTED_FEASIBLE
    assert ev_ok.silhouette_relationship_evaluation.status == SUPPORTED_COMPATIBLE
    assert ev_tight.physical_garment_fit_feasibility.status == SUPPORTED_CONSTRAINT

    # 2. Mixed FFO pair: 1 test-only receipt-backed + 1 draft rule
    test_docs = [dict(d) for d in docs]
    target_rule = next(
        d for d in test_docs if d["doc_id"] == "rule-body-to-garment-relationship"
    )
    target_rule["status"] = "published"
    target_rule["provenance"] = {**target_rule["provenance"], "confidence": 0.9}
    test_idx = corpus.build_index(test_docs)
    test_digest = corpus.content_digest(test_docs)
    anchor = TrustAnchor(
        authority_id="test-authority-d26",
        trusted_reviewers=frozenset({"reviewer-a"}),
        trusted_usage_approvers=frozenset({"usage-approver-b"}),
        trusted_release_authorizers=frozenset({"release-owner-c"}),
        trusted_withdrawers=frozenset({"release-owner-c"}),
        hmac_secret=b"test-secret-key-d26",
        require_hmac=True,
        test_only=True,
    )
    rev_d = corpus.qualitative_rule_digest(target_rule, test_idx["by_id"], release=False)
    rel_d = corpus.qualitative_rule_digest(target_rule, test_idx["by_id"], release=True)
    sources = []
    seen = set()
    for c in target_rule["claims"]:
        for ev in c.get("evidence", []):
            key = (ev["kind"], ev.get("doc_id") or ev.get("reference"), ev.get("locator"))
            if key not in seen:
                seen.add(key)
                sources.append({"kind": key[0], "reference": key[1], "locator": key[2]})
    receipt = {
        "receipt_id": "rcpt-d26",
        "schema_version": 1,
        "doc_id": "rule-body-to-garment-relationship",
        "version": target_rule["version"],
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
                for c in target_rule["claims"]
            ],
        },
        "usage": {
            "decision": "approved",
            "digest": rev_d,
            "actor": "usage-approver-b",
            "decided_at": _NOW.isoformat(),
            "scope": target_rule["claims"][0]["applicability"]["scope"],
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
        {"format_version": 1, "bundle_id": "bundle-d26", "receipts": [receipt]},
        authority_id="test-authority-d26",
        hmac_secret=b"test-secret-key-d26",
    )
    verified_bundle = verify_receipt_bundle_data(
        signed, documents=test_docs, trust_anchor=anchor, now=_NOW
    )
    assert verified_bundle.bundle_status == "verified"

    res_mixed = evaluate_body_appearance_internal(
        ctx,
        corpus_documents=test_docs,
        receipt_bundle=verified_bundle,
        allow_test_only=True,
        expected_corpus_digest=test_digest,
        usage_purpose="ranking",
        queries=(
            KnowledgeQuery(
                domain="garment",
                rule_id="rule-body-to-garment-relationship",
                subject="body_garment",
                usage_purpose="ranking",
            ),
            KnowledgeQuery(
                domain="garment",
                rule_id="rule-size-physical-fit-evidence",
                subject="size_fit",
                usage_purpose="ranking",
            ),
        ),
    )
    ev_mixed = res_mixed.candidate_evaluations[0]
    assert ev_mixed.test_only is True
    assert ev_mixed.customer_eligible is False
    assert ev_mixed.explanation_eligible is False
    assert ev_mixed.usage_eligible is False
    assert ev_mixed.trace.classification == "isolated_test_only"

    # 3. Direct TrustedKnowledgeAuthorization construction fails closed
    direct_auth = TrustedKnowledgeAuthorization(
        domain="garment",
        purpose="ranking",
        gate_active=True,
        receipt_bundle=verified_bundle,
        allow_test_only=True,
    )
    direct_res = KnowledgeResolver.resolve(
        ctx,
        decision_task="body_appearance_evaluation",
        queries=(KnowledgeQuery(domain="garment", rule_id="rule-body-to-garment-relationship", usage_purpose="ranking"),),
        corpus_index=test_idx,
        authorization=direct_auth,
    )
    assert direct_res.items[0].eligibility.receipt_verified is False
    assert direct_res.items[0].eligibility.customer_eligible is False
    assert direct_res.items[0].eligibility.reason == "unverified_direct_authorization"


def test_six_consumer_parity_owner_isolation_and_dormant_gates(authoritative_corpus):
    """Verify 6-consumer parity, owner isolation, and dormant K8-K14 gates."""
    docs, _idx, _digest = authoritative_corpus
    ctx_base = _build_ctx(body_type="average")
    ctx_rich = _build_ctx(
        body_type="average",
        style_profile={
            "body_type": "average",
            "body_shape": "rectangle",
            "height_cm": 178.0,
            "waist_circumference_cm": 80.0,
            "hip_circumference_cm": 96.0,
            "torso_leg_proportion": "balanced",
            "shoulder_slope": "moderately_sloped",
            "usual_posture_appearance": "mostly_upright",
        },
    )

    h1 = evaluate_hairstyle_internal(ctx_base, corpus_documents=docs)
    h2 = evaluate_hairstyle_internal(ctx_rich, corpus_documents=docs)
    assert h1.recommendation.top == h2.recommendation.top
    assert [c.id for c in h1.recommendation.alternatives] == [
        c.id for c in h2.recommendation.alternatives
    ]

    g1 = evaluate_grooming_internal(ctx_base, corpus_documents=docs)
    g2 = evaluate_grooming_internal(ctx_rich, corpus_documents=docs)
    assert g1.recommendation.top == g2.recommendation.top
    assert [c.id for c in g1.recommendation.alternatives] == [
        c.id for c in g2.recommendation.alternatives
    ]

    wardrobe = [
        SimpleNamespace(id="top-1", category="tops", name="Shirt", color="white", fit="regular"),
        SimpleNamespace(id="bot-1", category="bottoms", name="Trousers", color="navy", fit="regular"),
        SimpleNamespace(id="sho-1", category="footwear", name="Loafers", color="brown"),
    ]
    o1 = evaluate_outfit_internal(ctx_base, wardrobe_items=wardrobe, corpus_documents=docs)
    o2 = evaluate_outfit_internal(ctx_rich, wardrobe_items=wardrobe, corpus_documents=docs)
    assert o1.consumer_result.winner == o2.consumer_result.winner
    assert o1.consumer_result.ranked_candidates == o2.consumer_result.ranked_candidates

    p1 = evaluate_product_personalization_internal(
        ctx_base,
        lambda *a, **kw: SimpleNamespace(items=(), total_count=0),
        corpus_documents=docs,
    )
    p2 = evaluate_product_personalization_internal(
        ctx_rich,
        lambda *a, **kw: SimpleNamespace(items=(), total_count=0),
        corpus_documents=docs,
    )
    assert p1.consumer_result.items == p2.consumer_result.items

    cl1 = evaluate_complete_looks_internal(
        ctx_base,
        lambda *a, **kw: SimpleNamespace(items=(), total_count=0),
        corpus_documents=docs,
    )
    cl2 = evaluate_complete_looks_internal(
        ctx_rich,
        lambda *a, **kw: SimpleNamespace(items=(), total_count=0),
        corpus_documents=docs,
    )
    assert cl1.consumer_result.looks == cl2.consumer_result.looks

    lf1 = evaluate_look_feed_internal(ctx_base, corpus_documents=docs)
    lf2 = evaluate_look_feed_internal(ctx_rich, corpus_documents=docs)
    assert lf1.items == lf2.items

    # Owner/guest isolation
    with pytest.raises(OwnerIsolationError):
        ContextBuilder.build(
            owner=OwnerScope(is_authenticated=True, owner_id="11111111-1111-1111-1111-111111111111"),
            style_profile={"user_id": "22222222-2222-2222-2222-222222222222"},
            preferences={},
            evaluation_time=_NOW,
        )

    # All 7 K8-K14 production gates remain dormant
    dormancy = inspect_guidance_gate_dormancy()
    assert len(dormancy) == 7
    assert all(not g.active for g in dormancy)
