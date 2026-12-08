"""Application orchestration layer for K14.3 Unified Trending Intelligence.

Connects K14.1 (`trend_access`), K14.2 (`trend_intelligence`), D5/D6/D9B
observation repositories (`TrendRepository`, `SearchInterestRepository`,
`MediaAttentionRepository`), and read-only shared User Model context
(`UserStateRepository`, `WardrobeItemRepository`, `OwnerContext`,
`ExplicitStylePreferences`) into a single deterministic application service.

Architectural boundaries (DEC-038):
- No third trend engine, no parallel scoring pipeline, no new DB tables.
- ``DEMAND_SIGNAL_AVAILABLE`` remains ``False``.
- Synthetic/fixture observations remain customer-ineligible and are never
  substituted when genuine observations are unavailable.
- Draft K14 methodology documents remain customer-ineligible.
- ``release_authorized`` remains ``False`` (production activation is K15).
- Read-only User Model: zero writes, zero automatic preference learning.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from functools import lru_cache
import logging
from typing import Any, Callable, Mapping, Optional, Sequence
from uuid import UUID

from sqlalchemy.exc import SQLAlchemyError

from app.application import trend_intelligence as k14
from app.data.ffo import corpus
from app.domain.owner_context import OwnerContext
from app.domain.style_preferences import ExplicitStylePreferences

logger = logging.getLogger("fansivibe.trend_guidance")

CONTRACT_VERSION = "k14.3.v1"
RESULT_TYPE = "trend_evaluation"

DEFAULT_WINDOW_DAYS = 30
MAX_WINDOW_DAYS = 90


@lru_cache(maxsize=1)
def default_index() -> dict[str, Any]:
    """Cached FFO corpus index to avoid repeated corpus construction."""
    return corpus.build_index(corpus.load_documents())


@dataclass(frozen=True)
class TrendEvaluationGate:
    """Explicit fail-closed gate for K14.3 evaluation surfaces.

    In production, the FastAPI dependency returns ``None`` (fail-closed 503).
    Even when an isolated internal gate is injected for testing or internal
    review, ``release_authorized`` remains ``False`` until K15.
    """

    allow_internal_evaluation: bool = False
    allow_isolated_fixtures: bool = False
    release_authorized: bool = False


@dataclass(frozen=True)
class RepositoryFetchStatus:
    """Explicit provenance and availability status for one observation source."""

    source_name: str
    status: str  # persisted | authorized | injected_fixture | empty | unavailable | not_configured
    observation_count: int = 0
    synthetic_count: int = 0
    detail: Optional[str] = None


@dataclass(frozen=True)
class EphemeralTrendPreferences:
    """Explicitly permitted, non-persisted guest context (read-only, ephemeral)."""

    preferred_categories: tuple[str, ...] = ()
    excluded_categories: tuple[str, ...] = ()
    preferred_aesthetics: tuple[str, ...] = ()
    disliked_aesthetics: tuple[str, ...] = ()
    preferred_colors: tuple[str, ...] = ()
    disliked_colors: tuple[str, ...] = ()
    max_budget: Optional[float] = None
    budget_currency: Optional[str] = None
    occasion: Optional[str] = None


@dataclass(frozen=True)
class TrendEvaluationRequest:
    """Validated application-layer request for unified trend evaluation."""

    concept_query: str
    requested_geography: Optional[str] = None
    requested_season: Optional[str] = None
    occasion: Optional[str] = None
    window_start: Optional[datetime] = None
    window_end: Optional[datetime] = None
    window_days: int = DEFAULT_WINDOW_DAYS
    include_personal_relevance: bool = True
    subject_attributes: Optional[k14.TrendSubjectAttributes] = None
    ephemeral_preferences: Optional[EphemeralTrendPreferences] = None


@dataclass(frozen=True)
class TrendGuidanceResult:
    """Structured K14.3 unified application service output."""

    contract_version: str
    evaluation: Optional[k14.TrendEvaluationResult]
    window_start: datetime
    window_end: datetime
    evaluation_time: datetime
    repository_statuses: tuple[RepositoryFetchStatus, ...]
    provenance_classes: tuple[str, ...]
    personal_context_source: str  # owner_profile | owner_missing | guest_ephemeral | guest_none | disabled
    customer_eligible: bool
    release_authorized: bool
    gate_status: str  # internal_only | customer_eligible | release_authorized | unavailable
    validation_errors: tuple[str, ...] = ()
    limitations: tuple[str, ...] = ()


def _validate_request(
    req: TrendEvaluationRequest,
    *,
    now: datetime,
) -> tuple[Optional[datetime], Optional[datetime], tuple[str, ...]]:
    errors: list[str] = []
    if now.tzinfo is None or now.utcoffset() is None:
        errors.append("evaluation_time must be timezone-aware")
        return None, None, tuple(errors)

    query = (req.concept_query or "").strip()
    if not query:
        errors.append("concept_query must not be empty")
    elif len(query) > 120:
        errors.append("concept_query exceeds maximum length (120)")

    if req.window_start is not None or req.window_end is not None:
        if req.window_start is None or req.window_end is None:
            errors.append("provide both window_start and window_end, or neither")
            return None, None, tuple(errors)
        if req.window_start.tzinfo is None or req.window_start.utcoffset() is None:
            errors.append("window_start must include a timezone offset")
        if req.window_end.tzinfo is None or req.window_end.utcoffset() is None:
            errors.append("window_end must include a timezone offset")
        if not errors and req.window_end <= req.window_start:
            errors.append("window_end must be after window_start")
        if not errors and (req.window_end - req.window_start) > timedelta(days=MAX_WINDOW_DAYS):
            errors.append(f"window must not exceed {MAX_WINDOW_DAYS} days")
        if errors:
            return None, None, tuple(errors)
        return req.window_start, req.window_end, ()

    if req.window_days < 1 or req.window_days > MAX_WINDOW_DAYS:
        errors.append(f"window_days must be between 1 and {MAX_WINDOW_DAYS}")
        return None, None, tuple(errors)

    return now - timedelta(days=req.window_days), now, tuple(errors)


def _load_owner_wardrobe_bounded(
    owner_id: UUID,
    wardrobe_repo: Any,
    *,
    page_size: int = 100,
    max_pages: int = 50,
) -> list[Any]:
    """Read-only bounded wardrobe fetch for an authenticated owner."""
    if wardrobe_repo is None:
        return []
    records: list[Any] = []
    seen: set[str] = set()
    page = 1
    while page <= max_pages:
        batch, reported_total = wardrobe_repo.get_for_user(
            user_id=owner_id, page=page, page_size=page_size
        )
        total = int(reported_total or 0)
        for rec in batch:
            rid = str(getattr(rec, "id", None) or (rec.get("id") if isinstance(rec, Mapping) else "") or "")
            if rid and rid in seen:
                continue
            if rid:
                seen.add(rid)
            records.append(rec)
        if len(records) >= total or not batch:
            break
        page += 1
    return records


def _resolve_personal_context(
    *,
    include_personal_relevance: bool,
    owner_id: Optional[UUID],
    occasion: Optional[str],
    user_state_repo: Any,
    wardrobe_repo: Any,
    ephemeral_preferences: Optional[EphemeralTrendPreferences],
) -> tuple[Optional[k14.PersonalTrendContext], str, tuple[str, ...]]:
    """Resolve read-only personal context without mutating User Model."""
    if not include_personal_relevance:
        return None, "disabled", ()

    notes: list[str] = []
    if owner_id is not None:
        if user_state_repo is None:
            return None, "owner_missing", ("user_state_repository_unavailable",)
        try:
            profile = user_state_repo.get_profile(owner_id)
        except SQLAlchemyError:
            logger.warning("user_state_repo.get_profile failed for owner")
            return None, "owner_missing", ("user_state_repository_error",)
        if profile is None:
            return None, "owner_missing", ()

        wardrobe: list[Any] = []
        if wardrobe_repo is not None:
            try:
                wardrobe = _load_owner_wardrobe_bounded(owner_id, wardrobe_repo)
            except SQLAlchemyError:
                logger.warning("wardrobe_repo.get_for_user failed for owner")
                notes.append("wardrobe_repository_error")
                wardrobe = []

        ctx = k14.PersonalTrendContext.from_owner(profile, wardrobe, occasion=occasion)
        return ctx, "owner_profile", tuple(notes)

    # Guest path: never accesses owner data, never persists.
    if ephemeral_preferences is not None:
        prefs_dict: dict[str, Any] = {
            "explicit_style_preferences": {
                "preferredAesthetics": list(ephemeral_preferences.preferred_aesthetics),
                "dislikedAesthetics": list(ephemeral_preferences.disliked_aesthetics),
                "preferredColors": list(ephemeral_preferences.preferred_colors),
                "dislikedColors": list(ephemeral_preferences.disliked_colors),
            },
            "max_budget": ephemeral_preferences.max_budget,
            "budget_currency": ephemeral_preferences.budget_currency,
        }
        ctx = k14.PersonalTrendContext(
            owner_context=OwnerContext.from_preferences(prefs_dict),
            explicit_preferences=ExplicitStylePreferences.from_preferences(prefs_dict),
            preferred_categories=tuple(c.strip().lower() for c in ephemeral_preferences.preferred_categories if c.strip()),
            excluded_categories=tuple(c.strip().lower() for c in ephemeral_preferences.excluded_categories if c.strip()),
            preferred_aesthetics=tuple(a.strip().lower() for a in ephemeral_preferences.preferred_aesthetics if a.strip()),
            disliked_aesthetics=tuple(a.strip().lower() for a in ephemeral_preferences.disliked_aesthetics if a.strip()),
            preferred_colors=tuple(c.strip().lower() for c in ephemeral_preferences.preferred_colors if c.strip()),
            disliked_colors=tuple(c.strip().lower() for c in ephemeral_preferences.disliked_colors if c.strip()),
            occasion=(ephemeral_preferences.occasion or occasion or "").strip() or None,
            max_budget=ephemeral_preferences.max_budget,
            budget_currency=ephemeral_preferences.budget_currency,
            source="guest_ephemeral",
        )
        return ctx, "guest_ephemeral", ()

    return None, "guest_none", ()


def _fetch_from_repo(
    source_name: str,
    repo: Any,
    *,
    window_start: datetime,
    window_end: datetime,
    is_fixture_source: bool = False,
) -> tuple[list[Any], RepositoryFetchStatus]:
    if repo is None:
        return [], RepositoryFetchStatus(
            source_name=source_name,
            status="not_configured",
        )
    try:
        items = list(repo.observations_in_window(window_start=window_start, window_end=window_end))
    except (SQLAlchemyError, RuntimeError, OSError) as exc:
        logger.warning("observation repository %s unavailable: %s", source_name, exc)
        return [], RepositoryFetchStatus(
            source_name=source_name,
            status="unavailable",
            detail=type(exc).__name__,
        )

    if not items:
        return [], RepositoryFetchStatus(
            source_name=source_name,
            status="empty",
            observation_count=0,
        )

    syn_count = sum(
        1
        for x in items
        if bool(getattr(x, "synthetic", False) or getattr(x, "is_fixture", False))
        or (isinstance(getattr(x, "metadata", None), Mapping) and bool(x.metadata.get("synthetic")))
    )
    status = "injected_fixture" if is_fixture_source else "persisted"
    return items, RepositoryFetchStatus(
        source_name=source_name,
        status=status,
        observation_count=len(items),
        synthetic_count=syn_count,
    )


def evaluate_trend_guidance(
    request: TrendEvaluationRequest,
    *,
    trend_repository: Any = None,
    search_interest_repository: Any = None,
    media_attention_repository: Any = None,
    injected_observations: Optional[Sequence[Any]] = None,
    user_state_repository: Any = None,
    wardrobe_repository: Any = None,
    owner_id: Optional[UUID] = None,
    index: Optional[dict[str, Any]] = None,
    evaluation_time: Optional[datetime] = None,
    gate: Optional[TrendEvaluationGate] = None,
) -> TrendGuidanceResult:
    """Unified K14.3 application service orchestrating K14.1, K14.2, D6/D9B, and User Model.

    - Uses server clock ``datetime.now(timezone.utc)`` unless ``evaluation_time`` is
      explicitly injected for deterministic internal testing.
    - Never performs network requests, DB writes, or User Model mutations.
    - Always enforces ``release_authorized=False`` unless an authorized K15 gate
      explicitly enables it (unavailable in K14.3).
    """
    now = evaluation_time if evaluation_time is not None else datetime.now(timezone.utc)
    start, end, val_errors = _validate_request(request, now=now)
    if val_errors or start is None or end is None:
        return TrendGuidanceResult(
            contract_version=CONTRACT_VERSION,
            evaluation=None,
            window_start=start or now,
            window_end=end or now,
            evaluation_time=now,
            repository_statuses=(),
            provenance_classes=(),
            personal_context_source="disabled",
            customer_eligible=False,
            release_authorized=False,
            gate_status="unavailable",
            validation_errors=val_errors,
            limitations=("invalid_request",),
        )

    all_observations: list[Any] = []
    repo_statuses: list[RepositoryFetchStatus] = []

    for name, repo in (
        ("trend_repository", trend_repository),
        ("search_interest_repository", search_interest_repository),
        ("media_attention_repository", media_attention_repository),
    ):
        obs, status = _fetch_from_repo(name, repo, window_start=start, window_end=end)
        all_observations.extend(obs)
        repo_statuses.append(status)

    allow_fixtures = bool(gate and gate.allow_isolated_fixtures)
    if injected_observations is not None:
        if allow_fixtures:
            inj_list = list(injected_observations)
            syn_count = sum(
                1
                for x in inj_list
                if bool(getattr(x, "synthetic", False) or getattr(x, "is_fixture", False))
                or (isinstance(getattr(x, "metadata", None), Mapping) and bool(x.metadata.get("synthetic")))
            )
            all_observations.extend(inj_list)
            repo_statuses.append(
                RepositoryFetchStatus(
                    source_name="injected_observations",
                    status="injected_fixture" if inj_list else "empty",
                    observation_count=len(inj_list),
                    synthetic_count=syn_count,
                )
            )
        else:
            repo_statuses.append(
                RepositoryFetchStatus(
                    source_name="injected_observations",
                    status="unavailable",
                    detail="isolated_fixtures_not_authorized",
                )
            )

    personal_ctx, ctx_source, ctx_notes = _resolve_personal_context(
        include_personal_relevance=request.include_personal_relevance,
        owner_id=owner_id,
        occasion=request.occasion,
        user_state_repo=user_state_repository,
        wardrobe_repo=wardrobe_repository,
        ephemeral_preferences=request.ephemeral_preferences,
    )

    corpus_index = index if index is not None else default_index()
    eval_result = k14.evaluate_trend_concept(
        term=request.concept_query.strip(),
        observations=all_observations,
        evaluation_time=now,
        index=corpus_index,
        requested_geography=request.requested_geography,
        requested_season=request.requested_season,
        user_context=personal_ctx,
        subject_attributes=request.subject_attributes,
        include_synthetic_for_isolated_test=allow_fixtures,
        policy=k14.DEFAULT_PROVISIONAL_POLICY,
    )

    provenance_classes = tuple(
        sorted({s.status for s in repo_statuses if s.status not in {"not_configured"}})
    )

    # K14.3 never authorizes customer release (reserved for K15).
    release_authorized = False
    customer_eligible = bool(eval_result.eligibility.customer_eligible and release_authorized)
    gate_status = "internal_only"

    extra_limitations = list(eval_result.limitations)
    extra_limitations.extend(ctx_notes)
    for st in repo_statuses:
        if st.status == "unavailable":
            extra_limitations.append(f"repository_unavailable:{st.source_name}")

    return TrendGuidanceResult(
        contract_version=CONTRACT_VERSION,
        evaluation=eval_result,
        window_start=start,
        window_end=end,
        evaluation_time=now,
        repository_statuses=tuple(repo_statuses),
        provenance_classes=provenance_classes,
        personal_context_source=ctx_source,
        customer_eligible=customer_eligible,
        release_authorized=release_authorized,
        gate_status=gate_status,
        validation_errors=(),
        limitations=tuple(dict.fromkeys(extra_limitations)),
    )


__all__ = [
    "CONTRACT_VERSION",
    "DEFAULT_WINDOW_DAYS",
    "EphemeralTrendPreferences",
    "MAX_WINDOW_DAYS",
    "RESULT_TYPE",
    "RepositoryFetchStatus",
    "TrendEvaluationGate",
    "TrendEvaluationRequest",
    "TrendGuidanceResult",
    "default_index",
    "evaluate_trend_guidance",
]
