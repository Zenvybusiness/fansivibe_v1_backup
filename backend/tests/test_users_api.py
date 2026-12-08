"""API tests for the user/profile foundation (endpoint #06, `GET /v1/users/me`).

DB-backed — runs when PostgreSQL is reachable, skips otherwise
(see `tests/conftest.py`).
"""

from __future__ import annotations

import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.infrastructure.db.models import UserState, Users
from tests.conftest import make_session

pytestmark = pytest.mark.usefixtures("db")

from app.main import app  # noqa: E402

client = TestClient(app)
HEADERS = {"Authorization": "Bearer dev"}


def _dev_user_id(session):
    user = session.execute(
        select(Users).where(
            Users.auth_provider == "dev", Users.auth_subject == "dev-user"
        )
    ).scalar_one_or_none()
    if user is None:
        user = Users(
            auth_provider="dev", auth_subject="dev-user", display_name="Dev User"
        )
        session.add(user)
        session.flush()
        session.add(UserState(user_id=user.id))
    return user.id


def _seed_state(db, style_profile=None, preferences=None):
    Session = db
    with Session() as session:
        user_id = _dev_user_id(session)
        state = session.get(UserState, user_id)
        if style_profile is not None:
            state.style_profile = style_profile
        if preferences is not None:
            state.preferences = preferences
        session.commit()
        return user_id


def _make_other_user():
    Session = make_session()
    with Session() as session:
        other = Users(
            auth_provider="dev", auth_subject="other-user", display_name="Other User"
        )
        session.add(other)
        session.flush()
        session.add(
            UserState(
                user_id=other.id,
                style_profile={"face_shape": "Round"},
            )
        )
        session.commit()
        return other.id


# --- auth / unauthorized -----------------------------------------------------


def test_get_profile_requires_auth():
    resp = client.get("/v1/users/me")
    assert resp.status_code == 401
    assert resp.json()["error"]["code"] == "AUTHENTICATION_ERROR"


def test_get_profile_rejects_invalid_token():
    resp = client.get("/v1/users/me", headers={"Authorization": "Bearer wrong"})
    assert resp.status_code == 401
    assert resp.json()["error"]["code"] == "AUTHENTICATION_ERROR"


# --- authenticated user / missing profile ------------------------------------


def test_get_profile_returns_empty_profile_for_fresh_user(db):
    # A valid token resolves to the authenticated user even when no profile
    # data exists yet (e.g. "Explore Without Scanning" onboarding) — 200, not
    # an error, and nothing is fabricated.
    _seed_state(db)
    resp = client.get("/v1/users/me", headers=HEADERS)
    assert resp.status_code == 200
    body = resp.json()
    assert body["displayName"] == "Dev User"
    assert body["styleProfile"] == {
        **{field: None for field in body["styleProfile"]},
        "faceShape": None,
        "skinTone": None,
        "bodyType": None,
        "hairType": None,
        "hairDensity": None,
        "styleType": None,
        "sourceRunId": None,
    }
    assert len(body["styleProfile"]) == 47
    assert all(value is None for value in body["styleProfile"].values())
    assert body["preferences"] == {}
    assert body["settings"] == {}
    assert body["flags"] == {}
    assert body["version"] == 0


def test_get_profile_returns_404_when_projection_missing(db):
    user_id = _seed_state(db)
    Session = make_session()
    with Session() as session:
        state = session.get(UserState, user_id)
        session.delete(state)
        session.commit()

    resp = client.get("/v1/users/me", headers=HEADERS)
    assert resp.status_code == 404
    assert resp.json()["error"]["code"] == "NOT_FOUND"


# --- valid profile retrieval --------------------------------------------------


def test_get_profile_returns_valid_profile(db):
    _seed_state(
        db,
        style_profile={
            "face_shape": "Oval",
            "skin_tone": "Warm Medium",
            "body_type": "Athletic",
            "hair_type": "curly",
            "hair_density": "dense",
            "style_type": "Modern Classic",
            "source_run_id": str(uuid.uuid4()),
        },
        preferences={"preferred_occasions": ["smart_casual", "business"]},
    )
    resp = client.get("/v1/users/me", headers=HEADERS)
    assert resp.status_code == 200
    body = resp.json()

    assert body["displayName"] == "Dev User"
    expected_style = {field: None for field in body["styleProfile"]}
    expected_style.update({
        "faceShape": "Oval",
        "skinTone": "Warm Medium",
        "bodyType": "Athletic",
        "hairType": "curly",
        "hairDensity": "dense",
        "styleType": "Modern Classic",
        "sourceRunId": body["styleProfile"]["sourceRunId"],
    })
    assert len(body["styleProfile"]) == 47
    assert body["styleProfile"] == expected_style
    assert body["preferences"] == {"preferredOccasions": ["smart_casual", "business"]}
    assert body["settings"] == {}
    assert body["flags"] == {}
    assert body["version"] == 0
    assert set(body.keys()) == {
        "learningControls",
        "displayName",
        "styleProfile",
        "preferences",
        "settings",
        "flags",
        "version",
        "memorySummary",
        "facialProfile",
        "attributeEvidence",
        "currentAppearanceOptions",
        "bodyProportions",
        "stylePreferenceOptions",
        "lifestyleOptions",
        "budgetCurrencyOptions",
        "structuredGoals",
        "structuredGoalSubjects",
    }
    assert set(body["attributeEvidence"]) == {
        "faceShape", "skinTone", "bodyType", "hairType", "hairDensity", "styleType"
    }
    for wire, evidence in body["attributeEvidence"].items():
        assert evidence["value"] == body["styleProfile"][wire]
        assert evidence["source"] == "legacy"
        assert evidence["status"] == "unknown"
        assert evidence["confidence"] is None
        assert evidence["source_run_id"] is None
        assert evidence["observed_at"] is None
        assert evidence["analysis_timestamp"] is None
        assert evidence["confirmed_by_user"] is False


