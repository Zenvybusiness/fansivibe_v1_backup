"""Bounded PostgreSQL lifecycle checks using run-owned synthetic accounts."""

from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
import os
import socket
import subprocess
import sys
import time
from uuid import UUID, uuid4

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete, select

from app.config.settings import get_settings
from app.infrastructure.auth import hash_password, mint_access_token, token_digest
from app.infrastructure.db.models import AnalysisRuns, Users, UserSession, UserState
from app.infrastructure.db.session import SessionLocal
from app.main import app
from tests.test_current_hair_beard import (
    ALL_FIELDS, BEARD_FIELDS, FACIAL_DETAIL_FIELDS, G2_FIELDS,
)
from tests.test_skin_body_review import G3_FIELDS, G3_MEASUREMENTS
from tests.test_profile_write_concurrency import (  # noqa: F401
    test_blocked_writer_preserves_manual_authority_and_unrelated_fields,
    test_cas_reconciles_scalar_retry_and_refuses_stale_facial_replacement,
    test_clear_during_reprocessing_rejects_old_measurements_but_allows_new_scan,
    test_failed_facial_write_rolls_back_scalar_provenance_and_snapshot,
    test_journey_completion_cannot_restore_cleared_face_or_lose_other_journey,
)
from tests.verification.guard_0041 import check_target

PROFILE = "/v1/users/me"


@pytest.fixture
def db(request):
    if not request.config.pluginmanager.hasplugin("tests.verification.guard_0041"):
        pytest.fail("Use the dedicated 0041 verification runner.")
    return SessionLocal


@pytest.fixture
def create_owner(db):
    owned = {}

    def create(*, login=None, **state):
        user_id, session_id = uuid4(), uuid4()
        provider, subject = ("email", login["email"]) if login else ("dev", f"v2b-{user_id}")
        owned[user_id] = (provider, subject)
        settings = get_settings()
        assert not settings.attribute_history_enabled
        token = mint_access_token(
            user_id=user_id, session_id=session_id, secret=settings.auth_secret,
            expires_in_s=1800,
        )
        with db() as session:
            session.add(Users(id=user_id, auth_provider=provider, auth_subject=subject,
                              password_hash=hash_password(login["password"]) if login else None,
                              display_name="V2B Synthetic"))
            session.flush()
            session.add_all([
                UserState(user_id=user_id, **state),
                UserSession(id=session_id, user_id=user_id, token_digest=token_digest(token),
                            expires_at=datetime.now(timezone.utc) + timedelta(minutes=30)),
            ])
            session.commit()
        return user_id, {"Authorization": f"Bearer {token}"}

    yield create
    with db() as session:
        for user_id, (provider, subject) in owned.items():
            session.execute(delete(Users).where(
                Users.id == user_id, Users.auth_provider == provider, Users.auth_subject == subject,
            ))
        session.commit()
        for model, key in ((Users, Users.id), (UserState, UserState.user_id),
                           (UserSession, UserSession.user_id), (AnalysisRuns, AnalysisRuns.user_id)):
            assert not session.scalars(select(key).select_from(model).where(key.in_(owned))).all()


@pytest.fixture
def owner(create_owner):
    return create_owner()[0]


def checked(response, expected=200):
    assert response.status_code == expected, response.text
    return response.json()


def patch(client, headers, version=None, **fields):
    if version is not None:
        fields["expectedVersion"] = version
    return client.patch(PROFILE, headers=headers, json=fields)


@contextmanager
def backend():
    check_target()
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    with subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(port)],
        env=os.environ.copy(), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    ) as process:
        try:
            with httpx.Client(base_url=f"http://127.0.0.1:{port}", timeout=5, trust_env=False) as client:
                deadline = time.monotonic() + 10
                while True:
                    try:
                        checked(client.get("/health"))
                        break
                    except httpx.ConnectError:
                        if process.poll() is not None or time.monotonic() >= deadline:
                            pytest.fail("Temporary loopback backend did not start.")
                        time.sleep(0.15)
                assert checked(client.get("/health/ready"))["database"] == "connected"
                yield client
        finally:
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(5)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait(5)


def test_confirmation_preferences_and_goals_survive_backend_restart(db, create_owner):
    from app.application.today import resolve_weather_location
    from app.infrastructure.db.repositories import UserStateRepositorySQL

    stamp = "2020-01-01T00:00:00+00:00"
    login = {"email": f"v2b-{uuid4()}@example.com", "password": uuid4().hex}
    a_id, a = create_owner(login=login, style_profile={
        "face_shape": "oval", "hair_density": "medium",
        "_provenance_face_shape": {"value": "oval", "source": "scan", "status": "estimated",
                                  "confidence": 0.7, "observed_at": stamp},
    })
    _, b = create_owner()
    with backend() as client:
        initial = checked(client.get(PROFILE, headers=a))
        assert checked(patch(client, a, initial["version"], styleProfile={"faceShape": "oval"})) == initial
        confirm = {"attribute": "faceShape", "action": "confirm", "expectedValue": "oval",
                   "expectedVersion": initial["version"]}
        path = f"{PROFILE}/attribute-actions"
        checked(client.post(path, headers=a, json={**confirm, "expectedValue": "round"}), 409)
        profile = checked(client.post(path, headers=a, json=confirm))
        assert checked(patch(client, a, profile["version"], styleProfile={"faceShape": "oval"})) == profile
        image = profile["attributeEvidence"]["faceShape"]
        assert image["confirmation_method"] == "explicit"
        assert image["source"] == "scan" and image["confidence"] == 0.7
        assert image["observed_at"] == stamp
        checked(client.post(path, headers=a, json=confirm), 409)
        fields = {"skinTone": "w02", "bodyType": "curvy", "hairType": "wavy",
                  "hairDensity": "sparse", "styleType": "Minimal"}
        profile = checked(patch(client, a, profile["version"], styleProfile=fields,
                                appearanceGoals="Keep the note", maxBudget=0,
                                preferredOccasions=[], maintenancePreference="low", dislikes="neon",
                                settings={"timezone": "Etc/UTC", "weather_location": {"lat": 0, "lon": 20},
                                          "weatherLocation": {"city": "Legacy"}}))
        assert profile["settings"]["weather_location"]["lat"] == 0
        with db() as session:
            location = resolve_weather_location(user_state=UserStateRepositorySQL(session), user_id=a_id)
            assert location.latitude == 0 and location.longitude == 20
        assert profile["settings"]["timezone"] == "Etc/UTC"
        assert all(profile["styleProfile"][key] == value for key, value in fields.items())
        assert profile["preferences"]["maxBudget"] == 0
        assert profile["preferences"]["preferredOccasions"] == []
        checked(patch(client, a, profile["version"], maxBudget=-1), 422)
        profile = checked(patch(client, a, profile["version"], styleProfile={"hairDensity": None},
                                maxBudget=120.25, settings={"weather_location": None}))
        assert profile["settings"]["weather_location"] is None
        assert profile["settings"]["weatherLocation"]["city"] == "Legacy"
        with db() as session:
            assert resolve_weather_location(user_state=UserStateRepositorySQL(session), user_id=a_id) is None
        assert profile["styleProfile"]["hairDensity"] is None
        assert profile["preferences"]["maxBudget"] == 120.25

        def create(outcome):
            return patch(client, a, profile["version"], structuredGoalEdit={
                "action": "create", "fields": {"category": "hair", "desiredOutcome": outcome},
            })

        with ThreadPoolExecutor(max_workers=2) as pool:
            responses = list(pool.map(create, ("First goal", "Second goal")))
        assert sorted(r.status_code for r in responses) == [200, 409]
        winner = next(r.json() for r in responses if r.status_code == 200)
        assert winner["version"] == profile["version"] + 1
        second = checked(patch(client, a, winner["version"], structuredGoalEdit={
            "action": "create", "fields": {"category": "hair", "desiredOutcome": "Another", "priority": "high"},
        }))
        goal = second["structuredGoals"][-1]
        goal_id = str(UUID(goal["goalId"]))
        edit = {"action": "edit", "goalId": goal_id, "fields": {"status": "completed", "priority": None}}
        completed = checked(patch(client, a, second["version"], structuredGoalEdit=edit))
        assert completed["structuredGoals"][-1]["createdAt"] == goal["createdAt"]
        assert completed["structuredGoals"][-1]["priority"] is None
        assert checked(patch(client, a, completed["version"], structuredGoalEdit=edit)) == completed
        reopened = checked(patch(client, a, completed["version"], structuredGoalEdit={
            **edit, "fields": {"status": "planned"},
        }))
        stable = checked(patch(client, a, reopened["version"], maxBudget=None))
        # structuredGoalEdit action="remove" queries tables introduced in
        # migrations 0043-0045 (absent at historical revision 0041); goal
        # removal is verified separately against current head (0050).
        assert len(stable["structuredGoals"]) == 2
        assert stable["preferences"]["appearanceGoals"] == "Keep the note"
        foreign = checked(client.get(PROFILE, headers=b))
        checked(patch(client, b, foreign["version"], structuredGoalEdit={
            "action": "remove", "goalId": stable["structuredGoals"][0]["goalId"],
        }), 404)
        assert checked(client.get(PROFILE, headers=b)) == foreign
    with backend() as restarted:
        assert checked(restarted.get(PROFILE, headers=a)) == stable
        signed_in = checked(restarted.post("/v1/auth/login", json=login))
        assert signed_in["profile"] == stable
        assert checked(restarted.get(PROFILE, headers=b)) == foreign
        assert stable["attributeEvidence"]["faceShape"] == image
        corrected = checked(restarted.post(path, headers=a, json={
            **confirm, "action": "correct", "expectedVersion": stable["version"], "replacementValue": "round",
        }))
        assert corrected["styleProfile"]["faceShape"] == "round"
        assert corrected["attributeEvidence"]["faceShape"]["source"] == "user"
        assert corrected["attributeEvidence"]["faceShape"]["confirmation_method"] is None


