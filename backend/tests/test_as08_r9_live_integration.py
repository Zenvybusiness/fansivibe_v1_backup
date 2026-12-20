"""AS08-R9 live backend + PostgreSQL integration verification.

Exercises real FastAPI endpoints, real Bearer session authentication, and
real PostgreSQL 18 JSONB persistence for Grooming & Beard Advisor flows.
"""

from __future__ import annotations

import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.infrastructure.db.models import SavedLooks
from tests.conftest import make_session

pytestmark = pytest.mark.usefixtures("db")

from app.main import app  # noqa: E402

client = TestClient(app)


def _register_user(email: str, password: str, display_name: str) -> tuple[str, dict]:
    resp = client.post(
        "/v1/auth/register",
        headers={"Idempotency-Key": str(uuid.uuid4())},
        json={
            "email": email,
            "password": password,
            "displayName": display_name,
        },
    )
    assert resp.status_code == 201, resp.text
    body = resp.json()
    assert body["tokenType"] == "bearer"
    assert body["accessToken"]
    return body["accessToken"], body["profile"]


def test_as08_r9_live_grooming_beard_persistence_roundtrip(db):
    # 1. Authenticate test user A via real registration + login
    email_a = f"as08_a_{uuid.uuid4().hex[:8]}@example.com"
    pw_a = "TestPass!23456"
    token_a, _ = _register_user(email_a, pw_a, "AS08 User A")
    login_resp = client.post(
        "/v1/auth/login",
        json={"email": email_a, "password": pw_a},
    )
    assert login_resp.status_code == 200, login_resp.text
    token_a = login_resp.json()["accessToken"]
    headers_a = {"Authorization": f"Bearer {token_a}"}

    # 2. Retrieve existing user profile
    me_resp = client.get("/v1/users/me", headers=headers_a)
    assert me_resp.status_code == 200, me_resp.text
    profile = me_resp.json()
    v0 = profile["version"]
    assert isinstance(v0, int)

    # Seed existing hairstyle & preference data to verify non-overwrite later
    seed_resp = client.patch(
        "/v1/users/me",
        headers=headers_a,
        json={
            "expectedVersion": v0,
            "styleProfile": {"hairLengthCategory": "short"},
            "preferredOccasions": ["smart_casual"],
            "settings": {"hairPreferences": ["avoidVeryShortSides"]},
        },
    )
    assert seed_resp.status_code == 200, seed_resp.text
    v1 = seed_resp.json()["version"]
    assert v1 == v0 + 1

    # 3. Generate/update grooming & beard preferences without overwriting hair/prefs
    grooming_settings = {
        "focusAreas": ["skin_care", "beard_care", "hair_care", "hygiene_basics"],
        "skinType": "sensitive",
        "timeBudget": "quick",
        "sensitivities": ["fragrance_free", "alcohol_free"],
        "preferencesNote": "Keep routine under 3 minutes",
    }
    beard_settings = {
        "goal": "maintain_current",
        "constraints": ["avoidDailyRazor"],
        "customNotes": "Keep clean neckline",
    }
    update_resp = client.patch(
        "/v1/users/me",
        headers=headers_a,
        json={
            "expectedVersion": v1,
            "styleProfile": {
                "beardPresent": True,
                "beardLengthCategory": "short",
            },
            "settings": {
                "groomingAdvisor": grooming_settings,
                "beardAdvisor": beard_settings,
            },
        },
    )
    assert update_resp.status_code == 200, update_resp.text
    updated_profile = update_resp.json()
    v2 = updated_profile["version"]
    assert v2 == v1 + 1

    # 7. Verify existing profile data is NOT unintentionally overwritten
    assert updated_profile["styleProfile"]["hairLengthCategory"] == "short"
    assert updated_profile["styleProfile"]["beardPresent"] is True
    assert updated_profile["styleProfile"]["beardLengthCategory"] == "short"
    assert updated_profile["preferences"]["preferredOccasions"] == ["smart_casual"]
    assert updated_profile["settings"]["hairPreferences"] == ["avoidVeryShortSides"]
    assert updated_profile["settings"]["groomingAdvisor"] == grooming_settings
    assert updated_profile["settings"]["beardAdvisor"] == beard_settings

    # 8. Verify expectedVersion concurrency behavior (stale version -> 409)
    stale_resp = client.patch(
        "/v1/users/me",
        headers=headers_a,
        json={
            "expectedVersion": v1,  # stale! current is v2
            "settings": {"groomingAdvisor": {**grooming_settings, "timeBudget": "balanced"}},
        },
    )
    assert stale_resp.status_code == 409, stale_resp.text
    assert stale_resp.json()["error"]["code"] == "CONFLICT"

    # 4. Persist grooming snapshot with budgetAdjustments, limitationNote, safetyDisclaimer
    grooming_snapshot = {
        "advisorKind": "grooming",
        "description": "Consolidated 3-minute daily routine for 4 focus areas.",
        "reasons": ["Sensitive skin: fragrance-free & alcohol-free formulas selected."],
        "groomingAdvisorSnapshot": {
            "focusAreas": ["Skin care", "Beard care", "Hair care", "Hygiene basics"],
            "dailySteps": [
                {
                    "id": "skin_daily_essentials",
                    "title": "Cleanse, Moisturize & Protect",
                    "frequency": "daily",
                    "category": "Skin care",
                    "instruction": "Wash gently and apply SPF moisturizer.",
                    "purpose": "Maintain barrier and UV protection.",
                    "timeEstimateMinutes": 1,
                    "orderIndex": 1,
                    "dependsOnStepId": None,
                    "visualReferenceId": "skin_routine",
                    "visualAssetPath": "assets/images/grooming/skin_routine.jpg",
                }
            ],
            "weeklySteps": [
                {
                    "id": "hair_weekly_condition",
                    "title": "Weekly Hair Conditioning",
                    "frequency": "weekly",
                    "category": "Hair care",
                    "instruction": "Condition once weekly.",
                    "purpose": "Keep hair manageable.",
                    "timeEstimateMinutes": 2,
                    "orderIndex": 1,
                    "dependsOnStepId": None,
                    "visualReferenceId": "hair_conditioning",
                    "visualAssetPath": "assets/images/grooming/hair_conditioning.jpg",
                }
            ],
            "monthlySteps": [],
            "safetyDisclaimer": "Cosmetic grooming guidance only — not medical advice.",
            "limitationNote": "Quick 2-3 min budget: some optional steps omitted.",
            "budgetAdjustments": [
                {
                    "kind": "consolidatedStep",
                    "stepId": "skin_daily_essentials",
                    "stepTitle": "Cleanse, Moisturize & Protect",
                    "reason": "Combined daily cleanse and SPF moisturizer to fit 3 minutes.",
                },
                {
                    "kind": "omittedForTimeBudget",
                    "stepId": "hair_daily_style",
                    "stepTitle": "Daily Hair Styling",
                    "reason": "Omitted from daily schedule under 4-focus Quick budget.",
                },
            ],
        },
    }

    idem_key = str(uuid.uuid4())
    save_resp = client.post(
        "/v1/looks/saved",
        headers={**headers_a, "Idempotency-Key": idem_key},
        json={
            "lookId": None,
            "sourceContext": "grooming",
            "title": "Skin, Beard, Hair & Hygiene Routine",
            "snapshot": grooming_snapshot,
        },
    )
    assert save_resp.status_code == 201, save_resp.text
    saved_look = save_resp.json()
    saved_id = saved_look["id"]

    # 9. Verify idempotency for repeated save requests
    repeat_resp = client.post(
        "/v1/looks/saved",
        headers={**headers_a, "Idempotency-Key": idem_key},
        json={
            "lookId": None,
            "sourceContext": "grooming",
            "title": "Skin, Beard, Hair & Hygiene Routine",
            "snapshot": grooming_snapshot,
        },
    )
    assert repeat_resp.status_code in (200, 201), repeat_resp.text
    assert repeat_resp.json()["id"] == saved_id

    Session = make_session()
    with Session() as session:
        count = session.execute(select(func.count()).select_from(SavedLooks)).scalar_one()
        assert count == 1

    # 5 & 6. Retrieve saved data and verify budgetAdjustments, limitationNote, safetyDisclaimer
    list_resp = client.get("/v1/looks/saved", headers=headers_a)
    assert list_resp.status_code == 200, list_resp.text
    items = list_resp.json()["items"]
    assert len(items) == 1
    detail_resp = client.get(f"/v1/looks/saved/{saved_id}", headers=headers_a)
    assert detail_resp.status_code == 200, detail_resp.text
    reloaded = detail_resp.json()["snapshot"]["groomingAdvisorSnapshot"]
    assert reloaded["safetyDisclaimer"] == "Cosmetic grooming guidance only — not medical advice."
    assert reloaded["limitationNote"] == "Quick 2-3 min budget: some optional steps omitted."
    assert len(reloaded["budgetAdjustments"]) == 2
    assert reloaded["budgetAdjustments"][0]["kind"] == "consolidatedStep"
    assert reloaded["budgetAdjustments"][1]["kind"] == "omittedForTimeBudget"

    # 10. Account isolation & guest/unauthenticated behavior
    assert client.get("/v1/users/me").status_code == 401
    assert client.get("/v1/looks/saved").status_code == 401
    assert (
        client.post(
            "/v1/looks/saved",
            headers={"Idempotency-Key": str(uuid.uuid4())},
            json={"lookId": None, "sourceContext": "grooming", "title": "Guest", "snapshot": {}},
        ).status_code
        == 401
    )

    email_b = f"as08_b_{uuid.uuid4().hex[:8]}@example.com"
    token_b, _ = _register_user(email_b, "TestPass!23456", "AS08 User B")
    headers_b = {"Authorization": f"Bearer {token_b}"}

    assert client.get("/v1/looks/saved", headers=headers_b).json()["items"] == []
    assert client.get(f"/v1/looks/saved/{saved_id}", headers=headers_b).status_code == 404
    assert client.delete(f"/v1/looks/saved/{saved_id}", headers=headers_b).status_code == 404
    b_me = client.get("/v1/users/me", headers=headers_b).json()
    assert "groomingAdvisor" not in b_me["settings"]
