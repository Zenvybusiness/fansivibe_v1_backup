"""Isolated local-disk ObjectStoragePort adapter for catalogue media testing/dev.

Implements the existing `ObjectStoragePort` contract solely for local/isolated
`ProductionVisualAssetStorage` verification when live Cloudflare R2 is not
authorized. Stores objects under `backend/.tmp/catalogue_media/` (strictly
separated from live R2 and private customer photos).
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from datetime import datetime, timezone
import hashlib
import mimetypes
from pathlib import Path
from typing import Optional

from app.domain.ports.storage import (
    ObjectStoragePort,
    StorageNotFoundError,
    StorageObjectMetadata,
    StoragePayloadError,
)


class LocalCatalogueObjectStorage(ObjectStoragePort):
    """Minimal filesystem-backed ObjectStoragePort for isolated catalogue media."""

    def __init__(self, root: Optional[Path] = None) -> None:
        backend_root = Path(__file__).resolve().parents[3]
        if root is not None:
            raw = str(root).strip()
            if not raw or "\x00" in raw:
                raise StoragePayloadError("Invalid local catalogue media root", key=raw)
            candidate = Path(raw).expanduser()
            if not candidate.is_absolute():
                raise StoragePayloadError(
                    "Local catalogue media root must be an absolute path", key=raw
                )
            resolved = candidate.resolve()
            if resolved == Path(resolved.anchor):
                raise StoragePayloadError(
                    "Local catalogue media root cannot be filesystem root", key=raw
                )
            if resolved.exists() and not resolved.is_dir():
                raise StoragePayloadError(
                    "Local catalogue media root is not a directory", key=raw
                )
            self._root = resolved
        else:
            self._root = (backend_root / ".tmp" / "catalogue_media").resolve()
        self._root.mkdir(parents=True, exist_ok=True)

    def _resolve(self, key: str) -> Path:
        if not key or key.startswith("/") or ".." in key.split("/"):
            raise StoragePayloadError("Invalid object key", key=key)
        # Strictly confine to the public catalogue visuals/ namespace.
        if not key.startswith("visuals/"):
            raise StoragePayloadError(
                "Local catalogue storage only allows visuals/ namespace", key=key
            )
        target = (self._root / key).resolve()
        try:
            target.relative_to(self._root)
        except ValueError as exc:
            raise StoragePayloadError("Path traversal rejected", key=key) from exc
        return target

    async def put_object(
        self,
        key: str,
        body: bytes,
        *,
        content_type: str = "application/octet-stream",
        custom_metadata: Optional[dict[str, str]] = None,
    ) -> StorageObjectMetadata:
        path = self._resolve(key)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(body)
        etag = hashlib.sha256(body).hexdigest()
        return StorageObjectMetadata(
            key=key,
            size_bytes=len(body),
            content_type=content_type,
            etag=etag,
            last_modified=datetime.now(timezone.utc),
            custom_metadata=dict(custom_metadata or {}),
        )

    async def get_object_metadata(self, key: str) -> Optional[StorageObjectMetadata]:
        path = self._resolve(key)
        if not path.is_file():
            return None
        data = path.read_bytes()
        ct = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
        return StorageObjectMetadata(
            key=key,
            size_bytes=len(data),
            content_type=ct,
            etag=hashlib.sha256(data).hexdigest(),
            last_modified=datetime.fromtimestamp(path.stat().st_mtime, tz=timezone.utc),
        )

    async def object_exists(self, key: str) -> bool:
        return self._resolve(key).is_file()

    async def read_object(self, key: str, *, max_bytes: Optional[int] = None) -> bytes:
        path = self._resolve(key)
        if not path.is_file():
            raise StorageNotFoundError(f"Object not found: {key}", key=key)
        data = path.read_bytes()
        if max_bytes is not None and len(data) > max_bytes:
            raise StoragePayloadError("Object exceeds max_bytes limit", key=key)
        return data

    async def stream_object(self, key: str, *, chunk_size: int = 65536) -> AsyncIterator[bytes]:
        data = await self.read_object(key)
        for i in range(0, len(data), chunk_size):
            yield data[i : i + chunk_size]

    async def delete_object(self, key: str) -> bool:
        path = self._resolve(key)
        if not path.is_file():
            return False
        path.unlink()
        return True

    async def generate_presigned_put_url(
        self,
        key: str,
        *,
        content_type: str,
        expires_in_s: int = 900,
    ) -> str:
        self._resolve(key)
        return f"local-catalogue-put://{key}"

    async def generate_presigned_get_url(
        self,
        key: str,
        *,
        expires_in_s: int = 900,
    ) -> str:
        self._resolve(key)
        return f"local-catalogue-get://{key}"