def seed_run(db, user_id, family, values, *, kind=None, status="completed", overrides=None):
    run_id = uuid4()
    now = datetime.now(timezone.utc) - timedelta(seconds=1)
    algorithm = "skin-body" if family == "skinBody" else "hair-beard"
    observations = {
        key: {"value": value, "status": "estimated", "source": "ollama-vision-v1",
              "algorithm_version": f"{algorithm}-vision-v1", "model_version": "fixture",
              "source_run_id": str(run_id), "analysis_timestamp": now.isoformat(),
              **(overrides or {})}
        for key, value in values.items()
    }
    result = {f"{family}Observations": observations}
    if kind:
        result["analysisKind"] = kind
    with db() as session:
        session.add(AnalysisRuns(id=run_id, user_id=user_id, run_type="outfit", status=status,
                                 engine_version="v2b-fixture", result=result, completed_at=now))
        session.commit()
    return run_id


def review(client, headers, version, family, run_id, selections, **extra):
    return patch(client, headers, version, **{f"{family}Review": {
        "runId": str(run_id), "selections": selections, **extra,
    }})


def test_hair_beard_and_body_manual_review_restart(db, create_owner):
    a_id, a = create_owner(preferences={"appearance_goals": "Workwear", "max_budget": 0})
    _, b = create_owner()
    physical = {"skinUndertone": "neutral", "bodyShape": "triangle", "heightCm": 175,
                "shoulderWidthCm": 42.5, "chestCircumferenceCm": 96,
                "waistCircumferenceCm": 80, "hipCircumferenceCm": 100}
    size = {"category": "tops", "sizeSystem": "alpha", "sizeLabel": "M"}
    with backend() as client:
        initial = checked(client.get(PROFILE, headers=a))
        fields = {**ALL_FIELDS, **physical, "hairType": "wavy", "hairDensity": "medium",
                  "skinTone": "w02", "bodyType": "average"}
        updated = checked(patch(client, a, initial["version"], styleProfile=fields,
                                clothingSizes=[size], preferredFits={"tops": "relaxed"}))
        for key, value in fields.items():
            assert updated["styleProfile"][key] == value
            assert updated["attributeEvidence"][key]["source"] == "user"
        assert len(updated["bodyProportions"]) == 3
        checked(patch(client, a, updated["version"], styleProfile={"heightCm": "175"}), 422)
        checked(patch(client, a, updated["version"], styleProfile={"hairColor": "invalid"}), 422)
        cleared = checked(patch(client, a, updated["version"], styleProfile={"waistCircumferenceCm": None},
                                clothingSizes=[{**size, "sizeLabel": None}], preferredFits={"tops": None}))
        assert set(cleared["bodyProportions"]) == {"shoulderWidthToHeight"}
        assert not cleared["preferences"].get("clothingSizes")
        assert not cleared["preferences"].get("preferredFitsByCategory")
        hair = seed_run(db, a_id, "hairBeard", {"hairType": "curly", "hairColor": "gray",
                                                 "beardPresent": False})
        version = cleared["version"]
        checked(review(client, a, version, "hairBeard", hair, {"beardPresent": None}), 422)
        accepted = checked(review(client, a, version, "hairBeard", hair,
                                  {"hairType": None, "hairColor": "brown", "beardPresent": None},
                                  confirmBeardClear=True))
        assert accepted["styleProfile"]["beardPresent"] is False
        assert all(accepted["styleProfile"][field] is None for field in BEARD_FIELDS)
        assert accepted["attributeEvidence"]["hairType"]["source_run_id"] == str(hair)
        assert accepted["attributeEvidence"]["hairType"]["accepted_at"]
        assert accepted["attributeEvidence"]["hairColor"]["source"] == "user"
        checked(review(client, a, version, "hairBeard", hair, {"hairType": None}), 409)
        for token, run in ((a, uuid4()), (b, hair)):
            db_version = checked(client.get(PROFILE, headers=token))["version"]
            checked(review(client, token, db_version, "hairBeard", run, {"hairType": None}), 404)
        expired = seed_run(db, a_id, "hairBeard", {"hairType": "curly"}, overrides={
            "analysis_timestamp": (datetime.now(timezone.utc) - timedelta(hours=25)).isoformat(),
        })
        checked(review(client, a, accepted["version"], "hairBeard", expired, {"hairType": None}), 409)
        body = seed_run(db, a_id, "skinBody", {"bodyType": "slim", "bodyShape": "triangle",
                                               "skinTone": "w03"}, kind="bodyAppearance")
        assert checked(client.get(PROFILE, headers=a)) == accepted
        final = checked(review(client, a, accepted["version"], "skinBody", body,
                               {"bodyType": None, "bodyShape": "hourglass", "skinTone": None}))
        for key in ("bodyType", "skinTone"):
            assert final["attributeEvidence"][key]["source_run_id"] == str(body)
            assert final["attributeEvidence"][key]["accepted_at"]
        assert final["attributeEvidence"]["bodyShape"]["source"] == "user"
        assert final["styleProfile"]["waistCircumferenceCm"] is None
        assert final["styleProfile"]["heightCm"] == 175
        assert final["preferences"] == accepted["preferences"]
        checked(client.get(f"/v1/analysis/runs/{body}", headers=b), 404)
    with backend() as client:
        assert checked(client.get(PROFILE, headers=a)) == final
        run = checked(client.get(f"/v1/analysis/runs/{body}", headers=a))
        assert run["result"]["skinBodyObservations"]["bodyShape"]["value"] == "triangle"
        cleared = checked(patch(client, a, final["version"], styleProfile={"hairType": None}))
        checked(review(client, a, final["version"], "hairBeard", hair, {"hairType": None}), 409)
        assert cleared["styleProfile"]["hairType"] is None


def test_g1_manual_facial_details_persist_and_clear(db, create_owner):
    _, headers = create_owner()
    with backend() as client:
        initial = checked(client.get(PROFILE, headers=headers))
        updated = checked(patch(client, headers, initial["version"],
                                styleProfile=FACIAL_DETAIL_FIELDS))
        for key, value in FACIAL_DETAIL_FIELDS.items():
            assert updated["styleProfile"][key] == value
            assert updated["attributeEvidence"][key]["source"] == "user"
    with backend() as restarted:
        assert checked(restarted.get(PROFILE, headers=headers)) == updated
        cleared = checked(patch(restarted, headers, updated["version"],
                                styleProfile={key: None for key in FACIAL_DETAIL_FIELDS}))
        assert all(cleared["styleProfile"][key] is None for key in FACIAL_DETAIL_FIELDS)
        assert all(key not in cleared["attributeEvidence"] for key in FACIAL_DETAIL_FIELDS)
    with backend() as restarted:
        assert checked(restarted.get(PROFILE, headers=headers)) == cleared


def test_g2_hair_beard_coverage_and_measurements_persist_and_clear(db, create_owner):
    _, headers = create_owner()
    fields = {**G2_FIELDS, "beardPresent": True}
    with backend() as client:
        initial = checked(client.get(PROFILE, headers=headers))
        updated = checked(patch(client, headers, initial["version"], styleProfile=fields))
        for key, value in fields.items():
            assert updated["styleProfile"][key] == value
            assert updated["attributeEvidence"][key]["source"] == "user"
        assert updated["attributeEvidence"]["hairLengthCm"]["measurement_method"] == "self_reported_cm"
        assert updated["attributeEvidence"]["beardLengthCm"]["measurement_method"] == "self_reported_cm"
    with backend() as restarted:
        assert checked(restarted.get(PROFILE, headers=headers)) == updated
        cleared = checked(patch(restarted, headers, updated["version"],
                                styleProfile={key: None for key in G2_FIELDS}))
        assert all(cleared["styleProfile"][key] is None for key in G2_FIELDS)
        assert all(key not in cleared["attributeEvidence"] for key in G2_FIELDS)
        assert cleared["styleProfile"]["beardPresent"] is True
    with backend() as restarted:
        assert checked(restarted.get(PROFILE, headers=headers)) == cleared


