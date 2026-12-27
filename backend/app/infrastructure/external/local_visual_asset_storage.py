"""Validation-only local filesystem storage for provider visual assets."""

from __future__ import annotations

import hashlib
import re
from pathlib import Path

from app.domain.ports.visual_asset_storage import StoredVisualAsset


class VisualAssetStorageError(ValueError):
    """A local visual asset failed identity, checksum, or image validation."""


_EXTENSIONS = {
    "image/jpeg": "jpg",
    "image/png": "png",
    "image/webp": "webp",
    "image/gif": "gif",
}
_SAFE_COMPONENT = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,127}\Z")
_SHA256 = re.compile(r"[a-fA-F0-9]{64}\Z")


def _signature_content_type(data: bytes) -> str | None:
    if data.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if data.startswith(b"RIFF") and data[8:12] == b"WEBP":
        return "image/webp"
    if data.startswith((b"GIF87a", b"GIF89a")):
        return "image/gif"
    return None


class LocalVisualAssetStorage:
    """Store verified files below the ignored backend validation staging area."""

    def __init__(self, root: Path | None = None) -> None:
        backend_root = Path(__file__).resolve().parents[3]
        self._root = (
            Path(root)
            if root is not None
            else backend_root / ".tmp" / "pixabay_staging" / "visual_assets"
        )

    def store_file(
        self,
        *,
        provider: str,
        asset_id: str,
        source_path: Path,
        content_type: str,
        checksum_sha256: str,
    ) -> StoredVisualAsset:
        if not _SAFE_COMPONENT.fullmatch(provider) or not _SAFE_COMPONENT.fullmatch(
            asset_id
        ):
            raise VisualAssetStorageError("provider and asset ID must be safe path components")
        content_type = content_type.lower()
        if content_type not in _EXTENSIONS:
            raise VisualAssetStorageError("unsupported image content type")
        if not _SHA256.fullmatch(checksum_sha256):
            raise VisualAssetStorageError("checksum must be a SHA-256 hex digest")

        source = Path(source_path)
        if not source.is_file():
            raise VisualAssetStorageError("source image file does not exist")
        data = source.read_bytes()
        actual_checksum = hashlib.sha256(data).hexdigest()
        if actual_checksum != checksum_sha256.lower():
            raise VisualAssetStorageError("source image checksum mismatch")
        if _signature_content_type(data) != content_type:
            raise VisualAssetStorageError("image signature does not match content type")

        provider_dir = self._root / provider
        provider_dir.mkdir(parents=True, exist_ok=True)
        existing = list(provider_dir.glob(f"{asset_id}.*"))
        if existing:
            if len(existing) == 1 and existing[0].suffix == f".{_EXTENSIONS[content_type]}":
                stored_data = existing[0].read_bytes()
                if hashlib.sha256(stored_data).hexdigest() == actual_checksum:
                    return self._result(
                        provider, asset_id, content_type, actual_checksum, len(data)
                    )
            raise VisualAssetStorageError("provider asset ID is already stored with different content")

        destination = provider_dir / f"{asset_id}.{_EXTENSIONS[content_type]}"
        try:
            with destination.open("xb") as output:
                output.write(data)
        except FileExistsError:
            stored_data = destination.read_bytes()
            if hashlib.sha256(stored_data).hexdigest() != actual_checksum:
                raise VisualAssetStorageError("provider asset ID is already stored with different content")

        return self._result(provider, asset_id, content_type, actual_checksum, len(data))

    @staticmethod
    def _result(
        provider: str,
        asset_id: str,
        content_type: str,
        checksum_sha256: str,
        size_bytes: int,
    ) -> StoredVisualAsset:
        return StoredVisualAsset(
            provider=provider,
            asset_id=asset_id,
            asset_ref=f"visual-asset://{provider}/{asset_id}",
            content_type=content_type,
            checksum_sha256=checksum_sha256,
            size_bytes=size_bytes,
        )
