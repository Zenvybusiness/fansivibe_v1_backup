"""SQLAlchemy repository for production visual catalogue persistence."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Optional
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.infrastructure.db.models import (
    VisualAssetRow,
    VisualItem,
    VisualProvenance,
)


@dataclass(frozen=True)
class PersistedVisualRecord:
    """Joined view of VisualItem + VisualAssetRow + VisualProvenance."""

    item: VisualItem
    asset: VisualAssetRow
    provenance: VisualProvenance


class VisualCatalogueSQLRepository:
    """Database-backed repository for curated visual catalogue items."""

    def __init__(self, db: Session) -> None:
        self._db = db

    def get_by_id(self, item_id: UUID) -> Optional[PersistedVisualRecord]:
        row = self._db.execute(
            select(VisualItem, VisualAssetRow, VisualProvenance)
            .join(VisualAssetRow, VisualAssetRow.visual_item_id == VisualItem.id)
            .join(VisualProvenance, VisualProvenance.visual_item_id == VisualItem.id)
            .where(VisualItem.id == item_id)
        ).first()
        if row is None:
            return None
        return PersistedVisualRecord(item=row[0], asset=row[1], provenance=row[2])

    def get_by_provider_asset(
        self, provider: str, provider_asset_id: str
    ) -> Optional[PersistedVisualRecord]:
        row = self._db.execute(
            select(VisualItem, VisualAssetRow, VisualProvenance)
            .join(VisualAssetRow, VisualAssetRow.visual_item_id == VisualItem.id)
            .join(VisualProvenance, VisualProvenance.visual_item_id == VisualItem.id)
            .where(
                VisualItem.provider == provider,
                VisualItem.provider_asset_id == provider_asset_id,
            )
        ).first()
        if row is None:
            return None
        return PersistedVisualRecord(item=row[0], asset=row[1], provenance=row[2])

    def upsert_imported(
        self,
        *,
        provider: str,
        provider_asset_id: str,
        title: str,
        categories: list[str],
        tags: list[str],
        creator: str,
        quality_score: int,
        review_status: str,
        object_key: str,
        thumbnail_key: Optional[str],
        content_type: str,
        byte_size: int,
        checksum_sha256: str,
        storage_status: str,
        source_page_url: str,
        license_label: str,
        license_source_url: str,
        attribution_text: str,
        rights_status: str,
        rights_notes: Optional[str],
        reviewed_at: Optional[datetime],
    ) -> PersistedVisualRecord:
        """Idempotently insert or update an imported visual record.

        Never automatically transitions ``publication_status`` to ``published``.
        """
        now = datetime.now(timezone.utc)
        existing = self.get_by_provider_asset(provider, provider_asset_id)
        if existing is None:
            item = VisualItem(
                provider=provider,
                provider_asset_id=provider_asset_id,
                title=title,
                categories=list(categories),
                tags=list(tags),
                creator=creator,
                quality_score=quality_score,
                review_status=review_status,
                publication_status="not_published",
                created_at=now,
                updated_at=now,
            )
            self._db.add(item)
            self._db.flush()

            asset = VisualAssetRow(
                visual_item_id=item.id,
                object_key=object_key,
                thumbnail_key=thumbnail_key,
                content_type=content_type,
                byte_size=byte_size,
                checksum_sha256=checksum_sha256,
                storage_status=storage_status,
                created_at=now,
                updated_at=now,
            )
            provenance = VisualProvenance(
                visual_item_id=item.id,
                source_page_url=source_page_url,
                provider=provider,
                license_label=license_label,
                license_source_url=license_source_url,
                attribution_text=attribution_text,
                rights_status=rights_status,
                rights_notes=rights_notes,
                reviewed_at=reviewed_at,
                created_at=now,
                updated_at=now,
            )
            self._db.add(asset)
            self._db.add(provenance)
        else:
            item = existing.item
            asset = existing.asset
            provenance = existing.provenance

            item.title = title
            item.categories = list(categories)
            item.tags = list(tags)
            item.creator = creator
            item.quality_score = quality_score
            item.review_status = review_status
            item.updated_at = now

            asset.object_key = object_key
            asset.thumbnail_key = thumbnail_key
            asset.content_type = content_type
            asset.byte_size = byte_size
            asset.checksum_sha256 = checksum_sha256
            asset.storage_status = storage_status
            asset.updated_at = now

            provenance.source_page_url = source_page_url
            provenance.provider = provider
            provenance.license_label = license_label
            provenance.license_source_url = license_source_url
            provenance.attribution_text = attribution_text
            provenance.rights_status = rights_status
            provenance.rights_notes = rights_notes
            provenance.reviewed_at = reviewed_at
            provenance.updated_at = now

        self._db.commit()
        self._db.refresh(item)
        self._db.refresh(asset)
        self._db.refresh(provenance)
        return PersistedVisualRecord(item=item, asset=asset, provenance=provenance)

    def list_published(
        self,
        *,
        category: Optional[str] = None,
        limit: int = 20,
        offset: int = 0,
    ) -> tuple[list[PersistedVisualRecord], int]:
        """Return only approved, published, storage-available items with pagination."""
        rows = self._db.execute(
            select(VisualItem, VisualAssetRow, VisualProvenance)
            .join(VisualAssetRow, VisualAssetRow.visual_item_id == VisualItem.id)
            .join(VisualProvenance, VisualProvenance.visual_item_id == VisualItem.id)
            .where(
                VisualItem.review_status == "approved",
                VisualItem.publication_status == "published",
                VisualAssetRow.storage_status == "available",
                VisualAssetRow.object_key.is_not(None),
            )
            .order_by(VisualItem.quality_score.desc(), VisualItem.provider_asset_id.asc())
        ).all()

        normalized_category = category.strip().lower() if category else None
        filtered: list[PersistedVisualRecord] = []
        for item, asset, provenance in rows:
            cats = [str(c).strip().lower() for c in (item.categories or [])]
            if normalized_category and normalized_category not in cats:
                continue
            filtered.append(
                PersistedVisualRecord(item=item, asset=asset, provenance=provenance)
            )

        total = len(filtered)
        page = filtered[offset : offset + limit]
        return page, total

    def set_publication_status(
        self,
        item_id: UUID,
        *,
        publication_status: str,
        storage_status: Optional[str] = None,
    ) -> Optional[PersistedVisualRecord]:
        """Update publication (and optionally storage) status for a visual item."""
        record = self.get_by_id(item_id)
        if record is None:
            return None
        now = datetime.now(timezone.utc)
        record.item.publication_status = publication_status
        record.item.updated_at = now
        if storage_status is not None:
            record.asset.storage_status = storage_status
            record.asset.updated_at = now
        self._db.commit()
        self._db.refresh(record.item)
        self._db.refresh(record.asset)
        self._db.refresh(record.provenance)
        return record
