"""D7 Trend Analysis API — `GET /v1/trends/analysis` (read-only).

Exposes the existing D6 Trend Intelligence Engine over the D5 observation
history. It adds no engine, no formula and no migration: it orchestrates
``AnalyzeTrends`` and maps its auditable result to a typed, versioned contract.

Honesty rules enforced here:

- Catalog/operational activity is labelled ``catalog_activity`` and never
  rendered as consumer demand. ``DEMAND_SIGNAL_AVAILABLE`` is False today, so
  ``demandTrendStatus`` is ``insufficient_evidence`` and nothing is published.
- Fixture-derived evidence is never published (D6 already excludes it).
- A candidate whose FFO projection fails the authoritative ``trend.schema.json``
  is fail-closed: excluded from ``publishedCandidates`` with an explicit reason.
- Missing metrics stay ``null``; they are never turned into zero.
- No internal database ids, raw provider payloads or credentials are returned.
- Read-only: no writes, no provider calls, no rate-limit changes (the limiter
  only guards credential endpoints).
"""

from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.api.deps import get_current_user_id, get_trend_repository
from app.api.errors import database_failure, validation
from app.api.rate_limit import ephemeral_rate_limit
from app.api.schemas.trend_analysis import (
    TrendAnalysisResponse,
    TrendCandidateSchema,
    TrendSignalSchema,
)
from app.api.schemas.trend_evaluation import (
    AvailabilityAdoptionSchema,
    ConceptResolutionSchema,
    EligibilitySchema,
    EphemeralTrendEvaluationRequestSchema,
    EvidenceAgreementSchema,
    FreshnessSchema,
    GeographicApplicabilitySchema,
    LifecycleSchema,
    PersonalRelevanceSchema,
    RepositoryStatusSchema,
    SeasonalApplicabilitySchema,
    SignalSeriesSchema,
    TrendEvaluationRequestSchema,
    TrendEvaluationResponseSchema,
    WindowMomentumSchema,
)
from app.application import trend_guidance as k14_service
from app.application.trends import AnalyzeTrends, TrendConfig
from app.infrastructure.db.repositories import (
    MediaAttentionRepositorySQL,
    SearchInterestRepositorySQL,
    UserStateRepositorySQL,
    WardrobeItemRepositorySQL,
)
from app.infrastructure.db.session import get_db
from app.data.ffo.validation import trend_errors
from app.domain.services.trends import (
    DEMAND_SIGNAL_AVAILABLE,
    STAGE_INSUFFICIENT,
    TrendCandidate,
    to_ffo_trend,
)

logger = logging.getLogger("fansivibe.trends")

router = APIRouter(prefix="/v1/trends", tags=["trends"])

# Documented window policy: a default of the last 30 days, and a hard cap so a
# single request can never scan an unbounded history.
DEFAULT_WINDOW_DAYS = 30
MAX_WINDOW_DAYS = 90

# Catalog/operational evidence is the only kind available today. This constant
# and ``DEMAND_SIGNAL_AVAILABLE`` are the two places that change when a demand
# provider is authorized.
EVIDENCE_TYPE_CATALOG = "catalog_activity"
REASON_SCHEMA_INVALID = "projection failed FFO trend schema validation"

_CONFIDENCE_INTERPRETATION = (
    "confidence is a documented 0..1 data-quality heuristic (observation "
    "volume, source coverage, freshness); it is NOT the probability that a "
    "trend is correct"
)
_LIMITATIONS = (
    "no authorized direct-demand provider is connected, so consumer-demand "
    "trends cannot be validated yet",
    "catalog growth, price changes and availability describe catalog "
    "activity, never consumer demand",
    "catalog activity stages are advisory catalog classification, not "
    "validated consumer-demand lifecycle stages",
    "synthetic fixtures may appear as labelled catalogue activity in test data and provide no evidence of customer demand",
    "missing metrics are omitted (null), never treated as zero",
    "confidence is a documented heuristic, not a probability",
)


