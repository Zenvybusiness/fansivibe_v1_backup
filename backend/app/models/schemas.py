"""Typed request/response contracts shared between the Fansivibe app and the
backend AI service.

The Flutter client mirrors these shapes exactly (see
`lib/features/assistant/data/models.dart`). Keep the two in sync when the
contract changes.
"""

from __future__ import annotations

from typing import List, Literal, Optional

from pydantic import BaseModel, Field, PrivateAttr
from app.domain.owner_context import OwnerContext


class WardrobeItem(BaseModel):
    id: str
    name: str
    category: str
    color: str
    material: Optional[str] = None
    isFavorite: bool = False


class FaceData(BaseModel):
    faceShape: Optional[str] = None
    skinTone: Optional[str] = None
    bodyType: Optional[str] = None
    hairType: Optional[str] = None
    hairDensity: Optional[str] = None
    styleType: Optional[str] = None


class ProfilePreferences(BaseModel):
    appearanceGoals: Optional[str] = None
    dislikes: Optional[str] = None
    maintenancePreference: Optional[str] = None
    maxBudget: Optional[float] = None
    preferredAesthetics: Optional[List[str]] = None
    dislikedAesthetics: Optional[List[str]] = None
    preferredColors: Optional[List[str]] = None
    dislikedColors: Optional[List[str]] = None
    excludedColors: Optional[List[str]] = None
    preferredMaterials: Optional[List[str]] = None
    excludedMaterials: Optional[List[str]] = None
    excludedWardrobeItemIds: Optional[List[str]] = None
    excludedCatalogItemIds: Optional[List[str]] = None


class UserContext(BaseModel):
    """Snapshot of the on-device user model sent with every request."""

    wardrobe: List[WardrobeItem] = Field(default_factory=list)
    face: Optional[FaceData] = None
    savedLooks: List[str] = Field(default_factory=list)
    preferredOccasions: List[str] = Field(default_factory=list)
    profilePreferences: Optional[ProfilePreferences] = None
    _owner_context: OwnerContext | None = PrivateAttr(default=None)


class ChatMessage(BaseModel):
    role: str = Field(..., min_length=1, max_length=32)
    content: str = Field(..., max_length=2000)


class AssistantRequest(BaseModel):
    homeTask: Optional[Literal["ask", "hair", "outfit", "wardrobe"]] = None
    homeOccasion: Optional[Literal["casual", "office", "business", "date", "party", "travel", "formal", "today"]] = None
    messages: List[ChatMessage] = Field(default_factory=list, max_length=50)
    user: Optional[UserContext] = None
    catalogueReferenceCode: Optional[str] = Field(default=None, min_length=1, max_length=64)


class SuggestionCard(BaseModel):
    referenceId: Optional[str] = Field(default=None, exclude_if=lambda value: value is None)
    componentIds: Optional[List[str]] = Field(default=None, exclude_if=lambda value: value is None)
    kind: str
    title: str
    subtitle: str
    score: Optional[int] = None
    items: List[str] = Field(default_factory=list)
    action: Optional[str] = None


class ClarificationOption(BaseModel):
    label: str
    value: str


class NavigationRequest(BaseModel):
    route: str
    label: str


class OutfitComposition(BaseModel):
    topIds: List[str] = Field(default_factory=list)
    bottomIds: List[str] = Field(default_factory=list)
    outerwearIds: List[str] = Field(default_factory=list)
    footwearIds: List[str] = Field(default_factory=list)
    accessoryIds: List[str] = Field(default_factory=list)
    styleScore: int = 0


class OutfitIntelligence(BaseModel):
    selectedItemIds: List[str] = Field(default_factory=list)
    outfitComposition: OutfitComposition = Field(default_factory=OutfitComposition)
    occasion: str = ''
    stylingRationale: str = ''
    compatibilityRationale: str = ''
    confidence: float = 0.0
    explanation: str = ''
    dataAvailability: str = 'full'
    matchScore: Optional[int] = None
    status: Optional[str] = None


class LlmProvenance(BaseModel):
    provider: str = "ollama"
    model: Optional[str] = None
    status: str = "not_requested"
    reason: Optional[str] = None
    errorType: Optional[str] = None
    durationMs: Optional[int] = None


class AssistantReply(BaseModel):
    intent: str
    text: str
    cards: List[SuggestionCard] = Field(default_factory=list)
    clarifications: List[ClarificationOption] = Field(default_factory=list)
    navigation: Optional[NavigationRequest] = None
    outfitIntelligence: Optional[OutfitIntelligence] = None
    llmProvenance: Optional[LlmProvenance] = None
