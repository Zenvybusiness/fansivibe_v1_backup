"""Focused unit and compatibility tests for ContextBuilder (Module 4 D1.2)."""

from __future__ import annotations

from dataclasses import FrozenInstanceError
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

import pytest

from app.domain.facial_profile import FacialAttributeEvidence
from app.domain.hair_beard_observations import HairBeardObservations
from app.domain.learning_controls import LearningControls
from app.domain.services import analysis_rules, grooming_rules
from app.domain.services.context_builder import (
    ContextBuilder,
    OwnerIsolationError,
)
from app.domain.services.decision_context import (
    DecisionContext,
    KnowledgeMetadataSnapshot,
    OwnerScope,
    RequestContext,
)
from app.domain.skin_body_observations import SkinBodyObservations
from app.domain.value_objects import (
    AppearanceProfile,
    HairstylePreferences,
    WeatherContext,
)
from app.infrastructure.external.knowledge import CatalogKnowledgeSource


# ---------------------------------------------------------------------------
# Precedence & Uncertainty (Cases 1–10)
# ---------------------------------------------------------------------------


def test_confirmed_value_preserved_over_contradictory_inference() -> None:
    res = ContextBuilder.build(
        owner=OwnerScope.authenticated("u-1"),
        style_profile={
            "face_shape": "oval",
            "_provenance_face_shape": {
                "value": "oval",
                "source": "user",
                "confirmed_by_user": True,
                "status": "confirmed",
            },
        },
        observations={
            "face_shape": {
                "value": "square",
                "status": "estimated",
                "source": "ollama-vision-v1",
                "confidence": 0.91,
            }
        },
    )
    assert res.context.appearance.face.face_shape == "oval"
    t = res.trace.fields["face_shape"]
    assert t.has_conflict is True
    assert t.alternate_value == "square"
    assert t.alternate_source == "ollama-vision-v1"
    assert res.context.evidence.attribute_evidence["face_shape"].has_conflict is True


def test_explicit_correction_vs_confirmation_and_stale_inference() -> None:
    now = datetime(2026, 12, 9, 12, 0, tzinfo=timezone.utc)
    stale_ts = (now - timedelta(days=45)).isoformat()

    res = ContextBuilder.build(
        owner=OwnerScope.authenticated("u-2"),
        style_profile={
            "face_shape": "round",
            "hair_type": "wavy",
            "attribute_evidence": {
                "face_shape": {
                    "value": "round",
                    "source": "user",
                    "entry_method": "explicit_correction",
                    "confirmed_by_user": False,
                    "status": "unknown",
                },
                "hair_type": {
                    "value": "wavy",
                    "source": "ollama-vision-v1",
                    "confirmed_by_user": True,
                    "status": "confirmed",
                },
            },
        },
        observations={
            "face_shape": {
                "value": "diamond",
                "status": "outdated",
                "source": "ollama-vision-v1",
                "analysis_timestamp": stale_ts,
            }
        },
        evaluation_time=now,
        appearance_max_age_days=30,
    )
    assert res.context.appearance.face.face_shape == "round"
    assert res.context.evidence.explicit_corrections["face_shape"] == "round"
    # Pure confirmation must NOT be misclassified as an explicit correction
    assert "hair_type" not in res.context.evidence.explicit_corrections


def test_missing_manual_does_not_auto_confirm_inference() -> None:
    now = datetime(2026, 12, 9, 12, 0, tzinfo=timezone.utc)
    hb = HairBeardObservations.parse(
        {"hair_type": {"value": "curly", "visibility": "clear"}},
        source="ollama-vision-v1",
        model_version="v1",
        analysis_timestamp=now,
    )
    res = ContextBuilder.build(
        owner=OwnerScope.authenticated("u-3"),
        hair_beard_observations=hb,
    )
    assert res.context.appearance.hair.hair_type == "curly"
    ev = res.context.evidence.attribute_evidence["hair_type"]
    assert ev.status == "estimated"
    assert ev.confirmed_by_user is False
    assert ev.confidence is None  # never fabricated


