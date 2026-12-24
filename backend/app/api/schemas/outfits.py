"""Wire schemas for the M13 outfit builder surface (#41–42, UC-28/29/30).

Shapes mirror the ensemble `OutfitRecommendation` family frozen in
REC_API §4.3 and V1 §6.7: `title*`, `matchScore*` (family 0..1 float
scale — no rescale, no unification), `components*`, `reasons*`, the five
metric-prose fields, and the `selected*` request echoes. All keys are
camelCase (C-4).

Honesty subset (AI-0, M8-C/M9 precedent): per-component `colorHex` has
no server source and is always absent; the route serves the DTO with
`exclude_none`, so absent optionals never reach the wire. No
alternatives: the canonical DTO carries none. Save reuses M7's
`SaveLookRequest` (the router enforces `sourceContext == "outfit"`).
"""

from __future__ import annotations

from typing import Literal, Optional
from uuid import UUID

from pydantic import BaseModel, Field


class OutfitGenerateRequest(BaseModel):
    """Preference selections for one outfit derivation (#41, UC-28/29).

    `occasion`/`mood`/`fit`/`colorPalette` are validated as non-empty
    1..200 strings (no frozen backend vocab table exists for these
    selections — structural validation only, invalid values → 422).
    `seed` is the opaque UC-29 variety selector (absent → the winner;
    same seed repeats the backend result).

    C-03: `preferredItemIds` carries explicit user-selected preferred
    wardrobe item UUIDs (absent/null ≡ empty; `[]` ≡ empty; malformed →
    422 via UUID parsing; unknown/foreign → ignored downstream to 0,
    never 404 — preference is advisory). No length cap (undecided;
    scoring caps bound all effects).
    """

    occasion: str = Field(min_length=1, max_length=200)
    mood: str = Field(min_length=1, max_length=200)
    fit: str = Field(min_length=1, max_length=200)
    colorPalette: str = Field(min_length=1, max_length=200)
    seed: Optional[str] = Field(default=None, min_length=1, max_length=200)
    preferredItemIds: Optional[list[UUID]] = None
    occasionRequirement: Literal["preferred", "mandatory"] = "preferred"


class OutfitComponent(BaseModel):
    """One owned wardrobe item in an outfit (no hex — no server source)."""

    id: str
    name: str
    category: str
    color: str
    material: Optional[str] = None
    reason: str
    role: Optional[str] = None
    imageUrl: Optional[str] = None
    imageRef: Optional[dict] = None


class OutfitOccasionContribution(BaseModel):
    code: str
    sources: list[Literal["request", "confirmed_preference", "default", "temporary_preference", "unknown"]]


class OutfitOccasionExplanation(BaseModel):
    version: Literal[1] = 1
    effectiveOccasion: str | None
    occasionSource: Literal["request", "query", "default"] | None
    confirmedPreferences: list[str]
    temporaryPreferences: list[str]
    applicable: bool
    evaluated: bool
    disposition: Literal["positive_alignment", "no_positive_support", "unknown", "not_evaluated"]
    contributions: list[OutfitOccasionContribution]
    rawPoints: float
    ruleId: Literal["legacy_category_occasion_v1"] = "legacy_category_occasion_v1"
    provenance: Literal["legacy_scoring_rule"] = "legacy_scoring_rule"
    limitations: list[str]
    summary: str


class OutfitScoreSemantics(BaseModel):
    """Presentation metadata for the existing Outfit Builder score."""

    version: Literal[1] = 1
    source: Literal["outfit_builder_rules"] = "outfit_builder_rules"
    kind: Literal["rule_based_compatibility"] = "rule_based_compatibility"
    scale: Literal["normalized_0_1"] = "normalized_0_1"
    contributionUnit: Literal["points"] = "points"
    rankingPoints: float = Field(ge=0, le=100)


class OutfitRecommendation(BaseModel):
    """Derived outfit value object (endpoint #41, UC-28/UC-29)."""

    title: str
    matchScore: float = Field(ge=0, le=1)
    components: list[OutfitComponent]
    reasons: list[str]
    colorHarmony: str
    bodyFit: str
    occasionMatch: str
    styleScoreImpact: str
    improvementSuggestion: str
    selectedOccasion: str
    selectedMood: str
    selectedColorPalette: str
    occasionExplanation: OutfitOccasionExplanation | None = None
    scoreSemantics: OutfitScoreSemantics | None = None


