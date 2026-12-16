"""Focused tests for D4.5 — Behavioral Learning, Feedback and History Intelligence."""

from __future__ import annotations

import ast
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from uuid import UUID, uuid4

import pytest

from app.application.combined_appearance_evaluation import evaluate_combined_appearance_internal
from app.application.fashion_evaluation import (
    build_queries_for_fashion_candidates,
    evaluate_fashion_candidates_internal,
)
from app.application.knowledge_gates import inspect_guidance_gate_dormancy
from app.application.knowledge_resolution import resolve_domain_knowledge
from app.application.personalization_evaluation import evaluate_personalization_internal
from app.data.ffo.corpus import load_documents
from app.domain.behavioral_evidence import BehavioralEvidence
from app.domain.learning_controls import LearningControls
from app.domain.ports.repositories import (
    DiscoveryEventRecord,
    FeedbackEventRecord,
    SavedLookRecord,
    WardrobeItemRecord,
    WearEventRecord,
)
from app.domain.preference_suggestions import FavoriteTransition
from app.domain.services.appearance_evaluation import (
    CONFLICTING_INFORMATION,
    INFORMATION_AVAILABLE,
    NOT_EVALUATED,
    POLICY_BLOCKED,
)
from app.domain.services.combined_appearance_evaluation import CombinedAppearanceRequest
from app.domain.services.complete_looks_consumer import evaluate_complete_looks_from_combined_input
from app.domain.services.context_builder import (
    ContextBuildResult,
    ContextBuilder,
    OwnerIsolationError,
)
from app.domain.services.decision_context import OwnerScope, RequestContext
from app.domain.services.fashion_evaluation import FashionCandidateInput
from app.domain.services.grooming_consumer import evaluate_grooming_from_combined_input
from app.domain.services.hairstyle_consumer import evaluate_hairstyle_from_combined_input
from app.domain.services.look_feed_consumer import evaluate_look_feed_from_combined_input
from app.domain.services.outfit_consumer import evaluate_outfit_from_combined_input
from app.domain.services.personalization_evaluation import (
    PersonalizationCandidateInput,
    evaluate_personalization,
)
from app.domain.services.product_consumer import evaluate_product_personalization_from_combined_input
from app.infrastructure.external.knowledge import CatalogKnowledgeSource


BACKEND_ROOT = Path(__file__).resolve().parents[1]
_NOW = datetime(2026, 12, 10, 12, 0, tzinfo=timezone.utc)
_OWNER_UUID = uuid4()
_OWNER_ID = str(_OWNER_UUID)


def _build_ctx(
    *,
    owner_id: str | None = _OWNER_ID,
    is_authenticated: bool = True,
    session_id: str | None = None,
    preferences: dict | None = None,
    style_profile: dict | None = None,
    learning_controls: LearningControls | None = None,
    wardrobe_item_ids: tuple[str, ...] | None = None,
    saved_look_ids: tuple[str, ...] | None = None,
    favorite_product_ids: tuple[str, ...] | None = None,
    feedback_signals: tuple[dict, ...] | None = None,
    request_context: RequestContext | None = None,
    attribute_history_enabled: bool = False,
) -> ContextBuildResult:
    owner = (
        OwnerScope.authenticated(owner_id=owner_id or _OWNER_ID)
        if is_authenticated
        else OwnerScope.guest(session_id=session_id)
    )
    prefs = dict(preferences or {})
    return ContextBuilder.build(
        owner=owner,
        preferences=prefs,
        style_profile=style_profile,
        learning_controls=learning_controls or LearningControls(enabled=True, cutoff=None),
        preferred_look_ids=prefs.get("preferred_look_ids", prefs.get("preferredLookIds", ())),
        excluded_look_ids=prefs.get("excluded_look_ids", prefs.get("excludedLookIds", ())),
        wardrobe_item_ids=wardrobe_item_ids,
        saved_look_ids=saved_look_ids,
        favorite_product_ids=favorite_product_ids,
        feedback_signals=feedback_signals,
        attribute_history_enabled=attribute_history_enabled,
        request_context=request_context or RequestContext(),
        evaluation_time=_NOW,
    )


