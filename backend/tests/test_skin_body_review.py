"""Owner acceptance of run-scoped skin/body observations (E3C)."""

from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.api.routers import users
from app.application.skin_body_review import apply_skin_body_review
from app.domain.ports.repositories import AnalysisRunRecord
from tests.test_current_hair_beard import profile_client  # noqa: F401


def _observation(run_id, value, *, analyzed):
    return {
        "value": value,
        "status": "estimated",
        "source": "ollama-vision-v1",
        "capture_timestamp": None,
        "analysis_timestamp": analyzed.isoformat(),
        "model_version": "fixture",
        "algorithm_version": "skin-body-vision-v1",
        "source_run_id": str(run_id),
        "evidence_quality": "unknown",
        "confidence": None,
        "confirmed_by_user": False,
        "limitations": ["Image estimate. Visibility and classification accuracy are unverified."],
    }


@pytest.fixture
def body_run(profile_client, monkeypatch):
    _, _, owner, _, _ = profile_client
    run_id = uuid4()
    now = datetime.now(timezone.utc)
    observations = {
        "bodyShape": _observation(run_id, "triangle", analyzed=now),
        "bodyType": _observation(run_id, "slim", analyzed=now),
        "skinTone": _observation(run_id, "w03", analyzed=now),
    }
    result = {
        "analysisKind": "bodyAppearance",
        "observationStatus": "estimated",
        "skinBodyObservations": observations,
    }
    run = AnalysisRunRecord(
        id=run_id, run_type="outfit", status="completed", engine_version="body-appearance-v1",
        created_at=now, completed_at=now, input_media={}, result=result, error=None,
    )
    monkeypatch.setattr(users, "AnalysisRunRepositorySQL", lambda db: SimpleNamespace(
        get_for_user=lambda *, user_id, run_id: run if user_id == owner and run_id == run.id else None,
    ))
    return run, observations


def _review(client, run, version, selections, **extra):
    return client.patch("/v1/users/me", json={
        "expectedVersion": version,
        "skinBodyReview": {"runId": str(run.id), "selections": selections, **extra},
    })


def test_review_preserves_image_evidence_and_manualizes_correction(profile_client, body_run):
    client, _, owner, _, owners = profile_client
    run, observations = body_run
    response = _review(client, run, 1, {"bodyShape": None, "bodyType": "curvy"})
    assert response.status_code == 200, response.text
    profile = response.json()
    assert profile["version"] == 2
    assert profile["styleProfile"]["bodyShape"] == "triangle"
    assert profile["styleProfile"]["bodyType"] == "curvy"
    image = profile["attributeEvidence"]["bodyShape"]
    assert image["accepted_at"] and image["source"] == "ollama-vision-v1"
    assert image["source_run_id"] == str(run.id) and image["confidence"] is None
    assert image["model_version"] == "fixture" and not image["confirmed_by_user"]
    manual = profile["attributeEvidence"]["bodyType"]
    assert manual["source"] == "user" and manual["source_run_id"] is None
    assert manual["accepted_at"] is None and manual["confidence"] is None
    assert observations["bodyType"]["value"] == "slim"
    assert owners[owner].style_profile["facial_profile"]["raw_measurements_snapshot"]["private"]
    assert profile["styleProfile"]["heightCm"] is None
    assert profile["preferences"] == {"appearanceGoals": "Workwear", "maxBudget": 0}
    assert _review(client, run, 2, {"bodyShape": None}).json()["version"] == 2


def test_review_rejects_stale_version_stale_observation_and_cross_owner(profile_client, body_run):
    client, identity, _, other, _ = profile_client
    run, observations = body_run
    assert _review(client, run, 1, {"bodyShape": None}).status_code == 200
    assert client.patch("/v1/users/me", json={
        "expectedVersion": 2, "styleProfile": {"bodyShape": None},
    }).status_code == 200
    assert _review(client, run, 2, {"bodyShape": None}).status_code == 409
    assert client.get("/v1/users/me").json()["styleProfile"]["bodyShape"] is None
    observations["bodyShape"]["analysis_timestamp"] = (
        datetime.now(timezone.utc) - timedelta(hours=25)
    ).isoformat()
    assert _review(client, run, 3, {"bodyShape": None}).status_code == 409
    identity.user = other
    assert _review(client, run, 1, {"bodyShape": None}).status_code == 404


