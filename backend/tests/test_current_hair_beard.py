from dataclasses import replace
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.api.deps import get_current_user_id
from app.api.routers import users
from app.domain.ports.repositories import AnalysisRunRecord, UserProfileRecord
from app.infrastructure.db.repositories import UserStateRepositorySQL
from app.infrastructure.db.session import get_db
from app.main import app
from app.domain.current_hair_beard import manual_length


FACIAL_DETAIL_FIELDS = {
    "foreheadHeightCategory": "short",
    "jawlineShape": "angular",
    "chinShape": "square",
    "cheekboneProminence": "moderate",
}
G2_HAIR_FIELDS = {
    "hairCoveragePattern": "front_less_dense",
    "hairGrowthDirection": "forward",
    "cowlickPresent": True,
    "hairLengthCm": 12.5,
}
G2_BEARD_FIELDS = {
    "beardCoveragePattern": "patchy",
    "beardGrowthDirection": "downward",
    "beardLengthCm": 2.5,
}
G2_FIELDS = {**G2_HAIR_FIELDS, **G2_BEARD_FIELDS}
ALL_FIELDS = {
    "hairTexture": "fine",
    "hairLengthCategory": "very_short",
    **G2_HAIR_FIELDS,
    "hairColor": "dark_brown",
    "hairlineBoundaryShape": "m_shaped",
    **FACIAL_DETAIL_FIELDS,
    "currentHairstyleId": "side_part",
    "beardPresent": True,
    "currentBeardStyleId": "classic_stubble",
    **G2_BEARD_FIELDS,
    "beardDensity": "sparse",
    "beardColor": "gray",
    "beardLengthCategory": "stubble",
}
BEARD_FIELDS = (
    "currentBeardStyleId", "beardCoveragePattern", "beardGrowthDirection",
    "beardLengthCm", "beardDensity", "beardColor", "beardLengthCategory",
)


@pytest.fixture
def profile_client(monkeypatch):
    owner, other = uuid4(), uuid4()
    owners = {
        user: UserProfileRecord(
            user_id=user, display_name="Owner",
            style_profile={
                "hair_type": "wavy", "hair_density": "medium",
                "facial_profile": {"raw_measurements_snapshot": {"private": True}},
            },
            preferences={"appearance_goals": "Workwear", "max_budget": 0},
            settings={}, flags={}, version=1,
        )
        for user in (owner, other)
    }
    session = SimpleNamespace(commit=lambda: None, rollback=lambda: None)

    class FakePersistence(UserStateRepositorySQL):
        def get_profile(self, *, user_id):
            return owners.get(user_id)

        def _lock_style_profile(self, user_id):
            profile = owners.get(user_id)
            return (profile.version, profile.style_profile) if profile else None

        def _read_budget_preferences(self, user_id):
            return owners[user_id].preferences

        def _update_profile_json(self, *, user_id, style_profile, preferences, settings, commit=True, record_history=True):
            previous = owners[user_id]
            style = dict(previous.style_profile)
            prefs = dict(previous.preferences)
            for target, patch in ((style, style_profile), (prefs, preferences)):
                for key, value in (patch or {}).items():
                    if value is None:
                        target.pop(key, None)
                    else:
                        target[key] = value
            if style != previous.style_profile or prefs != previous.preferences:
                owners[user_id] = replace(previous, style_profile=style, preferences=prefs, version=previous.version + 1)
            return True

    identity = SimpleNamespace(user=owner)
    monkeypatch.setattr(users, "UserStateRepositorySQL", FakePersistence)
    monkeypatch.setitem(app.dependency_overrides, get_current_user_id, lambda: identity.user)
    monkeypatch.setitem(app.dependency_overrides, get_db, lambda: session)
    yield TestClient(app), identity, owner, other, owners