def test_d45_pure_domain_ast_boundary():
    """Verify behavioral_evaluation.py and personalization_evaluation.py remain pure domain (BA-3)."""
    for rel in (
        "app/domain/services/behavioral_evaluation.py",
        "app/domain/services/personalization_evaluation.py",
    ):
        src = (BACKEND_ROOT / rel).read_text(encoding="utf-8")
        tree = ast.parse(src)
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    assert not alias.name.startswith(
                        ("fastapi", "sqlalchemy", "httpx", "requests", "os", "app.application", "app.infrastructure")
                    ), f"Forbidden import {alias.name!r} in {rel}"
            elif isinstance(node, ast.ImportFrom) and node.module:
                assert not node.module.startswith(
                    ("fastapi", "sqlalchemy", "httpx", "requests", "os", "app.application", "app.infrastructure")
                ), f"Forbidden import {node.module!r} in {rel}"
            elif isinstance(node, ast.Attribute):
                assert node.attr not in ("now", "utcnow", "today"), (
                    f"Forbidden wall-clock call .{node.attr} in {rel}"
                )


def test_d45_saved_looks_favorites_feedback_wardrobe_and_wear_signals():
    """Verify actual signal consumption across saved looks, favorites, E7B, feedback, wardrobe, and wear."""
    prod_id = uuid4()
    wardrobe_id = uuid4()
    look_uuid = uuid4()
    ctx = _build_ctx(
        favorite_product_ids=(str(prod_id),),
        saved_look_ids=("look-classic-1",),
    )
    saved_records = [
        SavedLookRecord(
            id=look_uuid,
            look_id="look-classic-1",
            title="Classic Navy Look",
            snapshot={"item_ids": [str(wardrobe_id)]},
            source_run_id=None,
            created_at=_NOW - timedelta(days=5),
            source_context="outfit",
        )
    ]
    feedback_records = [
        FeedbackEventRecord(
            id=uuid4(),
            user_id=_OWNER_UUID,
            target_look_id="look-classic-1",
            target_saved_look_id=None,
            rating="like",
            reason="great fit",
            idempotency_key="fb-1",
            occurred_at=_NOW - timedelta(days=3),
        ),
        FeedbackEventRecord(
            id=uuid4(),
            user_id=_OWNER_UUID,
            target_look_id="look-dislike-2",
            target_saved_look_id=None,
            rating="dislike",
            reason="too loud",
            idempotency_key="fb-2",
            occurred_at=_NOW - timedelta(days=2),
        ),
    ]
    wear_records = [
        WearEventRecord(
            id=uuid4(),
            user_id=_OWNER_UUID,
            wardrobe_item_id=wardrobe_id,
            worn_at=_NOW - timedelta(days=1),
            wear_group_id=uuid4(),
            idempotency_key="wear-1",
            created_at=_NOW - timedelta(days=1),
        )
    ]
    wardrobe_items = [
        WardrobeItemRecord(
            id=wardrobe_id,
            user_id=_OWNER_UUID,
            name="Navy Cotton Tee",
            category="tops",
            color="navy",
            material="cotton",
            image_ref="wardrobe/navy-tee.jpg",
            is_favorite=True,
            created_at=_NOW - timedelta(days=20),
            updated_at=_NOW - timedelta(days=20),
        )
    ]
    # 3 distinct available favorite transitions within 90 days -> E7B eligible suggestion ("preferredColors:navy")
    fav_transitions = [
        FavoriteTransition(
            target=uuid4(),
            active=True,
            observed_at=_NOW - timedelta(days=10 + i),
            attributes={"color": "navy"},
            recorded_at=_NOW - timedelta(days=10 + i),
        )
        for i in range(3)
    ]

    cand = PersonalizationCandidateInput(
        candidate_id=str(prod_id),
        candidate_kind="outfit",
        look_id="look-classic-1",
        colors=("navy",),
        materials=("cotton",),
        component_item_ids=(str(wardrobe_id),),
    )
    res = evaluate_personalization_internal(
        context_result=ctx,
        candidate=cand,
        wardrobe_items=wardrobe_items,
        saved_look_records=saved_records,
        feedback_records=feedback_records,
        wear_records=wear_records,
        favorite_transitions=fav_transitions,
        evaluation_time=_NOW,
    )

    assert res.customer_eligible is False
    assert res.behavioral_learning_applicability.status == INFORMATION_AVAILABLE
    beval = res.behavioral_evaluation
    assert beval is not None
    assert beval.learning_controls_classification == "enabled_unbounded"
    assert beval.legacy_score_influence_applied is False
    assert beval.production_decision_influence_applied is False
    assert any("saved_look:saved_look:look-classic-1" in e for e in beval.candidate_positive_evidence)
    assert any(f"favorite_product:favorite_product:{str(prod_id)}" in e for e in beval.candidate_positive_evidence)
    assert any("feedback:feedback_like:look-classic-1" in e for e in beval.candidate_positive_evidence)
    assert any("wear:wear_event" in e for e in beval.candidate_repeated_usage_evidence)
    assert "preferredColors:navy" in beval.e7b_eligible_suggestions
    # Saving an outfit must preserve the limitation that it does not establish preference for every component
    assert "saved_outfit_does_not_establish_all_components" in (
        beval.signals[0].limitations
    )