def test_source_specific_precedence_and_beard_atomic_clear() -> None:
    res = ContextBuilder.build(
        owner=OwnerScope.authenticated("u-4"),
        style_profile={
            "beard_present": False,
            "beard_density": "dense",  # stale detail must be cleared when beard_present=False
            "beard_color": "black",
        },
        facial_profile={
            "subjects": {
                "face_shape": {
                    "value": "heart",
                    "status": "estimated",
                    "source": "facial-interpretation-v1",
                    "confidence": 0.8,
                }
            }
        },
    )
    assert res.context.appearance.face.face_shape == "heart"
    assert res.context.appearance.beard.beard_present is False
    assert res.context.appearance.beard.beard_density is None
    assert res.context.appearance.beard.beard_color is None
    assert res.trace.fields["beard_density"].is_explicitly_cleared is True


def test_unknown_vs_missing_and_staleness_rules() -> None:
    now = datetime(2026, 12, 9, 12, 0, tzinfo=timezone.utc)
    old = (now - timedelta(days=60)).isoformat()
    res = ContextBuilder.build(
        owner=OwnerScope.authenticated("u-5"),
        style_profile={
            "skin_tone": "w02",
            "attribute_evidence": {
                "skin_tone": {
                    "value": "w02",
                    "status": "estimated",
                    "source": "vision",
                    "observed_at": old,
                    "confidence": None,
                }
            },
        },
        observations={
            "body_type": {
                "value": None,
                "status": "insufficient_evidence",
                "source": "vision",
            }
        },
        evaluation_time=now,
        appearance_max_age_days=30,
    )
    assert res.context.appearance.skin.skin_tone == "w02"
    assert res.context.evidence.attribute_evidence["skin_tone"].is_stale is True
    assert res.context.evidence.attribute_evidence["skin_tone"].confidence is None
    assert res.context.appearance.body.body_type is None
    assert res.trace.fields["body_type"].status == "insufficient_evidence"
    assert res.trace.fields["hair_type"].is_unknown is True


# ---------------------------------------------------------------------------
# Goals, Preferences & Request Context (Cases 11–18)
# ---------------------------------------------------------------------------


def test_explicit_clear_vs_unset_and_positive_negative_separation() -> None:
    res = ContextBuilder.build(
        owner=OwnerScope.authenticated("u-6"),
        preferences={
            "appearance_goals": "Sharp office look",
            "structured_goals": [
                {
                    "goalId": "g-1",
                    "category": "hair",
                    "desiredOutcome": "Neat sides",
                    "acceptableTradeoffs": "More frequent trims",
                }
            ],
            "explicit_style_preferences": {
                "preferredColors": [],  # explicitly cleared
                "dislikedColors": ["orange"],
                "preferredPatterns": [],  # explicitly cleared
                # preferredAesthetics omitted -> None
            },
            "preferred_occasions": [],
        },
    )
    esp = res.context.preferences.explicit_style_preferences
    assert esp.preferred_colors == ()
    assert esp.preferred_aesthetics is None
    assert esp.disliked_colors == ("orange",)
    assert res.context.preferences.preferred_patterns == ()
    assert res.context.preferences.disliked_patterns is None
    assert res.context.preferences.preferred_occasions == ()
    assert "POL-15" in res.trace.unresolved_policies
    assert "POL-19" in res.trace.unresolved_policies
    assert res.trace.fields["preferred_patterns"].is_explicitly_cleared is True


