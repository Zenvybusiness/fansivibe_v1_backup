"""Production object-storage helper for visual catalogue assets.

Reuses the existing ``ObjectStoragePort`` (Cloudflare R2 in staging/production,
``FakeStorageAdapter`` in dev/tests) without creating a duplicate storage client
or weakening user-media ownership isolation.

Deterministic object keys:
    visuals/{provider}/{provider_asset_id}/original.{extension}
    visuals/{provider}/{provider_asset_id}/thumbnail.{extension}
"""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
from pathlib import Path
import re
from typing import Optional

from app.domain.ports.storage import (
    ObjectStoragePort,
    StorageNotFoundError,
    StoragePayloadError,
)
from app.infrastructure.external.local_visual_asset_storage import (
    VisualAssetStorageError,
    _signature_content_type,
)

_SAFE_SEGMENT = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,127}\Z")
_SHA256 = re.compile(r"[a-fA-F0-9]{64}\Z")
_EXTENSIONS = {
    "image/jpeg": "jpg",
    "image/png": "png",
    "image/webp": "webp",
}
_VISUAL_KEY_RE = re.compile(
    r"^visuals/[A-Za-z0-9][A-Za-z0-9_-]{0,127}/[A-Za-z0-9][A-Za-z0-9_-]{0,127}/(original|thumbnail)\.(jpg|png|webp)\Z"
)
DEFAULT_MAX_VISUAL_BYTES = 15 * 1024 * 1024  # 15 MB bounded read guard


def build_visual_object_key(
    provider: str,
    provider_asset_id: str,
    *,
    content_type: str,
    variant: str = "original",
) -> str:
    """Build and validate a deterministic object key for a catalogue visual."""
    clean_provider = provider.strip().lower()
    clean_asset_id = provider_asset_id.strip()
    clean_ct = content_type.strip().lower()
    if not _SAFE_SEGMENT.fullmatch(clean_provider) or not _SAFE_SEGMENT.fullmatch(clean_asset_id):
        raise VisualAssetStorageError("provider and provider_asset_id must be safe path components")
    if variant not in ("original", "thumbnail"):
        raise VisualAssetStorageError(f"unsupported visual variant: {variant!r}")
    ext = _EXTENSIONS.get(clean_ct)
    if ext is None:
        raise VisualAssetStorageError(f"unsupported image content type: {clean_ct!r}")
    return f"visuals/{clean_provider}/{clean_asset_id}/{variant}.{ext}"


def validate_visual_object_key(key: str) -> None:
    """Validate that an object key strictly matches the catalogue visual namespace."""
    if not key or not _VISUAL_KEY_RE.fullmatch(key):
        raise StoragePayloadError(
            "Invalid visual catalogue object key format", key=key
        )


@dataclass(frozen=True)
class UploadedVisualAsset:
    """Verified metadata returned after uploading/confirming a visual asset."""

    provider: str
    provider_asset_id: str
    object_key: str
    thumbnail_key: Optional[str]
    content_type: str
    byte_size: int
    checksum_sha256: str
    asset_ref: str
    already_existed: bool