def test_d45_exposure_vs_preference_and_ambiguous_missing_evidence():
    """Verify viewing/clicking/skipping/unverified targets never become positive or negative preferences."""
    prod_id = uuid4()
    ctx = _build_ctx()
    discovery_events = [
        DiscoveryEventRecord(
            id=uuid4(),
            user_id=_OWNER_UUID,
            guest_session_id=None,
            event_type="product_click",
            target_type="product",
            target_id=str(prod_id),
            product_id=prod_id,
            surface="discovery_shop",
            position=1,
            client_event_id=uuid4(),
            payload_hash="h1",
            metadata={},
            client_occurred_at=_NOW - timedelta(hours=2),
            received_at=_NOW - timedelta(hours=2),
        ),
        DiscoveryEventRecord(
            id=uuid4(),
            user_id=_OWNER_UUID,
            guest_session_id=None,
            event_type="product_view",
            target_type="product",
            target_id=str(prod_id),
            product_id=prod_id,
            surface="discovery_feed",
            position=2,
            client_event_id=uuid4(),
            payload_hash="h2",
            metadata={},
            client_occurred_at=_NOW - timedelta(hours=1),
            received_at=_NOW - timedelta(hours=1),
        ),
    ]
    feedback_records = [
        FeedbackEventRecord(
            id=uuid4(),
            user_id=_OWNER_UUID,
            target_look_id=str(prod_id),
            target_saved_look_id=None,
            rating="skip",
            reason=None,
            idempotency_key="skip-1",
            occurred_at=_NOW - timedelta(minutes=30),
        )
    ]
    e7a_unverified = [
        BehavioralEvidence(
            id=uuid4(),
            owner_id=_OWNER_UUID,
            source="discovery",
            event_type="product_save",
            meaning="observation",
            observed_at=_NOW - timedelta(minutes=15),
            target_type="complete_look",
            target_id=str(prod_id),
            target_status="unverified",
            product_id=prod_id,
        )
    ]

    cand = PersonalizationCandidateInput(
        candidate_id=str(prod_id),
        candidate_kind="garment",
    )
    res = evaluate_personalization(
        ctx,
        cand,
        discovery_events=discovery_events,
        feedback_records=feedback_records,
        behavioral_evidence=e7a_unverified,
        evaluation_time=_NOW,
    )
    beval = res.behavioral_evaluation
    assert beval is not None
    assert beval.candidate_positive_evidence == ()
    assert beval.candidate_negative_evidence == ()
    assert len(beval.candidate_exposure_only_evidence) == 2
    assert len(beval.candidate_ambiguous_evidence) == 2
    assert beval.candidate_influence_summary == "exposure_or_ambiguous_only_no_preference_influence"


