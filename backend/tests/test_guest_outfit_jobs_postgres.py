"""Disposable PostgreSQL contract for expiring guest-owned scan jobs."""
import os
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.engine import make_url

URL = os.environ.get("FANSIVIBE_SCAN_TEST_DATABASE_URL")


@pytest.mark.skipif(not URL, reason="disposable scan_test PostgreSQL not configured")
def test_guest_job_pending_answers_ownership_replay_and_expiry(monkeypatch):
    url = make_url(URL)
    assert url.drivername == "postgresql+psycopg"
    assert url.host == "127.0.0.1" and url.database == "scan_test" and url.username == "scan_test"
    from app.infrastructure.db.session import SessionLocal, engine
    assert engine.url == url
    from app.main import app
    from app.api.routers import guest_outfit_jobs
    from tests.test_analysis_use_case import _DEFAULT_VALID_JPEG

    scheduled = []
    monkeypatch.setattr(guest_outfit_jobs, "process_guest_outfit", lambda run_id: scheduled.append(run_id))
    client = TestClient(app)
    token = "guest-owned-test-token-000000000000000000000000"
    headers = {"X-Guest-Scan-Token": token, "Idempotency-Key": "same-upload"}
    image = {"image": ("scan.jpg", _DEFAULT_VALID_JPEG, "image/jpeg")}
    response = client.post("/v1/analysis/outfit/guest-jobs", headers=headers, files=image)
    assert response.status_code == 202, response.text
    run_id = response.json()["run_id"]
    assert scheduled == [UUID(run_id)]
    repeat = client.post("/v1/analysis/outfit/guest-jobs", headers=headers, files=image)
    assert repeat.status_code == 202 and repeat.json()["run_id"] == run_id
    path = f"/v1/analysis/outfit/guest-jobs/{run_id}"
    assert client.get(path, headers=headers).json()["status"] == "pending"
    assert client.get(path, headers={"X-Guest-Scan-Token": "another-guest-token-0000000000000000000000"}).status_code == 404
    context = path + "/stylist"
    saved = client.put(context, headers=headers, json={"answers": {"comfort": "Just right"}, "version": 0})
    assert saved.status_code == 200, saved.text
    assert client.get(context, headers=headers).json()["answers"] == {"comfort": "Just right"}
    assert client.put(context, headers=headers, json={"answers": {}, "version": 0}).status_code == 409
    assert client.get(context, headers={"X-Guest-Scan-Token": "another-guest-token-0000000000000000000000"}).status_code == 404
    with SessionLocal() as db:
        db.execute(text("UPDATE guest_outfit_jobs SET status='completed', result=CAST(:result AS jsonb), image_bytes=NULL WHERE id=:id"), {"id": UUID(run_id), "result": '{"garment":{"description":"Blue shirt"}}'})
        db.commit()
    assert client.get(path, headers=headers).json()["result"]["garment"]["description"] == "Blue shirt"
    assert client.get(context, headers=headers).json()["answers"] == {"comfort": "Just right"}
    with SessionLocal() as db:
        db.execute(text("UPDATE guest_outfit_jobs SET expires_at=now() - interval '1 second' WHERE id=:id"), {"id": UUID(run_id)})
        db.commit()
    assert client.get(path, headers=headers).status_code == 404


@pytest.mark.skipif(not URL, reason="disposable scan_test PostgreSQL not configured")
def test_guest_background_processor_persists_real_analysis(monkeypatch):
    url = make_url(URL)
    assert url.drivername == "postgresql+psycopg"
    assert url.host == "127.0.0.1" and url.database == "scan_test" and url.username == "scan_test"
    from app.main import app
    from app.ai import vision_appearance_adapter, vision_garment_adapter
    from app.ai.appearance_adapter import DevelopmentAppearanceAnalysisAdapter
    from app.domain.value_objects import GarmentProfile
    from tests.test_analysis_use_case import _DEFAULT_VALID_JPEG

    class Garments:
        adapter_id = "test-garments"

        def analyze(self, **kwargs):
            return GarmentProfile(
                category="tops", color="black", fit="relaxed",
                description="A black top", needs_review=False,
                candidates=(
                    {"category": "tops", "color": "black", "needs_review": False},
                    {"category": "bottoms", "color": "white", "needs_review": False},
                ),
            )

    monkeypatch.setattr(vision_appearance_adapter, "OllamaVisionAppearanceAdapter", DevelopmentAppearanceAnalysisAdapter)
    monkeypatch.setattr(vision_garment_adapter, "OllamaVisionGarmentAdapter", Garments)
    client = TestClient(app)
    token = "guest-processor-test-token-00000000000000000000"
    headers = {"X-Guest-Scan-Token": token, "Idempotency-Key": "processor-test"}
    response = client.post(
        "/v1/analysis/outfit/guest-jobs", headers=headers,
        files={"image": ("scan.jpg", _DEFAULT_VALID_JPEG, "image/jpeg")},
    )
    assert response.status_code == 202, response.text
    path = f"/v1/analysis/outfit/guest-jobs/{response.json()['run_id']}"
    result = client.get(path, headers=headers)
    assert result.status_code == 200, result.text
    assert result.json()["status"] == "completed", result.text
    assert result.json()["result"]["garment"]["description"] == "A black top"
