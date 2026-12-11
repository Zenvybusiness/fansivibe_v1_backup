"""D10.5 & D10.6: PostgreSQL-backed User Model persistence, D1-D8 propagation, and owner isolation."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4

import pytest
from sqlalchemy import select

from app.api.errors import ApiError
from app.application.decision_composition import build_shared_decision_session
from app.application.explanation_intelligence import explain_outfits_internal, explain_products_internal
from app.application.learning_controls import update_learning_controls
from app.application.personalization_evaluation import evaluate_personalization_internal
from app.application.recommendation_intelligence import (
    evaluate_product_recommendations_internal,
    recommend_outfits_internal,
)
from app.application.users import UpdatePreferences
from app.data.ffo import corpus
from app.domain.learning_controls import KEY as LEARNING_KEY, LearningControls
from app.domain.ports.repositories import (
    FeedbackEventRecord,
    SavedLookRecord,
    WardrobeItemRecord,
    WearEventRecord,
)
from app.domain.preference_suggestions import DISMISSALS_KEY, REMOVALS_KEY
from app.domain.services.context_builder import ContextBuilder, OwnerIsolationError
from app.domain.services.appearance_evaluation import SUPPORTED_COMPATIBLE
from app.domain.services.decision_context import (
    OwnerScope,
    RequestContext,
)
from app.domain.services.personalization_evaluation import PersonalizationCandidateInput
from app.domain.style_preferences import STORAGE_KEY
from app.infrastructure.db.behavioral_evidence import BehavioralEvidenceReader
from app.infrastructure.db.models import (
    DiscoveryEvent,
    FeedbackEvents,
    Product,
    SavedLooks,
    UserState,
    Users,
)
from app.infrastructure.db.repositories import (
    FeedbackRepositorySQL,
    SavedLookRepositorySQL,
    UserStateRepositorySQL,
    WardrobeItemRepositorySQL,
    WearEventRepositorySQL,
)
from tests.test_explanation_intelligence import _catalog, _id
from tests.test_recommendation_intelligence import product

pytestmark = pytest.mark.usefixtures("db")

NOW = datetime(2026, 12, 10, 12, 0, tzinfo=timezone.utc)


def _create_user(
    session,
    *,
    display_name: str,
    style_profile: dict | None = None,
    preferences: dict | None = None,
) -> tuple[UUID, int]:
    user = Users(
        auth_provider="dev",
        auth_subject=f"d10-{uuid4()}",
        display_name=display_name,
    )
    session.add(user)
    session.flush()
    state = UserState(
        user_id=user.id,
        style_profile=style_profile or {},
        preferences=preferences or {},
    )
    session.add(state)
    session.commit()
    return user.id, state.version


def _build_session_from_profile(
    profile,
    *,
    wardrobe_items: tuple[WardrobeItemRecord, ...] = (),
    saved_look_ids: tuple[str, ...] | None = None,
    favorite_product_ids: tuple[str, ...] | None = None,
    feedback_signals: tuple[dict, ...] | None = None,
    evaluation_time: datetime = NOW,
):
    prefs = profile.preferences or {}
    lc = LearningControls.from_preferences(prefs)
    return build_shared_decision_session(
        owner=OwnerScope.authenticated(str(profile.user_id)),
        display_name=profile.display_name,
        style_profile=profile.style_profile,
        preferences=prefs,
        wardrobe_item_ids=tuple(str(item.id) for item in wardrobe_items) if wardrobe_items else None,
        wardrobe_item_count=len(wardrobe_items) if wardrobe_items else None,
        saved_look_ids=saved_look_ids,
        favorite_product_ids=favorite_product_ids,
        feedback_signals=feedback_signals,
        learning_controls=lc,
        evaluation_time=evaluation_time,
    )


def test_d10_5_user_model_persistence_reload_and_d1_resolution(db) -> None:
    style_profile = {
        "face_shape": "oval",
        "skin_tone": "w02",
        "skin_undertone": "warm",
        "body_type": "average",
        "style_type": "classic",
        "current_hairstyle_id": "textured_crop",
        "hair_type": "wavy",
        "hair_density": "medium",
        "hair_length": "short",
        "current_beard_style_id": "short_boxed_beard",
        "beard_length": "short",
        "height_cm": 178,
        "weight_kg": 74,
        "chest_cm": 98,
        "waist_cm": 81,
        "inseam_cm": 81,
        "facial_profile": {"face_shape": "oval", "jawline": "defined"},
    }
    preferences = {
        "preferred_occasions": ["office", "smart_casual"],
        "appearance_goals": "clean tailored silhouette",
        "structured_goals": [
            {
                "id": "goal-1",
                "domain": "fashion",
                "target": "tailored_fit",
                "status": "active",
            }
        ],
        "dislikes": "neon colors",
        "maintenance_preference": "low",
        "max_budget": 120.0,
        "min_budget": 25.0,
        "budget_currency": "USD",
        "daily_styling_minutes": 10,
        "weekly_maintenance_minutes": 30,
        "appearance_boundaries": "no_facial_hair_removal",
        "practical_restrictions": "wool_allergy",
        "lifestyle": {"work_environment": "office", "commute": "walking"},
        "clothing_sizes": {"tops": "M", "bottoms": "32"},
        "preferred_fits_by_category": {"tops": "tailored"},
        STORAGE_KEY: {
            "preferredColors": ["navy", "charcoal"],
            "dislikedColors": ["neon_green"],
            "preferredMaterials": ["cotton", "linen"],
            "excludedMaterials": ["leather"],
            "preferredAesthetics": ["classic"],
            "dislikedAesthetics": ["punk"],
        },
        LEARNING_KEY: {"enabled": True, "cutoff": None},
    }

    with db() as session:
        user_id, _ = _create_user(
            session,
            display_name="Persisted User",
            style_profile=style_profile,
            preferences=preferences,
        )

    with db() as fresh:
        reloaded = UserStateRepositorySQL(fresh).get_profile(user_id=user_id)
        assert reloaded is not None
        assert reloaded.user_id == user_id
        assert reloaded.display_name == "Persisted User"
        for key, val in style_profile.items():
            assert reloaded.style_profile[key] == val
        for key, val in preferences.items():
            assert reloaded.preferences[key] == val

        built = ContextBuilder.build(
            owner=OwnerScope.authenticated(str(reloaded.user_id)),
            display_name=reloaded.display_name,
            style_profile=reloaded.style_profile,
            preferences=reloaded.preferences,
            learning_controls=LearningControls.from_preferences(reloaded.preferences),
            evaluation_time=NOW,
        )
        ctx = built.context
        assert ctx.owner.owner_id == str(user_id)
        assert ctx.appearance.face.face_shape == "oval"
        assert ctx.appearance.skin.skin_tone == "w02"
        assert ctx.appearance.body.body_type == "average"
        assert ctx.appearance.hair.current_hairstyle_id == "textured_crop"
        assert ctx.appearance.beard.current_beard_style_id == "short_boxed_beard"
        assert ctx.preferences.preferred_occasions == ("office", "smart_casual")
        assert ctx.preferences.explicit_style_preferences.preferred_colors == ("navy", "charcoal")
        assert ctx.preferences.explicit_style_preferences.excluded_materials == ("leather",)
        assert ctx.preferences.explicit_style_preferences.preferred_aesthetics == ("classic",)
        assert ctx.lifestyle.owner_context.max_budget == 120.0
        assert ctx.lifestyle.owner_context.budget_currency == "USD"
        assert ctx.lifestyle.maintenance_preference == "low"
        assert ctx.lifestyle.practical_restrictions == "wool_allergy"
        assert ctx.preferences.appearance_boundaries == "no_facial_hair_removal"
        # POL-15: appearance_goals / structured_goals remain policy-blocked in D1/D4
        assert "POL-15" in built.trace.unresolved_policies


def test_d10_5_corrections_clears_sparse_updates_and_optimistic_versioning(db) -> None:
    with db() as session:
        user_id, version = _create_user(
            session,
            display_name="Sparse User",
            preferences={
                "preferred_occasions": ["office", "weekend"],
                "dislikes": "bright yellow",
                "max_budget": 150.0,
                "budget_currency": "USD",
                STORAGE_KEY: {"preferred_colors": ["navy"], "preferred_materials": ["cotton"]},
            },
        )

    # Sparse update + explicit empty list clear + null field clear
    with db() as session:
        repo = UserStateRepositorySQL(session)
        uc = UpdatePreferences(user_state=repo)
        updated = uc(
            user_id=user_id,
            preferred_occasions=[],
            dislikes=None,
            max_budget=90.0,
            expected_version=version,
        )
        assert updated.preferences["preferred_occasions"] == []
        assert "dislikes" not in updated.preferences
        assert updated.preferences["max_budget"] == 90.0
        assert updated.preferences["budget_currency"] == "USD"
        assert updated.preferences[STORAGE_KEY]["preferred_colors"] == ["navy"]

    # Optimistic version conflict on stale version
    with db() as session:
        repo = UserStateRepositorySQL(session)
        uc = UpdatePreferences(user_state=repo)
        with pytest.raises(ApiError) as exc_info:
            uc(user_id=user_id, max_budget=50.0, expected_version=version)
        assert exc_info.value.code == "CONFLICT"

    # Update learning controls and verify fresh reload + ContextBuilder propagation
    with db() as session:
        repo = UserStateRepositorySQL(session)
        current_prof = repo.get_profile(user_id=user_id)
        update_learning_controls(
            repo,
            owner=user_id,
            expected_version=current_prof.version,
            action="disable",
            clock=lambda: NOW,
        )

    with db() as fresh:
        reloaded = UserStateRepositorySQL(fresh).get_profile(user_id=user_id)
        assert reloaded is not None
        assert reloaded.preferences["preferred_occasions"] == []
        assert "dislikes" not in reloaded.preferences
        assert reloaded.preferences["max_budget"] == 90.0
        lc = LearningControls.from_preferences(reloaded.preferences)
        assert lc.enabled is False

        built = ContextBuilder.build(
            owner=OwnerScope.authenticated(str(reloaded.user_id)),
            style_profile=reloaded.style_profile,
            preferences=reloaded.preferences,
            learning_controls=lc,
            evaluation_time=NOW,
        )
        assert built.context.preferences.preferred_occasions == ()
        assert built.context.lifestyle.owner_context.max_budget == 90.0
        assert built.context.history_learning.learning_controls.enabled is False


def test_d10_5_behavioral_evidence_persistence_cutoff_and_non_promotion(db) -> None:
    with db() as session:
        user_id, _ = _create_user(
            session,
            display_name="Behavioral User",
            preferences={
                STORAGE_KEY: {"preferredColors": ["navy"]},
                DISMISSALS_KEY: {"colors:red": (NOW - timedelta(days=2)).isoformat()},
                REMOVALS_KEY: {"materials:polyester": (NOW - timedelta(days=3)).isoformat()},
                LEARNING_KEY: {"enabled": True, "cutoff": (NOW - timedelta(hours=12)).isoformat()},
            },
        )
        prod_uuid = uuid4()
        prod_id = str(prod_uuid)
        session.add(
            Product(
                id=prod_uuid,
                title="Navy Linen Shirt",
                category="tops",
                subcategory="shirt",
                price=60.0,
                currency="USD",
                availability=True,
                attributes={"color": "navy", "material": "linen"},
            )
        )
        session.flush()
        session.add(
            DiscoveryEvent(
                user_id=user_id,
                event_type="product_save",
                target_type="product",
                target_id=prod_id,
                product_id=prod_uuid,
                surface="for_you_grid",
                client_event_id=uuid4(),
                payload_hash=f"hash-{uuid4().hex}",
                client_occurred_at=NOW - timedelta(hours=2),
            )
        )
        FeedbackRepositorySQL(session).insert(
            user_id=user_id,
            target_look_id=None,
            target_saved_look_id=None,
            rating="down",
            reason="too_warm",
            idempotency_key=f"fb-{uuid4()}",
        )
        saved_row = SavedLookRepositorySQL(session).insert(
            user_id=user_id,
            look_id=None,
            title="Office Look",
            source_context="outfit",
            snapshot={"items": [prod_id]},
            idempotency_key=f"sl-{uuid4()}",
            source_run_id=None,
        )
        session.commit()

    with db() as fresh:
        profile = UserStateRepositorySQL(fresh).get_profile(user_id=user_id)
        assert profile is not None
        # Feedback / discovery saves must NOT mutate stored explicit_style_preferences
        assert profile.preferences[STORAGE_KEY] == {"preferredColors": ["navy"]}

        reader = BehavioralEvidenceReader(fresh)
        transitions = reader.favorite_transitions(
            owner_id=user_id,
            since=NOW - timedelta(days=7),
        )
        assert len(transitions) == 1
        assert transitions[0].target == prod_uuid
        assert transitions[0].active is True

        evidence = reader.list_for_owner(owner_id=user_id)
        assert len(evidence) >= 2

        saved, _ = SavedLookRepositorySQL(fresh).list_for_user(user_id=user_id, page=1, page_size=20)
        assert any(s.id == saved_row.id for s in saved)

        fb = FeedbackRepositorySQL(fresh).list_for_user(user_id=user_id)
        assert len(fb) == 1
        assert fb[0].rating == "down"

        shared = _build_session_from_profile(
            profile,
            saved_look_ids=tuple(str(s.id) for s in saved),
            favorite_product_ids=(prod_id,),
            evaluation_time=NOW,
        )
        pers = evaluate_personalization_internal(
            candidate=PersonalizationCandidateInput(
                candidate_id=prod_id,
                candidate_kind="product",
                colors=("navy",),
                materials=("linen",),
            ),
            session=shared,
            saved_look_records=saved,
            feedback_records=fb,
            favorite_transitions=transitions,
            dismissed_suggestions=profile.preferences[DISMISSALS_KEY],
            removed_preferences=profile.preferences[REMOVALS_KEY],
            evaluation_time=NOW,
        )
        assert pers.explicit_preference_alignment.status == SUPPORTED_COMPATIBLE
        assert pers.behavioral_evaluation is not None
        assert pers.behavioral_evaluation.signal_eligible_count == 3
        assert any(prod_id in ev for ev in pers.behavioral_evaluation.candidate_positive_evidence)
        assert pers.behavioral_evaluation.production_decision_influence_applied is False


def test_d10_6_profile_to_recommendation_and_explanation_before_after(db) -> None:
    with db() as session:
        user_id, version = _create_user(
            session,
            display_name="Integration User",
            style_profile={"face_shape": "oval", "skin_tone": "warm_medium", "style_type": "classic"},
            preferences={
                "max_budget": 100.0,
                "budget_currency": "INR",
                STORAGE_KEY: {
                    "preferred_colors": ["white"],
                    "excluded_materials": [],
                    "preferred_aesthetics": ["classic"],
                },
            },
        )

    white_cotton = product(101, "tops", "white", "cotton", 45)
    navy_cotton = product(102, "tops", "navy", "cotton", 45)
    navy_leather = product(103, "tops", "navy", "leather", 95)

    retrieval = _catalog(white_cotton, navy_cotton, navy_leather)

    # Before: white preferred, no material exclusions, budget 100 INR
    with db() as fresh:
        profile_before = UserStateRepositorySQL(fresh).get_profile(user_id=user_id)
        session_before = _build_session_from_profile(profile_before, evaluation_time=NOW)
        req = RequestContext(request_budget_cap=100, request_budget_currency="INR")
        dec_before = evaluate_product_recommendations_internal(
            session_before,
            retrieval,
            request_context=req,
            evaluation_time=NOW,
        )
        exp_before = explain_products_internal(
            session_before,
            retrieval,
            request_context=req,
            evaluation_time=NOW,
        )
        assert [row.id for row in dec_before.ranked][0] == white_cotton.id
        assert navy_leather.id in [row.id for row in dec_before.ranked]
        assert exp_before.why_not(_id(white_cotton)).rank == 1

    # Mutate persisted preferences in PostgreSQL: prefer navy, exclude leather, lower budget to 50
    with db() as session:
        repo = UserStateRepositorySQL(session)
        repo.update_profile(
            user_id=user_id,
            preferences={
                "max_budget": 50.0,
                STORAGE_KEY: {
                    "preferredColors": ["navy"],
                    "excludedMaterials": ["leather"],
                    "preferredAesthetics": ["classic"],
                },
            },
        )

    # After: reload from fresh session -> D1 -> D2-D5 -> D6 -> D7 -> D8
    with db() as fresh:
        profile_after = UserStateRepositorySQL(fresh).get_profile(user_id=user_id)
        session_after = _build_session_from_profile(profile_after, evaluation_time=NOW)
        req = RequestContext(request_budget_cap=50, request_budget_currency="INR")
        dec_after = evaluate_product_recommendations_internal(
            session_after,
            retrieval,
            request_context=req,
            evaluation_time=NOW,
        )
        exp_after = explain_products_internal(
            session_after,
            retrieval,
            request_context=req,
            evaluation_time=NOW,
        )
        ranked_ids = [row.id for row in dec_after.ranked]
        assert ranked_ids[0] == navy_cotton.id
        assert navy_leather.id not in ranked_ids
        assert exp_after.why_not(_id(navy_cotton)).rank == 1
        assert exp_after.why_not(_id(navy_leather)).rank is None
        assert exp_after.why_not(_id(navy_leather)).disposition == "held"


def test_d10_6_wardrobe_persistence_to_outfit_and_budget_integration(db) -> None:
    with db() as session:
        user_id, _ = _create_user(
            session,
            display_name="Wardrobe User",
            preferences={"max_budget": 60.0, "budget_currency": "INR"},
        )
        w_repo = WardrobeItemRepositorySQL(session)
        top_rec = w_repo.create(
            user_id=user_id,
            name="Owned Oxford",
            category="tops",
            color="navy",
            material="cotton",
            isFavorite=False,
        )
        bottom_rec = w_repo.create(
            user_id=user_id,
            name="Owned Chinos",
            category="bottoms",
            color="black",
            material="cotton",
            isFavorite=False,
        )
        deleted_rec = w_repo.create(
            user_id=user_id,
            name="Deleted Jacket",
            category="outerwear",
            color="olive",
            material="cotton",
            isFavorite=False,
        )
        w_repo.delete(user_id=user_id, item_id=deleted_rec.id)
        session.commit()

    with db() as fresh:
        profile = UserStateRepositorySQL(fresh).get_profile(user_id=user_id)
        active_items, _total = WardrobeItemRepositorySQL(fresh).get_for_user(
            user_id=user_id, page=1, page_size=50
        )
        active_ids = {item.id for item in active_items}
        assert top_rec.id in active_ids
        assert bottom_rec.id in active_ids
        assert deleted_rec.id not in active_ids

        shared = _build_session_from_profile(
            profile,
            wardrobe_items=tuple(active_items),
            evaluation_time=NOW,
        )
        req = RequestContext(occasion="office", request_budget_cap=60, request_budget_currency="INR")
        outfits = recommend_outfits_internal(
            shared,
            _catalog(),
            wardrobe=active_items,
            request_context=req,
            evaluation_time=NOW,
        )
        assert outfits.status == "ranked"
        assert len(outfits.ranked) >= 1
        primary = outfits.ranked[0]
        component_ids = {slot.item_id for slot in primary.look.slots.values()}
        assert str(deleted_rec.id) not in component_ids
        # Wardrobe-only outfit has 0.0 additional purchase cost
        assert primary.assessment.fashion.outfit_evaluation.budget_summary.total_catalog_price == 0.0

        explained = explain_outfits_internal(
            shared,
            _catalog(),
            wardrobe=active_items,
            request_context=req,
            evaluation_time=NOW,
        )
        assert explained.decisions.status == "ranked"


def test_d10_6_cross_owner_and_guest_isolation_db(db) -> None:
    with db() as session:
        user_a, _ = _create_user(
            session,
            display_name="Owner A",
            preferences={STORAGE_KEY: {"excluded_materials": ["leather"], "preferred_colors": ["navy"]}},
        )
        user_b, _ = _create_user(
            session,
            display_name="Owner B",
            preferences={STORAGE_KEY: {"preferred_colors": ["white"]}},
        )
        w_repo = WardrobeItemRepositorySQL(session)
        item_a = w_repo.create(
            user_id=user_a,
            name="A's Navy Shirt",
            category="tops",
            color="navy",
            material="cotton",
            isFavorite=False,
        )
        saved_a = SavedLookRepositorySQL(session).insert(
            user_id=user_a,
            look_id=None,
            title="A Look",
            source_context="outfit",
            snapshot={"items": [str(item_a.id)]},
            idempotency_key=f"iso-{uuid4()}",
            source_run_id=None,
        )
        session.commit()

    with db() as fresh:
        prof_a = UserStateRepositorySQL(fresh).get_profile(user_id=user_a)
        prof_b = UserStateRepositorySQL(fresh).get_profile(user_id=user_b)
        assert prof_a.preferences[STORAGE_KEY]["excluded_materials"] == ["leather"]
        assert "excluded_materials" not in prof_b.preferences[STORAGE_KEY]

        wardrobe_b, _ = WardrobeItemRepositorySQL(fresh).get_for_user(
            user_id=user_b, page=1, page_size=50
        )
        assert all(item.id != item_a.id for item in wardrobe_b)

        saved_b, _ = SavedLookRepositorySQL(fresh).list_for_user(user_id=user_b, page=1, page_size=20)
        assert all(s.id != saved_a.id for s in saved_b)

        # Cross-owner wardrobe injection must fail closed
        session_b = _build_session_from_profile(prof_b, evaluation_time=NOW)
        with pytest.raises(OwnerIsolationError):
            recommend_outfits_internal(
                session_b,
                _catalog(),
                wardrobe=[item_a],
                request_context=RequestContext(occasion="office"),
                evaluation_time=NOW,
            )

        # Guest context cannot accept authenticated owner records
        with pytest.raises(OwnerIsolationError):
            ContextBuilder.build(
                owner=OwnerScope.guest(),
                wardrobe_item_ids=(str(item_a.id),),
                evaluation_time=NOW,
            )
