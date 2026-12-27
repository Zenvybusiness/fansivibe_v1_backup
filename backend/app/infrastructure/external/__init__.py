"""External infrastructure adapters and ephemeral repositories."""

from app.infrastructure.external.ephemeral_repositories import (
    EphemeralUserStateRepository,
    EphemeralWardrobeItemRepository,
)
from app.infrastructure.external.storage import (
    CloudflareR2StorageAdapter,
    create_storage_adapter,
    get_default_storage_adapter,
    reset_default_storage_adapter,
)
from app.infrastructure.external.local_visual_asset_storage import LocalVisualAssetStorage
from app.infrastructure.external.visual_catalogue_repository import (
    VisualCatalogueRecord,
    VisualCatalogueRepository,
)

__all__ = [
    "EphemeralWardrobeItemRepository",
    "EphemeralUserStateRepository",
    "CloudflareR2StorageAdapter",
    "create_storage_adapter",
    "get_default_storage_adapter",
    "reset_default_storage_adapter",
    "LocalVisualAssetStorage",
    "VisualCatalogueRecord",
    "VisualCatalogueRepository",
]
