"""Actual writer boundary with PostgreSQL and test-only recording enabled."""

from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
from threading import Event
from time import monotonic
from types import SimpleNamespace

from PIL import Image
import pytest


def _jpeg_bytes(color: str = "white") -> bytes:
    buf = BytesIO()
    Image.new("RGB", (16, 16), color).save(buf, format="JPEG")
    return buf.getvalue()


_SYNTHETIC_JPEG = _jpeg_bytes("white")
_GUEST_JPEG = _jpeg_bytes("gray")
from sqlalchemy import delete, event, select, text
from sqlalchemy.orm import Session

from app.application.analysis import (
    CreateGroomingRun, CreateHairstyleImageRun, CreateHairstyleRun, CreateOutfitRun,
    EphemeralHairstyleAnalysis,
)
from app.application.facial_profile import FacialProfileService
from app.application.users import UpdatePreferences
from app.config.settings import get_settings
from app.domain.attribute_history import AttributeHistoryCollision, AttributeHistoryRunUnavailable
from app.domain.facial_profile import FacialAttributeEvidence, SharedFacialProfile
from app.domain.style_scalars import STYLE_PROFILE_DB_KEYS
from app.domain.value_objects import AppearanceProfile
from app.infrastructure.db.models import AnalysisRuns, UserAttributeHistory
from app.infrastructure.db.repositories import (
    AnalysisRunRepositorySQL, AttributeHistoryRepositorySQL, UserStateRepositorySQL,
)
from app.infrastructure.external.knowledge import CatalogKnowledgeSource
from tests.test_attribute_history import _owner, _run
from tests.test_c10_analysis_idempotency import MockImage, SpyGarmentPort
from tests.test_users_api import HEADERS, _seed_state, client


@pytest.fixture
def recording(monkeypatch):
    monkeypatch.setenv("FANSIVIBE_ENV", "test")
    monkeypatch.setenv("FANSIVIBE_ATTRIBUTE_HISTORY_ENABLED", "true")
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def _history(db, owner):
    with db() as session:
        return session.execute(
            select(UserAttributeHistory).where(UserAttributeHistory.user_id == owner)
            .order_by(
                UserAttributeHistory.recorded_at,
                UserAttributeHistory.profile_version_after,
                UserAttributeHistory.event_ordinal,
                UserAttributeHistory.id,
            )
        ).scalars().all()


def _face(value, confidence=0.82):
    return FacialAttributeEvidence(value=value, status="estimated", source="scan", confidence=confidence)


class _Appearance:
    adapter_id = "scan"

    def __init__(self):
        self.calls = 0

    def analyze(self, **kwargs):
        self.calls += 1
        return AppearanceProfile(
            faceShape="oval", skinTone="w01", face_shape_evidence=_face("oval", 0.6)
        )


@pytest.fixture
def measured(monkeypatch):
    monkeypatch.setattr(
        FacialProfileService, "run_mediapipe_safe",
        lambda *a, **kw: (SharedFacialProfile(
            face_shape=_face("heart"), forehead=_face("medium")
        ), None),
    )


