"""H05.5-E Unified Style Progress, Weekly Review & Milestone Intelligence tests."""

from __future__ import annotations

from datetime import date, datetime, timezone
from uuid import UUID, uuid4
from zoneinfo import ZoneInfo

import pytest
from fastapi.testclient import TestClient

from app.application.style_unified_progress import StyleUnifiedProgressService
from app.domain.ports.repositories import (
    StyleChallengeRecord,
    StyleOutcomeRecordData,
    StylePreparationTaskRecord,
    StyleRealWorldActionRecord,
    StyleRoutineCheckInRecord,
    StyleRoutineRecord,
    UserProfileRecord,
)
from app.domain.style_unified_intelligence import (
    build_personal_roadmap,
    build_weekly_review,
    evaluate_milestones,
    resolve_next_useful_actions,
)


class _MemUserState:
    def __init__(self, profile: Optional[UserProfileRecord] = None) -> None:
        self._profile = profile

    def get_profile(self, *, user_id: UUID):
        if self._profile and self._profile.user_id == user_id:
            return self._profile
        return None


class _MemRepo:
    def __init__(self, items=None, *, fail: bool = False) -> None:
        self._items = list(items or [])
        self._fail = fail

    def list_for_user(self, *, user_id: UUID, **kwargs):
        if self._fail:
            raise RuntimeError("simulated dependency failure")
        return [i for i in self._items if i.user_id == user_id]


def _make_profile(user_id: UUID, *, goals=None, settings=None) -> UserProfileRecord:
    return UserProfileRecord(
        user_id=user_id,
        display_name="Test User",
        style_profile={},
        preferences={"structured_goals": goals or []},
        settings=settings or {},
        flags={},
        version=1,
    )


def test_unified_projection_empty_and_partial_dependency_failure() -> None:
    uid = uuid4()
    profile = _make_profile(uid, goals=[])
    svc_empty = StyleUnifiedProgressService(
        user_state=_MemUserState(profile),
        tasks=_MemRepo([]),
        routines=_MemRepo([]),
        check_ins=_MemRepo([]),
        challenges=_MemRepo([]),
        actions=_MemRepo([]),
        outcomes=_MemRepo([]),
        clock=lambda: datetime(2026, 12, 16, 12, 0, tzinfo=timezone.utc),
    )
    empty_proj = svc_empty.get_unified_projection(user_id=uid)
    assert empty_proj.data_status == "empty"
    assert empty_proj.customer_state_kind == "new_customer"
    assert empty_proj.measures.active_goals == 0
    assert empty_proj.next_actions[-1].action_key == "honest_fallback"

    # Partial dependency failure: routines repo fails while goals exist
    goal_id = uuid4()
    profile_with_goal = _make_profile(
        uid,
        goals=[
            {
                "goalId": str(goal_id),
                "category": "hairstyle",
                "desiredOutcome": "Clean tapered crop",
                "status": "active",
                "priorityRank": 1,
                "createdAt": "2026-12-10T10:00:00Z",
            }
        ],
    )
    svc_partial = StyleUnifiedProgressService(
        user_state=_MemUserState(profile_with_goal),
        tasks=_MemRepo([]),
        routines=_MemRepo([], fail=True),
        check_ins=_MemRepo([]),
        challenges=_MemRepo([]),
        actions=_MemRepo([]),
        outcomes=_MemRepo([]),
        clock=lambda: datetime(2026, 12, 16, 12, 0, tzinfo=timezone.utc),
    )
    partial_proj = svc_partial.get_unified_projection(user_id=uid)
    assert partial_proj.data_status == "partial"
    routine_dep = next(d for d in partial_proj.dependency_statuses if d.domain == "routines")
    assert routine_dep.status == "unavailable"
    assert partial_proj.measures.active_goals == 1
    assert any("routines" in lim for lim in partial_proj.weekly_review.limitations)


