"""Opt-in integration test against a disposable scan_test PostgreSQL database."""
import os
from uuid import UUID, uuid4

import pytest
from fastapi import Header
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.engine import make_url

URL = os.environ.get("FANSIVIBE_SCAN_TEST_DATABASE_URL")


@pytest.mark.skipif(not URL, reason="disposable scan_test PostgreSQL not configured")
def test_scan_journey_owned_context_save_and_replay(monkeypatch):
    url = make_url(URL)
    assert url.drivername == "postgresql+psycopg"
    assert url.host == "127.0.0.1" and url.database == "scan_test" and url.username == "scan_test"
    from app.infrastructure.db.session import SessionLocal, engine
    assert engine.url == url
    from app.main import app
    from app.api.deps import get_current_user_id, get_storage_adapter
    from app.infrastructure.db.models import Users
    from app.infrastructure.db import scan_jobs
    from app.ai.appearance_adapter import DevelopmentAppearanceAnalysisAdapter
    from app.domain.value_objects import GarmentProfile
    from tests.test_analysis_use_case import _DEFAULT_VALID_JPEG

    class Garments:
        adapter_id = "test-garments"
        def analyze(self, **kwargs):
            return GarmentProfile(category="tops", color="black", fit="relaxed",
                description="A black top", needs_review=False, candidates=(
                    {"category": "tops", "color": "black", "needs_review": False},
                    {"category": "bottoms", "color": "white", "needs_review": False},
                ))

    class Storage:
        def __init__(self): self.objects = {}
        async def put_object(self, key, data, **kwargs): self.objects[key] = data
        async def delete_object(self, key): self.objects.pop(key, None)
        async def read_object(self, key, **kwargs): return self.objects[key]
        async def generate_presigned_get_url(self, *, key): return "https://example.invalid/private"

    storage = Storage()
    monkeypatch.setattr(scan_jobs, "OllamaVisionAppearanceAdapter", DevelopmentAppearanceAnalysisAdapter)
    monkeypatch.setattr(scan_jobs, "OllamaVisionGarmentAdapter", Garments)
    owner, other = uuid4(), uuid4()
    with SessionLocal() as db:
        assert db.execute(text("select current_database(), current_user")).one() == ("scan_test", "scan_test")
        db.add_all([Users(id=u, auth_provider="test", auth_subject=str(u), display_name="Test") for u in (owner, other)])
        db.commit()

    def identity(x_test_user: str = Header()):
        return UUID(x_test_user)

    app.dependency_overrides[get_current_user_id] = identity
    app.dependency_overrides[get_storage_adapter] = lambda: storage
    try:
        client = TestClient(app)
        headers = {"X-Test-User": str(owner), "Idempotency-Key": str(uuid4())}
        foreign = {"X-Test-User": str(other)}
        files = {"image": ("scan.jpg", _DEFAULT_VALID_JPEG, "image/jpeg")}
        submitted = client.post("/v1/analysis/outfit", headers=headers, files=files)
        assert submitted.status_code == 202, submitted.text
        run = submitted.json()["run_id"]
        path = f"/v1/analysis/runs/{run}"
        result = client.get(path, headers=headers)
        assert result.status_code == 200 and result.json()["status"] == "completed", result.text
        assert result.json()["result"]["outfitSummary"]["status"] == "rule_based"
        assert client.get(path, headers=foreign).status_code == 404
        assert client.get(path + "/scan-image", headers=headers).content == _DEFAULT_VALID_JPEG
        assert client.get(path + "/scan-image", headers=foreign).status_code == 404
        assert client.delete(path + "/scan", headers=foreign).status_code == 404
        assert client.post("/v1/analysis/outfit", headers=headers, files=files).json()["run_id"] == run
        context = path + "/scan-stylist"
        assert client.get(context, headers=foreign).status_code == 404
        initial = client.get(context, headers=headers).json()
        assert initial["nextQuestion"] == "comfort"
        saved = client.put(context, headers=headers, json={"version": 0, "answers": {"comfort": "Too tight", "occasion": "Work", "style": "Skipped"}})
        assert saved.status_code == 200, saved.text
        assert saved.json()["nextQuestion"] is None and len(saved.json()["suggestions"]) == 2
        assert client.put(context, headers=headers, json={"version": 0, "answers": {}}).status_code == 409
        assert client.put(context, headers=headers, json={"version": 1, "answers": {"style": "invented"}}).status_code == 422
        look = client.post("/v1/looks/saved/scan", headers=headers, data={"run_id": run}, files=files)
        assert look.status_code == 201, look.text
        look_id = look.json()["id"]
        replay = client.post("/v1/looks/saved/scan", headers=headers, data={"run_id": run}, files=files)
        assert replay.json()["id"] == look_id
        retrieved = client.get(f"/v1/looks/saved/{look_id}?include_items=false", headers=headers)
        assert retrieved.json()["snapshot"]["stylistAnswers"]["comfort"] == "Too tight"
        assert client.get(f"/v1/looks/saved/{look_id}", headers=foreign).status_code == 404
        assert client.delete(path + "/scan", headers=headers).status_code == 204
        assert client.get(path, headers=headers).status_code == 404
        assert client.get(f"/v1/looks/saved/{look_id}?include_items=false", headers=headers).status_code == 200
        from app.infrastructure.db.repositories import AuthRepositorySQL
        with SessionLocal() as db:
            keys, _ = AuthRepositorySQL(db).collect_user_media_keys(user_id=owner)
            assert any("/saved-scans/" in key for key in keys)
        from app.application.media import build_media_ref
        from app.infrastructure.db.repositories import AnalysisRunRepositorySQL
        media = build_media_ref(user_id=owner, content_type="image/jpeg", content=_DEFAULT_VALID_JPEG)
        media["storedPrivate"] = True
        storage.objects[media["key"]] = _DEFAULT_VALID_JPEG
        with SessionLocal() as db:
            pending = AnalysisRunRepositorySQL(db).create(user_id=owner, run_type="outfit",
                engine_version="vision-v1", input_media=media)
        pending_context = f"/v1/analysis/runs/{pending}/scan-stylist"
        assert client.get(pending_context, headers=headers).json()["nextQuestion"] == "comfort"
        early = client.put(pending_context, headers=headers,
            json={"version": 0, "answers": {"comfort": "Just right"}})
        assert early.status_code == 200, early.text
        assert early.json()["answers"] == {"comfort": "Just right"}
        scan_jobs.recover_pending_scans(storage)
        with SessionLocal() as db:
            assert AnalysisRunRepositorySQL(db).get_for_user(user_id=owner, run_id=pending).status == "completed"
        assert client.get(pending_context, headers=headers).json()["answers"] == {"comfort": "Just right"}
    finally:
        app.dependency_overrides.clear()
        with SessionLocal() as db:
            for u in (owner, other):
                db.delete(db.get(Users, u))
            db.commit()
