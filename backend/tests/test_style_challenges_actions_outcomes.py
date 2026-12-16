"""Targeted unit & API tests for H05.5-D Style Challenges, Maintenance, Actions, Outcomes & Journey."""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from typing import Any, Optional
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient

from app.api.errors import ApiError
from app.application.style_actions_outcomes import StyleActionOutcomeService
from app.application.style_challenges import StyleChallengeService
from app.application.style_routines import StyleRoutineService
from app.domain.ports.repositories import (
    StyleChallengeRecord,
    StyleOutcomeRecordData,
    StyleRealWorldActionRecord,
    StyleRoutineCheckInRecord,
    StyleRoutineRecord,
    UserProfileRecord,
    WardrobeItemRecord,
)


# ---------------------------------------------------------------------------
# In-memory test doubles (strictly owner-scoped)
# ---------------------------------------------------------------------------


class FakeUserStateRepo:
    def __init__(self, profiles: dict[UUID, UserProfileRecord]) -> None:
        self._profiles = profiles

    def get_profile(self, *, user_id: UUID) -> Optional[UserProfileRecord]:
        return self._profiles.get(user_id)

    def get_profile_for_update(self, *, user_id: UUID) -> Optional[UserProfileRecord]:
        return self._profiles.get(user_id)


class FakeWardrobeRepo:
    def __init__(self, items: dict[tuple[UUID, UUID], WardrobeItemRecord]) -> None:
        self._items = items

    def list_items(self, *, user_id: UUID, limit: int = 50, **_: Any) -> list[WardrobeItemRecord]:
        return [item for (uid, _), item in self._items.items() if uid == user_id][:limit]

    def get_item(self, *, user_id: UUID, item_id: UUID) -> Optional[WardrobeItemRecord]:
        return self._items.get((user_id, item_id))


class FakeChallengeRepo:
    def __init__(self) -> None:
        self._rows: dict[UUID, StyleChallengeRecord] = {}

    def list_for_user(self, *, user_id: UUID) -> list[StyleChallengeRecord]:
        return sorted(
            [r for r in self._rows.values() if r.user_id == user_id],
            key=lambda r: r.created_at,
            reverse=True,
        )

    def get_for_user(
        self, *, user_id: UUID, challenge_id: UUID, for_update: bool = False
    ) -> Optional[StyleChallengeRecord]:
        rec = self._rows.get(challenge_id)
        return rec if rec is not None and rec.user_id == user_id else None

    def get_by_idempotency_key(
        self, *, user_id: UUID, idempotency_key: str
    ) -> Optional[StyleChallengeRecord]:
        for r in self._rows.values():
            if r.user_id == user_id and r.idempotency_key == idempotency_key:
                return r
        return None

    def create(self, **kwargs: Any) -> StyleChallengeRecord:
        now = datetime.now(timezone.utc)
        rec = StyleChallengeRecord(
            id=uuid4(),
            user_id=kwargs["user_id"],
            challenge_key=kwargs["challenge_key"],
            challenge_revision=kwargs["challenge_revision"],
            title=kwargs["title"],
            domain=kwargs["domain"],
            status=kwargs["status"],
            explicitly_accepted=kwargs["explicitly_accepted"],
            goal_id=kwargs["goal_id"],
            linked_resource_id=kwargs["linked_resource_id"],
            linked_resource_type=kwargs["linked_resource_type"],
            linked_resource_revision=kwargs["linked_resource_revision"],
            activities_state=kwargs["activities_state"],
            progress_completed=kwargs["progress_completed"],
            progress_total=kwargs["progress_total"],
            customer_confirmation_note=None,
            accepted_at=kwargs["accepted_at"],
            paused_at=None,
            completed_at=None,
            withdrawn_at=kwargs["withdrawn_at"],
            version=1,
            idempotency_key=kwargs["idempotency_key"],
            created_at=now,
            updated_at=now,
        )
        self._rows[rec.id] = rec
        return rec

    def update(
        self,
        *,
        user_id: UUID,
        challenge_id: UUID,
        expected_version: int,
        **kwargs: Any,
    ) -> Optional[StyleChallengeRecord]:
        cur = self.get_for_user(user_id=user_id, challenge_id=challenge_id)
        if cur is None or cur.version != expected_version:
            return None
        updated = StyleChallengeRecord(
            id=cur.id,
            user_id=cur.user_id,
            challenge_key=cur.challenge_key,
            challenge_revision=cur.challenge_revision,
            title=cur.title,
            domain=cur.domain,
            status=kwargs.get("status") or cur.status,
            explicitly_accepted=cur.explicitly_accepted,
            goal_id=cur.goal_id,
            linked_resource_id=cur.linked_resource_id,
            linked_resource_type=cur.linked_resource_type,
            linked_resource_revision=cur.linked_resource_revision,
            activities_state=kwargs.get("activities_state") or cur.activities_state,
            progress_completed=(
                kwargs["progress_completed"]
                if kwargs.get("progress_completed") is not None
                else cur.progress_completed
            ),
            progress_total=cur.progress_total,
            customer_confirmation_note=kwargs.get("customer_confirmation_note") or cur.customer_confirmation_note,
            accepted_at=cur.accepted_at,
            paused_at=kwargs.get("paused_at") or cur.paused_at,
            completed_at=kwargs.get("completed_at") or cur.completed_at,
            withdrawn_at=kwargs.get("withdrawn_at") or cur.withdrawn_at,
            version=cur.version + 1,
            idempotency_key=cur.idempotency_key,
            created_at=cur.created_at,
            updated_at=datetime.now(timezone.utc),
        )
        self._rows[cur.id] = updated
        return updated