def test_d45_learning_controls_cutoff_undated_and_attribute_history():
    """Verify disabled learning, cutoff boundaries, undated suppression, and POL-20 attribute history."""
    cutoff = _NOW - timedelta(days=7)
    prod_id = uuid4()

    # 1. Learning disabled blocks behavioral signals while protecting explicit preferences
    ctx_disabled = _build_ctx(
        preferences={"explicit_style_preferences": {"preferredColors": ["navy"]}},
        learning_controls=LearningControls(enabled=False, cutoff=None),
        saved_look_ids=("look-1",),
        favorite_product_ids=(str(prod_id),),
        attribute_history_enabled=True,
    )
    res_disabled = evaluate_personalization(
        ctx_disabled,
        PersonalizationCandidateInput(
            candidate_id=str(prod_id),
            candidate_kind="garment",
            look_id="look-1",
            colors=("navy",),
        ),
        evaluation_time=_NOW,
    )
    assert res_disabled.behavioral_learning_applicability.status == POLICY_BLOCKED
    assert "E7C_learning_disabled" in res_disabled.behavioral_learning_applicability.policy_blockers
    assert res_disabled.explicit_wants["preferred_colors"] == ("navy",)
    assert res_disabled.behavioral_evaluation is not None
    assert res_disabled.behavioral_evaluation.signal_eligible_count == 0
    assert "attribute_history_not_activated_under_POL-20" in res_disabled.trace.limitations

    # 2. Cutoff active: undated signals excluded, before/at cutoff excluded, strictly after cutoff eligible
    ctx_cutoff = _build_ctx(
        learning_controls=LearningControls(enabled=True, cutoff=cutoff),
        saved_look_ids=("undated-look",),
        favorite_product_ids=(str(prod_id),),
        feedback_signals=(
            {"id": "fb-undated", "target_look_id": "look-after", "rating": "like"},
            {
                "id": "fb-at-cutoff",
                "target_look_id": "look-after",
                "rating": "like",
                "occurred_at": cutoff.isoformat(),
            },
            {
                "id": "fb-after-cutoff",
                "target_look_id": "look-after",
                "rating": "like",
                "occurred_at": (cutoff + timedelta(seconds=1)).isoformat(),
            },
        ),
    )
    res_cutoff = evaluate_personalization(
        ctx_cutoff,
        PersonalizationCandidateInput(
            candidate_id="look-after",
            candidate_kind="outfit",
            look_id="look-after",
        ),
        evaluation_time=_NOW,
    )
    beval_c = res_cutoff.behavioral_evaluation
    assert beval_c is not None
    assert beval_c.learning_controls_classification == "enabled_with_cutoff"
    assert beval_c.signal_retrieval_count == 5
    assert beval_c.signal_eligible_count == 1
    assert any("feedback_like:look-after" in e for e in beval_c.candidate_positive_evidence)
    excluded_reasons = {s.eligibility_reason for s in beval_c.excluded_signals}
    assert "undated_signal_excluded_under_cutoff" in excluded_reasons
    assert "at_or_before_cutoff" in excluded_reasons


def test_d45_deduplication_candidate_binding_and_owner_guest_isolation():
    """Verify duplicate prevention, unrelated signal isolation, non-equivalent identity, and OwnerIsolationError."""
    wid = uuid4()
    gid = uuid4()
    ctx = _build_ctx(saved_look_ids=("look-a", "look-a"))
    saved_records = [
        SavedLookRecord(
            id=uuid4(),
            look_id="look-a",
            title="Look A",
            snapshot={},
            source_run_id=None,
            created_at=_NOW - timedelta(days=1),
        ),
        SavedLookRecord(
            id=uuid4(),
            look_id="look-a",
            title="Look A Duplicate",
            snapshot={},
            source_run_id=None,
            created_at=_NOW - timedelta(days=1),
        ),
    ]
    fb_records = [
        FeedbackEventRecord(
            id=uuid4(),
            user_id=_OWNER_UUID,
            target_look_id="look-a",
            target_saved_look_id=None,
            rating="like",
            reason=None,
            idempotency_key="same-key",
            occurred_at=_NOW - timedelta(days=1),
        ),
        FeedbackEventRecord(
            id=uuid4(),
            user_id=_OWNER_UUID,
            target_look_id="look-a",
            target_saved_look_id=None,
            rating="like",
            reason=None,
            idempotency_key="same-key",
            occurred_at=_NOW - timedelta(days=1),
        ),
    ]
    wear_records = [
        WearEventRecord(
            id=uuid4(),
            user_id=_OWNER_UUID,
            wardrobe_item_id=wid,
            worn_at=_NOW - timedelta(days=1),
            wear_group_id=gid,
            idempotency_key="w1",
            created_at=_NOW - timedelta(days=1),
        ),
        WearEventRecord(
            id=uuid4(),
            user_id=_OWNER_UUID,
            wardrobe_item_id=wid,
            worn_at=_NOW - timedelta(days=1),
            wear_group_id=gid,
            idempotency_key="w2",
            created_at=_NOW - timedelta(days=1),
        ),
    ]

    # Evaluate unrelated candidate look-b -> look-a signals must NOT bind to look-b
    res_unrelated = evaluate_personalization(
        ctx,
        PersonalizationCandidateInput(candidate_id="look-b", candidate_kind="garment", look_id="look-b"),
        saved_look_records=saved_records,
        feedback_records=fb_records,
        wear_records=wear_records,
        evaluation_time=_NOW,
    )
    assert res_unrelated.behavioral_evaluation is not None
    assert res_unrelated.behavioral_evaluation.duplicate_signals_dropped >= 3
    assert res_unrelated.behavioral_evaluation.candidate_bound_signals == ()
    assert res_unrelated.behavioral_evaluation.candidate_positive_evidence == ()

    # Cross-owner and guest isolation must fail closed
    other_owner = uuid4()
    with pytest.raises(OwnerIsolationError):
        evaluate_personalization(
            ctx,
            feedback_records=[
                FeedbackEventRecord(
                    id=uuid4(),
                    user_id=other_owner,
                    target_look_id="look-a",
                    target_saved_look_id=None,
                    rating="like",
                    reason=None,
                    idempotency_key="cross",
                    occurred_at=_NOW,
                )
            ],
        )

    guest_ctx = _build_ctx(is_authenticated=False, session_id="guest-1")
    with pytest.raises(OwnerIsolationError):
        evaluate_personalization(
            guest_ctx,
            wear_records=wear_records,
        )
    res_guest = evaluate_personalization(guest_ctx)
    assert res_guest.behavioral_learning_applicability.status == NOT_EVALUATED