def test_authenticated_patch_clear_get_and_cascade(db, recording):
    owner = _seed_state(db)
    payload = dict(faceShape="oval", skinTone="w02", bodyType="slim", hairType="curly",
                   hairDensity="dense", styleType="classic")
    response = client.patch("/v1/users/me", headers=HEADERS, json={"styleProfile": payload})
    assert response.status_code == 200
    assert response.json()["attributeEvidence"]["faceShape"]["confirmed_by_user"] is False
    rows = _history(db, owner)
    assert [row.attribute_key for row in rows] == list(STYLE_PROFILE_DB_KEYS)
    assert [row.event_ordinal for row in rows] == list(range(6))
    assert len({row.operation_key for row in rows}) == 1
    assert all(row.event_kind == "submission" and row.evidence["confirmed_by_user"] is False for row in rows)
    assert all((row.profile_version_before, row.profile_version_after) == (0, 1) for row in rows)

    # An identical scalar PATCH is a no-op (no version bump or duplicate history);
    # a changed scalar PATCH records a separate authenticated submission.
    identical = client.patch("/v1/users/me", headers=HEADERS, json={"styleProfile": {"faceShape": "oval"}})
    assert identical.status_code == 200
    assert identical.json()["version"] == 1
    assert len(_history(db, owner)) == 6
    assert client.patch("/v1/users/me", headers=HEADERS, json={"styleProfile": {"faceShape": "square"}}).status_code == 200
    assert _history(db, owner)[-1].operation_key != rows[0].operation_key
    for _ in range(2):
        assert client.patch("/v1/users/me", headers=HEADERS, json={"styleProfile": {"faceShape": None}}).status_code == 200
    clear = _history(db, owner)[-1]
    assert (clear.event_kind, clear.previous_value, clear.candidate_value, clear.accepted_value) == (
        "clear", "square", None, None,
    )
    assert client.get("/v1/users/me", headers=HEADERS).status_code == 200
    first = client.patch("/v1/users/me", headers=HEADERS, json={"preferredOccasions": ["casual"]})
    second = client.patch("/v1/users/me", headers=HEADERS, json={"preferredOccasions": ["casual"]})
    assert first.json()["version"] == second.json()["version"]
    assert len(_history(db, owner)) == 8
    assert client.delete("/v1/users/me", headers=HEADERS).status_code == 204
    assert _history(db, owner) == []


@pytest.mark.parametrize("initial", [True, False])
def test_scan_writers_record_one_selected_face_and_replay_the_run(db, recording, measured, initial):
    with db() as session:
        owner = _owner(session)
        session.commit()
        port = _Appearance()
        runs = AnalysisRunRepositorySQL(session)
        common = dict(runs=runs, knowledge=CatalogKnowledgeSource(), appearance_port=port,
                      user_state=UserStateRepositorySQL(session))
        scan = CreateOutfitRun(**common, garment_port=SpyGarmentPort()) if initial else CreateHairstyleImageRun(**common)
        run_id = scan(user_id=owner, image=MockImage(_SYNTHETIC_JPEG), idempotency_key="verified-run")
        run = runs.get_for_user(user_id=owner, run_id=run_id)
        assert run.status == "completed", run
        if initial:
            assert run.result["profile_persistence"] == "saved"
        assert scan(user_id=owner, image=MockImage(_SYNTHETIC_JPEG), idempotency_key="verified-run") == run_id
        assert port.calls == 1
        state = common["user_state"].get_profile(user_id=owner)
        assert state.version == 1
        assert state.style_profile["face_shape"] == "heart"
        assert state.style_profile["facial_profile"]["subjects"]["forehead"]["value"] == "medium"
        assert state.style_profile["facial_profile"]["subjects"]["face_shape"]["value"] == "heart"
        face, skin = _history(db, owner)
        assert face.operation_key == skin.operation_key == face.source_run_id == skin.source_run_id == run_id
        assert face.attribute_key == "face_shape"
        assert (face.event_kind, face.candidate_value, face.evidence["confidence"]) == ("observation", "heart", 0.82)
        assert skin.attribute_key == "skin_tone" and skin.accepted_value == "w01"
        assert (face.profile_version_before, face.profile_version_after) == (0, 1)

        repeat_run_id = scan(
            user_id=owner, image=MockImage(_SYNTHETIC_JPEG), idempotency_key="distinct-run"
        )
        assert repeat_run_id != run_id
    all_rows = _history(db, owner)
    assert len(all_rows) == 4
    repeated_face = next(row for row in all_rows if row.attribute_key == "face_shape"
                         and row.operation_key == repeat_run_id)
    assert repeated_face.previous_value == repeated_face.candidate_value == repeated_face.accepted_value == "heart"
    assert repeated_face.profile_version_after == 2


def test_profile_reuse_and_guest_analysis_do_not_record_history(db, recording, measured):
    with db() as session:
        owner = _owner(session)
        session.commit()
        repo = UserStateRepositorySQL(session)
        runs = AnalysisRunRepositorySQL(session)
        common = dict(runs=runs, user_state=repo, knowledge=CatalogKnowledgeSource())
        CreateHairstyleRun(**common)(user_id=owner)
        grooming = CreateGroomingRun(**common)
        for journey in ("beard", "grooming"):
            grooming(user_id=owner, manual_inputs={"journey": journey})
        FacialProfileService(user_state=repo).mark_journey_completed(user_id=owner, journey="initial")
        EphemeralHairstyleAnalysis(
            knowledge=CatalogKnowledgeSource(), appearance_port=_Appearance()
        )(image=MockImage(_GUEST_JPEG))
        assert _history(db, owner) == []