class FakeActionRepo:
    def __init__(self) -> None:
        self._rows: dict[UUID, StyleRealWorldActionRecord] = {}

    def list_for_user(
        self, *, user_id: UUID, include_withdrawn: bool = True
    ) -> list[StyleRealWorldActionRecord]:
        return [
            r
            for r in self._rows.values()
            if r.user_id == user_id and (include_withdrawn or r.lifecycle_state != "withdrawn")
        ]

    def get_for_user(
        self, *, user_id: UUID, action_id: UUID, for_update: bool = False
    ) -> Optional[StyleRealWorldActionRecord]:
        rec = self._rows.get(action_id)
        return rec if rec is not None and rec.user_id == user_id else None

    def get_by_idempotency_key(
        self, *, user_id: UUID, idempotency_key: str
    ) -> Optional[StyleRealWorldActionRecord]:
        for r in self._rows.values():
            if r.user_id == user_id and r.idempotency_key == idempotency_key:
                return r
        return None

    def create(self, **kwargs: Any) -> StyleRealWorldActionRecord:
        now = datetime.now(timezone.utc)
        rec = StyleRealWorldActionRecord(
            id=uuid4(),
            user_id=kwargs["user_id"],
            action_type=kwargs["action_type"],
            title=kwargs["title"],
            goal_id=kwargs["goal_id"],
            challenge_id=kwargs["challenge_id"],
            decision_id=kwargs["decision_id"],
            linked_resource_id=kwargs["linked_resource_id"],
            linked_resource_type=kwargs["linked_resource_type"],
            linked_resource_revision=kwargs["linked_resource_revision"],
            occurred_on=kwargs["occurred_on"],
            date_precision=kwargs["date_precision"],
            approximate_period=kwargs["approximate_period"],
            explicitly_confirmed=kwargs["explicitly_confirmed"],
            source=kwargs["source"],
            lifecycle_state="active",
            correction_reason=None,
            corrected_at=None,
            withdrawn_at=None,
            recorded_at=now,
            version=1,
            idempotency_key=kwargs["idempotency_key"],
            created_at=now,
            updated_at=now,
        )
        self._rows[rec.id] = rec
        return rec

    def update(
        self,
        *,
        user_id: UUID,
        action_id: UUID,
        expected_version: int,
        **kwargs: Any,
    ) -> Optional[StyleRealWorldActionRecord]:
        cur = self.get_for_user(user_id=user_id, action_id=action_id)
        if cur is None or cur.version != expected_version:
            return None
        updated = StyleRealWorldActionRecord(
            id=cur.id,
            user_id=cur.user_id,
            action_type=cur.action_type,
            title=kwargs.get("title") or cur.title,
            goal_id=cur.goal_id,
            challenge_id=cur.challenge_id,
            decision_id=cur.decision_id,
            linked_resource_id=cur.linked_resource_id,
            linked_resource_type=cur.linked_resource_type,
            linked_resource_revision=cur.linked_resource_revision,
            occurred_on=None if kwargs.get("clear_occurred_on") else (kwargs.get("occurred_on") or cur.occurred_on),
            date_precision=kwargs.get("date_precision") or cur.date_precision,
            approximate_period=kwargs.get("approximate_period") or cur.approximate_period,
            explicitly_confirmed=cur.explicitly_confirmed,
            source=cur.source,
            lifecycle_state=kwargs.get("lifecycle_state") or cur.lifecycle_state,
            correction_reason=kwargs.get("correction_reason") or cur.correction_reason,
            corrected_at=kwargs.get("corrected_at") or cur.corrected_at,
            withdrawn_at=kwargs.get("withdrawn_at") or cur.withdrawn_at,
            recorded_at=cur.recorded_at,
            version=cur.version + 1,
            idempotency_key=cur.idempotency_key,
            created_at=cur.created_at,
            updated_at=datetime.now(timezone.utc),
        )
        self._rows[cur.id] = updated
        return updated