def test_current_attributes_round_trip_and_clear_atomically(profile_client):
    client, identity, owner, other, owners = profile_client
    route = "/v1/users/me"
    initial = client.get(route).json()
    hairstyle = next(iter(initial["currentAppearanceOptions"]["currentHairstyleId"]))
    assert initial["styleProfile"]["beardPresent"] is None
    fields = {**ALL_FIELDS, "currentHairstyleId": hairstyle}
    original_face = owners[owner].style_profile["facial_profile"]
    updated = client.patch(route, json={"expectedVersion": 1, "styleProfile": fields})
    assert updated.status_code == 200, updated.text
    body = updated.json()
    assert body["version"] == 2
    for key, value in fields.items():
        assert body["styleProfile"][key] == value
        evidence = body["attributeEvidence"][key]
        assert evidence["value"] == value
        assert evidence["source"] == "user"
        assert evidence["observed_at"]
        assert evidence["confidence"] is None
        assert evidence["confirmed_by_user"] is False
    assert body["styleProfile"]["hairType"] == "wavy"
    assert body["styleProfile"]["hairDensity"] == "medium"
    assert body["preferences"] == {"appearanceGoals": "Workwear", "maxBudget": 0}
    assert owners[owner].style_profile["facial_profile"] == original_face
    assert "raw_measurements_snapshot" not in body["facialProfile"]
    same = client.patch(route, json={"expectedVersion": 2, "styleProfile": fields})
    assert same.json() == body
    stale = client.patch(route, json={"expectedVersion": 1, "styleProfile": {"beardPresent": False}})
    assert stale.status_code == 409
    contradictory = client.patch(route, json={
        "expectedVersion": 2, "styleProfile": {"beardPresent": False, "beardColor": "black"},
    })
    assert contradictory.status_code == 422
    assert client.get(route).json() == body
    cleared = client.patch(route, json={
        "expectedVersion": 2, "styleProfile": {"beardPresent": False, "hairColor": None, "beardStyle": "full_beard"},
    }).json()
    assert cleared["version"] == 3
    assert cleared["styleProfile"]["beardPresent"] is False
    assert cleared["attributeEvidence"]["beardPresent"]["value"] is False
    for key in (*BEARD_FIELDS, "hairColor"):
        assert cleared["styleProfile"][key] is None
        assert key not in cleared["attributeEvidence"]
    assert cleared["styleProfile"]["currentHairstyleId"] == hairstyle
    assert "beardStyle" not in cleared["styleProfile"]
    assert client.patch(route, json={"expectedVersion": 3, "styleProfile": {"beardDensity": "dense"}}).status_code == 422
    unknown = client.patch(route, json={
        "expectedVersion": 3, "styleProfile": {"beardPresent": None, "beardDensity": "dense"},
    }).json()
    assert unknown["styleProfile"]["beardPresent"] is None
    assert unknown["styleProfile"]["beardDensity"] == "dense"
    identity.user = other
    other_profile = client.get(route).json()
    assert other_profile["version"] == 1
    assert other_profile["styleProfile"]["hairTexture"] is None
    assert other_profile["styleProfile"]["beardDensity"] is None


def test_manual_facial_details_round_trip_clear_and_preserve_geometry(profile_client):
    client, _, owner, _, owners = profile_client
    route = "/v1/users/me"
    original_facial = owners[owner].style_profile["facial_profile"]
    assert client.get(route).json()["version"] == 1
    updated = client.patch(route, json={
        "expectedVersion": 1, "styleProfile": FACIAL_DETAIL_FIELDS,
    })
    assert updated.status_code == 200, updated.text
    body = updated.json()
    assert body["version"] == 2
    for key, value in FACIAL_DETAIL_FIELDS.items():
        assert body["styleProfile"][key] == value
        evidence = body["attributeEvidence"][key]
        assert evidence["value"] == value and evidence["source"] == "user"
        assert evidence["confidence"] is None and not evidence["confirmed_by_user"]
    assert body["styleProfile"]["hairType"] == "wavy"
    assert owners[owner].style_profile["facial_profile"] == original_facial
    identical = client.patch(route, json={
        "expectedVersion": 2, "styleProfile": FACIAL_DETAIL_FIELDS,
    })
    assert identical.json() == body
    cleared = client.patch(route, json={
        "expectedVersion": 2,
        "styleProfile": {key: None for key in FACIAL_DETAIL_FIELDS},
    }).json()
    assert cleared["version"] == 3
    for key in FACIAL_DETAIL_FIELDS:
        assert cleared["styleProfile"][key] is None
        assert key not in cleared["attributeEvidence"]
    assert cleared["styleProfile"]["hairType"] == "wavy"
    assert cleared["preferences"] == {"appearanceGoals": "Workwear", "maxBudget": 0}
    assert owners[owner].style_profile["facial_profile"] == original_facial


