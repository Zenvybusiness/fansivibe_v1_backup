"""Mounted PostgreSQL persistence, concurrency, and API verification for H05.5-V.

All tests in this module require an isolated PostgreSQL database (`db` fixture)
and are skipped automatically during offline runs when `FANSIVIBE_TEST_DATABASE_URL`
is not set.
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from threading import Barrier, Event
from uuid import UUID, uuid4

import pytest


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


def test_h05_5_v_sql_durability_matrix_postgresql(db):
    """Covers H05.5-V §5 items 1-11, 13-14, 16-20 against real PostgreSQL."""
    from app.api.errors import ApiError
    from app.application.learning_controls import update_learning_controls
    from app.application.style_progress import StyleProgressService
    from app.application.users import UpdatePreferences
    from app.infrastructure.db.models import StylePreparationTask, UserState, Users
    from app.infrastructure.db.repositories import (
        StylePreparationTaskRepositorySQL,
        UserStateRepositorySQL,
    )

    with db() as s:
        owner_a = _seed_user(s, label="owner-a")
        owner_b = _seed_user(s, label="owner-b")

    # 1. Goal creation and fresh-session retrieval
    with db() as s:
        sp = StyleProgressService(
            user_state=UserStateRepositorySQL(s),
            tasks=StylePreparationTaskRepositorySQL(s),
        )
        v, g1_res = sp.create_goal(
            user_id=owner_a,
            expected_version=1,
            fields={"category": "hair", "desiredOutcome": "Textured crop", "priority": "medium", "priorityRank": 2},
            idempotency_key="sql-goal-1",
        )
        g1_id = UUID(g1_res.goal["goalId"])
        assert v == 2

    with db() as s_fresh:
        snap = StyleProgressService(
            user_state=UserStateRepositorySQL(s_fresh),
            tasks=StylePreparationTaskRepositorySQL(s_fresh),
        ).get_snapshot(user_id=owner_a)
        assert snap.profile_version == 2
        assert len(snap.goals) == 1
        assert snap.goals[0].goal["desiredOutcome"] == "Textured crop"

    # 2 & 3. Multiple independent goals, editing and prioritization
    with db() as s:
        sp = StyleProgressService(
            user_state=UserStateRepositorySQL(s),
            tasks=StylePreparationTaskRepositorySQL(s),
        )
        v, g2_res = sp.create_goal(
            user_id=owner_a,
            expected_version=2,
            fields={"category": "occasion", "desiredOutcome": "Wedding guest look", "priority": "high", "priorityRank": 1},
        )
        g2_id = UUID(g2_res.goal["goalId"])
        v, edited = sp.update_goal(
            user_id=owner_a,
            goal_id=g1_id,
            expected_version=v,
            fields={"desiredOutcome": "Refined textured crop", "priorityRank": 3},
        )
        assert edited.goal["desiredOutcome"] == "Refined textured crop"

    with db() as s_fresh:
        snap = StyleProgressService(
            user_state=UserStateRepositorySQL(s_fresh),
            tasks=StylePreparationTaskRepositorySQL(s_fresh),
        ).get_snapshot(user_id=owner_a)
        assert [UUID(g.goal["goalId"]) for g in snap.goals] == [g2_id, g1_id]

    # 4. Pause, resume, cancellation and completion
    with db() as s:
        sp = StyleProgressService(
            user_state=UserStateRepositorySQL(s),
            tasks=StylePreparationTaskRepositorySQL(s),
        )
        for status in ("in_progress", "paused", "in_progress", "completed"):
            v, res = sp.update_goal(
                user_id=owner_a,
                goal_id=g1_id,
                expected_version=v,
                fields={"status": status},
            )
            assert res.goal["status"] == status
        v, cancel_res = sp.update_goal(
            user_id=owner_a,
            goal_id=g2_id,
            expected_version=v,
            fields={"status": "cancelled"},
        )
        assert cancel_res.goal["status"] == "cancelled"

    # 5, 6, 7, 8, 9. Task creation, persistence, completed_at, undo, derived progress
    with db() as s:
        sp = StyleProgressService(
            user_state=UserStateRepositorySQL(s),
            tasks=StylePreparationTaskRepositorySQL(s),
        )
        t1, _ = sp.create_task(
            user_id=owner_a,
            goal_id=g1_id,
            title="Book barber consultation",
            idempotency_key="sql-task-1",
        )
        t2, _ = sp.create_task(
            user_id=owner_a,
            goal_id=g1_id,
            title="Save reference photos",
            idempotency_key="sql-task-2",
        )
        s.commit()

    with db() as s_fresh:
        sp = StyleProgressService(
            user_state=UserStateRepositorySQL(s_fresh),
            tasks=StylePreparationTaskRepositorySQL(s_fresh),
        )
        t1_done, _ = sp.update_task(
            user_id=owner_a,
            task_id=t1.id,
            expected_version=1,
            is_completed=True,
        )
        s_fresh.commit()
        assert t1_done.is_completed is True
        assert t1_done.completed_at is not None
        assert t1_done.version == 2

        snap_mid = sp.get_snapshot(user_id=owner_a)
        g1_item = next(g for g in snap_mid.goals if UUID(g.goal["goalId"]) == g1_id)
        assert g1_item.preparation_progress.total_active_tasks == 2
        assert g1_item.preparation_progress.completed_tasks == 1
        assert g1_item.preparation_progress.ratio == pytest.approx(0.5)

        t1_undone, _ = sp.update_task(
            user_id=owner_a,
            task_id=t1.id,
            expected_version=2,
            is_completed=False,
        )
        s_fresh.commit()
        assert t1_undone.is_completed is False
        assert t1_undone.completed_at is None
        assert t1_undone.version == 3

        # 10 & 11. Duplicate idempotency-key replay & conflicting payload (on a fresh goal)
        v, g_idem_res = sp.create_goal(
            user_id=owner_a,
            expected_version=v,
            fields={"category": "wardrobe", "desiredOutcome": "Capsule baseline", "priority": "low", "priorityRank": 4},
            idempotency_key="sql-goal-idem",
        )
        g_idem_id = UUID(g_idem_res.goal["goalId"])
        replay_goal_v, replay_goal = sp.create_goal(
            user_id=owner_a,
            expected_version=v - 1,
            fields={"category": "wardrobe", "desiredOutcome": "Capsule baseline", "priority": "low", "priorityRank": 4},
            idempotency_key="sql-goal-idem",
        )
        assert UUID(replay_goal.goal["goalId"]) == g_idem_id
        assert replay_goal_v == v

        with pytest.raises(ApiError) as conflict_goal_exc:
            sp.create_goal(
                user_id=owner_a,
                expected_version=v,
                fields={"category": "wardrobe", "desiredOutcome": "Changed title"},
                idempotency_key="sql-goal-idem",
            )
        assert conflict_goal_exc.value.status_code == 409

        replay_task, _ = sp.create_task(
            user_id=owner_a,
            goal_id=g1_id,
            title="Book barber consultation",
            idempotency_key="sql-task-1",
        )
        assert replay_task.id == t1.id

        with pytest.raises(ApiError) as conflict_task_exc:
            sp.create_task(
                user_id=owner_a,
                goal_id=g1_id,
                title="Different task title",
                idempotency_key="sql-task-1",
            )
        assert conflict_task_exc.value.status_code == 409

        # 13 & 14. Stale goal & task version rejection
        with pytest.raises(ApiError) as stale_goal_exc:
            sp.update_goal(
                user_id=owner_a,
                goal_id=g1_id,
                expected_version=1,
                fields={"desiredOutcome": "Stale edit"},
            )
        assert stale_goal_exc.value.status_code == 409

        with pytest.raises(ApiError) as stale_task_exc:
            sp.update_task(
                user_id=owner_a,
                task_id=t1.id,
                expected_version=1,
                title="Stale task edit",
            )
        assert stale_task_exc.value.status_code == 409

        # 16 & 17. Cross-owner goal/task lookup & task creation rejection
        with pytest.raises(ApiError) as cross_goal_exc:
            sp.update_goal(
                user_id=owner_b,
                goal_id=g1_id,
                expected_version=1,
                fields={"desiredOutcome": "Hijack"},
            )
        assert cross_goal_exc.value.status_code == 404

        with pytest.raises(ApiError) as cross_task_update_exc:
            sp.update_task(
                user_id=owner_b,
                task_id=t1.id,
                expected_version=3,
                title="Hijack task",
            )
        assert cross_task_update_exc.value.status_code == 404

        with pytest.raises(ApiError) as cross_task_create_exc:
            sp.create_task(
                user_id=owner_b,
                goal_id=g1_id,
                title="Hijack create",
            )
        assert cross_task_create_exc.value.status_code == 404

    # 18. Legacy UpdatePreferences & new StyleProgressService compatibility
    with db() as s:
        up = UpdatePreferences(
            user_state=UserStateRepositorySQL(s),
            tasks=StylePreparationTaskRepositorySQL(s),
        )
        # Removing g1 fails with 409 because tasks exist
        with pytest.raises(ApiError) as blocked_remove:
            up(
                user_id=owner_a,
                expected_version=v,
                structured_goal_edit={"action": "remove", "goalId": str(g1_id)},
            )
        assert blocked_remove.value.status_code == 409

        # Removing g2 (no tasks) succeeds
        legacy_res = up(
            user_id=owner_a,
            expected_version=v,
            structured_goal_edit={"action": "remove", "goalId": str(g2_id)},
        )
        s.commit()
        v = legacy_res.version

    # 20. Learning opt-out preserves explicit goals and tasks
    with db() as s:
        update_learning_controls(
            UserStateRepositorySQL(s),
            owner=owner_a,
            expected_version=v,
            action="disable",
        )
        s.commit()

    with db() as s_fresh:
        snap_after_opt_out = StyleProgressService(
            user_state=UserStateRepositorySQL(s_fresh),
            tasks=StylePreparationTaskRepositorySQL(s_fresh),
        ).get_snapshot(user_id=owner_a)
        assert len(snap_after_opt_out.goals) == 2
        g1_after = next(g for g in snap_after_opt_out.goals if UUID(g.goal["goalId"]) == g1_id)
        assert len(g1_after.tasks) == 2

    # 19. Account deletion cascade removes user_state and style_preparation_tasks
    with db() as s:
        user_row = s.get(Users, owner_a)
        assert user_row is not None
        s.delete(user_row)
        s.commit()

    with db() as s_verify:
        assert s_verify.get(UserState, owner_a) is None
        remaining_tasks = (
            s_verify.query(StylePreparationTask)
            .filter(StylePreparationTask.user_id == owner_a)
            .all()
        )
        assert remaining_tasks == []


def test_h05_5_v_concurrent_duplicate_task_creation_and_mutation_postgresql(db):
    """Covers H05.5-V §5 items 12 (concurrent duplicate creation) and 15 (concurrent task mutation)."""
    from app.api.errors import ApiError
    from app.application.learning_controls import update_learning_controls
    from app.application.style_progress import StyleProgressService
    from app.infrastructure.db.repositories import (
        StylePreparationTaskRepositorySQL,
        UserStateRepositorySQL,
    )

    with db() as s:
        owner = _seed_user(s, label="conc-dup")
        sp = StyleProgressService(
            user_state=UserStateRepositorySQL(s),
            tasks=StylePreparationTaskRepositorySQL(s),
        )
        _, created = sp.create_goal(
            user_id=owner,
            expected_version=1,
            fields={"category": "wardrobe", "desiredOutcome": "Capsule audit"},
        )
        goal_id = UUID(created.goal["goalId"])

    # 12. Concurrent duplicate task creation with same idempotency_key
    b_create = Barrier(2)

    def _create_dup() -> UUID:
        with db() as s:
            b_create.wait(timeout=5)
            task, _ = StyleProgressService(
                user_state=UserStateRepositorySQL(s),
                tasks=StylePreparationTaskRepositorySQL(s),
            ).create_task(
                user_id=owner,
                goal_id=goal_id,
                title="Audit outerwear",
                idempotency_key="dup-task-key",
            )
            s.commit()
            return task.id

    with ThreadPoolExecutor(max_workers=2) as pool:
        f1 = pool.submit(_create_dup)
        f2 = pool.submit(_create_dup)
        id1 = f1.result(timeout=15)
        id2 = f2.result(timeout=15)

    assert id1 == id2
    with db() as s_verify:
        tasks = StylePreparationTaskRepositorySQL(s_verify).list_for_user(
            user_id=owner, goal_id=goal_id, include_archived=True
        )
        assert len(tasks) == 1

    # 15. Concurrent task mutation with same expected_version
    b_mut = Barrier(2)

    def _mutate_task(title: str) -> str:
        with db() as s:
            b_mut.wait(timeout=5)
            try:
                StyleProgressService(
                    user_state=UserStateRepositorySQL(s),
                    tasks=StylePreparationTaskRepositorySQL(s),
                ).update_task(
                    user_id=owner,
                    task_id=id1,
                    expected_version=1,
                    title=title,
                )
                s.commit()
                return "updated"
            except ApiError as exc:
                s.rollback()
                return f"rejected:{exc.status_code}"

    with ThreadPoolExecutor(max_workers=2) as pool:
        m1 = pool.submit(_mutate_task, "Winner A")
        m2 = pool.submit(_mutate_task, "Winner B")
        outcomes = sorted([m1.result(timeout=15), m2.result(timeout=15)])

    assert outcomes == ["rejected:409", "updated"]
    with db() as s_verify:
        tasks = StylePreparationTaskRepositorySQL(s_verify).list_for_user(
            user_id=owner, goal_id=goal_id, include_archived=True
        )
        assert len(tasks) == 1
        task = tasks[0]
        assert task.id == id1
        assert task.version == 2
        assert task.title in {"Winner A", "Winner B"}


def test_deterministic_both_concurrency_orderings_postgresql(db):
    """Covers H05.5-V §6 deterministic Goal-removal-first AND Task-creation-first orderings."""
    from app.api.errors import ApiError
    from app.application.learning_controls import update_learning_controls
    from app.application.style_progress import StyleProgressService
    from app.application.users import UpdatePreferences
    from app.domain.style_progress import find_goal_by_id
    from app.infrastructure.db.repositories import (
        StylePreparationTaskRepositorySQL,
        UserStateRepositorySQL,
    )

    # Ordering A: Goal-removal-first acquires UserState lock first -> Task creation gets 404, 0 tasks
    with db() as s:
        u1 = _seed_user(s, label="ord-a")
        v1, g1 = StyleProgressService(
            user_state=UserStateRepositorySQL(s),
            tasks=StylePreparationTaskRepositorySQL(s),
        ).create_goal(
            user_id=u1,
            expected_version=1,
            fields={"category": "hair", "desiredOutcome": "Ordering A"},
        )
        g1_id = UUID(g1.goal["goalId"])

    lock_acquired_a = Event()

    def _remove_first() -> tuple[str, int]:
        with db() as s:
            us_repo = UserStateRepositorySQL(s)
            orig_lock = us_repo.get_profile_for_update

            def _wrapped_lock(*, user_id: UUID):
                res = orig_lock(user_id=user_id)
                lock_acquired_a.set()
                return res

            us_repo.get_profile_for_update = _wrapped_lock  # type: ignore[method-assign]
            UpdatePreferences(
                user_state=us_repo,
                tasks=StylePreparationTaskRepositorySQL(s),
            )(
                user_id=u1,
                expected_version=v1,
                structured_goal_edit={"action": "remove", "goalId": str(g1_id)},
            )
            s.commit()
            return ("removed", 200)

    def _create_second() -> tuple[str, int]:
        assert lock_acquired_a.wait(timeout=5)
        with db() as s:
            try:
                StyleProgressService(
                    user_state=UserStateRepositorySQL(s),
                    tasks=StylePreparationTaskRepositorySQL(s),
                ).create_task(user_id=u1, goal_id=g1_id, title="Orphan attempt")
                s.commit()
                return ("created", 200)
            except ApiError as exc:
                s.rollback()
                return ("rejected", exc.status_code)

    with ThreadPoolExecutor(max_workers=2) as pool:
        fa1 = pool.submit(_remove_first)
        fa2 = pool.submit(_create_second)
        assert fa1.result(timeout=15) == ("removed", 200)
        assert fa2.result(timeout=15) == ("rejected", 404)

    with db() as s_verify:
        prof = UserStateRepositorySQL(s_verify).get_profile(user_id=u1)
        assert prof is not None
        assert find_goal_by_id(prof.preferences.get("structured_goals") or [], g1_id) is None
        assert StylePreparationTaskRepositorySQL(s_verify).list_for_user(
            user_id=u1, goal_id=g1_id, include_archived=True
        ) == []

    # Ordering B: Task-creation-first acquires UserState lock first -> Goal removal gets 409, goal intact, 1 task
    with db() as s:
        u2 = _seed_user(s, label="ord-b")
        v2, g2 = StyleProgressService(
            user_state=UserStateRepositorySQL(s),
            tasks=StylePreparationTaskRepositorySQL(s),
        ).create_goal(
            user_id=u2,
            expected_version=1,
            fields={"category": "hair", "desiredOutcome": "Ordering B"},
        )
        g2_id = UUID(g2.goal["goalId"])

    lock_acquired_b = Event()

    def _create_first() -> tuple[str, int]:
        with db() as s:
            us_repo = UserStateRepositorySQL(s)
            orig_lock = us_repo.get_profile_for_update

            def _wrapped_lock(*, user_id: UUID):
                res = orig_lock(user_id=user_id)
                lock_acquired_b.set()
                return res

            us_repo.get_profile_for_update = _wrapped_lock  # type: ignore[method-assign]
            StyleProgressService(
                user_state=us_repo,
                tasks=StylePreparationTaskRepositorySQL(s),
            ).create_task(user_id=u2, goal_id=g2_id, title="Legitimate task")
            s.commit()
            return ("created", 200)

    def _remove_second() -> tuple[str, int]:
        assert lock_acquired_b.wait(timeout=5)
        with db() as s:
            try:
                UpdatePreferences(
                    user_state=UserStateRepositorySQL(s),
                    tasks=StylePreparationTaskRepositorySQL(s),
                )(
                    user_id=u2,
                    expected_version=v2,
                    structured_goal_edit={"action": "remove", "goalId": str(g2_id)},
                )
                s.commit()
                return ("removed", 200)
            except ApiError as exc:
                s.rollback()
                return ("rejected", exc.status_code)

    with ThreadPoolExecutor(max_workers=2) as pool:
        fb1 = pool.submit(_create_first)
        fb2 = pool.submit(_remove_second)
        assert fb1.result(timeout=15) == ("created", 200)
        assert fb2.result(timeout=15) == ("rejected", 409)

    with db() as s_verify:
        prof = UserStateRepositorySQL(s_verify).get_profile(user_id=u2)
        assert prof is not None
        assert find_goal_by_id(prof.preferences.get("structured_goals") or [], g2_id) is not None
        tasks = StylePreparationTaskRepositorySQL(s_verify).list_for_user(
            user_id=u2, goal_id=g2_id, include_archived=True
        )
        assert len(tasks) == 1


def test_h05_5_v_mounted_fastapi_endpoints_postgresql(db):
    """Covers H05.5-V §7 mounted FastAPI + real PostgreSQL API contracts."""
    from fastapi.testclient import TestClient

    from app.api.deps import get_current_user_id
    from app.infrastructure.db.session import get_db
    from app.main import app

    with db() as s:
        owner_a = _seed_user(s, label="api-a")
        owner_b = _seed_user(s, label="api-b")

    def _override_db():
        with db() as s:
            yield s

    app.dependency_overrides[get_db] = _override_db

    # Unauthenticated request rejected
    client = TestClient(app)
    unauth = client.get("/v1/style-progress")
    assert unauth.status_code in (401, 403)

    # Authenticated as owner_a
    active_user = owner_a
    app.dependency_overrides[get_current_user_id] = lambda: active_user

    r_get0 = client.get("/v1/style-progress")
    assert r_get0.status_code == 200
    assert r_get0.json()["profileVersion"] == 1
    assert r_get0.json()["goals"] == []

    r_post_goal = client.post(
        "/v1/style-progress/goals",
        json={
            "expectedVersion": 1,
            "category": "wardrobe",
            "desiredOutcome": "Sharp blazer rotation",
            "priority": "high",
            "priorityRank": 1,
            "idempotencyKey": "api-goal-1",
        },
    )
    assert r_post_goal.status_code == 200
    g_id = r_post_goal.json()["goal"]["goalId"]
    v = r_post_goal.json()["profileVersion"]

    r_patch_goal = client.patch(
        f"/v1/style-progress/goals/{g_id}",
        json={"expectedVersion": v, "status": "in_progress"},
    )
    assert r_patch_goal.status_code == 200
    assert r_patch_goal.json()["goal"]["status"] == "in_progress"
    v = r_patch_goal.json()["profileVersion"]

    # Stale version conflict
    r_stale_goal = client.patch(
        f"/v1/style-progress/goals/{g_id}",
        json={"expectedVersion": 1, "status": "paused"},
    )
    assert r_stale_goal.status_code == 409

    r_post_task = client.post(
        f"/v1/style-progress/goals/{g_id}/tasks",
        json={"title": "Tailor navy blazer", "idempotencyKey": "api-task-1"},
    )
    assert r_post_task.status_code == 200
    t_id = r_post_task.json()["task"]["taskId"]

    r_patch_task = client.patch(
        f"/v1/style-progress/tasks/{t_id}",
        json={"expectedVersion": 1, "isCompleted": True},
    )
    assert r_patch_task.status_code == 200
    assert r_patch_task.json()["task"]["isCompleted"] is True
    assert r_patch_task.json()["task"]["completedAt"] is not None

    # Legacy PATCH /v1/users/me cannot remove goal with existing tasks
    r_legacy_blocked = client.patch(
        "/v1/users/me",
        json={
            "expectedVersion": v,
            "structuredGoalEdit": {"action": "remove", "goalId": g_id},
        },
    )
    assert r_legacy_blocked.status_code == 409

    # Legacy PATCH /v1/users/me can edit goal
    r_legacy_edit = client.patch(
        "/v1/users/me",
        json={
            "expectedVersion": v,
            "structuredGoalEdit": {
                "action": "edit",
                "goalId": g_id,
                "fields": {"desiredOutcome": "Sharp tailored blazer rotation"},
            },
        },
    )
    assert r_legacy_edit.status_code == 200

    # Cross-owner isolation as owner_b -> 404
    active_user = owner_b
    assert client.patch(
        f"/v1/style-progress/goals/{g_id}",
        json={"expectedVersion": v + 1, "status": "paused"},
    ).status_code == 404
    assert client.post(
        f"/v1/style-progress/goals/{g_id}/tasks",
        json={"title": "Cross owner task"},
    ).status_code == 404
    assert client.patch(
        f"/v1/style-progress/tasks/{t_id}",
        json={"expectedVersion": 2, "isCompleted": False},
    ).status_code == 404

    # Fresh retrieval as owner_a confirms persisted state
    active_user = owner_a
    r_get_final = client.get("/v1/style-progress")
    assert r_get_final.status_code == 200
    body = r_get_final.json()
    assert body["goals"][0]["desiredOutcome"] == "Sharp tailored blazer rotation"
    assert body["goals"][0]["preparationProgress"]["completedTasks"] == 1
    assert body["goals"][0]["tasks"][0]["isCompleted"] is True
