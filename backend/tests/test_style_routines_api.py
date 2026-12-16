"""Offline domain, service, schedule/timezone, and API tests for H05.5-C routines."""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from typing import Any, Optional
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient

from app.api.deps import get_current_user_id
from app.domain.ports.repositories import (
    StyleRoutineCheckInRecord,
    StyleRoutineRecord,
)
from app.domain.style_routines import (
    PausePeriod,
    ScheduleRevision,
    compute_routine_streaks,
    local_today,
)
from app.infrastructure.db.session import get_db
from app.main import app


class _FakeRoutineRepo:
    def __init__(self) -> None:
        self.rows: dict[UUID, StyleRoutineRecord] = {}

    def list_for_user(
        self, *, user_id: UUID, include_archived: bool = False
    ) -> list[StyleRoutineRecord]:
        return [
            r
            for r in self.rows.values()
            if r.user_id == user_id
            and (include_archived or r.lifecycle_state != "archived")
        ]

    def get_for_user(
        self, *, user_id: UUID, routine_id: UUID
    ) -> Optional[StyleRoutineRecord]:
        r = self.rows.get(routine_id)
        return r if r is not None and r.user_id == user_id else None

    def get_for_update(
        self, *, user_id: UUID, routine_id: UUID
    ) -> Optional[StyleRoutineRecord]:
        return self.get_for_user(user_id=user_id, routine_id=routine_id)

    def get_by_idempotency_key(
        self, *, user_id: UUID, idempotency_key: str
    ) -> Optional[StyleRoutineRecord]:
        for r in self.rows.values():
            if r.user_id == user_id and r.idempotency_key == idempotency_key:
                return r
        return None

    def create(self, **kwargs: Any) -> StyleRoutineRecord:
        now = datetime.now(timezone.utc)
        rec = StyleRoutineRecord(
            id=uuid4(),
            user_id=kwargs["user_id"],
            goal_id=kwargs["goal_id"],
            linked_resource_id=kwargs["linked_resource_id"],
            linked_resource_type=kwargs["linked_resource_type"],
            linked_resource_revision=kwargs["linked_resource_revision"],
            title=kwargs["title"],
            description=kwargs["description"],
            domain=kwargs["domain"],
            source=kwargs["source"],
            explicitly_accepted=kwargs["explicitly_accepted"],
            lifecycle_state="active",
            timezone=kwargs["timezone_name"],
            current_schedule_revision=1,
            schedule_revisions=list(kwargs["schedule_revisions"]),
            pause_periods=[],
            started_on=kwargs["started_on"],
            version=1,
            idempotency_key=kwargs["idempotency_key"],
            created_at=now,
            updated_at=now,
        )
        self.rows[rec.id] = rec
        return rec

    def update(
        self,
        *,
        user_id: UUID,
        routine_id: UUID,
        expected_version: int,
        **kwargs: Any,
    ) -> Optional[StyleRoutineRecord]:
        cur = self.rows.get(routine_id)
        if cur is None or cur.user_id != user_id or cur.version != expected_version:
            return None
        updated = StyleRoutineRecord(
            id=cur.id,
            user_id=cur.user_id,
            goal_id=kwargs["goal_id"] if kwargs.get("goal_id_set") else cur.goal_id,
            linked_resource_id=cur.linked_resource_id,
            linked_resource_type=cur.linked_resource_type,
            linked_resource_revision=cur.linked_resource_revision,
            title=kwargs["title"] if kwargs.get("title") is not None else cur.title,
            description=kwargs["description"] if kwargs.get("description_set") else cur.description,
            domain=kwargs["domain"] if kwargs.get("domain") is not None else cur.domain,
            source=cur.source,
            explicitly_accepted=cur.explicitly_accepted,
            lifecycle_state=(
                kwargs["lifecycle_state"]
                if kwargs.get("lifecycle_state") is not None
                else cur.lifecycle_state
            ),
            timezone=(
                kwargs["timezone_name"]
                if kwargs.get("timezone_name") is not None
                else cur.timezone
            ),
            current_schedule_revision=(
                kwargs["current_schedule_revision"]
                if kwargs.get("current_schedule_revision") is not None
                else cur.current_schedule_revision
            ),
            schedule_revisions=(
                kwargs["schedule_revisions"]
                if kwargs.get("schedule_revisions") is not None
                else cur.schedule_revisions
            ),
            pause_periods=(
                kwargs["pause_periods"]
                if kwargs.get("pause_periods") is not None
                else cur.pause_periods
            ),
            started_on=cur.started_on,
            version=cur.version + 1,
            idempotency_key=cur.idempotency_key,
            created_at=cur.created_at,
            updated_at=datetime.now(timezone.utc),
        )
        self.rows[routine_id] = updated
        return updated


