"""Internal K14.2 specialized trend evaluation and personal relevance intelligence.

Converts K14.1 structured trending knowledge, D6/D9B/M14 observation contracts,
canonical concept resolution, and evidence semantics into a deterministic,
explainable, evidence-aware specialized trend evaluation capability.

Architectural boundaries (DEC-038):
- D6/D7 discipline remains authoritative for trend signal semantics and
  evidence eligibility. ``DEMAND_SIGNAL_AVAILABLE`` remains ``False``.
- M14 (``app.trending``) remains subordinate; no third independent trend engine
  is created.
- Pure Python, deterministic, zero network calls, zero database writes, zero
  User Model mutations, and no internal wall-clock reads (caller supplies
  ``evaluation_time``).
- Provisional internal evaluation policies are explicitly marked as
  ``provisional_internal`` and kept distinct from approved production policies.
- Customer publication eligibility and release authorization remain ``False``
  (production activation is reserved for K15).
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
import math
from typing import Any, Optional

from app.data.ffo import corpus, trend_access
from app.domain.owner_context import OwnerContext
from app.domain.ports.repositories import SearchInterestEvidence
from app.domain.services.media_attention import MediaAttentionEvidence
from app.domain.services.search_interest import (
    AGGREGATION_INTERVALS,
    GEO_TYPE_COUNTRY,
    GEO_TYPE_REGION,
    GEO_TYPE_WORLDWIDE,
    STATUS_INVALID,
    STATUS_MISSING,
    STATUS_PRESENT,
    STATUS_SUPPRESSED,
    SearchInterestObservation,
)
from app.domain.services.trends import (
    ACTUAL_WEAR,
    CATALOG_OPERATIONAL,
    DEMAND_KINDS,
    DEMAND_SIGNAL_AVAILABLE,
    DIRECT_DEMAND,
    ENGAGEMENT,
    INDIVIDUAL_PREFERENCE,
    OBSERVED_ADOPTION,
    SEARCH_INTEREST,
    SIGNAL_KINDS,
    STAGE_DECLINING,
    STAGE_FLAT,
    STAGE_INSUFFICIENT,
    STAGE_RISING,
    SUPPORTING,
    WARDROBE_OWNERSHIP,
    ObservationEvidence,
)
from app.domain.style_preferences import ExplicitStylePreferences
from app.trending.domain import TrendSignal, is_synthetic_signal

EVALUATION_VERSION = "k14.2.v1"
POLICY_STATUS_PROVISIONAL = "provisional_internal"

# Lifecycle vocabulary: reuses D6/FFO stages + K14.1/K14.2 emerging/established
LIFECYCLE_EMERGING = "emerging"
LIFECYCLE_RISING = STAGE_RISING
LIFECYCLE_ESTABLISHED = "established"
LIFECYCLE_PLATEAU = STAGE_FLAT
LIFECYCLE_DECLINING = STAGE_DECLINING
LIFECYCLE_INSUFFICIENT = STAGE_INSUFFICIENT

# Non-implication notices per signal kind
SIGNAL_NON_IMPLICATION_NOTES: dict[str, str] = {
    CATALOG_OPERATIONAL: "Catalog/operational activity reflects supply or listing state, never consumer demand.",
    "media_attention": "Media attention reflects creator/editorial coverage, never verified consumer demand.",
    SEARCH_INTEREST: "Search interest is a relative query index, never absolute volume, sales, or purchase intent.",
    ENGAGEMENT: "Engagement reflects interaction with content or items, never confirmed purchase or adoption.",
    OBSERVED_ADOPTION: "Observed adoption reflects worn/observed prevalence in a sample, not universal demand.",
    INDIVIDUAL_PREFERENCE: "Individual preference is personal taste evidence, never a market-level trend.",
    WARDROBE_OWNERSHIP: "Wardrobe ownership reflects existing possession, never current market demand.",
    ACTUAL_WEAR: "Actual wear reflects personal usage, never market-level popularity.",
    SUPPORTING: "Supporting coverage reflects source count, not standalone demand.",
    DIRECT_DEMAND: "Direct demand requires an authorized, verified demand source (currently unavailable).",
}


@dataclass(frozen=True)
class TrendEvaluationPolicy:
    """Explicit, testable provisional evaluation policy.

    All thresholds here are provisional internal heuristics — NOT empirically
    validated or approved production policy.
    """

    policy_status: str = POLICY_STATUS_PROVISIONAL
    short_window_days: int = 7
    medium_window_days: int = 30
    longer_window_days: int = 90
    min_observations_for_trend: int = 3
    min_periods_for_growth: int = 2
    min_periods_for_momentum_delta: int = 3
    min_sustained_periods: int = 2
    growth_rising_threshold: float = 0.10
    growth_declining_threshold: float = -0.10
    acceleration_threshold: float = 0.05
    spike_ratio_threshold: float = 0.50
    min_independent_sources: int = 2
    fresh_hours_by_kind: Mapping[str, float] = field(
        default_factory=lambda: {
            CATALOG_OPERATIONAL: 24.0,
            SEARCH_INTEREST: 48.0,
            "media_attention": 48.0,
            ENGAGEMENT: 48.0,
            OBSERVED_ADOPTION: 72.0,
        }
    )
    stale_hours_by_kind: Mapping[str, float] = field(
        default_factory=lambda: {
            CATALOG_OPERATIONAL: 168.0,
            SEARCH_INTEREST: 168.0,
            "media_attention": 168.0,
            ENGAGEMENT: 168.0,
            OBSERVED_ADOPTION: 336.0,
        }
    )
    default_fresh_hours: float = 48.0
    default_stale_hours: float = 168.0


DEFAULT_PROVISIONAL_POLICY = TrendEvaluationPolicy()


@dataclass(frozen=True)
class TrendObservationInput:
    """Normalized input record for K14.2 evaluation (internal contract)."""

    term: str
    source: str
    signal_kind: str
    observed_at: datetime
    period_start: Optional[datetime] = None
    period_end: Optional[datetime] = None
    aggregation_interval: str = "window"
    unit: str = "count"
    value: Optional[float] = None
    value_status: str = STATUS_PRESENT
    is_relative: bool = False
    geo_scope: str = "unknown"
    geo_scope_type: str = "unknown"
    retrieved_at: Optional[datetime] = None
    underlying_source: Optional[str] = None
    source_identifier: Optional[str] = None
    synthetic: bool = False
    season: Optional[str] = None
    entity_kind: Optional[str] = None
    metadata: Mapping[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class PreparedObservation:
    """Validated, concept-resolved, comparability-tagged observation."""

    raw_term: str
    resolution: trend_access.TrendSubjectResolution
    canonical_key: str
    source: str
    underlying_source: str
    source_identifier: str
    signal_kind: str
    unit: str
    is_relative: bool
    aggregation_interval: str
    period_start: datetime
    period_end: datetime
    observed_at: datetime
    retrieved_at: Optional[datetime]
    geo_scope: str
    geo_scope_type: str
    value: Optional[float]
    value_status: str  # present | missing | suppressed | invalid
    synthetic: bool
    season: Optional[str]
    is_valid: bool
    is_future_dated: bool
    validation_errors: tuple[str, ...] = ()


@dataclass(frozen=True)
class ObservationPreparationReport:
    """Deterministic preparation output with deduplication and rejection counts."""

    prepared: tuple[PreparedObservation, ...]
    rejected: tuple[PreparedObservation, ...]
    duplicate_count: int
    future_dated_count: int
    synthetic_count: int


def _norm_str(value: object, default: str = "") -> str:
    if isinstance(value, str):
        cleaned = value.strip()
        return cleaned if cleaned else default
    return default


def _is_aware_dt(dt: object) -> bool:
    return isinstance(dt, datetime) and dt.tzinfo is not None and dt.utcoffset() is not None


def _coerce_input(obs: Any) -> TrendObservationInput:
    """Adapt existing D6/D9B/M14 observation records into TrendObservationInput."""
    if isinstance(obs, TrendObservationInput):
        return obs
    if isinstance(obs, SearchInterestObservation):
        return TrendObservationInput(
            term=obs.query_display or obs.query_key,
            source=obs.source,
            signal_kind=SEARCH_INTEREST,
            observed_at=obs.source_timestamp or obs.period_end,
            period_start=obs.period_start,
            period_end=obs.period_end,
            aggregation_interval=obs.aggregation_interval,
            unit=obs.value_scale or "relative_index",
            value=obs.value,
            value_status=obs.value_status,
            is_relative=obs.is_relative,
            geo_scope=obs.geo_scope or "unknown",
            geo_scope_type=obs.geo_scope_type or "unknown",
            underlying_source=obs.source,
            source_identifier=f"{obs.query_kind}:{obs.query_key}",
            synthetic=obs.synthetic,
        )
    if isinstance(obs, SearchInterestEvidence):
        return TrendObservationInput(
            term=obs.query_display or obs.query_key,
            source=obs.source,
            signal_kind=SEARCH_INTEREST,
            observed_at=obs.source_timestamp or obs.period_end,
            retrieved_at=obs.observed_at,
            period_start=obs.period_start,
            period_end=obs.period_end,
            aggregation_interval=obs.aggregation_interval,
            unit=obs.value_scale or "relative_index",
            value=obs.value,
            value_status=obs.value_status,
            is_relative=obs.is_relative,
            geo_scope=obs.geo_scope or "unknown",
            geo_scope_type=obs.geo_scope_type or "unknown",
            underlying_source=obs.source,
            source_identifier=f"{obs.query_kind}:{obs.query_key}",
            synthetic=obs.synthetic,
        )
    if isinstance(obs, MediaAttentionEvidence):
        return TrendObservationInput(
            term=obs.query_display or obs.query_key,
            source=obs.source,
            signal_kind="media_attention",
            observed_at=obs.source_timestamp or obs.period_end,
            retrieved_at=obs.observed_at,
            period_start=obs.period_start,
            period_end=obs.period_end,
            aggregation_interval=obs.aggregation_interval,
            unit=obs.value_scale or "count",
            value=obs.value,
            value_status=obs.value_status,
            is_relative=False,
            geo_scope=obs.geo_scope or "unknown",
            geo_scope_type=obs.geo_scope_type or "unknown",
            underlying_source=obs.source,
            source_identifier=f"{obs.query_kind}:{obs.query_key}:{obs.observation_id}",
            synthetic=obs.synthetic,
        )
    if isinstance(obs, TrendSignal):
        meta = obs.metadata or {}
        val = obs.growth if obs.growth is not None else obs.volume
        unit = "growth_ratio" if obs.growth is not None else ("volume" if obs.volume is not None else "unknown")
        status = STATUS_PRESENT if val is not None else STATUS_MISSING
        return TrendObservationInput(
            term=obs.observed_term,
            source=obs.source,
            signal_kind=str(meta.get("signal_kind") or SUPPORTING),
            observed_at=obs.observed_at,
            period_start=obs.observed_at,
            period_end=obs.observed_at,
            aggregation_interval=str(meta.get("aggregation_interval") or "instant"),
            unit=str(meta.get("unit") or unit),
            value=val,
            value_status=status,
            is_relative=bool(meta.get("is_relative", False)),
            geo_scope=obs.region or "unknown",
            geo_scope_type=GEO_TYPE_COUNTRY if obs.region and obs.region.lower() not in {"unknown", "global", "worldwide"} else (
                GEO_TYPE_WORLDWIDE if obs.region and obs.region.lower() in {"global", "worldwide"} else "unknown"
            ),
            underlying_source=str(meta.get("underlying_source") or obs.source),
            source_identifier=obs.source_identifier,
            synthetic=is_synthetic_signal(obs),
            season=meta.get("season"),
            metadata=meta,
        )
    if isinstance(obs, ObservationEvidence):
        return TrendObservationInput(
            term=obs.category or "",
            source=obs.source,
            signal_kind=CATALOG_OPERATIONAL,
            observed_at=obs.observed_at,
            period_start=obs.observed_at,
            period_end=obs.observed_at,
            aggregation_interval="instant",
            unit="presence",
            value=1.0,
            value_status=STATUS_PRESENT,
            is_relative=False,
            geo_scope="unknown",
            geo_scope_type="unknown",
            underlying_source=obs.source,
            source_identifier=str(obs.product_id),
            synthetic=obs.is_fixture,
        )
    raise TypeError(f"Unsupported observation type: {type(obs).__name__}")


def prepare_observations(
    raw_observations: Sequence[Any],
    *,
    index: dict,
    evaluation_time: datetime,
) -> ObservationPreparationReport:
    """Deterministically normalize, validate, resolve, and deduplicate observations."""
    if not _is_aware_dt(evaluation_time):
        raise ValueError("evaluation_time must be timezone-aware")

    prepared_list: list[PreparedObservation] = []
    rejected_list: list[PreparedObservation] = []
    seen_keys: set[tuple[Any, ...]] = set()
    duplicate_count = 0
    future_dated_count = 0
    synthetic_count = 0

    for raw in raw_observations:
        item = _coerce_input(raw)
        errors: list[str] = []

        term = _norm_str(item.term)
        if not term:
            errors.append("missing_term")

        resolution = (
            trend_access.resolve_trend_subject(index, term, entity_kind=item.entity_kind)
            if term
            else trend_access.TrendSubjectResolution(raw_term="", classification="unresolved", canonical_ids=())
        )
        if resolution.classification in {"exact", "alias"} and len(resolution.canonical_ids) == 1:
            canonical_key = resolution.canonical_ids[0]
        elif resolution.classification == "related" and resolution.canonical_ids:
            canonical_key = f"related:{resolution.canonical_ids[0]}"
        elif resolution.classification == "ambiguous":
            canonical_key = f"ambiguous:{term.lower()}"
        else:
            canonical_key = f"unresolved:{term.lower()}" if term else "unresolved:"

        source = _norm_str(item.source, "unknown")
        underlying = _norm_str(item.underlying_source, source)
        source_id = _norm_str(item.source_identifier)
        signal_kind = _norm_str(item.signal_kind)
        if signal_kind not in SIGNAL_KINDS:
            errors.append(f"invalid_signal_kind:{signal_kind or 'empty'}")

        if not _is_aware_dt(item.observed_at):
            errors.append("invalid_or_naive_observed_at")
            obs_at = evaluation_time
        else:
            obs_at = item.observed_at

        p_start = item.period_start if item.period_start is not None else obs_at
        p_end = item.period_end if item.period_end is not None else obs_at
        if not _is_aware_dt(p_start) or not _is_aware_dt(p_end):
            errors.append("invalid_or_naive_period")
            p_start = obs_at
            p_end = obs_at
        elif p_end < p_start:
            errors.append("period_end_before_period_start")

        is_future_dated = _is_aware_dt(obs_at) and obs_at > evaluation_time
        if is_future_dated:
            errors.append("future_dated_observation")
            future_dated_count += 1

        val_status = _norm_str(item.value_status, STATUS_MISSING).lower()
        if val_status not in (STATUS_PRESENT, STATUS_MISSING, STATUS_SUPPRESSED, STATUS_INVALID):
            errors.append(f"unknown_value_status:{val_status}")
            val_status = STATUS_INVALID

        val = item.value
        if val_status == STATUS_PRESENT:
            if val is None or isinstance(val, bool) or not isinstance(val, (int, float)):
                errors.append("present_status_without_numeric_value")
                val = None
                val_status = STATUS_INVALID
            elif not math.isfinite(float(val)):
                errors.append("non_finite_value")
                val = None
                val_status = STATUS_INVALID
            else:
                val = float(val)
        else:
            # Missing / suppressed / invalid must never become 0.0
            if val is not None and (isinstance(val, bool) or not isinstance(val, (int, float)) or not math.isfinite(float(val))):
                errors.append("non_finite_value")
            val = None

        unit = _norm_str(item.unit, "unknown")
        interval = _norm_str(item.aggregation_interval, "unknown")
        geo = _norm_str(item.geo_scope, "unknown")
        geo_type = _norm_str(item.geo_scope_type, "unknown")
        if geo.lower() in {"", "unknown", "none", "n/a"}:
            geo = "unknown"
            geo_type = "unknown"
        elif geo.lower() in {"global", "worldwide"}:
            geo_type = GEO_TYPE_WORLDWIDE

        if item.synthetic:
            synthetic_count += 1

        is_valid = len(errors) == 0
        prep = PreparedObservation(
            raw_term=term,
            resolution=resolution,
            canonical_key=canonical_key,
            source=source,
            underlying_source=underlying,
            source_identifier=source_id,
            signal_kind=signal_kind,
            unit=unit,
            is_relative=bool(item.is_relative),
            aggregation_interval=interval,
            period_start=p_start,
            period_end=p_end,
            observed_at=obs_at,
            retrieved_at=item.retrieved_at if _is_aware_dt(item.retrieved_at) else None,
            geo_scope=geo,
            geo_scope_type=geo_type,
            value=val,
            value_status=val_status,
            synthetic=bool(item.synthetic),
            season=_norm_str(item.season) or None,
            is_valid=is_valid,
            is_future_dated=is_future_dated,
            validation_errors=tuple(errors),
        )

        if not is_valid:
            rejected_list.append(prep)
            continue

        dedup_key = (
            prep.canonical_key,
            prep.source,
            prep.signal_kind,
            prep.unit,
            prep.geo_scope.lower(),
            prep.aggregation_interval,
            prep.period_start,
            prep.period_end,
            prep.observed_at,
            prep.source_identifier,
        )
        if dedup_key in seen_keys:
            duplicate_count += 1
            continue
        seen_keys.add(dedup_key)
        prepared_list.append(prep)

    # Sort deterministically (handles out-of-order inputs)
    prepared_list.sort(
        key=lambda o: (
            o.period_start,
            o.period_end,
            o.observed_at,
            o.source,
            o.underlying_source,
            o.source_identifier,
        )
    )
    return ObservationPreparationReport(
        prepared=tuple(prepared_list),
        rejected=tuple(rejected_list),
        duplicate_count=duplicate_count,
        future_dated_count=future_dated_count,
        synthetic_count=synthetic_count,
    )


# --- Implementation B: Multi-window popularity, growth, and momentum --------


@dataclass(frozen=True)
class WindowMomentum:
    """Momentum summary for one explicit evaluation window."""

    window_name: str
    window_days: int
    observation_count: int
    present_count: int
    direction: str  # rising | flat | declining | insufficient_data
    growth_ratio: Optional[float]
    absolute_change: Optional[float]
    reason: Optional[str] = None


@dataclass(frozen=True)
class ComparableSeriesEvaluation:
    """Evaluation of one comparable (signal_kind, unit, interval, geo) series."""

    signal_kind: str
    unit: str
    is_relative: bool
    aggregation_interval: str
    geo_scope: str
    observation_count: int
    present_count: int
    missing_count: int
    explicit_zero_count: int
    latest_value: Optional[float]
    latest_observed_at: Optional[datetime]
    mean_value: Optional[float]
    growth_ratio: Optional[float]
    absolute_change: Optional[float]
    growth_status: str  # computed | zero_baseline | insufficient_history
    window_momentum: tuple[WindowMomentum, ...]
    acceleration_state: str  # accelerating | decelerating | steady | unknown
    momentum_delta: Optional[float]
    sustained_periods: int
    persistence_ratio: Optional[float]
    is_temporary_spike: bool
    is_declining: bool
    is_demand_claim: bool
    non_implication_note: str
    sources: tuple[str, ...] = ()


def _classify_direction(growth_ratio: Optional[float], abs_change: Optional[float], policy: TrendEvaluationPolicy) -> str:
    if growth_ratio is not None:
        if growth_ratio > policy.growth_rising_threshold:
            return STAGE_RISING
        if growth_ratio < policy.growth_declining_threshold:
            return STAGE_DECLINING
        return STAGE_FLAT
    if abs_change is not None:
        if abs_change > 0:
            return STAGE_RISING
        if abs_change < 0:
            return STAGE_DECLINING
        return STAGE_FLAT
    return "insufficient_data"


def _compute_window_momentum(
    present_obs: Sequence[PreparedObservation],
    *,
    window_name: str,
    window_days: int,
    evaluation_time: datetime,
    policy: TrendEvaluationPolicy,
) -> WindowMomentum:
    cutoff = evaluation_time - timedelta(days=window_days)
    in_window = [o for o in present_obs if o.observed_at >= cutoff]
    if len(in_window) < policy.min_periods_for_growth:
        return WindowMomentum(
            window_name=window_name,
            window_days=window_days,
            observation_count=len(in_window),
            present_count=len(in_window),
            direction="insufficient_data",
            growth_ratio=None,
            absolute_change=None,
            reason="insufficient_history",
        )
    first_val = in_window[0].value
    last_val = in_window[-1].value
    assert first_val is not None and last_val is not None
    abs_change = round(last_val - first_val, 6)
    if first_val == 0.0:
        return WindowMomentum(
            window_name=window_name,
            window_days=window_days,
            observation_count=len(in_window),
            present_count=len(in_window),
            direction=_classify_direction(None, abs_change, policy),
            growth_ratio=None,
            absolute_change=abs_change,
            reason="zero_baseline_cannot_divide",
        )
    growth = round((last_val - first_val) / abs(first_val), 6)
    return WindowMomentum(
        window_name=window_name,
        window_days=window_days,
        observation_count=len(in_window),
        present_count=len(in_window),
        direction=_classify_direction(growth, abs_change, policy),
        growth_ratio=growth,
        absolute_change=abs_change,
        reason=None,
    )


def evaluate_comparable_series(
    observations: Sequence[PreparedObservation],
    *,
    evaluation_time: datetime,
    policy: TrendEvaluationPolicy = DEFAULT_PROVISIONAL_POLICY,
) -> tuple[ComparableSeriesEvaluation, ...]:
    """Partition prepared observations into comparable series and evaluate each.

    Independently normalized relative series (``is_relative=True`` or
    ``search_interest``) are partitioned per ``(source, underlying_source)``
    so two providers on a 0-100 scale are never averaged together.
    """
    groups: dict[tuple[Any, ...], list[PreparedObservation]] = {}
    for obs in observations:
        is_rel = bool(obs.is_relative or obs.signal_kind == SEARCH_INTEREST)
        source_key = (obs.source.lower(), obs.underlying_source.lower()) if is_rel else ("*", "*")
        key = (
            obs.signal_kind,
            obs.unit,
            obs.aggregation_interval,
            obs.geo_scope.lower(),
            is_rel,
            source_key[0],
            source_key[1],
        )
        groups.setdefault(key, []).append(obs)

    results: list[ComparableSeriesEvaluation] = []
    for key in sorted(groups):
        series = sorted(groups[key], key=lambda o: (o.period_start, o.observed_at, o.source))
        signal_kind, unit, interval, _, is_relative, _, _ = key
        geo_scope = series[-1].geo_scope
        sources = tuple(sorted({o.source for o in series}))

        present = [o for o in series if o.value_status == STATUS_PRESENT and o.value is not None]
        missing_count = sum(1 for o in series if o.value_status != STATUS_PRESENT)
        explicit_zero_count = sum(1 for o in present if o.value == 0.0)

        latest_value = present[-1].value if present else None
        latest_observed_at = present[-1].observed_at if present else series[-1].observed_at
        mean_value = round(sum(o.value for o in present if o.value is not None) / len(present), 6) if present else None

        # Aggregate present observations by period (period_start, period_end) so
        # multiple sources in the same period don't distort period-to-period growth.
        period_buckets: dict[tuple[datetime, datetime], list[float]] = {}
        for o in present:
            assert o.value is not None
            period_buckets.setdefault((o.period_start, o.period_end), []).append(o.value)
        period_points: list[tuple[datetime, float]] = [
            (p_end, sum(vals) / len(vals))
            for (_, p_end), vals in sorted(period_buckets.items())
        ]

        growth_ratio: Optional[float] = None
        absolute_change: Optional[float] = None
        growth_status = "insufficient_history"
        if len(period_points) >= policy.min_periods_for_growth:
            prev_val = period_points[-2][1]
            curr_val = period_points[-1][1]
            absolute_change = round(curr_val - prev_val, 6)
            if prev_val == 0.0:
                growth_status = "zero_baseline"
            else:
                growth_ratio = round((curr_val - prev_val) / abs(prev_val), 6)
                growth_status = "computed"

        windows = tuple(
            _compute_window_momentum(
                present,
                window_name=name,
                window_days=days,
                evaluation_time=evaluation_time,
                policy=policy,
            )
            for name, days in (
                ("short", policy.short_window_days),
                ("medium", policy.medium_window_days),
                ("longer", policy.longer_window_days),
            )
        )

        # Acceleration / deceleration from period-to-period changes
        acceleration_state = "unknown"
        momentum_delta: Optional[float] = None
        if len(period_points) >= policy.min_periods_for_momentum_delta:
            v0 = period_points[-3][1]
            v1 = period_points[-2][1]
            v2 = period_points[-1][1]
            if v0 != 0.0 and v1 != 0.0:
                g1 = (v1 - v0) / abs(v0)
                g2 = (v2 - v1) / abs(v1)
                momentum_delta = round(g2 - g1, 6)
                if momentum_delta > policy.acceleration_threshold:
                    acceleration_state = "accelerating"
                elif momentum_delta < -policy.acceleration_threshold:
                    acceleration_state = "decelerating"
                else:
                    acceleration_state = "steady"
            else:
                d1 = v1 - v0
                d2 = v2 - v1
                momentum_delta = round(d2 - d1, 6)
                if d2 > d1:
                    acceleration_state = "accelerating"
                elif d2 < d1:
                    acceleration_state = "decelerating"
                else:
                    acceleration_state = "steady"

        # Persistence & temporary spike detection
        sustained_periods = 0
        if len(period_points) >= 2:
            for idx in range(len(period_points) - 1, 0, -1):
                c_val = period_points[idx][1]
                p_val = period_points[idx - 1][1]
                if c_val >= p_val and c_val > 0.0:
                    sustained_periods += 1
                else:
                    break

        sustained_growth_steps = 0
        if len(period_points) >= 2:
            for idx in range(len(period_points) - 1, 0, -1):
                c_val = period_points[idx][1]
                p_val = period_points[idx - 1][1]
                if p_val > 0.0 and (c_val - p_val) / p_val > policy.growth_rising_threshold:
                    sustained_growth_steps += 1
                else:
                    break

        positive_steps = 0
        total_steps = max(0, len(period_points) - 1)
        for idx in range(1, len(period_points)):
            if period_points[idx][1] > period_points[idx - 1][1]:
                positive_steps += 1
        persistence_ratio = round(positive_steps / total_steps, 4) if total_steps > 0 else None

        is_temporary_spike = False
        if len(period_points) >= 3:
            baseline_vals = [val for _, val in period_points[:-1]]
            baseline_mean = sum(baseline_vals) / len(baseline_vals)
            last_v = period_points[-1][1]
            prev_v = period_points[-2][1]
            # Single late jump above relatively flat prior baseline without sustained prior growth
            if (
                baseline_mean > 0
                and (last_v - baseline_mean) / baseline_mean >= policy.spike_ratio_threshold
                and sustained_growth_steps <= 1
                and abs(prev_v - baseline_vals[0]) / max(1e-9, baseline_vals[0]) < policy.growth_rising_threshold
            ):
                is_temporary_spike = True
            # Or mid-series spike that immediately reverted
            elif len(period_points) >= 3:
                peak_idx = max(range(len(period_points)), key=lambda i: period_points[i][1])
                if 0 < peak_idx < len(period_points) - 1:
                    peak_v = period_points[peak_idx][1]
                    neighbors_mean = (period_points[peak_idx - 1][1] + period_points[peak_idx + 1][1]) / 2.0
                    if neighbors_mean > 0 and (peak_v - neighbors_mean) / neighbors_mean >= policy.spike_ratio_threshold:
                        is_temporary_spike = True

        is_declining = (
            growth_ratio is not None and growth_ratio < policy.growth_declining_threshold
        ) or (
            growth_ratio is None and absolute_change is not None and absolute_change < 0
        )

        results.append(
            ComparableSeriesEvaluation(
                signal_kind=signal_kind,
                unit=unit,
                is_relative=is_relative,
                aggregation_interval=interval,
                geo_scope=geo_scope,
                observation_count=len(series),
                present_count=len(present),
                missing_count=missing_count,
                explicit_zero_count=explicit_zero_count,
                latest_value=latest_value,
                latest_observed_at=latest_observed_at,
                mean_value=mean_value,
                growth_ratio=growth_ratio,
                absolute_change=absolute_change,
                growth_status=growth_status,
                window_momentum=windows,
                acceleration_state=acceleration_state,
                momentum_delta=momentum_delta,
                sustained_periods=sustained_periods,
                persistence_ratio=persistence_ratio,
                is_temporary_spike=is_temporary_spike,
                is_declining=is_declining,
                is_demand_claim=bool(signal_kind in DEMAND_KINDS and DEMAND_SIGNAL_AVAILABLE),
                non_implication_note=SIGNAL_NON_IMPLICATION_NOTES.get(
                    signal_kind,
                    "Signal kind does not establish consumer demand.",
                ),
                sources=sources,
            )
        )
    return tuple(results)


# --- Implementation C: Lifecycle evaluation ---------------------------------


@dataclass(frozen=True)
class LifecycleAssessment:
    """Evidence-aware lifecycle assessment separate from strength and confidence."""

    stage: str  # emerging | rising | established | plateau | declining | insufficient_evidence
    d6_stage: str  # rising | plateau | declining | insufficient_evidence
    is_temporary_spike: bool
    sustained_periods: int
    reasons: tuple[str, ...]


def evaluate_lifecycle(
    series_list: Sequence[ComparableSeriesEvaluation],
    *,
    concept_resolved: bool,
    policy: TrendEvaluationPolicy = DEFAULT_PROVISIONAL_POLICY,
) -> LifecycleAssessment:
    """Assess lifecycle only when history and concept identity are sufficient."""
    if not concept_resolved:
        return LifecycleAssessment(
            stage=LIFECYCLE_INSUFFICIENT,
            d6_stage=STAGE_INSUFFICIENT,
            is_temporary_spike=False,
            sustained_periods=0,
            reasons=("concept_unresolved_or_ambiguous",),
        )
    if not series_list:
        return LifecycleAssessment(
            stage=LIFECYCLE_INSUFFICIENT,
            d6_stage=STAGE_INSUFFICIENT,
            is_temporary_spike=False,
            sustained_periods=0,
            reasons=("no_comparable_observations",),
        )

    # Pick primary series deterministically (most present observations, then signal_kind)
    primary = max(series_list, key=lambda s: (s.present_count, s.observation_count, s.signal_kind))
    if primary.present_count < policy.min_observations_for_trend:
        return LifecycleAssessment(
            stage=LIFECYCLE_INSUFFICIENT,
            d6_stage=STAGE_INSUFFICIENT,
            is_temporary_spike=primary.is_temporary_spike,
            sustained_periods=primary.sustained_periods,
            reasons=("insufficient_observation_history",),
        )

    if primary.is_temporary_spike:
        # Single recent spike must NOT become an established trend.
        return LifecycleAssessment(
            stage=LIFECYCLE_EMERGING,
            d6_stage=STAGE_FLAT,
            is_temporary_spike=True,
            sustained_periods=primary.sustained_periods,
            reasons=("temporary_spike_not_established",),
        )

    if primary.is_declining:
        return LifecycleAssessment(
            stage=LIFECYCLE_DECLINING,
            d6_stage=STAGE_DECLINING,
            is_temporary_spike=False,
            sustained_periods=primary.sustained_periods,
            reasons=("sustained_or_recent_decline",),
        )

    if primary.growth_ratio is not None and primary.growth_ratio > policy.growth_rising_threshold:
        if primary.sustained_periods >= policy.min_sustained_periods:
            return LifecycleAssessment(
                stage=LIFECYCLE_RISING,
                d6_stage=STAGE_RISING,
                is_temporary_spike=False,
                sustained_periods=primary.sustained_periods,
                reasons=("multi_period_rising_growth",),
            )
        return LifecycleAssessment(
            stage=LIFECYCLE_EMERGING,
            d6_stage=STAGE_RISING,
            is_temporary_spike=False,
            sustained_periods=primary.sustained_periods,
            reasons=("early_positive_growth_not_yet_sustained",),
        )

    # Stable / plateau
    if primary.sustained_periods >= policy.min_sustained_periods or (primary.latest_value or 0.0) > 0.0:
        return LifecycleAssessment(
            stage=LIFECYCLE_ESTABLISHED,
            d6_stage=STAGE_FLAT,
            is_temporary_spike=False,
            sustained_periods=primary.sustained_periods,
            reasons=("stable_sustained_level",),
        )

    return LifecycleAssessment(
        stage=LIFECYCLE_PLATEAU,
        d6_stage=STAGE_FLAT,
        is_temporary_spike=False,
        sustained_periods=primary.sustained_periods,
        reasons=("flat_observation_level",),
    )


# --- Implementation D: Freshness, geography, and seasonal applicability -----


@dataclass(frozen=True)
class FreshnessAssessment:
    """Source-aware freshness derived strictly from observation time."""

    status: str  # fresh | aging | stale | future_dated | unknown
    freshest_age_hours: Optional[float]
    oldest_age_hours: Optional[float]
    reference_time_source: str = "observed_at"
    future_dated_excluded: int = 0
    retrieval_time_ignored: bool = True


def evaluate_freshness(
    observations: Sequence[PreparedObservation],
    *,
    evaluation_time: datetime,
    future_dated_excluded: int = 0,
    policy: TrendEvaluationPolicy = DEFAULT_PROVISIONAL_POLICY,
) -> FreshnessAssessment:
    if not observations:
        status = "future_dated" if future_dated_excluded > 0 else "unknown"
        return FreshnessAssessment(
            status=status,
            freshest_age_hours=None,
            oldest_age_hours=None,
            future_dated_excluded=future_dated_excluded,
        )

    ages_h = [max(0.0, (evaluation_time - o.observed_at).total_seconds() / 3600.0) for o in observations]
    freshest_obs = min(observations, key=lambda o: (evaluation_time - o.observed_at).total_seconds())
    freshest_age = round(min(ages_h), 4)
    oldest_age = round(max(ages_h), 4)

    fresh_limit = policy.fresh_hours_by_kind.get(freshest_obs.signal_kind, policy.default_fresh_hours)
    stale_limit = policy.stale_hours_by_kind.get(freshest_obs.signal_kind, policy.default_stale_hours)

    if freshest_age <= fresh_limit:
        status = "fresh"
    elif freshest_age >= stale_limit:
        status = "stale"
    else:
        status = "aging"

    return FreshnessAssessment(
        status=status,
        freshest_age_hours=freshest_age,
        oldest_age_hours=oldest_age,
        future_dated_excluded=future_dated_excluded,
    )


@dataclass(frozen=True)
class GeographicAssessment:
    """Geographic applicability preserving observed vs requested scope."""

    observed_geographies: tuple[str, ...]
    requested_geography: Optional[str]
    status: str  # applicable | mismatch | regional_only | conflicting | unknown
    is_regional_only: bool
    note: str


def evaluate_geography(
    observations: Sequence[PreparedObservation],
    *,
    requested_geography: Optional[str] = None,
) -> GeographicAssessment:
    req = _norm_str(requested_geography) or None
    if not observations:
        return GeographicAssessment(
            observed_geographies=(),
            requested_geography=req,
            status="unknown",
            is_regional_only=False,
            note="No valid observations to determine observed geography.",
        )

    observed = tuple(sorted({o.geo_scope for o in observations}))
    non_unknown = [g for g in observed if g.lower() != "unknown"]
    if not non_unknown:
        return GeographicAssessment(
            observed_geographies=observed,
            requested_geography=req,
            status="unknown",
            is_regional_only=False,
            note="Observed geography is unknown; request geography is never treated as observed.",
        )

    has_global = any(g.lower() in {"global", "worldwide"} for g in non_unknown)
    regional = [g for g in non_unknown if g.lower() not in {"global", "worldwide"}]
    is_regional_only = bool(regional) and not has_global

    if len(regional) > 1 and not has_global and req is None:
        return GeographicAssessment(
            observed_geographies=observed,
            requested_geography=req,
            status="conflicting",
            is_regional_only=True,
            note="Multiple distinct regional geographies observed without global coverage.",
        )

    if req is not None:
        req_lower = req.lower()
        if req_lower in {"global", "worldwide"}:
            if has_global:
                return GeographicAssessment(observed, req, "applicable", False, "Global evidence matches global request.")
            return GeographicAssessment(
                observed,
                req,
                "regional_only",
                True,
                "Regional evidence does not automatically generalize to global scope.",
            )
        if any(g.lower() == req_lower for g in non_unknown) or has_global:
            return GeographicAssessment(observed, req, "applicable", is_regional_only, "Observed geography covers requested geography.")
        return GeographicAssessment(
            observed,
            req,
            "mismatch",
            is_regional_only,
            f"Observed geography {observed} does not cover requested geography {req}.",
        )

    return GeographicAssessment(
        observed_geographies=observed,
        requested_geography=None,
        status="regional_only" if is_regional_only else "applicable",
        is_regional_only=is_regional_only,
        note="Regional evidence stays scoped to observed geography." if is_regional_only else "Global evidence observed.",
    )


@dataclass(frozen=True)
class SeasonalAssessment:
    """Seasonal applicability kept separate from general popularity."""

    status: str  # applicable | mismatch | unknown
    observed_seasons: tuple[str, ...]
    requested_season: Optional[str]
    separate_from_general_popularity: bool = True


def evaluate_seasonality(
    observations: Sequence[PreparedObservation],
    *,
    requested_season: Optional[str] = None,
) -> SeasonalAssessment:
    req = _norm_str(requested_season).lower() or None
    seasons = tuple(sorted({o.season.lower() for o in observations if o.season}))
    if not seasons:
        return SeasonalAssessment(
            status="unknown",
            observed_seasons=(),
            requested_season=req,
        )
    if req is None or req in seasons or "all_season" in seasons:
        return SeasonalAssessment(
            status="applicable",
            observed_seasons=seasons,
            requested_season=req,
        )
    return SeasonalAssessment(
        status="mismatch",
        observed_seasons=seasons,
        requested_season=req,
    )


# --- Implementation E: Evidence agreement and uncertainty -------------------


@dataclass(frozen=True)
class EvidenceAgreementAssessment:
    """Coverage, independent corroboration, conflict visibility, and confidence."""

    coverage_count: int
    distinct_sources: int
    independent_underlying_sources: int
    agreement_status: str  # corroborated | single_source | conflicting | none
    disagreements: tuple[str, ...]
    sufficiency: str  # sufficient | partial | insufficient
    confidence: float
    synthetic_excluded_count: int


def evaluate_evidence_agreement(
    observations: Sequence[PreparedObservation],
    series_list: Sequence[ComparableSeriesEvaluation],
    *,
    freshness: FreshnessAssessment,
    geography: GeographicAssessment,
    concept_resolved: bool,
    synthetic_excluded_count: int,
    policy: TrendEvaluationPolicy = DEFAULT_PROVISIONAL_POLICY,
) -> EvidenceAgreementAssessment:
    if not observations:
        return EvidenceAgreementAssessment(
            coverage_count=0,
            distinct_sources=0,
            independent_underlying_sources=0,
            agreement_status="none",
            disagreements=(),
            sufficiency="insufficient",
            confidence=0.0,
            synthetic_excluded_count=synthetic_excluded_count,
        )

    distinct_sources = len({o.source for o in observations})
    underlying_sources = sorted({o.underlying_source for o in observations})
    independent_count = len(underlying_sources)

    # Check directional agreement across independent underlying sources within
    # comparable (signal_kind, unit, interval, geo_scope) sub-series only.
    source_directions: dict[str, str] = {}
    for us in underlying_sources:
        us_groups: dict[tuple[str, str, str, str], list[PreparedObservation]] = {}
        for o in observations:
            if o.underlying_source == us and o.value_status == STATUS_PRESENT and o.value is not None:
                skey = (o.signal_kind, o.unit, o.aggregation_interval, o.geo_scope.lower())
                us_groups.setdefault(skey, []).append(o)
        # Pick the comparable sub-series with the most observations deterministically
        comparable_lists = [g for g in us_groups.values() if len(g) >= 2]
        if comparable_lists:
            us_obs = max(comparable_lists, key=lambda g: (len(g), g[0].signal_kind, g[0].unit))
            v0 = us_obs[0].value
            v1 = us_obs[-1].value
            assert v0 is not None and v1 is not None
            if v0 == 0.0:
                d = _classify_direction(None, v1 - v0, policy)
            else:
                d = _classify_direction((v1 - v0) / abs(v0), v1 - v0, policy)
            if d != "insufficient_data":
                source_directions[us] = d

    dirs = set(source_directions.values())
    disagreements: list[str] = []
    if STAGE_RISING in dirs and STAGE_DECLINING in dirs:
        agreement_status = "conflicting"
        rising_s = sorted(k for k, v in source_directions.items() if v == STAGE_RISING)
        declining_s = sorted(k for k, v in source_directions.items() if v == STAGE_DECLINING)
        disagreements.append(f"directional_conflict:rising={rising_s},declining={declining_s}")
    elif independent_count >= policy.min_independent_sources:
        agreement_status = "corroborated"
    else:
        agreement_status = "single_source"

    if geography.status == "conflicting":
        disagreements.append("geographic_conflict")

    present_total = sum(s.present_count for s in series_list)
    if (
        not concept_resolved
        or present_total < policy.min_observations_for_trend
        or freshness.status in {"stale", "future_dated", "unknown"}
    ):
        sufficiency = "insufficient"
    elif independent_count >= policy.min_independent_sources and agreement_status == "corroborated" and geography.status != "mismatch":
        sufficiency = "sufficient"
    else:
        sufficiency = "partial"

    # Provisional confidence score (data quality only; never strength or personal relevance)
    vol_score = min(1.0, present_total / 10.0)
    cov_score = min(1.0, independent_count / float(policy.min_independent_sources))
    fresh_score = 1.0 if freshness.status == "fresh" else (0.5 if freshness.status == "aging" else 0.0)
    agree_penalty = 0.25 if agreement_status == "conflicting" else 0.0
    confidence = round(max(0.0, min(1.0, 0.4 * vol_score + 0.3 * cov_score + 0.3 * fresh_score - agree_penalty)), 4)

    return EvidenceAgreementAssessment(
        coverage_count=len(observations),
        distinct_sources=distinct_sources,
        independent_underlying_sources=independent_count,
        agreement_status=agreement_status,
        disagreements=tuple(disagreements),
        sufficiency=sufficiency,
        confidence=confidence,
        synthetic_excluded_count=synthetic_excluded_count,
    )


# --- Implementation F: Personal Trend Relevance (Read-only User Model) --------


@dataclass(frozen=True)
class PersonalTrendContext:
    """Read-only view over existing User Model and recommendation context."""

    owner_context: Optional[OwnerContext] = None
    explicit_preferences: Optional[ExplicitStylePreferences] = None
    preferred_categories: tuple[str, ...] = ()
    excluded_categories: tuple[str, ...] = ()
    preferred_aesthetics: tuple[str, ...] = ()
    disliked_aesthetics: tuple[str, ...] = ()
    never_recommend_aesthetics: tuple[str, ...] = ()
    preferred_colors: tuple[str, ...] = ()
    disliked_colors: tuple[str, ...] = ()
    excluded_colors: tuple[str, ...] = ()
    preferred_materials: tuple[str, ...] = ()
    excluded_materials: tuple[str, ...] = ()
    preferred_fits: tuple[str, ...] = ()
    goals: tuple[str, ...] = ()
    desired_expression: Optional[str] = None
    appearance_notes: tuple[str, ...] = ()
    comfort_requirements: tuple[str, ...] = ()
    dress_requirements: tuple[str, ...] = ()
    occasion: Optional[str] = None
    max_budget: Optional[float] = None
    min_budget: Optional[float] = None
    budget_currency: Optional[str] = None
    weekly_maintenance_minutes: Optional[int] = None
    practical_restrictions: tuple[str, ...] = ()
    personal_boundaries: tuple[str, ...] = ()
    wardrobe_categories: tuple[str, ...] = ()
    wardrobe_colors: tuple[str, ...] = ()
    wardrobe_aesthetics: tuple[str, ...] = ()
    source: str = "unknown"

    @classmethod
    def from_owner(
        cls,
        profile: object,
        wardrobe: Sequence[object] = (),
        *,
        occasion: Optional[str] = None,
    ) -> "PersonalTrendContext":
        """Build a read-only PersonalTrendContext from existing owner structures."""
        profile_map = profile if isinstance(profile, Mapping) else getattr(profile, "__dict__", {})
        prefs = profile_map.get("preferences") if isinstance(profile_map.get("preferences"), Mapping) else {}
        owner_ctx = OwnerContext.from_preferences(dict(prefs))
        explicit = ExplicitStylePreferences.from_preferences(prefs)

        def _str_tuple(val: object) -> tuple[str, ...]:
            if not isinstance(val, (list, tuple, set)):
                return ()
            return tuple(str(x).strip().lower() for x in val if isinstance(x, str) and x.strip())

        w_cats: list[str] = []
        w_cols: list[str] = []
        w_aesthetics: list[str] = []
        for item in wardrobe:
            imap = item if isinstance(item, Mapping) else getattr(item, "__dict__", {})
            cat = imap.get("category")
            if isinstance(cat, str) and cat.strip():
                w_cats.append(cat.strip().lower())
            col = imap.get("color") or imap.get("primary_color")
            if isinstance(col, str) and col.strip():
                w_cols.append(col.strip().lower())
            for a in _str_tuple(imap.get("aesthetics")):
                w_aesthetics.append(a)

        appearance_notes: list[str] = []
        for app_key in ("undertone", "skin_tone", "contrast", "face_shape"):
            val = prefs.get(app_key) or profile_map.get(app_key)
            if isinstance(val, str) and val.strip():
                appearance_notes.append(f"{app_key}:{val.strip().lower()}")

        return cls(
            owner_context=owner_ctx,
            explicit_preferences=explicit,
            preferred_categories=_str_tuple(prefs.get("preferredCategories") or prefs.get("preferred_categories")),
            excluded_categories=_str_tuple(prefs.get("excludedCategories") or prefs.get("excluded_categories")),
            preferred_aesthetics=explicit.preferred_aesthetics or (),
            disliked_aesthetics=explicit.disliked_aesthetics or (),
            never_recommend_aesthetics=explicit.never_recommend_aesthetics or (),
            preferred_colors=explicit.preferred_colors or (),
            disliked_colors=explicit.disliked_colors or (),
            excluded_colors=explicit.excluded_colors or (),
            preferred_materials=explicit.preferred_materials or (),
            excluded_materials=explicit.excluded_materials or (),
            preferred_fits=_str_tuple(prefs.get("preferredFits") or prefs.get("preferred_fits")),
            goals=_str_tuple(prefs.get("goals")),
            desired_expression=_norm_str(prefs.get("desired_expression")) or None,
            appearance_notes=tuple(appearance_notes),
            comfort_requirements=owner_ctx.comfort_requirements or (),
            dress_requirements=owner_ctx.dress_requirements or (),
            occasion=_norm_str(occasion) or None,
            max_budget=owner_ctx.max_budget,
            min_budget=owner_ctx.min_budget,
            budget_currency=owner_ctx.budget_currency,
            weekly_maintenance_minutes=owner_ctx.weekly_maintenance_minutes,
            practical_restrictions=_str_tuple(prefs.get("practical_restrictions")),
            personal_boundaries=_str_tuple(prefs.get("personal_boundaries")),
            wardrobe_categories=tuple(sorted(set(w_cats))),
            wardrobe_colors=tuple(sorted(set(w_cols))),
            wardrobe_aesthetics=tuple(sorted(set(w_aesthetics))),
            source="owner_profile",
        )


@dataclass(frozen=True)
class TrendSubjectAttributes:
    """Optional descriptive attributes of the trend concept being evaluated."""

    categories: tuple[str, ...] = ()
    aesthetics: tuple[str, ...] = ()
    colors: tuple[str, ...] = ()
    materials: tuple[str, ...] = ()
    fits: tuple[str, ...] = ()
    occasions: tuple[str, ...] = ()
    estimated_price: Optional[float] = None
    price_currency: Optional[str] = None
    maintenance_minutes_per_week: Optional[int] = None
    requires_high_maintenance: bool = False
    market_availability: str = "unknown"  # available | limited | unavailable | unknown
    observed_adoption: str = "unknown"  # early | growing | mainstream | unknown


@dataclass(frozen=True)
class PersonalTrendRelevance:
    """Read-only, explainable personal relevance kept separate from trend strength."""

    relevance_status: str  # high | moderate | low | excluded | unknown
    practical_feasibility: str  # feasible | constrained | infeasible | unknown
    supporting_reasons: tuple[str, ...]
    hard_exclusions: tuple[str, ...]
    practical_constraints: tuple[str, ...]
    wardrobe_compatibility: str  # complementary | no_direct_overlap | unknown
    style_adaptation_notes: tuple[str, ...]
    missing_information: tuple[str, ...]
    user_model_consumption: tuple[dict[str, str], ...]
    appearance_compatibility: str = "unavailable"  # unavailable | deferred


def evaluate_personal_relevance(
    *,
    concept_terms: Sequence[str],
    attributes: TrendSubjectAttributes,
    user_context: Optional[PersonalTrendContext],
) -> PersonalTrendRelevance:
    """Evaluate personal relevance read-only without mutating User Model."""
    if user_context is None:
        return PersonalTrendRelevance(
            relevance_status="unknown",
            practical_feasibility="unknown",
            supporting_reasons=(),
            hard_exclusions=(),
            practical_constraints=(),
            wardrobe_compatibility="unknown",
            style_adaptation_notes=(),
            missing_information=("user_model_context_missing",),
            user_model_consumption=({"subject": "all", "field": "user_context", "state": "unknown"},),
        )

    terms_lower = {t.strip().lower() for t in concept_terms if t and t.strip()}
    cats = set(attributes.categories) | terms_lower
    aesthetics = set(attributes.aesthetics) | terms_lower
    colors = set(attributes.colors) | terms_lower
    materials = set(attributes.materials) | terms_lower
    fits = set(attributes.fits) | terms_lower

    hard_exclusions: list[str] = []
    if cats & set(user_context.excluded_categories):
        hard_exclusions.append(f"excluded_category:{sorted(cats & set(user_context.excluded_categories))}")
    if aesthetics & set(user_context.never_recommend_aesthetics):
        hard_exclusions.append(f"excluded_aesthetic:{sorted(aesthetics & set(user_context.never_recommend_aesthetics))}")
    if colors & set(user_context.excluded_colors):
        hard_exclusions.append(f"excluded_color:{sorted(colors & set(user_context.excluded_colors))}")
    if materials & set(user_context.excluded_materials):
        hard_exclusions.append(f"excluded_material:{sorted(materials & set(user_context.excluded_materials))}")
    if terms_lower & set(user_context.personal_boundaries):
        hard_exclusions.append(f"personal_boundary:{sorted(terms_lower & set(user_context.personal_boundaries))}")

    constraints: list[str] = []
    if (
        attributes.estimated_price is not None
        and user_context.max_budget is not None
        and (
            attributes.price_currency is None
            or user_context.budget_currency is None
            or attributes.price_currency.upper() == user_context.budget_currency.upper()
        )
        and attributes.estimated_price > user_context.max_budget
    ):
        constraints.append("exceeds_max_budget")

    if (
        attributes.maintenance_minutes_per_week is not None
        and user_context.weekly_maintenance_minutes is not None
        and attributes.maintenance_minutes_per_week > user_context.weekly_maintenance_minutes
    ):
        constraints.append("exceeds_weekly_maintenance_budget")
    elif attributes.requires_high_maintenance and user_context.weekly_maintenance_minutes is not None and user_context.weekly_maintenance_minutes < 15:
        constraints.append("high_maintenance_conflict")

    if user_context.occasion and attributes.occasions and user_context.occasion.lower() not in {o.lower() for o in attributes.occasions}:
        constraints.append("occasion_mismatch")

    reasons: list[str] = []
    if cats & set(user_context.preferred_categories):
        reasons.append(f"preferred_category:{sorted(cats & set(user_context.preferred_categories))}")
    if aesthetics & set(user_context.preferred_aesthetics):
        reasons.append(f"preferred_aesthetic:{sorted(aesthetics & set(user_context.preferred_aesthetics))}")
    if colors & set(user_context.preferred_colors):
        reasons.append(f"preferred_color:{sorted(colors & set(user_context.preferred_colors))}")
    if materials & set(user_context.preferred_materials):
        reasons.append(f"preferred_material:{sorted(materials & set(user_context.preferred_materials))}")
    if fits & set(user_context.preferred_fits):
        reasons.append(f"preferred_fit:{sorted(fits & set(user_context.preferred_fits))}")
    if user_context.goals and any(g in terms_lower or g in aesthetics for g in user_context.goals):
        reasons.append("aligns_with_style_goals")

    wardrobe_compat = "unknown"
    if user_context.wardrobe_categories or user_context.wardrobe_colors or user_context.wardrobe_aesthetics:
        if (cats & set(user_context.wardrobe_categories)) or (colors & set(user_context.wardrobe_colors)) or (aesthetics & set(user_context.wardrobe_aesthetics)):
            wardrobe_compat = "complementary"
            reasons.append("compatible_with_existing_wardrobe")
        else:
            wardrobe_compat = "no_direct_overlap"

    missing_info: list[str] = []
    if not (user_context.preferred_aesthetics or user_context.disliked_aesthetics):
        missing_info.append("aesthetic_preferences_unknown")
    if not (user_context.preferred_colors or user_context.disliked_colors):
        missing_info.append("color_preferences_unknown")
    if not (user_context.preferred_categories or user_context.excluded_categories):
        missing_info.append("category_preferences_unknown")
    if user_context.max_budget is None:
        missing_info.append("budget_unknown")

    appearance_compat = "deferred" if user_context.appearance_notes else "unavailable"

    consumption = (
        {"subject": "preferences_and_style_identity", "field": "aesthetics_colors_materials_categories", "state": "consumed" if (user_context.preferred_aesthetics or user_context.disliked_aesthetics or user_context.preferred_colors or user_context.disliked_colors or user_context.preferred_categories or user_context.excluded_categories) else "unknown"},
        {"subject": "goals_and_desired_change", "field": "goals_and_desired_expression", "state": "consumed" if (user_context.goals or user_context.desired_expression) else "unknown"},
        {"subject": "lifestyle_context_and_constraints", "field": "budget_maintenance_occasion", "state": "consumed" if (user_context.max_budget is not None or user_context.weekly_maintenance_minutes is not None or user_context.occasion) else "unknown"},
        {"subject": "understanding_the_person", "field": "personal_boundaries", "state": "consumed" if user_context.personal_boundaries else "unknown"},
        {"subject": "understanding_the_person", "field": "appearance_compatibility", "state": appearance_compat},
    )

    if hard_exclusions:
        relevance_status = "excluded"
        adaptation_notes: tuple[str, ...] = ()
    elif len(reasons) >= 2:
        relevance_status = "high"
        adaptation_notes = ()
    elif len(reasons) == 1:
        relevance_status = "moderate"
        adaptation_notes = ()
    elif missing_info and not reasons:
        relevance_status = "unknown"
        adaptation_notes = ()
    else:
        relevance_status = "low"
        adaptation_notes = ("Consider adapting through preferred colors or wardrobe-compatible silhouettes.",)

    if hard_exclusions:
        feasibility = "infeasible"
    elif constraints:
        feasibility = "constrained"
        if not adaptation_notes:
            adaptation_notes = ("Explore budget- or maintenance-friendly alternatives within the same aesthetic.",)
    elif user_context.max_budget is not None or user_context.weekly_maintenance_minutes is not None:
        feasibility = "feasible"
    else:
        feasibility = "unknown"

    return PersonalTrendRelevance(
        relevance_status=relevance_status,
        practical_feasibility=feasibility,
        supporting_reasons=tuple(reasons),
        hard_exclusions=tuple(hard_exclusions),
        practical_constraints=tuple(constraints),
        wardrobe_compatibility=wardrobe_compat,
        style_adaptation_notes=adaptation_notes,
        missing_information=tuple(missing_info),
        user_model_consumption=consumption,
        appearance_compatibility=appearance_compat,
    )


# --- Implementation G: Specialized evaluation result & entry point ----------


@dataclass(frozen=True)
class AvailabilityAdoptionDistinction:
    """Explicit separation between market availability, adoption, and demand."""

    market_availability: str
    observed_adoption: str
    demand_signal_available: bool = DEMAND_SIGNAL_AVAILABLE


@dataclass(frozen=True)
class EligibilitySummary:
    """5-layer separation: static knowledge, dynamic obs, internal eval, customer, release."""

    static_knowledge_customer_eligible: bool
    dynamic_observations_present: bool
    internal_evaluation_complete: bool
    customer_eligible: bool
    release_authorized: bool
    reasons: tuple[str, ...]


@dataclass(frozen=True)
class TrendEvaluationResult:
    """Complete internal K14.2 specialized trend evaluation result."""

    evaluation_version: str
    policy_status: str
    concept_resolution: trend_access.TrendSubjectResolution
    signal_assessments: tuple[ComparableSeriesEvaluation, ...]
    trend_strength: Optional[float]
    lifecycle: LifecycleAssessment
    freshness: FreshnessAssessment
    geographic_applicability: GeographicAssessment
    seasonal_applicability: SeasonalAssessment
    evidence_agreement: EvidenceAgreementAssessment
    availability_and_adoption: AvailabilityAdoptionDistinction
    personal_relevance: PersonalTrendRelevance
    knowledge_refs: tuple[dict[str, Any], ...]
    eligibility: EligibilitySummary
    unknown_information: tuple[str, ...]
    limitations: tuple[str, ...]


def evaluate_trend_concept(
    *,
    term: str,
    observations: Sequence[Any],
    evaluation_time: datetime,
    index: Optional[dict] = None,
    requested_geography: Optional[str] = None,
    requested_season: Optional[str] = None,
    user_context: Optional[PersonalTrendContext] = None,
    subject_attributes: Optional[TrendSubjectAttributes] = None,
    include_synthetic_for_isolated_test: bool = False,
    policy: TrendEvaluationPolicy = DEFAULT_PROVISIONAL_POLICY,
) -> TrendEvaluationResult:
    """Run deterministic, evidence-aware K14.2 trend evaluation for one concept."""
    corpus_index = index if index is not None else corpus.build_index(corpus.load_documents())
    resolution = trend_access.resolve_trend_subject(corpus_index, term)
    concept_resolved = resolution.classification in {"exact", "alias", "related"} and len(resolution.canonical_ids) == 1

    prep_report = prepare_observations(observations, index=corpus_index, evaluation_time=evaluation_time)

    # Filter to observations matching this concept (exact/alias canonical match, or raw term for unresolved)
    if concept_resolved:
        target_key = resolution.canonical_ids[0]
        concept_obs = [o for o in prep_report.prepared if o.canonical_key == target_key or o.raw_term.lower() == term.strip().lower()]
    else:
        concept_obs = [o for o in prep_report.prepared if o.raw_term.lower() == term.strip().lower()]

    # Separate synthetic from real observations
    synthetic_in_concept = [o for o in concept_obs if o.synthetic]
    real_in_concept = [o for o in concept_obs if not o.synthetic]
    active_obs = concept_obs if include_synthetic_for_isolated_test else real_in_concept

    series_evals = evaluate_comparable_series(
        active_obs,
        evaluation_time=evaluation_time,
        policy=policy,
    )
    lifecycle = evaluate_lifecycle(
        series_evals,
        concept_resolved=concept_resolved,
        policy=policy,
    )
    freshness = evaluate_freshness(
        active_obs,
        evaluation_time=evaluation_time,
        future_dated_excluded=prep_report.future_dated_count,
        policy=policy,
    )
    geography = evaluate_geography(
        active_obs,
        requested_geography=requested_geography,
    )
    seasonality = evaluate_seasonality(
        active_obs,
        requested_season=requested_season,
    )
    agreement = evaluate_evidence_agreement(
        active_obs,
        series_evals,
        freshness=freshness,
        geography=geography,
        concept_resolved=concept_resolved,
        synthetic_excluded_count=len(synthetic_in_concept) if not include_synthetic_for_isolated_test else 0,
        policy=policy,
    )

    # Trend strength (only when sufficient/partial non-ambiguous series exists)
    trend_strength: Optional[float] = None
    if concept_resolved and series_evals:
        primary = max(series_evals, key=lambda s: (s.present_count, s.observation_count))
        if primary.growth_ratio is not None:
            trend_strength = round(min(1.0, abs(primary.growth_ratio)), 4)

    attrs = subject_attributes or TrendSubjectAttributes()
    concept_terms = [term, *resolution.canonical_ids]
    personal_rel = evaluate_personal_relevance(
        concept_terms=concept_terms,
        attributes=attrs,
        user_context=user_context,
    )

    # Connect with K14.1 static methodology claims
    k14_refs = tuple(
        ref
        for subj in (
            "trend_fundamentals",
            "signal_interpretation",
            "trend_taxonomy_and_identity",
            "geographic_and_market_relevance",
            "evidence_confidence_and_uncertainty",
            "personal_trend_relevance",
        )
        for ref in trend_access.claim_refs(corpus_index, subj)
    )
    static_eligible = any(r.get("customer_eligible") for r in k14_refs)

    elig_reasons: list[str] = []
    if not static_eligible:
        elig_reasons.append("k14_methodology_knowledge_is_draft")
    if not DEMAND_SIGNAL_AVAILABLE:
        elig_reasons.append("demand_signal_unavailable")
    if synthetic_in_concept:
        elig_reasons.append("synthetic_observations_present_or_excluded")
    if agreement.sufficiency == "insufficient":
        elig_reasons.append("insufficient_dynamic_evidence")
    if not concept_resolved:
        elig_reasons.append(f"concept_resolution_{resolution.classification}")

    customer_eligible = (
        static_eligible
        and DEMAND_SIGNAL_AVAILABLE
        and not synthetic_in_concept
        and not include_synthetic_for_isolated_test
        and concept_resolved
        and agreement.sufficiency == "sufficient"
    )

    eligibility = EligibilitySummary(
        static_knowledge_customer_eligible=static_eligible,
        dynamic_observations_present=len(active_obs) > 0,
        internal_evaluation_complete=True,
        customer_eligible=customer_eligible,
        release_authorized=False,  # Reserved for K15
        reasons=tuple(elig_reasons),
    )

    unknowns: list[str] = []
    if not concept_resolved:
        unknowns.append(f"concept_identity:{resolution.classification}")
    if geography.status == "unknown":
        unknowns.append("observed_geography_unknown")
    if seasonality.status == "unknown":
        unknowns.append("seasonal_applicability_unknown")
    unknowns.extend(personal_rel.missing_information)

    limitations: list[str] = [
        "Evaluation uses provisional internal thresholds (provisional_internal), not approved production policy.",
        "DEMAND_SIGNAL_AVAILABLE is False; no consumer demand claim is authorized.",
    ]
    if agreement.disagreements:
        limitations.extend(agreement.disagreements)
    if prep_report.rejected:
        limitations.append(f"rejected_invalid_observations:{len(prep_report.rejected)}")

    return TrendEvaluationResult(
        evaluation_version=EVALUATION_VERSION,
        policy_status=policy.policy_status,
        concept_resolution=resolution,
        signal_assessments=series_evals,
        trend_strength=trend_strength,
        lifecycle=lifecycle,
        freshness=freshness,
        geographic_applicability=geography,
        seasonal_applicability=seasonality,
        evidence_agreement=agreement,
        availability_and_adoption=AvailabilityAdoptionDistinction(
            market_availability=attrs.market_availability,
            observed_adoption=attrs.observed_adoption,
            demand_signal_available=DEMAND_SIGNAL_AVAILABLE,
        ),
        personal_relevance=personal_rel,
        knowledge_refs=k14_refs,
        eligibility=eligibility,
        unknown_information=tuple(dict.fromkeys(unknowns)),
        limitations=tuple(dict.fromkeys(limitations)),
    )


__all__ = [
    "ComparableSeriesEvaluation",
    "DEFAULT_PROVISIONAL_POLICY",
    "EVALUATION_VERSION",
    "EvidenceAgreementAssessment",
    "FreshnessAssessment",
    "GeographicAssessment",
    "LIFECYCLE_DECLINING",
    "LIFECYCLE_EMERGING",
    "LIFECYCLE_ESTABLISHED",
    "LIFECYCLE_INSUFFICIENT",
    "LIFECYCLE_PLATEAU",
    "LIFECYCLE_RISING",
    "LifecycleAssessment",
    "ObservationPreparationReport",
    "POLICY_STATUS_PROVISIONAL",
    "PersonalTrendContext",
    "PersonalTrendRelevance",
    "PreparedObservation",
    "SeasonalAssessment",
    "TrendEvaluationPolicy",
    "TrendEvaluationResult",
    "TrendObservationInput",
    "TrendSubjectAttributes",
    "WindowMomentum",
    "evaluate_comparable_series",
    "evaluate_evidence_agreement",
    "evaluate_freshness",
    "evaluate_geography",
    "evaluate_lifecycle",
    "evaluate_personal_relevance",
    "evaluate_seasonality",
    "evaluate_trend_concept",
    "prepare_observations",
]