def test_g3_manual_skin_body_fields_persist_and_clear(db, create_owner):
    _, headers = create_owner()
    with backend() as client:
        initial = checked(client.get(PROFILE, headers=headers))
        updated = checked(patch(client, headers, initial["version"], styleProfile=G3_FIELDS))
        for key, value in G3_FIELDS.items():
            assert updated["styleProfile"][key] == value
            assert updated["attributeEvidence"][key]["source"] == "user"
        assert all(
            updated["attributeEvidence"][key]["measurement_method"] == "self_reported_cm"
            for key in G3_MEASUREMENTS
        )
    with backend() as restarted:
        assert checked(restarted.get(PROFILE, headers=headers)) == updated
        cleared = checked(patch(restarted, headers, updated["version"],
                                styleProfile={key: None for key in G3_FIELDS}))
        assert all(cleared["styleProfile"][key] is None for key in G3_FIELDS)
        assert all(key not in cleared["attributeEvidence"] for key in G3_FIELDS)
    with backend() as restarted:
        assert checked(restarted.get(PROFILE, headers=headers)) == cleared


def test_g4_preferences_and_goal_fields_persist_and_clear(db, create_owner):
    _, headers = create_owner()
    _, other_headers = create_owner()
    with backend() as client:
        initial = checked(client.get(PROFILE, headers=headers))
        saved = checked(patch(
            client, headers, initial["version"],
            stylePreferences={"preferredPatterns": ["stripe"],
                              "excludedGarmentCategories": ["footwear"]},
            practicalConstraints={"appearanceBoundaries": "Keep natural color",
                                  "practicalRestrictions": "Avoid dry cleaning"},
        ))
        edit = {"action": "create", "fields": {
            "category": "hair", "desiredOutcome": "Try a new cut",
            "desiredChanges": "Change the shape", "preserveCharacteristics": "Keep the length",
            "acceptableTradeoffs": "Longer prep",
        }}
        saved = checked(patch(client, headers, saved["version"], structuredGoalEdit=edit))
        assert patch(client, headers, initial["version"], practicalConstraints={
            "appearanceBoundaries": None,
        }).status_code == 409

    with backend() as restarted:
        assert checked(restarted.get(PROFILE, headers=headers)) == saved
        foreign = checked(restarted.get(PROFILE, headers=other_headers))
        assert foreign["structuredGoals"] == []
        assert "stylePreferences" not in foreign["preferences"]
        assert "appearanceBoundaries" not in foreign["preferences"]
        goal_id = saved["structuredGoals"][0]["goalId"]
        version = saved["version"]
        noop = checked(patch(restarted, headers, version, structuredGoalEdit={
            "action": "edit", "goalId": goal_id, "fields": {"desiredChanges": " Change the shape "},
        }))
        assert noop == saved
        cleared = checked(patch(
            restarted, headers, version,
            stylePreferences={"preferredPatterns": []},
            practicalConstraints={"appearanceBoundaries": None},
        ))
        cleared = checked(patch(restarted, headers, cleared["version"], structuredGoalEdit={
            "action": "edit", "goalId": goal_id, "fields": {"desiredChanges": None},
        }))
    with backend() as restarted:
        assert checked(restarted.get(PROFILE, headers=headers)) == cleared
        assert "appearanceBoundaries" not in cleared["preferences"]
        assert cleared["preferences"]["practicalRestrictions"] == "Avoid dry cleaning"
        assert cleared["preferences"]["stylePreferences"] == {
            "preferredPatterns": [], "excludedGarmentCategories": ["footwear"],
        }
        assert cleared["structuredGoals"][0]["desiredChanges"] is None
        assert cleared["structuredGoals"][0]["preserveCharacteristics"] == "Keep the length"


def test_g6_combined_profile_lifecycle_and_learning_reset(db, create_owner):
    _, headers = create_owner()
    _, foreign = create_owner()
    with backend() as client:
        initial = checked(client.get(PROFILE, headers=headers))
        goal = checked(patch(client, headers, initial["version"], structuredGoalEdit={
            "action": "create", "fields": {
                "category": "hair", "desiredOutcome": "Try a new cut",
                "preserveCharacteristics": "Keep the length",
            },
        }))
        fields = {
            "styleProfile": {"jawlineShape": "rounded", "cowlickPresent": False, "inseamCm": 75},
            "practicalConstraints": {"maxBudget": 0, "appearanceBoundaries": "Keep natural color"},
            "stylePreferences": {"preferredPatterns": ["stripe"], "preferredColors": []},
        }
        saved = checked(patch(client, headers, goal["version"], **fields))
        assert checked(patch(client, headers, saved["version"], **fields)) == saved
        cleared = checked(patch(client, headers, saved["version"], styleProfile={"inseamCm": None}))
        checked(patch(client, headers, saved["version"], **fields), 409)
        reset = checked(client.post("/v1/users/me/learning-controls", headers=headers, json={
            "action": "resetEvidence", "expectedVersion": cleared["version"],
        }))
        assert reset["learningControls"]["evidenceCutoffAt"] is not None
        assert reset["structuredGoals"] == goal["structuredGoals"]
        assert reset["preferences"] == saved["preferences"]
        assert reset["preferences"]["maxBudget"] == 0
        assert reset["preferences"]["stylePreferences"]["preferredColors"] == []
        assert reset["styleProfile"]["cowlickPresent"] is False
        assert reset["attributeEvidence"]["cowlickPresent"] == saved["attributeEvidence"]["cowlickPresent"]
        assert reset["styleProfile"]["inseamCm"] is None
        assert "inseamCm" not in reset["attributeEvidence"]

    with backend() as restarted:
        assert checked(restarted.get(PROFILE, headers=headers)) == reset
        unrelated = checked(restarted.get(PROFILE, headers=foreign))
        assert unrelated["structuredGoals"] == []
        assert unrelated["styleProfile"]["cowlickPresent"] is None
        assert "stylePreferences" not in unrelated["preferences"]


def test_body_review_eligibility_and_freshness(db, create_owner, monkeypatch):
    user_id, headers = create_owner()
    from app.application import skin_body_review

    now = datetime.now(timezone.utc)

    class FixedClock(datetime):
        @classmethod
        def now(cls, tz=None):
            return now.astimezone(tz)

    monkeypatch.setattr(skin_body_review, "datetime", FixedClock)
    with TestClient(app) as client:
        version = checked(client.get(PROFILE, headers=headers))["version"]
        cases = [
            (422, {"kind": "unrelated"}),
            (422, {"status": "pending"}),
            (422, {"overrides": {"source_run_id": str(uuid4())}}),
            (422, {"overrides": {"source": "fake"}}),
            (422, {"overrides": {"algorithm_version": "fake"}}),
            (422, {"overrides": {"analysis_timestamp": None}}),
            (422, {"overrides": {"analysis_timestamp": "invalid"}}),
            (422, {"overrides": {"capture_timestamp": "invalid"}}),
            (409, {"overrides": {"capture_timestamp": (now - timedelta(hours=24, minutes=1)).isoformat()}}),
            (409, {"overrides": {"analysis_timestamp": (now - timedelta(hours=25)).isoformat()}}),
            (422, {"overrides": {"value": "fabricated"}}),
        ]
        for status, options in cases:
            run = seed_run(db, user_id, "skinBody", {"bodyType": "slim"}, **options)
            checked(review(client, headers, version, "skinBody", run, {"bodyType": None}), status)
            assert checked(client.get(PROFILE, headers=headers))["version"] == version
        capture = (now - timedelta(hours=24)).isoformat()
        legacy = seed_run(db, user_id, "skinBody", {"bodyType": "slim"},
                          overrides={"capture_timestamp": capture, "analysis_timestamp": now.isoformat()})
        accepted = checked(review(client, headers, version, "skinBody", legacy, {"bodyType": None}))
        assert accepted["attributeEvidence"]["bodyType"]["observed_at"] == capture


def test_body_run_idempotency_and_owner_scope(create_owner, monkeypatch):
    from io import BytesIO

    from PIL import Image

    from app.ai.vision_appearance_adapter import OllamaVisionAppearanceAdapter
    from app.domain.skin_body_observations import SkinBodyObservations

    _, a = create_owner()
    _, b = create_owner()
    called = []

    def analyze(self, *, image_bytes):
        called.append(True)
        return SkinBodyObservations((("bodyType", "slim"),), "ollama-vision-v1", "fixture",
                                    datetime.now(timezone.utc))

    monkeypatch.setattr(OllamaVisionAppearanceAdapter, "analyze_body", analyze)

    def image(color):
        with BytesIO() as buffer:
            Image.new("RGB", (600, 800), color).save(buffer, "JPEG")
            return buffer.getvalue()

    def submit(client, owner, content):
        return client.post("/v1/analysis/body-appearance",
                           headers={**owner, "Idempotency-Key": "v2b-body-idempotency"},
                           files={"image": ("synthetic.jpg", content, "image/jpeg")})

    content = image("blue")
    with TestClient(app) as client:
        # Production privacy kill-switch must fail closed before allowing analysis.
        blocked = submit(client, a, content)
        assert blocked.status_code == 503, blocked.text
        assert blocked.json()["error"]["code"] == "APPEARANCE_PHOTO_UNAVAILABLE"
        assert called == []

        # Authorized test-only bypass to verify downstream idempotency and owner isolation.
        monkeypatch.setattr(
            "app.domain.appearance_collection.require_persistent_appearance_collection",
            lambda: None,
        )
        initial = checked(client.get(PROFILE, headers=a))
        first = checked(submit(client, a, content), 202)
        assert checked(submit(client, a, content), 202) == first
        checked(submit(client, a, image("red")), 409)
        assert checked(submit(client, b, content), 202) != first
        assert len(called) == 2
        checked(client.get(f"/v1/analysis/runs/{first['run_id']}", headers=b), 404)
        record = checked(client.get(f"/v1/analysis/runs/{first['run_id']}", headers=a))
        assert record["result"]["skinBodyObservations"]["bodyType"]["value"] == "slim"
        assert checked(client.get(PROFILE, headers=a)) == initial


