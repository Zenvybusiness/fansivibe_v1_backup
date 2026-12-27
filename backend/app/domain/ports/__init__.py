"""Domain port protocols and value records."""

from app.domain.ports.storage import (
    ObjectStoragePort,
    StorageConfigurationError,
    StorageError,
    StorageNotFoundError,
    StorageObjectMetadata,
    StoragePayloadError,
    StoragePermissionError,
    StorageTimeoutError,
)
from app.domain.ports.visual_asset_storage import StoredVisualAsset, VisualAssetStorage

__all__ = [
    "ObjectStoragePort",
    "StorageObjectMetadata",
    "StorageError",
    "StorageNotFoundError",
    "StoragePermissionError",
    "StorageTimeoutError",
    "StorageConfigurationError",
    "StoragePayloadError",
    "StoredVisualAsset",
    "VisualAssetStorage",
]
