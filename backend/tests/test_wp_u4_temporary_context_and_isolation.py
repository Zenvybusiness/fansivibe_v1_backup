"""WP-U4 regression tests: temporary request context, isolation, precedence, and learning controls."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest

from app.application.contextual_evaluation import evaluate_contextual_fashion_internal
from app.application.decision_composition import build_shared_decision_session
from app.domain.services.context_builder import ContextBuilder
from app.domain.services.decision_context import (
    OwnerScope,
    RequestContext,
    WeatherContext,
)
from app.domain.services.fashion_evaluation import FashionCandidateInput
from app.infrastructure.db.models import Users, UserState


def _now() -> datetime:
    return datetime(2026, 12, 11, 10, 0, tzinfo=timezone.utc)


def _fresh_weather(when: datetime) -> WeatherContext:
    return WeatherContext(
        18.0,
        17.0,
        61,
        "rain",
        "Light rain",
        when - timedelta(minutes=10),
        when,
    )


def test_temporary_request_context_normalization_and_zero_preservation() -> None:
    req = RequestContext(
        occasion="  Office  ",
        activity=" Outdoor-Activities ",
        request_budget_cap=0,
        request_budget_currency=" usd ",
        request_styling_minutes=0,
        dress_requirement_override=(" Business-Casual ", "casual", "business_casual"),
    )
    assert req.occasion == "Office"
    assert req.activity == "outdoor_activities"
    assert req.request_budget_cap == 0.0
    assert req.request_budget_currency == "USD"
    assert req.request_styling_minutes == 0
    assert req.dress_requirement_override == ("business_casual", "casual")

    # Blank strings normalize to None (unset), distinct from explicit () clear.
    blank_req = RequestContext(
        occasion="   ",
        activity=" ",
        request_budget_currency="  ",
        dress_requirement_override=(),
    )
    assert blank_req.occasion is None
    assert blank_req.activity is None
    assert blank_req.request_budget_currency is None
    assert blank_req.dress_requirement_override == ()


@pytest.mark.parametrize(
    "kwargs",
    [
        {"activity": 123},
        {"request_styling_minutes": True},
        {"request_styling_minutes": -1},
        {"request_styling_minutes": 1441},
        {"request_styling_minutes": 10.5},
        {"request_budget_cap": False},
        {"request_budget_cap": -0.01},
        {"request_budget_cap": 1_000_000.01},
        {"request_budget_cap": float("nan")},
        {"request_budget_cap": float("inf")},
        {"request_budget_currency": 42},
        {"dress_requirement_override": "business_casual"},
        {"dress_requirement_override": ("casual", 99)},
    ],
)
def test_temporary_request_context_rejects_invalid_values(kwargs: dict) -> None:
    with pytest.raises(ValueError):
        RequestContext(**kwargs)


def test_request_context_trace_cleared_vs_unset_vs_zero() -> None:
    owner = OwnerScope(owner_id=str(uuid4()), is_authenticated=True)
    cleared_res = ContextBuilder.build(
        owner=owner,
        request_context=RequestContext(
            request_budget_cap=0.0,
            request_budget_currency="INR",
            request_styling_minutes=0,
            dress_requirement_override=(),
        ),
    )
    fields = cleared_res.trace.fields
    assert fields["request.request_budget_cap"].selected_value == 0.0
    assert fields["request.request_budget_cap"].status == "explicit"
    assert fields["request.request_budget_cap"].is_unknown is False

    assert fields["request.request_styling_minutes"].selected_value == 0
    assert fields["request.request_styling_minutes"].status == "explicit"
    assert fields["request.request_styling_minutes"].is_unknown is False

    dress_trace = fields["request.dress_requirement_override"]
    assert dress_trace.selected_value == ()
    assert dress_trace.status == "cleared"
    assert dress_trace.selection_reason == "explicitly_cleared"
    assert dress_trace.is_explicitly_cleared is True
    assert dress_trace.is_unknown is False
    assert "request.activity" not in fields

    unset_res = ContextBuilder.build(owner=owner, request_context=RequestContext())
    assert "request.request_budget_cap" not in unset_res.trace.fields
    assert "request.request_styling_minutes" not in unset_res.trace.fields
    assert "request.dress_requirement_override" not in unset_res.trace.fields


def test_contextual_evaluation_acknowledges_request_styling_minutes_and_unknown_price() -> None:
    when = _now()
    session = build_shared_decision_session(
        owner=OwnerScope(owner_id=str(uuid4()), is_authenticated=True),
        evaluation_time=when,
    )
    candidate = FashionCandidateInput(
        candidate_id="prod-unknown-price",
        source_kind="catalog_product",
        fashion_category="garment",
        category="shirt",
        color="navy",
        material="cotton",
        price=None,
        currency=None,
    )
    _, evals = evaluate_contextual_fashion_internal(
        session,
        (candidate,),
        request_context=RequestContext(
            request_budget_cap=100.0,
            request_budget_currency="USD",
            request_styling_minutes=0,
        ),
        evaluation_time=when,
    )
    dims = evals[0].dimensions
    # Unknown candidate price must NEVER be treated as within budget.
    assert dims["budget_feasibility"].status == "unknown"
    assert "missing_or_invalid_purchase_price" in dims["budget_feasibility"].reasons
    # request_styling_minutes=0 is acknowledged and policy-blocked under POL-18 (not unset).
    assert dims["maintenance_feasibility"].status == "policy_blocked"
    assert "POL-18" in dims["maintenance_feasibility"].policy_blockers
    assert "request.request_styling_minutes" in dims["maintenance_feasibility"].consumed_personal_fields


def test_concurrent_and_sequential_requests_do_not_leak_temporary_context() -> None:
    when = _now()
    session = build_shared_decision_session(
        owner=OwnerScope(owner_id=str(uuid4()), is_authenticated=True),
        preferences={
            "max_budget": 500.0,
            "budget_currency": "USD",
            "daily_styling_minutes": 20,
            "lifestyle": {"dressRequirements": ["business_casual"]},
        },
        evaluation_time=when,
    )

    requests = [
        RequestContext(
            occasion=f"occasion_{i}",
            activity="walking" if i % 2 == 0 else "commuting",
            request_budget_cap=float(i * 10),
            request_budget_currency="USD",
            request_styling_minutes=i,
            dress_requirement_override=("formal",) if i % 2 == 0 else (),
            weather=_fresh_weather(when) if i % 2 == 0 else None,
        )
        for i in range(12)
    ]

    def _run(idx: int) -> tuple[int, str | None, str | None, float | None, int | None, tuple[str, ...] | None, bool]:
        scoped = session.for_task_request(requests[idx], evaluation_time=when, weather_max_age_seconds=3600)
        return (
            idx,
            scoped.context.request.occasion,
            scoped.context.request.activity,
            scoped.context.request.request_budget_cap,
            scoped.context.request.request_styling_minutes,
            scoped.context.request.dress_requirement_override,
            "request.weather" in scoped.trace.fields,
        )

    with ThreadPoolExecutor(max_workers=6) as pool:
        results = list(pool.map(_run, range(len(requests))))

    for idx, occ, act, cap, mins, dress, has_weather in results:
        assert occ == f"occasion_{idx}"
        assert act == ("walking" if idx % 2 == 0 else "commuting")
        assert cap == float(idx * 10)
        assert mins == idx
        assert dress == (("formal",) if idx % 2 == 0 else ())
        assert has_weather is (idx % 2 == 0)

    # Base session remains completely untouched.
    assert session.base_context_result.context.request.occasion is None
    assert session.base_context_result.context.request.activity is None
    assert session.base_context_result.context.request.request_budget_cap is None
    assert session.base_context_result.context.lifestyle.owner_context.max_budget == 500.0
    assert session.base_context_result.context.lifestyle.owner_context.daily_styling_minutes == 20


def test_cross_account_and_guest_isolation_in_context_builder() -> None:
    owner_a = OwnerScope(owner_id=str(uuid4()), is_authenticated=True)
    owner_b = OwnerScope(owner_id=str(uuid4()), is_authenticated=True)
    guest = OwnerScope(owner_id=None, is_authenticated=False)

    res_a = ContextBuilder.build(
        owner=owner_a,
        preferences={"max_budget": 100.0, "budget_currency": "USD"},
        request_context=RequestContext(activity="travel", request_budget_cap=25.0),
    )
    res_b = ContextBuilder.build(
        owner=owner_b,
        preferences={"max_budget": 900.0, "budget_currency": "EUR"},
        request_context=RequestContext(),
    )
    res_guest = ContextBuilder.build(
        owner=guest,
        preferences={"max_budget": 900.0, "budget_currency": "EUR"},
        request_context=RequestContext(occasion="casual"),
    )

    assert res_a.context.lifestyle.owner_context.max_budget == 100.0
    assert res_a.context.request.activity == "travel"
    assert res_b.context.lifestyle.owner_context.max_budget == 900.0
    assert res_b.context.request.activity is None
    assert res_b.context.request.request_budget_cap is None
    assert res_guest.context.owner.is_authenticated is False
    assert res_guest.context.request.occasion == "casual"


@pytest.mark.usefixtures("db")
def test_temporary_context_never_overwrites_postgresql_user_state_and_learning_controls(db) -> None:
    user_id = uuid4()
    cutoff = datetime(2026, 12, 10, 0, 0, tzinfo=timezone.utc)
    with db() as session_db:
        session_db.add(
            Users(
                id=user_id,
                auth_provider="email",
                auth_subject=f"wpu4-{user_id}@example.com",
                display_name="WP-U4 User",
            )
        )
        session_db.flush()
        session_db.add(
            UserState(
                user_id=user_id,
                version=3,
                flags={},
                style_profile={"face_shape": "oval", "style_type": "minimalist"},
                preferences={
                    "appearance_goals": "Clean tailored wardrobe",
                    "max_budget": 300.0,
                    "budget_currency": "USD",
                    "daily_styling_minutes": 15,
                    "lifestyle": {"dressRequirements": ["business_casual"]},
                    "explicit_style_preferences": {
                        "preferred_colors": ["navy"],
                        "excluded_materials": ["suede"],
                    },
                    "behavioral_learning": {
                        "enabled": False,
                        "cutoff_at": cutoff.isoformat(),
                    },
                },
            )
        )
        session_db.commit()

        state = session_db.query(UserState).filter(UserState.user_id == user_id).one()
        decision_session = build_shared_decision_session(
            owner=OwnerScope(owner_id=str(user_id), is_authenticated=True),
            style_profile=dict(state.style_profile),
            preferences=dict(state.preferences),
            feedback_signals=[
                {"target_id": "look-old", "observed_at": (cutoff - timedelta(days=1)).isoformat()},
                {"target_id": "look-new", "observed_at": (cutoff + timedelta(hours=1)).isoformat()},
            ],
        )
        scoped = decision_session.for_task_request(
            RequestContext(
                occasion="party",
                activity="social_events",
                request_budget_cap=50.0,
                request_budget_currency="INR",
                request_styling_minutes=5,
                dress_requirement_override=(),
            )
        )
        assert scoped.context.request.request_budget_cap == 50.0
        assert scoped.context.request.dress_requirement_override == ()
        assert scoped.context.history_learning.learning_controls.enabled is False
        assert len(scoped.trace.signal_outcomes) == 2
        assert all(not outcome.eligible for outcome in scoped.trace.signal_outcomes)

        session_db.expire_all()
        reloaded = session_db.query(UserState).filter(UserState.user_id == user_id).one()
        assert reloaded.version == 3
        assert reloaded.preferences["max_budget"] == 300.0
        assert reloaded.preferences["daily_styling_minutes"] == 15
        assert reloaded.preferences["lifestyle"]["dressRequirements"] == ["business_casual"]
        assert reloaded.preferences["behavioral_learning"]["enabled"] is False
