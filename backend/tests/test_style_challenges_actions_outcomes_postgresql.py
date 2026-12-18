"""Mounted PostgreSQL durability, concurrency, and FastAPI verification for H05.5-D.

All tests in this module require an isolated PostgreSQL database (`db` fixture)
and skip automatically during offline runs when `FANSIVIBE_TEST_DATABASE_URL`
is not set.
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timezone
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
            fields={"category": "hairstyle", "desiredOutcome": "Sharp textured crop"},
        )
        s.commit()
        return UUID(str(item.goal["goalId"]))


def _seed_wardrobe_item(db_factory, user_id: UUID, *, name: str = "Oxford Shirt") -> UUID:
    from app.infrastructure.db.models import Colors, Materials, WardrobeCategories, WardrobeItems

    item_id = uuid4()
    with db_factory() as s:
        if s.get(WardrobeCategories, "tops") is None:
            s.add(WardrobeCategories(code="tops", label="Tops", sort_order=1, active=True))
        if s.get(Colors, "white") is None:
            s.add(Colors(code="white", label="White", sort_order=1, active=True))
        if s.get(Materials, "cotton") is None:
            s.add(Materials(code="cotton", label="Cotton", sort_order=1, active=True))
        s.flush()
        s.add(
            WardrobeItems(
                id=item_id,
                user_id=user_id,
                name=name,
                category_id="tops",
                color_id="white",
                material_id="cotton",
                is_favorite=False,
            )
        )
        s.commit()
    return item_id


def test_h05_5_d_sql_durability_and_nullable_clearing_postgresql(db):
    """Covers H05.5-D SQL durability, composite FKs, nullable clearing, and cascade delete."""
    from sqlalchemy import select
    from sqlalchemy.exc import IntegrityError

    from app.api.errors import ApiError
    from app.application.style_actions_outcomes import StyleActionOutcomeService
    from app.application.style_challenges import StyleChallengeService
    from app.infrastructure.db.models import (
        StyleChallenge,
        StyleOutcomeRecord,
        StyleRealWorldAction,
        Users,
    )
    from app.infrastructure.db.repositories import (
        StyleChallengeRepositorySQL,
        StyleOutcomeRepositorySQL,
        StyleRealWorldActionRepositorySQL,
        StyleRoutineRepositorySQL,
        UserStateRepositorySQL,
        WardrobeItemRepositorySQL,
    )

    with db() as s:
        owner_a = _seed_user(s, label="h055d-sql-a")
        owner_b = _seed_user(s, label="h055d-sql-b")
    goal_a = _seed_goal(db, owner_a)
    item_a = _seed_wardrobe_item(db, owner_a)

    def make_ch_svc(s) -> StyleChallengeService:
        return StyleChallengeService(
            challenges=StyleChallengeRepositorySQL(s),
            user_state=UserStateRepositorySQL(s),
            wardrobe=WardrobeItemRepositorySQL(s),
            routines=StyleRoutineRepositorySQL(s),
        )

    def make_ao_svc(s) -> StyleActionOutcomeService:
        return StyleActionOutcomeService(
            actions=StyleRealWorldActionRepositorySQL(s),
            outcomes=StyleOutcomeRepositorySQL(s),
            challenges=StyleChallengeRepositorySQL(s),
            user_state=UserStateRepositorySQL(s),
            wardrobe=WardrobeItemRepositorySQL(s),
        )

    # 1. Challenge eligibility + wardrobe ownership + accept + idempotent replay
    with db() as s:
        ch_svc = make_ch_svc(s)
        overview_b = ch_svc.list_challenges(user_id=owner_b)
        ineligible_b = {u.definition.challenge_key: u for u in overview_b.unavailable_suggestions}
        assert "multi_outfit_existing_garment" in ineligible_b

        accepted = ch_svc.accept_or_dismiss(
            user_id=owner_a,
            challenge_key="multi_outfit_existing_garment",
            action="accept",
            explicitly_accepted=True,
            linked_resource_type="wardrobe_item",
            linked_resource_id=str(item_a),
            idempotency_key="ch-wardrobe-1",
        )
        s.commit()
        challenge_id = accepted.id

    with db() as s:
        ch_svc = make_ch_svc(s)
        replay = ch_svc.accept_or_dismiss(
            user_id=owner_a,
            challenge_key="multi_outfit_existing_garment",
            action="accept",
            explicitly_accepted=True,
            linked_resource_type="wardrobe_item",
            linked_resource_id=str(item_a),
            idempotency_key="ch-wardrobe-1",
        )
        assert replay.id == challenge_id

    # 2. Composite FK prevents cross-owner action -> challenge link at DB level
    with db() as s:
        bad_action = StyleRealWorldAction(
            id=uuid4(),
            user_id=owner_b,
            challenge_id=challenge_id,
            action_type="received_haircut",
            title="Cross-owner link attempt",
            explicitly_confirmed=True,
            date_precision="unknown",
            occurred_on=None,
            source="customer_reported",
            lifecycle_state="active",
            version=1,
        )
        s.add(bad_action)
        with pytest.raises(IntegrityError):
            s.commit()
        s.rollback()

    # 3. Report action with approximatePeriod, then clear approximatePeriod to NULL on SQL update
    with db() as s:
        ao_svc = make_ao_svc(s)
        bundle = ao_svc.report_action(
            user_id=owner_a,
            action_type="received_haircut",
            title="Textured crop cut",
            explicitly_confirmed=True,
            date_precision="approximate",
            approximate_period="Early December",
            goal_id=goal_a,
            challenge_id=challenge_id,
            idempotency_key="act-approx-1",
        )
        s.commit()
        action_id = bundle.action.id
        assert bundle.action.approximate_period == "Early December"

    with db() as s:
        ao_svc = make_ao_svc(s)
        updated = ao_svc.correct_or_withdraw_action(
            user_id=owner_a,
            action_id=action_id,
            expected_version=1,
            operation="correct",
            date_precision="unknown",
            approximate_period=None,
            correction_reason="Date forgotten",
        )
        s.commit()
        assert updated.action.approximate_period is None

    with db() as s:
        row = s.execute(
            select(StyleRealWorldAction).where(StyleRealWorldAction.id == action_id)
        ).scalar_one()
        assert row.date_precision == "unknown"
        assert row.approximate_period is None
        assert row.occurred_on is None

    # 4. Report outcome with feedback_note, then clear feedback_note to NULL on SQL correction
    with db() as s:
        ao_svc = make_ao_svc(s)
        out_bundle = ao_svc.report_outcome(
            user_id=owner_a,
            action_id=action_id,
            outcome="satisfied",
            feedback_note="Held shape well",
            idempotency_key="out-1",
        )
        s.commit()
        outcome_id = out_bundle.outcome.id
        assert out_bundle.outcome.feedback_note == "Held shape well"

    # Second active outcome for same action rejected
    with db() as s:
        ao_svc = make_ao_svc(s)
        with pytest.raises(ApiError) as exc_dup:
            ao_svc.report_outcome(
                user_id=owner_a,
                action_id=action_id,
                outcome="unsatisfied",
                idempotency_key="out-2",
            )
        assert exc_dup.value.code == "CONFLICT"

    with db() as s:
        ao_svc = make_ao_svc(s)
        corrected = ao_svc.correct_or_withdraw_outcome(
            user_id=owner_a,
            outcome_id=outcome_id,
            expected_version=1,
            operation="correct",
            outcome="partially_satisfied",
            feedback_note="",
            correction_reason="Clearing note",
        )
        s.commit()
        assert corrected.outcome.feedback_note is None

    with db() as s:
        out_row = s.execute(
            select(StyleOutcomeRecord).where(StyleOutcomeRecord.id == outcome_id)
        ).scalar_one()
        assert out_row.outcome == "partially_satisfied"
        assert out_row.feedback_note is None

    # 5. Withdraw outcome -> new outcome allowed; withdraw action -> outcome reporting blocked
    with db() as s:
        ao_svc = make_ao_svc(s)
        ao_svc.correct_or_withdraw_outcome(
            user_id=owner_a,
            outcome_id=outcome_id,
            expected_version=2,
            operation="withdraw",
            correction_reason="Retracted",
        )
        s.commit()

    with db() as s:
        ao_svc = make_ao_svc(s)
        re_reported = ao_svc.report_outcome(
            user_id=owner_a,
            action_id=action_id,
            outcome="satisfied",
            idempotency_key="out-3",
        )
        s.commit()
        assert re_reported.outcome.lifecycle_state == "active"

    # 6. Owner isolation & account deletion cascade (owner_a deleted, owner_b preserved)
    with db() as s:
        ao_svc = make_ao_svc(s)
        ao_svc.report_action(
            user_id=owner_b,
            action_type="wore_selected_outfit",
            title="Owner B outfit",
            explicitly_confirmed=True,
            date_precision="exact",
            occurred_on=date(2026, 12, 10),
        )
        s.commit()

    with db() as s:
        user_a = s.execute(select(Users).where(Users.id == owner_a)).scalar_one()
        s.delete(user_a)
        s.commit()

    with db() as s:
        assert s.execute(select(StyleChallenge).where(StyleChallenge.user_id == owner_a)).all() == []
        assert s.execute(select(StyleRealWorldAction).where(StyleRealWorldAction.user_id == owner_a)).all() == []
        assert s.execute(select(StyleOutcomeRecord).where(StyleOutcomeRecord.user_id == owner_a)).all() == []
        assert len(s.execute(select(StyleRealWorldAction).where(StyleRealWorldAction.user_id == owner_b)).all()) == 1


def test_h05_5_d_concurrency_scenarios_postgresql(db):
    """Covers H05.5-D concurrent idempotency, version conflict, active outcome, and goal-removal races."""
    from app.api.errors import ApiError
    from app.application.style_actions_outcomes import StyleActionOutcomeService
    from app.application.style_challenges import StyleChallengeService
    from app.application.users import UpdatePreferences
    from app.infrastructure.db.repositories import (
        StyleChallengeRepositorySQL,
        StyleOutcomeRepositorySQL,
        StylePreparationTaskRepositorySQL,
        StyleRealWorldActionRepositorySQL,
        StyleRoutineRepositorySQL,
        UserStateRepositorySQL,
        WardrobeItemRepositorySQL,
    )

    with db() as s:
        owner = _seed_user(s, label="h055d-conc")
    goal_id = _seed_goal(db, owner)

    # Scenario 1: Concurrent duplicate challenge accept with same idempotency_key
    barrier_1 = Barrier(2)

    def accept_worker():
        barrier_1.wait(timeout=5)
        with db() as s:
            svc = StyleChallengeService(
                challenges=StyleChallengeRepositorySQL(s),
                user_state=UserStateRepositorySQL(s),
                wardrobe=WardrobeItemRepositorySQL(s),
                routines=StyleRoutineRepositorySQL(s),
            )
            rec = svc.accept_or_dismiss(
                user_id=owner,
                challenge_key="create_hairstyle_shortlist",
                action="accept",
                explicitly_accepted=True,
                idempotency_key="conc-ch-1",
            )
            s.commit()
            return rec.id

    with ThreadPoolExecutor(max_workers=2) as pool:
        f1 = pool.submit(accept_worker)
        f2 = pool.submit(accept_worker)
        id1, id2 = f1.result(), f2.result()
    assert id1 == id2

    # Scenario 2: Concurrent challenge version update -> 1 succeeds, 1 raises CONFLICT
    barrier_2 = Barrier(2)

    def update_ch_worker():
        barrier_2.wait(timeout=5)
        try:
            with db() as s:
                svc = StyleChallengeService(
                    challenges=StyleChallengeRepositorySQL(s),
                    user_state=UserStateRepositorySQL(s),
                    wardrobe=WardrobeItemRepositorySQL(s),
                    routines=StyleRoutineRepositorySQL(s),
                )
                svc.update_challenge(
                    user_id=owner,
                    challenge_id=id1,
                    expected_version=1,
                    action="pause",
                )
                s.commit()
                return "ok"
        except ApiError as exc:
            return exc.code

    with ThreadPoolExecutor(max_workers=2) as pool:
        res2 = sorted([pool.submit(update_ch_worker).result() for _ in range(2)] if False else [
            f.result() for f in [pool.submit(update_ch_worker), pool.submit(update_ch_worker)]
        ])
    assert res2 == ["CONFLICT", "ok"]

    # Scenario 3: Concurrent duplicate action report with same idempotency_key
    barrier_3 = Barrier(2)

    def report_action_worker():
        barrier_3.wait(timeout=5)
        with db() as s:
            svc = StyleActionOutcomeService(
                actions=StyleRealWorldActionRepositorySQL(s),
                outcomes=StyleOutcomeRepositorySQL(s),
                challenges=StyleChallengeRepositorySQL(s),
                user_state=UserStateRepositorySQL(s),
                wardrobe=WardrobeItemRepositorySQL(s),
            )
            b = svc.report_action(
                user_id=owner,
                action_type="received_haircut",
                title="Concurrent haircut",
                explicitly_confirmed=True,
                date_precision="exact",
                occurred_on=date(2026, 12, 12),
                idempotency_key="conc-act-1",
            )
            s.commit()
            return b.action.id

    with ThreadPoolExecutor(max_workers=2) as pool:
        a1 = pool.submit(report_action_worker)
        a2 = pool.submit(report_action_worker)
        act_id1, act_id2 = a1.result(), a2.result()
    assert act_id1 == act_id2

    # Scenario 4: Concurrent outcome reports on same action -> 1 succeeds, 1 CONFLICT
    barrier_4 = Barrier(2)

    def report_outcome_worker(idx: int):
        barrier_4.wait(timeout=5)
        try:
            with db() as s:
                svc = StyleActionOutcomeService(
                    actions=StyleRealWorldActionRepositorySQL(s),
                    outcomes=StyleOutcomeRepositorySQL(s),
                    challenges=StyleChallengeRepositorySQL(s),
                    user_state=UserStateRepositorySQL(s),
                    wardrobe=WardrobeItemRepositorySQL(s),
                )
                svc.report_outcome(
                    user_id=owner,
                    action_id=act_id1,
                    outcome="satisfied",
                    idempotency_key=f"conc-out-{idx}",
                )
                s.commit()
                return "ok"
        except ApiError as exc:
            return exc.code

    with ThreadPoolExecutor(max_workers=2) as pool:
        fo1 = pool.submit(report_outcome_worker, 1)
        fo2 = pool.submit(report_outcome_worker, 2)
        res4 = sorted([fo1.result(), fo2.result()])
    assert res4 == ["CONFLICT", "ok"]

    # Scenario 5: Concurrent goal removal vs action linking that goal -> deterministic serialization
    with db() as s:
        profile_ver = UserStateRepositorySQL(s).get_profile(user_id=owner).version

    barrier_5 = Barrier(2)

    def remove_goal_worker():
        barrier_5.wait(timeout=5)
        try:
            with db() as s:
                uc = UpdatePreferences(
                    user_state=UserStateRepositorySQL(s),
                    tasks=StylePreparationTaskRepositorySQL(s),
                    routines=StyleRoutineRepositorySQL(s),
                    challenges=StyleChallengeRepositorySQL(s),
                    actions=StyleRealWorldActionRepositorySQL(s),
                )
                uc(
                    user_id=owner,
                    expected_version=profile_ver,
                    structured_goal_edit={
                        "action": "remove",
                        "goalId": str(goal_id),
                    },
                )
                s.commit()
                return "removed"
        except ApiError as exc:
            return f"remove:{exc.code}"

    def link_action_worker():
        barrier_5.wait(timeout=5)
        try:
            with db() as s:
                svc = StyleActionOutcomeService(
                    actions=StyleRealWorldActionRepositorySQL(s),
                    outcomes=StyleOutcomeRepositorySQL(s),
                    challenges=StyleChallengeRepositorySQL(s),
                    user_state=UserStateRepositorySQL(s),
                    wardrobe=WardrobeItemRepositorySQL(s),
                )
                svc.report_action(
                    user_id=owner,
                    action_type="completed_occasion_prep",
                    title="Goal-linked action",
                    explicitly_confirmed=True,
                    date_precision="unknown",
                    goal_id=goal_id,
                    idempotency_key="conc-goal-act",
                )
                s.commit()
                return "linked"
        except ApiError as exc:
            return f"link:{exc.code}"

    with ThreadPoolExecutor(max_workers=2) as pool:
        fr = pool.submit(remove_goal_worker)
        fl = pool.submit(link_action_worker)
        r_res, l_res = fr.result(), fl.result()
    assert (r_res, l_res) in {
        ("removed", "link:NOT_FOUND"),
        ("remove:CONFLICT", "linked"),
    }

    # Scenario 6: Action withdrawal vs outcome creation -> deterministic serialization
    with db() as s:
        svc = StyleActionOutcomeService(
            actions=StyleRealWorldActionRepositorySQL(s),
            outcomes=StyleOutcomeRepositorySQL(s),
            challenges=StyleChallengeRepositorySQL(s),
            user_state=UserStateRepositorySQL(s),
            wardrobe=WardrobeItemRepositorySQL(s),
        )
        act_w1 = svc.report_action(
            user_id=owner,
            action_type="received_haircut",
            title="Withdraw vs outcome",
            explicitly_confirmed=True,
            date_precision="unknown",
        ).action
        s.commit()

    barrier_6 = Barrier(2)

    def withdraw_act_worker():
        barrier_6.wait(timeout=5)
        with db() as s:
            svc = StyleActionOutcomeService(
                actions=StyleRealWorldActionRepositorySQL(s),
                outcomes=StyleOutcomeRepositorySQL(s),
                user_state=UserStateRepositorySQL(s),
            )
            svc.correct_or_withdraw_action(
                user_id=owner,
                action_id=act_w1.id,
                expected_version=1,
                operation="withdraw",
            )
            s.commit()
            return "withdrawn"

    def create_outcome_worker():
        barrier_6.wait(timeout=5)
        try:
            with db() as s:
                svc = StyleActionOutcomeService(
                    actions=StyleRealWorldActionRepositorySQL(s),
                    outcomes=StyleOutcomeRepositorySQL(s),
                    user_state=UserStateRepositorySQL(s),
                )
                svc.report_outcome(
                    user_id=owner,
                    action_id=act_w1.id,
                    outcome="satisfied",
                    idempotency_key="conc-w-out",
                )
                s.commit()
                return "outcome_created"
        except ApiError as exc:
            return f"outcome:{exc.code}"

    with ThreadPoolExecutor(max_workers=2) as pool:
        fw6 = pool.submit(withdraw_act_worker)
        fo6 = pool.submit(create_outcome_worker)
        w6_res, o6_res = fw6.result(), fo6.result()
    assert (w6_res, o6_res) in {
        ("withdrawn", "outcome:CONFLICT"),
        ("withdrawn", "outcome_created"),
    }

    # Scenario 7: Action withdrawal vs linked maintenance creation + withdrawn-action presentation
    from app.application.style_routines import StyleRoutineService
    from app.infrastructure.db.repositories import StyleRoutineCheckInRepositorySQL

    with db() as s:
        svc = StyleActionOutcomeService(
            actions=StyleRealWorldActionRepositorySQL(s),
            outcomes=StyleOutcomeRepositorySQL(s),
            user_state=UserStateRepositorySQL(s),
        )
        act_w2 = svc.report_action(
            user_id=owner,
            action_type="received_haircut",
            title="Withdraw vs maintenance",
            explicitly_confirmed=True,
            date_precision="unknown",
        ).action
        s.commit()

    barrier_7 = Barrier(2)

    def withdraw_act2_worker():
        barrier_7.wait(timeout=5)
        with db() as s:
            svc = StyleActionOutcomeService(
                actions=StyleRealWorldActionRepositorySQL(s),
                outcomes=StyleOutcomeRepositorySQL(s),
                user_state=UserStateRepositorySQL(s),
            )
            svc.correct_or_withdraw_action(
                user_id=owner,
                action_id=act_w2.id,
                expected_version=1,
                operation="withdraw",
            )
            s.commit()
            return "withdrawn"

    def create_maint_worker():
        barrier_7.wait(timeout=5)
        try:
            with db() as s:
                r_svc = StyleRoutineService(
                    routines=StyleRoutineRepositorySQL(s),
                    check_ins=StyleRoutineCheckInRepositorySQL(s),
                    user_state=UserStateRepositorySQL(s),
                    actions=StyleRealWorldActionRepositorySQL(s),
                )
                r_svc.create_routine(
                    user_id=owner,
                    title="Haircut upkeep",
                    domain="hair",
                    schedule_kind="weekly",
                    weekdays=[1],
                    timezone_name="UTC",
                    linked_resource_id=str(act_w2.id),
                    linked_resource_type="reported_action",
                    idempotency_key="conc-maint-w2",
                )
                s.commit()
                return "maint_created"
        except ApiError as exc:
            return f"maint:{exc.code}"

    with ThreadPoolExecutor(max_workers=2) as pool:
        fw7 = pool.submit(withdraw_act2_worker)
        fm7 = pool.submit(create_maint_worker)
        w7_res, m7_res = fw7.result(), fm7.result()
    assert (w7_res, m7_res) in {
        ("withdrawn", "maint:NOT_FOUND"),
        ("withdrawn", "maint_created"),
    }
    if m7_res == "maint_created":
        with db() as s:
            r_svc = StyleRoutineService(
                routines=StyleRoutineRepositorySQL(s),
                check_ins=StyleRoutineCheckInRepositorySQL(s),
                user_state=UserStateRepositorySQL(s),
                actions=StyleRealWorldActionRepositorySQL(s),
            )
            bundles = r_svc.list_routines(user_id=owner)
            linked = [b for b in bundles if b.routine.linked_resource_id == str(act_w2.id)]
            assert linked and linked[0].linked_resource_status == "withdrawn"

    # Scenario 8: Legacy goal removal vs linked challenge acceptance
    goal_id2 = _seed_goal(db, owner)
    with db() as s:
        profile_ver2 = UserStateRepositorySQL(s).get_profile(user_id=owner).version

    barrier_8 = Barrier(2)

    def remove_goal2_worker():
        barrier_8.wait(timeout=5)
        try:
            with db() as s:
                uc = UpdatePreferences(
                    user_state=UserStateRepositorySQL(s),
                    tasks=StylePreparationTaskRepositorySQL(s),
                    routines=StyleRoutineRepositorySQL(s),
                    challenges=StyleChallengeRepositorySQL(s),
                    actions=StyleRealWorldActionRepositorySQL(s),
                )
                uc(
                    user_id=owner,
                    expected_version=profile_ver2,
                    structured_goal_edit={"action": "remove", "goalId": str(goal_id2)},
                )
                s.commit()
                return "removed"
        except ApiError as exc:
            return f"remove:{exc.code}"

    def link_challenge_worker():
        barrier_8.wait(timeout=5)
        try:
            with db() as s:
                svc = StyleChallengeService(
                    challenges=StyleChallengeRepositorySQL(s),
                    user_state=UserStateRepositorySQL(s),
                    wardrobe=WardrobeItemRepositorySQL(s),
                    routines=StyleRoutineRepositorySQL(s),
                )
                svc.accept_or_dismiss(
                    user_id=owner,
                    challenge_key="compare_appearance_references",
                    action="accept",
                    explicitly_accepted=True,
                    goal_id=goal_id2,
                    idempotency_key="conc-goal-ch",
                )
                s.commit()
                return "accepted"
        except ApiError as exc:
            return f"accept:{exc.code}"

    with ThreadPoolExecutor(max_workers=2) as pool:
        fr8 = pool.submit(remove_goal2_worker)
        fc8 = pool.submit(link_challenge_worker)
        r8_res, c8_res = fr8.result(), fc8.result()
    assert (r8_res, c8_res) in {
        ("removed", "accept:NOT_FOUND"),
        ("remove:CONFLICT", "accepted"),
    }

    # Scenario 9: Concurrent outcome corrections -> 1 succeeds, 1 CONFLICT
    with db() as s:
        svc = StyleActionOutcomeService(
            actions=StyleRealWorldActionRepositorySQL(s),
            outcomes=StyleOutcomeRepositorySQL(s),
            user_state=UserStateRepositorySQL(s),
        )
        act_corr_9 = svc.report_action(
            user_id=owner,
            action_type="received_haircut",
            title="Outcome correction race",
            explicitly_confirmed=True,
            date_precision="unknown",
        ).action
        b_out = svc.report_outcome(
            user_id=owner,
            action_id=act_corr_9.id,
            outcome="partially_satisfied",
            idempotency_key="conc-out-base",
        )
        s.commit()
        out_id_conc = b_out.outcome.id

    barrier_9 = Barrier(2)

    def correct_outcome_worker(choice: str):
        barrier_9.wait(timeout=5)
        try:
            with db() as s:
                svc = StyleActionOutcomeService(
                    actions=StyleRealWorldActionRepositorySQL(s),
                    outcomes=StyleOutcomeRepositorySQL(s),
                    user_state=UserStateRepositorySQL(s),
                )
                svc.correct_or_withdraw_outcome(
                    user_id=owner,
                    outcome_id=out_id_conc,
                    expected_version=1,
                    operation="correct",
                    outcome=choice,
                )
                s.commit()
                return "ok"
        except ApiError as exc:
            return exc.code

    with ThreadPoolExecutor(max_workers=2) as pool:
        fo9_1 = pool.submit(correct_outcome_worker, "satisfied")
        fo9_2 = pool.submit(correct_outcome_worker, "unsatisfied")
        res9 = sorted([fo9_1.result(), fo9_2.result()])
    assert res9 == ["CONFLICT", "ok"]

    # Scenario 10: Challenge completion vs withdrawal -> 1 succeeds, 1 CONFLICT
    with db() as s:
        ch_svc = StyleChallengeService(
            challenges=StyleChallengeRepositorySQL(s),
            user_state=UserStateRepositorySQL(s),
            wardrobe=WardrobeItemRepositorySQL(s),
            routines=StyleRoutineRepositorySQL(s),
        )
        ch_rec = ch_svc.accept_or_dismiss(
            user_id=owner,
            challenge_key="explore_color_coordination",
            action="accept",
            explicitly_accepted=True,
            idempotency_key="conc-ch-cw",
        )
        ver = ch_rec.version
        for step in ch_rec.activities_state:
            ch_rec = ch_svc.update_challenge(
                user_id=owner,
                challenge_id=ch_rec.id,
                expected_version=ver,
                step_id=step["stepId"],
                step_completed=True,
                evidence_confirmed=True,
            )
            ver = ch_rec.version
        s.commit()
        ch_cw_id = ch_rec.id
        ch_cw_ver = ch_rec.version

    barrier_10 = Barrier(2)

    def complete_or_withdraw_ch(action_name: str):
        barrier_10.wait(timeout=5)
        try:
            with db() as s:
                ch_svc = StyleChallengeService(
                    challenges=StyleChallengeRepositorySQL(s),
                    user_state=UserStateRepositorySQL(s),
                    wardrobe=WardrobeItemRepositorySQL(s),
                    routines=StyleRoutineRepositorySQL(s),
                )
                ch_svc.update_challenge(
                    user_id=owner,
                    challenge_id=ch_cw_id,
                    expected_version=ch_cw_ver,
                    action=action_name,
                    evidence_confirmed=True,
                )
                s.commit()
                return f"{action_name}:ok"
        except ApiError as exc:
            return f"{action_name}:{exc.code}"

    with ThreadPoolExecutor(max_workers=2) as pool:
        fc10_1 = pool.submit(complete_or_withdraw_ch, "complete")
        fc10_2 = pool.submit(complete_or_withdraw_ch, "withdraw")
        res10 = sorted([fc10_1.result(), fc10_2.result()])
    assert tuple(res10) in {
        ("complete:ok", "withdraw:CONFLICT"),
        ("complete:CONFLICT", "withdraw:ok"),
    }

    # Scenario 11: Account deletion vs dependent record creation -> clean 404 or cascade, zero orphans
    with db() as s:
        ephemeral_owner = _seed_user(s, label="h055d-del-conc")

    barrier_11 = Barrier(2)

    def delete_user_worker():
        barrier_11.wait(timeout=5)
        with db() as s:
            from app.infrastructure.db.repositories import AuthRepositorySQL
            AuthRepositorySQL(s).delete_account(user_id=ephemeral_owner)
            s.commit()
            return "deleted"

    def create_dep_action_worker():
        barrier_11.wait(timeout=5)
        try:
            with db() as s:
                svc = StyleActionOutcomeService(
                    actions=StyleRealWorldActionRepositorySQL(s),
                    outcomes=StyleOutcomeRepositorySQL(s),
                    user_state=UserStateRepositorySQL(s),
                )
                svc.report_action(
                    user_id=ephemeral_owner,
                    action_type="received_haircut",
                    title="Race with account delete",
                    explicitly_confirmed=True,
                    date_precision="unknown",
                    idempotency_key="conc-del-act",
                )
                s.commit()
                return "created"
        except ApiError as exc:
            return f"action:{exc.code}"

    with ThreadPoolExecutor(max_workers=2) as pool:
        fd11 = pool.submit(delete_user_worker)
        fa11 = pool.submit(create_dep_action_worker)
        d11_res, a11_res = fd11.result(), fa11.result()
    assert (d11_res, a11_res) in {
        ("deleted", "action:NOT_FOUND"),
        ("deleted", "created"),
    }
    with db() as s:
        from sqlalchemy import select
        from app.infrastructure.db.models import StyleRealWorldAction
        assert s.execute(select(StyleRealWorldAction).where(StyleRealWorldAction.user_id == ephemeral_owner)).all() == []

    # Scenario 12: Conflicting payload on same idempotency_key -> CONFLICT
    with db() as s:
        svc = StyleActionOutcomeService(
            actions=StyleRealWorldActionRepositorySQL(s),
            outcomes=StyleOutcomeRepositorySQL(s),
            challenges=StyleChallengeRepositorySQL(s),
            user_state=UserStateRepositorySQL(s),
            wardrobe=WardrobeItemRepositorySQL(s),
        )
        try:
            svc.report_action(
                user_id=owner,
                action_type="received_haircut",
                title="Different payload on reused idempotency key",
                explicitly_confirmed=True,
                date_precision="unknown",
                idempotency_key="conc-act-1",
            )
            raise AssertionError("Expected idempotency_key_conflict")
        except ApiError as exc:
            assert exc.code == "CONFLICT"

    # Scenario 13: Concurrent action version updates -> 1 succeeds, 1 raises CONFLICT
    barrier_13 = Barrier(2)

    def update_action_worker(suffix: str):
        barrier_13.wait(timeout=5)
        try:
            with db() as s:
                svc = StyleActionOutcomeService(
                    actions=StyleRealWorldActionRepositorySQL(s),
                    outcomes=StyleOutcomeRepositorySQL(s),
                    challenges=StyleChallengeRepositorySQL(s),
                    user_state=UserStateRepositorySQL(s),
                    wardrobe=WardrobeItemRepositorySQL(s),
                )
                svc.correct_or_withdraw_action(
                    user_id=owner,
                    action_id=act_id1,
                    expected_version=1,
                    operation="correct",
                    title=f"Concurrent action edit {suffix}",
                )
                s.commit()
                return "ok"
        except ApiError as exc:
            return exc.code

    with ThreadPoolExecutor(max_workers=2) as pool:
        fa13_1 = pool.submit(update_action_worker, "A")
        fa13_2 = pool.submit(update_action_worker, "B")
        res13 = sorted([fa13_1.result(), fa13_2.result()])
    assert res13 == ["CONFLICT", "ok"]

    # Scenario 14: Outcome withdrawal vs new outcome report on same action -> deterministic serialization
    with db() as s:
        act_for_out = StyleActionOutcomeService(
            actions=StyleRealWorldActionRepositorySQL(s),
            outcomes=StyleOutcomeRepositorySQL(s),
            user_state=UserStateRepositorySQL(s),
        ).report_action(
            user_id=owner,
            action_type="received_haircut",
            title="Outcome withdraw vs report race",
            explicitly_confirmed=True,
            date_precision="unknown",
            idempotency_key="conc-act-14",
        )
        out_14 = StyleActionOutcomeService(
            actions=StyleRealWorldActionRepositorySQL(s),
            outcomes=StyleOutcomeRepositorySQL(s),
            user_state=UserStateRepositorySQL(s),
        ).report_outcome(
            user_id=owner,
            action_id=act_for_out.action.id,
            outcome="satisfied",
            idempotency_key="conc-out-14-init",
        )
        s.commit()
        act14_id = act_for_out.action.id
        out14_id = out_14.outcome.id

    barrier_14 = Barrier(2)

    def withdraw_out14():
        barrier_14.wait(timeout=5)
        with db() as s:
            svc = StyleActionOutcomeService(
                actions=StyleRealWorldActionRepositorySQL(s),
                outcomes=StyleOutcomeRepositorySQL(s),
                user_state=UserStateRepositorySQL(s),
            )
            svc.correct_or_withdraw_outcome(
                user_id=owner,
                outcome_id=out14_id,
                expected_version=1,
                operation="withdraw",
            )
            s.commit()
            return "withdrawn"

    def report_new_out14():
        barrier_14.wait(timeout=5)
        try:
            with db() as s:
                svc = StyleActionOutcomeService(
                    actions=StyleRealWorldActionRepositorySQL(s),
                    outcomes=StyleOutcomeRepositorySQL(s),
                    user_state=UserStateRepositorySQL(s),
                )
                svc.report_outcome(
                    user_id=owner,
                    action_id=act14_id,
                    outcome="partially_satisfied",
                    idempotency_key="conc-out-14-new",
                )
                s.commit()
                return "reported"
        except ApiError as exc:
            return f"report:{exc.code}"

    with ThreadPoolExecutor(max_workers=2) as pool:
        fw14 = pool.submit(withdraw_out14)
        fr14 = pool.submit(report_new_out14)
        w14_res, r14_res = fw14.result(), fr14.result()
    assert (w14_res, r14_res) in {
        ("withdrawn", "reported"),
        ("withdrawn", "report:CONFLICT"),
    }


def test_h05_5_d_mounted_fastapi_journey_maintenance_and_privacy(db):
    """Mounted FastAPI + PostgreSQL verification for challenges, maintenance routines, actions, outcomes, journey, isolation, and learning opt-out."""
    with db() as s:
        owner_a = _seed_user(s, label="h055d-api-a")
        owner_b = _seed_user(s, label="h055d-api-b")
    active_user = [owner_a]

    def _override_db():
        with db() as s:
            yield s

    app.dependency_overrides[get_db] = _override_db
    app.dependency_overrides[get_current_user_id] = lambda: active_user[0]
    try:
        client = TestClient(app)

        # 1. Challenge list & accept
        res = client.get("/v1/style-progress/challenges")
        assert res.status_code == 200

        res = client.post(
            "/v1/style-progress/challenges",
            json={
                "challengeKey": "create_hairstyle_shortlist",
                "action": "accept",
                "explicitlyAccepted": True,
                "idempotencyKey": "api-ch-1",
            },
        )
        assert res.status_code == 200
        challenge = res.json()["challenge"]
        ch_id = challenge["challengeId"]
        assert challenge["status"] == "active"

        # 2. Report two actions with identical occurredOn to verify deterministic tie-breaking + precision labels
        res_a1 = client.post(
            "/v1/style-progress/actions",
            json={
                "actionType": "received_haircut",
                "title": "Action One",
                "explicitlyConfirmed": True,
                "datePrecision": "exact",
                "occurredOn": "2026-12-12",
                "challengeId": ch_id,
                "idempotencyKey": "api-act-1",
            },
        )
        assert res_a1.status_code == 200
        act1_id = res_a1.json()["item"]["actionId"]

        res_a2 = client.post(
            "/v1/style-progress/actions",
            json={
                "actionType": "tried_grooming_change",
                "title": "Action Two",
                "explicitlyConfirmed": True,
                "datePrecision": "approximate",
                "approximatePeriod": "Mid December",
                "idempotencyKey": "api-act-2",
            },
        )
        assert res_a2.status_code == 200

        # 3. Maintenance reuse of existing StyleRoutine linked to reported_action
        res_m = client.post(
            "/v1/style-progress/routines",
            json={
                "title": "Bi-weekly neckline trim",
                "scheduleKind": "weekly",
                "weekdays": [1],
                "linkedResourceType": "reported_action",
                "linkedResourceId": act1_id,
                "idempotencyKey": "api-maint-1",
            },
        )
        assert res_m.status_code == 200
        assert res_m.json()["routine"]["linkedResourceType"] == "reported_action"

        # 4. Outcome report + Journey check
        res_out = client.post(
            f"/v1/style-progress/actions/{act1_id}/outcome",
            json={
                "outcome": "satisfied",
                "feedbackNote": "Clean taper",
                "idempotencyKey": "api-out-1",
            },
        )
        assert res_out.status_code == 200
        out_id = res_out.json()["item"]["outcome"]["outcomeId"]

        res_j = client.get("/v1/style-progress/journey")
        assert res_j.status_code == 200
        journey_items = res_j.json()["items"]
        assert len(journey_items) >= 3
        details = " | ".join(e["detail"] for e in journey_items)
        assert "2026-12-12" in details
        assert "Mid December" in details

        # 5. Cross-owner isolation (owner_b cannot access/mutate owner_a's challenge, action, or outcome)
        active_user[0] = owner_b
        assert client.patch(
            f"/v1/style-progress/challenges/{ch_id}",
            json={"expectedVersion": 1, "action": "pause"},
        ).status_code == 404
        assert client.patch(
            f"/v1/style-progress/actions/{act1_id}",
            json={"expectedVersion": 1, "operation": "withdraw"},
        ).status_code == 404
        assert client.patch(
            f"/v1/style-progress/outcomes/{out_id}",
            json={"expectedVersion": 1, "operation": "withdraw"},
        ).status_code == 404
        assert client.post(
            "/v1/style-progress/routines",
            json={
                "title": "Cross-owner action link",
                "scheduleKind": "daily",
                "linkedResourceType": "reported_action",
                "linkedResourceId": act1_id,
            },
        ).status_code == 404

        # 6. Learning opt-out preserves owner_a's actions/outcomes/journey intact
        active_user[0] = owner_a
        profile_res = client.get("/v1/users/me")
        assert profile_res.status_code == 200
        ver = profile_res.json()["version"]
        opt_out_res = client.post(
            "/v1/users/me/learning-controls",
            json={"expectedVersion": ver, "action": "disable"},
        )
        assert opt_out_res.status_code == 200
        assert opt_out_res.json()["learningControls"]["enabled"] is False

        assert len(client.get("/v1/style-progress/actions").json()["items"]) == 2
        assert len(client.get("/v1/style-progress/journey").json()["items"]) >= 3
    finally:
        app.dependency_overrides.clear()