def _resolve_window(
    window_start: Optional[datetime],
    window_end: Optional[datetime],
    *,
    now: datetime,
) -> tuple[datetime, datetime]:
    """Return a validated ``[start, end)`` window or a truthful 422."""
    if window_start is None and window_end is None:
        return now - timedelta(days=DEFAULT_WINDOW_DAYS), now
    if window_start is None or window_end is None:
        raise validation(
            [
                {
                    "field": "window",
                    "error": "provide both window_start and window_end, or neither",
                }
            ]
        )
    for field, value in (("window_start", window_start), ("window_end", window_end)):
        if value.tzinfo is None:
            raise validation(
                [{"field": field, "error": f"{field} must include a timezone offset"}]
            )
    if window_end <= window_start:
        raise validation(
            [{"field": "window_end", "error": "window_end must be after window_start"}]
        )
    if window_end - window_start > timedelta(days=MAX_WINDOW_DAYS):
        raise validation(
            [
                {
                    "field": "window",
                    "error": f"window must not exceed {MAX_WINDOW_DAYS} days",
                }
            ]
        )
    return window_start, window_end


def _candidate_schema(candidate: TrendCandidate) -> tuple[TrendCandidateSchema, bool]:
    """Map a D6 candidate to the wire contract; fail closed on schema failure."""
    projection = to_ffo_trend(candidate)  # None unless the candidate is publishable
    ffo_trend: Optional[dict] = None
    published = False
    reasons = list(candidate.reasons)
    if projection is not None:
        errors = trend_errors(projection)
        if errors:
            # The projection is internal, so only a stable reason string is
            # exposed; details stay in logs (never the raw payload).
            reasons.append(REASON_SCHEMA_INVALID)
            logger.warning("trend projection failed FFO schema: %s", "; ".join(errors))
        else:
            ffo_trend = projection
            published = True

    schema = TrendCandidateSchema(
        concept=candidate.concept,
        canonicalName=candidate.canonical_name,
        category=candidate.category,
        evidenceType=EVIDENCE_TYPE_CATALOG,
        catalogActivityStatus=candidate.stage,
        observationCount=candidate.observation_count,
        distinctProducts=candidate.distinct_products,
        distinctSources=candidate.distinct_sources,
        firstObservedAt=candidate.first_observed_at.isoformat(),
        lastObservedAt=candidate.last_observed_at.isoformat(),
        catalogGrowth=candidate.catalog_growth,
        priceChangeRatio=candidate.price_change_ratio,
        inStockRatio=candidate.in_stock_ratio,
        confidence=candidate.confidence,
        strength=candidate.strength,
        fixtureDerived=candidate.is_fixture,
        publishable=published,
        reasons=reasons,
        signals=[
            TrendSignalSchema(
                metric=s.name,
                kind=s.kind,
                available=s.available,
                value=s.value,
                unit=s.unit,
                detail=s.detail,
            )
            for s in candidate.signals
        ],
        ffoTrend=ffo_trend,
    )
    return schema, published


@router.get("/analysis", response_model=TrendAnalysisResponse)
def get_trend_analysis(
    window_start: Optional[datetime] = Query(default=None),
    window_end: Optional[datetime] = Query(default=None),
    user_id: UUID = Depends(get_current_user_id),
    repository=Depends(get_trend_repository),
) -> TrendAnalysisResponse:
    """Analyze catalog-observation evidence for one window (read-only)."""
    del user_id  # authentication is required; the evidence is system-wide
    now = datetime.now(timezone.utc)
    start, end = _resolve_window(window_start, window_end, now=now)

    try:
        analysis = AnalyzeTrends(repository=repository)(
            TrendConfig(window_start=start, window_end=end)
        )
    except SQLAlchemyError:
        raise database_failure()

    candidates: list[TrendCandidateSchema] = []
    published_candidates: list[TrendCandidateSchema] = []
    for candidate in analysis.candidates:
        schema, published = _candidate_schema(candidate)
        candidates.append(schema)
        if published:
            published_candidates.append(schema)

    return TrendAnalysisResponse(
        windowStart=start.isoformat(),
        windowEnd=end.isoformat(),
        generatedAt=now.isoformat(),
        demandTrendStatus=analysis.demand_trend_status,
        evidenceType=EVIDENCE_TYPE_CATALOG,
        catalogActivityStatus="observed" if analysis.candidates else "no_observations",
        directDemandAvailable=DEMAND_SIGNAL_AVAILABLE,
        sourceCoverage=analysis.source_coverage,
        observationCount=analysis.observation_count,
        insufficientEvidenceReason=(
            analysis.demand_insufficient_reason
            if analysis.demand_trend_status == STAGE_INSUFFICIENT
            else None
        ),
        confidenceInterpretation=_CONFIDENCE_INTERPRETATION,
        limitations=list(_LIMITATIONS),
        candidates=candidates,
        publishedCandidates=published_candidates,
    )


