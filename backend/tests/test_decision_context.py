"""Focused tests for shared typed DecisionContext (Module 4 D1.1)."""

from __future__ import annotations

from dataclasses import FrozenInstanceError
from datetime import datetime, timezone

import pytest

from app.domain.facial_profile import FacialAttributeEvidence
from app.domain.learning_controls import LearningControls
from app.domain.services import analysis_rules, grooming_rules
from app.domain.services.decision_context import (
    DecisionContext,
    HistoryAndLearningSnapshot,
    KnowledgeMetadataSnapshot,
    OwnerScope,
    RequestContext,
)
from app.domain.value_objects import (
    AppearanceProfile,
    HairstylePreferences,
    WeatherContext,
)
from app.infrastructure.external.knowledge import CatalogKnowledgeSource


def test_minimal_valid_context() -> None:
    ctx = DecisionContext()
    assert ctx.owner.is_authenticated is False
    assert ctx.owner.owner_id is None
    assert ctx.appearance.face.face_shape is None
    assert ctx.appearance.completeness is None
    assert ctx.knowledge.published_only_enforced is True
    assert ctx.knowledge.customer_guidance_eligible is False


def test_complete_supported_authenticated_context() -> None:
    now = datetime(2026, 12, 9, 10, 0, tzinfo=timezone.utc)
    weather = WeatherContext(
        temperature_c=22.5,
        apparent_temperature_c=22.0,
        weather_code=1,
        condition_code="partly_cloudy",
        condition_text="Partly cloudy",
        forecast_timestamp=now,
        retrieved_at=now,
    )
    ctx = DecisionContext.from_user_state(
        is_authenticated=True,
        owner_id="user-123",
        session_id="sess-1",
        request_id="req-1",
        display_name="Alex",
        style_profile={
            "version": 4,
            "face_shape": "rectangle",
            "forehead_height_category": "medium",
            "jawline_shape": "angular",
            "chin_shape": "square",
            "cheekbone_prominence": "moderate",
            "hairline_boundary_shape": "straight",
            "hair_type": "wavy",
            "hair_density": "medium",
            "hair_texture": "medium",
            "hair_length_category": "short",
            "hair_length_cm": 6.5,
            "hair_color": "dark_brown",
            "hair_coverage_pattern": "even",
            "hair_growth_direction": "forward",
            "cowlick_present": False,
            "current_hairstyle_id": "textured_quiff",
            "beard_present": True,
            "current_beard_style_id": "classic_stubble",
            "beard_density": "medium",
            "beard_length_category": "stubble",
            "beard_length_cm": 0.4,
            "beard_color": "dark_brown",
            "beard_coverage_pattern": "even",
            "beard_growth_direction": "downward",
            "skin_tone": "w02",
            "skin_undertone": "warm",
            "skin_surface_appearance": "balanced",
            "skin_visible_texture": "mostly_smooth",
            "skin_tone_evenness": "mostly_even",
            "body_type": "average",
            "body_shape": "rectangle",
            "height_cm": 178.0,
            "shoulder_width_cm": 46.0,
            "chest_circumference_cm": 98.0,
            "waist_circumference_cm": 82.0,
            "hip_circumference_cm": 96.0,
            "neck_circumference_cm": 38.0,
            "upper_arm_circumference_cm": 33.0,
            "thigh_circumference_cm": 56.0,
            "inseam_cm": 81.0,
            "arm_length_cm": 62.0,
            "torso_length_cm": 52.0,
            "torso_leg_proportion": "balanced",
            "shoulder_slope": "relatively_level",
            "usual_posture_appearance": "mostly_upright",
            "style_type": "classic",
            "source_run_id": "run-99",
            "attribute_evidence": {
                "face_shape": {
                    "value": "rectangular",
                    "status": "confirmed",
                    "source": "user",
                    "confirmed_by_user": True,
                    "confidence": None,
                }
            },
        },
        preferences={
            "appearance_goals": "Clean tailored look",
            "structured_goals": [
                {
                    "goalId": "g-1",
                    "category": "hair",
                    "targetSubject": "hairLengthCategory",
                    "desiredOutcome": "Keep neat",
                    "priority": "high",
                    "status": "in_progress",
                    "desiredChanges": "Shorter sides",
                    "preserveCharacteristics": "Natural wave",
                    "acceptableTradeoffs": "Weekly trim",
                }
            ],
            "explicit_style_preferences": {
                "preferredAesthetics": ["classic"],
                "dislikedAesthetics": ["grunge"],
                "preferredColors": ["navy"],
                "dislikedColors": ["neon_green"],
                "preferredMaterials": ["cotton"],
                "excludedMaterials": ["polyester"],
                "preferredPatterns": ["solid"],
                "dislikedPatterns": ["paisley"],
                "preferredGarmentCategories": ["tops"],
                "excludedGarmentCategories": ["accessories"],
            },
            "preferred_fits": ["tailored"],
            "preferred_occasions": ["office"],
            "appearance_boundaries": "No sleeveless tops",
            "practical_restrictions": "Machine washable only",
            "maintenance_preference": "low",
            "lifestyle": {
                "dailyRoutine": "office_commute",
                "workEnvironment": ["indoor_office"],
                "regularActivities": ["walking"],
                "comfortRequirements": ["breathable"],
                "dressRequirements": ["smart_casual"],
                "lifestyleNote": "Walks 20 mins daily",
            },
            "min_budget": 1000.0,
            "max_budget": 5000.0,
            "budget_currency": "INR",
            "daily_styling_minutes": 10,
            "weekly_maintenance_minutes": 30,
        },
        facial_profile={"face_proportions": {"classification": "balanced"}},
        saved_look_ids=["textured_quiff"],
        favorite_product_ids=["prod-1"],
        feedback_signals=[{"kind": "outfit_like", "target": "look-1"}],
        wardrobe_item_ids=["w-1", "w-2"],
        clothing_sizes=[{"category": "tops", "sizeSystem": "alpha", "sizeLabel": "M"}],
        request_context=RequestContext(occasion="office", weather=weather, request_budget_cap=3000.0),
        knowledge=KnowledgeMetadataSnapshot(
            catalog_knowledge_version="1.1",
            ffo_version="1.0",
            corpus_digest="abc123",
        ),
    )
    assert ctx.owner.is_authenticated is True
    assert ctx.owner.owner_id == "user-123"
    assert ctx.appearance.face.face_shape == "rectangular"  # alias normalized
    assert ctx.appearance.hair.cowlick_present is False
    assert ctx.appearance.beard.beard_present is True
    assert ctx.appearance.body.body_proportions is not None
    assert "waistToHipCircumference" in ctx.appearance.body.body_proportions
    assert ctx.goals.appearance_goals == "Clean tailored look"
    assert len(ctx.goals.structured_goals or ()) == 1
    assert ctx.preferences.explicit_style_preferences.preferred_colors == ("navy",)
    assert ctx.preferences.preferred_patterns == ("solid",)
    assert ctx.preferences.excluded_garment_categories == ("accessories",)
    assert ctx.lifestyle.owner_context.max_budget == 5000.0
    assert ctx.lifestyle.wardrobe_item_count == 2
    assert ctx.request.occasion == "office"
    assert ctx.request.weather is not None
    assert ctx.history_learning.saved_look_ids == ("textured_quiff",)