class FakeOutcomeRepo:
    def __init__(self) -> None:
        self._rows: dict[UUID, StyleOutcomeRecordData] = {}

    def list_for_user(self, *, user_id: UUID) -> list[StyleOutcomeRecordData]:
        return [r for r in self._rows.values() if r.user_id == user_id]

    def get_for_user(
        self, *, user_id: UUID, outcome_id: UUID, for_update: bool = False
    ) -> Optional[StyleOutcomeRecordData]:
        rec = self._rows.get(outcome_id)
        return rec if rec is not None and rec.user_id == user_id else None

    def get_active_for_action(
        self, *, user_id: UUID, action_id: UUID
    ) -> Optional[StyleOutcomeRecordData]:
        for r in self._rows.values():
            if r.user_id == user_id and r.action_id == action_id and r.lifecycle_state != "withdrawn":
                return r
        return None

    def get_by_idempotency_key(
        self, *, user_id: UUID, idempotency_key: str
    ) -> Optional[StyleOutcomeRecordData]:
        for r in self._rows.values():
            if r.user_id == user_id and r.idempotency_key == idempotency_key:
                return r
        return None

    def create(self, **kwargs: Any) -> StyleOutcomeRecordData:
        now = datetime.now(timezone.utc)
        rec = StyleOutcomeRecordData(
            id=uuid4(),
            user_id=kwargs["user_id"],
            action_id=kwargs["action_id"],
            outcome=kwargs["outcome"],
            feedback_note=kwargs["feedback_note"],
            purpose=kwargs["purpose"],
            provenance=kwargs["provenance"],
            lifecycle_state="active",
            correction_reason=None,
            corrected_at=None,
            withdrawn_at=None,
            recorded_at=now,
            version=1,
            idempotency_key=kwargs["idempotency_key"],
            created_at=now,
            updated_at=now,
        )
        self._rows[rec.id] = rec
        return rec

    def update(
        self,
        *,
        user_id: UUID,
        outcome_id: UUID,
        expected_version: int,
        **kwargs: Any,
    ) -> Optional[StyleOutcomeRecordData]:
        cur = self.get_for_user(user_id=user_id, outcome_id=outcome_id)
        if cur is None or cur.version != expected_version:
            return None
        updated = StyleOutcomeRecordData(
            id=cur.id,
            user_id=cur.user_id,
            action_id=cur.action_id,
            outcome=kwargs.get("outcome") or cur.outcome,
            feedback_note=kwargs["feedback_note"] if "feedback_note" in kwargs else cur.feedback_note,
            purpose=cur.purpose,
            provenance=cur.provenance,
            lifecycle_state=kwargs.get("lifecycle_state") or cur.lifecycle_state,
            correction_reason=kwargs.get("correction_reason") or cur.correction_reason,
            corrected_at=kwargs.get("corrected_at") or cur.corrected_at,
            withdrawn_at=kwargs.get("withdrawn_at") or cur.withdrawn_at,
            recorded_at=cur.recorded_at,
            version=cur.version + 1,
            idempotency_key=cur.idempotency_key,
            created_at=cur.created_at,
            updated_at=datetime.now(timezone.utc),
        )
        self._rows[cur.id] = updated
        return updated


