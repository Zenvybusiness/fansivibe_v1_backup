"""Backend tests for H05.5-A/B Style Progress (goals & preparation tasks)."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Optional
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient

from app.api.deps import get_current_user_id
from app.domain.ports.repositories import StylePreparationTaskRecord, UserProfileRecord
from app.infrastructure.db.session import get_db
from app.main import app


class _FakeSession:
    def __init__(self) -> None:
        self.commits = 0

    def commit(self) -> None:
        self.commits += 1

    def rollback(self) -> None:
        pass

    def execute(self, *args, **kwargs) -> None:
        return None


class _FakeUserStateRepo:
    def __init__(self, owners: dict[UUID, UserProfileRecord]) -> None:
        self._owners = owners

    def get_profile(self, *, user_id: UUID) -> Optional[UserProfileRecord]:
        return self._owners.get(user_id)

    def update_profile(
        self,
        *,
        user_id: UUID,
        style_profile: dict[str, Any],
        preferences: dict[str, Any],
        settings: dict[str, Any],
        expected_version: Optional[int] = None,
        current_appearance: Any = None,
    ) -> bool:
        current = self._owners.get(user_id)
        if current is None:
            return False
        if expected_version is not None and current.version != expected_version:
            return False
        new_prefs = {**current.preferences, **preferences}
        new_style = {**current.style_profile, **style_profile}
        new_settings = {**current.settings, **settings}
        self._owners[user_id] = UserProfileRecord(
            user_id=current.user_id,
            display_name=current.display_name,
            style_profile=new_style,
            preferences=new_prefs,
            settings=new_settings,
            flags=current.flags,
            version=current.version + 1,
        )
        return True


class _FakeTaskRepo:
    def __init__(self) -> None:
        self._tasks: dict[UUID, StylePreparationTaskRecord] = {}

    def list_for_user(
        self,
        *,
        user_id: UUID,
        goal_id: Optional[UUID] = None,
        include_archived: bool = False,
    ) -> list[StylePreparationTaskRecord]:
        items = [
            t
            for t in self._tasks.values()
            if t.user_id == user_id
            and (goal_id is None or t.goal_id == goal_id)
            and (include_archived or t.lifecycle_state == "active")
        ]
        items.sort(key=lambda t: (t.sort_order, t.created_at))
        return items

    def get_for_user(
        self,
        *,
        user_id: UUID,
        task_id: UUID,
    ) -> Optional[StylePreparationTaskRecord]:
        task = self._tasks.get(task_id)
        if task is None or task.user_id != user_id:
            return None
        return task

    def get_by_idempotency_key(
        self,
        *,
        user_id: UUID,
        idempotency_key: str,
    ) -> Optional[StylePreparationTaskRecord]:
        for task in self._tasks.values():
            if task.user_id == user_id and task.idempotency_key == idempotency_key:
                return task
        return None

    def create(
        self,
        *,
        user_id: UUID,
        goal_id: UUID,
        title: str,
        description: Optional[str],
        source: str,
        linked_resource_id: Optional[str],
        linked_resource_type: Optional[str],
        linked_resource_revision: Optional[str],
        sort_order: int,
        idempotency_key: Optional[str],
    ) -> StylePreparationTaskRecord:
        now = datetime.now(timezone.utc)
        rec = StylePreparationTaskRecord(
            id=uuid4(),
            user_id=user_id,
            goal_id=goal_id,
            title=title,
            description=description,
            lifecycle_state="active",
            is_completed=False,
            completed_at=None,
            source=source,
            linked_resource_id=linked_resource_id,
            linked_resource_type=linked_resource_type,
            linked_resource_revision=linked_resource_revision,
            sort_order=sort_order,
            version=1,
            idempotency_key=idempotency_key,
            created_at=now,
            updated_at=now,
        )
        self._tasks[rec.id] = rec
        return rec

    def update(
        self,
        *,
        user_id: UUID,
        task_id: UUID,
        expected_version: int,
        title: Optional[str] = None,
        description: Optional[str] = None,
        description_set: bool = False,
        lifecycle_state: Optional[str] = None,
        is_completed: Optional[bool] = None,
        completed_at: Optional[datetime] = None,
        completed_at_set: bool = False,
        sort_order: Optional[int] = None,
    ) -> Optional[StylePreparationTaskRecord]:
        cur = self._tasks.get(task_id)
        if cur is None or cur.user_id != user_id or cur.version != expected_version:
            return None
        updated = StylePreparationTaskRecord(
            id=cur.id,
            user_id=cur.user_id,
            goal_id=cur.goal_id,
            title=title if title is not None else cur.title,
            description=description if description_set else cur.description,
            lifecycle_state=lifecycle_state if lifecycle_state is not None else cur.lifecycle_state,
            is_completed=is_completed if is_completed is not None else cur.is_completed,
            completed_at=completed_at if completed_at_set else cur.completed_at,
            source=cur.source,
            linked_resource_id=cur.linked_resource_id,
            linked_resource_type=cur.linked_resource_type,
            linked_resource_revision=cur.linked_resource_revision,
            sort_order=sort_order if sort_order is not None else cur.sort_order,
            version=cur.version + 1,
            idempotency_key=cur.idempotency_key,
            created_at=cur.created_at,
            updated_at=datetime.now(timezone.utc),
        )
        self._tasks[task_id] = updated
        return updated


@pytest.fixture()
def style_progress_client(monkeypatch):
    owner_a = uuid4()
    owner_b = uuid4()
    owners = {
        owner_a: UserProfileRecord(
            user_id=owner_a,
            display_name="Owner A",
            style_profile={},
            preferences={},
            settings={},
            flags={},
            version=1,
        ),
        owner_b: UserProfileRecord(
            user_id=owner_b,
            display_name="Owner B",
            style_profile={},
            preferences={},
            settings={},
            flags={},
            version=1,
        ),
    }

    class _Identity:
        user = owner_a

    identity = _Identity()
    fake_db = _FakeSession()
    user_repo = _FakeUserStateRepo(owners)
    task_repo = _FakeTaskRepo()

    from app.api.routers import style_progress as sp_router
    from app.application.style_progress import StyleProgressService

    monkeypatch.setattr(
        sp_router,
        "_service",
        lambda _db: StyleProgressService(user_state=user_repo, tasks=task_repo),
    )

    app.dependency_overrides[get_current_user_id] = lambda: identity.user
    app.dependency_overrides[get_db] = lambda: fake_db
    try:
        with TestClient(app) as client:
            yield client, identity, owner_a, owner_b, owners, fake_db
    finally:
        app.dependency_overrides.clear()


def test_guest_access_requires_authentication():
    app.dependency_overrides.clear()
    with TestClient(app) as client:
        assert client.get("/v1/style-progress").status_code == 401
        assert client.post(
            "/v1/style-progress/goals",
            json={"expectedVersion": 1, "category": "hair", "desiredOutcome": "Test"},
        ).status_code == 401


def test_goal_lifecycle_priority_idempotency_and_stale_rejection(style_progress_client):
    client, _, _, _, _, _ = style_progress_client

    # Empty initial state
    snap = client.get("/v1/style-progress").json()
    assert snap["profileVersion"] == 1
    assert snap["goals"] == []

    # Create goal 1 with idempotency key
    create_res = client.post(
        "/v1/style-progress/goals",
        json={
            "expectedVersion": 1,
            "category": "hair",
            "desiredOutcome": "Find a textured crop",
            "priority": "medium",
            "priorityRank": 2,
            "idempotencyKey": "goal-key-1",
        },
    )
    assert create_res.status_code == 200, create_res.text
    g1 = create_res.json()["goal"]
    v = create_res.json()["profileVersion"]
    assert v == 2
    assert g1["status"] == "planned"
    assert g1["source"] == "user"
    assert g1["preparationProgress"]["totalActiveTasks"] == 0

    # Replay same idempotency key returns existing goal without duplicate
    replay_res = client.post(
        "/v1/style-progress/goals",
        json={
            "expectedVersion": 1,
            "category": "hair",
            "desiredOutcome": "Find a textured crop",
            "priority": "medium",
            "priorityRank": 2,
            "idempotencyKey": "goal-key-1",
        },
    )
    assert replay_res.status_code == 200
    assert replay_res.json()["goal"]["goalId"] == g1["goalId"]
    assert len(client.get("/v1/style-progress").json()["goals"]) == 1

    # Conflicting payload with same idempotency key -> 409
    conflict_res = client.post(
        "/v1/style-progress/goals",
        json={
            "expectedVersion": 2,
            "category": "hair",
            "desiredOutcome": "Different outcome",
            "idempotencyKey": "goal-key-1",
        },
    )
    assert conflict_res.status_code == 409

    # Create goal 2 with higher priorityRank (1 < 2)
    create2 = client.post(
        "/v1/style-progress/goals",
        json={
            "expectedVersion": v,
            "category": "occasion",
            "desiredOutcome": "Prepare wedding guest outfit",
            "priority": "high",
            "priorityRank": 1,
        },
    )
    assert create2.status_code == 200
    g2 = create2.json()["goal"]
    v = create2.json()["profileVersion"]

    # Ordered by priorityRank
    ordered = client.get("/v1/style-progress").json()["goals"]
    assert [g["goalId"] for g in ordered] == [g2["goalId"], g1["goalId"]]

    # Stale expectedVersion -> 409
    stale = client.patch(
        f"/v1/style-progress/goals/{g1['goalId']}",
        json={"expectedVersion": 1, "status": "in_progress"},
    )
    assert stale.status_code == 409

    # Valid transitions: planned -> in_progress -> paused -> in_progress -> completed
    for next_status in ("in_progress", "paused", "in_progress", "completed"):
        res = client.patch(
            f"/v1/style-progress/goals/{g1['goalId']}",
            json={"expectedVersion": v, "status": next_status},
        )
        assert res.status_code == 200
        assert res.json()["goal"]["status"] == next_status
        v = res.json()["profileVersion"]

    # Invalid transition: completed -> paused rejected (422)
    invalid_pause = client.patch(
        f"/v1/style-progress/goals/{g1['goalId']}",
        json={"expectedVersion": v, "status": "paused"},
    )
    assert invalid_pause.status_code == 422

    # Cancel goal 2, then reject cancelled -> completed (422)
    cancelled = client.patch(
        f"/v1/style-progress/goals/{g2['goalId']}",
        json={"expectedVersion": v, "status": "cancelled"},
    )
    assert cancelled.status_code == 200
    v = cancelled.json()["profileVersion"]
    assert cancelled.json()["goal"]["status"] == "cancelled"

    invalid_complete = client.patch(
        f"/v1/style-progress/goals/{g2['goalId']}",
        json={"expectedVersion": v, "status": "completed"},
    )
    assert invalid_complete.status_code == 422


def test_preparation_tasks_completion_undo_and_no_auto_goal_completion(style_progress_client):
    client, identity, owner_a, owner_b, _, _ = style_progress_client

    g_res = client.post(
        "/v1/style-progress/goals",
        json={"expectedVersion": 1, "category": "hair", "desiredOutcome": "Haircut plan"},
    )
    goal_id = g_res.json()["goal"]["goalId"]

    # Add two tasks
    t1_res = client.post(
        f"/v1/style-progress/goals/{goal_id}/tasks",
        json={"title": "Compare references", "idempotencyKey": "task-1"},
    )
    assert t1_res.status_code == 200
    t1 = t1_res.json()["task"]
    assert t1_res.json()["preparationProgress"]["totalActiveTasks"] == 1
    assert t1_res.json()["preparationProgress"]["completedTasks"] == 0

    # Idempotent replay
    t1_replay = client.post(
        f"/v1/style-progress/goals/{goal_id}/tasks",
        json={"title": "Compare references", "idempotencyKey": "task-1"},
    )
    assert t1_replay.status_code == 200
    assert t1_replay.json()["task"]["taskId"] == t1["taskId"]

    t2_res = client.post(
        f"/v1/style-progress/goals/{goal_id}/tasks",
        json={"title": "Prepare barber brief"},
    )
    t2 = t2_res.json()["task"]
    assert t2_res.json()["preparationProgress"]["totalActiveTasks"] == 2

    # Complete task 1 -> 50%
    c1 = client.patch(
        f"/v1/style-progress/tasks/{t1['taskId']}",
        json={"expectedVersion": t1["version"], "isCompleted": True},
    )
    assert c1.status_code == 200
    assert c1.json()["task"]["isCompleted"] is True
    assert c1.json()["task"]["completedAt"] is not None
    assert c1.json()["preparationProgress"]["ratio"] == 0.5
    assert c1.json()["preparationProgress"]["allTasksCompleted"] is False

    # Stale task version -> 409
    stale_t1 = client.patch(
        f"/v1/style-progress/tasks/{t1['taskId']}",
        json={"expectedVersion": 1, "isCompleted": False},
    )
    assert stale_t1.status_code == 409

    # Complete task 2 -> 100%, but goal MUST remain planned (no auto-completion)
    c2 = client.patch(
        f"/v1/style-progress/tasks/{t2['taskId']}",
        json={"expectedVersion": t2["version"], "isCompleted": True},
    )
    assert c2.status_code == 200
    assert c2.json()["preparationProgress"]["ratio"] == 1.0
    assert c2.json()["preparationProgress"]["allTasksCompleted"] is True

    snap = client.get("/v1/style-progress").json()
    assert snap["goals"][0]["status"] == "planned"

    # Undo task 2 -> back to 50%, completedAt cleared
    u2 = client.patch(
        f"/v1/style-progress/tasks/{t2['taskId']}",
        json={"expectedVersion": c2.json()["task"]["version"], "isCompleted": False},
    )
    assert u2.status_code == 200
    assert u2.json()["task"]["isCompleted"] is False
    assert u2.json()["task"]["completedAt"] is None
    assert u2.json()["preparationProgress"]["ratio"] == 0.5

    # Cross-owner isolation: owner B cannot read or mutate owner A's goal or tasks
    identity.user = owner_b
    assert client.get("/v1/style-progress").json()["goals"] == []
    assert client.patch(
        f"/v1/style-progress/goals/{goal_id}",
        json={"expectedVersion": 1, "status": "in_progress"},
    ).status_code == 404
    assert client.post(
        f"/v1/style-progress/goals/{goal_id}/tasks",
        json={"title": "Hijack"},
    ).status_code == 404
    assert client.patch(
        f"/v1/style-progress/tasks/{t1['taskId']}",
        json={"expectedVersion": c1.json()["task"]["version"], "isCompleted": False},
    ).status_code == 404


def test_qualified_template_source_rejected_without_authorized_contract(style_progress_client):
    client, _, _, _, _, _ = style_progress_client
    created = client.post(
        "/v1/style-progress/goals",
        json={"expectedVersion": 1, "category": "hair", "desiredOutcome": "Clean taper"},
    )
    assert created.status_code == 200
    goal_id = created.json()["goal"]["goalId"]

    rejected = client.post(
        f"/v1/style-progress/goals/{goal_id}/tasks",
        json={
            "title": "Follow barber template",
            "source": "qualified_template",
            "linkedResourceId": "ffo-123",
        },
    )
    assert rejected.status_code == 422


def test_idempotency_conflict_on_differing_goal_or_task_payloads(style_progress_client):
    client, _, _, _, _, _ = style_progress_client
    g1 = client.post(
        "/v1/style-progress/goals",
        json={
            "expectedVersion": 1,
            "category": "hair",
            "desiredOutcome": "Clean taper",
            "priority": "high",
            "idempotencyKey": "idem-goal-1",
        },
    )
    assert g1.status_code == 200
    goal_id = g1.json()["goal"]["goalId"]

    # Same category & desiredOutcome, but different priority -> 409 conflict
    g1_diff_priority = client.post(
        "/v1/style-progress/goals",
        json={
            "expectedVersion": 2,
            "category": "hair",
            "desiredOutcome": "Clean taper",
            "priority": "low",
            "idempotencyKey": "idem-goal-1",
        },
    )
    assert g1_diff_priority.status_code == 409

    t1 = client.post(
        f"/v1/style-progress/goals/{goal_id}/tasks",
        json={
            "title": "Measure neckline",
            "description": "Before barber visit",
            "idempotencyKey": "idem-task-1",
        },
    )
    assert t1.status_code == 200

    # Same goalId & title, but different description -> 409 conflict
    t1_diff_desc = client.post(
        f"/v1/style-progress/goals/{goal_id}/tasks",
        json={
            "title": "Measure neckline",
            "description": "Different note",
            "idempotencyKey": "idem-task-1",
        },
    )
    assert t1_diff_desc.status_code == 409


def test_legacy_patch_users_me_enforces_lifecycle_and_prevents_orphaned_tasks(
    monkeypatch,
):
    from app.api.routers import style_progress as sp_router
    from app.api.routers import users as users_router
    from app.application.style_progress import StyleProgressService

    owner = uuid4()
    owners = {
        owner: UserProfileRecord(
            user_id=owner,
            display_name="Owner",
            style_profile={},
            preferences={},
            settings={},
            flags={},
            version=1,
        )
    }
    fake_db = _FakeSession()
    user_repo = _FakeUserStateRepo(owners)
    task_repo = _FakeTaskRepo()

    monkeypatch.setattr(
        sp_router,
        "_service",
        lambda _db: StyleProgressService(user_state=user_repo, tasks=task_repo),
    )
    monkeypatch.setattr(users_router, "UserStateRepositorySQL", lambda _db: user_repo)
    monkeypatch.setattr(users_router, "StylePreparationTaskRepositorySQL", lambda _db: task_repo)
    monkeypatch.setattr(users_router, "SavedLookRepositorySQL", lambda _db: type("_SL", (), {"count_for_user": lambda self, user_id: 0})())

    app.dependency_overrides[get_current_user_id] = lambda: owner
    app.dependency_overrides[get_db] = lambda: fake_db
    try:
        with TestClient(app) as client:
            created = client.post(
                "/v1/style-progress/goals",
                json={"expectedVersion": 1, "category": "hair", "desiredOutcome": "Clean taper"},
            )
            assert created.status_code == 200
            goal_id = created.json()["goal"]["goalId"]
            v = created.json()["profileVersion"]

            # Add a preparation task
            t = client.post(
                f"/v1/style-progress/goals/{goal_id}/tasks",
                json={"title": "Check crown growth"},
            )
            assert t.status_code == 200

            # Legacy remove MUST be rejected (409) while preparation tasks exist
            rem = client.patch(
                "/v1/users/me",
                json={
                    "expectedVersion": v,
                    "structuredGoalEdit": {"action": "remove", "goalId": goal_id},
                },
            )
            assert rem.status_code == 409

            # Cancel via style-progress, then verify legacy PATCH /v1/users/me
            # cannot bypass lifecycle validation (cancelled -> completed is invalid)
            cancelled = client.patch(
                f"/v1/style-progress/goals/{goal_id}",
                json={"expectedVersion": v, "status": "cancelled"},
            )
            assert cancelled.status_code == 200
            v2 = cancelled.json()["profileVersion"]

            bypass = client.patch(
                "/v1/users/me",
                json={
                    "expectedVersion": v2,
                    "structuredGoalEdit": {
                        "action": "edit",
                        "goalId": goal_id,
                        "fields": {"status": "completed"},
                    },
                },
            )
            assert bypass.status_code == 422
    finally:
        app.dependency_overrides.clear()


def test_goal_removal_and_task_creation_acquire_user_state_row_lock():
    from app.application.style_progress import StyleProgressService
    from app.application.users import UpdatePreferences

    owner = uuid4()
    owners = {
        owner: UserProfileRecord(
            user_id=owner,
            display_name="Owner",
            style_profile={},
            preferences={},
            settings={},
            flags={},
            version=1,
        )
    }
    calls: list[str] = []

    class _LockTrackingUserStateRepo(_FakeUserStateRepo):
        def get_profile_for_update(self, *, user_id: UUID) -> Optional[UserProfileRecord]:
            calls.append("get_profile_for_update")
            return self.get_profile(user_id=user_id)

    class _TrackingTaskRepo(_FakeTaskRepo):
        def list_for_user(self, *, user_id: UUID, goal_id: Optional[UUID] = None, include_archived: bool = False):
            calls.append("tasks.list_for_user")
            return super().list_for_user(
                user_id=user_id, goal_id=goal_id, include_archived=include_archived
            )

        def create(self, **kwargs):
            calls.append("tasks.create")
            return super().create(**kwargs)

    user_repo = _LockTrackingUserStateRepo(owners)
    task_repo = _TrackingTaskRepo()
    service = StyleProgressService(user_state=user_repo, tasks=task_repo)

    v, item = service.create_goal(
        user_id=owner,
        expected_version=1,
        fields={"category": "hair", "desiredOutcome": "Lock order check"},
    )
    goal_id = UUID(item.goal["goalId"])

    calls.clear()
    service.create_task(user_id=owner, goal_id=goal_id, title="Prepare reference")
    assert calls[0] == "get_profile_for_update"
    assert calls.index("get_profile_for_update") < calls.index("tasks.create")

    # Remove the task, then verify legacy goal removal also locks UserState before checking tasks.
    task_repo._tasks.clear()
    calls.clear()
    UpdatePreferences(user_state=user_repo, tasks=task_repo)(
        user_id=owner,
        expected_version=v,
        structured_goal_edit={"action": "remove", "goalId": str(goal_id)},
    )
    assert calls[0] == "get_profile_for_update"
    assert calls.index("get_profile_for_update") < calls.index("tasks.list_for_user")


def test_concurrent_goal_removal_and_task_creation_postgresql(db):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier

    from app.application.style_progress import StyleProgressService
    from app.application.users import UpdatePreferences
    from app.api.errors import ApiError
    from app.domain.style_progress import find_goal_by_id
    from app.infrastructure.db.models import UserState, Users
    from app.infrastructure.db.repositories import (
        StylePreparationTaskRepositorySQL,
        UserStateRepositorySQL,
    )

    user_id = uuid4()
    with db() as seed_session:
        seed_session.add(
            Users(
                id=user_id,
                auth_provider="email",
                auth_subject=f"concurrent-{user_id}@example.com",
                password_hash="not-a-real-hash",
                display_name="Concurrent Tester",
            )
        )
        seed_session.flush()
        seed_session.add(
            UserState(
                user_id=user_id,
                style_profile={},
                preferences={},
                flags={},
                version=1,
            )
        )
        seed_session.commit()

        sp = StyleProgressService(
            user_state=UserStateRepositorySQL(seed_session),
            tasks=StylePreparationTaskRepositorySQL(seed_session),
        )
        version, created = sp.create_goal(
            user_id=user_id,
            expected_version=1,
            fields={"category": "hair", "desiredOutcome": "Concurrent race check"},
        )
        seed_session.commit()
        goal_id = UUID(created.goal["goalId"])

    barrier = Barrier(2)

    def _remove_goal() -> tuple[str, int | None]:
        with db() as s1:
            barrier.wait(timeout=5)
            try:
                UpdatePreferences(
                    user_state=UserStateRepositorySQL(s1),
                    tasks=StylePreparationTaskRepositorySQL(s1),
                )(
                    user_id=user_id,
                    expected_version=version,
                    structured_goal_edit={"action": "remove", "goalId": str(goal_id)},
                )
                s1.commit()
                return ("removed", 200)
            except ApiError as exc:
                s1.rollback()
                return ("rejected", exc.status_code)

    def _create_task() -> tuple[str, int | None]:
        with db() as s2:
            barrier.wait(timeout=5)
            try:
                StyleProgressService(
                    user_state=UserStateRepositorySQL(s2),
                    tasks=StylePreparationTaskRepositorySQL(s2),
                ).create_task(
                    user_id=user_id,
                    goal_id=goal_id,
                    title="Concurrent task",
                )
                s2.commit()
                return ("created", 200)
            except ApiError as exc:
                s2.rollback()
                return ("rejected", exc.status_code)

    with ThreadPoolExecutor(max_workers=2) as pool:
        fut_remove = pool.submit(_remove_goal)
        fut_task = pool.submit(_create_task)
        remove_res = fut_remove.result(timeout=15)
        task_res = fut_task.result(timeout=15)

    with db() as verify_session:
        profile = UserStateRepositorySQL(verify_session).get_profile(user_id=user_id)
        assert profile is not None
        goal_still_exists = (
            find_goal_by_id(profile.preferences.get("structured_goals") or [], goal_id)
            is not None
        )
        persisted_tasks = StylePreparationTaskRepositorySQL(verify_session).list_for_user(
            user_id=user_id, goal_id=goal_id, include_archived=True
        )

    if remove_res == ("removed", 200):
        assert task_res == ("rejected", 404)
        assert not goal_still_exists
        assert persisted_tasks == []
    else:
        assert remove_res == ("rejected", 409)
        assert task_res == ("created", 200)
        assert goal_still_exists
        assert len(persisted_tasks) == 1