def test_guest_context_and_owner_scope_isolation() -> None:
    guest = DecisionContext.guest(session_id="guest-sess", request_id="req-g1")
    assert guest.owner.is_authenticated is False
    assert guest.owner.owner_id is None
    assert guest.owner.session_id == "guest-sess"

    with pytest.raises(ValueError):
        OwnerScope(is_authenticated=False, owner_id="spoofed-owner")

    with pytest.raises(ValueError):
        OwnerScope(is_authenticated=True, owner_id=None)


def test_separate_owner_contexts_do_not_leak() -> None:
    ctx_a = DecisionContext.from_user_state(
        is_authenticated=True,
        owner_id="owner-a",
        style_profile={"face_shape": "oval"},
        saved_look_ids=["look-a"],
    )
    ctx_b = DecisionContext.from_user_state(
        is_authenticated=True,
        owner_id="owner-b",
        style_profile={"face_shape": "square"},
        saved_look_ids=["look-b"],
    )
    assert ctx_a.owner.owner_id == "owner-a"
    assert ctx_b.owner.owner_id == "owner-b"
    assert ctx_a.appearance.face.face_shape == "oval"
    assert ctx_b.appearance.face.face_shape == "square"
    assert ctx_a.history_learning.saved_look_ids == ("look-a",)
    assert ctx_b.history_learning.saved_look_ids == ("look-b",)


