"""Wire schemas for the user/profile surface (endpoint #06, `GET /v1/users/me`).

Shapes mirror `FANSIVIBE_API_CONTRACT_V1.md` §6.2 and `AUTH_API.md` §5.5.
`ProfileView` is bare (no envelope). `preferences`/`settings`/`flags` are
sparse JSONB containers, passed through as stored (camelCase keys per API-19);
`styleProfile` is the frozen `StyleProfile` value with analysis-derived fields
mapped from the stored snake_case projection.
"""

from __future__ import annotations

from datetime import date, datetime
import re
from typing import Annotated, Any, Literal, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from app.domain.structured_goals import G4_TEXT_FIELDS, SUBJECTS
from app.domain.style_preferences import catalog
from app.domain.lifestyle import catalog as lifestyle_catalog
from app.domain.practical_constraints import CURRENCIES


class GoalFields(BaseModel):
    model_config = ConfigDict(extra="forbid")

    category: str | None = None
    targetSubject: str | None = None
    desiredOutcome: str | None = Field(default=None, min_length=1, max_length=500)
    desiredChanges: str | None = Field(default=None, max_length=500)
    preserveCharacteristics: str | None = Field(default=None, max_length=500)
    acceptableTradeoffs: str | None = Field(default=None, max_length=500)
    priority: Literal["low", "medium", "high"] | None = None
    targetDate: str | None = None
    successCriteria: str | None = Field(default=None, max_length=500)
    status: Literal["planned", "in_progress", "paused", "completed", "cancelled"] | None = None

    @field_validator(
        "desiredOutcome", *G4_TEXT_FIELDS, "successCriteria", mode="before",
    )
    @classmethod
    def trim_text(cls, value):
        return value.strip() if isinstance(value, str) else value

    @field_validator("targetDate")
    @classmethod
    def validate_date(cls, value):
        if value is not None:
            if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
                raise ValueError("must use YYYY-MM-DD")
            date.fromisoformat(value)
        return value

    @model_validator(mode="after")
    def check_required_values(self):
        for field in ("category", "desiredOutcome", "status"):
            if field in self.model_fields_set and getattr(self, field) is None:
                raise ValueError(f"{field} cannot be cleared")
        if self.category is not None and self.category not in SUBJECTS:
            raise ValueError("unsupported goal category")
        for field in (*G4_TEXT_FIELDS, "successCriteria"):
            if getattr(self, field) == "":
                setattr(self, field, None)
        return self


class NewGoalFields(GoalFields):
    category: str
    desiredOutcome: str = Field(min_length=1, max_length=500)
    status: Literal["planned", "in_progress", "paused", "completed", "cancelled"] = "planned"


class GoalView(NewGoalFields):
    model_config = ConfigDict(extra="ignore")

    goalId: UUID
    createdAt: str
    updatedAt: str
    source: Literal["user"]


class CreateGoal(BaseModel):
    model_config = ConfigDict(extra="forbid")
    action: Literal["create"]
    fields: NewGoalFields


class EditGoal(BaseModel):
    model_config = ConfigDict(extra="forbid")
    action: Literal["edit"]
    goalId: UUID
    fields: GoalFields


class RemoveGoal(BaseModel):
    model_config = ConfigDict(extra="forbid")
    action: Literal["remove"]
    goalId: UUID


GoalEdit = Annotated[CreateGoal | EditGoal | RemoveGoal, Field(discriminator="action")]


class StyleProfile(BaseModel):
    skinUndertone: str | None = None
    skinSurfaceAppearance: str | None = None
    skinVisibleTexture: str | None = None
    skinToneEvenness: str | None = None
    bodyShape: str | None = None
    heightCm: float | None = None
    shoulderWidthCm: float | None = None
    chestCircumferenceCm: float | None = None
    waistCircumferenceCm: float | None = None
    hipCircumferenceCm: float | None = None
    neckCircumferenceCm: float | None = None
    upperArmCircumferenceCm: float | None = None
    thighCircumferenceCm: float | None = None
    inseamCm: float | None = None
    armLengthCm: float | None = None
    torsoLengthCm: float | None = None
    footLengthCm: float | None = None
    torsoLegProportion: str | None = None
    shoulderSlope: str | None = None
    usualPostureAppearance: str | None = None
    hairTexture: str | None = None
    hairLengthCategory: str | None = None
    hairCoveragePattern: str | None = None
    hairGrowthDirection: str | None = None
    cowlickPresent: bool | None = None
    hairLengthCm: float | None = None
    hairColor: str | None = None
    hairlineBoundaryShape: str | None = None
    foreheadHeightCategory: str | None = None
    jawlineShape: str | None = None
    chinShape: str | None = None
    cheekboneProminence: str | None = None
    currentHairstyleId: str | None = None
    beardPresent: bool | None = None
    currentBeardStyleId: str | None = None
    beardCoveragePattern: str | None = None
    beardGrowthDirection: str | None = None
    beardLengthCm: float | None = None
    beardDensity: str | None = None
    beardColor: str | None = None
    beardLengthCategory: str | None = None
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

    value: str | bool | float
    source: str
    status: Optional[str] = None
    confidence: Optional[float] = None
    source_run_id: Optional[str] = None
    observed_at: Optional[str] = None
    analysis_timestamp: Optional[str] = None
    confirmed_by_user: bool = False
    confirmed_at: Optional[str] = None
    confirmation_method: Optional[str] = None
    model_version: Optional[str] = None
    algorithm_version: Optional[str] = None
    evidence_quality: Optional[str] = None
    limitations: list[str] = Field(default_factory=list)
    accepted_at: Optional[str] = None
    capture_timestamp: Optional[str] = None
    measurement_method: Optional[str] = None


