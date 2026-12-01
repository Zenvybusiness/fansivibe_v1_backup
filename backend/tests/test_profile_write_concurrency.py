"""Deterministic interleavings over independent PostgreSQL sessions."""

from uuid import uuid4

import pytest
from sqlalchemy import event, select, text

from app.application.facial_profile import FacialProfileService
from app.application.users import UpdatePreferences
from app.domain.facial_profile import FacialAttributeEvidence, SharedFacialProfile
from app.infrastructure.db.models import Users, UserState
from app.infrastructure.db.repositories import UserStateRepositorySQL


@pytest.fixture
def owner(db):
    with db() as session:
        user = Users(auth_provider="dev", auth_subject=str(uuid4()), display_name="Owner")
        session.add(user)
        session.flush()
        user_id = user.id
        session.add(UserState(user_id=user_id))
        session.commit()
    return user_id


def evidence(value, *, confidence=0.8):
    return FacialAttributeEvidence(
        value=value, status="estimated", source="scan", confidence=confidence
    )


def stored(db, owner):
    with db() as session:
        return session.get(UserState, owner).style_profile


def test_scalar_observation_reconciles_with_concurrent_manual_correction(db, owner):
    with db() as analysis, db() as manual:
        connection = analysis.connection()
        corrected = False

        @event.listens_for(connection, "before_cursor_execute")
        def before_select(conn, cursor, statement, parameters, context, executemany):
            nonlocal corrected
            if "FROM user_state" in statement and "FOR UPDATE" in statement and not corrected:
                corrected = True
                UpdatePreferences(user_state=UserStateRepositorySQL(manual))(
                    user_id=owner, style_profile={"faceShape": "square"}
                )

        @event.listens_for(connection, "after_cursor_execute")
        def after_select(conn, cursor, statement, parameters, context, executemany):
            nonlocal corrected
            if statement.startswith("SELECT user_state.style_profile") and not corrected:
                corrected = True
                UpdatePreferences(user_state=UserStateRepositorySQL(manual))(
                    user_id=owner, style_profile={"faceShape": "square"}
                )

        assert UserStateRepositorySQL(analysis).update_style_profile(
            user_id=owner, face_shape="oval", source_run_id="scan"
        )
        assert corrected

    profile = stored(db, owner)
    assert profile["face_shape"] == "square"
    assert profile["_provenance_face_shape"]["source"] == "user"


def test_facial_observation_reconciles_after_newer_sibling_is_written(db, owner, monkeypatch):
    with db() as first, db() as second:
        service = FacialProfileService(user_state=UserStateRepositorySQL(first))
        newer = SharedFacialProfile(forehead=evidence("medium"))

        def analyze(**kwargs):
            assert UserStateRepositorySQL(second).update_style_profile(
                user_id=owner, facial_profile=newer.to_dict()
            )
            return SharedFacialProfile(cheekbones=evidence("moderate")), None

        monkeypatch.setattr(service, "run_mediapipe_safe", analyze)
        service.analyze_and_persist(user_id=owner, journey="initial", image_bytes=b"test")

    profile = SharedFacialProfile.from_dict(stored(db, owner)["facial_profile"])
    assert profile.cheekbones.value == "moderate"
    assert profile.forehead.value == "medium"


def test_journey_completion_cannot_restore_cleared_face_or_lose_other_journey(
    db, owner, monkeypatch
):
    with db() as first, db() as second:
        repo = UserStateRepositorySQL(first)
        assert repo.update_style_profile(
            user_id=owner, face_shape="oval",
            facial_profile=SharedFacialProfile(face_shape=evidence("oval")).to_dict(),
        )
        other = UserStateRepositorySQL(second)
        read = repo.get_style_profile
        cleared = False

        def clear_and_complete():
            nonlocal cleared
            if cleared:
                return
            cleared = True
            UpdatePreferences(user_state=other)(user_id=owner, style_profile={"faceShape": None})
            FacialProfileService(user_state=other).mark_journey_completed(
                user_id=owner, journey="grooming"
            )

        def stale_read(**kwargs):
            result = read(**kwargs)
            clear_and_complete()
            return result

        monkeypatch.setattr(repo, "get_style_profile", stale_read)

        @event.listens_for(first.connection(), "before_cursor_execute")
        def before_lock(conn, cursor, statement, parameters, context, executemany):
            if "FROM user_state" in statement and "FOR UPDATE" in statement:
                clear_and_complete()

        FacialProfileService(user_state=repo).mark_journey_completed(
            user_id=owner, journey="beard"
        )
        assert cleared

    style = stored(db, owner)
    assert "face_shape" not in style
    assert "_provenance_face_shape" not in style
    profile = SharedFacialProfile.from_dict(style["facial_profile"])
    assert profile.face_shape.value is None
    assert set(profile.journey_completions) == {"beard", "grooming"}