def test_zero_budget_false_attributes_and_persistent_vs_temporary() -> None:
    now = datetime(2026, 12, 9, 12, 0, tzinfo=timezone.utc)
    stale_weather = WeatherContext(
        temperature_c=20.0,
        apparent_temperature_c=20.0,
        weather_code=0,
        condition_code="clear",
        condition_text="Clear",
        forecast_timestamp=now - timedelta(hours=5),
        retrieved_at=now - timedelta(hours=5),
    )
    res = ContextBuilder.build(
        owner=OwnerScope.authenticated("u-7"),
        style_profile={"cowlick_present": False, "beard_present": False},
        preferences={
            "min_budget": 0,
            "max_budget": 0.0,
            "budget_currency": "INR",
            "daily_styling_minutes": 0,
            "preferred_occasions": ["casual"],
        },
        request_context=RequestContext(
            occasion="date",
            request_budget_cap=0.0,
            request_budget_currency="USD",
            weather=stale_weather,
        ),
        evaluation_time=now,
        weather_max_age_seconds=3600,
    )
    assert res.context.appearance.hair.cowlick_present is False
    assert res.context.appearance.beard.beard_present is False
    assert res.context.lifestyle.owner_context.min_budget == 0
    assert res.context.lifestyle.owner_context.max_budget == 0.0
    assert res.context.lifestyle.owner_context.budget_currency == "INR"
    assert res.context.request.request_budget_cap == 0.0
    assert res.context.request.request_budget_currency == "USD"
    assert res.context.request.occasion == "date"
    assert res.context.preferences.preferred_occasions == ("casual",)
    assert res.context.request.weather is not None
    assert res.context.request.weather_freshness_timestamp == stale_weather.retrieved_at
    assert res.trace.fields["request.weather"].is_stale is True


# ---------------------------------------------------------------------------
# Behavioral Learning & E7C Cutoff (Cases 19–25)
# ---------------------------------------------------------------------------


def test_learning_disabled_preserves_saved_looks_and_excludes_signals() -> None:
    now = datetime(2026, 12, 9, 12, 0, tzinfo=timezone.utc)
    res = ContextBuilder.build(
        owner=OwnerScope.authenticated("u-8"),
        preferences={
            "behavioral_learning": {"enabled": False},
            "explicit_style_preferences": {"preferredColors": ["navy"]},
        },
        saved_look_ids=["look-1"],
        favorite_product_ids=["prod-1"],
        feedback_signals=[{"kind": "like", "timestamp": now.isoformat()}],
    )
    assert res.context.history_learning.learning_controls.enabled is False
    assert res.context.history_learning.saved_look_ids == ("look-1",)
    assert res.context.history_learning.favorite_product_ids == ("prod-1",)
    assert res.context.history_learning.feedback_signals == ()
    assert len(res.trace.excluded_feedback_signals) == 1
    assert res.trace.signal_outcomes[0].reason == "learning_disabled"
    assert res.context.preferences.explicit_style_preferences.preferred_colors == ("navy",)


def test_learning_cutoff_boundary_and_missing_timestamp() -> None:
    cutoff = datetime(2026, 12, 5, 0, 0, tzinfo=timezone.utc)
    before = (cutoff - timedelta(seconds=1)).isoformat()
    exact = cutoff.isoformat()
    after = (cutoff + timedelta(seconds=1)).isoformat()

    res = ContextBuilder.build(
        owner=OwnerScope.authenticated("u-9"),
        learning_controls=LearningControls(enabled=True, cutoff=cutoff),
        feedback_signals=[
            {"id": "before", "observed_at": before},
            {"id": "exact", "observed_at": exact},
            {"id": "undated"},
            {"id": "after", "observed_at": after},
        ],
    )
    assert [s["id"] for s in res.context.history_learning.feedback_signals or ()] == ["after"]
    assert len(res.trace.excluded_feedback_signals) == 3
    reasons = {o.signal.get("id"): o.reason for o in res.trace.signal_outcomes}
    assert reasons["before"] == "at_or_before_cutoff"
    assert reasons["exact"] == "at_or_before_cutoff"
    assert reasons["undated"] == "missing_or_naive_timestamp_with_cutoff"
    assert reasons["after"] == "eligible_under_learning_controls"


# ---------------------------------------------------------------------------
# Ownership, Immutability, Determinism & Knowledge Safety (Cases 26–36)
# ---------------------------------------------------------------------------