def test_identical_six_scalar_patch_preserves_version(db, create_owner):
    owner_id, headers = create_owner()
    fields = {"faceShape": "oval", "skinTone": "w02", "bodyType": "curvy",
              "hairType": "wavy", "hairDensity": "sparse", "styleType": "Minimal"}
    with TestClient(app) as client:
        first = checked(patch(client, headers, 0, styleProfile=fields))
        with db() as session:
            initial_stamp = session.get(UserState, owner_id).updated_at
        same = checked(patch(client, headers, first["version"], styleProfile=fields))
        assert same == first
        for key, value in fields.items():
            assert checked(patch(client, headers, first["version"], styleProfile={key: value})) == first
        with db() as session:
            assert session.get(UserState, owner_id).updated_at == initial_stamp
        changed = checked(patch(client, headers, first["version"], styleProfile={
            "faceShape": "Rectangle", "hairType": "wavy",
        }))
        assert changed["version"] == first["version"] + 1
        assert changed["styleProfile"]["faceShape"] == "rectangular"
        assert checked(patch(client, headers, changed["version"], styleProfile={"faceShape": "Rectangle"})) == changed
        assert changed["attributeEvidence"]["hairType"] == first["attributeEvidence"]["hairType"]
        checked(patch(client, headers, first["version"], styleProfile={"faceShape": "Rectangle"}), 409)
        cleared = checked(patch(client, headers, changed["version"], styleProfile={"faceShape": None}))
        assert cleared["styleProfile"]["faceShape"] is None
        assert "faceShape" not in cleared["attributeEvidence"]
        assert checked(patch(client, headers, cleared["version"], styleProfile={"faceShape": None})) == cleared


def test_concurrent_sparse_preferences(create_owner):
    _, headers = create_owner(style_profile={"face_shape": "oval"})
    with TestClient(app) as client:
        with ThreadPoolExecutor(max_workers=2) as pool:
            requests = [pool.submit(patch, client, headers, **edit) for edit in (
                {"maxBudget": 120.25}, {"maintenancePreference": "low"},
            )]
            for request in requests:
                checked(request.result(timeout=10))
        profile = checked(client.get(PROFILE, headers=headers))
        assert profile["version"] == 2
        assert profile["preferences"]["maxBudget"] == 120.25
        assert profile["preferences"]["maintenancePreference"] == "low"
        assert profile["styleProfile"]["faceShape"] == "oval"
        with ThreadPoolExecutor(max_workers=2) as pool:
            requests = [pool.submit(patch, client, headers, styleProfile=edit) for edit in (
                {"faceShape": "oval"}, {"hairType": "wavy"},
            )]
            for request in requests:
                checked(request.result(timeout=10))
        final = checked(client.get(PROFILE, headers=headers))
        assert final["version"] == 3
        assert final["styleProfile"]["faceShape"] == "oval"
        assert final["styleProfile"]["hairType"] == "wavy"
        assert final["attributeEvidence"].get("faceShape") == profile["attributeEvidence"].get("faceShape")


def test_cross_journey_and_saved_run_persistence(create_owner, monkeypatch):
    from app.api.routers import analysis
    from tests.test_shared_facial_intelligence import _StubAppearancePort, _StubGarmentPort, _png_bytes

    _, a = create_owner(style_profile={"style_type": "Minimal"}, preferences={"max_budget": 0})
    _, b = create_owner()
    appearance = _StubAppearancePort(shape="Rectangle")

    def _adapter_factory():
        return appearance

    _adapter_factory.adapter_id = "stub-appearance-v1"
    monkeypatch.setattr(analysis, "OllamaVisionAppearanceAdapter", _adapter_factory)
    monkeypatch.setattr(analysis, "OllamaVisionGarmentAdapter", _StubGarmentPort)
    # Historical revision 0041 predates wardrobe_wear_groups.saved_look_id (0049).
    monkeypatch.setattr("app.api.routers.looks._outfit_wear_map", lambda *args, **kwargs: {})
    # Authorized test-only bypass (production 503 gate is verified in
    # test_body_run_idempotency_and_owner_scope).
    monkeypatch.setattr(
        "app.domain.appearance_collection.require_persistent_appearance_collection",
        lambda: None,
    )
    upload = {"image": ("synthetic.png", _png_bytes(), "image/png")}
    with TestClient(app) as client:
        scan_headers = {**a, "Idempotency-Key": "v2b-initial-scan"}
        initial = checked(client.post("/v1/analysis/outfit", headers=scan_headers, files=upload), 202)
        assert checked(client.post("/v1/analysis/outfit", headers=scan_headers, files=upload), 202) == initial
        base = checked(client.get(PROFILE, headers=a))
        # Approved review-before-write policy: unconfirmed outfit inference
        # does not silently populate styleProfile.faceShape before user review.
        assert base["styleProfile"]["faceShape"] is None
        initial_run = checked(client.get(f"/v1/analysis/runs/{initial['run_id']}", headers=a))
        assert initial_run["run_id"] == initial["run_id"]
        base = checked(patch(client, a, base["version"], styleProfile={"faceShape": "square"}))
        confirmed = checked(client.post(f"{PROFILE}/attribute-actions", headers=a, json={
            "attribute": "faceShape", "action": "confirm", "expectedValue": "square",
            "expectedVersion": base["version"],
        }))
        hairstyle_run_id = None
        for path, extras in (
            ("hairstyle", {"files": upload}), ("hairstyle", {}),
            ("grooming", {"json": {"journey": "beard", "beardStyle": "full_beard"}}),
            ("grooming", {"json": {"journey": "grooming"}}),
        ):
            created = checked(client.post(f"/v1/analysis/{path}", headers=a, **extras), 202)
            url = f"/v1/analysis/runs/{created['run_id']}"
            run = checked(client.get(url, headers=a))
            assert run["status"] == "completed"
            checked(client.get(url, headers=b), 404)
            if path == "hairstyle" and "files" in extras:
                hairstyle_run_id = created["run_id"]
        assert appearance.calls >= 1
        profile = checked(client.get(PROFILE, headers=a))
        assert profile["styleProfile"]["faceShape"] == "square"
        assert profile["styleProfile"]["styleType"] == "Minimal"
        assert profile["attributeEvidence"]["faceShape"] == confirmed["attributeEvidence"]["faceShape"]
        assert profile["preferences"]["maxBudget"] == 0
        guest = checked(client.post("/v1/analysis/hairstyle/ephemeral", files=upload))
        assert guest["facialProfile"]["subjects"]["face_shape"]["value"] == "rectangular"
        # The Flutter Save action submits a selected recommendation, not the whole run.
        recommendation = guest.get("recommendations", guest)["top"]
        saved = {"title": recommendation["name"], "sourceContext": "hairstyle",
                 "lookId": recommendation["id"], "snapshot": recommendation}
        save_headers = {"Idempotency-Key": "v2b-guest-save"}
        checked(client.post("/v1/looks/saved", headers=save_headers, json=saved), 401)
        raw_guest = {"title": "Whole guest result", "sourceContext": "hairstyle", "snapshot": guest}
        checked(client.post("/v1/looks/saved", headers={**save_headers, **a}, json=raw_guest), 404)
        foreign_snapshot = {"appearance": {"sourceRunId": initial["run_id"]}}
        checked(client.post("/v1/looks/saved", headers={**save_headers, **b}, json={
            **raw_guest, "snapshot": foreign_snapshot,
        }), 404)

        invalid = {"appearance": {"sourceRunId": "not-a-uuid"}}
        checked(client.post("/v1/looks/saved", headers={**save_headers, **a}, json={
            **raw_guest, "snapshot": invalid,
        }), 422)
        for owner_headers in (a, b):
            assert checked(client.get("/v1/looks/saved", headers=owner_headers))["total"] == 0
        saved_look = checked(client.post("/v1/looks/saved", headers={**save_headers, **a}, json=saved), 201)
        checked(client.get(f"/v1/looks/saved/{saved_look['id']}", headers=b), 404)
        assert checked(client.get(f"/v1/looks/saved/{saved_look['id']}", headers=a))["snapshot"] == recommendation
        expected = {**profile, "memorySummary": {
            **profile["memorySummary"], "savedLooksCount": profile["memorySummary"]["savedLooksCount"] + 1,
        }}
        assert checked(client.get(PROFILE, headers=a)) == expected
        cleared = checked(patch(client, a, profile["version"], styleProfile={"faceShape": None}))
        historical = checked(client.get(f"/v1/analysis/runs/{hairstyle_run_id}", headers=a))
        assert historical["result"]["facialProfile"]["subjects"]["face_shape"]["value"] == "square"
        assert checked(client.get(PROFILE, headers=a)) == cleared
        assert cleared["styleProfile"]["faceShape"] is None
        linked = checked(client.post("/v1/looks/saved", headers={**a, "Idempotency-Key": "v5-owned-run"}, json={
            **raw_guest, "snapshot": foreign_snapshot,
        }), 201)
        assert linked["sourceRunId"] == initial["run_id"]


