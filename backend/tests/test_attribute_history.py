"""PostgreSQL tests for the disconnected scalar history foundation."""

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import os
from threading import Event
from time import monotonic
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from pydantic import ValidationError
from sqlalchemy import cast, create_engine, delete, func, insert, inspect, select, text, update
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.domain.attribute_history import (
    AttributeEventKind as Kind,
    AttributeHistoryCollision,
    AttributeHistoryEvent,
    AttributeHistoryEvidence,
    AttributeOutcome as Outcome,
    AttributeReason,
    EvidenceLimitation,
)
from app.domain.style_scalars import STYLE_PROFILE_DB_KEYS
from app.infrastructure.db.models import AnalysisRuns, UserAttributeHistory, Users, UserState
from app.infrastructure.db.repositories import AttributeHistoryRepositorySQL, AuthRepositorySQL
from tests.conftest import TEST_DATABASE_URL


def _owner(session):
    user = Users(auth_provider="dev", auth_subject=str(uuid4()), display_name="History fixture")
    session.add(user)
    session.flush()
    session.add(UserState(user_id=user.id, style_profile={"face_shape": "oval"}))
    return user.id


def _run(session, user_id):
    run = AnalysisRuns(user_id=user_id, run_type="hairstyle", engine_version="test")
    session.add(run)
    session.flush()
    return run.id


def _event(**changes):
    values = dict(
        attribute_key="face_shape", event_kind=Kind.OBSERVATION, outcome=Outcome.ACCEPTED,
        previous_value=None, candidate_value="oval", accepted_value="oval",
        profile_version_before=0, profile_version_after=1, operation_key=uuid4(), event_ordinal=0,
    )
    return AttributeHistoryEvent(**(values | changes))


def test_writer_missing_schema_fails_closed_at_0041(monkeypatch):
    if os.getenv("FANSIVIBE_VERIFY_HISTORY_MIGRATION") != "1":
        pytest.skip("explicit permission and isolated migration runner required")
    from sqlalchemy.exc import ProgrammingError
    from app.application.users import ApplyAttributeAction, UpdatePreferences
    from app.config.settings import get_settings
    from app.infrastructure.db.repositories import UserStateRepositorySQL

    engine = create_engine(TEST_DATABASE_URL)
    with Session(engine) as session:
        assert session.scalar(text("SELECT current_database()")) == "fansivibe_disposable_test"
        assert session.scalar(text("SELECT version_num FROM alembic_version")) == "0041"
        assert session.scalar(text("SELECT to_regclass('user_attribute_history')")) is None
        owner = _owner(session)
        session.commit()
        try:
            repo = UserStateRepositorySQL(session)
            monkeypatch.setenv("FANSIVIBE_ENV", "test")
            monkeypatch.delenv("FANSIVIBE_ATTRIBUTE_HISTORY_ENABLED", raising=False)
            get_settings.cache_clear()
            assert not repo.records_attribute_history
            before = UpdatePreferences(user_state=repo)(
                user_id=owner, style_profile={"faceShape": "square"}
            )
            before = ApplyAttributeAction(user_state=repo)(
                user_id=owner, attribute="faceShape", action="confirm",
                expected_value="square", expected_version=before.version, replacement_value=None,
            )
            assert before.style_profile["_provenance_face_shape"]["confirmed_by_user"] is True
            monkeypatch.setenv("FANSIVIBE_ATTRIBUTE_HISTORY_ENABLED", "true")
            get_settings.cache_clear()
            with pytest.raises(ProgrammingError, match="user_attribute_history"):
                UpdatePreferences(user_state=repo)(
                    user_id=owner, style_profile={"faceShape": "round"}
                )
            after = repo.get_profile(user_id=owner)
            assert after.style_profile == before.style_profile
            assert after.version == before.version
        finally:
            session.rollback()
            session.execute(delete(Users).where(Users.id == owner))
            session.commit()
            get_settings.cache_clear()
    engine.dispose()


