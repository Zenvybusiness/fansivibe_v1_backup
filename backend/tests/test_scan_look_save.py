import asyncio
import hashlib
from io import BytesIO
from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.api.errors import ApiError
from app.api.routers import looks


class Upload:
    def __init__(self, data):
        self.data = data

    async def read(self, limit):
        return self.data[:limit]


def test_scan_save_rejects_foreign_run(monkeypatch):
    class Runs:
        def __init__(self, db): pass
        def get_for_user(self, **kwargs): return None
    monkeypatch.setattr(looks, "AnalysisRunRepositorySQL", Runs)
    with pytest.raises(ApiError) as error:
        asyncio.run(looks.save_scanned_look(uuid4(), Upload(b"image"), uuid4(), object(), object()))
    assert error.value.status_code == 404


def test_scan_save_rejects_different_image_before_storage(monkeypatch):
    class Runs:
        def __init__(self, db): pass
        def get_for_user(self, **kwargs):
            return SimpleNamespace(run_type="outfit", status="completed", engine_version="test", result={"garment": {}},
                input_media={"mediaType": "image/jpeg", "contentHash": hashlib.sha256(b"original").hexdigest()})
    monkeypatch.setattr(looks, "AnalysisRunRepositorySQL", Runs)
    with pytest.raises(ApiError) as error:
        asyncio.run(looks.save_scanned_look(uuid4(), Upload(b"other"), uuid4(), object(), object()))
    assert error.value.status_code == 422


def test_scan_save_replays_without_storing_twice(monkeypatch):
    user_id, run_id = uuid4(), uuid4()
    content = b"original"
    run = SimpleNamespace(id=run_id, run_type="outfit", status="completed",
        engine_version="outfit-v1", result={"garment": {}},
        input_media={"mediaType": "image/jpeg", "contentHash": hashlib.sha256(content).hexdigest()},
        created_at=SimpleNamespace(isoformat=lambda: "2026-12-22T00:00:00"))
    records = {}
    writes = []

    class Runs:
        def __init__(self, db): pass
        def get_for_user(self, **kwargs):
            return run if kwargs == {"user_id": user_id, "run_id": run_id} else None

    class Saved:
        def __init__(self, db): pass
        def lock_idempotency(self, **kwargs): pass
        def get_by_idempotency(self, **kwargs): return records.get(kwargs["idempotency_key"])

    class Storage:
        async def put_object(self, key, data, **kwargs): writes.append((key, data))

    class Save:
        def __init__(self, **kwargs): pass
        def __call__(self, **kwargs):
            record = SimpleNamespace(snapshot=kwargs["snapshot"])
            records[kwargs["idempotency_key"]] = record
            return record, True

    monkeypatch.setattr(looks, "AnalysisRunRepositorySQL", Runs)
    monkeypatch.setattr(looks, "SavedLookRepositorySQL", Saved)
    monkeypatch.setattr(looks, "SaveRecommendation", Save)
    monkeypatch.setattr(looks, "_record_to_schema", lambda record: record)
    storage = Storage()
    db = SimpleNamespace(get=lambda *args: None)
    first = asyncio.run(looks.save_scanned_look(run_id, Upload(content), user_id, db, storage))
    replay = asyncio.run(looks.save_scanned_look(run_id, Upload(content), user_id, db, storage))
    assert first is replay
    assert len(writes) == 1 and writes[0][1] == content
    assert first.snapshot["analysis"]["garment"] == {}
    assert first.snapshot["scanImageKey"].startswith(f"users/{user_id}/")