def test_reprocessing_records_only_a_genuine_new_interpretation(db, recording, monkeypatch):
    with db() as session:
        owner = _owner(session)
        session.commit()
        repo = UserStateRepositorySQL(session)
        service = FacialProfileService(user_state=repo)
        run = _run(session, owner)
        session.commit()
        assert repo.update_style_profile(
            user_id=owner, source_run_id=str(run), face_shape="oval",
            facial_profile=SharedFacialProfile(
                face_shape=_face("oval", 0.6), raw_measurements_snapshot={"fixture": True},
            ).to_dict(),
        )
        monkeypatch.setattr(service._interpreter, "reprocess", lambda *a, **k: SimpleNamespace(
            profile=SharedFacialProfile(face_shape=FacialAttributeEvidence(
                value="heart", status="estimated", source="scan", confidence=0.9,
                algorithm_version="v2",
            ))
        ))
        service.reprocess_stored_measurements(user_id=owner)
        latest = _history(db, owner)[-1]
        assert latest.event_kind == "reprocessing" and latest.operation_key != run
        assert latest.source_run_id is None and latest.evidence["algorithm_version"] == "v2"
        assert latest.evidence.get("observed_at") is None
        UpdatePreferences(user_state=repo)(user_id=owner, style_profile={"faceShape": None})
        service.reprocess_stored_measurements(user_id=owner)
        assert len(_history(db, owner)) == 3
        assert "face_shape" not in repo.get_profile(user_id=owner).style_profile


def test_required_history_failure_rolls_back_and_retry_reuses_run(db, recording, measured, monkeypatch):
    with db() as session:
        owner = _owner(session)
        run_id = _run(session, owner)
        session.commit()
        repo = UserStateRepositorySQL(session)
        service = FacialProfileService(user_state=repo)
        before = repo.get_profile(user_id=owner)
        append = AttributeHistoryRepositorySQL.append

        def fail_after_insert(self, **kwargs):
            append(self, **kwargs)
            raise RuntimeError("injected history failure")

        def write():
            return service.analyze_and_persist(
                user_id=owner, source_run_id=str(run_id), journey="hairstyle",
                image_bytes=b"synthetic", appearance_profile=AppearanceProfile(faceShape="oval"),
                include_scalar_observations=True,
            )

        with monkeypatch.context() as patch:
            patch.setattr(AttributeHistoryRepositorySQL, "append", fail_after_insert)
            with pytest.raises(RuntimeError, match="injected history failure"):
                write()
        after = repo.get_profile(user_id=owner)
        assert (after.version, after.style_profile) == (before.version, before.style_profile)
        assert _history(db, owner) == []
        write()
        with pytest.raises(AttributeHistoryCollision):
            write()
        only, = _history(db, owner)
        assert only.operation_key == run_id and only.candidate_value == "heart"


def test_failed_profile_write_leaves_no_history(db, recording):
    with db() as session:
        owner = _owner(session)
        session.commit()
        connection = session.connection()

        @event.listens_for(connection, "before_cursor_execute")
        def fail(conn, cursor, statement, parameters, context, executemany):
            if statement.startswith("UPDATE user_state"):
                raise RuntimeError("injected profile failure")

        with pytest.raises(RuntimeError, match="injected profile failure"):
            UpdatePreferences(user_state=UserStateRepositorySQL(session))(
                user_id=owner, style_profile={"faceShape": "round"}
            )
    assert _history(db, owner) == []