class LearningControlsView(BaseModel):
    enabled: bool
    evidenceCutoffAt: datetime | None = None


class LearningControlRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    action: Literal["enable", "disable", "resetEvidence", "resetDismissals"]
    expectedVersion: int = Field(ge=0, strict=True)


class PrivacyControlRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    expectedVersion: int = Field(ge=0, strict=True)
    persistentPersonalization: bool = Field(strict=True)
    crossTabPersonalization: bool = Field(strict=True)


class ProfileView(BaseModel):
    learningControls: LearningControlsView = Field(default_factory=lambda: LearningControlsView(enabled=True))
    displayName: str
    styleProfile: StyleProfile
    preferences: dict[str, Any]
    settings: dict[str, Any]
    flags: dict[str, Any]
    version: int
    memorySummary: Optional[dict[str, Any]] = None
    facialProfile: Optional[dict[str, Any]] = None
    attributeEvidence: Optional[dict[str, AttributeEvidenceView]] = None
    currentAppearanceOptions: dict[str, dict[str, str]] = Field(default_factory=dict)
    bodyProportions: dict[str, Any] = Field(default_factory=dict)
    stylePreferenceOptions: dict[str, dict[str, str]] = Field(default_factory=catalog)
    lifestyleOptions: dict[str, dict[str, str]] = Field(default_factory=lifestyle_catalog)
    budgetCurrencyOptions: dict[str, str] = Field(default_factory=CURRENCIES.copy)
    structuredGoals: list[GoalView] = Field(default_factory=list)
    structuredGoalSubjects: dict[str, tuple[str, ...]] = Field(default_factory=lambda: SUBJECTS)


class HairBeardReview(BaseModel):
    model_config = ConfigDict(extra="forbid")

    runId: UUID
    selections: dict[str, str | bool | None] = Field(min_length=1, max_length=9)
    confirmBeardClear: bool = Field(default=False, strict=True)


class SkinBodyReview(BaseModel):
    model_config = ConfigDict(extra="forbid")

    runId: UUID
    selections: dict[str, str | None] = Field(min_length=1, max_length=3)