class FakeRoutineRepo:
    def __init__(self, routines: list[StyleRoutineRecord] | None = None) -> None:
        self._rows: dict[UUID, StyleRoutineRecord] = {r.id: r for r in (routines or [])}

    def list_for_user(self, *, user_id: UUID, include_archived: bool = False) -> list[StyleRoutineRecord]:
        return [
            r
            for r in self._rows.values()
            if r.user_id == user_id and (include_archived or r.lifecycle_state != "archived")
        ]

    def get_by_idempotency_key(self, *, user_id: UUID, idempotency_key: str) -> Optional[StyleRoutineRecord]:
        return None

    def create(self, **kwargs: Any) -> StyleRoutineRecord:
        now = datetime.now(timezone.utc)
        rec = StyleRoutineRecord(
            id=uuid4(),
            user_id=kwargs["user_id"],
            goal_id=kwargs.get("goal_id"),
            linked_resource_id=kwargs.get("linked_resource_id"),
            linked_resource_type=kwargs.get("linked_resource_type"),
            linked_resource_revision=kwargs.get("linked_resource_revision"),
            title=kwargs["title"],
            description=kwargs.get("description"),
            domain=kwargs["domain"],
            source=kwargs["source"],
            explicitly_accepted=kwargs["explicitly_accepted"],
            lifecycle_state="active",
            timezone=kwargs["timezone_name"],
            current_schedule_revision=1,
            schedule_revisions=kwargs["schedule_revisions"],
            pause_periods=[],
            started_on=kwargs["started_on"],
            version=1,
            idempotency_key=kwargs.get("idempotency_key"),
            created_at=now,
            updated_at=now,
        )
        self._rows[rec.id] = rec
        return rec


class FakeCheckInRepo:
    def list_for_user(self, *, user_id: UUID) -> list[StyleRoutineCheckInRecord]:
        return []

    def list_for_routine(self, *, user_id: UUID, routine_id: UUID, **_: Any) -> list[StyleRoutineCheckInRecord]:
        return []


def _make_profile(user_id: UUID, goals: list[dict] | None = None) -> UserProfileRecord:
    return UserProfileRecord(
        user_id=user_id,
        display_name="Test User",
        style_profile={},
        preferences={"structured_goals": goals or []},
        settings={},
        flags={},
        version=1,
    )


# ---------------------------------------------------------------------------
# Tests: Challenges (Package D2)
# ---------------------------------------------------------------------------