def test_hair_beard_coverage_growth_and_measurements_round_trip(profile_client):
    client, _, owner, _, owners = profile_client
    route = "/v1/users/me"
    original_facial = owners[owner].style_profile["facial_profile"]
    updated = client.patch(route, json={
        "expectedVersion": 1, "styleProfile": G2_HAIR_FIELDS,
    })
    assert updated.status_code == 200, updated.text
    body = updated.json()
    assert body["version"] == 2
    for key, value in G2_HAIR_FIELDS.items():
        assert body["styleProfile"][key] == value
        assert body["attributeEvidence"][key]["value"] == value
        assert body["attributeEvidence"][key]["confidence"] is None
    assert body["attributeEvidence"]["hairLengthCm"]["measurement_method"] == "self_reported_cm"
    assert body["attributeEvidence"]["hairCoveragePattern"]["measurement_method"] is None
    assert body["styleProfile"]["hairType"] == "wavy"
    assert body["styleProfile"]["beardPresent"] is None

    beards = client.patch(route, json={
        "expectedVersion": 2,
        "styleProfile": {**G2_BEARD_FIELDS, "beardPresent": True},
    })
    assert beards.status_code == 200, beards.text
    body = beards.json()
    assert body["version"] == 3
    for key, value in G2_BEARD_FIELDS.items():
        assert body["styleProfile"][key] == value
        assert body["attributeEvidence"][key]["value"] == value
    assert body["attributeEvidence"]["beardLengthCm"]["measurement_method"] == "self_reported_cm"
    assert client.patch(route, json={
        "expectedVersion": 3, "styleProfile": G2_FIELDS,
    }).json() == body

    cleared = client.patch(route, json={
        "expectedVersion": 3,
        "styleProfile": {key: None for key in G2_HAIR_FIELDS},
    }).json()
    assert cleared["version"] == 4
    for key in G2_HAIR_FIELDS:
        assert cleared["styleProfile"][key] is None
        assert key not in cleared["attributeEvidence"]
    assert cleared["styleProfile"]["beardCoveragePattern"] == "patchy"
    assert cleared["preferences"] == {"appearanceGoals": "Workwear", "maxBudget": 0}
    assert owners[owner].style_profile["facial_profile"] == original_facial


@pytest.mark.parametrize("field,value", [
    ("hairLengthCm", True),
    ("hairLengthCm", 0),
    ("hairLengthCm", -1),
    ("hairLengthCm", 300.1),
    ("beardLengthCm", False),
    ("beardLengthCm", 150.1),
])
def test_hair_beard_measurements_reject_invalid_values(profile_client, field, value):
    client, _, _, _, _ = profile_client
    route = "/v1/users/me"
    assert client.patch(route, json={
        "expectedVersion": 1, "styleProfile": {field: value},
    }).status_code == 422
    assert client.get(route).json()["version"] == 1


def test_manual_length_rejects_nonfinite_and_out_of_range_values():
    for value in (float("nan"), float("inf"), float("-inf"), True, 0, 300.1):
        assert manual_length("hairLengthCm", value) is None
    for value in (float("nan"), float("inf"), float("-inf"), False, 0, 150.1):
        assert manual_length("beardLengthCm", value) is None
    assert manual_length("hairLengthCm", 300) == 300
    assert manual_length("beardLengthCm", 150) == 150


@pytest.mark.parametrize("field", ALL_FIELDS)
def test_current_attributes_reject_unsupported_values(profile_client, field):
    client, _, _, _, _ = profile_client
    route = "/v1/users/me"
    assert client.patch(route, json={
        "expectedVersion": 1, "styleProfile": {field: "not_a_supported_value"},
    }).status_code == 422
    assert client.get(route).json()["version"] == 1


def test_current_appearance_patch_requires_version(profile_client):
    client, _, _, _, _ = profile_client
    assert client.patch("/v1/users/me", json={
        "styleProfile": {"beardPresent": False},
    }).status_code == 422


@pytest.fixture
def review_run(profile_client, monkeypatch):
    _, _, owner, _, _ = profile_client
    run_id = uuid4()
    now = datetime.now(timezone.utc)
    observations = {
        key: {
            "value": value, "source_run_id": str(run_id), "source": "ollama-vision-v1",
            "algorithm_version": "hair-beard-vision-v1", "model_version": "fixture",
            "analysis_timestamp": now.isoformat(), "status": "estimated",
            "confidence": 1, "private": "hidden",
        }
        for key, value in {"hairType": "curly", "hairColor": "gray", "beardPresent": False}.items()
    }
    run = AnalysisRunRecord(
        id=run_id, run_type="hairstyle", status="completed", engine_version="rules-v1",
        created_at=now, completed_at=now, input_media={},
        result={"hairBeardObservations": observations}, error=None,
    )
    monkeypatch.setattr(users, "AnalysisRunRepositorySQL", lambda db: SimpleNamespace(
        get_for_user=lambda *, user_id, run_id: run if user_id == owner and run_id == run.id else None,
    ))
    return run, observations