def test_facial_geometry_persists_and_redacts_raw_coordinates(db, create_owner):
    from types import SimpleNamespace

    from app.application.facial_profile import FacialProfileService
    from app.infrastructure.db.repositories import UserStateRepositorySQL
    from tests.test_shared_facial_intelligence import (
        MediaPipeFaceLandmarkerAdapter, _png_bytes, _rotation_matrix_4x4, _synthetic_478_landmarks,
    )

    user_id, a = create_owner(style_profile={"face_shape": "square"})
    _, b = create_owner()
    adapter = MediaPipeFaceLandmarkerAdapter(enabled=True, detect_fn=lambda _: SimpleNamespace(
        face_landmarks=[_synthetic_478_landmarks()],
        facial_transformation_matrixes=[_rotation_matrix_4x4(2.0, -3.0, 1.0)],
    ))
    with db() as session:
        service = FacialProfileService(user_state=UserStateRepositorySQL(session), mediapipe_adapter=adapter)
        service.analyze_and_persist(user_id=user_id, journey="initial", image_bytes=_png_bytes())
    with db() as session:
        nested = session.get(UserState, user_id).style_profile["facial_profile"]
        assert nested["raw_measurements_snapshot"]
    with TestClient(app) as client:
        path = f"{PROFILE}/facial-profile?journey=hairstyle"
        wire = checked(client.get(path, headers=a))
        assert "raw_measurements_snapshot" not in str(wire)
        assert "rawMeasurementsSnapshot" not in str(wire)
        for subject in ("face_proportions", "face_width_length", "forehead", "jawline_chin",
                        "cheekbones", "facial_landmarks", "facial_symmetry"):
            assert subject in wire["facialProfile"]["subjects"]
        assert "landmark_coordinates" not in str(wire)
        assert checked(client.get(PROFILE, headers=a))["styleProfile"]["faceShape"] == "square"
        assert checked(client.get(PROFILE, headers=b))["styleProfile"]["faceShape"] is None


def test_structured_goal_limit_in_postgresql(create_owner):
    _, headers = create_owner()
    with TestClient(app) as client:
        for version in range(21):
            payload = {"action": "create", "fields": {
                "category": "hair", "desiredOutcome": f"Synthetic goal {version}",
            }}
            checked(patch(client, headers, version, structuredGoalEdit=payload),
                    200 if version < 20 else 422)
        profile = checked(client.get(PROFILE, headers=headers))
        assert profile["version"] == 20
        assert len({goal["goalId"] for goal in profile["structuredGoals"]}) == 20


def test_explicit_style_preferences_lifecycle(db, create_owner):
    a_id, a = create_owner(preferences={"dislikes": "loud prints", "max_budget": 250})
    _, b = create_owner()
    groups = {
        "preferredAesthetics", "dislikedAesthetics", "neverRecommendAesthetics",
        "preferredColors", "dislikedColors", "excludedColors",
        "preferredMaterials", "excludedMaterials",
        "preferredPatterns", "dislikedPatterns",
        "preferredGarmentCategories", "excludedGarmentCategories",
    }
    with backend() as client:
        initial = checked(client.get(PROFILE, headers=a))
        assert set(initial["stylePreferenceOptions"]) == groups
        assert "minimalist" in initial["stylePreferenceOptions"]["preferredAesthetics"]
        assert "black" in initial["stylePreferenceOptions"]["preferredColors"]
        assert "cotton" in initial["stylePreferenceOptions"]["preferredMaterials"]
        assert "stylePreferences" not in initial["preferences"]

        added = checked(patch(client, a, initial["version"], stylePreferences={
            "preferredAesthetics": ["minimalist"],
            "preferredColors": ["black"],
        }))
        assert added["version"] == initial["version"] + 1
        assert added["preferences"]["stylePreferences"] == {
            "preferredAesthetics": ["minimalist"],
            "preferredColors": ["black"],
        }
        assert added["preferences"]["dislikes"] == "loud prints"
        assert added["preferences"]["maxBudget"] == 250

        checked(patch(client, a, added["version"], stylePreferences={
            "dislikedColors": ["black"],
        }), 422)
        assert checked(client.get(PROFILE, headers=a)) == added
        checked(patch(client, a, initial["version"], stylePreferences={
            "preferredColors": ["navy"],
        }), 409)
        checked(client.patch(PROFILE, headers=a, json={
            "stylePreferences": {"preferredColors": ["beige"]},
        }), 422)

        moved = checked(patch(client, a, added["version"], stylePreferences={
            "preferredColors": [],
            "dislikedColors": ["black"],
        }))
        assert moved["preferences"]["stylePreferences"]["preferredColors"] == []
        assert moved["preferences"]["stylePreferences"]["dislikedColors"] == ["black"]
        assert checked(patch(client, a, moved["version"], stylePreferences={
            "dislikedColors": ["black"],
        }))["version"] == moved["version"]

        cleared = checked(patch(client, a, moved["version"], stylePreferences={
            "dislikedColors": None,
        }))
        assert cleared["preferences"]["stylePreferences"]["dislikedColors"] == []
        assert cleared["preferences"]["stylePreferences"]["preferredAesthetics"] == ["minimalist"]

        foreign = checked(client.get(PROFILE, headers=b))
        assert "stylePreferences" not in foreign["preferences"]
        checked(patch(client, b, foreign["version"], stylePreferences={
            "preferredColors": ["black"],
        }))
        assert checked(client.get(PROFILE, headers=a)) == cleared

        checked(patch(client, a, cleared["version"], stylePreferences={
            "preferredColors": ["neon"],
        }), 422)
        deduped = checked(patch(client, a, cleared["version"], stylePreferences={
            "preferredColors": [" Navy ", "navy", "BLACK"],
        }))
        assert deduped["preferences"]["stylePreferences"]["preferredColors"] == ["black", "navy"]
        assert checked(client.get(PROFILE, headers=b))["preferences"]["stylePreferences"] == {
            "preferredColors": ["black"],
        }
    with backend() as restarted:
        assert checked(restarted.get(PROFILE, headers=a)) == deduped