def test_roadmap_and_next_action_priority_and_dismissal() -> None:
    uid = uuid4()
    g1 = uuid4()
    g2 = uuid4()
    now = datetime(2026, 12, 16, 10, 0, tzinfo=timezone.utc)
    raw_goals = [
        {
            "goalId": str(g2),
            "category": "wardrobe",
            "desiredOutcome": "Capsule outerwear",
            "status": "paused",
            "priorityRank": 2,
            "createdAt": "2026-12-02T10:00:00Z",
        },
        {
            "goalId": str(g1),
            "category": "hairstyle",
            "desiredOutcome": "Textured crop",
            "status": "active",
            "priorityRank": 1,
            "createdAt": "2026-12-01T10:00:00Z",
        },
    ]
    tasks = [
        StylePreparationTaskRecord(
            id=uuid4(),
            user_id=uid,
            goal_id=g1,
            title="Save 2 front-view references",
            description=None,
            lifecycle_state="active",
            is_completed=False,
            completed_at=None,
            source="user",
            linked_resource_id=None,
            linked_resource_type=None,
            linked_resource_revision=None,
            sort_order=1,
            version=1,
            idempotency_key=None,
            created_at=now,
            updated_at=now,
        )
    ]
    roadmap = build_personal_roadmap(
        raw_goals=raw_goals,
        tasks=tasks,
        eligible_suggestions_count=2,
        active_routines_count=0,
    )
    assert roadmap.current_focus_goal_id == str(g1)
    assert len(roadmap.active_goals) == 1
    assert len(roadmap.paused_goals) == 1
    assert all(not d.is_accepted_goal for d in roadmap.optional_directions)

    actions = resolve_next_useful_actions(
        roadmap=roadmap,
        tasks=tasks,
        challenges=[],
        routines_today_eligible=[],
        routines_today_completed_ids=set(),
        actions_awaiting_reflection=[],
        urgent_occasion_title="Friday dinner",
        explicit_intention="Find a breathable jacket",
        limit=4,
    )
    assert [a.priority_tier for a in actions] == [1, 2, 3, 6]

    # Dismissing tier 2 & 3 surfaces tier 6/7 without mutating preferences
    dismissed = resolve_next_useful_actions(
        roadmap=roadmap,
        tasks=tasks,
        challenges=[],
        routines_today_eligible=[],
        routines_today_completed_ids=set(),
        actions_awaiting_reflection=[],
        urgent_occasion_title="Friday dinner",
        dismissed_keys={f"urgent_occasion:Friday dinner", f"prep_task:{tasks[0].id}"},
        limit=3,
    )
    assert all(a.action_key != f"prep_task:{tasks[0].id}" for a in dismissed)


