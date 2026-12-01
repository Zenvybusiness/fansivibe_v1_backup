"""History drafting and isolated integration with the current write boundary."""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from threading import Event
from time import monotonic
from uuid import uuid4

import pytest
from sqlalchemy import delete, text
from sqlalchemy.orm import Session

from app.application.facial_profile import FacialProfileService
from app.application.users import GetProfile, UpdatePreferences
from app.domain.attribute_history import (
    AttributeEventKind as Kind,
    AttributeHistoryCollision,
    AttributeHistoryEvidence,
    AttributeHistoryOperation,
    AttributeHistoryRunUnavailable,
    AttributeOutcome as Outcome,
    AttributeReason,
    EvidenceLimitation,
    ScalarHistoryDecision,
    build_attribute_history_events,
    history_evidence_from_facial,
)
from app.domain.facial_profile import FacialAttributeEvidence, SharedFacialProfile
from app.domain.ports.repositories import scalar_observation_rejection
from app.domain.style_scalars import STYLE_PROFILE_DB_KEYS
from app.infrastructure.db.models import AnalysisRuns, UserState
from app.infrastructure.db.repositories import AttributeHistoryRepositorySQL, UserStateRepositorySQL
from tests.test_attribute_history import _owner, _run


@pytest.mark.parametrize(
    ("kind", "outcome", "previous", "candidate", "accepted", "after"),
    [
        (Kind.OBSERVATION, Outcome.ACCEPTED, None, "oval", "oval", 4),
        (Kind.OBSERVATION, Outcome.ACCEPTED, "oval", "oval", "oval", 4),
        (Kind.OBSERVATION, Outcome.ACCEPTED, "oval", "square", "square", 4),
        (Kind.SUBMISSION, Outcome.ACCEPTED, "oval", "square", "square", 4),
        (Kind.OBSERVATION, Outcome.REJECTED, "oval", "square", "oval", 3),
        (Kind.OBSERVATION, Outcome.REJECTED, "oval", "oval", "oval", 3),
        (Kind.CLEAR, Outcome.ACCEPTED, "oval", None, None, 4),
        (Kind.REPROCESSING, Outcome.ACCEPTED, "oval", "square", "square", 4),
    ],
)
def test_lifecycle_builder_preserves_explicit_decision(
    kind, outcome, previous, candidate, accepted, after
):
    operation = AttributeHistoryOperation(key=uuid4())
    evidence = AttributeHistoryEvidence(
        source="user" if kind == Kind.SUBMISSION else "scan", confirmed_by_user=False,
    )
    decision = ScalarHistoryDecision(
        attribute_key="face_shape", event_kind=kind, outcome=outcome,
        previous_value=previous, candidate_value=candidate, accepted_value=accepted,
        profile_version_before=3, profile_version_after=after, evidence=evidence,
        reason_code=AttributeReason.LOWER_CONFIDENCE if outcome == Outcome.REJECTED else None,
    )
    event, = build_attribute_history_events(operation, [decision])
    assert event.operation_key == operation.key and event.source_run_id is None
    assert (event.event_kind, event.outcome) == (kind, outcome)
    assert (event.previous_value, event.candidate_value, event.accepted_value) == (
        previous, candidate, accepted,
    )
    assert (event.profile_version_before, event.profile_version_after) == (3, after)
    assert event.evidence.confidence is None and event.evidence.analysis_timestamp is None
    assert event.evidence.confirmed_by_user is False
    assert event.reason_code == decision.reason_code


def test_one_face_shape_per_operation_and_registry_ordinals():
    operation = AttributeHistoryOperation(key=uuid4())
    values = ("oval", "w02", "slim", "curly", "dense", "classic")
    decisions = [
        ScalarHistoryDecision(key, Kind.SUBMISSION, Outcome.ACCEPTED, None, value, value, 0, 1)
        for key, value in zip(STYLE_PROFILE_DB_KEYS, values, strict=True)
    ]
    events = build_attribute_history_events(operation, [*reversed(decisions), decisions[0]])
    assert [item.attribute_key for item in events] == list(STYLE_PROFILE_DB_KEYS)
    assert [item.event_ordinal for item in events] == list(range(6))
    assert build_attribute_history_events(operation, decisions[-1:]) == events[-1:]
    assert build_attribute_history_events(operation, decisions) == events
    with pytest.raises(AttributeHistoryCollision):
        build_attribute_history_events(operation, [
            decisions[0], replace(decisions[0], candidate_value="round", accepted_value="round"),
        ])
    with pytest.raises(ValueError, match="unsupported scalar"):
        build_attribute_history_events(operation, [replace(decisions[0], attribute_key="forehead")])
    absent_clear = replace(
        decisions[0], event_kind=Kind.CLEAR, candidate_value=None, accepted_value=None,
        profile_version_after=0,
    )
    assert build_attribute_history_events(operation, [absent_clear]) == ()
    assert build_attribute_history_events(operation, []) == ()


