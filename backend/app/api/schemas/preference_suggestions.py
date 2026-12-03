from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class PreferenceSuggestionView(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    group: Literal["preferredAesthetics", "preferredColors", "preferredMaterials"]
    value: str
    label: str
    distinctTargets: int
    firstObservedAt: datetime
    lastObservedAt: datetime
    evidenceTypes: tuple[str, ...]
    limitation: str


class PreferenceSuggestionsView(BaseModel):
    profileVersion: int
    policyVersion: str
    evidenceLimitReached: bool
    suggestions: list[PreferenceSuggestionView]


class ReviewPreferenceSuggestion(BaseModel):
    model_config = ConfigDict(extra="forbid")

    expectedVersion: int = Field(ge=0, strict=True)
    action: Literal["accept", "dismiss"]