def test_concurrent_manual_write_rejects_scan_without_recording_it(db, recording, measured):
    with db() as session:
        owner = _owner(session)
        run_id = _run(session, owner)
        session.commit()
    started = Event()
    pids = {}

    def analysis():
        with db() as session:
            session.execute(text("SET LOCAL statement_timeout = '8s'"))
            pids["analysis"] = session.scalar(text("SELECT pg_backend_pid()"))
            started.set()
            return FacialProfileService(user_state=UserStateRepositorySQL(session)).analyze_and_persist(
                user_id=owner, journey="initial", source_run_id=str(run_id),
                image_bytes=b"synthetic", include_scalar_observations=True,
                appearance_profile=AppearanceProfile(faceShape="oval", skinTone="w01"),
            )

    with ThreadPoolExecutor(max_workers=1) as workers:
        with db.kw["bind"].begin() as connection, Session(
            bind=connection, join_transaction_mode="create_savepoint"
        ) as session:
            pid = session.scalar(text("SELECT pg_backend_pid()"))
            UpdatePreferences(user_state=UserStateRepositorySQL(session))(
                user_id=owner, style_profile={"faceShape": "square", "hairType": "curly"}
            )
            future = workers.submit(analysis)
            assert started.wait(5)
            with db() as observer:
                deadline = monotonic() + 5
                while monotonic() < deadline:
                    if pid in observer.scalar(text("SELECT pg_blocking_pids(:pid)"), {"pid": pids["analysis"]}):
                        break
                else:
                    pytest.fail("analysis did not wait for the locked manual write")
        future.result(timeout=9)
    rows = _history(db, owner)
    assert [(row.attribute_key, row.accepted_value, row.outcome) for row in rows] == [
        ("face_shape", "square", "accepted"), ("hair_type", "curly", "accepted"),
        ("skin_tone", "w01", "accepted"),
    ]
    assert rows[-1].source_run_id == run_id
    with db() as session:
        style = UserStateRepositorySQL(session).get_style_profile(user_id=owner)
        assert style["face_shape"] == "square" and style["hair_type"] == "curly"
        assert style["facial_profile"]["subjects"]["forehead"]["value"] == "medium"


def test_analysis_writer_refuses_foreign_and_pruned_run_ids(db, recording):
    with db() as session:
        owner, other = _owner(session), _owner(session)
        run_id, foreign_id = _run(session, owner), _run(session, other)
        session.commit()
        repo = UserStateRepositorySQL(session)
        with pytest.raises(AttributeHistoryRunUnavailable):
            repo.update_style_profile(
                user_id=owner, face_shape="round", source_run_id=str(foreign_id)
            )
        assert repo.get_profile(user_id=owner).version == 0
        assert repo.update_style_profile(user_id=owner, face_shape="round", source_run_id=str(run_id))
        session.execute(delete(AnalysisRuns).where(AnalysisRuns.id == run_id))
        session.commit()
        with pytest.raises(AttributeHistoryRunUnavailable):
            repo.update_style_profile(user_id=owner, face_shape="heart", source_run_id=str(run_id))
        assert repo.get_profile(user_id=owner).style_profile["face_shape"] == "round"
    retained, = _history(db, owner)
    assert retained.source_run_id is None and retained.operation_key == run_id
    assert retained.accepted_value == "round"
    assert _history(db, other) == []


def test_guest_snapshot_save_is_authenticated_and_does_not_promote_history(db, recording, measured):
    owner = _seed_state(db)
    snapshot = EphemeralHairstyleAnalysis(
        knowledge=CatalogKnowledgeSource(), appearance_port=_Appearance()
    )(image=MockImage(_GUEST_JPEG))
    # The existing Save conversion removes the transient run identifier.
    appearance = dict(snapshot["appearance"])
    appearance.pop("sourceRunId", None)
    payload = {"title": "Guest look", "sourceContext": "hairstyle", "snapshot": {"appearance": appearance}}
    key = {"Idempotency-Key": "guest-conversion"}
    assert client.post("/v1/looks/saved", headers=key, json=payload).status_code == 401
    saved = client.post("/v1/looks/saved", headers={**HEADERS, **key}, json=payload)
    assert saved.status_code == 201
    owner_looks = client.get("/v1/looks/saved", headers=HEADERS)
    assert owner_looks.status_code == 200 and owner_looks.json()["total"] == 1
    assert _history(db, owner) == []