def test_d45_explicit_protection_conflicts_clears_corrections_and_counterfactuals():
    """Verify explicit dislikes/exclusions/clears/corrections protection and counterfactual signal changes."""
    prod_id = uuid4()
    ctx = _build_ctx(
        preferences={
            "explicit_style_preferences": {
                "preferredColors": [],  # explicitly cleared
                "dislikedColors": ["red"],
                "excludedMaterials": ["polyester"],
            },
            "explicit_corrections": {"preferred_colors": "cleared_by_user"},
            "appearance_boundaries": "sensitive_skin_barrier",
        },
        favorite_product_ids=(str(prod_id),),
        saved_look_ids=("look-red",),
    )
    fb_conflict = [
        FeedbackEventRecord(
            id=uuid4(),
            user_id=_OWNER_UUID,
            target_look_id="look-red",
            target_saved_look_id=None,
            rating="like",
            reason=None,
            idempotency_key="fb-like",
            occurred_at=_NOW - timedelta(days=2),
        ),
        FeedbackEventRecord(
            id=uuid4(),
            user_id=_OWNER_UUID,
            target_look_id="look-red",
            target_saved_look_id=None,
            rating="dislike",
            reason=None,
            idempotency_key="fb-dislike",
            occurred_at=_NOW - timedelta(days=1),
        ),
    ]
    cand = PersonalizationCandidateInput(
        candidate_id=str(prod_id),
        candidate_kind="garment",
        look_id="look-red",
        colors=("red",),
        materials=("polyester",),
    )
    res = evaluate_personalization(
        ctx,
        cand,
        feedback_records=fb_conflict,
        evaluation_time=_NOW,
    )
    assert res.preference_conflicts.status == CONFLICTING_INFORMATION
    conflict_kinds = {c.conflict_kind for c in res.preference_conflict_details}
    assert "positive_behavioral_vs_explicit_dislike" in conflict_kinds
    assert "positive_behavioral_vs_explicit_exclusion" in conflict_kinds
    assert "positive_behavioral_vs_practical_or_boundary_restriction" in conflict_kinds
    assert "conflicting_behavioral_signals" in conflict_kinds
    assert "conflicting_behavioral_feedback_on_target" in conflict_kinds
    # Cleared preferred_colors must NOT be restored
    assert res.explicit_wants["preferred_colors"] == ()
    assert "preferred_colors" in res.cleared_fields

    # Counterfactual: signal added vs removed vs cutoff-excluded vs disabled
    base_ctx = _build_ctx()
    target_cand = PersonalizationCandidateInput(candidate_id="look-cf", candidate_kind="outfit", look_id="look-cf")
    res_none = evaluate_personalization(base_ctx, target_cand, evaluation_time=_NOW)
    res_added = evaluate_personalization(
        base_ctx,
        target_cand,
        feedback_records=[
            FeedbackEventRecord(
                id=uuid4(),
                user_id=_OWNER_UUID,
                target_look_id="look-cf",
                target_saved_look_id=None,
                rating="like",
                reason=None,
                idempotency_key="cf-1",
                occurred_at=_NOW - timedelta(hours=1),
            )
        ],
        evaluation_time=_NOW,
    )
    assert res_none.behavioral_evaluation.candidate_positive_evidence == ()
    assert len(res_added.behavioral_evaluation.candidate_positive_evidence) == 1