@pytest.mark.parametrize("manual_first", [True, False])
def test_blocked_writer_preserves_manual_authority_and_unrelated_fields(
    db, owner, manual_first
):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Event
    from time import monotonic

    first_updated = Event()
    release_first = Event()
    second_started_write = Event()
    pids = {}

    def worker(index, manual):
        with db() as session:
            connection = session.connection()
            session.execute(text("SET LOCAL statement_timeout = '9s'"))
            pids[index] = session.scalar(text("SELECT pg_backend_pid()"))

            @event.listens_for(connection, "before_cursor_execute")
            def before_write(conn, cursor, statement, parameters, context, many):
                if index == 1 and (
                    statement.startswith("UPDATE user_state") or "FOR UPDATE" in statement
                ):
                    second_started_write.set()

            @event.listens_for(connection, "after_cursor_execute")
            def after_write(conn, cursor, statement, parameters, context, many):
                if index == 0 and statement.startswith("UPDATE user_state"):
                    first_updated.set()
                    assert release_first.wait(8), "timed out waiting to release first writer"

            repo = UserStateRepositorySQL(session)
            if manual:
                return UpdatePreferences(user_state=repo)(
                    user_id=owner, style_profile={"faceShape": "square", "hairType": "curly"}
                )
            return repo.update_style_profile(
                user_id=owner, face_shape="oval", skin_tone="w01",
                facial_profile=SharedFacialProfile(
                    face_shape=evidence("oval"), forehead=evidence("medium")
                ).to_dict(),
            )

    with ThreadPoolExecutor(max_workers=2) as executor:
        first = executor.submit(worker, 0, manual_first)
        try:
            assert first_updated.wait(5)
            second = executor.submit(worker, 1, not manual_first)
            assert second_started_write.wait(5)
            with db() as observer:
                deadline = monotonic() + 5
                while monotonic() < deadline:
                    blockers = observer.scalar(
                        text("SELECT pg_blocking_pids(:pid)"), {"pid": pids[1]}
                    )
                    if pids[0] in blockers:
                        break
                else:
                    pytest.fail("PostgreSQL did not observe the second writer waiting")
        finally:
            release_first.set()
        assert first.result(timeout=10)
        assert second.result(timeout=10)

    with db() as session:
        row = session.get(UserState, owner)
        assert row.version == 2
        profile = row.style_profile
        assert profile["face_shape"] == "square"
        assert profile["_provenance_face_shape"]["value"] == "square"
        assert profile["_provenance_face_shape"]["source"] == "user"
        assert profile["_provenance_face_shape"]["confidence"] is None
        assert profile["hair_type"] == "curly"
        assert profile["skin_tone"] == "w01"
        facial = SharedFacialProfile.from_dict(profile["facial_profile"])
        assert facial.face_shape.value is None
        assert facial.forehead.value == "medium"


