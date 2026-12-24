"""Focused CT01 media status contract tests.

Verifies the approved distinction:
- Database persistence status: ``published``
- API wire-facing readiness status: ``ready``
- Explicit failure and metadata-integrity errors (409/422) without DB mutation.
"""

from __future__ import annotations

from datetime import datetime, timezone
from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.api.errors import ApiError
from app.api.schemas.media import PublishedMediaRefResponse
from app.application.media import validate_media_association


def _fake_db(auth_row):
    class _ScalarResult:
        def scalar_one_or_none(self):
            return auth_row

    class _Session:
        def get_bind(self):
            return None

        def execute(self, stmt):
            return _ScalarResult()

    return _Session()


def _published_auth(user_id, upload_id, **overrides):
    defaults = {
        "upload_id": upload_id,
        "user_id": user_id,
        "status": "published",
        "canonical_key": f"users/{user_id}/wardrobe/{upload_id}/item.webp",
        "canonical_sha256": "a" * 64,
        "canonical_width": 800,
        "canonical_height": 1000,
        "canonical_size_bytes": 123456,
        "completed_at": datetime(2026, 12, 24, 12, 0, 0, tzinfo=timezone.utc),
        "failure_reason": None,
    }
    defaults.update(overrides)
    return SimpleNamespace(**defaults)


def test_ct01_published_db_row_emits_ready_wire_contract():
    user_id = uuid4()
    upload_id = uuid4()
    row = _published_auth(user_id, upload_id)

    payload = validate_media_association(
        db=_fake_db(row),
        user_id=user_id,
        image_ref={"uploadId": str(upload_id)},
    )
    assert payload["status"] == "ready"
    parsed = PublishedMediaRefResponse(**payload)
    assert parsed.status == "ready"
    assert parsed.uploadId == upload_id
    assert parsed.objectKey == row.canonical_key
    assert parsed.mediaType == "image/webp"
    assert (parsed.width, parsed.height) == (800, 1000)
    assert parsed.sizeBytes == 123456
    assert parsed.contentHash == "a" * 64


@pytest.mark.parametrize("pending_status", ["authorized", "processing"])
def test_ct01_pending_upload_returns_409_unpublished(pending_status: str):
    user_id = uuid4()
    upload_id = uuid4()
    row = _published_auth(user_id, upload_id, status=pending_status)

    with pytest.raises(ApiError) as exc_info:
        validate_media_association(
            db=_fake_db(row), user_id=user_id, image_ref={"uploadId": str(upload_id)}
        )
    assert exc_info.value.status_code == 409
    assert exc_info.value.code == "UNPUBLISHED_MEDIA"
    assert exc_info.value.details["status"] == pending_status


def test_ct01_failed_upload_surfaces_failure_reason():
    user_id = uuid4()
    upload_id = uuid4()
    row = _published_auth(user_id, upload_id, status="failed", failure_reason="corrupt_image")

    with pytest.raises(ApiError) as exc_info:
        validate_media_association(
            db=_fake_db(row), user_id=user_id, image_ref={"uploadId": str(upload_id)}
        )
    assert exc_info.value.status_code == 422
    assert exc_info.value.code == "FAILED_MEDIA"
    assert exc_info.value.details["failureReason"] == "corrupt_image"


@pytest.mark.parametrize("bad_width,bad_height", [(None, 100), (0, 100), (100, -1)])
def test_ct01_invalid_dimensions_rejected(bad_width, bad_height):
    user_id = uuid4()
    upload_id = uuid4()
    row = _published_auth(
        user_id, upload_id, canonical_width=bad_width, canonical_height=bad_height
    )

    with pytest.raises(ApiError) as exc_info:
        validate_media_association(
            db=_fake_db(row), user_id=user_id, image_ref={"uploadId": str(upload_id)}
        )
    assert exc_info.value.status_code == 422
    assert exc_info.value.code == "CORRUPT_MEDIA_METADATA"


def test_ct01_legacy_record_with_null_completed_at_parses_ready():
    user_id = uuid4()
    upload_id = uuid4()
    row = _published_auth(user_id, upload_id, completed_at=None)

    payload = validate_media_association(
        db=_fake_db(row),
        user_id=user_id,
        image_ref={"uploadId": str(upload_id)},
    )
    assert payload["uploadedAt"] is None
    assert payload["status"] == "ready"
    parsed = PublishedMediaRefResponse(**payload)
    assert parsed.uploadedAt is None
    assert parsed.status == "ready"
