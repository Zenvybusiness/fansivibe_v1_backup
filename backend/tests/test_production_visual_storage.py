"""Tests for ProductionVisualAssetStorage over FakeStorageAdapter."""

from __future__ import annotations

import asyncio
import hashlib

import pytest

from app.domain.ports.storage import StorageNotFoundError, StoragePayloadError
from app.infrastructure.external.local_visual_asset_storage import (
    VisualAssetStorageError,
)
from app.infrastructure.external.production_visual_asset_storage import (
    ProductionVisualAssetStorage,
    build_visual_object_key,
    validate_visual_object_key,
)
from tests.fakes.fake_storage import FakeStorageAdapter

JPEG = b"\xff\xd8\xff\xe0\x00\x10JFIF-test-jpeg-bytes"
PNG = b"\x89PNG\r\n\x1a\ntest-png-bytes"


def _run(coro):
    return asyncio.run(coro)


def test_build_and_validate_deterministic_object_keys():
    orig = build_visual_object_key(
        "pixabay", "5227800", content_type="image/jpeg", variant="original"
    )
    thumb = build_visual_object_key(
        "pixabay", "5227800", content_type="image/webp", variant="thumbnail"
    )
    assert orig == "visuals/pixabay/5227800/original.jpg"
    assert thumb == "visuals/pixabay/5227800/thumbnail.webp"
    validate_visual_object_key(orig)
    validate_visual_object_key(thumb)

    with pytest.raises(StoragePayloadError):
        validate_visual_object_key("users/123/wardrobe/a.jpg")
    with pytest.raises(StoragePayloadError):
        validate_visual_object_key("visuals/pixabay/../original.jpg")


def test_upload_verifies_checksum_and_is_idempotent():
    fake = FakeStorageAdapter()
    storage = ProductionVisualAssetStorage(fake)
    checksum = hashlib.sha256(JPEG).hexdigest()

    first = _run(
        storage.upload_bytes(
            provider="pixabay",
            provider_asset_id="8254067",
            data=JPEG,
            content_type="image/jpeg",
            expected_checksum_sha256=checksum,
        )
    )
    assert first.object_key == "visuals/pixabay/8254067/original.jpg"
    assert first.checksum_sha256 == checksum
    assert first.byte_size == len(JPEG)
    assert first.already_existed is False

    second = _run(
        storage.upload_bytes(
            provider="pixabay",
            provider_asset_id="8254067",
            data=JPEG,
            content_type="image/jpeg",
            expected_checksum_sha256=checksum,
        )
    )
    assert second.already_existed is True
    assert second.checksum_sha256 == checksum


def test_upload_rejects_conflicting_bytes_and_invalid_signature():
    fake = FakeStorageAdapter()
    storage = ProductionVisualAssetStorage(fake)

    _run(
        storage.upload_bytes(
            provider="pixabay",
            provider_asset_id="188782",
            data=JPEG,
            content_type="image/jpeg",
        )
    )
    with pytest.raises(VisualAssetStorageError, match="different content"):
        _run(
            storage.upload_bytes(
                provider="pixabay",
                provider_asset_id="188782",
                data=JPEG + b"-extra",
                content_type="image/jpeg",
            )
        )

    with pytest.raises(VisualAssetStorageError, match="signature"):
        _run(
            storage.upload_bytes(
                provider="pixabay",
                provider_asset_id="10195877",
                data=b"not-a-real-png",
                content_type="image/png",
            )
        )


def test_upload_rejects_checksum_mismatch_and_missing_object_signed_url():
    fake = FakeStorageAdapter()
    storage = ProductionVisualAssetStorage(fake)

    with pytest.raises(VisualAssetStorageError, match="checksum mismatch"):
        _run(
            storage.upload_bytes(
                provider="pixabay",
                provider_asset_id="8026822",
                data=JPEG,
                content_type="image/jpeg",
                expected_checksum_sha256="0" * 64,
            )
        )

    with pytest.raises(StorageNotFoundError):
        _run(storage.get_signed_url("visuals/pixabay/999999/original.jpg"))


def test_signed_url_and_delete_takedown():
    fake = FakeStorageAdapter()
    storage = ProductionVisualAssetStorage(fake)
    uploaded = _run(
        storage.upload_bytes(
            provider="pixabay",
            provider_asset_id="2450186",
            data=PNG,
            content_type="image/png",
        )
    )
    url = _run(storage.get_signed_url(uploaded.object_key))
    assert "visuals/pixabay/2450186/original.png" in url
    assert "action=get" in url

    deleted = _run(storage.delete_object(uploaded.object_key))
    assert deleted is True
    with pytest.raises(StorageNotFoundError):
        _run(storage.get_signed_url(uploaded.object_key))