def test_e7a_behavioral_evidence_persistence_and_isolation(db, create_owner):
    from app.infrastructure.db.behavioral_evidence import BehavioralEvidenceReader
    from app.infrastructure.db.models import DiscoveryEvent, Product

    owner_id, owner = create_owner()
    other_id, other = create_owner()
    stamp = datetime.now(timezone.utc)
    guest_id = owner_id
    product_id = uuid4()
    event = {
        "eventId": str(uuid4()),
        "eventType": "look_select",
        "targetType": "complete_look",
        "targetId": f"look_{uuid4().hex[:16]}",
        "surface": "complete_looks",
        "occurredAt": stamp.isoformat(),
    }
    try:
        with db() as session:
            session.add(Product(id=product_id, title="E7A synthetic jacket", category="outerwear",
                                attributes={"color": "navy", "material": "cotton"}))
            session.commit()
        with backend() as client:
            profile = checked(client.get(PROFILE, headers=owner))
            profile = checked(patch(client, owner, profile["version"], stylePreferences={
                "preferredColors": [], "preferredMaterials": ["cotton"],
            }))
            path = "/v1/discovery/events"
            payload = {"events": [event]}
            first = checked(client.post(path, headers=owner, json=payload), 202)
            replay = checked(client.post(path, headers=owner, json=payload), 202)
            assert not first["events"][0]["replayed"]
            assert replay["events"][0]["replayed"]
            checked(client.post(path, headers=owner, json={"events": [
                {**event, "eventId": str(uuid4())},
            ]}), 202)
            checked(client.post(path, json={"guestSessionId": str(guest_id), **payload}), 202)
            checked(client.post(path, headers=owner, json={"events": [{
                "eventId": str(uuid4()), "eventType": "product_click", "targetType": "product",
                "targetId": str(product_id), "surface": "for_you_grid", "occurredAt": stamp.isoformat(),
            }]}), 202)

            save_headers = {**owner, "Idempotency-Key": str(uuid4())}
            saved = checked(client.post("/v1/looks/saved", headers=save_headers, json={
                "title": "E7A synthetic saved look", "sourceContext": "hairstyle", "snapshot": {},
            }), 201)
            reaction = {"rating": "like", "targetSavedLookId": saved["id"]}
            feedback_headers = {**owner, "Idempotency-Key": str(uuid4())}
            def submit_feedback():
                return client.post("/v1/feedback", headers=feedback_headers, json=reaction).status_code

            with ThreadPoolExecutor(max_workers=2) as executor:
                assert list(executor.map(lambda _: submit_feedback(), range(2))) == [204, 204]
            assert submit_feedback() == 204
            checked(client.post("/v1/feedback", headers=feedback_headers, json={
                **reaction, "rating": "dislike",
            }), 409)
            checked(client.post("/v1/feedback", headers={
                **other, "Idempotency-Key": str(uuid4()),
            }, json=reaction), 404)

            with db() as reader_session:
                reader = BehavioralEvidenceReader(reader_session)
                rows = reader.list_for_owner(owner_id=owner_id)
                assert reader.list_for_owner(owner_id=other_id) == []
            assert len({(row.source, row.id) for row in rows}) == 5
            assert len(rows) == 5
            discovery = [row for row in rows if row.event_type == "look_select"]
            assert len(discovery) == 2
            assert all(row.observed_at == stamp and row.target_status == "unverified"
                       for row in discovery)
            click, = [row for row in rows if row.event_type == "product_click"]
            assert click.product_id == product_id
            assert click.current_product_color_id == "navy"
            assert click.current_product_material_id == "cotton"
            observed_feedback, = [row for row in rows if row.meaning == "explicit_feedback"]
            assert observed_feedback.target_id == saved["id"]
            assert client.delete(f"/v1/looks/saved/{saved['id']}", headers=owner).status_code == 204
            with db() as session:
                session.execute(delete(Product).where(Product.id == product_id))
                session.commit()
            with db() as reader_session:
                rows = BehavioralEvidenceReader(reader_session).list_for_owner(owner_id=owner_id)
            assert all(row.source != "saved_look" for row in rows)
            remaining_feedback, = [row for row in rows if row.meaning == "explicit_feedback"]
            assert remaining_feedback.id == observed_feedback.id
            assert remaining_feedback.observed_at == observed_feedback.observed_at
            assert remaining_feedback.target_status == "unknown"
            removed_click, = [row for row in rows if row.event_type == "product_click"]
            assert removed_click.id == click.id
            assert removed_click.target_id == str(product_id)
            assert removed_click.target_status == "unavailable"
            assert removed_click.current_product_color_id is None
            assert checked(client.get(PROFILE, headers=owner)) == profile
    finally:
        with db() as session:
            session.execute(delete(Product).where(Product.id == product_id))
            session.execute(delete(DiscoveryEvent).where(
                DiscoveryEvent.guest_session_id == guest_id,
                DiscoveryEvent.client_event_id == UUID(event["eventId"]),
            ))
            session.commit()


def test_e7b_preference_suggestion_lifecycle(db, create_owner):
    from app.domain.services.personalization import normalize_preferences
    from app.infrastructure.db.models import Product
    from app.infrastructure.db.repositories import UserStateRepositorySQL

    owner_id, owner = create_owner(preferences={"max_budget": 200})
    _, other = create_owner()
    products = [uuid4() for _ in range(3)]
    path = "/v1/users/me/preference-suggestions"
    stamp = datetime.now(timezone.utc) - timedelta(minutes=1)
    try:
        with db() as session:
            session.add_all([
                Product(id=product, title="E7B synthetic jacket", category="outerwear",
                        attributes={"color": "navy", "material": "cotton", "style_tags": ["minimalist"]})
                for product in products
            ])
            session.commit()
        with backend() as client:
            def event(product, kind, at):
                return {"eventId": str(uuid4()), "eventType": kind, "targetType": "product",
                        "targetId": str(product), "surface": "for_you_grid", "occurredAt": at.isoformat()}

            def review(item, action, version, headers=owner):
                return client.post(f"{path}/{item}/review", headers=headers,
                                   json={"action": action, "expectedVersion": version})

            baseline = checked(client.get(PROFILE, headers=owner))
            checked(client.post("/v1/discovery/events", headers=owner, json={
                "events": [event(product, "product_save", stamp) for product in products],
            }), 202)
            batch = checked(client.get(path, headers=owner))
            by_value = {row["value"]: row["id"] for row in batch["suggestions"]}
            assert set(by_value) == {"navy", "cotton", "minimalist"}
            assert checked(client.get(path, headers=other))["suggestions"] == []
            assert checked(client.get(PROFILE, headers=owner)) == baseline
            checked(review(by_value["navy"], "accept", batch["profileVersion"], other), 404)
            checked(client.post("/v1/discovery/events", headers=owner, json={
                "events": [event(products[0], "product_unsave", stamp + timedelta(seconds=1))],
            }), 202)
            checked(review(by_value["navy"], "accept", batch["profileVersion"]), 409)
            checked(client.post("/v1/discovery/events", headers=owner, json={
                "events": [event(products[0], "product_save", stamp + timedelta(seconds=2))],
            }), 202)
            competing_id = by_value["navy"]
            with ThreadPoolExecutor(max_workers=2) as executor:
                operations = [
                    executor.submit(review, competing_id, action, batch["profileVersion"])
                    for action in ("accept", "dismiss")
                ]
            assert sorted(op.result().status_code for op in operations) == [200, 409]
            assert competing_id not in {
                row["id"] for row in checked(client.get(path, headers=owner))["suggestions"]
            }
            latest = checked(client.get(path, headers=owner))
            reviewed = checked(review(by_value["minimalist"], "accept", latest["profileVersion"]))
            assert reviewed["preferences"]["stylePreferences"]["preferredAesthetics"] == ["minimalist"]
            assert reviewed["preferences"]["maxBudget"] == 200
            checked(review(by_value["cotton"], "dismiss", latest["profileVersion"]), 409)
            dismissed = checked(review(by_value["cotton"], "dismiss", reviewed["version"]))
            assert dismissed["preferences"]["stylePreferences"] == reviewed["preferences"]["stylePreferences"]
            assert checked(review(by_value["cotton"], "dismiss", reviewed["version"])) == dismissed
        with db() as session:
            record = UserStateRepositorySQL(session).get_profile(user_id=owner_id)
            assert record.preferences["dismissed_style_suggestions"]["preferredMaterials"] == ["cotton"]
            assert normalize_preferences(record.preferences).preferred_aesthetics == ("minimalist",)
        with backend() as client:
            assert checked(client.get(path, headers=owner))["suggestions"] == []
    finally:
        with db() as session:
            session.execute(delete(Product).where(Product.id.in_(products)))
            session.commit()


def test_e7c_controls_cutoff_replay_and_owner_isolation(db, create_owner):
    from app.infrastructure.db.models import DiscoveryEvent, Product

    owner_id, owner = create_owner(preferences={
        "explicit_style_preferences": {"preferredColors": ["black"]},
    })
    _, other = create_owner()
    products = [uuid4() for _ in range(3)]
    discovery = "/v1/discovery/events"
    suggestions = "/v1/users/me/preference-suggestions"
    control = "/v1/users/me/learning-controls"
    try:
        with db() as session:
            session.add_all([
                Product(id=product, title="E7C verification jacket", category="outerwear",
                        attributes={"color": "navy", "material": "cotton"})
                for product in products
            ])
            session.commit()
        with backend() as client:
            initial = checked(client.get(PROFILE, headers=owner))
            assert initial["learningControls"] == {"enabled": True, "evidenceCutoffAt": None}
            look = checked(client.post("/v1/looks/saved", headers={
                **owner, "Idempotency-Key": str(uuid4()),
            }, json={"title": "E7C retained look", "sourceContext": "hairstyle", "snapshot": {}}), 201)

            def favorite(product, stamp, kind="product_save"):
                return {"eventId": str(uuid4()), "eventType": kind, "targetType": "product",
                        "targetId": str(product), "surface": "for_you_grid", "occurredAt": stamp.isoformat()}

            def apply(action, version, headers=owner):
                return client.post(control, headers=headers, json={
                    "action": action, "expectedVersion": version,
                })

            old = datetime.now(timezone.utc) - timedelta(minutes=1)
            events = [favorite(product, old) for product in products]
            checked(client.post(discovery, headers=owner, json={"events": events}), 202)
            batch = checked(client.get(suggestions, headers=owner))
            ids = {item["value"]: item["id"] for item in batch["suggestions"]}
            assert set(ids) == {"navy", "cotton"}
            review = f"{suggestions}/{ids['cotton']}/review"
            dismissed = checked(client.post(review, headers=owner, json={
                "action": "dismiss", "expectedVersion": batch["profileVersion"],
            }))
            disabled = checked(apply("disable", dismissed["version"]))
            checked(apply("enable", dismissed["version"]), 409)
            checked(client.post(f"{suggestions}/{ids['navy']}/review", headers=owner, json={
                "action": "accept", "expectedVersion": disabled["version"],
            }), 409)
            assert checked(client.get(suggestions, headers=owner))["suggestions"] == []
            assert checked(client.get(PROFILE, headers=other))["learningControls"]["enabled"]
            enabled = checked(apply("enable", disabled["version"]))
            cutoff = datetime.fromisoformat(enabled["learningControls"]["evidenceCutoffAt"])
            replay = checked(client.post(discovery, headers=owner, json={"events": events}), 202)
            assert all(event["replayed"] for event in replay["events"])
            checked(client.post(discovery, headers=owner, json={
                "events": [favorite(product, old) for product in products],
            }), 202)
            assert checked(client.get(suggestions, headers=owner))["suggestions"] == []
            fresh = datetime.now(timezone.utc)
            assert fresh > cutoff
            checked(client.post(discovery, headers=owner, json={
                "events": [favorite(product, fresh) for product in products],
            }), 202)
            assert [item["value"] for item in checked(client.get(suggestions, headers=owner))["suggestions"]] == ["navy"]
            restored = checked(apply("resetDismissals", enabled["version"]))
            assert {item["value"] for item in checked(client.get(suggestions, headers=owner))["suggestions"]} == {"cotton", "navy"}
            with ThreadPoolExecutor(max_workers=2) as executor:
                reset = executor.submit(apply, "resetEvidence", restored["version"])
                accept = executor.submit(client.post, review, headers=owner, json={
                    "action": "accept", "expectedVersion": restored["version"],
                })
                assert sorted([reset.result().status_code, accept.result().status_code]) == [200, 409]
            latest = checked(client.get(PROFILE, headers=owner))
            final = checked(apply("resetEvidence", latest["version"]))
            assert final["preferences"]["stylePreferences"]["preferredColors"] == ["black"]
            assert checked(client.get(suggestions, headers=owner))["suggestions"] == []
            # At historical revision 0041, wardrobe_items.attributes (added in 0046)
            # is absent so GET /v1/looks/saved hydration cannot run; verify persisted
            # saved look ownership directly in PostgreSQL instead.
            with db() as session:
                from sqlalchemy import text
                saved_ids = {
                    str(v) for v in session.execute(
                        text("SELECT id FROM public.saved_looks WHERE user_id = :uid"),
                        {"uid": owner_id},
                    ).scalars().all()
                }
            assert look["id"] in saved_ids
        with db() as session:
            assert session.scalar(select(UserState.preferences).where(UserState.user_id == owner_id))[
                "behavioral_learning"
            ]["cutoff_at"] is not None
            assert len(session.scalars(select(DiscoveryEvent.id).where(
                DiscoveryEvent.user_id == owner_id,
            )).all()) == 9
    finally:
        with db() as session:
            session.execute(delete(Product).where(Product.id.in_(products)))
            session.commit()


