"""Development-only read access to the local visual validation catalogue."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query

from app.api.deps import get_visual_catalogue_repository
from app.api.schemas.visual_catalogue import (
    VisualCatalogueItemResponse,
    VisualCatalogueResponse,
)
from app.infrastructure.external.visual_catalogue_repository import (
    VisualCatalogueRepository,
)

router = APIRouter(prefix="/dev/validation", tags=["validation-only"])
_SUPPORTED_CATEGORIES = frozenset({"hair", "accessories", "footwear"})


@router.get("/visual-catalogue", response_model=VisualCatalogueResponse)
def get_visual_catalogue(
    category: str | None = Query(default=None),
    repository: VisualCatalogueRepository = Depends(get_visual_catalogue_repository),
) -> VisualCatalogueResponse:
    """Return validated metadata only; never serialize local file paths."""
    normalized_category = category.strip().lower() if category else None
    records = (
        repository.load(category=normalized_category)
        if normalized_category is None or normalized_category in _SUPPORTED_CATEGORIES
        else []
    )
    return VisualCatalogueResponse(
        count=len(records),
        records=[
            VisualCatalogueItemResponse(
                asset_id=record.asset_id,
                category=record.category,
                categories=list(record.categories),
                source_provider=record.source_provider,
                creator=record.creator,
                source_page_url=record.source_page_url,
                license_metadata=record.license_metadata,
                local_asset_ref=record.local_asset_ref,
                quality_score=record.quality_score,
                publication_status=record.publication_status,
            )
            for record in records
        ],
    )
