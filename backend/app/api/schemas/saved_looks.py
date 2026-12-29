"""Wire schemas for the save surface (#23, `POST /v1/looks/saved`).

Shapes mirror `HAIRSTYLE_RECOMMENDATION_API.md` §5.5 (`SaveLookRequest`,
`SavedLook`).
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal, Optional
from uuid import UUID

from pydantic import BaseModel, Field


class SaveLookRequest(BaseModel):
    lookId: Optional[str] = Field(default=None, max_length=200)
    title: str = Field(min_length=1, max_length=200)
    sourceContext: Literal["hairstyle", "grooming", "outfit", "daily"]
    snapshot: dict[str, Any]


class HydratedGarmentItem(BaseModel):
    id: str
    name: str
    category: str
    color: str
    material: Optional[str] = None
    isFavorite: bool = False
    imageRef: Optional[dict[str, Any]] = None
    imageUrl: Optional[str] = None
    fit: Optional[str] = None
    fitConfidence: Optional[float] = None
    reason: Optional[str] = None
    isArchived: bool = False


class SavedLookWearStats(BaseModel):
    """Grounded outfit-wear facts from linked `wardrobe_wear_groups` (OUT-03)."""

    wearCount: int
    lastWornAt: Optional[datetime] = None
    hasRecordedWear: bool


class SavedLook(BaseModel):
    id: UUID
    lookId: Optional[str] = None
    title: str
    sourceContext: Optional[str] = None
    snapshot: dict[str, Any]
    sourceRunId: Optional[UUID] = None
    createdAt: datetime
    items: Optional[list[HydratedGarmentItem]] = None
    wear: Optional[SavedLookWearStats] = None
    availabilityStatus: Optional[Literal["available", "unavailable"]] = None
    unavailableReason: Optional[str] = None


class SavedLookList(BaseModel):
    """Offset envelope for `GET /v1/looks/saved` (endpoint #24)."""

    items: list[SavedLook]
    page: int
    page_size: int
    total: int