def test_migration_0041_upgrade_downgrade_reupgrade():
    if os.getenv("FANSIVIBE_VERIFY_HISTORY_MIGRATION") != "1":
        pytest.skip("explicit permission and isolated migration runner required")
    assert TEST_DATABASE_URL
    engine = create_engine(TEST_DATABASE_URL)
    config = Config("alembic.ini")
    config.attributes["configure_logger"] = False

    def snapshot():
        with engine.connect() as connection:
            assert connection.scalar(text("SELECT current_database()")) == "fansivibe_disposable_test"
            revision = connection.scalar(text("SELECT version_num FROM alembic_version"))
            state = connection.execute(select(UserState.__table__).order_by(UserState.user_id)).all()
            runs = connection.execute(select(AnalysisRuns.__table__).order_by(AnalysisRuns.id)).all()
            return revision, state, runs

    try:
        assert snapshot()[0] == "0041"
        before_tables = set(inspect(engine).get_table_names())
        with Session(engine) as session, session.begin():
            user_id = _owner(session)
            session.flush()
            session.execute(
                update(UserState).where(UserState.user_id == user_id).values(
                    version=3, style_profile={
                        "face_shape": "oval",
                        "_provenance_face_shape": {"value": "oval", "source": "user", "confidence": None},
                    },
                )
            )
            run_id = _run(session, user_id)
            assert session.scalar(select(
                func.complete_analysis_run(
                    run_id, user_id, "completed", cast(
                        {"result": "preserve"}, JSONB,
                    )
                )
            ))
        _, states, runs = snapshot()
        try:
            command.upgrade(config, "0042")
            assert snapshot() == ("0042", states, runs)
            inspector = inspect(engine)
            assert set(inspector.get_table_names()) == before_tables | {"user_attribute_history"}
            table = UserAttributeHistory.__table__
            assert {c["name"] for c in inspector.get_columns(table.name)} == set(table.c.keys())
            assert {c["name"] for c in inspector.get_check_constraints(table.name)} == {
                c.name for c in table.constraints if c.name and c.name.startswith("ck_")
            }
            assert {i["name"] for i in inspector.get_indexes(table.name)} == {
                *(i.name for i in table.indexes), "uq_user_attribute_history_operation",
            }
            assert {tuple(fk["constrained_columns"]) for fk in inspector.get_foreign_keys(table.name)} == {
                ("user_id",), ("user_id", "source_run_id"),
            }
            assert "uq_analysis_runs_owner_id" in {
                c["name"] for c in inspector.get_unique_constraints("analysis_runs")
            }
            with Session(engine) as session, session.begin():
                repo = AttributeHistoryRepositorySQL(session)
                assert repo.list_for_attribute(user_id=user_id, attribute_key="face_shape") == []
                repo.append(user_id=user_id, event=_event(source_run_id=run_id))

            command.downgrade(config, "0041")
            assert snapshot() == ("0041", states, runs)
            assert set(inspect(engine).get_table_names()) == before_tables
            assert "uq_analysis_runs_owner_id" not in {
                c["name"] for c in inspect(engine).get_unique_constraints("analysis_runs")
            }
            command.upgrade(config, "0042")
            assert snapshot() == ("0042", states, runs)
            with Session(engine) as session:
                assert AttributeHistoryRepositorySQL(session).list_for_attribute(
                    user_id=user_id, attribute_key="face_shape"
                ) == []
        finally:
            with Session(engine) as session, session.begin():
                session.execute(delete(Users).where(Users.id == user_id))
    finally:
        engine.dispose()


def test_evidence_and_event_inputs_exclude_sensitive_metadata():
    with pytest.raises(ValidationError):
        AttributeHistoryEvidence(raw_measurements={"matrix": [1]})
    with pytest.raises(ValidationError):
        AttributeHistoryEvidence(limitations=("untrusted text",))
    with pytest.raises(ValidationError):
        AttributeHistoryEvidence(source="users/private/storage")
    with pytest.raises(ValidationError):
        AttributeHistoryEvidence(confirmed_at=datetime.now(timezone.utc))
    with pytest.raises(ValidationError):
        _event(attribute_key="forehead")
    with pytest.raises(ValidationError):
        _event(operation_key="raw personal text")