def test_missing_appearance_and_unknown_confidence_not_fabricated() -> None:
    ctx = DecisionContext.from_user_state(
        is_authenticated=True,
        owner_id="owner-1",
        style_profile={
            "attribute_evidence": {
                "skin_tone": {
                    "value": "w01",
                    "status": "estimated",
                    "source": "vision",
                    "confidence": None,
                }
            }
        },
    )
    assert ctx.appearance.face.face_shape is None
    assert ctx.appearance.hair.hair_type is None
    assert ctx.appearance.beard.beard_present is None
    assert ctx.appearance.skin.skin_tone is None
    assert ctx.appearance.body.height_cm is None
    assert ctx.appearance.completeness is None
    assert ctx.evidence.attribute_evidence["skin_tone"].confidence is None


def test_explicit_zero_budget_and_minutes_preserved() -> None:
    ctx = DecisionContext.from_user_state(
        is_authenticated=True,
        owner_id="owner-zero",
        preferences={
            "min_budget": 0,
            "max_budget": 0.0,
            "budget_currency": "USD",
            "daily_styling_minutes": 0,
            "weekly_maintenance_minutes": 0,
        },
        wardrobe_item_ids=[],
        request_context=RequestContext(request_budget_cap=0.0, request_budget_currency="USD"),
    )
    assert ctx.lifestyle.owner_context.min_budget == 0
    assert ctx.lifestyle.owner_context.max_budget == 0.0
    assert ctx.lifestyle.owner_context.daily_styling_minutes == 0
    assert ctx.lifestyle.owner_context.weekly_maintenance_minutes == 0
    assert ctx.lifestyle.wardrobe_item_count == 0
    assert ctx.request.request_budget_cap == 0.0


def test_explicitly_cleared_vs_unset_preferences() -> None:
    ctx = DecisionContext.from_user_state(
        is_authenticated=True,
        owner_id="owner-clear",
        preferences={
            "explicit_style_preferences": {
                "preferredColors": [],
                "preferredPatterns": [],
                # preferredAesthetics omitted -> None
            },
            "preferred_occasions": [],
        },
    )
    esp = ctx.preferences.explicit_style_preferences
    assert esp.preferred_colors == ()
    assert esp.preferred_aesthetics is None
    assert ctx.preferences.preferred_patterns == ()
    assert ctx.preferences.disliked_patterns is None
    assert ctx.preferences.preferred_occasions == ()


def test_confirmed_inferred_and_explicit_corrections_preserved() -> None:
    ctx = DecisionContext.from_user_state(
        is_authenticated=True,
        owner_id="owner-ev",
        style_profile={
            "face_shape": "oval",
            "attribute_evidence": {
                "face_shape": {
                    "value": "oval",
                    "status": "confirmed",
                    "source": "manual_correction",
                    "confirmed_by_user": True,
                    "confidence": None,
                },
                "hair_type": {
                    "value": "wavy",
                    "status": "inferred",
                    "source": "ollama-vision-v1",
                    "confirmed_by_user": False,
                    "confidence": 0.72,
                },
            },
        },
    )
    assert ctx.evidence.attribute_evidence["face_shape"].status == "confirmed"
    assert ctx.evidence.attribute_evidence["face_shape"].confirmed_by_user is True
    assert ctx.evidence.attribute_evidence["hair_type"].status == "inferred"
    assert ctx.evidence.attribute_evidence["hair_type"].confirmed_by_user is False
    assert ctx.evidence.explicit_corrections["face_shape"] == "oval"
    assert "hair_type" not in ctx.evidence.explicit_corrections