def test_challenge_eligibility_and_resource_verification() -> None:
    u1 = uuid4()
    u2 = uuid4()
    item_id = uuid4()
    wardrobe_item = WardrobeItemRecord(
        id=item_id,
        user_id=u1,
        name="Oxford Shirt",
        category="shirt",
        color="white",
        material="cotton",
        is_favorite=False,
        image_ref=None,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )
    user_state = FakeUserStateRepo({u1: _make_profile(u1), u2: _make_profile(u2)})
    wardrobe = FakeWardrobeRepo({(u1, item_id): wardrobe_item})
    service = StyleChallengeService(
        challenges=FakeChallengeRepo(),
        user_state=user_state,
        wardrobe=wardrobe,
        routines=FakeRoutineRepo(),
    )

    # u2 has 0 wardrobe items & 0 routines -> wardrobe/routine challenges withheld with alternativeHint
    u2_overview = service.list_challenges(user_id=u2)
    u2_ineligible = {s.definition.challenge_key: s for s in u2_overview.unavailable_suggestions}
    assert "multi_outfit_existing_garment" in u2_ineligible
    assert u2_ineligible["multi_outfit_existing_garment"].ineligible_reason == "missing_wardrobe_item"
    assert "follow_customer_routine" in u2_ineligible

    # u2 cannot accept wardrobe challenge without owning items
    with pytest.raises(ApiError) as exc:
        service.accept_or_dismiss(
            user_id=u2,
            challenge_key="multi_outfit_existing_garment",
            action="accept",
            explicitly_accepted=True,
        )
    assert exc.value.code == "CONFLICT"

    # u1 must explicitly accept
    with pytest.raises(ApiError) as exc_explicit:
        service.accept_or_dismiss(
            user_id=u1,
            challenge_key="multi_outfit_existing_garment",
            action="accept",
            explicitly_accepted=False,
        )
    assert exc_explicit.value.code == "VALIDATION_ERROR"

    # u1 cannot link u2's or nonexistent wardrobe item
    with pytest.raises(ApiError) as exc_foreign:
        service.accept_or_dismiss(
            user_id=u1,
            challenge_key="multi_outfit_existing_garment",
            action="accept",
            explicitly_accepted=True,
            linked_resource_type="wardrobe_item",
            linked_resource_id=str(uuid4()),
        )
    assert exc_foreign.value.code == "NOT_FOUND"


def test_challenge_lifecycle_idempotency_and_completion_criteria() -> None:
    u1 = uuid4()
    u2 = uuid4()
    service = StyleChallengeService(
        challenges=FakeChallengeRepo(),
        user_state=FakeUserStateRepo({u1: _make_profile(u1), u2: _make_profile(u2)}),
    )

    accepted = service.accept_or_dismiss(
        user_id=u1,
        challenge_key="create_hairstyle_shortlist",
        action="accept",
        explicitly_accepted=True,
        idempotency_key="ch-key-1",
    )
    assert accepted.status == "active"
    assert accepted.explicitly_accepted is True

    # Idempotent replay returns same challenge
    replay = service.accept_or_dismiss(
        user_id=u1,
        challenge_key="create_hairstyle_shortlist",
        action="accept",
        explicitly_accepted=True,
        idempotency_key="ch-key-1",
    )
    assert replay.id == accepted.id

    # Cross-owner isolation
    with pytest.raises(ApiError) as exc_cross:
        service.update_challenge(
            user_id=u2,
            challenge_id=accepted.id,
            expected_version=accepted.version,
            action="pause",
        )
    assert exc_cross.value.code == "NOT_FOUND"

    # Cannot complete before all steps are done
    with pytest.raises(ApiError) as exc_incomplete:
        service.update_challenge(
            user_id=u1,
            challenge_id=accepted.id,
            expected_version=accepted.version,
            action="complete",
            evidence_confirmed=True,
        )
    assert exc_incomplete.value.code == "CONFLICT"

    # Pause -> resume -> complete steps -> complete challenge
    paused = service.update_challenge(
        user_id=u1,
        challenge_id=accepted.id,
        expected_version=accepted.version,
        action="pause",
    )
    assert paused.status == "paused"

    resumed = service.update_challenge(
        user_id=u1,
        challenge_id=paused.id,
        expected_version=paused.version,
        action="resume",
    )
    assert resumed.status == "active"

    cur = resumed
    for step in cur.activities_state:
        cur = service.update_challenge(
            user_id=u1,
            challenge_id=cur.id,
            expected_version=cur.version,
            step_id=step["stepId"],
            step_completed=True,
            evidence_confirmed=True,
        )
    completed = service.update_challenge(
        user_id=u1,
        challenge_id=cur.id,
        expected_version=cur.version,
        action="complete",
        evidence_confirmed=True,
        customer_confirmation_note="Saved 2 crop references",
    )
    assert completed.status == "completed"
    assert completed.completed_at is not None