def _review(client, run, version, selections, **kwargs):
    return client.patch("/v1/users/me", json={
        "expectedVersion": version,
        "hairBeardReview": {"runId": str(run.id), "selections": selections, **kwargs},
    })


def test_review_preserves_image_evidence_and_manualizes_correction(profile_client, review_run):
    client, _, owner, _, owners = profile_client
    run, observations = review_run
    response = _review(client, run, 1, {"hairType": None, "hairColor": "brown"})
    assert response.status_code == 200, response.text
    profile = response.json()
    assert profile["styleProfile"]["hairType"] == "curly"
    assert profile["styleProfile"]["hairColor"] == "brown"
    assert profile["styleProfile"]["beardPresent"] is None
    image = profile["attributeEvidence"]["hairType"]
    assert image["accepted_at"] and image["source"] == "ollama-vision-v1"
    assert image["source_run_id"] == str(run.id) and image["confidence"] is None
    assert image["model_version"] == "fixture" and not image["confirmed_by_user"]
    manual = profile["attributeEvidence"]["hairColor"]
    assert manual["source"] == "user" and manual["source_run_id"] is None
    assert manual["accepted_at"] is None
    assert observations["hairColor"]["value"] == "gray"
    assert "hidden" not in response.text
    assert profile["preferences"] == {"appearanceGoals": "Workwear", "maxBudget": 0}
    assert owners[owner].style_profile["facial_profile"]["raw_measurements_snapshot"]["private"]
    assert _review(client, run, 2, {"hairType": None}).json()["version"] == 2


def test_review_rejects_stale_clear_and_cross_owner(profile_client, review_run):
    client, identity, _, other, _ = profile_client
    run, observations = review_run
    assert _review(client, run, 1, {"hairColor": None}).status_code == 200
    assert client.patch("/v1/users/me", json={
        "expectedVersion": 2, "styleProfile": {"hairColor": None},
    }).status_code == 200
    assert _review(client, run, 2, {"hairColor": None}).status_code == 409
    assert client.get("/v1/users/me").json()["styleProfile"]["hairColor"] is None
    observations["hairColor"]["analysis_timestamp"] = (
        datetime.now(timezone.utc) - timedelta(hours=25)
    ).isoformat()
    assert _review(client, run, 3, {"hairColor": None}).status_code == 409
    identity.user = other
    assert _review(client, run, 1, {"hairColor": None}).status_code == 404


def test_review_rejects_fabrication_and_requires_beard_clear_confirmation(profile_client, review_run):
    client, _, _, _, _ = profile_client
    run, observations = review_run
    assert _review(client, run, 1, {"hairDensity": None}).status_code == 422
    assert _review(client, run, 1, {"hairColor": {"model_version": "fake"}}).status_code == 422
    assert _review(client, run, 1, {"hairColor": None}, confidence=1).status_code == 422
    assert _review(client, run, 1, {"hairColor": "impossible"}).status_code == 422
    observations["beardColor"] = {**observations["hairColor"], "value": "black"}
    assert _review(client, run, 1, {"beardPresent": None, "beardColor": None}).status_code == 422
    assert client.patch("/v1/users/me", json={
        "expectedVersion": 1, "styleProfile": {"beardDensity": "dense"},
    }).status_code == 200
    assert _review(client, run, 2, {"beardPresent": None}).status_code == 422
    response = _review(client, run, 2, {"beardPresent": None}, confirmBeardClear=True)
    assert response.status_code == 200, response.text
    assert response.json()["styleProfile"]["beardPresent"] is False
    assert response.json()["styleProfile"]["beardDensity"] is None


@pytest.fixture
def skin_body_fields():
    return {
        "skinUndertone": "neutral", "bodyShape": "triangle", "heightCm": 175,
        "shoulderWidthCm": 42.5, "chestCircumferenceCm": 96,
        "waistCircumferenceCm": 80, "hipCircumferenceCm": 100,
    }


