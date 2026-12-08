"""Explicit owner actions through the API and the PostgreSQL write boundary."""

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from threading import Event
from time import monotonic
from uuid import uuid4

import pytest
from sqlalchemy import event, text

from app.application.users import ApplyAttributeAction
from app.domain.attribute_history import AttributeHistoryOperation
from app.infrastructure.db.models import UserState
from app.infrastructure.db.repositories import AttributeHistoryRepositorySQL, UserStateRepositorySQL
from app.main import app
from tests.test_attribute_history import _run
from tests.test_attribute_history_writers import _history, recording  # noqa: F401
from tests.test_auth_api import _auth, _register
from tests.test_users_api import HEADERS, _seed_state, client

PATH = "/v1/users/me/attribute-actions"
STAMP = "2020-01-01T00:00:00+00:00"


def _payload(attribute="faceShape", value="oval", version=0, replacement=None):
    result = dict(attribute=attribute, action="confirm", expectedValue=value, expectedVersion=version)
    if replacement is not None:
        result.update(action="correct", replacementValue=replacement)
    return result


@pytest.mark.parametrize(("key", "wire", "old", "entered", "new", "ordinal"), [
    ("face_shape", "faceShape", "oval", " Rectangle ", "rectangular", 0),
    ("skin_tone", "skinTone", "w01", " W02 ", "w02", 1),
    ("body_type", "bodyType", "slim", " CURVY ", "curvy", 2),
    ("hair_type", "hairType", "straight", " WAVY ", "wavy", 3),
    ("hair_density", "hairDensity", "dense", " SPARSE ", "sparse", 4),
    ("style_type", "styleType", "classic", " Minimal ", "Minimal", 5),
])
def test_explicit_api_and_history_for_every_scalar(db, recording, key, wire, old, entered, new, ordinal):
    owner = _seed_state(db, {
        key: old, "_provenance_" + key: {
            "value": old, "source": "scan", "status": "estimated",
            "confidence": 0.72, "observed_at": STAMP, "model_version": "scan-v1",
        },
    }, preferences={"dislikes": "linen"})
    before = client.get("/v1/users/me", headers=HEADERS).json()
    confirm = _payload(wire, old)
    response = client.post(PATH, headers=HEADERS, json=confirm)
    assert response.status_code == 200, response.text
    profile = response.json()
    assert set(profile) == set(before)
    assert profile["version"] == 1
    assert profile["preferences"] == before["preferences"]
    assert profile["styleProfile"] == before["styleProfile"]
    evidence = profile["attributeEvidence"][wire]
    assert evidence["confirmed_by_user"] is True
    assert evidence["confirmation_method"] == "explicit"
    assert evidence["status"] == "confirmed"
    assert evidence["source"] == "scan"
    assert evidence["confidence"] == 0.72
    assert evidence["model_version"] == "scan-v1"
    assert evidence["observed_at"] == evidence["analysis_timestamp"] == STAMP
    assert datetime.fromisoformat(evidence["confirmed_at"]) > datetime.fromisoformat(STAMP)
    assert client.post(PATH, headers=HEADERS, json=confirm).status_code == 409
    repeated = client.post(PATH, headers=HEADERS, json={**confirm, "expectedVersion": 1})
    assert repeated.status_code == 200
    assert repeated.json() == profile
    assert client.post(PATH, headers=HEADERS, json=_payload(wire, old, 0, entered)).status_code == 409
    assert client.post(PATH, headers=HEADERS, json=_payload(wire, new, 1, entered)).status_code == 409
    response = client.post(PATH, headers=HEADERS, json=_payload(wire, old, 1, entered))
    assert response.status_code == 200, response.text
    profile = response.json()
    assert profile["version"] == 2
    assert profile["styleProfile"][wire] == new
    evidence = profile["attributeEvidence"][wire]
    assert (evidence["value"], evidence["source"], evidence["confirmed_by_user"]) == (new, "user", False)
    assert evidence["observed_at"]
    for absent in ("confidence", "confirmed_at", "confirmation_method", "analysis_timestamp", "source_run_id", "model_version"):
        assert evidence[absent] is None
    assert client.get("/v1/users/me", headers=HEADERS).json() == profile
    first, second = _history(db, owner)
    assert (first.event_kind, first.event_ordinal, first.previous_value,
            first.candidate_value, first.accepted_value) == ("confirmation", ordinal, old, old, old)
    assert first.evidence["confirmed_by_user"] is True
    assert first.evidence["confidence"] == 0.72
    assert first.evidence["confirmed_at"]
    assert (second.event_kind, second.event_ordinal, second.previous_value,
            second.candidate_value, second.accepted_value) == ("correction", ordinal, old, new, new)
    assert second.evidence["confirmed_by_user"] is False
    assert second.evidence.get("confidence") is None
    assert first.source_run_id is second.source_run_id is None
    assert first.operation_key != second.operation_key
    assert (first.profile_version_before, first.profile_version_after) == (0, 1)
    assert (second.profile_version_before, second.profile_version_after) == (1, 2)
    assert client.delete("/v1/users/me", headers=HEADERS).status_code == 204
    assert _history(db, owner) == []