# ---------------------------------------------------------------------------
# K14.3 Dormant Versioned Trend Evaluation API (fail-closed by default)
# ---------------------------------------------------------------------------


def get_trend_evaluation_gate() -> Optional[k14_service.TrendEvaluationGate]:
    """Fail-closed by default: returns None -> 503 knowledge_unavailable.

    Production activation is reserved for K15. Only an explicit FastAPI
    dependency override in isolated internal tests may supply a gate.
    """
    return None


def get_search_interest_repository(db: Session = Depends(get_db)) -> SearchInterestRepositorySQL:
    return SearchInterestRepositorySQL(db)


def get_media_attention_repository(db: Session = Depends(get_db)) -> MediaAttentionRepositorySQL:
    return MediaAttentionRepositorySQL(db)


def get_trend_user_state_repository(db: Session = Depends(get_db)) -> UserStateRepositorySQL:
    return UserStateRepositorySQL(db)


def get_trend_wardrobe_repository(db: Session = Depends(get_db)) -> WardrobeItemRepositorySQL:
    return WardrobeItemRepositorySQL(db)


def _unavailable_evaluation(status: str = "knowledge_unavailable") -> TrendEvaluationResponseSchema:
    return TrendEvaluationResponseSchema(
        contractVersion=k14_service.CONTRACT_VERSION,
        resultType=k14_service.RESULT_TYPE,
        status=status,
        eligibility=EligibilitySchema(
            staticKnowledgeCustomerEligible=False,
            dynamicObservationsPresent=False,
            internalEvaluationComplete=False,
            customerEligible=False,
            releaseAuthorized=False,
            reasons=["k14_trend_evaluation_not_activated_in_production"],
        ),
        limitations=[
            "K14.3 trend evaluation is dormant and fail-closed until K15 production authorization.",
        ],
    )


