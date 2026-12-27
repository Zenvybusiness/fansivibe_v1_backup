from __future__ import annotations

import hashlib
import logging
from pathlib import Path

import pytest

from app.domain.ports.visual_asset_storage import VisualAssetStorage
from app.infrastructure.external.local_visual_asset_storage import (
    LocalVisualAssetStorage,
    VisualAssetStorageError,
)


PNG = b"\x89PNG\r\n\x1a\nvalidation-test-image"


def _source(tmp_path: Path, data: bytes = PNG) -> tuple[Path, str]:
    path = tmp_path / "source.png"
    path.write_bytes(data)
    return path, hashlib.sha256(data).hexdigest()


def _store(storage: LocalVisualAssetStorage, path: Path, checksum: str):
    return storage.store_file(
        provider="pixabay",
        asset_id="8254067",
        source_path=path,
        content_type="image/png",
        checksum_sha256=checksum,
    )


def test_local_storage_accepts_valid_image_and_returns_metadata(tmp_path):
    source, checksum = _source(tmp_path)
    storage = LocalVisualAssetStorage(tmp_path / "staging")

    stored = _store(storage, source, checksum)

    assert stored.asset_ref == "visual-asset://pixabay/8254067"
    assert stored.content_type == "image/png"
    assert stored.checksum_sha256 == checksum
    assert (tmp_path / "staging" / "pixabay" / "8254067.png").read_bytes() == PNG
    assert isinstance(storage, VisualAssetStorage)


def test_duplicate_asset_is_idempotent_when_bytes_match(tmp_path):
    source, checksum = _source(tmp_path)
    storage = LocalVisualAssetStorage(tmp_path / "staging")

    first = _store(storage, source, checksum)
    second = _store(storage, source, checksum)

    assert first == second
    assert len(list((tmp_path / "staging" / "pixabay").iterdir())) == 1


def test_duplicate_asset_id_rejects_different_content(tmp_path):
    source, checksum = _source(tmp_path)
    storage = LocalVisualAssetStorage(tmp_path / "staging")
    _store(storage, source, checksum)
    other_dir = tmp_path / "other"
    other_dir.mkdir()
    other, other_checksum = _source(other_dir, b"\x89PNG\r\n\x1a\nother")

    with pytest.raises(VisualAssetStorageError, match="already stored"):
        _store(storage, other, other_checksum)


def test_checksum_mismatch_is_rejected_before_storage(tmp_path):
    source, _ = _source(tmp_path)
    storage = LocalVisualAssetStorage(tmp_path / "staging")

    with pytest.raises(VisualAssetStorageError, match="checksum"):
        _store(storage, source, "0" * 64)
    assert not (tmp_path / "staging" / "pixabay" / "8254067.png").exists()


def test_invalid_image_signature_is_rejected(tmp_path):
    source, checksum = _source(tmp_path, b"not an image")
    storage = LocalVisualAssetStorage(tmp_path / "staging")

    with pytest.raises(VisualAssetStorageError, match="signature"):
        _store(storage, source, checksum)
    assert not (tmp_path / "staging" / "pixabay" / "8254067.png").exists()


def test_missing_file_is_rejected(tmp_path):
    storage = LocalVisualAssetStorage(tmp_path / "staging")

    with pytest.raises(VisualAssetStorageError, match="does not exist"):
        _store(storage, tmp_path / "missing.png", "0" * 64)


def test_storage_operations_do_not_log_secrets(tmp_path, caplog):
    source, checksum = _source(tmp_path)
    storage = LocalVisualAssetStorage(tmp_path / "staging")
    caplog.set_level(logging.DEBUG)

    _store(storage, source, checksum)

    assert caplog.records == []
