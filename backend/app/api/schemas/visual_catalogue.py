"""Response models for the development-only visual validation catalogue."""

from __future__ import annotations

from pydantic import BaseModel


class VisualCatalogueItemResponse(BaseModel):
    asset_id: str
    category: str
    categories: list[str]
    source_provider: str
    creator: str
    source_page_url: str
    license_metadata: dict[str, str]
    local_asset_ref: str
    quality_score: int
    publication_status: str


class VisualCatalogueResponse(BaseModel):
    validation_only: bool = True
    count: int
    records: list[VisualCatalogueItemResponse]
