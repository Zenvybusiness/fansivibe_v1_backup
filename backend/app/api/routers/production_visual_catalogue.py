"""Production visual catalogue router (`/v1/visual-catalogue`).

Read endpoint returns ONLY approved, published, storage-available records with
short-lived signed URLs and provenance metadata. Write operations (publish /
unpublish / takedown) require operator authentication (`X-Operator-Key`).

The development-only validation router (`/dev/validation/visual-catalogue`)
remains completely separate.
"""

from __future__ import annotations

from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query

from app.api.deps import (
    get_production_visual_storage,
    get_visual_catalogue_sql_repository,
    require_operator_auth,
)
from app.api.schemas.production_visual_catalogue import (
    ProductionVisualCatalogueResponse,
    VisualPublicationStatusResponse,
)
from app.application.visual_catalogue import (
    list_published_visuals,
    publish_visual_item,
    unpublish_visual_item,
)
from app.infrastructure.db.visual_catalogue_sql import VisualCatalogueSQLRepository
from app.infrastructure.external.production_visual_asset_storage import (
    ProductionVisualAssetStorage,
)

router = APIRouter(prefix="/v1/visual-catalogue", tags=["visual-catalogue"])


@router.get("", response_model=ProductionVisualCatalogueResponse)
async def get_production_visual_catalogue(
    category: Optional[str] = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    repository: VisualCatalogueSQLRepository = Depends(
        get_visual_catalogue_sql_repository
    ),
    storage: ProductionVisualAssetStorage = Depends(get_production_visual_storage),
) -> ProductionVisualCatalogueResponse:
    """List approved, published, storage-available visual catalogue items."""
    payload = await list_published_visuals(
        repository=repository,
        storage=storage,
        category=category,
        limit=limit,
        offset=offset,
    )
    return ProductionVisualCatalogueResponse(**payload)


@router.post(
    "/{item_id}/publish",
    response_model=VisualPublicationStatusResponse,
    dependencies=[Depends(require_operator_auth)],
)
async def publish_catalogue_item(
    item_id: UUID,
    repository: VisualCatalogueSQLRepository = Depends(
        get_visual_catalogue_sql_repository
    ),
) -> VisualPublicationStatusResponse:
    """Explicitly publish an approved, checksum-verified, stored visual item."""
    payload = await publish_visual_item(repository=repository, item_id=item_id)
    return VisualPublicationStatusResponse(**payload)


@router.post(
    "/{item_id}/unpublish",
    response_model=VisualPublicationStatusResponse,
    dependencies=[Depends(require_operator_auth)],
)
async def unpublish_catalogue_item(
    item_id: UUID,
    delete_from_storage: bool = Query(default=False),
    repository: VisualCatalogueSQLRepository = Depends(
        get_visual_catalogue_sql_repository
    ),
    storage: ProductionVisualAssetStorage = Depends(get_production_visual_storage),
) -> VisualPublicationStatusResponse:
    """Unpublish (and optionally delete from storage) a visual item."""
    payload = await unpublish_visual_item(
        repository=repository,
        storage=storage,
        item_id=item_id,
        delete_from_storage=delete_from_storage,
    )
    return VisualPublicationStatusResponse(**payload)