def test_positive_and_negative_preference_separation() -> None:
    ctx = DecisionContext.from_user_state(
        is_authenticated=True,
        owner_id="owner-pref",
        preferences={
            "explicit_style_preferences": {
                "preferredColors": ["navy"],
                "dislikedColors": ["orange"],
                "preferredMaterials": ["linen"],
                "excludedMaterials": ["nylon"],
            }
        },
    )
    esp = ctx.preferences.explicit_style_preferences
    assert esp.preferred_colors == ("navy",)
    assert esp.disliked_colors == ("orange",)
    assert esp.preferred_materials == ("linen",)
    assert esp.excluded_materials == ("nylon",)


def test_temporary_and_persistent_context_separation() -> None:
    ctx = DecisionContext.from_user_state(
        is_authenticated=True,
        owner_id="owner-temp",
        preferences={
            "max_budget": 4000.0,
            "budget_currency": "INR",
            "preferred_occasions": ["casual"],
        },
        request_context=RequestContext(
            occasion="date",
            request_budget_cap=2500.0,
            request_budget_currency="INR",
        ),
    )
    assert ctx.lifestyle.owner_context.max_budget == 4000.0
    assert ctx.preferences.preferred_occasions == ("casual",)
    assert ctx.request.occasion == "date"
    assert ctx.request.request_budget_cap == 2500.0


def test_learning_controls_and_disabled_history_inaccessible() -> None:
    cutoff = datetime(2026, 12, 1, 0, 0, tzinfo=timezone.utc)
    ctx = DecisionContext.from_user_state(
        is_authenticated=True,
        owner_id="owner-hist",
        preferences={
            "behavioral_learning": {
                "enabled": False,
                "cutoff_at": cutoff.isoformat(),
            }
        },
        attribute_history_enabled=False,
        attribute_history_records=[{"attribute": "face_shape", "old": "round"}],
    )
    assert ctx.history_learning.learning_controls.enabled is False
    assert ctx.history_learning.learning_controls.cutoff == cutoff
    assert ctx.history_learning.attribute_history_enabled is False
    assert ctx.history_learning.attribute_history_records is None

    direct_hist = HistoryAndLearningSnapshot(
        attribute_history_enabled=False,
        attribute_history_records=("should_be_dropped",),
    )
    assert direct_hist.attribute_history_records is None


def test_knowledge_metadata_and_no_draft_promotion() -> None:
    km = KnowledgeMetadataSnapshot(
        catalog_knowledge_version="1.1",
        ffo_version="1.0",
        corpus_digest="digest-1",
    )
    assert km.catalog_knowledge_version == "1.1"
    assert km.ffo_version == "1.0"
    assert km.published_only_enforced is True
    assert km.customer_guidance_eligible is False

    with pytest.raises(ValueError):
        KnowledgeMetadataSnapshot(customer_guidance_eligible=True, receipt_verified=False)

    with pytest.raises(ValueError):
        KnowledgeMetadataSnapshot(published_only_enforced=False, receipt_verified=False)