def test_g5_favorite_order_availability_and_g4_preservation(db, create_owner):
    from app.infrastructure.db.models import Product

    preserved = {
        "preferredPatterns": ["stripe"], "excludedGarmentCategories": ["footwear"],
    }
    _, owner = create_owner(preferences={
        "explicit_style_preferences": preserved,
        "appearance_boundaries": "Keep natural color",
        "practical_restrictions": "Avoid dry cleaning",
    })
    _, other = create_owner()
    products = [uuid4() for _ in range(3)]
    earlier = datetime.now(timezone.utc) - timedelta(minutes=2)
    later = earlier + timedelta(minutes=1)
    suggestions = "/v1/users/me/preference-suggestions"
    try:
        with db() as session:
            session.add_all([
                Product(id=product, title="G5 verification jacket", category="outerwear",
                        availability=True, attributes={"color": "navy"})
                for product in products
            ])
            session.commit()
        with backend() as client:
            def event(product, at, kind="product_save"):
                return {
                    "eventId": str(uuid4()), "eventType": kind, "targetType": "product",
                    "targetId": str(product), "surface": "for_you_hero", "occurredAt": at.isoformat(),
                }

            def submit(*events):
                return checked(client.post("/v1/discovery/events", headers=owner, json={
                    "events": list(events),
                }), 202)

            def candidates(headers=owner):
                return checked(client.get(suggestions, headers=headers))

            submit(event(products[0], later, "product_unsave"))
            saves = [event(product, earlier) for product in products]
            submit(*saves)
            assert all(row["replayed"] for row in submit(*saves)["events"])
            assert candidates()["suggestions"] == []
            submit(event(products[0], datetime.now(timezone.utc)))
            assert candidates(other)["suggestions"] == []

            with db() as session:
                session.get(Product, products[0]).availability = False
                session.commit()
            assert candidates()["suggestions"] == []
            with db() as session:
                session.get(Product, products[0]).availability = True
                session.commit()
            batch = candidates()
            choice, = batch["suggestions"]
            accepted = checked(client.post(
                f"{suggestions}/{choice['id']}/review", headers=owner,
                json={"action": "accept", "expectedVersion": batch["profileVersion"]},
            ))
            reset = checked(client.post("/v1/users/me/learning-controls", headers=owner, json={
                "action": "resetEvidence", "expectedVersion": accepted["version"],
            }))
            assert reset["preferences"]["stylePreferences"] == {
                **preserved, "preferredColors": ["navy"],
            }
            assert reset["preferences"]["appearanceBoundaries"] == "Keep natural color"
            assert reset["preferences"]["practicalRestrictions"] == "Avoid dry cleaning"
            assert candidates()["suggestions"] == []
    finally:
        with db() as session:
            session.execute(delete(Product).where(Product.id.in_(products)))
            session.commit()


def test_explicit_style_preferences_reach_consumers_from_postgresql(db, create_owner):
    """The persisted JSONB projects into the shared consumer view, owner-scoped."""
    from app.domain.services.personalization import normalize_preferences
    from app.infrastructure.db.repositories import UserStateRepositorySQL
    from app.main import _resolve_assistant_profile_preferences

    a_id, a = create_owner(preferences={"preferred_colors": ["navy"]})
    b_id, b = create_owner()
    with backend() as client:
        initial = checked(client.get(PROFILE, headers=a))
        checked(patch(client, a, initial["version"], stylePreferences={
            "preferredAesthetics": ["minimalist"],
            "preferredColors": ["black", "navy"],
            "dislikedColors": ["beige"],
            "preferredMaterials": ["cotton"],
            "excludedMaterials": ["suede"],
        }))
        foreign = checked(client.get(PROFILE, headers=b))
        checked(patch(client, b, foreign["version"], stylePreferences={
            "preferredColors": ["burgundy"],
        }))

    def consumed(user_id):
        with db() as session:
            record = UserStateRepositorySQL(session).get_profile(user_id=user_id)
            assert record is not None
            return record, normalize_preferences(record.preferences)

    record, prefs = consumed(a_id)
    assert prefs.preferred_aesthetics == ("minimalist",)
    assert prefs.preferred_colors == ("black", "navy")
    assert prefs.disliked_colors == ("beige",)
    assert prefs.preferred_materials == ("cotton",)
    assert prefs.excluded_materials == ("suede",)
    assistant = _resolve_assistant_profile_preferences(record)
    assert assistant is not None
    assert assistant.preferredColors == ["black", "navy"]
    assert assistant.dislikedColors == ["beige"]
    assert assistant.excludedMaterials == ["suede"]

    other_record, other_prefs = consumed(b_id)
    assert other_prefs.preferred_colors == ("burgundy",)
    assert other_prefs.disliked_colors == ()
    assert other_prefs.excluded_materials == ()

    # An explicit clear must not fall back to the legacy preferred_colors row.
    with backend() as client:
        current = checked(client.get(PROFILE, headers=a))
        checked(patch(client, a, current["version"], stylePreferences={
            "preferredColors": [],
        }))
    _, cleared = consumed(a_id)
    assert cleared.preferred_colors == ()
    assert cleared.preferred_aesthetics == ("minimalist",)