def test_review_rejects_fabrication_unsupported_values_and_absent_observations(profile_client, body_run):
    client, _, _, _, _ = profile_client
    run, observations = body_run
    assert _review(client, run, 1, {"heightCm": None}).status_code == 422
    assert _review(client, run, 1, {"skinUndertone": None}).status_code == 422
    assert _review(client, run, 1, {"bodyShape": "impossible"}).status_code == 422
    assert _review(client, run, 1, {"bodyShape": {"model_version": "fake"}}).status_code == 422
    assert _review(client, run, 1, {"bodyShape": None}, confidence=1).status_code == 422
    assert _review(client, run, 1, {}).status_code == 422
    observations["bodyShape"]["source"] = "user-supplied"
    assert _review(client, run, 1, {"bodyShape": None}).status_code == 422
    observations["bodyShape"]["source"] = "ollama-vision-v1"
    observations["bodyShape"]["status"] = "inferred"
    assert _review(client, run, 1, {"bodyShape": None}).status_code == 422
    observations["bodyShape"]["status"] = "estimated"
    observations.pop("skinTone")
    assert _review(client, run, 1, {"skinTone": None}).status_code == 422
    assert client.get("/v1/users/me").json()["version"] == 1


def test_review_rejects_unrelated_analysis_kind_and_requires_version(profile_client, body_run):
    client, _, _, _, _ = profile_client
    run, _ = body_run
    run.result["analysisKind"] = "garment"
    assert _review(client, run, 1, {"bodyShape": None}).status_code == 422
    assert client.get("/v1/users/me").json()["version"] == 1
    run.result["analysisKind"] = "bodyAppearance"
    assert client.patch("/v1/users/me", json={
        "skinBodyReview": {"runId": str(run.id), "selections": {"bodyShape": None}},
    }).status_code == 422
    assert client.patch("/v1/users/me", json={
        "expectedVersion": 1,
        "skinBodyReview": {"runId": str(run.id), "selections": {"bodyShape": None}},
        "styleProfile": {"bodyShape": "oval"},
    }).status_code == 422
    assert client.patch("/v1/users/me", json={
        "expectedVersion": 1,
        "skinBodyReview": {"runId": str(run.id), "selections": {"bodyShape": None}},
        "hairBeardReview": {"runId": str(run.id), "selections": {"hairType": None}},
    }).status_code == 422
    assert client.get("/v1/users/me").json()["version"] == 1


def test_review_exposes_skin_tone_and_body_type_options(profile_client):
    client, _, _, _, _ = profile_client
    options = client.get("/v1/users/me").json()["currentAppearanceOptions"]
    assert "w00" in options["skinTone"] and "w05" in options["skinTone"]
    assert options["bodyType"] == {"slim": "Slim", "average": "Average", "curvy": "Curvy", "plus": "Plus"}
    assert "triangle" in options["bodyShape"]


class _RecordingState:
    def __init__(self, run):
        self._run = run
        self.kwargs = None

    def update_profile(self, **kwargs):
        self.kwargs = kwargs
        return True

    def get_profile(self, *, user_id):
        return SimpleNamespace(user_id=user_id)


def test_review_disables_attribute_history_registry_writes(body_run):
    run, _ = body_run
    state = _RecordingState(run)
    apply_skin_body_review(
        runs=SimpleNamespace(get_for_user=lambda *, user_id, run_id: run),
        user_state=state, user_id=uuid4(), run_id=run.id,
        selections={"bodyShape": None}, expected_version=1,
    )
    assert state.kwargs["review_confirmed_beard_clear"] is False
    assert state.kwargs["current_appearance"] == {"body_shape": "triangle"}
    assert set(state.kwargs["accepted_evidence"]) == {"body_shape"}
