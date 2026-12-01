"""Wire schemas for the user/profile surface (endpoint #06, `GET /v1/users/me`).

Shapes mirror `FANSIVIBE_API_CONTRACT_V1.md` §6.2 and `AUTH_API.md` §5.5.
`ProfileView` is bare (no envelope). `preferences`/`settings`/`flags` are
sparse JSONB containers, passed through as stored (camelCase keys per API-19);
`styleProfile` is the frozen `StyleProfile` value with analysis-derived fields
mapped from the stored snake_case projection.
"""

from __future__ import annotations

from typing import Any, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, model_validator


class StyleProfile(BaseModel):
    faceShape: Optional[str] = None
    skinTone: Optional[str] = None
    bodyType: Optional[str] = None
    hairType: Optional[str] = None
    hairDensity: Optional[str] = None
    styleType: Optional[str] = None
    sourceRunId: Optional[str] = None


class AttributeActionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    attribute: str
    action: Literal["confirm", "correct"]
    expectedValue: str = Field(min_length=1)
    expectedVersion: int = Field(ge=0)
    replacementValue: str | None = None

    @model_validator(mode="after")
    def validate_replacement(self) -> "AttributeActionRequest":
        if self.action == "confirm" and "replacementValue" in self.model_fields_set:
            raise ValueError("confirmation must omit replacementValue")
        if self.action == "correct" and self.replacementValue is None:
            raise ValueError("correction requires replacementValue")
        return self


class AttributeEvidenceView(BaseModel):
    """Public allowlist for evidence attached to one accepted scalar."""

    value: str
    source: str
    status: Optional[str] = None
    confidence: Optional[float] = None
    source_run_id: Optional[str] = None
    observed_at: Optional[str] = None
    analysis_timestamp: Optional[str] = None
    confirmed_by_user: bool = False
    confirmed_at: Optional[str] = None
    model_version: Optional[str] = None
    algorithm_version: Optional[str] = None
    evidence_quality: Optional[str] = None
    limitations: list[str] = Field(default_factory=list)


class ProfileView(BaseModel):
    displayName: str
    styleProfile: StyleProfile
    preferences: dict[str, Any]
    settings: dict[str, Any]
    flags: dict[str, Any]
    version: int
    memorySummary: Optional[dict[str, Any]] = None
    facialProfile: Optional[dict[str, Any]] = None
    attributeEvidence: Optional[dict[str, AttributeEvidenceView]] = None


class UpdatePreferencesRequest(BaseModel):
    """Body for `PATCH /v1/users/me` — supports partial updates of
    preferred occasions, style archetype/type, and application settings.
    All fields optional; unspecified fields remain untouched."""

    preferredOccasions: Optional[list[str]] = None
    styleType: Optional[str] = None
    styleProfile: Optional[dict[str, Any]] = None
    appearanceGoals: Optional[str] = Field(default=None, max_length=500)
    dislikes: Optional[str] = Field(default=None, max_length=500)
    maintenancePreference: Optional[str] = Field(default=None, max_length=40)
    maxBudget: Optional[float] = Field(default=None, ge=0, le=1_000_000)
    settings: Optional[dict[str, Any]] = None