def test_invalid_foreign_and_guest_requests(db, recording):
    owner = _seed_state(db, {"face_shape": "oval"})
    assert client.post(PATH, json=_payload()).status_code == 401
    registered = _register(f"{uuid4()}@example.com")
    assert registered.status_code == 201
    other = _auth(registered.json()["accessToken"])
    assert client.post(PATH, headers=other, json=_payload()).status_code == 404
    assert client.post(PATH, headers=other, json={**_payload(), "userId": str(owner)}).status_code == 422
    invalid = [
        _payload("forehead"), _payload(replacement="octagon"), _payload(replacement=" OVAL "),
        {**_payload(), "confidence": 1}, {**_payload(), "confirmedAt": STAMP},
        {**_payload(), "replacementValue": None}, {**_payload(), "action": "correct"},
        {**_payload(), "expectedVersion": True},
    ]
    for body in invalid:
        assert client.post(PATH, headers=HEADERS, json=body).status_code == 422, body
    profile = client.get("/v1/users/me", headers=HEADERS).json()
    assert profile["version"] == 0
    evidence = profile["attributeEvidence"]["faceShape"]
    assert evidence["source"] == "legacy"
    assert evidence["confidence"] is None
    assert evidence["confirmed_at"] is None
    assert _history(db, owner) == []


def test_legacy_confirmation_does_not_invent_time_or_geometry(db, recording):
    owner = _seed_state(db, {"face_shape": "Oval", "hair_type": "curly"})
    res = client.post(PATH, headers=HEADERS, json=_payload(value="Oval"))
    assert res.status_code == 200, res.text
    evidence = res.json()["attributeEvidence"]["faceShape"]
    assert evidence["source"] == "legacy"
    assert evidence["confirmed_by_user"] is True
    assert evidence["confirmation_method"] == "explicit"
    for name in ("observed_at", "analysis_timestamp", "confidence"):
        assert evidence[name] is None
    assert res.json()["attributeEvidence"]["hairType"]["confirmed_by_user"] is False
    facial = client.get("/v1/users/me/facial-profile?journey=hairstyle", headers=HEADERS).json()
    assert "facial_landmarks" in facial["assessment"]["missingSubjects"]
    assert facial["assessment"]["needsFacialScan"] is True
    assert _history(db, owner)[0].evidence.get("observed_at") is None