def test_cas_reconciles_scalar_retry_and_refuses_stale_facial_replacement(db, owner):
    with db() as first, db() as second:
        repo = UserStateRepositorySQL(first)
        other = UserStateRepositorySQL(second)
        assert other.update_style_profile(
            user_id=owner, face_shape="square", confirmed_by_user=True,
            facial_profile=SharedFacialProfile(
                face_shape=FacialAttributeEvidence(
                    value="square", source="user", status="confirmed", confirmed_by_user=True
                ),
                forehead=evidence("medium"),
            ).to_dict(),
        )
        stale_facial = SharedFacialProfile(face_shape=evidence("oval")).to_dict()
        assert not repo.update_style_profile(
            user_id=owner, face_shape="oval", expected_version=0,
            facial_profile=stale_facial, max_retries=3,
        )
        assert not repo.update_style_profile(user_id=owner, facial_profile=stale_facial)
        assert not repo.update_style_profile(
            user_id=owner, body_type="slim", expected_version=0,
        )
        assert repo.update_style_profile(
            user_id=owner, face_shape="oval", body_type="slim",
            expected_version=0, max_retries=1,
        )
        assert not repo.update_style_profile(user_id=uuid4(), face_shape="oval")

    with db() as session:
        row = session.get(UserState, owner)
        assert row.version == 2
        profile = row.style_profile
        assert profile["face_shape"] == "square"
        assert profile["_provenance_face_shape"]["confirmed_by_user"] is True
        assert profile["body_type"] == "slim"
        facial = SharedFacialProfile.from_dict(profile["facial_profile"])
        assert facial.face_shape.value == "square"
        assert facial.face_shape.confirmed_by_user is True
        assert facial.forehead.value == "medium"


def test_failed_facial_write_rolls_back_scalar_provenance_and_snapshot(db, owner):
    from sqlalchemy.exc import DBAPIError

    with db() as first, db() as second:
        ran = False

        @event.listens_for(first.connection(), "after_cursor_execute")
        def abort_write(conn, cursor, statement, parameters, context, many):
            nonlocal ran
            if statement.startswith("UPDATE user_state"):
                ran = True
                cursor.execute("SELECT 1 / 0")

        repo = UserStateRepositorySQL(first)
        with pytest.raises(DBAPIError):
            repo.reconcile_facial_profile(
                user_id=owner,
                reconcile=lambda _: (
                    "oval", SharedFacialProfile(face_shape=evidence("oval")).to_dict()
                ),
            )
        assert ran
        own = first.get(UserState, owner)
        observed = second.get(UserState, owner)
        assert own.style_profile == observed.style_profile == {}
        assert own.version == observed.version == 0


def test_clear_during_reprocessing_rejects_old_measurements_but_allows_new_scan(
    db, owner, monkeypatch
):
    from types import SimpleNamespace

    with db() as analysis, db() as manual:
        repo = UserStateRepositorySQL(analysis)
        assert repo.update_style_profile(
            user_id=owner, face_shape="oval",
            facial_profile=SharedFacialProfile(
                face_shape=evidence("oval"), raw_measurements_snapshot={"capture": "old"}
            ).to_dict(),
        )
        service = FacialProfileService(user_state=repo)

        def reprocess(snapshot, **kwargs):
            UpdatePreferences(user_state=UserStateRepositorySQL(manual))(
                user_id=owner, style_profile={"faceShape": None}
            )
            return SimpleNamespace(profile=SharedFacialProfile(face_shape=evidence("round")))

        monkeypatch.setattr(service._interpreter, "reprocess", reprocess)
        profile, _ = service.reprocess_stored_measurements(user_id=owner)
        assert profile.face_shape.value is None
        assert "face_shape" not in stored(db, owner)

        monkeypatch.setattr(
            service, "run_mediapipe_safe",
            lambda **kwargs: (
                SharedFacialProfile(
                    face_shape=evidence("heart"),
                    raw_measurements_snapshot={"capture": "new"},
                ),
                None,
            ),
        )
        profile, _ = service.analyze_and_persist(
            user_id=owner, journey="initial", image_bytes=b"new"
        )
        assert profile.face_shape.value == "heart"

    style = stored(db, owner)
    assert style["face_shape"] == style["_provenance_face_shape"]["value"] == "heart"
    assert style["facial_profile"]["subjects"]["face_shape"]["value"] == "heart"
    assert style["facial_profile"]["raw_measurements_snapshot"] == {"capture": "new"}