class _FakeCheckInRepo:
    def __init__(self) -> None:
        self.rows: dict[tuple[UUID, UUID, date], StyleRoutineCheckInRecord] = {}

    def list_for_routine(
        self,
        *,
        user_id: UUID,
        routine_id: UUID,
        limit: Optional[int] = None,
        offset: int = 0,
    ) -> list[StyleRoutineCheckInRecord]:
        items = [
            r
            for r in self.rows.values()
            if r.user_id == user_id and r.routine_id == routine_id
        ]
        items.sort(key=lambda r: r.scheduled_date, reverse=True)
        if offset > 0:
            items = items[offset:]
        if limit is not None:
            items = items[:limit]
        return items

    def list_for_user(self, *, user_id: UUID) -> list[StyleRoutineCheckInRecord]:
        items = [r for r in self.rows.values() if r.user_id == user_id]
        items.sort(key=lambda r: r.scheduled_date, reverse=True)
        return items

    def get_for_date(
        self, *, user_id: UUID, routine_id: UUID, scheduled_date: date
    ) -> Optional[StyleRoutineCheckInRecord]:
        return self.rows.get((user_id, routine_id, scheduled_date))

    def get_by_idempotency_key(
        self, *, user_id: UUID, idempotency_key: str
    ) -> Optional[StyleRoutineCheckInRecord]:
        for r in self.rows.values():
            if r.user_id == user_id and r.idempotency_key == idempotency_key:
                return r
        return None

    def upsert_check_in(self, **kwargs: Any) -> StyleRoutineCheckInRecord:
        key = (kwargs["user_id"], kwargs["routine_id"], kwargs["scheduled_date"])
        now = datetime.now(timezone.utc)
        existing = self.rows.get(key)
        if existing is not None:
            rec = StyleRoutineCheckInRecord(
                id=existing.id,
                user_id=existing.user_id,
                routine_id=existing.routine_id,
                scheduled_date=existing.scheduled_date,
                schedule_revision=existing.schedule_revision,
                status=kwargs["status"],
                completed_at=kwargs["completed_at"],
                corrected_at=kwargs["corrected_at"],
                correction_reason=kwargs["correction_reason"],
                version=existing.version + 1,
                idempotency_key=kwargs["idempotency_key"] or existing.idempotency_key,
                created_at=existing.created_at,
                updated_at=now,
            )
            self.rows[key] = rec
            return rec
        rec = StyleRoutineCheckInRecord(
            id=uuid4(),
            user_id=kwargs["user_id"],
            routine_id=kwargs["routine_id"],
            scheduled_date=kwargs["scheduled_date"],
            schedule_revision=kwargs["schedule_revision"],
            status=kwargs["status"],
            completed_at=kwargs["completed_at"],
            corrected_at=kwargs["corrected_at"],
            correction_reason=kwargs["correction_reason"],
            version=1,
            idempotency_key=kwargs["idempotency_key"],
            created_at=now,
            updated_at=now,
        )
        self.rows[key] = rec
        return rec


