"""Validation-only storage contract for provider-sourced visual assets."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Protocol, runtime_checkable


@dataclass(frozen=True)
class StoredVisualAsset:
    """Stable reference and verified metadata for a locally staged asset."""

    provider: str
    asset_id: str
    asset_ref: str
    content_type: str
    checksum_sha256: str
    size_bytes: int


@runtime_checkable
class VisualAssetStorage(Protocol):
    """Backend contract for validating and storing provider visual assets."""

    def store_file(
        self,
        *,
        provider: str,
        asset_id: str,
        source_path: Path,
        content_type: str,
        checksum_sha256: str,
    ) -> StoredVisualAsset:
        """Verify and store one local file under a stable provider/asset key."""
        ...