# ---------------------------------------------------------------------------
# Tests: Maintenance reuse of StyleRoutineService (Package D3)
# ---------------------------------------------------------------------------


def test_maintenance_reuses_routine_service_and_verifies_resource_ownership() -> None:
    u1 = uuid4()
    u2 = uuid4()
    item_id = uuid4()
    wardrobe_item = WardrobeItemRecord(
        id=item_id,
        user_id=u1,
        name="Wool Blazer",
        category="jacket",
        color="navy",
        material="wool",
        is_favorite=True,
        image_ref=None,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )
    routine_service = StyleRoutineService(
        routines=FakeRoutineRepo(),
        check_ins=FakeCheckInRepo(),
        user_state=FakeUserStateRepo({u1: _make_profile(u1), u2: _make_profile(u2)}),
        wardrobe=FakeWardrobeRepo({(u1, item_id): wardrobe_item}),
        actions=FakeActionRepo(),
    )

    bundle = routine_service.create_routine(
        user_id=u1,
        title="Brush wool blazer",
        domain="wardrobe",
        schedule_kind="weekly",
        weekdays=[6],
        linked_resource_id=str(item_id),
        linked_resource_type="wardrobe_item",
        linked_resource_revision="v1",
    )
    assert bundle.routine.linked_resource_id == str(item_id)
    assert bundle.routine.linked_resource_type == "wardrobe_item"
    assert bundle.routine.linked_resource_revision == "v1"

    # Cross-owner wardrobe item rejected
    with pytest.raises(ApiError) as exc_foreign:
        routine_service.create_routine(
            user_id=u2,
            title="Unauthorized maintenance",
            domain="wardrobe",
            schedule_kind="weekly",
            weekdays=[6],
            linked_resource_id=str(item_id),
            linked_resource_type="wardrobe_item",
        )
    assert exc_foreign.value.code == "NOT_FOUND"


# ---------------------------------------------------------------------------
# Tests: Real-World Actions, Outcomes & Journey (Packages D4 & D5)
# ---------------------------------------------------------------------------