def _to_evaluation_response(result: k14_service.TrendGuidanceResult) -> TrendEvaluationResponseSchema:
    ev = result.evaluation
    if ev is None:
        return TrendEvaluationResponseSchema(
            contractVersion=result.contract_version,
            resultType=k14_service.RESULT_TYPE,
            status="invalid_request",
            windowStart=result.window_start.isoformat(),
            windowEnd=result.window_end.isoformat(),
            evaluatedAt=result.evaluation_time.isoformat(),
            limitations=list(result.validation_errors or result.limitations),
        )

    return TrendEvaluationResponseSchema(
        contractVersion=result.contract_version,
        resultType=k14_service.RESULT_TYPE,
        status="internal_evaluation",
        evaluationVersion=ev.evaluation_version,
        policyStatus=ev.policy_status,
        windowStart=result.window_start.isoformat(),
        windowEnd=result.window_end.isoformat(),
        evaluatedAt=result.evaluation_time.isoformat(),
        conceptResolution=ConceptResolutionSchema(
            rawTerm=ev.concept_resolution.raw_term,
            classification=ev.concept_resolution.classification,
            canonicalIds=list(ev.concept_resolution.canonical_ids),
        ),
        signalAssessments=[
            SignalSeriesSchema(
                signalKind=s.signal_kind,
                unit=s.unit,
                isRelative=s.is_relative,
                aggregationInterval=s.aggregation_interval,
                geoScope=s.geo_scope,
                sources=list(s.sources),
                observationCount=s.observation_count,
                presentCount=s.present_count,
                missingCount=s.missing_count,
                explicitZeroCount=s.explicit_zero_count,
                latestValue=s.latest_value,
                latestObservedAt=s.latest_observed_at.isoformat() if s.latest_observed_at else None,
                meanValue=s.mean_value,
                growthRatio=s.growth_ratio,
                absoluteChange=s.absolute_change,
                growthStatus=s.growth_status,
                windowMomentum=[
                    WindowMomentumSchema(
                        windowName=w.window_name,
                        windowDays=w.window_days,
                        observationCount=w.observation_count,
                        presentCount=w.present_count,
                        direction=w.direction,
                        growthRatio=w.growth_ratio,
                        absoluteChange=w.absolute_change,
                        reason=w.reason,
                    )
                    for w in s.window_momentum
                ],
                accelerationState=s.acceleration_state,
                momentumDelta=s.momentum_delta,
                sustainedPeriods=s.sustained_periods,
                persistenceRatio=s.persistence_ratio,
                isTemporarySpike=s.is_temporary_spike,
                isDeclining=s.is_declining,
                isDemandClaim=s.is_demand_claim,
                nonImplicationNote=s.non_implication_note,
            )
            for s in ev.signal_assessments
        ],
        trendStrength=ev.trend_strength,
        lifecycle=LifecycleSchema(
            stage=ev.lifecycle.stage,
            d6Stage=ev.lifecycle.d6_stage,
            isTemporarySpike=ev.lifecycle.is_temporary_spike,
            sustainedPeriods=ev.lifecycle.sustained_periods,
            reasons=list(ev.lifecycle.reasons),
        ),
        freshness=FreshnessSchema(
            status=ev.freshness.status,
            freshestAgeHours=ev.freshness.freshest_age_hours,
            oldestAgeHours=ev.freshness.oldest_age_hours,
            referenceTimeSource=ev.freshness.reference_time_source,
            futureDatedExcluded=ev.freshness.future_dated_excluded,
            retrievalTimeIgnored=ev.freshness.retrieval_time_ignored,
        ),
        geographicApplicability=GeographicApplicabilitySchema(
            observedGeographies=list(ev.geographic_applicability.observed_geographies),
            requestedGeography=ev.geographic_applicability.requested_geography,
            status=ev.geographic_applicability.status,
            isRegionalOnly=ev.geographic_applicability.is_regional_only,
            note=ev.geographic_applicability.note,
        ),
        seasonalApplicability=SeasonalApplicabilitySchema(
            status=ev.seasonal_applicability.status,
            observedSeasons=list(ev.seasonal_applicability.observed_seasons),
            requestedSeason=ev.seasonal_applicability.requested_season,
        ),
        evidenceAgreement=EvidenceAgreementSchema(
            coverageCount=ev.evidence_agreement.coverage_count,
            distinctSources=ev.evidence_agreement.distinct_sources,
            independentUnderlyingSources=ev.evidence_agreement.independent_underlying_sources,
            agreementStatus=ev.evidence_agreement.agreement_status,
            disagreements=list(ev.evidence_agreement.disagreements),
            sufficiency=ev.evidence_agreement.sufficiency,
            confidence=ev.evidence_agreement.confidence,
            syntheticExcludedCount=ev.evidence_agreement.synthetic_excluded_count,
        ),
        availabilityAndAdoption=AvailabilityAdoptionSchema(
            marketAvailability=ev.availability_and_adoption.market_availability,
            observedAdoption=ev.availability_and_adoption.observed_adoption,
            demandSignalAvailable=ev.availability_and_adoption.demand_signal_available,
        ),
        personalRelevance=PersonalRelevanceSchema(
            relevanceStatus=ev.personal_relevance.relevance_status,
            practicalFeasibility=ev.personal_relevance.practical_feasibility,
            supportingReasons=list(ev.personal_relevance.supporting_reasons),
            hardExclusions=list(ev.personal_relevance.hard_exclusions),
            practicalConstraints=list(ev.personal_relevance.practical_constraints),
            wardrobeCompatibility=ev.personal_relevance.wardrobe_compatibility,
            appearanceCompatibility=ev.personal_relevance.appearance_compatibility,
            styleAdaptationNotes=list(ev.personal_relevance.style_adaptation_notes),
            missingInformation=list(ev.personal_relevance.missing_information),
            userModelConsumption=[dict(x) for x in ev.personal_relevance.user_model_consumption],
        ),
        repositoryStatuses=[
            RepositoryStatusSchema(
                sourceName=r.source_name,
                status=r.status,
                observationCount=r.observation_count,
                syntheticCount=r.synthetic_count,
                detail=r.detail,
            )
            for r in result.repository_statuses
        ],
        provenanceClasses=list(result.provenance_classes),
        personalContextSource=result.personal_context_source,
        eligibility=EligibilitySchema(
            staticKnowledgeCustomerEligible=ev.eligibility.static_knowledge_customer_eligible,
            dynamicObservationsPresent=ev.eligibility.dynamic_observations_present,
            internalEvaluationComplete=ev.eligibility.internal_evaluation_complete,
            customerEligible=result.customer_eligible,
            releaseAuthorized=result.release_authorized,
            reasons=list(ev.eligibility.reasons),
        ),
        knowledgeRefs=[dict(r) for r in ev.knowledge_refs],
        unknownInformation=list(ev.unknown_information),
        limitations=list(result.limitations),
    )