def test_skin_body_profile_round_trip_and_sparse_clear(profile_client, skin_body_fields):
    client, identity, owner, other, owners = profile_client
    route = "/v1/users/me"
    owners[owner] = replace(
        owners[owner], preferences={**owners[owner].preferences, "preferred_fits": ["fitted"]},
    )
    before = owners[owner].style_profile
    size = {"category": "tops", "sizeSystem": "alpha", "sizeLabel": " m ", "brand": " Sample   Brand "}
    shoes = {"category": "footwear", "sizeSystem": "eu", "sizeLabel": "42.5"}
    payload = {
        "expectedVersion": 1,
        "styleProfile": {**skin_body_fields, "beardColor": "black", "skinTone": "w02", "bodyType": "average"},
        "clothingSizes": [size, shoes],
        "preferredFits": {"tops": "relaxed", "outerwear": "regular"},
    }
    response = client.patch(route, json=payload)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["version"] == 2
    for key, value in skin_body_fields.items():
        assert body["styleProfile"][key] == value
        evidence = body["attributeEvidence"][key]
        assert evidence["source"] == "user" and evidence["confidence"] is None
        assert evidence["observed_at"] and not evidence["confirmed_by_user"]
        assert evidence["measurement_method"] == ("self_reported_cm" if key.endswith("Cm") else None)
    ratios = body["bodyProportions"]
    assert ratios["waistToHipCircumference"] == {
        "value": 0.8, "method": "manual_cm_ratio_v1",
        "numerator": "waistCircumferenceCm", "denominator": "hipCircumferenceCm",
    }
    assert ratios["chestToWaistCircumference"]["value"] == pytest.approx(1.2)
    assert ratios["shoulderWidthToHeight"]["value"] == pytest.approx(42.5 / 175)
    assert body["preferences"]["clothingSizes"] == [
        {**size, "brand": "Sample Brand", "sizeLabel": "M"}, {**shoes, "brand": None},
    ]
    assert body["preferences"]["preferredFitsByCategory"] == payload["preferredFits"]
    assert body["preferences"]["preferred_fits"] == ["fitted"]
    assert body["preferences"]["maxBudget"] == 0
    assert body["preferences"]["appearanceGoals"] == "Workwear"
    assert body["styleProfile"]["hairType"] == "wavy"
    assert owners[owner].style_profile["facial_profile"] == before["facial_profile"]
    identical = client.patch(route, json={
        **payload, "expectedVersion": 2, "styleProfile": skin_body_fields,
    })
    assert identical.json() == body
    cleared = client.patch(route, json={
        "expectedVersion": 2, "styleProfile": {"waistCircumferenceCm": None},
        "clothingSizes": [{**size, "brand": "sample brand", "sizeLabel": None}],
        "preferredFits": {"tops": None},
    }).json()
    assert set(cleared["bodyProportions"]) == {"shoulderWidthToHeight"}
    assert "waistCircumferenceCm" not in cleared["attributeEvidence"]
    assert cleared["preferences"]["clothingSizes"] == [{**shoes, "brand": None}]
    assert cleared["preferences"]["preferredFitsByCategory"] == {"outerwear": "regular"}
    assert cleared["styleProfile"]["beardColor"] == "black"
    assert client.patch(route, json={"expectedVersion": 2, "styleProfile": skin_body_fields}).status_code == 409
    identity.user = other
    assert client.get(route).json()["styleProfile"]["heightCm"] is None


@pytest.mark.parametrize("patch", [
    {"styleProfile": {"skinUndertone": "golden"}},
    {"styleProfile": {"bodyShape": "curvy"}},
    {"styleProfile": {"heightCm": "6 ft"}},
    {"styleProfile": {"shoulderWidthCm": "42"}},
    {"styleProfile": {"chestCircumferenceCm": True}},
    {"styleProfile": {"waistCircumferenceCm": -1}},
    {"styleProfile": {"hipCircumferenceCm": 0}},
    {"preferredFits": {"tops": "skinny"}},
    {"preferredFits": {"unknown": "regular"}},
    {"clothingSizes": [{"category": "tops", "sizeSystem": "alpha", "sizeLabel": "42"}]},
    {"clothingSizes": [{"category": "tops", "sizeSystem": "unsupported", "sizeLabel": "42"}]},
    {"clothingSizes": [
        {"category": "tops", "sizeSystem": "us", "sizeLabel": "8", "brand": "Label"},
        {"category": "tops", "sizeSystem": "US", "sizeLabel": "10", "brand": "label"},
    ]},
])
def test_skin_body_rejects_invalid_updates(profile_client, patch):
    client, _, _, _, _ = profile_client
    result = client.patch("/v1/users/me", json={"expectedVersion": 1, **patch})
    assert result.status_code == 422, result.text
    assert client.get("/v1/users/me").json()["version"] == 1


def test_skin_body_rejects_nonfinite_inputs_and_unrepresentable_ratios():
    from app.domain.skin_body_profile import body_proportions, positive_cm

    for value in (float("nan"), float("inf"), -float("inf"), 10**1000):
        assert positive_cm(value) is None
    assert body_proportions({"shoulder_width_cm": 1e308, "height_cm": 1e-308}) == {}