def test_calendar_timezone_dst_leap_year_and_streak_math():
    # Local midnight & DST spring-forward in America/New_York
    # 2024-03-10 04:30 UTC is 2024-03-09 23:30 EST (-05:00)
    assert local_today(datetime(2024, 3, 10, 4, 30, tzinfo=timezone.utc), "America/New_York") == date(2024, 3, 9)
    # 2024-03-10 05:30 UTC is 2024-03-10 00:30 EST (DST transitions at 02:00 local)
    assert local_today(datetime(2024, 3, 10, 5, 30, tzinfo=timezone.utc), "America/New_York") == date(2024, 3, 10)
    # Leap year Feb 29
    assert local_today(datetime(2024, 2, 29, 12, 0, tzinfo=timezone.utc), "UTC") == date(2024, 2, 29)

    # Custom weekdays (Mon=1, Wed=3, Fri=5), paused over one Wed, rest days do not break streak
    revs = [
        ScheduleRevision(
            revision=1,
            kind="custom_weekdays",
            weekdays=(1, 3, 5),
            effective_from=date(2026, 12, 7),  # Monday
            created_at="2026-12-07T08:00:00Z",
        )
    ]
    pauses = [PausePeriod(paused_on=date(2026, 12, 11), resumed_on=date(2026, 12, 12))]
    completed = {date(2026, 12, 7), date(2026, 12, 9), date(2026, 12, 14)}
    # Today is Mon Dec 14 (completed); Dec 11 (Fri) was paused -> streak = 3
    summary = compute_routine_streaks(
        started_on=date(2026, 12, 7),
        revisions=revs,
        pause_periods=pauses,
        completed_dates=completed,
        today=date(2026, 12, 14),
    )
    assert summary.current_streak == 3
    assert summary.longest_streak == 3
    assert summary.missed_eligible_periods == 0
    assert summary.open_current_period is False