def _run_evaluation(
    *,
    body: TrendEvaluationRequestSchema,
    owner_id: Optional[UUID],
    ephemeral_prefs: Optional[k14_service.EphemeralTrendPreferences],
    trend_repo: Any,
    search_repo: Any,
    media_repo: Any,
    user_state_repo: Any,
    wardrobe_repo: Any,
    gate: k14_service.TrendEvaluationGate,
) -> TrendEvaluationResponseSchema:
    req = k14_service.TrendEvaluationRequest(
        concept_query=body.conceptQuery,
        requested_geography=body.requestedGeography,
        requested_season=body.requestedSeason,
        occasion=body.occasion,
        window_start=body.windowStart,
        window_end=body.windowEnd,
        window_days=body.windowDays,
        include_personal_relevance=body.includePersonalRelevance,
        ephemeral_preferences=ephemeral_prefs,
    )
    result = k14_service.evaluate_trend_guidance(
        req,
        trend_repository=trend_repo,
        search_interest_repository=search_repo,
        media_attention_repository=media_repo,
        user_state_repository=user_state_repo,
        wardrobe_repository=wardrobe_repo,
        owner_id=owner_id,
        gate=gate,
    )
    if result.validation_errors:
        raise validation([{"field": "request", "error": e} for e in result.validation_errors])
    return _to_evaluation_response(result)


@router.post(
    "/evaluation/v1",
    response_model=TrendEvaluationResponseSchema,
    responses={503: {"model": TrendEvaluationResponseSchema}},
)
def evaluate_trend_owner(
    body: TrendEvaluationRequestSchema,
    response: Response,
    user_id: UUID = Depends(get_current_user_id),
    trend_repo=Depends(get_trend_repository),
    search_repo=Depends(get_search_interest_repository),
    media_repo=Depends(get_media_attention_repository),
    user_state_repo=Depends(get_trend_user_state_repository),
    wardrobe_repo=Depends(get_trend_wardrobe_repository),
    gate: Optional[k14_service.TrendEvaluationGate] = Depends(get_trend_evaluation_gate),
) -> TrendEvaluationResponseSchema:
    """Authenticated owner trend evaluation (dormant, fail-closed by default)."""
    if gate is None or not gate.allow_internal_evaluation:
        response.status_code = 503
        return _unavailable_evaluation()
    return _run_evaluation(
        body=body,
        owner_id=user_id,
        ephemeral_prefs=None,
        trend_repo=trend_repo,
        search_repo=search_repo,
        media_repo=media_repo,
        user_state_repo=user_state_repo,
        wardrobe_repo=wardrobe_repo,
        gate=gate,
    )


@router.post(
    "/evaluation/v1/ephemeral",
    response_model=TrendEvaluationResponseSchema,
    responses={503: {"model": TrendEvaluationResponseSchema}},
    dependencies=[Depends(ephemeral_rate_limit)],
)
def evaluate_trend_ephemeral(
    body: EphemeralTrendEvaluationRequestSchema,
    response: Response,
    trend_repo=Depends(get_trend_repository),
    search_repo=Depends(get_search_interest_repository),
    media_repo=Depends(get_media_attention_repository),
    gate: Optional[k14_service.TrendEvaluationGate] = Depends(get_trend_evaluation_gate),
) -> TrendEvaluationResponseSchema:
    """Guest ephemeral trend evaluation (dormant, fail-closed by default, no persistence)."""
    if gate is None or not gate.allow_internal_evaluation:
        response.status_code = 503
        return _unavailable_evaluation()
    ephemeral_prefs = None
    if body.ephemeralPreferences is not None:
        ep = body.ephemeralPreferences
        ephemeral_prefs = k14_service.EphemeralTrendPreferences(
            preferred_categories=ep.preferredCategories,
            excluded_categories=ep.excludedCategories,
            preferred_aesthetics=ep.preferredAesthetics,
            disliked_aesthetics=ep.dislikedAesthetics,
            preferred_colors=ep.preferredColors,
            disliked_colors=ep.dislikedColors,
            max_budget=ep.maxBudget,
            budget_currency=ep.budgetCurrency,
            occasion=ep.occasion,
        )
    return _run_evaluation(
        body=body,
        owner_id=None,
        ephemeral_prefs=ephemeral_prefs,
        trend_repo=trend_repo,
        search_repo=search_repo,
        media_repo=media_repo,
        user_state_repo=None,
        wardrobe_repo=None,
        gate=gate,
    )
