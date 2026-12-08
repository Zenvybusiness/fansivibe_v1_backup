"""Wire schemas for the K14.3 Unified Trend Evaluation API.

CamelCase keys (API-19), strict extra="forbid" input validation so ordinary
requests cannot supply owner identifiers, synthetic evidence, evaluation policy
overrides, or release authorization.
"""

from __future__ import annotations

from datetime import datetime
from typing import Annotated, Any, Optional

from pydantic import BaseModel, ConfigDict, Field, StrictBool, StringConstraints


class _StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


_ShortText = Annotated[str, StringConstraints(strict=True, min_length=1, max_length=64)]
_ConceptText = Annotated[str, StringConstraints(strict=True, min_length=1, max_length=120)]
_ShortList = Annotated[tuple[_ShortText, ...], Field(max_length=12)]


class EphemeralTrendPreferencesSchema(_StrictModel):
    preferredCategories: _ShortList = ()
    excludedCategories: _ShortList = ()
    preferredAesthetics: _ShortList = ()
    dislikedAesthetics: _ShortList = ()
    preferredColors: _ShortList = ()
    dislikedColors: _ShortList = ()
    maxBudget: Optional[Annotated[float, Field(strict=True, ge=0.0, allow_inf_nan=False)]] = None
    budgetCurrency: Optional[Annotated[str, StringConstraints(strict=True, min_length=3, max_length=8)]] = None
    occasion: Optional[_ShortText] = None


class TrendEvaluationRequestSchema(_StrictModel):
    conceptQuery: _ConceptText
    requestedGeography: Optional[Annotated[str, StringConstraints(strict=True, min_length=2, max_length=32)]] = None
    requestedSeason: Optional[Annotated[str, StringConstraints(strict=True, min_length=2, max_length=32)]] = None
    occasion: Optional[_ShortText] = None
    windowStart: Optional[datetime] = None
    windowEnd: Optional[datetime] = None
    windowDays: Annotated[int, Field(strict=True, ge=1, le=90)] = 30
    includePersonalRelevance: StrictBool = True


class EphemeralTrendEvaluationRequestSchema(TrendEvaluationRequestSchema):
    ephemeralPreferences: Optional[EphemeralTrendPreferencesSchema] = None


class ConceptResolutionSchema(BaseModel):
    rawTerm: str
    classification: str
    canonicalIds: list[str]


class WindowMomentumSchema(BaseModel):
    windowName: str
    windowDays: int
    observationCount: int
    presentCount: int
    direction: str
    growthRatio: Optional[float] = None
    absoluteChange: Optional[float] = None
    reason: Optional[str] = None


class SignalSeriesSchema(BaseModel):
    signalKind: str
    unit: str
    isRelative: bool
    aggregationInterval: str
    geoScope: str
    sources: list[str]
    observationCount: int
    presentCount: int
    missingCount: int
    explicitZeroCount: int
    latestValue: Optional[float] = None
    latestObservedAt: Optional[str] = None
    meanValue: Optional[float] = None
    growthRatio: Optional[float] = None
    absoluteChange: Optional[float] = None
    growthStatus: str
    windowMomentum: list[WindowMomentumSchema]
    accelerationState: str
    momentumDelta: Optional[float] = None
    sustainedPeriods: int
    persistenceRatio: Optional[float] = None
    isTemporarySpike: bool
    isDeclining: bool
    isDemandClaim: bool
    nonImplicationNote: str


class LifecycleSchema(BaseModel):
    stage: str
    d6Stage: str
    isTemporarySpike: bool
    sustainedPeriods: int
    reasons: list[str]


class FreshnessSchema(BaseModel):
    status: str
    freshestAgeHours: Optional[float] = None
    oldestAgeHours: Optional[float] = None
    referenceTimeSource: str
    futureDatedExcluded: int
    retrievalTimeIgnored: bool


class GeographicApplicabilitySchema(BaseModel):
    observedGeographies: list[str]
    requestedGeography: Optional[str] = None
    status: str
    isRegionalOnly: bool
    note: str


class SeasonalApplicabilitySchema(BaseModel):
    status: str
    observedSeasons: list[str]
    requestedSeason: Optional[str] = None


class EvidenceAgreementSchema(BaseModel):
    coverageCount: int
    distinctSources: int
    independentUnderlyingSources: int
    agreementStatus: str
    disagreements: list[str]
    sufficiency: str
    confidence: float
    syntheticExcludedCount: int


class AvailabilityAdoptionSchema(BaseModel):
    marketAvailability: str
    observedAdoption: str
    demandSignalAvailable: bool


class PersonalRelevanceSchema(BaseModel):
    relevanceStatus: str
    practicalFeasibility: str
    supportingReasons: list[str]
    hardExclusions: list[str]
    practicalConstraints: list[str]
    wardrobeCompatibility: str
    appearanceCompatibility: str
    styleAdaptationNotes: list[str]
    missingInformation: list[str]
    userModelConsumption: list[dict[str, str]]


class RepositoryStatusSchema(BaseModel):
    sourceName: str
    status: str
    observationCount: int
    syntheticCount: int
    detail: Optional[str] = None


class EligibilitySchema(BaseModel):
    staticKnowledgeCustomerEligible: bool
    dynamicObservationsPresent: bool
    internalEvaluationComplete: bool
    customerEligible: bool
    releaseAuthorized: bool
    reasons: list[str]


class TrendEvaluationResponseSchema(BaseModel):
    contractVersion: str
    resultType: str
    status: str
    evaluationVersion: Optional[str] = None
    policyStatus: Optional[str] = None
    windowStart: Optional[str] = None
    windowEnd: Optional[str] = None
    evaluatedAt: Optional[str] = None
    conceptResolution: Optional[ConceptResolutionSchema] = None
    signalAssessments: list[SignalSeriesSchema] = []
    trendStrength: Optional[float] = None
    lifecycle: Optional[LifecycleSchema] = None
    freshness: Optional[FreshnessSchema] = None
    geographicApplicability: Optional[GeographicApplicabilitySchema] = None
    seasonalApplicability: Optional[SeasonalApplicabilitySchema] = None
    evidenceAgreement: Optional[EvidenceAgreementSchema] = None
    availabilityAndAdoption: Optional[AvailabilityAdoptionSchema] = None
    personalRelevance: Optional[PersonalRelevanceSchema] = None
    repositoryStatuses: list[RepositoryStatusSchema] = []
    provenanceClasses: list[str] = []
    personalContextSource: Optional[str] = None
    eligibility: Optional[EligibilitySchema] = None
    knowledgeRefs: list[dict[str, Any]] = []
    unknownInformation: list[str] = []
    limitations: list[str] = []