def test_routine_api_lifecycle_schedule_revision_checkins_and_isolation(monkeypatch):
    from app.api.routers import style_progress as sp_router
    from app.application.style_routines import StyleRoutineService

    owner_a = uuid4()
    owner_b = uuid4()
    active_user = owner_a
    now_box = [datetime(2026, 12, 14, 10, 0, tzinfo=timezone.utc)]  # Monday

    r_repo = _FakeRoutineRepo()
    c_repo = _FakeCheckInRepo()

    class _FakeDB:
        def commit(self) -> None:
            pass

    monkeypatch.setattr(
        sp_router,
        "_routine_service",
        lambda _db: StyleRoutineService(
            routines=r_repo, check_ins=c_repo, clock=lambda: now_box[0]
        ),
    )
    app.dependency_overrides[get_db] = lambda: _FakeDB()
    try:
        client = TestClient(app)

        # Guest rejected
        assert client.get("/v1/style-progress/routines").status_code in (401, 403)

        app.dependency_overrides[get_current_user_id] = lambda: active_user

        # Unaccepted suggestion rejected
        unaccepted = client.post(
            "/v1/style-progress/routines",
            json={
                "title": "Suggested routine",
                "source": "accepted_suggestion",
                "explicitlyAccepted": False,
            },
        )
        assert unaccepted.status_code == 422

        # Create routine with idempotency
        c1 = client.post(
            "/v1/style-progress/routines",
            json={
                "title": "Daily beard oil",
                "domain": "beard",
                "scheduleKind": "daily",
                "timezone": "America/New_York",
                "idempotencyKey": "r-key-1",
            },
        )
        assert c1.status_code == 200
        routine_id = c1.json()["routine"]["routineId"]

        # Replay returns same routine
        c1_replay = client.post(
            "/v1/style-progress/routines",
            json={
                "title": "Daily beard oil",
                "domain": "beard",
                "scheduleKind": "daily",
                "timezone": "America/New_York",
                "idempotencyKey": "r-key-1",
            },
        )
        assert c1_replay.status_code == 200
        assert c1_replay.json()["routine"]["routineId"] == routine_id

        # Conflicting idempotency key -> 409
        assert (
            client.post(
                "/v1/style-progress/routines",
                json={
                    "title": "Different title",
                    "domain": "beard",
                    "scheduleKind": "daily",
                    "timezone": "America/New_York",
                    "idempotencyKey": "r-key-1",
                },
            ).status_code
            == 409
        )

        # Check-in today (Mon Dec 14)
        ci1 = client.post(
            f"/v1/style-progress/routines/{routine_id}/check-ins",
            json={"action": "complete", "idempotencyKey": "ci-1"},
        )
        assert ci1.status_code == 200
        assert ci1.json()["routine"]["streak"]["currentStreak"] == 1

        # Future date rejected
        assert (
            client.post(
                f"/v1/style-progress/routines/{routine_id}/check-ins",
                json={"action": "complete", "scheduledDate": "2026-12-15"},
            ).status_code
            == 422
        )

        # Schedule change today after today's check-in -> effective tomorrow (2026-12-15)
        upd = client.patch(
            f"/v1/style-progress/routines/{routine_id}",
            json={
                "expectedVersion": 1,
                "scheduleKind": "weekly",
                "weekdays": [3],  # Wednesday
            },
        )
        assert upd.status_code == 200
        revs = upd.json()["routine"]["scheduleRevisions"]
        assert len(revs) == 2
        assert revs[1]["effectiveFrom"] == "2026-12-15"
        assert upd.json()["routine"]["streak"]["currentStreak"] == 1

        # Stale version rejected
        assert (
            client.patch(
                f"/v1/style-progress/routines/{routine_id}",
                json={"expectedVersion": 1, "title": "Stale"},
            ).status_code
            == 409
        )

        # Undo today's check-in -> streak becomes 0
        undo = client.post(
            f"/v1/style-progress/routines/{routine_id}/check-ins",
            json={"action": "undo"},
        )
        assert undo.status_code == 200
        assert undo.json()["routine"]["streak"]["currentStreak"] == 0

        # Advance to Wed Dec 16, complete Wed, and test 7-day correction on Mon Dec 14
        now_box[0] = datetime(2026, 12, 16, 10, 0, tzinfo=timezone.utc)
        ci_wed = client.post(
            f"/v1/style-progress/routines/{routine_id}/check-ins",
            json={"action": "complete"},
        )
        assert ci_wed.status_code == 200
        assert ci_wed.json()["routine"]["streak"]["currentStreak"] == 1

        corr_mon = client.post(
            f"/v1/style-progress/routines/{routine_id}/check-ins",
            json={
                "action": "correct_complete",
                "scheduledDate": "2026-12-14",
                "correctionReason": "Logged late",
            },
        )
        assert corr_mon.status_code == 200
        assert corr_mon.json()["routine"]["streak"]["currentStreak"] == 2
        assert corr_mon.json()["checkIn"]["correctionReason"] == "Logged late"

        # History endpoint
        hist = client.get(f"/v1/style-progress/routines/{routine_id}/history?limit=10")
        assert hist.status_code == 200
        assert len(hist.json()["items"]) == 2

        # Pause blocks check-ins; archive is monotonic
        paused = client.patch(
            f"/v1/style-progress/routines/{routine_id}",
            json={"expectedVersion": 2, "lifecycleState": "paused"},
        )
        assert paused.status_code == 200
        assert (
            client.post(
                f"/v1/style-progress/routines/{routine_id}/check-ins",
                json={"action": "complete"},
            ).status_code
            == 409
        )
        resumed = client.patch(
            f"/v1/style-progress/routines/{routine_id}",
            json={"expectedVersion": 3, "lifecycleState": "active"},
        )
        assert resumed.status_code == 200
        archived = client.patch(
            f"/v1/style-progress/routines/{routine_id}",
            json={"expectedVersion": 4, "lifecycleState": "archived"},
        )
        assert archived.status_code == 200
        assert (
            client.patch(
                f"/v1/style-progress/routines/{routine_id}",
                json={"expectedVersion": 5, "lifecycleState": "active"},
            ).status_code
            == 422
        )

        # Cross-owner isolation -> 404
        active_user = owner_b
        assert client.get(f"/v1/style-progress/routines/{routine_id}/history").status_code == 404
        assert (
            client.patch(
                f"/v1/style-progress/routines/{routine_id}",
                json={"expectedVersion": 5, "title": "Hijack"},
            ).status_code
            == 404
        )
    finally:
        app.dependency_overrides.clear()
