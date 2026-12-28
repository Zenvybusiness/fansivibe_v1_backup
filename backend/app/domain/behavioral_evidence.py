"""Read-only behavioral facts. Each identity belongs to its source record."""

from dataclasses import dataclass
from datetime import datetime
from typing import Literal
from uuid import UUID


@dataclass(frozen=True, slots=True)
class BehavioralEvidence:
    id: UUID
    owner_id: UUID
    source: Literal["discovery", "feedback", "saved_look", "wear"]
    event_type: str
    meaning: Literal["observation", "explicit_feedback"]
    observed_at: datetime
    target_type: str | None
    target_id: str | None
    target_status: Literal["resolved", "unavailable", "unverified", "unknown"]
    surface: str | None = None
    recorded_at: datetime | None = None
    product_id: UUID | None = None
    catalog_look_id: str | None = None
    current_product_category: str | None = None
    current_product_subcategory: str | None = None
    current_product_available: bool | None = None
    current_product_color_id: str | None = None
    current_product_material_id: str | None = None
    rating: str | None = None
    saved_look_id: UUID | None = None
    item_ids: tuple[str, ...] = ()