def test_all_six_attributes_and_lifecycle_events(db):
    with db() as session, session.begin():
        user_id = _owner(session)
        repo = AttributeHistoryRepositorySQL(session)
        values = ("oval", "w02", "slim", "curly", "dense", "classic")
        operation = uuid4()
        for ordinal, (attribute, value) in enumerate(zip(STYLE_PROFILE_DB_KEYS, values, strict=True)):
            item = _event(
                attribute_key=attribute, candidate_value=value, accepted_value=value,
                operation_key=operation, event_ordinal=ordinal,
            )
            record, created = repo.append(user_id=user_id, event=item)
            assert created and record.evidence is None and record.recorded_at.tzinfo
            assert repo.list_for_attribute(user_id=user_id, attribute_key=attribute) == [record]

        moment = datetime.now(timezone.utc)
        for item in (
            _event(previous_value="oval", evidence=AttributeHistoryEvidence(
                source="vision", confidence=None, limitations=(EvidenceLimitation.POSE,),
            )),
            _event(event_kind=Kind.SUBMISSION, candidate_value="heart", accepted_value="heart"),
            _event(event_kind=Kind.CORRECTION, previous_value="heart"),
            _event(event_kind=Kind.CONFIRMATION, previous_value="oval", evidence=AttributeHistoryEvidence(
                source="user", confirmed_by_user=True, confirmed_at=moment,
            )),
            _event(outcome=Outcome.REJECTED, previous_value="square", accepted_value="square",
                   profile_version_after=0, reason_code=AttributeReason.USER_PROTECTED),
            _event(outcome=Outcome.REJECTED, previous_value="square", candidate_value=None,
                   accepted_value="square", profile_version_after=0,
                   reason_code=AttributeReason.INSUFFICIENT_EVIDENCE),
            _event(event_kind=Kind.CLEAR, previous_value="oval", candidate_value=None, accepted_value=None),
            _event(event_kind=Kind.REPROCESSING, evidence=AttributeHistoryEvidence(
                source="mediapipe", analysis_timestamp=moment, algorithm_version="v2",
            )),
        ):
            record, created = repo.append(user_id=user_id, event=item)
            assert created
            assert type(item).model_validate(record.model_dump(exclude={"user_id", "id", "recorded_at"})) == item


def test_database_rejects_unsupported_fields_and_invalid_reconciliation(db):
    with db() as session, session.begin():
        user_id = _owner(session)
        base = _event().model_dump(exclude={"evidence"})
        for patch in (
            {"attribute_key": "forehead"}, {"event_kind": "freshness"},
            {"outcome": "ignored"}, {"event_ordinal": -1},
            {"profile_version_after": -1}, {"reason_code": "arbitrary"},
            {"outcome": "rejected"}, {"event_kind": "clear"},
            {"evidence": {"provider_payload": {"key": "private"}}},
            {"evidence": {"limitations": ["private text"]}},
            {"evidence": {"confidence": {"image": [0]}}},
            {"evidence": {"confidence": 2}},
            {"evidence": {"source": "users/private/storage"}},
            {"evidence": {"analysis_timestamp": "arbitrary private text"}},
            {"evidence": {"observed_at": "2026-02-30T12:00:00Z"}},
            {"evidence": {"status": "arbitrary"}},
            {"evidence": {"confirmed_at": "2026-12-02T12:00:00Z"}},
        ):
            with pytest.raises(IntegrityError), session.begin_nested():
                session.execute(insert(UserAttributeHistory).values(**(base | patch), user_id=user_id))


def test_owner_run_linkage_and_deletion(db):
    with db() as session, session.begin():
        owner, other = _owner(session), _owner(session)
        run_id = _run(session, owner)
        repo = AttributeHistoryRepositorySQL(session)
        item = _event(source_run_id=run_id, evidence=AttributeHistoryEvidence(
            source="vision", confidence=0.82,
        ))
        linked, _ = repo.append(user_id=owner, event=item)
        assert linked.source_run_id == run_id
        assert repo.list_for_attribute(user_id=other, attribute_key="face_shape") == []
        with pytest.raises(IntegrityError), session.begin_nested():
            repo.append(user_id=other, event=item)
        with pytest.raises(IntegrityError), session.begin_nested():
            repo.append(user_id=uuid4(), event=_event())
        other_record, _ = repo.append(user_id=other, event=_event())
        skin, _ = repo.append(user_id=owner, event=_event(
            attribute_key="skin_tone", candidate_value="w02", accepted_value="w02",
        ))
        ordered = sorted((linked, skin), key=lambda record: (record.recorded_at, record.id), reverse=True)
        assert repo.list_for_owner(user_id=owner, limit=1) == ordered[:1]
        assert repo.list_for_owner(user_id=owner, limit=1, offset=1) == ordered[1:]
        assert repo.list_for_owner(user_id=owner, attribute_key="skin_tone") == [skin]
        session.execute(delete(AnalysisRuns).where(AnalysisRuns.id == run_id))
        unlinked, = repo.list_for_attribute(user_id=owner, attribute_key="face_shape")
        assert unlinked.id == linked.id
        assert unlinked.source_run_id is None and unlinked.evidence == linked.evidence
        assert AuthRepositorySQL(session).delete_account(user_id=owner)
        assert repo.list_for_attribute(user_id=owner, attribute_key="face_shape") == []
        assert repo.list_for_attribute(user_id=other, attribute_key="face_shape") == [other_record]
        assert repo.list_for_owner(user_id=owner) == []
        assert repo.list_for_owner(user_id=other) == [other_record]