def test_weekly_review_monday_sunday_timezone_and_unknown_dates() -> None:
    uid = uuid4()
    # Wednesday 2026-12-16 01:00 UTC -> Tuesday 2026-12-15 20:00 in America/New_York
    now_utc = datetime(2026, 12, 16, 1, 0, tzinfo=timezone.utc)
    tz_ny = ZoneInfo("America/New_York")

    # Week 0 in NY: Monday 2026-12-14 .. Sunday 2026-12-20
    # Previous week (week_offset=1): Monday 2026-12-07 .. Sunday 2026-12-13
    r_id = uuid4()
    routine = StyleRoutineRecord(
        id=r_id,
        user_id=uid,
        goal_id=None,
        linked_resource_id=None,
        linked_resource_type=None,
        linked_resource_revision=None,
        title="Morning hair prep",
        description=None,
        domain="hair",
        source="user",
        explicitly_accepted=True,
        lifecycle_state="active",
        timezone="America/New_York",
        current_schedule_revision=1,
        schedule_revisions=[
            {
                "revision": 1,
                "kind": "daily",
                "weekdays": [1, 2, 3, 4, 5, 6, 7],
                "effectiveFrom": "2026-12-07",
                "createdAt": "2026-12-07T08:00:00Z",
            }
        ],
        pause_periods=[],
        started_on=date(2026, 12, 7),
        version=1,
        idempotency_key=None,
        created_at=now_utc,
        updated_at=now_utc,
    )
    check_ins = [
        StyleRoutineCheckInRecord(
            id=uuid4(),
            routine_id=r_id,
            user_id=uid,
            scheduled_date=date(2026, 12, 14),
            schedule_revision=1,
            status="completed",
            completed_at=datetime(2026, 12, 14, 14, 0, tzinfo=timezone.utc),
            corrected_at=None,
            correction_reason=None,
            version=1,
            idempotency_key=None,
            created_at=now_utc,
            updated_at=now_utc,
        ),
        StyleRoutineCheckInRecord(
            id=uuid4(),
            routine_id=r_id,
            user_id=uid,
            scheduled_date=date(2026, 12, 15),
            schedule_revision=1,
            status="undone",  # undone must NOT be counted
            completed_at=None,
            corrected_at=now_utc,
            correction_reason="mistake",
            version=2,
            idempotency_key=None,
            created_at=now_utc,
            updated_at=now_utc,
        ),
    ]
    act_exact = StyleRealWorldActionRecord(
        id=uuid4(),
        user_id=uid,
        goal_id=None,
        challenge_id=None,
        decision_id=None,
        linked_resource_id=None,
        linked_resource_type=None,
        linked_resource_revision=None,
        action_type="received_haircut",
        title="Haircut",
        occurred_on=date(2026, 12, 14),
        date_precision="exact",
        approximate_period=None,
        explicitly_confirmed=True,
        source="customer_reported",
        lifecycle_state="active",
        correction_reason=None,
        recorded_at=now_utc,
        corrected_at=None,
        withdrawn_at=None,
        version=1,
        idempotency_key=None,
        created_at=now_utc,
        updated_at=now_utc,
    )
    act_unknown = StyleRealWorldActionRecord(
        id=uuid4(),
        user_id=uid,
        goal_id=None,
        challenge_id=None,
        decision_id=None,
        linked_resource_id=None,
        linked_resource_type=None,
        linked_resource_revision=None,
        action_type="wore_selected_outfit",
        title="Wore outfit",
        occurred_on=None,
        date_precision="unknown",
        approximate_period=None,
        explicitly_confirmed=True,
        source="customer_reported",
        lifecycle_state="active",
        correction_reason=None,
        recorded_at=datetime(2026, 12, 15, 18, 0, tzinfo=timezone.utc),
        corrected_at=None,
        withdrawn_at=None,
        version=1,
        idempotency_key=None,
        created_at=now_utc,
        updated_at=now_utc,
    )
    # Completed goal WITHOUT updatedAt -> must be excluded with limitation, not fabricated
    raw_goals = [{"goalId": str(uuid4()), "status": "completed", "desiredOutcome": "Winter coat"}]

    review = build_weekly_review(
        now_utc=now_utc,
        review_tz=tz_ny,
        week_offset=0,
        raw_goals=raw_goals,
        tasks=[],
        routines=[routine],
        check_ins=check_ins,
        challenges=[],
        actions=[act_exact, act_unknown],
        outcomes=[],
    )
    assert review.week_start == date(2026, 12, 14)
    assert review.week_end == date(2026, 12, 20)
    assert review.is_current_week is True
    assert review.is_incomplete_week is True
    assert review.reflection.persistence_available is False

    by_key = {m.metric_key: m.count for m in review.metrics}
    assert by_key["routine_checkins_completed"] == 1
    assert by_key["routine_periods_eligible"] == 2  # Mon 14 & Tue 15 only (current NY date is Dec 15)
    assert by_key["actions_occurred_in_week"] == 1
    assert by_key["actions_recorded_unknown_date"] == 1
    assert by_key["goals_achieved"] == 0
    assert len(review.limitations) == 2

    prev_review = build_weekly_review(
        now_utc=now_utc,
        review_tz=tz_ny,
        week_offset=1,
        raw_goals=raw_goals,
        tasks=[],
        routines=[routine],
        check_ins=check_ins,
        challenges=[],
        actions=[act_exact, act_unknown],
        outcomes=[],
    )
    assert prev_review.week_start == date(2026, 12, 7)
    assert prev_review.week_end == date(2026, 12, 13)
    assert prev_review.is_current_week is False
    assert prev_review.is_incomplete_week is False
    prev_by_key = {m.metric_key: m.count for m in prev_review.metrics}
    assert prev_by_key["routine_periods_eligible"] == 7


