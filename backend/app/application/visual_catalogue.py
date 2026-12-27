"""Application service for reading and publishing curated visual catalogue items."""

from __future__ import annotations

import logging
import re
from typing import Optional
from uuid import UUID

from app.api.errors import ApiError
from app.domain.ports.storage import StorageNotFoundError
from app.infrastructure.db.visual_catalogue_sql import (
    PersistedVisualRecord,
    VisualCatalogueSQLRepository,
)
from app.infrastructure.external.production_visual_asset_storage import (
    ProductionVisualAssetStorage,
)

logger = logging.getLogger("fansivibe.visual_catalogue")
_SHA256 = re.compile(r"[a-fA-F0-9]{64}\Z")
_BLOCKED_RIGHTS = frozenset({"needs_rights_check", "rights_check_required", "rejected"})


def _validate_publishable(record: PersistedVisualRecord) -> None:
    """Enforce explicit publish preconditions before making an item visible."""
    item = record.item
    asset = record.asset
    prov = record.provenance

    if item.review_status != "approved":
        raise ApiError(
            status_code=409,
            code="VISUAL_NOT_APPROVED",
            message="Only manually approved visual items can be published.",
        )
    if prov.rights_status.strip().lower() in _BLOCKED_RIGHTS or not prov.rights_status.strip():
        raise ApiError(
            status_code=409,
            code="VISUAL_RIGHTS_NOT_CLEARED",
            message="Visual item rights status does not allow publication.",
        )
    if asset.storage_status != "available" or not asset.object_key:
        raise ApiError(
            status_code=409,
            code="VISUAL_STORAGE_UNAVAILABLE",
            message="Visual asset must be stored and available before publishing.",
        )
    if not _SHA256.fullmatch(asset.checksum_sha256 or ""):
        raise ApiError(
            status_code=409,
            code="VISUAL_CHECKSUM_INVALID",
            message="Visual asset checksum is missing or invalid.",
        )
    if not (
        item.title
        and item.creator
        and item.categories
        and prov.source_page_url
        and prov.license_label
        and prov.license_source_url
        and prov.attribution_text
    ):
        raise ApiError(
            status_code=409,
            code="VISUAL_METADATA_INCOMPLETE",
            message="Visual item metadata and provenance must be complete before publishing.",
        )


def _serialize_record(
    record: PersistedVisualRecord,
    *,
    image_url: str,
    thumbnail_url: Optional[str] = None,
) -> dict:
    item = record.item
    asset = record.asset
    prov = record.provenance
    return {
        "asset_id": str(item.id),
        "title": item.title,
        "categories": list(item.categories or []),
        "tags": list(item.tags or []),
        "creator": item.creator,
        "quality_score": item.quality_score,
        "image_url": image_url,
        "thumbnail_url": thumbnail_url,
        "content_type": asset.content_type,
        "provenance": {
            "provider": prov.provider,
            "source_page_url": prov.source_page_url,
            "license_label": prov.license_label,
            "license_source_url": prov.license_source_url,
            "attribution_text": prov.attribution_text,
            "rights_status": prov.rights_status,
            "reviewed_at": prov.reviewed_at.isoformat() if prov.reviewed_at else None,
        },
        "publication_status": item.publication_status,
    }


async def list_published_visuals(
    *,
    repository: VisualCatalogueSQLRepository,
    storage: ProductionVisualAssetStorage,
    category: Optional[str] = None,
    limit: int = 20,
    offset: int = 0,
    signed_url_ttl_s: int = 900,
) -> dict:
    """List approved, published, storage-available visuals with short-lived URLs."""
    records, total = repository.list_published(
        category=category, limit=limit, offset=offset
    )
    items: list[dict] = []
    for record in records:
        object_key = record.asset.object_key
        if not object_key:
            continue
        try:
            image_url = await storage.get_signed_url(
                object_key, expires_in_s=signed_url_ttl_s
            )
        except StorageNotFoundError:
            logger.warning(
                "Skipping published visual item with missing object [item_id=%s]",
                record.item.id,
            )
            continue
        thumb_url: Optional[str] = None
        if record.asset.thumbnail_key:
            try:
                thumb_url = await storage.get_signed_url(
                    record.asset.thumbnail_key, expires_in_s=signed_url_ttl_s
                )
            except StorageNotFoundError:
                thumb_url = None
        items.append(
            _serialize_record(record, image_url=image_url, thumbnail_url=thumb_url)
        )

    return {
        "total": total,
        "limit": limit,
        "offset": offset,
        "count": len(items),
        "records": items,
    }


async def publish_visual_item(
    *,
    repository: VisualCatalogueSQLRepository,
    item_id: UUID,
) -> dict:
    """Explicitly publish a visual item after verifying all publish gates."""
    record = repository.get_by_id(item_id)
    if record is None:
        raise ApiError(
            status_code=404,
            code="VISUAL_ITEM_NOT_FOUND",
            message="Visual item not found.",
        )
    _validate_publishable(record)
    updated = repository.set_publication_status(item_id, publication_status="published")
    assert updated is not None
    logger.info(
        "Visual item published [event=visual_published, item_id=%s, provider=%s, provider_asset_id=%s]",
        updated.item.id,
        updated.item.provider,
        updated.item.provider_asset_id,
    )
    return {
        "asset_id": str(updated.item.id),
        "publication_status": updated.item.publication_status,
        "review_status": updated.item.review_status,
        "storage_status": updated.asset.storage_status,
    }


async def unpublish_visual_item(
    *,
    repository: VisualCatalogueSQLRepository,
    storage: ProductionVisualAssetStorage,
    item_id: UUID,
    delete_from_storage: bool = False,
) -> dict:
    """Unpublish (and optionally remove from object storage) a visual item."""
    record = repository.get_by_id(item_id)
    if record is None:
        raise ApiError(
            status_code=404,
            code="VISUAL_ITEM_NOT_FOUND",
            message="Visual item not found.",
        )
    new_storage_status: Optional[str] = None
    if delete_from_storage and record.asset.object_key:
        await storage.delete_object(record.asset.object_key)
        if record.asset.thumbnail_key:
            await storage.delete_object(record.asset.thumbnail_key)
        new_storage_status = "removed"

    updated = repository.set_publication_status(
        item_id,
        publication_status="unpublished",
        storage_status=new_storage_status,
    )
    assert updated is not None
    logger.info(
        "Visual item unpublished [event=visual_unpublished, item_id=%s, removed_from_storage=%s]",
        updated.item.id,
        delete_from_storage,
    )
    return {
        "asset_id": str(updated.item.id),
        "publication_status": updated.item.publication_status,
        "review_status": updated.item.review_status,
        "storage_status": updated.asset.storage_status,
    }