def test_replay_and_conflicting_duplicate(db):
    with db() as session, session.begin():
        owner, other = _owner(session), _owner(session)
        repo = AttributeHistoryRepositorySQL(session)
        item = _event()
        record, _ = repo.append(user_id=owner, event=item)
        assert repo.append(user_id=owner, event=item) == (record, False)
        assert repo.append(user_id=other, event=item)[1] is True
        with pytest.raises(AttributeHistoryCollision):
            repo.append(user_id=owner, event=item.model_copy(update={"profile_version_after": 2}))


@pytest.mark.parametrize("conflicting", [False, True])
def test_concurrent_duplicate_waits_and_reports_replay_or_collision(db, conflicting):
    with db() as session, session.begin():
        owner = _owner(session)

    started = Event()
    pid = {}
    item = _event()
    incoming = item.model_copy(update={"profile_version_after": 2}) if conflicting else item

    def competitor():
        with db() as session, session.begin():
            session.execute(text("SET LOCAL statement_timeout = '8s'"))
            pid["second"] = session.scalar(text("SELECT pg_backend_pid()"))
            started.set()
            return AttributeHistoryRepositorySQL(session).append(user_id=owner, event=incoming)

    with ThreadPoolExecutor(max_workers=1) as workers, db() as first:
        first_pid = first.scalar(text("SELECT pg_backend_pid()"))
        record, created = AttributeHistoryRepositorySQL(first).append(user_id=owner, event=item)
        assert created
        future = workers.submit(competitor)
        try:
            assert started.wait(5)
            with db() as observer:
                deadline = monotonic() + 5
                while monotonic() < deadline:
                    if first_pid in observer.scalar(
                        text("SELECT pg_blocking_pids(:pid)"), {"pid": pid["second"]}
                    ):
                        break
                else:
                    pytest.fail("the duplicate insert did not wait for its competing transaction")
            first.commit()
        finally:
            first.rollback()
        if conflicting:
            with pytest.raises(AttributeHistoryCollision):
                future.result(timeout=9)
        else:
            assert future.result(timeout=9) == (record, False)


@pytest.mark.parametrize("inject_failure", [False, True])
def test_profile_and_history_share_caller_transaction(db, inject_failure):
    with db() as session, session.begin():
        owner = _owner(session)

    class InjectedFailure(Exception):
        pass

    def write(session):
        session.execute(update(UserState).where(UserState.user_id == owner).values(
            version=1, style_profile={"face_shape": "round"},
        ))
        AttributeHistoryRepositorySQL(session).append(
            user_id=owner, event=_event(previous_value="oval", candidate_value="round", accepted_value="round"),
        )
        with db() as observer:
            assert observer.get(UserState, owner).style_profile == {"face_shape": "oval"}
            assert AttributeHistoryRepositorySQL(observer).list_for_attribute(
                user_id=owner, attribute_key="face_shape"
            ) == []
        if inject_failure:
            raise InjectedFailure()

    if inject_failure:
        with pytest.raises(InjectedFailure), db() as session, session.begin():
            write(session)
    else:
        with db() as session, session.begin():
            write(session)

    with db() as observer:
        profile = observer.get(UserState, owner)
        history = AttributeHistoryRepositorySQL(observer).list_for_attribute(
            user_id=owner, attribute_key="face_shape"
        )
        assert profile.style_profile == {"face_shape": "oval" if inject_failure else "round"}
        assert profile.version == (0 if inject_failure else 1)
        assert len(history) == (0 if inject_failure else 1)


def test_pruned_run_replay_reproduces_strict_append_collision(db):
    with db() as session, session.begin():
        owner = _owner(session)
        run_id = _run(session, owner)
        repo = AttributeHistoryRepositorySQL(session)
        observation = _event(source_run_id=run_id)
        first, _ = repo.append(user_id=owner, event=observation)
        session.execute(delete(AnalysisRuns).where(AnalysisRuns.id == run_id))
        retained, = repo.list_for_attribute(user_id=owner, attribute_key="face_shape")
        assert retained.id == first.id and retained.source_run_id is None
        with pytest.raises(AttributeHistoryCollision):
            repo.append(user_id=owner, event=observation)