class OutfitSlotSwapRequest(BaseModel):
    """Request payload for replacing a single outfit component slot (P1-1)."""

    occasion: str = Field(min_length=1, max_length=200)
    mood: str = Field(min_length=1, max_length=200)
    fit: str = Field(min_length=1, max_length=200)
    colorPalette: str = Field(min_length=1, max_length=200)
    currentGarmentIds: list[UUID] = Field(min_length=1)
    slot: str = Field(min_length=1, max_length=50)
    replacementGarmentId: UUID
    pinnedGarmentIds: Optional[list[UUID]] = None
    weatherContext: Optional[str] = Field(default=None, max_length=200)
    seed: Optional[str] = Field(default=None, min_length=1, max_length=200)


class OutfitSlotSwapResponse(BaseModel):
    """Response payload after swapping an outfit component slot (P1-1)."""

    outfit: OutfitRecommendation
    replacedSlot: str
    previousGarmentId: Optional[str] = None
    replacementGarmentId: str
    compatibilityScore: float = Field(ge=0, le=1)
    previousCompatibilityScore: Optional[float] = Field(default=None, ge=0, le=1)
    reasons: list[str]
    warnings: list[str] = Field(default_factory=list)


class OutfitCandidatesRequest(BaseModel):
    """Request payload for eligible replacement wardrobe candidates for a slot (P1-1)."""

    slot: str = Field(min_length=1, max_length=50)
    currentGarmentIds: Optional[list[UUID]] = None
    limit: int = Field(default=20, ge=1, le=100)


class OutfitCandidateItem(BaseModel):
    """One eligible replacement wardrobe candidate (P1-1)."""

    id: str
    name: str
    category: str
    color: str
    material: Optional[str] = None
    isFavorite: bool = False
    fit: Optional[str] = None
    fitConfidence: Optional[float] = None
    imageRef: Optional[dict] = None
    imageUrl: Optional[str] = None


class OutfitCandidatesResponse(BaseModel):
    """Response payload containing eligible candidates for a slot (P1-1)."""

    slot: str
    candidates: list[OutfitCandidateItem]


class ScoreBreakdown(BaseModel):
    """Documented calculation breakdown for outfit match score."""

    totalScore: float = Field(ge=0, le=1)
    occasionMatch: float = 0.0
    paletteMatch: float = 0.0
    fitMatch: float = 0.0
    preferenceBonus: float = 0.0
    feedbackBonus: float = 0.0
    wearAdjustment: float = 0.0
    calculation: str = ""


class MissingPieceSuggestion(BaseModel):
    """Suggested unowned addition to complete an outfit (clearly labeled as unowned)."""

    category: str
    role: str
    suggestion: str
    isOwned: bool = False


class OutfitCandidateResponse(BaseModel):
    """Full candidate representation for multi-outfit generation."""

    id: str
    title: str
    occasion: str
    styleDescription: str
    matchScore: float = Field(ge=0, le=1)
    scoreBreakdown: Optional[ScoreBreakdown] = None
    components: list[OutfitComponent]
    reasons: list[str]
    stylingRationale: str
    colorHarmony: str
    stylingTips: list[str]
    missingPieces: list[MissingPieceSuggestion] = Field(default_factory=list)
    selectedOccasion: str
    selectedMood: str
    selectedColorPalette: str
    occasionExplanation: OutfitOccasionExplanation | None = None
    scoreSemantics: OutfitScoreSemantics | None = None
    snapshot: dict


class OutfitCompositionRequest(BaseModel):
    """Request payload for multi-candidate outfit composition."""

    occasion: Optional[str] = Field(default=None, max_length=200)
    mood: Optional[str] = Field(default=None, max_length=200)
    fit: Optional[str] = Field(default=None, max_length=200)
    colorPalette: Optional[str] = Field(default=None, max_length=200)
    query: Optional[str] = Field(default=None, max_length=500)
    preferredItemIds: Optional[list[UUID]] = None
    requiredItemIds: Optional[list[UUID]] = Field(default=None, max_length=5)
    limit: int = Field(default=3, ge=1, le=10)
    seed: Optional[str] = Field(default=None, max_length=200)
    weatherContext: Optional[str] = Field(default=None, max_length=200)


class OutfitCompositionResponse(BaseModel):
    """Response containing multiple complete outfit combinations."""

    candidates: list[OutfitCandidateResponse]
    totalCandidates: int
    occasion: str
    mood: str
    fit: str
    colorPalette: str
    query: Optional[str] = None
    weatherContext: Optional[str] = None


class WardrobeDraftRequest(BaseModel):
    eventId: Optional[UUID] = None
    discoveryLookId: Optional[str] = Field(default=None, pattern=r"^look_[a-f0-9]{16}$")
    stylingGoal: Optional[str] = Field(default=None, max_length=500)
    itemIds: list[UUID] = Field(default_factory=list, max_length=5)
    occasion: Optional[str] = Field(default=None, max_length=200)
    weatherContext: Optional[str] = Field(default=None, max_length=200)