def test_e6c_stylist_reads_fresh_owner_context(create_owner, monkeypatch):
    from app.ai import engine
    from app.models.schemas import AssistantReply

    _, a = create_owner(preferences={
        "lifestyle": {"workEnvironment": ["remote"], "comfortRequirements": ["warmth"]},
        "min_budget": 0, "max_budget": 120.25, "budget_currency": "EUR",
        "daily_styling_minutes": 0, "weekly_maintenance_minutes": 0,
    })
    _, b = create_owner()
    observed = []

    def capture(request, **_):
        observed.append(engine._context_summary(request.user))
        return AssistantReply(intent="outfit", text="Deterministic fixture")

    import app.main as app_main
    monkeypatch.setattr(engine, "handle", capture)
    # Historical revision 0041 predates wardrobe_items.attributes (migration 0046);
    # isolate this test to fresh UserState owner context (budget/lifestyle/preferences).
    monkeypatch.setattr(app_main, "_load_authoritative_wardrobe", lambda *args, **kwargs: [])
    request = {
        "messages": [{"role": "user", "content": "What should I wear to the office?"}],
        "user": {"profilePreferences": {"maxBudget": 999}},
    }

    def context(client, headers):
        observed.clear()
        checked(client.post("/v1/assistant/chat", headers=headers, json=request))
        (summary,) = observed
        assert "999" not in summary
        return summary

    # The capture stays in-process; use real HTTP processes for the write and
    # the independent restart read of the same committed owner profile.
    with backend() as writer:
        initial = checked(writer.get(PROFILE, headers=a))
        with TestClient(app) as client:
            summary = context(client, a)
            assert '"minimum": 0' in summary and '"maximum": 120.25' in summary
            assert '"currency": "EUR"' in summary
            assert '"workEnvironment": ["Remote"]' in summary
            assert '"comfortRequirements": ["Warmth"]' in summary
            assert "0 minutes per day" in summary and "0 minutes per week" in summary
        assert checked(writer.get(PROFILE, headers=a)) == initial
        updated = checked(patch(writer, a, initial["version"], lifestyle={
            "workEnvironment": [], "comfortRequirements": ["breathable_clothing"],
        }))
        cleared = checked(patch(writer, a, updated["version"], practicalConstraints={
            "minBudget": None, "maxBudget": None, "budgetCurrency": None,
            "dailyStylingMinutes": None, "weeklyMaintenanceMinutes": None,
        }))
    with backend() as restarted:
        assert checked(restarted.get(PROFILE, headers=a)) == cleared
        assert "lifestyle" not in checked(restarted.get(PROFILE, headers=b))["preferences"]
    with TestClient(app) as fresh:
        summary = context(fresh, a)
        assert '"workEnvironment": []' in summary
        assert '"comfortRequirements": ["Breathable clothing"]' in summary
        assert "General shopping budget" not in summary and "Daily styling" not in summary
        assert "Recurring upkeep" not in summary
        foreign = context(fresh, b)
        assert "Usual lifestyle" not in foreign and "Recurring upkeep" not in foreign


def test_practical_constraints_lifecycle_in_postgresql(db, create_owner):
    _, a = create_owner(preferences={"max_budget": 125.5, "lifestyle": {"dailyRoutine": "mixed"}})
    _, b = create_owner()
    with backend() as client:
        initial = checked(client.get(PROFILE, headers=a))
        version = initial["version"]
        checked(patch(client, a, version, practicalConstraints={"budgetCurrency": "USD"}), 422)
        saved = checked(patch(client, a, version, practicalConstraints={
            "budgetCurrency": "USD", "minBudget": 0, "maxBudget": 125.5,
            "dailyStylingMinutes": 0, "weeklyMaintenanceMinutes": 75,
        }))
        version = saved["version"]
        assert checked(patch(client, a, version, practicalConstraints={"budgetCurrency": " usd "})) == saved
        checked(client.patch(PROFILE, headers=a, json={"maxBudget": -1}), 422)
        checked(patch(client, a, version, practicalConstraints={"minBudget": 130}), 422)
        with ThreadPoolExecutor(max_workers=2) as pool:
            outcomes = list(pool.map(lambda minutes: patch(
                client, a, version, practicalConstraints={"weeklyMaintenanceMinutes": minutes},
            ).status_code, (100, 110)))
        assert sorted(outcomes) == [200, 409]
        other = checked(client.get(PROFILE, headers=b))
        assert "minBudget" not in other["preferences"]
    with backend() as fresh:
        current = checked(fresh.get(PROFILE, headers=a))
        assert current["preferences"]["maxBudget"] == 125.5
        assert current["preferences"]["dailyStylingMinutes"] == 0
        assert current["preferences"]["lifestyle"] == {"dailyRoutine": "mixed"}
        cleared = checked(patch(fresh, a, current["version"], practicalConstraints={
            "minBudget": None, "budgetCurrency": None, "weeklyMaintenanceMinutes": None,
        }))
        assert cleared["preferences"]["maxBudget"] == 125.5
        assert not {"minBudget", "budgetCurrency", "weeklyMaintenanceMinutes"} & cleared["preferences"].keys()


def test_lifestyle_lifecycle_in_postgresql(db, create_owner):
    """Owner-authored lifestyle survives writes, clears, restarts and races."""
    a_id, a = create_owner(preferences={"dislikes": "loud prints", "max_budget": 250})
    b_id, b = create_owner()
    with backend() as client:
        initial = checked(client.get(PROFILE, headers=a))
        assert set(initial["lifestyleOptions"]) == {
            "dailyRoutine", "workEnvironment", "regularActivities",
            "comfortRequirements", "dressRequirements", "climateContext",
        }
        assert initial["lifestyleOptions"]["dailyRoutine"]["mixed"] == "Mixed"
        assert "lifestyle" not in initial["preferences"]

        added = checked(patch(client, a, initial["version"], lifestyle={
            "dailyRoutine": "Mixed",
            "workEnvironment": ["Office", "office", "REMOTE"],
            "regularActivities": ["walking", "Commuting"],
            "comfortRequirements": ["warmth"],
            "dressRequirements": ["smart_casual"],
            "lifestyleNote": "  Long days on my feet  ",
        }))
        assert added["version"] == initial["version"] + 1
        assert added["preferences"]["lifestyle"] == {
            "dailyRoutine": "mixed",
            "workEnvironment": ["office", "remote"],
            "regularActivities": ["commuting", "walking"],
            "comfortRequirements": ["warmth"],
            "dressRequirements": ["smart_casual"],
            "lifestyleNote": "Long days on my feet",
        }
        assert added["preferences"]["dislikes"] == "loud prints"
        assert added["preferences"]["maxBudget"] == 250

        checked(patch(client, a, added["version"], lifestyle={
            "dailyRoutine": "sometimes",
        }), 422)
        checked(patch(client, a, added["version"], lifestyle={
            "workEnvironment": ["moon_base"],
        }), 422)
        checked(patch(client, a, added["version"], lifestyle={
            "unknownField": [],
        }), 422)
        checked(patch(client, a, added["version"], lifestyle={
            "dailyRoutine": ["mixed"],
        }), 422)
        checked(client.patch(PROFILE, headers=a, json={
            "lifestyle": {"dailyRoutine": "mixed"},
        }), 422)
        assert checked(client.get(PROFILE, headers=a)) == added

        checked(patch(client, a, initial["version"], lifestyle={
            "dailyRoutine": "mixed",
        }), 409)

        sparse = checked(patch(client, a, added["version"], lifestyle={
            "regularActivities": ["travel"],
        }))
        assert sparse["preferences"]["lifestyle"]["regularActivities"] == ["travel"]
        assert sparse["preferences"]["lifestyle"]["dailyRoutine"] == "mixed"
        assert sparse["preferences"]["lifestyle"]["lifestyleNote"] == "Long days on my feet"

        same = patch(client, a, sparse["version"], lifestyle={
            "dailyRoutine": "Mixed",
            "workEnvironment": ["REMOTE", "office"],
        })
        assert checked(same) == sparse

        cleared = checked(patch(client, a, sparse["version"], lifestyle={
            "dailyRoutine": None,
            "workEnvironment": [],
            "lifestyleNote": "   ",
        }))
        assert "dailyRoutine" not in cleared["preferences"]["lifestyle"]
        assert cleared["preferences"]["lifestyle"]["workEnvironment"] == []
        assert "lifestyleNote" not in cleared["preferences"]["lifestyle"]
        assert cleared["preferences"]["lifestyle"]["regularActivities"] == ["travel"]
        assert cleared["preferences"]["lifestyle"]["comfortRequirements"] == ["warmth"]

        foreign = checked(client.get(PROFILE, headers=b))
        assert "lifestyle" not in foreign["preferences"]
        checked(patch(client, b, foreign["version"], lifestyle={
            "dailyRoutine": "mostly_seated",
        }))
        assert checked(client.get(PROFILE, headers=a)) == cleared

        with ThreadPoolExecutor(max_workers=2) as pool:
            requests = [
                pool.submit(patch, client, a, cleared["version"], lifestyle={
                    "comfortRequirements": ["breathable_clothing"],
                }),
                pool.submit(patch, client, a, cleared["version"], lifestyle={
                    "dressRequirements": ["casual"],
                }),
            ]
            statuses = sorted(request.result(timeout=10).status_code for request in requests)
        assert statuses == [200, 409]
        raced = checked(client.get(PROFILE, headers=a))
        assert raced["version"] == cleared["version"] + 1
        winner = raced["preferences"]["lifestyle"]
        base_lifestyle = cleared["preferences"]["lifestyle"]
        assert [
            key for key in ("comfortRequirements", "dressRequirements")
            if winner.get(key) != base_lifestyle.get(key)
        ] in (["comfortRequirements"], ["dressRequirements"])
        retried = checked(patch(client, a, raced["version"], lifestyle={
            "comfortRequirements": ["breathable_clothing"],
            "dressRequirements": ["casual"],
        }))
        assert retried["preferences"]["lifestyle"]["comfortRequirements"] == [
            "breathable_clothing"
        ]
        assert retried["preferences"]["lifestyle"]["dressRequirements"] == ["casual"]
        assert retried["preferences"]["dislikes"] == "loud prints"
        assert retried["preferences"]["maxBudget"] == 250
    with backend() as restarted:
        assert checked(restarted.get(PROFILE, headers=a)) == retried
        assert checked(restarted.get(PROFILE, headers=b))["preferences"]["lifestyle"] == {
            "dailyRoutine": "mostly_seated",
        }