def test_guest_and_authenticated_owner_isolation() -> None:
    guest_res = ContextBuilder.build(
        owner=OwnerScope.guest(session_id="s-1", request_id="r-1"),
        request_context=RequestContext(occasion="casual"),
    )
    assert guest_res.context.owner.is_authenticated is False
    assert guest_res.context.owner.owner_id is None
    assert guest_res.context.request.occasion == "casual"

    with pytest.raises(OwnerIsolationError):
        ContextBuilder.build(
            owner=OwnerScope.guest(),
            saved_look_ids=["look-secret"],
        )

    with pytest.raises(OwnerIsolationError):
        ContextBuilder.build(
            owner=OwnerScope.guest(),
            style_profile={"version": 1, "face_shape": "oval"},
        )

    with pytest.raises(OwnerIsolationError):
        ContextBuilder.build(
            owner=OwnerScope.authenticated("owner-a"),
            style_profile={"owner_id": "owner-b", "face_shape": "oval"},
        )


def test_immutability_determinism_no_io_and_metadata_safety() -> None:
    now = datetime(2026, 12, 9, 12, 0, tzinfo=timezone.utc)
    raw_sp = {"face_shape": "oval", "waist_circumference_cm": 80.0, "hip_circumference_cm": 96.0}
    raw_prefs = {"explicit_style_preferences": {"preferredColors": ["navy"]}}

    with patch("pathlib.Path.read_text", side_effect=AssertionError("No file I/O expected")):
        r1 = ContextBuilder.build(
            owner=OwnerScope.authenticated("owner-det"),
            style_profile=raw_sp,
            preferences=raw_prefs,
            evaluation_time=now,
            knowledge=KnowledgeMetadataSnapshot(
                receipt_verified=True,
                customer_guidance_eligible=True,
                published_only_enforced=False,
            ),
        )
        r2 = ContextBuilder.build(
            owner=OwnerScope.authenticated("owner-det"),
            style_profile=raw_sp,
            preferences=raw_prefs,
            evaluation_time=now,
            knowledge=KnowledgeMetadataSnapshot(
                receipt_verified=True,
                customer_guidance_eligible=True,
                published_only_enforced=False,
            ),
        )
    assert r1 == r2
    assert "knowledge_metadata_is_descriptive_only_and_does_not_authorize_production_gates" in r1.trace.limitations

    raw_sp["face_shape"] = "square"
    assert r1.context.appearance.face.face_shape == "oval"
    with pytest.raises(FrozenInstanceError):
        r1.trace.fields = {}  # type: ignore[misc]
    with pytest.raises(TypeError):
        r1.trace.fields["face_shape"] = None  # type: ignore[index]


# ---------------------------------------------------------------------------
# Compatibility (Cases 37–40)
# ---------------------------------------------------------------------------


def test_legacy_hairstyle_and_grooming_roundtrip_unchanged() -> None:
    knowledge = CatalogKnowledgeSource()
    appearance = AppearanceProfile(
        faceShape="oval", skinTone="w02", bodyType="average", styleType="classic"
    )
    prefs = HairstylePreferences(preferredLookIds=frozenset({"textured_quiff"}))

    res = ContextBuilder.build(
        owner=OwnerScope.guest(),
        legacy_appearance=appearance,
        preferred_look_ids=prefs.preferredLookIds,
        knowledge=KnowledgeMetadataSnapshot(catalog_knowledge_version=knowledge.knowledge_version),
    )
    direct_hair = analysis_rules.recommend_hairstyle(knowledge, appearance, prefs)
    adapted_hair_ctx = res.context.to_hairstyle_context()
    adapted_ranked = analysis_rules.rank_candidates(
        analysis_rules.score_candidates(
            analysis_rules.filter_candidates(
                analysis_rules.generate_candidates(knowledge, adapted_hair_ctx),
                adapted_hair_ctx,
            ),
            adapted_hair_ctx,
        )
    )
    assert adapted_ranked[0].id == direct_hair.top.id
    assert adapted_ranked[0].score == direct_hair.top.matchScore

    direct_groom = grooming_rules.recommend_grooming(knowledge, appearance, prefs)
    adapted_groom_ctx = res.context.to_grooming_context()
    assert adapted_groom_ctx == grooming_rules.build_grooming_context(
        appearance, prefs, knowledge_version=knowledge.knowledge_version
    )
    assert direct_groom.top is not None