def test_milestones_qualification_neutral_reflection_and_withdrawal_reconciliation() -> None:
    uid = uuid4()
    gid = uuid4()
    aid = uuid4()
    now = datetime(2026, 12, 15, 12, 0, tzinfo=timezone.utc)
    # Goal without createdAt -> qualifies, but achieved_date_known is False (never fabricated!)
    raw_goals = [{"goalId": str(gid), "status": "active", "desiredOutcome": "Hair"}]
    act = StyleRealWorldActionRecord(
        id=aid,
        user_id=uid,
        goal_id=gid,
        challenge_id=None,
        decision_id=None,
        linked_resource_id=None,
        linked_resource_type=None,
        linked_resource_revision=None,
        action_type="received_haircut",
        title="Cut",
        occurred_on=None,
        date_precision="unknown",
        approximate_period=None,
        explicitly_confirmed=True,
        source="customer_reported",
        lifecycle_state="active",
        correction_reason=None,
        recorded_at=now,
        corrected_at=None,
        withdrawn_at=None,
        version=1,
        idempotency_key=None,
        created_at=now,
        updated_at=now,
    )
    out_unsatisfied = StyleOutcomeRecordData(
        id=uuid4(),
        user_id=uid,
        action_id=aid,
        outcome="unsatisfied",  # Must still qualify for voluntary reflection!
        feedback_note="Too short on sides",
        purpose="personal_progress_reflection",
        provenance="customer_reported",
        lifecycle_state="active",
        correction_reason=None,
        recorded_at=now,
        corrected_at=None,
        withdrawn_at=None,
        version=1,
        idempotency_key=None,
        created_at=now,
        updated_at=now,
    )
    ms = evaluate_milestones(
        raw_goals=raw_goals,
        tasks=[],
        routines=[],
        check_ins=[],
        challenges=[],
        actions=[act],
        outcomes=[out_unsatisfied],
    )
    by_id = {m.definition.milestone_id: m for m in ms}
    assert by_id["first_explicit_goal"].qualified is True
    assert by_id["first_explicit_goal"].achieved_date_known is False
    assert by_id["first_explicit_goal"].achieved_at is None
    assert by_id["first_reported_action"].qualified is True
    assert by_id["first_voluntary_reflection"].qualified is True

    # Withdrawing the action immediately reconciles both action and reflection milestones!
    act_withdrawn = StyleRealWorldActionRecord(**{**act.__dict__, "lifecycle_state": "withdrawn"})
    ms_after = evaluate_milestones(
        raw_goals=raw_goals,
        tasks=[],
        routines=[],
        check_ins=[],
        challenges=[],
        actions=[act_withdrawn],
        outcomes=[out_unsatisfied],
    )
    by_id_after = {m.definition.milestone_id: m for m in ms_after}
    assert by_id_after["first_reported_action"].qualified is False
    assert by_id_after["first_voluntary_reflection"].qualified is False

    # Prefer-not-to-answer is not a substantive outcome reflection for milestone or weekly review.
    out_prefer_not = StyleOutcomeRecordData(**{**out_unsatisfied.__dict__, "outcome": "prefer_not_to_answer"})
    ms_pna = evaluate_milestones(
        raw_goals=raw_goals,
        tasks=[],
        routines=[],
        check_ins=[],
        challenges=[],
        actions=[act],
        outcomes=[out_prefer_not],
    )
    assert {m.definition.milestone_id: m for m in ms_pna}["first_voluntary_reflection"].qualified is False

    # Completed goal without completedAt must not infer completion from updatedAt; UTC fallback is flagged.
    from app.domain.style_unified_intelligence import build_weekly_review, parse_review_timezone_with_source
    tz_fb, is_fb = parse_review_timezone_with_source(None, {})
    assert tz_fb.key == "UTC" and is_fb is True
    rev_no_ts = build_weekly_review(
        now_utc=now,
        review_tz=tz_fb,
        week_offset=0,
        raw_goals=[{"goalId": "g-no-ts", "status": "completed", "updatedAt": now.isoformat()}],
        tasks=[],
        routines=[],
        check_ins=[],
        challenges=[],
        actions=[act],
        outcomes=[out_prefer_not],
        timezone_is_fallback=is_fb,
    )
    m_map = {m.metric_key: m for m in rev_no_ts.metrics}
    assert m_map["goals_achieved"].count == 0
    assert m_map["outcome_reflections_reported"].count == 0
    assert rev_no_ts.timezone_is_fallback is True
    assert any("UTC as a fallback" in lim for lim in rev_no_ts.limitations)
    assert any("completion timestamp" in lim for lim in rev_no_ts.limitations)