def test_facial_evidence_uses_only_known_metadata():
    candidate = FacialAttributeEvidence(
        value="square", source="ollama-vision-v1", status="estimated", confidence=0.82,
        model_version="model:v2", algorithm_version="users/private/object",
        capture_timestamp="2026-12-02T00:00:00+00:00",
        analysis_timestamp="2026-12-02T00:01:00+00:00",
        raw_measurements={"transformation_matrix": [1]},
        evidence=("provider secret",),
        limitations=("Model-reported confidence is uncalibrated.", "private text"),
        experimental=True,
    )
    typed = history_evidence_from_facial(candidate)
    assert typed.model_dump(mode="json", exclude_none=True) == {
        "source": "ollama-vision-v1", "status": "estimated", "confidence": 0.82,
        "analysis_timestamp": "2026-12-02T00:01:00Z", "confirmed_by_user": False,
        "model_version": "model:v2", "evidence_quality": "unknown",
        "limitations": ["uncalibrated_confidence", "experimental"],
    }
    no_time = history_evidence_from_facial(replace(candidate, analysis_timestamp="unknown"))
    assert no_time.analysis_timestamp is None
    assert EvidenceLimitation.EXPERIMENTAL in typed.limitations


def test_verified_analysis_replay_and_pruned_run_containment(db):
    with db() as session, session.begin():
        owner, other = _owner(session), _owner(session)
        run_id, different_run, foreign_run = (
            _run(session, owner), _run(session, owner), _run(session, other),
        )
        repo = AttributeHistoryRepositorySQL(session)
        with pytest.raises(AttributeHistoryRunUnavailable):
            repo.verified_analysis_operation(user_id=owner, run_id=foreign_run)
        operation = repo.verified_analysis_operation(user_id=owner, run_id=run_id)
        decision = ScalarHistoryDecision(
            "face_shape", Kind.OBSERVATION, Outcome.ACCEPTED, "oval", "square", "square", 2, 3,
            evidence=AttributeHistoryEvidence(source="scan", confidence=0.82),
        )
        event, = build_attribute_history_events(operation, [decision])
        record, created = repo.append(user_id=owner, event=event)
        assert created and record.source_run_id == run_id
        replay_operation = repo.verified_analysis_operation(user_id=owner, run_id=run_id)
        replay, = build_attribute_history_events(replay_operation, [decision])
        assert repo.append(user_id=owner, event=replay) == (record, False)

        session.execute(delete(AnalysisRuns).where(AnalysisRuns.id == run_id))
        with pytest.raises(AttributeHistoryRunUnavailable):
            repo.verified_analysis_operation(user_id=owner, run_id=run_id)
        with pytest.raises(AttributeHistoryRunUnavailable):
            repo.append(user_id=owner, event=replay)
        for conflicting in (
            replay.model_copy(update={"candidate_value": "round", "accepted_value": "round"}),
            replay.model_copy(update={"evidence": AttributeHistoryEvidence(source="other")}),
            replay.model_copy(update={"source_run_id": different_run}),
        ):
            with pytest.raises(AttributeHistoryCollision) as raised:
                repo.append(user_id=owner, event=conflicting)
            assert type(raised.value) is AttributeHistoryCollision
        retained, = repo.list_for_attribute(user_id=owner, attribute_key="face_shape")
        assert retained.id == record.id and retained.source_run_id is None
        assert retained.evidence == record.evidence
        assert repo.list_for_attribute(user_id=other, attribute_key="face_shape") == []


def _snapshot(db, owner):
    with db() as session:
        state = session.get(UserState, owner)
        return state.version, state.style_profile


class _InjectedFailure(Exception):
    pass


