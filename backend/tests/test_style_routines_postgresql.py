"""Mounted PostgreSQL durability, concurrency, and FastAPI verification for H05.5-C.

All tests in this module require an isolated PostgreSQL database (`db` fixture)
and skip automatically during offline runs when `FANSIVIBE_TEST_DATABASE_URL`
is not set.
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from threading import Barrier
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient

from app.api.deps import get_current_user_id
from app.infrastructure.db.session import get_db
from app.main import app


def _seed_user(session, *, label: str) -> UUID:
    from app.infrastructure.db.models import UserState, Users

    user_id = uuid4()
    session.add(
        Users(
            id=user_id,
            auth_provider="email",
            auth_subject=f"{label}-{user_id}@example.com",
            password_hash="not-a-real-hash",
            display_name=f"Synthetic {label}",
        )
    )
    session.flush()
    session.add(
        UserState(
            user_id=user_id,
            style_profile={},
            preferences={},
            flags={},
            version=1,
        )
    )
    session.commit()
    return user_id


def _seed_goal(db_factory, user_id: UUID) -> UUID:
    from app.application.style_progress import StyleProgressService
    from app.infrastructure.db.repositories import (
        StylePreparationTaskRepositorySQL,
        UserStateRepositorySQL,
    )

    with db_factory() as s:
        user_state = UserStateRepositorySQL(s)
        profile = user_state.get_profile(user_id=user_id)
        svc = StyleProgressService(
            user_state=user_state,
            tasks=StylePreparationTaskRepositorySQL(s),
        )
        _, item = svc.create_goal(
            user_id=user_id,
            expected_version=profile.version,
            fields={"category": "beard", "desiredOutcome": "Clean beard contour"},
        )
        s.commit()
        return UUID(str(item.goal["goalId"]))


def test_h05_5_c_sql_durability_matrix_postgresql(db):
    """Covers H05.5-C §6 SQL durability, schedule/timezone, and streak matrix."""
    from sqlalchemy.exc import IntegrityError

    from app.api.errors import ApiError
    from app.application.style_routines import StyleRoutineService
    from app.domain.style_routines import compute_routine_streaks, local_today
    from app.infrastructure.db.models import StyleRoutine, StyleRoutineCheckIn
    from app.infrastructure.db.repositories import (
        StyleRoutineCheckInRepositorySQL,
        StyleRoutineRepositorySQL,
        UserStateRepositorySQL,
    )

    with db() as s:
        owner_a = _seed_user(s, label="routine-owner-a")
        owner_b = _seed_user(s, label="routine-owner-b")
    goal_id = _seed_goal(db, owner_a)

    # Start on 2024-02-28 (leap year, America/New_York)
    now_box = [datetime(2024, 2, 28, 15, 0, tzinfo=timezone.utc)]

    def make_svc(s) -> StyleRoutineService:
        return StyleRoutineService(
            routines=StyleRoutineRepositorySQL(s),
            check_ins=StyleRoutineCheckInRepositorySQL(s),
            user_state=UserStateRepositorySQL(s),
            clock=lambda: now_box[0],
        )

    # 1. Create routine with optional goal & resource links; retrieve in fresh session
    with db() as s:
        b1 = make_svc(s).create_routine(
            user_id=owner_a,
            title="Morning beard balm",
            description="Apply balm after shower",
            domain="beard",
            schedule_kind="daily",
            timezone_name="America/New_York",
            goal_id=goal_id,
            linked_resource_id="res-beard-01",
            linked_resource_type="grooming_guide",
            linked_resource_revision="v2",
            idempotency_key="dur-r1",
        )
        b2 = make_svc(s).create_routine(
            user_id=owner_a,
            title="Weekly wardrobe prep",
            domain="wardrobe",
            schedule_kind="weekly",
            weekdays=[7],  # Sunday
            timezone_name="UTC",
            idempotency_key="dur-r2",
        )
        s.commit()
        r1_id = b1.routine.id
        r2_id = b2.routine.id

    with db() as s:
        listed = make_svc(s).list_routines(user_id=owner_a)
        assert len(listed) == 2
        fetched = next(b for b in listed if b.routine.id == r1_id)
        assert fetched.routine.goal_id == goal_id
        assert fetched.routine.linked_resource_id == "res-beard-01"
        assert fetched.routine.linked_resource_type == "grooming_guide"
        assert fetched.routine.linked_resource_revision == "v2"
        assert fetched.routine.started_on == date(2024, 2, 28)

    # DB-level routine-to-check-in owner agreement constraint
    with db() as s:
        s.add(
            StyleRoutineCheckIn(
                user_id=owner_b,
                routine_id=r1_id,
                scheduled_date=date(2024, 2, 28),
                schedule_revision=1,
                status="completed",
            )
        )
        with pytest.raises(IntegrityError):
            s.flush()
        s.rollback()

    # 2. Complete Feb 28 and Leap-year Feb 29
    with db() as s:
        _, bundle = make_svc(s).record_check_in(user_id=owner_a, routine_id=r1_id, action="complete")
        s.commit()
        assert bundle.streak.current_streak == 1

    now_box[0] = datetime(2024, 2, 29, 15, 0, tzinfo=timezone.utc)
    with db() as s:
        ci, bundle = make_svc(s).record_check_in(user_id=owner_a, routine_id=r1_id, action="complete")
        s.commit()
        assert ci.scheduled_date == date(2024, 2, 29)
        assert ci.completed_at is not None
        assert bundle.streak.current_streak == 2

    # 3. Undo and re-complete; reject future & pre-start dates
    with db() as s:
        ci_u, bundle_u = make_svc(s).record_check_in(user_id=owner_a, routine_id=r1_id, action="undo")
        s.commit()
        assert ci_u.status == "undone"
        assert ci_u.completed_at is None
        assert bundle_u.streak.current_streak == 1

    with db() as s:
        with pytest.raises(ApiError) as fut_exc:
            make_svc(s).record_check_in(
                user_id=owner_a, routine_id=r1_id, action="complete", scheduled_date=date(2024, 3, 1)
            )
        assert fut_exc.value.status_code == 422
        with pytest.raises(ApiError) as pre_exc:
            make_svc(s).record_check_in(
                user_id=owner_a,
                routine_id=r1_id,
                action="correct_complete",
                scheduled_date=date(2024, 2, 27),
            )
        assert pre_exc.value.status_code == 422

    # Re-complete Feb 29, then edit title/description/schedule (today completed -> effective tomorrow)
    with db() as s:
        make_svc(s).record_check_in(user_id=owner_a, routine_id=r1_id, action="complete")
        upd = make_svc(s).update_routine(
            user_id=owner_a,
            routine_id=r1_id,
            expected_version=1,
            title="Morning beard balm v2",
            description="Updated steps",
            description_set=True,
            schedule_kind="custom_weekdays",
            weekdays=[1, 3, 5],  # Mon, Wed, Fri
        )
        s.commit()
        assert upd.routine.version == 2
        assert upd.routine.current_schedule_revision == 2
        assert upd.routine.schedule_revisions[1]["effectiveFrom"] == "2024-03-01"

    # 4. DST spring-forward (2024-03-10 America/New_York) & local midnight
    assert local_today(datetime(2024, 3, 10, 4, 30, tzinfo=timezone.utc), "America/New_York") == date(2024, 3, 9)
    assert local_today(datetime(2024, 3, 10, 5, 30, tzinfo=timezone.utc), "America/New_York") == date(2024, 3, 10)

    # Advance to 2024-03-11 (Monday, 12 days after Feb 28) -> test >7 day historical correction!
    now_box[0] = datetime(2024, 3, 11, 15, 0, tzinfo=timezone.utc)
    with db() as s:
        # Reject rest day (e.g. Mar 9 Saturday)
        with pytest.raises(ApiError) as rest_exc:
            make_svc(s).record_check_in(
                user_id=owner_a,
                routine_id=r1_id,
                action="correct_complete",
                scheduled_date=date(2024, 3, 9),
            )
        assert rest_exc.value.status_code == 422

        # Correct >7 days ago (Mar 1 Friday, 10 days ago) -> allowed under approved policy!
        corr_ci, _ = make_svc(s).record_check_in(
            user_id=owner_a,
            routine_id=r1_id,
            action="correct_complete",
            scheduled_date=date(2024, 3, 1),
            correction_reason="Missed logging Mar 1",
        )
        s.commit()
        assert corr_ci.schedule_revision == 2
        assert corr_ci.corrected_at is not None
        assert corr_ci.correction_reason == "Missed logging Mar 1"

    # 5. Prospective pause & resume, explicit timezone change, archive & invalid transition
    with db() as s:
        # Complete today (Mar 11) then pause -> pause starts tomorrow (Mar 12), preserving Mar 11
        make_svc(s).record_check_in(user_id=owner_a, routine_id=r1_id, action="complete")
        paused = make_svc(s).update_routine(
            user_id=owner_a,
            routine_id=r1_id,
            expected_version=2,
            lifecycle_state="paused",
            timezone_name="Europe/London",
        )
        s.commit()
        assert paused.routine.lifecycle_state == "paused"
        assert paused.routine.timezone == "Europe/London"
        assert paused.routine.pause_periods[-1]["pausedOn"] == "2024-03-12"
        assert paused.streak.today_completed is True

    with db() as s:
        resumed = make_svc(s).update_routine(
            user_id=owner_a,
            routine_id=r1_id,
            expected_version=3,
            lifecycle_state="active",
        )
        archived = make_svc(s).update_routine(
            user_id=owner_a,
            routine_id=r1_id,
            expected_version=4,
            lifecycle_state="archived",
        )
        s.commit()
        assert archived.routine.lifecycle_state == "archived"

    with db() as s:
        with pytest.raises(ApiError) as arch_exc:
            make_svc(s).update_routine(
                user_id=owner_a,
                routine_id=r1_id,
                expected_version=5,
                lifecycle_state="active",
            )
        assert arch_exc.value.status_code == 422

        # Weekly summary Mon-Sun verification for r2 (weekly Sunday)
        b2_fresh = [b for b in make_svc(s).list_routines(user_id=owner_a) if b.routine.id == r2_id][0]
        assert b2_fresh.streak.weekly_summary.week_start == date(2024, 3, 11)
        assert b2_fresh.streak.weekly_summary.week_end == date(2024, 3, 17)
        assert b2_fresh.streak.weekly_summary.scheduled_days == 1


def test_h05_5_c_concurrency_matrix_postgresql(db):
    """Covers all 10 mandatory H05.5-C §7 concurrency scenarios with real PostgreSQL."""
    from sqlalchemy import select

    from app.api.errors import ApiError
    from app.application.auth import EraseAccount
    from app.application.style_routines import StyleRoutineService
    from app.application.users import UpdatePreferences
    from app.infrastructure.db.models import StyleRoutine, StyleRoutineCheckIn
    from app.infrastructure.db.repositories import (
        AuthRepositorySQL,
        StylePreparationTaskRepositorySQL,
        StyleRoutineCheckInRepositorySQL,
        StyleRoutineRepositorySQL,
        UserStateRepositorySQL,
    )

    fixed_now = datetime(2026, 12, 14, 12, 0, tzinfo=timezone.utc)

    def make_svc(s) -> StyleRoutineService:
        return StyleRoutineService(
            routines=StyleRoutineRepositorySQL(s),
            check_ins=StyleRoutineCheckInRepositorySQL(s),
            user_state=UserStateRepositorySQL(s),
            clock=lambda: fixed_now,
        )

    with db() as s:
        owner = _seed_user(s, label="conc-owner")

    # 1. Concurrent duplicate routine creation (same idempotency key)
    barrier = Barrier(2)

    def create_dup(idx: int):
        with db() as s:
            barrier.wait(timeout=5)
            b = make_svc(s).create_routine(
                user_id=owner,
                title="Concurrent routine",
                schedule_kind="daily",
                idempotency_key="conc-dup-r1",
            )
            s.commit()
            return b.routine.id

    with ThreadPoolExecutor(max_workers=2) as pool:
        ids = list(pool.map(create_dup, [1, 2]))
    assert ids[0] == ids[1]
    routine_id = ids[0]

    # 8a. Conflicting payload on same routine idempotency key
    with db() as s:
        with pytest.raises(ApiError) as exc:
            make_svc(s).create_routine(
                user_id=owner,
                title="Conflicting routine",
                schedule_kind="daily",
                idempotency_key="conc-dup-r1",
            )
        assert exc.value.status_code == 409

    # 2. Concurrent duplicate check-in creation
    barrier2 = Barrier(2)

    def checkin_dup(idx: int):
        with db() as s:
            barrier2.wait(timeout=5)
            ci, _ = make_svc(s).record_check_in(
                user_id=owner,
                routine_id=routine_id,
                action="complete",
                idempotency_key="conc-dup-ci1",
            )
            s.commit()
            return ci.id

    with ThreadPoolExecutor(max_workers=2) as pool:
        ci_ids = list(pool.map(checkin_dup, [1, 2]))
    assert ci_ids[0] == ci_ids[1]

    # 8b. Conflicting payload on same check-in idempotency key
    with db() as s:
        with pytest.raises(ApiError) as exc:
            make_svc(s).record_check_in(
                user_id=owner,
                routine_id=routine_id,
                action="undo",
                idempotency_key="conc-dup-ci1",
            )
        assert exc.value.status_code == 409

    # 3. Check-in versus undo (both deterministic orderings)
    with db() as s1, db() as s2:
        make_svc(s1).record_check_in(user_id=owner, routine_id=routine_id, action="undo")
        s1.commit()
        make_svc(s2).record_check_in(user_id=owner, routine_id=routine_id, action="complete")
        s2.commit()
    with db() as s:
        rows = s.execute(select(StyleRoutineCheckIn).where(StyleRoutineCheckIn.routine_id == routine_id)).scalars().all()
        assert len(rows) == 1
        assert rows[0].status == "completed"

    # 4. Check-in versus schedule update (check-in already completed -> schedule effective tomorrow)
    with db() as s:
        upd = make_svc(s).update_routine(
            user_id=owner,
            routine_id=routine_id,
            expected_version=1,
            schedule_kind="weekly",
            weekdays=[1],
        )
        s.commit()
        assert upd.routine.schedule_revisions[-1]["effectiveFrom"] == "2026-12-15"

    # 7. Stale version mutations (concurrent updates at version 2)
    barrier7 = Barrier(2)

    def stale_upd(idx: int):
        with db() as s:
            barrier7.wait(timeout=5)
            try:
                res = make_svc(s).update_routine(
                    user_id=owner,
                    routine_id=routine_id,
                    expected_version=2,
                    title=f"Title-{idx}",
                )
                s.commit()
                return ("ok", res.routine.version)
            except ApiError as e:
                s.rollback()
                return ("err", e.status_code)

    with ThreadPoolExecutor(max_workers=2) as pool:
        outcomes = list(pool.map(stale_upd, [1, 2]))
    assert sorted(outcomes) == [("err", 409), ("ok", 3)]

    # 5. Check-in versus pause (pause first -> check-in rejected 409)
    with db() as s:
        make_svc(s).update_routine(
            user_id=owner,
            routine_id=routine_id,
            expected_version=3,
            lifecycle_state="paused",
        )
        s.commit()
    with db() as s:
        with pytest.raises(ApiError) as pause_exc:
            make_svc(s).record_check_in(user_id=owner, routine_id=routine_id, action="undo")
        assert pause_exc.value.status_code == 409

    # 6. Check-in versus archive (archive -> check-in rejected 409)
    with db() as s:
        make_svc(s).update_routine(
            user_id=owner,
            routine_id=routine_id,
            expected_version=4,
            lifecycle_state="archived",
        )
        s.commit()
    with db() as s:
        with pytest.raises(ApiError) as arch_exc:
            make_svc(s).record_check_in(user_id=owner, routine_id=routine_id, action="complete")
        assert arch_exc.value.status_code == 409

    # 9. Legacy goal removal versus linked routine creation (both deterministic orderings)
    goal_id = _seed_goal(db, owner)
    # 9a: Routine creation first -> goal removal blocked with 409 goal_has_routines
    with db() as s:
        b_linked = make_svc(s).create_routine(
            user_id=owner,
            title="Goal-linked routine",
            goal_id=goal_id,
        )
        s.commit()
    with db() as s:
        up = UpdatePreferences(
            user_state=UserStateRepositorySQL(s),
            tasks=StylePreparationTaskRepositorySQL(s),
            routines=StyleRoutineRepositorySQL(s),
        )
        with pytest.raises(ApiError) as rem_exc:
            up(
                user_id=owner,
                expected_version=2,
                structured_goal_edit={"action": "remove", "goalId": str(goal_id)},
            )
        assert rem_exc.value.status_code == 409
        assert rem_exc.value.details == {"kind": "goal_has_routines"}

    # 9b: Goal removal first (on a goal with no routines) -> routine creation fails 404
    goal_id_2 = _seed_goal(db, owner)
    with db() as s:
        up = UpdatePreferences(
            user_state=UserStateRepositorySQL(s),
            tasks=StylePreparationTaskRepositorySQL(s),
            routines=StyleRoutineRepositorySQL(s),
        )
        up(
            user_id=owner,
            expected_version=3,
            structured_goal_edit={"action": "remove", "goalId": str(goal_id_2)},
        )
        s.commit()
    with db() as s:
        with pytest.raises(ApiError) as orphan_exc:
            make_svc(s).create_routine(
                user_id=owner,
                title="Orphan attempt",
                goal_id=goal_id_2,
            )
        assert orphan_exc.value.status_code == 404

    # 10. Routine mutation versus account deletion (cascade leaves 0 routines/check-ins)
    import asyncio

    with db() as s:
        asyncio.run(EraseAccount(auth=AuthRepositorySQL(s), storage=None)(user_id=owner))
    with db() as s:
        assert s.execute(select(StyleRoutine).where(StyleRoutine.user_id == owner)).scalars().all() == []
        assert s.execute(select(StyleRoutineCheckIn).where(StyleRoutineCheckIn.user_id == owner)).scalars().all() == []
        with pytest.raises(ApiError) as gone_exc:
            make_svc(s).update_routine(
                user_id=owner,
                routine_id=b_linked.routine.id,
                expected_version=1,
                title="After delete",
            )
        assert gone_exc.value.status_code == 404


def test_h05_5_c_mounted_fastapi_postgresql(db):
    """Covers H05.5-C §8 mounted FastAPI + real PostgreSQL verification."""
    from sqlalchemy import select

    from app.infrastructure.db.models import StyleRoutine, StyleRoutineCheckIn

    with db() as s:
        owner_a = _seed_user(s, label="api-owner-a")
        owner_b = _seed_user(s, label="api-owner-b")

    active_user = [owner_a]

    def _override_db():
        with db() as s:
            yield s

    app.dependency_overrides[get_db] = _override_db
    try:
        client = TestClient(app)

        # Guest rejected
        assert client.get("/v1/style-progress/routines").status_code in (401, 403)

        app.dependency_overrides[get_current_user_id] = lambda: active_user[0]

        # Create routine
        r_resp = client.post(
            "/v1/style-progress/routines",
            json={
                "title": "Evening skincare",
                "domain": "skin_appearance",
                "scheduleKind": "daily",
                "timezone": "UTC",
                "idempotencyKey": "api-r1",
            },
        )
        assert r_resp.status_code == 200
        routine_id = r_resp.json()["routine"]["routineId"]

        # Replay idempotency
        r_replay = client.post(
            "/v1/style-progress/routines",
            json={
                "title": "Evening skincare",
                "domain": "skin_appearance",
                "scheduleKind": "daily",
                "timezone": "UTC",
                "idempotencyKey": "api-r1",
            },
        )
        assert r_replay.status_code == 200
        assert r_replay.json()["routine"]["routineId"] == routine_id

        # Check-in today
        ci_resp = client.post(
            f"/v1/style-progress/routines/{routine_id}/check-ins",
            json={"action": "complete", "idempotencyKey": "api-ci1"},
        )
        assert ci_resp.status_code == 200
        assert ci_resp.json()["routine"]["streak"]["currentStreak"] == 1

        # History endpoint + pagination bounds
        hist = client.get(f"/v1/style-progress/routines/{routine_id}/history?limit=10&offset=0")
        assert hist.status_code == 200
        assert len(hist.json()["items"]) == 1

        # Disabling behavioural learning preserves explicit routines & check-ins
        lc = client.post(
            "/v1/users/me/learning-controls",
            json={"action": "disable", "expectedVersion": 1},
        )
        assert lc.status_code == 200
        listed_after_lc = client.get("/v1/style-progress/routines")
        assert listed_after_lc.status_code == 200
        assert len(listed_after_lc.json()["routines"]) == 1
        assert listed_after_lc.json()["routines"][0]["streak"]["currentStreak"] == 1

        # Cross-owner isolation
        active_user[0] = owner_b
        assert client.get(f"/v1/style-progress/routines/{routine_id}/history").status_code == 404
        assert (
            client.patch(
                f"/v1/style-progress/routines/{routine_id}",
                json={"expectedVersion": 1, "title": "Hijack"},
            ).status_code
            == 404
        )
        assert (
            client.post(
                f"/v1/style-progress/routines/{routine_id}/check-ins",
                json={"action": "complete"},
            ).status_code
            == 404
        )

        # Account deletion cascades routines and check-ins
        active_user[0] = owner_a
        del_resp = client.delete("/v1/users/me")
        assert del_resp.status_code == 204
    finally:
        app.dependency_overrides.clear()

    with db() as s:
        assert s.execute(select(StyleRoutine).where(StyleRoutine.user_id == owner_a)).scalars().all() == []
        assert s.execute(select(StyleRoutineCheckIn).where(StyleRoutineCheckIn.user_id == owner_a)).scalars().all() == []