# ---------------------------------------------------------------------------
# I01.2 - Authoritative face-shape precedence
# ---------------------------------------------------------------------------


def test_conflicting_confirmed_face_shape_representations_use_scalar() -> None:
    res = ContextBuilder.build(
        owner=OwnerScope.authenticated("u-face-conflict"),
        style_profile={
            "face_shape": "oval",
            "_provenance_face_shape": {
                "value": "oval",
                "source": "user",
                "confirmed_by_user": True,
                "status": "confirmed",
            },
        },
        facial_profile={
            "subjects": {
                "face_shape": {
                    "value": "square",
                    "status": "confirmed",
                    "source": "facial-interpretation-v1",
                    "confirmed_by_user": True,
                }
            }
        },
    )
    assert res.context.appearance.face.face_shape == "oval"
    trace = res.trace.fields["face_shape"]
    assert trace.has_conflict is True
    assert trace.alternate_value == "square"
    assert trace.selection_reason == (
        "scalar_user_protected_over_facial_profile_and_observation"
    )


def test_confirmed_facial_subject_precedes_unconfirmed_observation() -> None:
    res = ContextBuilder.build(
        owner=OwnerScope.authenticated("u-face-facial"),
        facial_profile={
            "subjects": {
                "face_shape": {
                    "value": "square",
                    "status": "confirmed",
                    "source": "facial-interpretation-v1",
                    "confirmed_by_user": True,
                }
            }
        },
        observations={
            "face_shape": {
                "value": "heart",
                "status": "estimated",
                "source": "ollama-vision-v1",
                "confidence": 0.8,
            }
        },
    )
    assert res.context.appearance.face.face_shape == "square"
    trace = res.trace.fields["face_shape"]
    assert trace.has_conflict is True
    assert trace.alternate_value == "heart"


def test_missing_face_shape_returns_none_without_a_default() -> None:
    res = ContextBuilder.build(owner=OwnerScope.authenticated("u-face-missing"))
    assert res.context.appearance.face.face_shape is None
    trace = res.trace.fields["face_shape"]
    assert trace.is_unknown is True
    assert trace.selection_reason == "missing"

# ---------------------------------------------------------------------------
# I02.3 - Missing timestamps are never proof of freshness
# ---------------------------------------------------------------------------


def test_missing_timestamp_under_age_policy_is_unknown_not_fresh() -> None:
    now = datetime(2026, 12, 9, 12, 0, tzinfo=timezone.utc)
    res = ContextBuilder.build(
        owner=OwnerScope.authenticated("u-freshness-missing"),
        style_profile={
            "face_shape": "oval",
            "_provenance_face_shape": {
                "value": "oval",
                "source": "ollama-vision-v1",
                "status": "estimated",
            },
        },
        evaluation_time=now,
        appearance_max_age_days=30,
    )
    trace = res.trace.fields["face_shape"]
    assert trace.is_stale is False
    assert trace.freshness_known is False


def test_old_timestamp_under_age_policy_is_stale_and_known() -> None:
    now = datetime(2026, 12, 9, 12, 0, tzinfo=timezone.utc)
    res = ContextBuilder.build(
        owner=OwnerScope.authenticated("u-freshness-old"),
        style_profile={
            "face_shape": "oval",
            "_provenance_face_shape": {
                "value": "oval",
                "source": "ollama-vision-v1",
                "status": "estimated",
                "observed_at": (now - timedelta(days=45)).isoformat(),
            },
        },
        evaluation_time=now,
        appearance_max_age_days=30,
    )
    trace = res.trace.fields["face_shape"]
    assert trace.is_stale is True
    assert trace.freshness_known is True