def test_facial_reconciliation_history_commits_or_rolls_back_and_retries(db):
    with db() as session, session.begin():
        owner = _owner(session)
        run_id = _run(session, owner)
        state = session.get(UserState, owner)
        state.style_profile = {
            "face_shape": "oval", "skin_tone": "w02",
            "facial_profile": SharedFacialProfile(
                forehead=FacialAttributeEvidence(value="medium", source="scan", status="estimated"),
            ).to_dict(),
        }
    original = _snapshot(db, owner)
    engine = db.kw["bind"]
    incoming = FacialAttributeEvidence(value="square", source="scan", status="estimated")
    before_and_decision = []

    def stage(inject_failure):
        with engine.begin() as connection, Session(
            bind=connection, join_transaction_mode="create_savepoint"
        ) as session:
            history = AttributeHistoryRepositorySQL(session)
            operation = history.verified_analysis_operation(user_id=owner, run_id=run_id)
            profile_repo = UserStateRepositorySQL(session)
            facial_service = FacialProfileService(user_state=profile_repo)
            before_version, before_style = profile_repo._lock_style_profile(owner)

            def reconcile(latest):
                current = facial_service.profile_from_style_dict(latest)
                merged = facial_service.merge_profiles(current, SharedFacialProfile(face_shape=incoming))
                assert merged.face_shape is incoming
                assert scalar_observation_rejection(latest, "face_shape", incoming.confidence) is None
                return merged.canonical_face_shape(), merged.to_dict()

            actual = profile_repo.reconcile_facial_profile(
                user_id=owner, reconcile=reconcile, source_run_id=str(run_id)
            )
            after_version, _ = profile_repo._lock_style_profile(owner)
            decision = ScalarHistoryDecision(
                "face_shape", Kind.OBSERVATION, Outcome.ACCEPTED,
                before_style["face_shape"], incoming.value, actual["face_shape"],
                before_version, after_version, evidence=history_evidence_from_facial(incoming),
            )
            staged, = build_attribute_history_events(operation, [decision, decision])
            before_and_decision.append(staged)
            history.append(user_id=owner, event=staged)
            session.commit()
            assert _snapshot(db, owner) == original
            if inject_failure:
                raise _InjectedFailure()

    with pytest.raises(_InjectedFailure):
        stage(inject_failure=True)
    assert _snapshot(db, owner) == original
    with db() as observer:
        assert AttributeHistoryRepositorySQL(observer).list_for_attribute(
            user_id=owner, attribute_key="face_shape"
        ) == []
    stage(inject_failure=False)
    assert before_and_decision[0] == before_and_decision[1]
    version, style = _snapshot(db, owner)
    assert version == 1
    assert style["face_shape"] == style["_provenance_face_shape"]["value"] == "square"
    assert style["skin_tone"] == "w02"
    facial = SharedFacialProfile.from_dict(style["facial_profile"])
    assert facial.face_shape.value == "square" and facial.forehead.value == "medium"
    with db() as observer:
        repo = AttributeHistoryRepositorySQL(observer)
        record, = repo.list_for_attribute(user_id=owner, attribute_key="face_shape")
        assert (record.profile_version_before, record.profile_version_after) == (0, 1)
        assert repo.append(user_id=owner, event=before_and_decision[1]) == (record, False)