def test_input_mutation_and_nested_mutation_prevented_and_deterministic() -> None:
    raw_style = {
        "face_shape": "oval",
        "clothing_sizes": [{"category": "tops", "sizeSystem": "alpha", "sizeLabel": "L"}],
        "attribute_evidence": {
            "face_shape": {"value": {"label": "oval"}, "status": "confirmed", "confirmed_by_user": True}
        },
    }
    raw_prefs = {
        "structured_goals": [{"category": "hair", "desiredOutcome": "Neat"}],
        "explicit_style_preferences": {"preferredColors": ["navy"]},
    }
    raw_facial = {"face_proportions": {"classification": "balanced"}}
    raw_feedback = [{"kind": "like", "id": "1"}]

    ev = FacialAttributeEvidence(
        value={"shape": "oval"},
        status="confirmed",
        raw_measurements={"ratio": 1.4},
    )
    legacy_app = AppearanceProfile(faceShape="oval", face_shape_evidence=ev)

    ctx1 = DecisionContext.from_user_state(
        is_authenticated=True,
        owner_id="owner-mut",
        style_profile=raw_style,
        preferences=raw_prefs,
        facial_profile=raw_facial,
        feedback_signals=raw_feedback,
        legacy_appearance=legacy_app,
    )
    ctx2 = DecisionContext.from_user_state(
        is_authenticated=True,
        owner_id="owner-mut",
        style_profile=raw_style,
        preferences=raw_prefs,
        facial_profile=raw_facial,
        feedback_signals=raw_feedback,
        legacy_appearance=legacy_app,
    )
    assert ctx1 == ctx2

    # Mutate all original inputs after construction
    raw_style["face_shape"] = "square"
    raw_style["clothing_sizes"][0]["sizeLabel"] = "XS"
    raw_style["attribute_evidence"]["face_shape"]["value"]["label"] = "square"
    raw_prefs["structured_goals"][0]["desiredOutcome"] = "Changed"
    raw_prefs["explicit_style_preferences"]["preferredColors"].append("red")
    raw_facial["face_proportions"]["classification"] = "long"
    raw_feedback[0]["id"] = "999"
    ev.raw_measurements["ratio"] = 9.9

    # Context remains untouched
    assert ctx1.appearance.face.face_shape == "oval"
    assert ctx1.lifestyle.clothing_sizes[0]["sizeLabel"] == "L"
    assert ctx1.evidence.attribute_evidence["face_shape"].value["label"] == "oval"
    assert ctx1.goals.structured_goals[0].desired_outcome == "Neat"
    assert ctx1.preferences.explicit_style_preferences.preferred_colors == ("navy",)
    assert ctx1.appearance.face.facial_profile_subjects["face_proportions"]["classification"] == "balanced"
    assert ctx1.history_learning.feedback_signals[0]["id"] == "1"
    assert ctx1.evidence.face_shape_evidence.raw_measurements["ratio"] == 1.4

    # Nested mutation on context itself is blocked
    with pytest.raises(FrozenInstanceError):
        ctx1.owner = OwnerScope.guest()  # type: ignore[misc]
    with pytest.raises(TypeError):
        ctx1.appearance.face.facial_profile_subjects["face_proportions"]["classification"] = "x"  # type: ignore[index]
    with pytest.raises(TypeError):
        ctx1.evidence.attribute_evidence["face_shape"] = None  # type: ignore[index]
    with pytest.raises(TypeError):
        ctx1.lifestyle.clothing_sizes[0]["sizeLabel"] = "S"  # type: ignore[index]


def test_legacy_hairstyle_and_grooming_context_compatibility() -> None:
    knowledge = CatalogKnowledgeSource()
    appearance = AppearanceProfile(faceShape="oval", skinTone="w02", bodyType="average", styleType="classic")
    prefs = HairstylePreferences(preferredLookIds=frozenset({"textured_quiff"}))

    legacy_hair_ctx = analysis_rules.build_context(
        appearance, prefs, knowledge_version=knowledge.knowledge_version
    )
    shared = DecisionContext.from_legacy_context(legacy_hair_ctx)
    roundtrip_hair = shared.to_hairstyle_context()
    assert roundtrip_hair == legacy_hair_ctx

    direct_result = analysis_rules.recommend_hairstyle(knowledge, appearance, prefs)
    adapted_ranked = analysis_rules.rank_candidates(
        analysis_rules.score_candidates(
            analysis_rules.filter_candidates(
                analysis_rules.generate_candidates(knowledge, roundtrip_hair),
                roundtrip_hair,
            ),
            roundtrip_hair,
        )
    )
    assert adapted_ranked[0].id == direct_result.top.id
    assert adapted_ranked[0].score == direct_result.top.matchScore

    legacy_groom_ctx = grooming_rules.build_grooming_context(
        appearance, prefs, knowledge_version=knowledge.knowledge_version
    )
    shared_groom = DecisionContext.from_legacy_context(legacy_groom_ctx)
    roundtrip_groom = shared_groom.to_grooming_context()
    assert roundtrip_groom == legacy_groom_ctx
