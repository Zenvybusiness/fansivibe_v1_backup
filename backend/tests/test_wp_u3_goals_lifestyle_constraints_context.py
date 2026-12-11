"""WP-U3 deterministic regression tests for Goals, Lifestyle, Practical Constraints, and Shared Context Readiness."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.application.contextual_evaluation import evaluate_contextual_fashion_internal
from app.domain.services.appearance_evaluation import (
    CONFLICTING_INFORMATION,
    POLICY_BLOCKED,
    SUPPORTED_COMPATIBLE,
    SUPPORTED_CONSTRAINT,
    SUPPORTED_INCOMPATIBLE,
    UNKNOWN,
)
from app.domain.services.context_builder import ContextBuilder, OwnerIsolationError
from app.domain.services.decision_context import (
    OwnerScope,
    RequestContext,
    WeatherContext,
)
from app.domain.services.goal_evaluation import (
    GoalCandidateContext,
    SyntheticGoalEvaluationSpec,
    evaluate_goals,
)
from app.domain.services.personalization_evaluation import (
    PersonalizationCandidateInput,
    evaluate_personalization,
)
from app.infrastructure.db.models import Users, UserState
from app.infrastructure.db.repositories import UserStateRepositorySQL
from app.main import app
from tests.test_current_hair_beard import profile_client  # noqa: F401


ROUTE = "/v1/users/me"


def _goal_patch(client, version: int, action: str, *, goal_id=None, fields=None):
    edit: dict = {"action": action}
    if goal_id is not None:
        edit["goalId"] = goal_id
    if fields is not None:
        edit["fields"] = fields
    return client.patch(ROUTE, json={"expectedVersion": version, "structuredGoalEdit": edit})


# ---------------------------------------------------------------------------
# 1. Goals lifecycle, concurrency, owner isolation & snapshot mapping
# ---------------------------------------------------------------------------


def test_wp_u3_structured_goals_lifecycle_concurrency_and_snapshot_mapping(profile_client):
    client, identity, owner, other, owners = profile_client

    # Create multiple simultaneous goals with G4 fields
    r1 = _goal_patch(
        client,
        1,
        "create",
        fields={
            "category": "hair",
            "targetSubject": "hairLengthCategory",
            "desiredOutcome": "Grow out hair neatly",
            "desiredChanges": "Longer top layers",
            "preserveCharacteristics": "Keep natural texture",
            "acceptableTradeoffs": "More morning styling",
            "priority": "high",
            "targetDate": "2027-06-01",
            "successCriteria": "Consistent shape after 8 weeks",
        },
    )
    assert r1.status_code == 200, r1.text
    p1 = r1.json()
    g1 = p1["structuredGoals"][0]

    r2 = _goal_patch(
        client,
        p1["version"],
        "create",
        fields={
            "category": "personal_style",
            "targetSubject": "styleType",
            "desiredOutcome": "Build smart-casual capsule",
            "priority": "medium",
        },
    )
    assert r2.status_code == 200, r2.text
    p2 = r2.json()
    assert len(p2["structuredGoals"]) == 2
    g2 = p2["structuredGoals"][1]

    # Stale expectedVersion -> 409
    stale = _goal_patch(
        client,
        1,
        "edit",
        goal_id=g1["goalId"],
        fields={"status": "in_progress"},
    )
    assert stale.status_code == 409

    # Edit g1, clear optional G4 fields, preserve g2 untouched
    r3 = _goal_patch(
        client,
        p2["version"],
        "edit",
        goal_id=g1["goalId"],
        fields={
            "status": "in_progress",
            "desiredChanges": "",
            "acceptableTradeoffs": None,
        },
    )
    assert r3.status_code == 200, r3.text
    p3 = r3.json()
    assert p3["structuredGoals"][0]["status"] == "in_progress"
    assert p3["structuredGoals"][0]["desiredChanges"] is None
    assert p3["structuredGoals"][0]["acceptableTradeoffs"] is None
    assert p3["structuredGoals"][0]["preserveCharacteristics"] == "Keep natural texture"
    assert p3["structuredGoals"][1] == g2

    # Owner isolation: foreign owner gets 404 on edit/remove and cannot see owner's goals
    identity.user = other
    assert client.get(ROUTE).json()["structuredGoals"] == []
    assert _goal_patch(client, 1, "edit", goal_id=g1["goalId"], fields={"status": "paused"}).status_code == 404
    assert _goal_patch(client, 1, "remove", goal_id=g1["goalId"]).status_code == 404

    # Map stored UserState.preferences into GoalsSnapshot via ContextBuilder
    identity.user = owner
    stored_prefs = owners[owner].preferences
    built = ContextBuilder.build(
        owner=OwnerScope.authenticated(str(owner)),
        preferences=stored_prefs,
    )
    assert built.context.goals.structured_goals is not None
    assert len(built.context.goals.structured_goals) == 2
    snap1 = built.context.goals.structured_goals[0]
    assert snap1.goal_id == g1["goalId"]
    assert snap1.preserve_characteristics == "Keep natural texture"
    assert snap1.desired_changes is None
    assert snap1.acceptable_tradeoffs is None
    assert built.trace.fields["goals"].status == "explicit"
    assert "POL-15" in built.trace.unresolved_policies

    # Remove both goals and clear legacy appearanceGoals -> explicit cleared state in GoalsSnapshot and trace
    r4 = _goal_patch(client, p3["version"], "remove", goal_id=g1["goalId"])
    assert r4.status_code == 200
    r5 = _goal_patch(client, r4.json()["version"], "remove", goal_id=g2["goalId"])
    assert r5.status_code == 200
    r6 = client.patch(ROUTE, json={"expectedVersion": r5.json()["version"], "appearanceGoals": ""})
    assert r6.status_code == 200
    assert r6.json()["structuredGoals"] == []

    cleared_built = ContextBuilder.build(
        owner=OwnerScope.authenticated(str(owner)),
        preferences=owners[owner].preferences,
    )
    assert cleared_built.context.goals.structured_goals == ()
    assert cleared_built.trace.fields["goals"].is_explicitly_cleared is True
    assert cleared_built.trace.fields["goals"].status == "cleared"


def test_wp_u3_goal_evaluation_conflicts_and_pol15_gate():
    owner = OwnerScope.authenticated("u-goals")
    prefs = {
        "appearance_goals": "Keep hair long and natural",
        "structured_goals": [
            {
                "goalId": "g-1",
                "category": "hair",
                "desiredOutcome": "Grow longer natural hair",
                "desiredChanges": "grow longer",
                "preserveCharacteristics": "natural curl",
                "acceptableTradeoffs": "extra styling time",
                "status": "in_progress",
                "source": "user",
            },
            {
                "goalId": "g-2",
                "category": "hair",
                "desiredOutcome": "Cut shorter sleek style",
                "desiredChanges": "cut shorter",
                "status": "planned",
                "source": "user",
            },
        ],
    }
    ctx = ContextBuilder.build(owner=owner, preferences=prefs)
    cand = GoalCandidateContext(
        candidate_id="hair-1",
        candidate_kind="hairstyle",
    )

    # Real mode: POL-15 fail-closed
    real_eval = evaluate_goals(ctx, cand)
    assert real_eval.goal_alignment.status == POLICY_BLOCKED
    assert "POL-15" in real_eval.policy_blockers
    assert real_eval.customer_eligible is False
    assert len(real_eval.goal_conflicts) >= 1

    # Synthetic mode on non-conflicting goal: verifies desired change, preservation, and acceptable trade-off semantics
    ctx_single = ContextBuilder.build(
        owner=owner,
        preferences={"structured_goals": [prefs["structured_goals"][0]]},
    )
    syn = SyntheticGoalEvaluationSpec(
        spec_id="wp-u3-syn",
        goal_id="g-1",
        desired_change_attributes=("longer",),
        required_preserved_characteristics=("natural curl",),
        violated_preserved_characteristics=("extra styling time",),
        acceptable_tradeoff_attributes=("extra styling time",),
    )
    cand_syn = GoalCandidateContext(
        candidate_id="hair-2",
        candidate_kind="hairstyle",
        changed_characteristics=("longer",),
        preserved_characteristics=("natural curl",),
    )
    syn_eval = evaluate_goals(ctx_single, cand_syn, synthetic_spec=syn)
    assert syn_eval.is_synthetic is True
    assert syn_eval.customer_eligible is False
    assert syn_eval.desired_change_alignment.status == SUPPORTED_COMPATIBLE
    assert syn_eval.characteristics_to_preserve.status == SUPPORTED_CONSTRAINT


# ---------------------------------------------------------------------------
# 2. Lifestyle, practical constraints, zero vs unknown, and context mappings
# ---------------------------------------------------------------------------


def test_wp_u3_lifestyle_and_practical_constraints_lifecycle_and_context_mapping(profile_client):
    client, identity, owner, other, owners = profile_client

    # Unsupported lifestyle / invalid budget / missing currency rejected with 422
    assert client.patch(
        ROUTE,
        json={"expectedVersion": 1, "lifestyle": {"dailyRoutine": "flying"}},
    ).status_code == 422
    assert client.patch(
        ROUTE,
        json={"expectedVersion": 1, "practicalConstraints": {"minBudget": 50}},
    ).status_code == 422
    assert client.patch(
        ROUTE,
        json={"expectedVersion": 1, "practicalConstraints": {"minBudget": 200, "maxBudget": 100, "budgetCurrency": "USD"}},
    ).status_code == 422

    # Valid sparse write with 0 budgets/minutes, lifestyle collections, and G4 notes
    res = client.patch(
        ROUTE,
        json={
            "expectedVersion": 1,
            "preferredOccasions": ["Office", "Casual"],
            "maintenancePreference": "low",
            "lifestyle": {
                "dailyRoutine": "Mixed",
                "workEnvironment": ["Office", "Remote"],
                "regularActivities": ["Commuting", "Walking"],
                "comfortRequirements": ["Breathable clothing"],
                "dressRequirements": ["Smart casual"],
                "lifestyleNote": "  Walks 20 min to office  ",
            },
            "practicalConstraints": {
                "minBudget": 0,
                "maxBudget": 0,
                "budgetCurrency": "usd",
                "dailyStylingMinutes": 0,
                "weeklyMaintenanceMinutes": 30,
                "appearanceBoundaries": "  No bleach  ",
                "practicalRestrictions": "  No wool  ",
            },
        },
    )
    assert res.status_code == 200, res.text
    p = res.json()
    assert p["preferences"]["lifestyle"]["dailyRoutine"] == "mixed"
    assert p["preferences"]["lifestyle"]["lifestyleNote"] == "Walks 20 min to office"
    assert p["preferences"]["minBudget"] == 0
    assert p["preferences"]["maxBudget"] == 0
    assert p["preferences"]["budgetCurrency"] == "USD"
    assert p["preferences"]["dailyStylingMinutes"] == 0
    assert p["preferences"]["weeklyMaintenanceMinutes"] == 30
    assert p["preferences"]["appearanceBoundaries"] == "No bleach"
    assert p["preferences"]["practicalRestrictions"] == "No wool"

    # Map into DecisionContext & verify 0 is preserved (not treated as unknown)
    built = ContextBuilder.build(
        owner=OwnerScope.authenticated(str(owner)),
        preferences=owners[owner].preferences,
    )
    oc = built.context.lifestyle.owner_context
    assert oc.daily_routine == "mixed"
    assert oc.work_environment == ("office", "remote")
    assert oc.regular_activities == ("commuting", "walking")
    assert oc.comfort_requirements == ("breathable_clothing",)
    assert oc.dress_requirements == ("smart_casual",)
    assert oc.lifestyle_note == "Walks 20 min to office"
    assert oc.min_budget == 0
    assert oc.max_budget == 0
    assert oc.budget_currency == "USD"
    assert oc.daily_styling_minutes == 0
    assert oc.weekly_maintenance_minutes == 30
    assert built.context.lifestyle.practical_restrictions == "No wool"
    assert built.context.lifestyle.maintenance_preference == "low"
    assert built.context.preferences.appearance_boundaries == "No bleach"
    assert built.trace.fields["practical.min_budget"].is_unknown is False
    assert built.trace.fields["practical.min_budget"].status == "explicit"
    assert built.trace.fields["practical.daily_styling_minutes"].is_unknown is False
    assert "POL-09" in built.trace.unresolved_policies
    assert "POL-17" in built.trace.unresolved_policies

    # Explicit clear of lifestyle collection -> () in OwnerContext and "cleared" in trace
    cleared = client.patch(
        ROUTE,
        json={
            "expectedVersion": p["version"],
            "lifestyle": {"workEnvironment": None, "lifestyleNote": "  "},
            "practicalConstraints": {"appearanceBoundaries": "", "practicalRestrictions": None},
        },
    )
    assert cleared.status_code == 200, cleared.text
    built_cleared = ContextBuilder.build(
        owner=OwnerScope.authenticated(str(owner)),
        preferences=owners[owner].preferences,
    )
    assert built_cleared.context.lifestyle.owner_context.work_environment == ()
    assert built_cleared.trace.fields["lifestyle.work_environment"].is_explicitly_cleared is True
    assert built_cleared.trace.fields["lifestyle.work_environment"].status == "cleared"
    assert built_cleared.context.lifestyle.owner_context.lifestyle_note is None
    assert built_cleared.trace.fields["lifestyle.lifestyle_note"].is_unknown is True
    assert built_cleared.context.preferences.appearance_boundaries is None
    assert built_cleared.context.lifestyle.practical_restrictions is None


# ---------------------------------------------------------------------------
# 3. Situational/request context isolation, staleness, evidence & unknown budget
# ---------------------------------------------------------------------------


def test_wp_u3_request_context_isolation_staleness_and_unknown_budget():
    now = datetime(2026, 12, 11, 10, 0, tzinfo=timezone.utc)
    stale_weather = WeatherContext(
        temperature_c=20.0,
        apparent_temperature_c=20.0,
        weather_code=0,
        condition_code="clear",
        condition_text="Clear sky",
        forecast_timestamp=now,
        retrieved_at=now - timedelta(hours=10),
    )
    req = RequestContext(
        occasion="office",
        activity="commuting",
        request_budget_cap=150.0,
        request_budget_currency="USD",
        request_styling_minutes=10,
        dress_requirement_override=("business_casual",),
        weather=stale_weather,
        weather_freshness_timestamp=now - timedelta(hours=10),
        request_timestamp=now,
    )
    prefs = {
        "max_budget": 80.0,
        "budget_currency": "USD",
        "daily_styling_minutes": 25,
        "lifestyle": {"dressRequirements": ["casual"]},
    }
    built = ContextBuilder.build(
        owner=OwnerScope.authenticated("u-req"),
        preferences=prefs,
        request_context=req,
        evaluation_time=now,
        weather_max_age_seconds=3600,
    )
    # Persistent profile values remain untouched by temporary request context
    assert built.context.lifestyle.owner_context.max_budget == 80.0
    assert built.context.lifestyle.owner_context.daily_styling_minutes == 25
    assert built.context.lifestyle.owner_context.dress_requirements == ("casual",)
    assert built.context.request.request_styling_minutes == 10
    assert built.context.request.dress_requirement_override == ("business_casual",)
    assert built.trace.fields["request.request_styling_minutes"].selected_value == 10
    assert built.trace.fields["request.weather"].is_stale is True

    # Unknown candidate price does NOT satisfy budget constraint in contextual evaluation
    from app.application.decision_composition import build_shared_decision_session
    from app.domain.services.fashion_evaluation import FashionCandidateInput

    session = build_shared_decision_session(
        owner=OwnerScope.authenticated("u-req"),
        preferences=prefs,
        request_context=req,
        evaluation_time=now,
        weather_max_age_seconds=3600,
    )
    _, evaluations = evaluate_contextual_fashion_internal(
        session,
        (
            FashionCandidateInput(
                candidate_id="prod-unknown-price",
                source_kind="product",
                fashion_category="garment",
                price=None,
                currency=None,
            ),
        ),
        request_context=req,
        evaluation_time=now,
    )
    res = evaluations[0]
    assert res.dimensions["budget_feasibility"].status == UNKNOWN
    assert res.dimensions["persistent_budget_feasibility"].status == UNKNOWN


def test_wp_u3_guest_and_authenticated_isolation_and_behavioral_non_override():
    owner = OwnerScope.authenticated("u-auth")
    guest = OwnerScope.guest(session_id="sess-1")
    with pytest.raises(OwnerIsolationError):
        ContextBuilder.build(owner=guest, preferences={"max_budget": 100.0}, saved_look_ids=("look-1",))

    # Behavioral signals never override explicit appearance_boundaries or goals
    prefs = {
        "appearance_goals": "Keep natural hair",
        "appearance_boundaries": "No dye",
        "explicit_style_preferences": {"excludedMaterials": ["wool"]},
    }
    built = ContextBuilder.build(
        owner=owner,
        preferences=prefs,
        favorite_product_ids=("prod-wool",),
    )
    cand = PersonalizationCandidateInput(
        candidate_id="prod-wool",
        candidate_kind="product",
        materials=("wool",),
    )
    eval_res = evaluate_personalization(built, cand)
    assert eval_res.explicit_preference_alignment.status == SUPPORTED_INCOMPATIBLE
    assert eval_res.goal_alignment.status == POLICY_BLOCKED


# ---------------------------------------------------------------------------
# 4. PostgreSQL persistence & reload for goals, lifestyle, and constraints
# ---------------------------------------------------------------------------


def test_wp_u3_postgresql_persistence_and_reload(db):
    user_id = uuid4()
    other_id = uuid4()
    with db() as session:
        session.add(Users(id=user_id, auth_provider="email", auth_subject="u3-owner@example.com", display_name="U3 Owner"))
        session.add(Users(id=other_id, auth_provider="email", auth_subject="u3-other@example.com", display_name="U3 Other"))
        session.flush()
        session.add(UserState(user_id=user_id, style_profile={}, preferences={}, flags={}, version=1))
        session.add(UserState(user_id=other_id, style_profile={}, preferences={}, flags={}, version=1))
        session.commit()

    from app.api.deps import get_current_user_id
    from app.infrastructure.db.session import get_db

    def _override_db():
        with db() as s:
            yield s

    active_user = {"id": user_id}
    app.dependency_overrides[get_db] = _override_db
    app.dependency_overrides[get_current_user_id] = lambda: active_user["id"]
    try:
        with TestClient(app) as client:
            r1 = client.patch(
                ROUTE,
                json={
                    "expectedVersion": 1,
                    "lifestyle": {
                        "dailyRoutine": "physically_active",
                        "comfortRequirements": ["non_restrictive_fit"],
                    },
                    "practicalConstraints": {
                        "minBudget": 25.0,
                        "maxBudget": 120.0,
                        "budgetCurrency": "EUR",
                        "dailyStylingMinutes": 15,
                        "practicalRestrictions": "No silk",
                    },
                },
            )
            assert r1.status_code == 200, r1.text
            v = r1.json()["version"]

            r2 = _goal_patch(
                client,
                v,
                "create",
                fields={
                    "category": "wardrobe",
                    "targetSubject": "wardrobe",
                    "desiredOutcome": "Capsule work wardrobe",
                    "preserveCharacteristics": "Neutral palette",
                    "acceptableTradeoffs": "Fewer items",
                },
            )
            assert r2.status_code == 200, r2.text

        # Reload from fresh DB session & map into DecisionContext
        with db() as fresh:
            repo = UserStateRepositorySQL(fresh)
            reloaded = repo.get_profile(user_id=user_id)
            assert reloaded is not None
            built = ContextBuilder.build(
                owner=OwnerScope.authenticated(str(user_id)),
                preferences=reloaded.preferences,
            )
            assert built.context.goals.structured_goals is not None
            assert len(built.context.goals.structured_goals) == 1
            assert built.context.goals.structured_goals[0].preserve_characteristics == "Neutral palette"
            assert built.context.lifestyle.owner_context.daily_routine == "physically_active"
            assert built.context.lifestyle.owner_context.min_budget == 25.0
            assert built.context.lifestyle.owner_context.max_budget == 120.0
            assert built.context.lifestyle.owner_context.budget_currency == "EUR"
            assert built.context.lifestyle.owner_context.daily_styling_minutes == 15
            assert built.context.lifestyle.practical_restrictions == "No silk"
    finally:
        app.dependency_overrides.clear()