def test_concurrent_manual_edit_is_used_for_rejection_history(db):
    with db() as session, session.begin():
        owner = _owner(session)
        run_id = _run(session, owner)

    engine = db.kw["bind"]
    started = Event()
    pids = {}

    def observe():
        with db() as session, session.begin():
            session.execute(text("SET LOCAL statement_timeout = '8s'"))
            pids["analysis"] = session.scalar(text("SELECT pg_backend_pid()"))
            history = AttributeHistoryRepositorySQL(session)
            operation = history.verified_analysis_operation(user_id=owner, run_id=run_id)
            started.set()
            version, style = UserStateRepositorySQL(session)._lock_style_profile(owner)
            candidate = FacialAttributeEvidence(
                value="round", status="estimated", source="scan", confidence=0.82,
            )
            rejection = scalar_observation_rejection(style, "face_shape", candidate.confidence)
            assert rejection == "user_protected"
            accepted = style["face_shape"]
            event, = build_attribute_history_events(operation, [
                ScalarHistoryDecision(
                    "face_shape", Kind.OBSERVATION, Outcome.REJECTED,
                    accepted, candidate.value, accepted, version, version,
                    evidence=history_evidence_from_facial(candidate),
                    reason_code=AttributeReason(rejection),
                ),
            ])
            return history.append(user_id=owner, event=event)[0]

    with ThreadPoolExecutor(max_workers=1) as workers:
        with engine.begin() as connection, Session(
            bind=connection, join_transaction_mode="create_savepoint"
        ) as session:
            first_pid = session.scalar(text("SELECT pg_backend_pid()"))
            UpdatePreferences(user_state=UserStateRepositorySQL(session))(
                user_id=owner, style_profile={"faceShape": "square", "hairType": "curly"},
            )
            future = workers.submit(observe)
            assert started.wait(5)
            with db() as inspector:
                deadline = monotonic() + 5
                while monotonic() < deadline:
                    if first_pid in inspector.scalar(
                        text("SELECT pg_blocking_pids(:pid)"), {"pid": pids["analysis"]}
                    ):
                        break
                else:
                    pytest.fail("analysis did not wait for the manual owner-row write")
        record = future.result(timeout=9)

    version, style = _snapshot(db, owner)
    assert version == record.profile_version_before == record.profile_version_after == 1
    assert record.previous_value == record.accepted_value == style["face_shape"] == "square"
    assert record.candidate_value == "round" and record.evidence.confidence == 0.82
    assert style["_provenance_face_shape"]["source"] == "user"
    assert style["_provenance_face_shape"]["confidence"] is None
    assert style["hair_type"] == "curly"


def test_history_collision_rolls_back_profile_and_failed_cas_stages_no_event(db):
    with db() as session, session.begin():
        owner = _owner(session)
        operation = AttributeHistoryOperation(key=uuid4())
        old_decision = ScalarHistoryDecision(
            "face_shape", Kind.SUBMISSION, Outcome.ACCEPTED, None, "oval", "oval", 0, 1,
        )
        old, = build_attribute_history_events(operation, [old_decision])
        AttributeHistoryRepositorySQL(session).append(user_id=owner, event=old)
    original = _snapshot(db, owner)

    with pytest.raises(AttributeHistoryCollision), db.kw["bind"].begin() as connection, Session(
        bind=connection, join_transaction_mode="create_savepoint"
    ) as session:
        profile = UserStateRepositorySQL(session)
        before, _ = profile._lock_style_profile(owner)
        assert not profile.update_style_profile(
            user_id=owner, face_shape="round", expected_version=before + 1
        )
        assert profile.update_style_profile(
            user_id=owner, face_shape="square", expected_version=before, source="user"
        )
        after, style = profile._lock_style_profile(owner)
        conflict, = build_attribute_history_events(operation, [
            ScalarHistoryDecision(
                "face_shape", Kind.SUBMISSION, Outcome.ACCEPTED, "oval",
                "square", style["face_shape"], before, after,
            ),
        ])
        AttributeHistoryRepositorySQL(session).append(user_id=owner, event=conflict)

    assert _snapshot(db, owner) == original
    with db() as session:
        saved, = AttributeHistoryRepositorySQL(session).list_for_attribute(
            user_id=owner, attribute_key="face_shape"
        )
        assert saved.accepted_value == "oval"


def test_projection_only_paths_still_do_not_record_history(db):
    with db() as session, session.begin():
        owner = _owner(session)
    with db() as session:
        repo = UserStateRepositorySQL(session)
        update = UpdatePreferences(user_state=repo)
        first = update(user_id=owner, preferred_occasions=["casual"])
        assert update(user_id=owner, preferred_occasions=["casual"]).version == first.version
        update(user_id=owner, settings={"units": "metric"})
        update(user_id=owner, style_profile={"faceShape": "square"})
        update(user_id=owner, style_profile={"hairDensity": None})
        facial = FacialProfileService(user_state=repo)
        facial.mark_journey_completed(user_id=owner, journey="beard")
        assert GetProfile(user_state=repo)(user_id=owner).style_profile["face_shape"] == "square"
        facial.get_profile(user_id=owner)
        history = AttributeHistoryRepositorySQL(session)
        assert all(not history.list_for_attribute(user_id=owner, attribute_key=key)
                   for key in STYLE_PROFILE_DB_KEYS)