def test_actions_outcomes_corrections_withdrawals_and_journey() -> None:
    u1 = uuid4()
    u2 = uuid4()
    goal_id = uuid4()
    profile_u1 = _make_profile(
        u1,
        goals=[
            {
                "goalId": str(goal_id),
                "category": "hair",
                "desiredOutcome": "Low-maintenance textured crop",
                "status": "in_progress",
                "createdAt": datetime.now(timezone.utc).isoformat(),
            }
        ],
    )
    svc = StyleActionOutcomeService(
        actions=FakeActionRepo(),
        outcomes=FakeOutcomeRepo(),
        user_state=FakeUserStateRepo({u1: profile_u1, u2: _make_profile(u2)}),
        challenges=FakeChallengeRepo(),
    )

    # Rejects future exact date or missing confirmation
    with pytest.raises(ApiError):
        svc.report_action(
            user_id=u1,
            action_type="received_haircut",
            title="Got a textured crop",
            explicitly_confirmed=False,
        )
    with pytest.raises(ApiError):
        svc.report_action(
            user_id=u1,
            action_type="received_haircut",
            title="Future cut",
            explicitly_confirmed=True,
            date_precision="exact",
            occurred_on=date.today() + timedelta(days=5),
        )

    # Approximate date keeps occurred_on=None (never invents exact date)
    act_bundle = svc.report_action(
        user_id=u1,
        action_type="received_haircut",
        title="Got a textured crop",
        explicitly_confirmed=True,
        date_precision="approximate",
        approximate_period="this week",
        goal_id=goal_id,
        idempotency_key="act-1",
    )
    assert act_bundle.action.occurred_on is None
    assert act_bundle.action.source == "customer_reported"
    assert act_bundle.next_action.kind == "none"

    # Report partial outcome -> offers editable Stylist adjustment draft
    out_bundle = svc.report_outcome(
        user_id=u1,
        action_id=act_bundle.action.id,
        outcome="partially_satisfied",
        feedback_note="Sides feel slightly long",
        idempotency_key="out-1",
    )
    assert out_bundle.outcome is not None
    assert out_bundle.next_action.kind == "offer_stylist_adjustment"
    assert out_bundle.next_action.editable_draft is not None

    # Correct outcome to satisfied -> offers optional maintenance
    corrected = svc.correct_or_withdraw_outcome(
        user_id=u1,
        outcome_id=out_bundle.outcome.id,
        expected_version=out_bundle.outcome.version,
        operation="correct",
        outcome="satisfied",
        feedback_note="Settled nicely after 2 days",
        correction_reason="Updated after styling",
    )
    assert corrected.outcome is not None
    assert corrected.outcome.lifecycle_state == "corrected"
    assert corrected.next_action.kind == "offer_maintenance"

    # Cross-owner outcome correction rejected
    with pytest.raises(ApiError) as exc_cross:
        svc.correct_or_withdraw_outcome(
            user_id=u2,
            outcome_id=corrected.outcome.id,
            expected_version=corrected.outcome.version,
            operation="withdraw",
        )
    assert exc_cross.value.code == "NOT_FOUND"

    # Withdraw action -> blocks new outcome reporting
    withdrawn = svc.correct_or_withdraw_action(
        user_id=u1,
        action_id=act_bundle.action.id,
        expected_version=act_bundle.action.version,
        operation="withdraw",
        correction_reason="Reported by mistake",
    )
    assert withdrawn.action.lifecycle_state == "withdrawn"
    with pytest.raises(ApiError) as exc_withdrawn:
        svc.report_outcome(
            user_id=u1,
            action_id=withdrawn.action.id,
            outcome="unsatisfied",
        )
    assert exc_withdrawn.value.code == "CONFLICT"

    # Journey contains goal + withdrawn action + corrected outcome
    journey = svc.get_journey(user_id=u1)
    kinds = {e.kind for e in journey.entries}
    assert "goal" in kinds
    assert "action_withdrawn" in kinds
    assert "outcome_corrected" in kinds


# ---------------------------------------------------------------------------
# FastAPI router auth & schema boundary checks (no live DB required)
# ---------------------------------------------------------------------------


def test_style_progress_h05_5d_routes_require_auth() -> None:
    from app.main import app

    client = TestClient(app)
    for method, path in [
        ("GET", "/v1/style-progress/challenges"),
        ("POST", "/v1/style-progress/challenges"),
        ("GET", "/v1/style-progress/actions"),
        ("POST", "/v1/style-progress/actions"),
        ("GET", "/v1/style-progress/journey"),
    ]:
        res = client.request(method, path)
        assert res.status_code == 401