class ClothingSizeEdit(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    category: str
    sizeSystem: str
    sizeLabel: str | None = Field(max_length=40)
    brand: str | None = Field(default=None, max_length=100)


class StylePreferencePatch(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    preferredAesthetics: list[str] | None = Field(default=None, max_length=64)
    dislikedAesthetics: list[str] | None = Field(default=None, max_length=64)
    preferredColors: list[str] | None = Field(default=None, max_length=64)
    dislikedColors: list[str] | None = Field(default=None, max_length=64)
    excludedColors: list[str] | None = Field(default=None, max_length=64)
    preferredMaterials: list[str] | None = Field(default=None, max_length=64)
    excludedMaterials: list[str] | None = Field(default=None, max_length=64)
    preferredPatterns: list[str] | None = Field(default=None, max_length=64)
    dislikedPatterns: list[str] | None = Field(default=None, max_length=64)
    preferredGarmentCategories: list[str] | None = Field(default=None, max_length=64)
    excludedGarmentCategories: list[str] | None = Field(default=None, max_length=64)
    neverRecommendAesthetics: list[str] | None = Field(default=None, max_length=64)


class RecommendationExclusionsPatch(BaseModel):
    """Explicit stable item IDs; wardrobe IDs are checked against the caller."""

    model_config = ConfigDict(extra="forbid", strict=True)

    wardrobeItemIds: list[UUID] | None = Field(default=None, max_length=200)
    catalogItemIds: list[UUID] | None = Field(default=None, max_length=200)


class LifestylePatch(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    dailyRoutine: str | None = None
    workEnvironment: list[str] | None = Field(default=None, max_length=64)
    regularActivities: list[str] | None = Field(default=None, max_length=64)
    comfortRequirements: list[str] | None = Field(default=None, max_length=64)
    dressRequirements: list[str] | None = Field(default=None, max_length=64)
    lifestyleNote: str | None = None
    culturalRequirements: str | None = None


class PracticalConstraintsPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")

    minBudget: float | None = Field(None, strict=True, ge=0, le=1_000_000, allow_inf_nan=False)
    maxBudget: float | None = Field(None, strict=True, ge=0, le=1_000_000, allow_inf_nan=False)
    budgetCurrency: str | None = None
    dailyStylingMinutes: int | None = Field(None, strict=True, ge=0, le=1440)
    weeklyMaintenanceMinutes: int | None = Field(None, strict=True, ge=0, le=10080)

    appearanceBoundaries: str | None = Field(None, strict=True, max_length=500)
    practicalRestrictions: str | None = Field(None, strict=True, max_length=500)

    @field_validator("appearanceBoundaries", "practicalRestrictions", mode="before")
    @classmethod
    def normalize_note(cls, value):
        return (value.strip() or None) if isinstance(value, str) else value

    @field_validator("budgetCurrency")
    @classmethod
    def currency_code(cls, value):
        if value is None:
            return None
        code = value.strip().upper()
        if code not in CURRENCIES:
            raise ValueError("unsupported budget currency")
        return code


class StyleDnaDetailsPatch(BaseModel):
    """Customer-authored detail text. ``None`` is an explicit removal."""

    model_config = ConfigDict(extra="forbid", strict=True)

    hairCondition: str | None = Field(None, strict=True, max_length=200)
    stylingBehaviour: str | None = Field(None, strict=True, max_length=200)
    changeTolerance: str | None = Field(None, strict=True, max_length=200)
    moustacheCharacteristics: str | None = Field(None, strict=True, max_length=200)
    eyeColour: str | None = Field(None, strict=True, max_length=100)
    groomingRoutine: str | None = Field(None, strict=True, max_length=500)
    haircarePractices: str | None = Field(None, strict=True, max_length=500)
    beardCarePractices: str | None = Field(None, strict=True, max_length=500)
    currentProducts: str | None = Field(None, strict=True, max_length=500)
    fitDifficulties: str | None = Field(None, strict=True, max_length=500)

    @field_validator(
        "hairCondition",
        "stylingBehaviour",
        "changeTolerance",
        "moustacheCharacteristics",
        "eyeColour",
        "groomingRoutine",
        "haircarePractices",
        "beardCarePractices",
        "currentProducts",
        "fitDifficulties",
        mode="before",
    )
    @classmethod
    def normalize_detail(cls, value: Any) -> Any:
        return value.strip() if isinstance(value, str) else value


class MyPlanEdit(BaseModel):
    model_config = ConfigDict(extra="forbid")

    action: Literal["create", "edit", "remove"]
    planId: str | None = None
    fields: dict[str, Any] | None = None


class UpdatePreferencesRequest(BaseModel):
    """Body for `PATCH /v1/users/me` — supports partial updates of
    preferred occasions, style archetype/type, and application settings.
    All fields optional; unspecified fields remain untouched."""

    preferredOccasions: Optional[list[str]] = None
    styleType: Optional[str] = None
    styleProfile: Optional[dict[str, Any]] = None
    expectedVersion: int | None = Field(default=None, strict=True, ge=0)
    hairBeardReview: HairBeardReview | None = None
    skinBodyReview: SkinBodyReview | None = None
    clothingSizes: list[ClothingSizeEdit] | None = None
    preferredFits: dict[str, str | None] | None = None
    structuredGoalEdit: GoalEdit | None = None
    myPlanEdit: MyPlanEdit | None = None
    stylePreferences: StylePreferencePatch | None = None
    lifestyle: LifestylePatch | None = None
    practicalConstraints: PracticalConstraintsPatch | None = None
    styleDnaDetails: StyleDnaDetailsPatch | None = None
    recommendationExclusions: RecommendationExclusionsPatch | None = None
    appearanceGoals: Optional[str] = Field(default=None, max_length=500, strict=True)
    dislikes: Optional[str] = Field(default=None, max_length=500)
    maintenancePreference: Optional[str] = Field(default=None, max_length=40)
    maxBudget: Optional[float] = Field(
        default=None, strict=True, allow_inf_nan=False, ge=0, le=1_000_000
    )
    settings: Optional[dict[str, Any]] = None

    @model_validator(mode="before")
    @classmethod
    def require_explicit_goal_operation(cls, value: Any) -> Any:
        if isinstance(value, dict):
            if "myPlanEdit" in value and value.get("expectedVersion") is None:
                raise ValueError("myPlanEdit requires expectedVersion")
            if "structuredGoals" in value:
                raise ValueError("structuredGoals is read-only; use structuredGoalEdit")
            if "structuredGoalEdit" in value and set(value) - {"structuredGoalEdit", "expectedVersion"}:
                raise ValueError("submit one explicit goal operation separately")
        return value

    @field_validator("appearanceGoals", mode="before")
    @classmethod
    def trim_appearance_goals(cls, value: Any) -> Any:
        return value.strip() if isinstance(value, str) else value