# --- user ownership (OW-1, 404-not-403) --------------------------------------


def test_get_profile_is_owner_scoped(db):
    _seed_state(db, style_profile={"face_shape": "Oval"})
    _make_other_user()

    # `/users/me` always returns the authenticated user's own profile — never
    # another user's data.
    resp = client.get("/v1/users/me", headers=HEADERS)
    assert resp.status_code == 200
    body = resp.json()
    assert body["attributeEvidence"]["faceShape"]["value"] == "Oval"
    assert body["displayName"] == "Dev User"
    expected_scoped_style = {field: None for field in body["styleProfile"]}
    expected_scoped_style["faceShape"] = "Oval"
    assert len(body["styleProfile"]) == 47
    assert body["styleProfile"] == expected_scoped_style


def test_attribute_evidence_read_patch_and_clear(db):
    from app.domain.facial_profile import FacialAttributeEvidence, SharedFacialProfile

    timestamp = "2026-12-01T08:00:00+00:00"
    face = FacialAttributeEvidence(
        value="oval", status="estimated", source="ollama-vision-v1",
        source_run_id="face-run", analysis_timestamp=timestamp, confidence=0.82,
        model_version="model-1", evidence_quality="limited",
        raw_measurements={"private": 1},
    )
    shared = SharedFacialProfile(
        face_shape=face,
        forehead=FacialAttributeEvidence(value="medium", status="inferred"),
        raw_measurements_snapshot={"private": 2},
    )
    style = {
        "face_shape": "oval",
        "_provenance_face_shape": {
            "value": "oval", "source": face.source, "status": "estimated",
            "source_run_id": "face-run", "observed_at": timestamp,
            "confidence": 0.82, "model_version": "model-1",
            "algorithm_version": "algorithm-1", "limitations": ["Limited lighting"],
            "raw_measurements": {"private": 3}, "provider_payload": {"private": 4},
            "facial_landmarks": [1], "transformation_matrix": [2],
        },
        "skin_tone": "w02",
        "_provenance_skin_tone": {
            "value": "w02", "source": "user", "confirmed_by_user": True,
            "confirmed_at": timestamp,
        },
        "body_type": "slim",
        "_provenance_body_type": {"value": "average", "confidence": 1},
        "_provenance_hair_density": {"value": "dense", "confidence": 1},
        "style_type": "minimalist",
        "_provenance_style_type": {
            "value": "minimalist", "status": "inferred", "source": "development-hash",
            "observed_at": timestamp,
        },
        "facial_profile": shared.to_dict(),
    }
    owner = _seed_state(db, style_profile=style)
    _make_other_user()
    response = client.get("/v1/users/me", headers=HEADERS)
    assert response.status_code == 200
    body = response.json()
    evidence = body["attributeEvidence"]
    assert evidence["faceShape"] == {
        "value": "oval", "source": "ollama-vision-v1", "status": "estimated",
        "source_run_id": "face-run", "observed_at": timestamp,
        "analysis_timestamp": timestamp, "confidence": 0.82,
        "model_version": "model-1", "algorithm_version": "algorithm-1",
        "limitations": ["Limited lighting"], "evidence_quality": "limited",
        "confirmed_by_user": False, "confirmed_at": None,
        "accepted_at": None, "capture_timestamp": None,
        "confirmation_method": None, "measurement_method": None,
    }
    assert evidence["skinTone"]["status"] == "confirmed"
    assert evidence["skinTone"]["confirmed_at"] == timestamp
    assert evidence["skinTone"]["confidence"] is None
    assert evidence["bodyType"]["source"] == "legacy"
    assert evidence["bodyType"]["confidence"] is None
    assert "hairDensity" not in evidence
    assert evidence["styleType"]["status"] == "inferred"
    assert evidence["styleType"]["source"] == "development-hash"
    assert evidence["styleType"]["observed_at"] == timestamp
    assert evidence["styleType"]["analysis_timestamp"] is None
    assert body["facialProfile"]["subjects"]["forehead"]["value"] == "medium"
    with db() as session:
        stored = session.get(UserState, owner)
        assert stored.style_profile == style
        assert stored.version == body["version"]

    correction = client.patch(
        "/v1/users/me", headers=HEADERS, json={
            "styleProfile": {
                "faceShape": "square",
                "_provenance_face_shape": {"confidence": 1, "confirmed_by_user": True},
            },
            "attributeEvidence": {"faceShape": {"model_version": "fabricated"}},
        },
    )
    assert correction.status_code == 200
    corrected = correction.json()
    manual = corrected["attributeEvidence"]["faceShape"]
    assert manual["value"] == corrected["styleProfile"]["faceShape"] == "square"
    assert manual["source"] == "user"
    assert manual["confidence"] is None
    assert manual["confirmed_by_user"] is False
    assert manual["confirmed_at"] is None
    assert manual["model_version"] is None
    assert manual["analysis_timestamp"] is None
    assert manual["observed_at"] is not None
    assert corrected["attributeEvidence"]["skinTone"] == evidence["skinTone"]
    assert corrected["version"] == body["version"] + 1

    cleared = client.patch(
        "/v1/users/me", headers=HEADERS, json={"styleProfile": {"faceShape": None}},
    )
    assert cleared.status_code == 200
    result = cleared.json()
    assert result["styleProfile"]["faceShape"] is None
    assert "faceShape" not in result["attributeEvidence"]
    assert result["facialProfile"]["subjects"]["face_shape"]["value"] is None
    assert result["facialProfile"]["subjects"]["forehead"]["value"] == "medium"
    assert result["version"] == body["version"] + 2
