"""Wire schemas for the wardrobe surface (Step 4D).

Shapes mirror `WARDROBE_API.md` §4.7 and §5.1–§5.4.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal, Optional
from uuid import UUID

from pydantic import AliasChoices, BaseModel, ConfigDict, Field


class GarmentAttributeValue(BaseModel):
    """One attribute with its provenance and (only if real) confidence."""

    model_config = ConfigDict(extra="forbid")

    value: Any = None
    source: Literal[
        "ai_estimated", "customer_provided", "customer_confirmed", "unknown"
    ]
    confidence: Optional[float] = Field(default=None, ge=0.0, le=1.0)


class GarmentMeasurementAttribute(BaseModel):
    """Customer-entered item measurement; never physical-fit evidence by itself."""

    model_config = ConfigDict(extra="forbid")

    point: str = Field(min_length=1, max_length=64)
    value: float = Field(strict=True, gt=0, le=1_000_000, allow_inf_nan=False)
    unit: Literal["cm", "mm", "in"]
    definition: Literal["circumference", "flat_width", "length"]
    source: Literal["customer_provided", "customer_confirmed", "unknown"] = "customer_provided"
    verificationStatus: Literal["unknown", "customer_reported"] = "customer_reported"
    uncertainty: Optional[float] = Field(default=None, strict=True, ge=0.0, le=1.0)
    measuredAt: Optional[datetime] = None
    variantId: Optional[str] = Field(default=None, min_length=1, max_length=100)


class EaseRequirementAttribute(BaseModel):
    model_config = ConfigDict(extra="forbid")

    point: str = Field(min_length=1, max_length=64)
    minimum: float = Field(strict=True, ge=0, le=1_000_000, allow_inf_nan=False)
    maximum: float = Field(strict=True, ge=0, le=1_000_000, allow_inf_nan=False)
    unit: Literal["cm", "mm", "in"]
    source: Literal["customer_provided", "customer_confirmed", "unknown"] = "unknown"
    verificationStatus: Literal["unknown", "customer_reported"] = "unknown"


class GarmentAttributes(BaseModel):
    """Versioned attribute envelope (WD-CLOSE-02A-R1, DB-W02)."""

    model_config = ConfigDict(extra="forbid")

    version: Literal[1] = 1
    pattern: Optional[GarmentAttributeValue] = None
    sleeve: Optional[GarmentAttributeValue] = None
    neckline: Optional[GarmentAttributeValue] = None
    length: Optional[GarmentAttributeValue] = None
    condition: Optional[GarmentAttributeValue] = None
    secondaryColors: Optional[GarmentAttributeValue] = None
    measurements: Optional[list[GarmentMeasurementAttribute]] = Field(default=None, max_length=20)
    construction: Optional[GarmentAttributeValue] = None
    stretch: Optional[GarmentAttributeValue] = None
    easeRequirements: Optional[list[EaseRequirementAttribute]] = Field(default=None, max_length=20)

    def to_envelope(self) -> dict[str, Any]:
        """Serialize only supplied attributes, always including the version."""
        supplied = self.model_dump(exclude_unset=True)
        supplied.pop("version", None)
        return {"version": 1, **supplied}


class WardrobeMediaRefInput(BaseModel):
    """Client input reference for associating a published media upload with a wardrobe item (Stage 2 P0-4 Phase 4)."""

    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    uploadId: UUID = Field(
        ...,
        validation_alias=AliasChoices("uploadId", "upload_id"),
        description="Unique upload identifier of the published media",
    )
    objectKey: Optional[str] = Field(
        default=None,
        validation_alias=AliasChoices("objectKey", "object_key"),
        description="Optional canonical storage key assertion",
    )


class WardrobeItem(BaseModel):
    id: UUID
    name: str
    category: str
    color: str
    material: Optional[str] = None
    isFavorite: bool = False
    fit: Optional[str] = None
    fitConfidence: Optional[float] = None
    imageRef: Optional[dict[str, Any]] = None
    imageUrl: Optional[str] = None
    attributes: Optional[GarmentAttributes] = None
    secondaryCategories: Optional[list[str]] = None
    createdAt: datetime
    updatedAt: datetime


class WardrobeItemCreate(BaseModel):
    """Request body for `POST /v1/wardrobe/items` (W-3)."""

    name: str = Field(min_length=1, max_length=100)
    category: str
    color: str
    material: Optional[str] = None
    isFavorite: bool = False
    # STEP 2.9 (C-02-F Option B): vision-observed fit + analyzer confidence
    # (0-1). Optional; absent → NULL (missing evidence, never fabricated).
    fit: Optional[str] = Field(default=None, min_length=1, max_length=200)
    fitConfidence: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    imageRef: Optional[WardrobeMediaRefInput | dict[str, Any]] = None
    attributes: Optional[GarmentAttributes] = None
    secondaryCategories: Optional[list[str]] = Field(default=None, max_length=5)


class WardrobeItemPatch(BaseModel):
    """Request body for `PATCH /v1/wardrobe/items/{item_id}` (W-4).

    PATCH partial merge — only present fields change. `null` material or
    `null` imageRef clears it. Same for `fit`/`fitConfidence`. An explicitly
    present `attributes`/`secondaryCategories` of `null` clears it; omitted
    fields are preserved.
    """

    name: Optional[str] = Field(default=None, min_length=1, max_length=100)
    category: Optional[str] = None
    color: Optional[str] = None
    material: Optional[str] = None
    isFavorite: Optional[bool] = None
    fit: Optional[str] = Field(default=None, min_length=1, max_length=200)
    fitConfidence: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    imageRef: Optional[WardrobeMediaRefInput | dict[str, Any]] = None
    clearImageRef: Optional[bool] = None
    attributes: Optional[GarmentAttributes] = None
    secondaryCategories: Optional[list[str]] = Field(default=None, max_length=5)



class ListEnvelope(BaseModel):
    """Offset envelope for `GET /v1/wardrobe/items` (W-1)."""

    items: list[WardrobeItem]
    page: int
    page_size: int
    total: int


class WardrobeInsight(BaseModel):
    """Response for `GET /v1/wardrobe/insight` (W-7)."""

    title: str
    insight: str
    action: Optional[str] = None
    route: Optional[str] = None


class WearEventLogRequest(BaseModel):
    """Request body for `POST /v1/wardrobe/wears` (STEP 15.4).

    `wornAt` omitted → server now. At most 10 *canonical* item IDs is
    enforced in the use case (raw duplicates canonicalize first).
    `savedLookId` is optional exact full-set outfit attribution (OUT-03).
    """

    itemIds: list[UUID] = Field(min_length=1)
    wornAt: Optional[datetime] = None
    savedLookId: Optional[UUID] = None


class WearEvent(BaseModel):
    """One persisted wear-event row (`GET /v1/wardrobe/wears` item)."""

    id: UUID
    wardrobeItemId: UUID
    wornAt: datetime
    wearGroupId: UUID
    createdAt: datetime


class WearEventLogResponse(BaseModel):
    """Response for `POST /v1/wardrobe/wears` (STEP 15.4).

    `created=False` on idempotent replay (still HTTP 201, save precedent).
    """

    wears: list[WearEvent]
    wearGroupId: UUID
    wornAt: datetime
    created: bool


class WearEventList(BaseModel):
    """Offset envelope for `GET /v1/wardrobe/wears` (STEP 15.4)."""

    items: list[WearEvent]
    page: int
    page_size: int
    total: int


class WearSummary(BaseModel):
    """Response for `GET /v1/wardrobe/wear-summary` (W-9, STEP 17.3).

    Accepted wire contract: DEC-012 + `WARDROBE_API.md` §10.3. Maps the
    domain `WearSummary` 1:1 at the API boundary (no recomputation):
    keys are canonical backend wardrobe UUID strings, category keys are
    canonical vocabulary codes, instants are ISO-8601 UTC (`null` =
    never worn). Counts only — no names, judgments, or recommendations.
    """

    totalWears: int
    wearCounts: dict[str, int]
    lastWorn: dict[str, Optional[datetime]]
    mostWornItemIds: list[str]
    leastWornItemIds: list[str]
    unwornItemIds: list[str]
    recentlyWornItemIds: list[str]
    wearsByCategory: dict[str, int]


class WardrobeDeletionImpactReference(BaseModel):
    """One saved outfit that still references a garment."""

    id: UUID
    title: str


class WardrobeDeletionImpact(BaseModel):
    """Response for `GET /v1/wardrobe/items/{item_id}/deletion-impact`.

    `null` counts with a `false` availability flag mean the information
    could not be established - never that zero records are affected.
    """

    itemId: UUID
    itemName: str
    savedOutfitCount: Optional[int] = None
    savedOutfitReferences: list[WardrobeDeletionImpactReference] = Field(
        default_factory=list
    )
    savedOutfitsAvailable: bool
    wearRecordCount: Optional[int] = None
    wearHistoryAvailable: bool