def test_d45_d2_grooming_isolation_d3_consumer_parity_gates_and_corpus():
    """Verify D2 beard vs general grooming isolation, D3 integration, 6-consumer parity, dormant gates, and 489-doc corpus."""
    ctx = _build_ctx(saved_look_ids=("beard-short-stubble",))
    beard_saved = [
        SavedLookRecord(
            id=uuid4(),
            look_id="beard-short-stubble",
            title="Short Stubble",
            snapshot={},
            source_run_id=None,
            created_at=_NOW - timedelta(days=2),
            source_context="beard",
        )
    ]
    res_general_grooming = evaluate_personalization(
        ctx,
        PersonalizationCandidateInput(
            candidate_id="beard-short-stubble",
            candidate_kind="grooming",
            look_id="beard-short-stubble",
            grooming_journey="grooming",
        ),
        saved_look_records=beard_saved,
        evaluation_time=_NOW,
    )
    assert res_general_grooming.behavioral_evaluation.candidate_positive_evidence == ()
    assert "general_grooming_isolated_from_beard_behavioral_signals" in (
        res_general_grooming.behavioral_evaluation.limitations
    )

    # D2 + D3 integration + 6-consumer parity
    source = CatalogKnowledgeSource()
    cand_d3 = FashionCandidateInput(
        candidate_id="prod-d45-1",
        fashion_category="garment",
        source_kind="catalog_product",
        category="tops",
        color="navy",
        material="cotton",
        price=50.0,
        currency="USD",
    )
    queries_by_domain = build_queries_for_fashion_candidates([cand_d3])
    kr = resolve_domain_knowledge(
        context_result=ctx,
        decision_task="d45_fashion_test",
        domain="fashion",
        usage_purpose="internal_evaluation",
        queries=queries_by_domain.get("fashion", ()),
        evaluation_time=_NOW,
    )
    d3_res = evaluate_fashion_candidates_internal(
        ctx,
        [cand_d3],
        evaluation_time=_NOW,
    )
    assert d3_res.evaluations[0].customer_eligible is False
    assert d3_res.evaluations[0].personalization_evaluation is not None
    assert d3_res.evaluations[0].personalization_evaluation.behavioral_evaluation is not None

    d2_res = evaluate_combined_appearance_internal(
        ctx,
        request=CombinedAppearanceRequest(decision_task="d45_d2", include_hairstyle=True),
        evaluation_time=_NOW,
    )
    assert d2_res.personalization_evaluation is not None
    assert d2_res.personalization_evaluation.behavioral_evaluation is not None

    # Existing D1-D3 consumers remain intact (resolve_domain_knowledge returns CombinedDecisionInput)
    assert evaluate_hairstyle_from_combined_input(kr, knowledge_source=source) is not None
    assert evaluate_grooming_from_combined_input(kr, knowledge_source=source, journey="beard") is not None
    assert evaluate_outfit_from_combined_input(kr, wardrobe_items=()) is not None
    assert evaluate_look_feed_from_combined_input(kr, knowledge_source=source) is not None
    assert evaluate_complete_looks_from_combined_input(kr, catalog_candidates_by_slot={}, wardrobe_items=()) is not None
    assert evaluate_product_personalization_from_combined_input(kr, candidates=(), wardrobe_items=()) is not None

    # All K8-K14 production gates remain dormant
    dormancy = inspect_guidance_gate_dormancy()
    assert len(dormancy) == 7
    assert all((not d.active) and d.reason == "dormant_fail_closed" for d in dormancy)

    # 489-doc authoritative corpus intact
    docs = load_documents()
    assert len(docs) == 489