def test_mounted_fastapi_unified_and_weekly_review_postgresql(db) -> None:
    from app.api.deps import get_current_user_id
    from app.application.style_actions_outcomes import StyleActionOutcomeService
    from app.application.style_progress import StyleProgressService
    from app.infrastructure.db.models import UserState, Users
    from app.infrastructure.db.repositories import (
        StyleOutcomeRepositorySQL,
        StylePreparationTaskRepositorySQL,
        StyleRealWorldActionRepositorySQL,
        UserStateRepositorySQL,
    )
    from app.infrastructure.db.session import get_db
    from app.main import app

    owner_id = uuid4()
    with db() as s:
        s.add(
            Users(
                id=owner_id,
                auth_provider="email",
                auth_subject=f"h055e-{owner_id}@example.com",
                password_hash="not-a-real-hash",
                display_name="H05.5-E Test User",
            )
        )
        s.flush()
        s.add(UserState(user_id=owner_id, style_profile={}, preferences={}, flags={}, version=1))
        s.commit()

    with db() as s:
        us = UserStateRepositorySQL(s)
        prof = us.get_profile(user_id=owner_id)
        sp = StyleProgressService(user_state=us, tasks=StylePreparationTaskRepositorySQL(s))
        _, goal_item = sp.create_goal(
            user_id=owner_id,
            expected_version=prof.version,
            fields={"category": "hairstyle", "desiredOutcome": "Low fade"},
        )
        gid = UUID(str(goal_item.goal["goalId"]))
        sp.create_task(user_id=owner_id, goal_id=gid, title="Pick reference photo")
        ao = StyleActionOutcomeService(
            actions=StyleRealWorldActionRepositorySQL(s),
            outcomes=StyleOutcomeRepositorySQL(s),
            user_state=us,
        )
        ao.report_action(
            user_id=owner_id,
            action_type="received_haircut",
            title="Got low fade",
            explicitly_confirmed=True,
            date_precision="unknown",
            goal_id=gid,
        )
        s.commit()

    # Unauthenticated check
    client_noauth = TestClient(app)
    assert client_noauth.get("/v1/style-progress/unified").status_code == 401
    assert client_noauth.get("/v1/style-progress/weekly-review").status_code == 401

    def _override_db():
        with db() as s:
            yield s

    app.dependency_overrides[get_db] = _override_db
    app.dependency_overrides[get_current_user_id] = lambda: owner_id
    try:
        client = TestClient(app)
        res = client.get("/v1/style-progress/unified")
        assert res.status_code == 200, res.text
        body = res.json()
        assert body["dataStatus"] == "available"
        assert body["measures"]["activeGoals"] == 1
        assert body["measures"]["prepTasksTotal"] == 1
        assert body["measures"]["reportedActionsActive"] == 1
        assert body["roadmap"]["currentFocusGoalId"] == str(gid)
        assert body["weeklyReview"]["isCurrentWeek"] is True
        assert body["weeklyReview"]["reflection"]["persistenceAvailable"] is False
        qualified_ids = {m["milestoneId"] for m in body["milestones"] if m["qualified"]}
        assert "first_explicit_goal" in qualified_ids
        assert "first_reported_action" in qualified_ids

        bad_tz = client.get("/v1/style-progress/weekly-review?timezone=Not/A_Zone")
        assert bad_tz.status_code == 422
    finally:
        app.dependency_overrides.clear()