def test_explicit_confirmation_is_durable_and_ambiguous_history_is_not(db, recording):
    owner = _seed_state(db, {
        "face_shape": "oval",
        "_provenance_face_shape": {
            "value": "oval", "source": "scan", "status": "estimated",
            "confidence": 0.7, "observed_at": STAMP,
        },
        "skin_tone": "w01",
        "_provenance_skin_tone": {
            "value": "w01", "source": "user", "confirmed_by_user": True,
            "confirmed_at": STAMP,
        },
    })
    confirm = client.post(PATH, headers=HEADERS, json=_payload())
    assert confirm.status_code == 200
    for response in (confirm.json(), client.get("/v1/users/me", headers=HEADERS).json()):
        face = response["attributeEvidence"]["faceShape"]
        assert face["confirmed_by_user"] is True
        assert face["confirmation_method"] == "explicit"
        skin = response["attributeEvidence"]["skinTone"]
        assert skin["confirmed_by_user"] is True
        assert skin.get("confirmation_method") is None

    with db() as session:
        reloaded = UserStateRepositorySQL(session).get_profile(user_id=owner)
        assert reloaded is not None
        face = reloaded.style_profile["_provenance_face_shape"]
        assert face["confirmed_by_user"] is True
        assert face["confirmation_method"] == "explicit"

    corrected = client.post(
        PATH, headers=HEADERS, json=_payload(version=1, replacement="round"),
    )
    assert corrected.status_code == 200
    face = corrected.json()["attributeEvidence"]["faceShape"]
    assert face["confirmed_by_user"] is False
    assert face.get("confirmation_method") is None


def test_user_submission_and_facial_reprocessing_clear_explicit_confirmation(db, recording):
    owner = _seed_state(db, {
        "face_shape": "oval",
        "_provenance_face_shape": {
            "value": "oval", "source": "scan", "status": "estimated",
            "confidence": 0.7, "observed_at": STAMP,
        },
    })
    assert client.post(PATH, headers=HEADERS, json=_payload()).status_code == 200
    patched = client.patch(
        "/v1/users/me", headers=HEADERS, json={"styleProfile": {"faceShape": "Square"}},
    )
    assert patched.status_code == 200
    evidence = patched.json()["attributeEvidence"]["faceShape"]
    assert evidence["value"] == "square"
    assert evidence["confirmed_by_user"] is False
    assert evidence.get("confirmation_method") is None

    with db() as session:
        repo = UserStateRepositorySQL(session)
        profile = repo.reconcile_facial_profile(
            user_id=owner,
            reconcile=lambda style: ("heart", dict(style.get("facial_profile") or {})),
            scalar_observations={"face_shape": "heart"},
            observation_source="vision",
            reprocessing_operation=AttributeHistoryOperation(key=uuid4()),
        )
        session.commit()
    assert profile is not None
    refreshed = client.get("/v1/users/me", headers=HEADERS).json()
    face = refreshed["attributeEvidence"]["faceShape"]
    assert face["value"] == "square"
    assert face["source"] == "user"
    assert face["confirmed_by_user"] is False
    assert face.get("confirmation_method") is None


def test_reconcile_facial_profile_preserves_confirmed_and_updates_unprotected(db, recording):
    owner = _seed_state(db, {
        "face_shape": "oval",
        "_provenance_face_shape": {
            "value": "oval", "source": "scan", "status": "estimated",
            "confidence": None, "observed_at": STAMP,
        },
        "skin_tone": "w01",
    })
    with db() as session:
        repo = UserStateRepositorySQL(session)
        profile = repo.reconcile_facial_profile(
            user_id=owner,
            reconcile=lambda style: ("heart", dict(style.get("facial_profile") or {})),
            scalar_observations={"face_shape": "heart"},
            observation_source="vision",
            reprocessing_operation=AttributeHistoryOperation(key=uuid4()),
        )
        session.commit()
    assert profile is not None
    assert profile["face_shape"] == "heart"
    assert profile["skin_tone"] == "w01"

    assert client.post(
        PATH, headers=HEADERS, json=_payload(value="heart", version=1),
    ).status_code == 200
    with db() as session:
        repo = UserStateRepositorySQL(session)
        protected = repo.reconcile_facial_profile(
            user_id=owner,
            reconcile=lambda style: (None, dict(style.get("facial_profile") or {})),
            scalar_observations={"face_shape": "round"},
            observation_source="vision",
            reprocessing_operation=AttributeHistoryOperation(key=uuid4()),
        )
        session.commit()
    assert protected is not None
    assert protected["face_shape"] == "heart"
    assert protected["_provenance_face_shape"]["confirmed_by_user"] is True