class ProductionVisualAssetStorage:
    """Stores, verifies, signs, and deletes catalogue visuals via ObjectStoragePort."""

    def __init__(
        self,
        storage: ObjectStoragePort,
        *,
        max_bytes: int = DEFAULT_MAX_VISUAL_BYTES,
    ) -> None:
        self._storage = storage
        self._max_bytes = max_bytes

    async def upload_bytes(
        self,
        *,
        provider: str,
        provider_asset_id: str,
        data: bytes,
        content_type: str,
        expected_checksum_sha256: Optional[str] = None,
        variant: str = "original",
    ) -> UploadedVisualAsset:
        """Validate, idempotently upload, and checksum-verify a visual asset."""
        if not data:
            raise VisualAssetStorageError("visual image payload must not be empty")
        if len(data) > self._max_bytes:
            raise VisualAssetStorageError(
                f"visual image exceeds maximum size of {self._max_bytes} bytes"
            )
        clean_ct = content_type.strip().lower()
        key = build_visual_object_key(
            provider, provider_asset_id, content_type=clean_ct, variant=variant
        )
        actual_checksum = hashlib.sha256(data).hexdigest()
        if expected_checksum_sha256 is not None:
            if not _SHA256.fullmatch(expected_checksum_sha256):
                raise VisualAssetStorageError("checksum must be a SHA-256 hex digest")
            if actual_checksum != expected_checksum_sha256.lower():
                raise VisualAssetStorageError("source image checksum mismatch")
        if _signature_content_type(data) != clean_ct:
            raise VisualAssetStorageError("image signature does not match content type")

        clean_provider = provider.strip().lower()
        clean_asset_id = provider_asset_id.strip()
        asset_ref = f"visual-asset://{clean_provider}/{clean_asset_id}"

        # Idempotent check: reuse existing object if bytes match, reject if conflicting.
        existing = await self._storage.get_object_metadata(key)
        if existing is not None:
            existing_bytes = await self._storage.read_object(key, max_bytes=self._max_bytes)
            existing_checksum = hashlib.sha256(existing_bytes).hexdigest()
            if existing_checksum != actual_checksum:
                raise VisualAssetStorageError(
                    "object key is already stored with different content"
                )
            return UploadedVisualAsset(
                provider=clean_provider,
                provider_asset_id=clean_asset_id,
                object_key=key,
                thumbnail_key=None,
                content_type=clean_ct,
                byte_size=len(existing_bytes),
                checksum_sha256=existing_checksum,
                asset_ref=asset_ref,
                already_existed=True,
            )

        await self._storage.put_object(
            key,
            data,
            content_type=clean_ct,
            custom_metadata={"sha256": actual_checksum, "provider": clean_provider},
        )
        # Verify stored object integrity by reading back bounded bytes.
        stored_bytes = await self._storage.read_object(key, max_bytes=self._max_bytes)
        stored_checksum = hashlib.sha256(stored_bytes).hexdigest()
        if stored_checksum != actual_checksum:
            raise VisualAssetStorageError("uploaded object checksum verification failed")

        return UploadedVisualAsset(
            provider=clean_provider,
            provider_asset_id=clean_asset_id,
            object_key=key,
            thumbnail_key=None,
            content_type=clean_ct,
            byte_size=len(stored_bytes),
            checksum_sha256=stored_checksum,
            asset_ref=asset_ref,
            already_existed=False,
        )

    async def upload_file(
        self,
        *,
        provider: str,
        provider_asset_id: str,
        source_path: Path,
        content_type: str,
        expected_checksum_sha256: Optional[str] = None,
        variant: str = "original",
    ) -> UploadedVisualAsset:
        """Read a local source file and delegate to upload_bytes."""
        path = Path(source_path)
        if not path.is_file():
            raise VisualAssetStorageError("source image file does not exist")
        data = path.read_bytes()
        return await self.upload_bytes(
            provider=provider,
            provider_asset_id=provider_asset_id,
            data=data,
            content_type=content_type,
            expected_checksum_sha256=expected_checksum_sha256,
            variant=variant,
        )

    async def get_signed_url(
        self,
        object_key: str,
        *,
        expires_in_s: int = 900,
    ) -> str:
        """Return a short-lived signed GET URL for an existing visual object."""
        validate_visual_object_key(object_key)
        if not await self._storage.object_exists(object_key):
            raise StorageNotFoundError(
                f"Visual object not found: {object_key}", key=object_key
            )
        return await self._storage.generate_presigned_get_url(
            key=object_key, expires_in_s=expires_in_s
        )

    async def delete_object(self, object_key: str) -> bool:
        """Delete a catalogue visual object for takedown."""
        validate_visual_object_key(object_key)
        return await self._storage.delete_object(object_key)