def test_growth_metrics_domains_and_achievements_reconcile_with_withdrawal() -> None:
    from app.domain.style_unified_intelligence import build_style_growth

    uid = uuid4()
    gid = uuid4()
    aid = uuid4()
    now = datetime(2026, 12, 15, 12, 0, tzinfo=timezone.utc)
    act = StyleRealWorldActionRecord(
        id=aid,
        user_id=uid,
        goal_id=gid,
        challenge_id=None,
        decision_id=None,
        linked_resource_id=None,
        linked_resource_type=None,
        linked_resource_revision=None,
        action_type="wore_selected_outfit",
        title="Wore it",
        occurred_on=None,
        date_precision="unknown",
        approximate_period=None,
        explicitly_confirmed=True,
        source="customer_reported",
        lifecycle_state="active",
        correction_reason=None,
        recorded_at=now,
        corrected_at=None,
        withdrawn_at=None,
        version=1,
        idempotency_key=None,
        created_at=now,
        updated_at=now,
    )
    positive = StyleOutcomeRecordData(
        id=uuid4(),
        user_id=uid,
        action_id=aid,
        outcome="satisfied",
        feedback_note="Felt good",
        purpose="personal_progress_reflection",
        provenance="customer_reported",
        lifecycle_state="active",
        correction_reason=None,
        recorded_at=now,
        corrected_at=None,
        withdrawn_at=None,
        version=1,
        idempotency_key=None,
        created_at=now,
        updated_at=now,
    )
    goals = [
        {
            "goalId": str(gid),
            "status": "completed",
            "completedAt": now.isoformat(),
        }
    ]

    growth = build_style_growth(
        raw_goals=goals,
        tasks=[],
        routines=[],
        check_ins=[],
        challenges=[],
        actions=[act],
        outcomes=[positive],
        wardrobe_count=5,
        saved_outfit_count=2,
    )
    metrics = {m.metric_key: m for m in growth.metrics}
    assert metrics["looks_tried"].count == 1
    assert metrics["goals_completed"].count == 1
    assert metrics["outfits_created"].count == 2 and metrics["outfits_created"].available
    assert metrics["positive_outcomes"].count == 1
    assert len(growth.domains) == 8
    achievements = {a.achievement_id: a for a in growth.achievements}
    assert len(achievements) == 6
    for key in (
        "first_appearance_decision",
        "first_look_tried",
        "wardrobe_explorer",
        "personal_style_discovery",
        "goal_completed",
    ):
        assert achievements[key].qualified, key

    # An unavailable outfit source is reported honestly, never as zero evidence.
    no_outfits = build_style_growth(
        raw_goals=goals,
        tasks=[],
        routines=[],
        check_ins=[],
        challenges=[],
        actions=[act],
        outcomes=[positive],
        wardrobe_count=0,
        saved_outfit_count=None,
    )
    outfit_metric = {m.metric_key: m for m in no_outfits.metrics}["outfits_created"]
    assert outfit_metric.available is False and outfit_metric.count == 0

    # Withdrawing the supporting records removes the achievements.
    withdrawn_act = StyleRealWorldActionRecord(
        **{**act.__dict__, "lifecycle_state": "withdrawn"}
    )
    reconciled = build_style_growth(
        raw_goals=[{"goalId": str(gid), "status": "cancelled"}],
        tasks=[],
        routines=[],
        check_ins=[],
        challenges=[],
        actions=[withdrawn_act],
        outcomes=[positive],
        wardrobe_count=0,
        saved_outfit_count=0,
    )
    reconciled_metrics = {m.metric_key: m for m in reconciled.metrics}
    assert reconciled_metrics["looks_tried"].count == 0
    assert reconciled_metrics["positive_outcomes"].count == 0
    reconciled_achievements = {a.achievement_id: a for a in reconciled.achievements}
    assert reconciled_achievements["first_look_tried"].qualified is False
    assert reconciled_achievements["goal_completed"].qualified is False
    assert reconciled_achievements["personal_style_discovery"].qualified is False