def test_nested_consistency_preserves_outdated_geometry_and_distinguishes_patch(db, recording):
    geometry = {"value": "existing", "status": "outdated", "analysis_timestamp": STAMP}
    source_run = str(uuid4())
    estimate = {"value": "oval", "status": "estimated", "source": "scan",
                "confidence": 0.7, "analysis_timestamp": STAMP, "source_run_id": source_run}
    owner = _seed_state(db, {
        "face_shape": "oval", "_provenance_face_shape": {**estimate, "observed_at": STAMP},
        "facial_profile": {"updated_at": STAMP, "subjects": {
            "face_shape": estimate, "face_proportions": geometry,
        }},
    })
    confirm = client.post(PATH, headers=HEADERS, json=_payload())
    assert confirm.status_code == 200
    assert confirm.json()["attributeEvidence"]["faceShape"]["source_run_id"] == source_run
    with db() as session:
        stored = session.get(UserState, owner).style_profile
        assert stored["facial_profile"]["subjects"]["face_shape"] == {
            **estimate, "status": "confirmed", "confirmed_by_user": True,
        }
    view = client.get("/v1/users/me/facial-profile?journey=hairstyle", headers=HEADERS).json()
    assert "face_proportions" in view["assessment"]["outdatedSubjects"]
    assert view["assessment"]["needsFacialScan"] is True
    corrected = client.post(PATH, headers=HEADERS, json=_payload(version=1, replacement="round"))
    assert corrected.status_code == 200
    with db() as session:
        style = session.get(UserState, owner).style_profile
        face = style["facial_profile"]["subjects"]["face_shape"]
        assert style["face_shape"] == style["_provenance_face_shape"]["value"] == face["value"] == "round"
        assert face["confidence"] is face["analysis_timestamp"] is None
        assert style["facial_profile"]["subjects"]["face_proportions"] == geometry
        assert style["facial_profile"]["updated_at"] == STAMP
        assert style["_provenance_face_shape"]["entry_method"] == "explicit_correction"
    ordinary = client.patch("/v1/users/me", headers=HEADERS, json={"styleProfile": {"hairType": "coily"}})
    assert ordinary.status_code == 200
    assert ordinary.json()["attributeEvidence"]["hairType"]["confirmed_by_user"] is False
    assert [row.event_kind for row in _history(db, owner)] == ["confirmation", "correction", "submission"]


@pytest.mark.parametrize("failure", ["profile", "history"])
def test_atomic_rollback_and_stable_retry_key(db, recording, monkeypatch, failure):
    owner = _seed_state(db, {"face_shape": "oval"})
    operations = []
    append = AttributeHistoryRepositorySQL.append
    append_attempts = []

    def append_event(repo, *, user_id, event):
        append_attempts.append(event.operation_key)
        result = append(repo, user_id=user_id, event=event)
        if failure == "history" and len(append_attempts) == 1:
            raise RuntimeError("history write failed after insert")
        return result

    monkeypatch.setattr(AttributeHistoryRepositorySQL, "append", append_event)

    class RetryOnce(UserStateRepositorySQL):
        def apply_attribute_action(self, **kwargs):
            operations.append(kwargs["operation"])
            with pytest.raises(RuntimeError, match="write failed"):
                super().apply_attribute_action(**kwargs)
            assert _history(db, owner) == []
            profile = client.get("/v1/users/me", headers=HEADERS).json()
            assert profile["version"] == 0
            assert profile["attributeEvidence"]["faceShape"]["confirmed_by_user"] is False
            operations.append(kwargs["operation"])
            return super().apply_attribute_action(**kwargs)

    with db() as session:
        if failure == "profile":
            failed = False

            @event.listens_for(session.get_bind(), "before_cursor_execute")
            def fail_profile(conn, cursor, statement, params, context, many):
                nonlocal failed
                if statement.startswith("UPDATE user_state") and not failed:
                    failed = True
                    raise RuntimeError("profile write failed")

        try:
            record = ApplyAttributeAction(user_state=RetryOnce(session))(
                user_id=owner, attribute="faceShape", action="confirm",
                expected_value="oval", expected_version=0, replacement_value=None,
            )
        finally:
            if failure == "profile":
                event.remove(session.get_bind(), "before_cursor_execute", fail_profile)

    assert record.version == 1
    assert operations[0] is operations[1]
    key = operations[0].key
    assert append_attempts == ([key, key] if failure == "history" else [key])
    assert [row.operation_key for row in _history(db, owner)] == [key]


