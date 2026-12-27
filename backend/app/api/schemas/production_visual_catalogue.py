"""Response schemas for the production read-only visual catalogue API."""

from __future__ import annotations

from typing import Optional

from pydantic import BaseModel


class VisualProvenanceResponse(BaseModel):
    provider: str
    source_page_url: str
    license_label: str
    license_source_url: str
    attribution_text: str
    rights_status: str
    reviewed_at: Optional[str] = None


class ProductionVisualItemResponse(BaseModel):
    asset_id: str
    title: str
    categories: list[str]
    tags: list[str]
    creator: str
    quality_score: int
    image_url: str
    thumbnail_url: Optional[str] = None
    content_type: str
    provenance: VisualProvenanceResponse
    publication_status: str


class ProductionVisualCatalogueResponse(BaseModel):
    total: int
    limit: int
    offset: int
    count: int
    records: list[ProductionVisualItemResponse]


class VisualPublicationStatusResponse(BaseModel):
    asset_id: str
    publication_status: str
    review_status: str
    storage_status: str