def test_pre_migration_integrity_fixes_unit() -> None:
    from app.api.routers.style_progress import router as style_progress_router
    from app.application.users import UpdatePreferences

    # 1. No duplicate route (method, path) registrations in style_progress router
    route_sigs: list[tuple[str, str]] = []
    for route in style_progress_router.routes:
        methods = getattr(route, "methods", set()) or set()
        for m in methods:
            route_sigs.append((m, route.path))
    assert len(route_sigs) == len(set(route_sigs))

    u1 = uuid4()
    goal_id = uuid4()
    profiles = {
        u1: UserProfileRecord(
            user_id=u1,
            display_name="Test",
            style_profile={},
            preferences={
                "structured_goals": [
                    {
                        "goalId": str(goal_id),
                        "category": "hair",
                        "desiredOutcome": "Clean crop",
                        "status": "planned",
                        "createdAt": "2026-12-01T10:00:00Z",
                        "updatedAt": "2026-12-01T10:00:00Z",
                    }
                ]
            },
            settings={},
            flags={},
            version=1,
        )
    }
    user_state = FakeUserStateRepo(profiles)
    challenges_repo = FakeChallengeRepo()
    actions_repo = FakeActionRepo()
    outcomes_repo = FakeOutcomeRepo()
    routines_repo = FakeRoutineRepo()
    checkins_repo = FakeCheckInRepo()

    # 2. selected_appearance is withheld on routine, challenge, and action
    routine_svc = StyleRoutineService(
        routines=routines_repo,
        check_ins=checkins_repo,
        user_state=user_state,
        wardrobe=FakeWardrobeRepo({}),
        actions=actions_repo,
    )
    with pytest.raises(ApiError) as exc_r:
        routine_svc.create_routine(
            user_id=u1,
            title="Look routine",
            linked_resource_type="selected_appearance",
            linked_resource_id="fake-sel-1",
        )
    assert exc_r.value.code == "VALIDATION_ERROR"

    ch_svc = StyleChallengeService(
        challenges=challenges_repo,
        user_state=user_state,
        wardrobe=FakeWardrobeRepo({}),
        routines=routines_repo,
    )
    with pytest.raises(ApiError) as exc_ch:
        ch_svc.accept_or_dismiss(
            user_id=u1,
            challenge_key="compare_appearance_references",
            action="accept",
            explicitly_accepted=True,
            linked_resource_type="selected_appearance",
            linked_resource_id="fake-sel-1",
        )
    assert exc_ch.value.code == "VALIDATION_ERROR"

    ao_svc = StyleActionOutcomeService(
        actions=actions_repo,
        outcomes=outcomes_repo,
        user_state=user_state,
        challenges=challenges_repo,
        wardrobe=FakeWardrobeRepo({}),
    )
    with pytest.raises(ApiError) as exc_ao:
        ao_svc.report_action(
            user_id=u1,
            action_type="received_haircut",
            title="Cut",
            explicitly_confirmed=True,
            linked_resource_type="selected_appearance",
            linked_resource_id="fake-sel-1",
        )
    assert exc_ao.value.code == "VALIDATION_ERROR"

    # 3. Withdrawn action hides active outcome next_action and blocks outcome correction
    act = ao_svc.report_action(
        user_id=u1,
        action_type="received_haircut",
        title="Trimmed crop",
        explicitly_confirmed=True,
        date_precision="unknown",
        goal_id=goal_id,
    )
    out = ao_svc.report_outcome(user_id=u1, action_id=act.action.id, outcome="satisfied")
    assert out.next_action.kind == "offer_maintenance"
    ao_svc.correct_or_withdraw_action(
        user_id=u1,
        action_id=act.action.id,
        expected_version=act.action.version,
        operation="withdraw",
    )
    listed = ao_svc.list_actions(user_id=u1, include_withdrawn=True)
    assert listed[0].action.lifecycle_state == "withdrawn"
    assert listed[0].next_action.kind == "none"
    with pytest.raises(ApiError) as exc_corr:
        ao_svc.correct_or_withdraw_outcome(
            user_id=u1,
            outcome_id=out.outcome.id,
            expected_version=out.outcome.version,
            operation="correct",
            outcome="unsatisfied",
        )
    assert exc_corr.value.code == "CONFLICT"

    # 4. Journey preserves unknown occurrence date label without fabricating exact dates
    journey = ao_svc.get_journey(user_id=u1)
    action_entries = [e for e in journey.entries if e.kind == "action_withdrawn"]
    assert len(action_entries) == 1
    assert "occurrence date unknown" in action_entries[0].detail

    # 5. UpdatePreferences goal removal guard checks challenges/actions even when tasks/routines=None
    act2 = ao_svc.report_action(
        user_id=u1,
        action_type="received_haircut",
        title="Active linked action",
        explicitly_confirmed=True,
        goal_id=goal_id,
    )
    assert act2.action.goal_id == goal_id
    up = UpdatePreferences(user_state=user_state, actions=actions_repo)
    with pytest.raises(ApiError) as exc_goal:
        up(
            user_id=u1,
            expected_version=1,
            structured_goal_edit={"action": "remove", "goalId": str(goal_id)},
        )
    assert exc_goal.value.code == "CONFLICT"