@pytest.mark.parametrize("replacement", [None, "square"])
@pytest.mark.parametrize("action_first", [True, False])
def test_explicit_action_and_ai_use_same_latest_owner_lock(db, recording, replacement, action_first):
    owner = _seed_state(db, {"face_shape": "oval", "hair_type": "curly"})
    with db() as session:
        run = _run(session, owner)
        session.commit()
    first_updated = Event()
    release = Event()
    waiting = Event()
    pids = {}

    def write(index, is_action):
        with db() as session:
            connection = session.connection()
            session.execute(text("SET LOCAL statement_timeout = '12s'"))
            pids[index] = session.scalar(text("SELECT pg_backend_pid()"))

            @event.listens_for(connection, "before_cursor_execute")
            def before(conn, cursor, statement, params, context, many):
                if index == 1 and "FOR UPDATE" in statement:
                    waiting.set()

            @event.listens_for(connection, "after_cursor_execute")
            def after(conn, cursor, statement, params, context, many):
                if index == 0 and statement.startswith("UPDATE user_state"):
                    first_updated.set()
                    assert release.wait(10)

            repo = UserStateRepositorySQL(session)
            if is_action:
                return ApplyAttributeAction(user_state=repo)(
                    user_id=owner, attribute="faceShape", action="correct" if replacement else "confirm",
                    expected_value="oval", expected_version=0, replacement_value=replacement,
                )
            return repo.update_style_profile(
                user_id=owner, face_shape="heart", skin_tone="w02", source_run_id=str(run),
                source="vision", confidence=0.99,
            )

    with ThreadPoolExecutor(max_workers=2) as executor:
        first = executor.submit(write, 0, action_first)
        try:
            assert first_updated.wait(5)
            second = executor.submit(write, 1, not action_first)
            assert waiting.wait(5)
            with db() as observer:
                end = monotonic() + 5
                while monotonic() < end:
                    if pids[0] in observer.scalar(text("SELECT pg_blocking_pids(:pid)"), {"pid": pids[1]}):
                        break
                else:
                    pytest.fail("PostgreSQL did not show the second writer blocked")
        finally:
            release.set()
        assert first.result(timeout=12)
        if action_first:
            assert second.result(timeout=12)
        else:
            from app.api.errors import ApiError
            with pytest.raises(ApiError) as error:
                second.result(timeout=12)
            assert error.value.status_code == 409

    profile = client.get("/v1/users/me", headers=HEADERS).json()
    assert profile["styleProfile"]["faceShape"] == ((replacement or "oval") if action_first else "heart")
    assert profile["styleProfile"]["skinTone"] == "w02"
    assert profile["styleProfile"]["hairType"] == "curly"
    face_events = [row for row in _history(db, owner) if row.attribute_key == "face_shape"]
    expected = ("correction" if replacement else "confirmation") if action_first else "observation"
    assert [row.event_kind for row in face_events] == [expected]
