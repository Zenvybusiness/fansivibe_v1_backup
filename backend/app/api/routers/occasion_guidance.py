"""Versioned K13.3 Occasion, Lifestyle, and Practical Guidance API.

Endpoints (mounted under `/v1/analysis` in `analysis.py`):
- `POST /v1/analysis/occasion/guidance/v1` (authenticated)
- `POST /v1/analysis/occasion/guidance/v1/ephemeral` (guest ephemeral)

Fail-closed by default (`get_occasion_guidance_gate` returns `None` -> 503
`knowledge_unavailable`). Never persists temporary answers, corrections,
or availability statements to UserState.
"""
from __future__ import annotations

import hmac
import json
import time
from dataclasses import replace
from datetime import date, datetime, timezone
from hashlib import sha256
from typing import Annotated, Any, Literal
from uuid import UUID

import jwt
from fastapi import APIRouter, Depends, Response
from pydantic import BaseModel, BeforeValidator, ConfigDict, Field, StrictBool, StrictInt, StringConstraints, field_validator
from sqlalchemy.orm import Session

from app.api.deps import get_current_user_id
from app.api.errors import conflict, not_found, validation
from app.api.rate_limit import ephemeral_rate_limit
from app.application import occasion_practical_guidance as guidance
from app.application import occasion_practical_intelligence as k13
from app.config import get_settings
from app.domain.ports.repositories import (
    ProductCandidateRepository,
    SavedLookRepository,
    UserEventRepository,
    UserStateRepository,
    WardrobeItemRepository,
)
from app.domain.value_objects import WeatherContext as DomainWeatherContext
from app.infrastructure.db.repositories import (
    DiscoveryRepositorySQL,
    SavedLookRepositorySQL,
    UserEventRepositorySQL,
    UserStateRepositorySQL,
    WardrobeItemRepositorySQL,
)
from app.infrastructure.db.session import get_db

router = APIRouter(prefix="/occasion/guidance/v1")

CONTRACT_VERSION = guidance.CONTRACT_VERSION
EVALUATION_VERSION = k13.EVALUATION_VERSION
RESULT_TYPE = guidance.RESULT_TYPE

_AUDIENCE = "fansivibe.occasion_guidance.v1"
_HEADER = "X-Occasion-Continuation"
_CONTINUATION_SECONDS = 900
_MAX_ANSWERS = 3

_SUPPORTED_CURRENCIES = frozenset({"INR", "USD", "EUR", "GBP", "AED", "SGD", "AUD", "CAD", "JPY"})
_CORRECTION_FIELDS = frozenset({
    "name", "category", "subcategory", "role", "colors", "material",
    "construction", "fit", "silhouette", "detailing", "finish", "coverage",
    "weather_protection", "movement_ease", "footwear_support",
    "preparation_minutes", "already_prepared", "care_instructions",
    "availability_state",
})
_EVALUATION_CORRECTION_FIELDS = frozenset({
    "preparation_time_minutes", "exposure", "max_budget", "owned_only",
})

_Text = Annotated[str, StringConstraints(strict=True, min_length=1, max_length=96)]
_OptionalText = Annotated[str, StringConstraints(strict=True, max_length=96)] | None
_Names = Annotated[tuple[_Text, ...], Field(max_length=12)]
_Properties = Annotated[dict[str, object], Field(max_length=20)]
_Purpose = Literal[
    "general_contextual_guidance",
    "garment_evaluation",
    "complete_outfit_evaluation",
    "alternative_comparison",
    "multi_context_evaluation",
]
_BudgetScope = Literal["complete_outfit", "individual_item", "unknown"]
_AvailabilityState = Literal["available", "unavailable", "in_laundry", "needs_repair", "in_storage", "unknown"]


class _Model(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class ExplicitRequirementInput(_Model):
    requirement_id: _Text
    source: Literal[
        "explicit_host_requirement",
        "explicit_employer_requirement",
        "explicit_venue_requirement",
        "safety_requirement",
        "recurring_requirement",
        "personal_boundary",
    ]
    category: Literal["dress_code", "safety", "coverage", "footwear", "other"] = "dress_code"
    value: _Text
    hard: StrictBool = True


class SelfReportedWeatherInput(_Model):
    location: _OptionalText = None
    temperature_c: Annotated[float, Field(strict=True, ge=-60.0, le=65.0, allow_inf_nan=False)] | None = None
    conditions: _Names = ()
    exposure: Literal["indoor", "outdoor", "mixed", "unknown"] = "unknown"
    is_stale: StrictBool = False


class OccasionRecordReference(_Model):
    kind: Literal["wardrobe", "catalog", "saved_look"]
    record_id: UUID


class TemporaryItemInput(_Model):
    item_id: _OptionalText = None
    name: Annotated[str, StringConstraints(strict=True, max_length=120)] | None = None
    category: _OptionalText = None
    subcategory: _OptionalText = None
    role: _OptionalText = None
    colors: _Names = ()
    material: _OptionalText = None
    construction: _OptionalText = None
    fit: _OptionalText = None
    silhouette: _OptionalText = None
    detailing: _OptionalText = None
    finish: _OptionalText = None
    coverage: _OptionalText = None
    formality_signals: _Names = ()
    aesthetics: _Names = ()
    weather_protection: _Names = ()
    movement_ease: _OptionalText = None
    footwear_support: _OptionalText = None
    preparation_minutes: Annotated[int, Field(strict=True, ge=0, le=1440)] | None = None
    already_prepared: StrictBool | None = None
    care_instructions: _Names = ()
    source: Literal["request", "temporary", "illustrative", "dream", "unknown"] = "temporary"
    owned: StrictBool | None = None
    availability_state: _AvailabilityState = "unknown"
    price: Annotated[float, Field(strict=True, ge=0.0, allow_inf_nan=False)] | None = None
    currency: Annotated[str, StringConstraints(strict=True, min_length=3, max_length=8)] | None = None
    requires_purchase: StrictBool = False
    properties: _Properties = Field(default_factory=dict)

    @field_validator("currency")
    @classmethod
    def _validate_currency(cls, value: str | None) -> str | None:
        if value is None:
            return None
        norm = value.strip().upper()
        if norm not in _SUPPORTED_CURRENCIES:
            raise ValueError(f"Unsupported currency '{value}'.")
        return norm


class OccasionAlternativeInput(_Model):
    alternative_id: _Text
    replaces_item_ids: _Names = ()
    removes_item_ids: _Names = ()
    adds_items: Annotated[tuple[TemporaryItemInput, ...], Field(max_length=6)] = ()
    adds_record_references: Annotated[tuple[OccasionRecordReference, ...], Field(max_length=6)] = ()
    preserves: _Names = ()
    conceptual_only: StrictBool = False


class MultiContextInput(_Model):
    context_id: _Text
    occasion: _OptionalText = None
    operational_vocabulary: _OptionalText = None
    operational_code: _OptionalText = None
    activity: _OptionalText = None
    venue: _OptionalText = None
    exposure: Literal["indoor", "outdoor", "mixed", "unknown"] | None = None
    explicit_requirements: Annotated[tuple[ExplicitRequirementInput, ...], Field(max_length=8)] = ()
    weather: SelfReportedWeatherInput | None = None
    preparation_time_minutes: Annotated[int, Field(strict=True, ge=0, le=1440)] | None = None
    duration_hours: Annotated[float, Field(strict=True, ge=0.0, le=720.0, allow_inf_nan=False)] | None = None


class AvailabilityOverrideInput(_Model):
    item_id: _Text
    availability_state: _AvailabilityState


class EvaluateOccasionRequest(_Model):
    operation: Literal["evaluate"] = "evaluate"
    purpose: _Purpose = "complete_outfit_evaluation"
    source_context: _OptionalText = None
    occasion: _OptionalText = None
    operational_vocabulary: _OptionalText = None
    operational_code: _OptionalText = None
    activity: _OptionalText = None
    venue: _OptionalText = None
    location: _OptionalText = None
    exposure: Literal["indoor", "outdoor", "mixed", "unknown"] | None = None
    date_or_time: _OptionalText = None
    cultural_or_regional_context: _OptionalText = None
    event_id: UUID | None = None
    allow_historical_event: StrictBool = False
    explicit_requirements: Annotated[tuple[ExplicitRequirementInput, ...], Field(max_length=12)] = ()
    desired_expression: _OptionalText = None
    temporary_practical_requirements: _Names = ()
    weather: SelfReportedWeatherInput | None = None
    preparation_time_minutes: Annotated[int, Field(strict=True, ge=0, le=1440)] | None = None
    duration_hours: Annotated[float, Field(strict=True, ge=0.0, le=720.0, allow_inf_nan=False)] | None = None
    trip_duration_days: Annotated[int, Field(strict=True, ge=1, le=365)] | None = None
    contexts: Annotated[tuple[MultiContextInput, ...], Field(max_length=6)] = ()
    record_references: Annotated[tuple[OccasionRecordReference, ...], Field(max_length=12)] = ()
    items: Annotated[tuple[TemporaryItemInput, ...], Field(max_length=12)] = ()
    selected_item_ids: _Names = ()
    preserved_item_ids: _Names = ()
    availability_overrides: Annotated[tuple[AvailabilityOverrideInput, ...], Field(max_length=12)] = ()
    alternatives: Annotated[tuple[OccasionAlternativeInput, ...], Field(max_length=6)] = ()
    max_budget: Annotated[float, Field(strict=True, ge=0.0, allow_inf_nan=False)] | None = None
    budget_currency: Annotated[str, StringConstraints(strict=True, min_length=3, max_length=8)] | None = None
    budget_scope: _BudgetScope = "complete_outfit"
    soft_budget_cap: Annotated[float, Field(strict=True, ge=0.0, allow_inf_nan=False)] | None = None
    owned_only: StrictBool = False
    no_purchase: StrictBool = False
    no_acquisition: StrictBool = False

    @field_validator("budget_currency")
    @classmethod
    def _validate_budget_currency(cls, value: str | None) -> str | None:
        if value is None:
            return None
        norm = value.strip().upper()
        if norm not in _SUPPORTED_CURRENCIES:
            raise ValueError(f"Unsupported currency '{value}'.")
        return norm


class OccasionAnswerInput(_Model):
    question_id: _Text
    value: _Text


class AnswerOccasionRequest(_Model):
    operation: Literal["answer"]
    continuation: Annotated[str, StringConstraints(strict=True, min_length=1, max_length=2048)]
    initial: EvaluateOccasionRequest
    answers: Annotated[tuple[OccasionAnswerInput, ...], Field(max_length=_MAX_ANSWERS)] = ()
    answer: OccasionAnswerInput


class CorrectOccasionRequest(_Model):
    operation: Literal["correct"]
    evaluation: EvaluateOccasionRequest
    item_id: _Text | None = None
    corrections: Annotated[dict[str, object], Field(min_length=1, max_length=10)]
    continuation: Annotated[str, StringConstraints(strict=True, min_length=1, max_length=2048)] | None = None
    answers: Annotated[tuple[OccasionAnswerInput, ...], Field(max_length=_MAX_ANSWERS)] = ()


class AlternativeOccasionRequest(_Model):
    operation: Literal["alternative"]
    evaluation: EvaluateOccasionRequest
    alternatives: Annotated[tuple[OccasionAlternativeInput, ...], Field(min_length=1, max_length=6)]
    continuation: Annotated[str, StringConstraints(strict=True, min_length=1, max_length=2048)] | None = None
    answers: Annotated[tuple[OccasionAnswerInput, ...], Field(max_length=_MAX_ANSWERS)] = ()


def _default_operation(value: object) -> object:
    if isinstance(value, dict) and "operation" not in value:
        return {**value, "operation": "evaluate"}
    return value


OccasionGuidanceRequest = Annotated[
    Annotated[
        EvaluateOccasionRequest | AnswerOccasionRequest | CorrectOccasionRequest | AlternativeOccasionRequest,
        Field(discriminator="operation"),
    ],
    BeforeValidator(_default_operation),
]


class _ContinuationState(_Model):
    evaluation_digest: str
    answers_digest: str
    answer_count: StrictInt


class OccasionGuidanceResponse(BaseModel):
    model_config = ConfigDict(extra="allow")

    result_type: Literal["occasion_practical_guidance"] = RESULT_TYPE
    contract_version: str = CONTRACT_VERSION
    evaluation_version: str = EVALUATION_VERSION
    evaluation_purpose: str
    source_context: str | None = None
    overall_status: str
    summary: str
    resolved_occasion: dict[str, Any]
    operational_mapping_status: str | None = None
    applicable_dress_requirements: dict[str, Any]
    subject_findings: dict[str, Any]
    contextual_suitability_findings: list[Any]
    practical_feasibility_findings: list[Any]
    conflicts: list[Any]
    conditional_limitations: list[str]
    budget_findings: dict[str, Any]
    currency: str | None = None
    ownership_and_availability_evidence: list[Any]
    actual_alternative_evaluations: list[Any]
    multi_context_findings: dict[str, Any]
    preserved_item_identities: list[str]
    missing_information: dict[str, Any]
    clarification_questions: list[Any]
    user_model_consumption: list[Any]
    claim_references: list[Any]
    evidence_references: list[Any]
    contextual_information_scope: dict[str, Any]
    knowledge_eligibility_state: dict[str, Any]


# ---------------------------------------------------------------------------
# Dependency Providers (fail-closed gate by default)
# ---------------------------------------------------------------------------


def get_occasion_guidance_gate() -> k13.OccasionKnowledgeEligibility | None:
    return None


def get_occasion_guidance_owner_repository(db: Session = Depends(get_db)) -> UserStateRepository:
    return UserStateRepositorySQL(db)


def get_occasion_guidance_wardrobe_repository(db: Session = Depends(get_db)) -> WardrobeItemRepository:
    return WardrobeItemRepositorySQL(db)


def get_occasion_guidance_saved_look_repository(db: Session = Depends(get_db)) -> SavedLookRepository:
    return SavedLookRepositorySQL(db)


def get_occasion_guidance_catalog_repository(db: Session = Depends(get_db)) -> ProductCandidateRepository:
    return DiscoveryRepositorySQL(db)


def get_occasion_guidance_event_repository(db: Session = Depends(get_db)) -> UserEventRepository:
    return UserEventRepositorySQL(db)


def get_occasion_guidance_weather_context() -> DomainWeatherContext | None:
    return None


# ---------------------------------------------------------------------------
# Continuation Token Helpers
# ---------------------------------------------------------------------------


def _continuation_key(owner_id: UUID | None) -> bytes:
    principal = f"owner:{owner_id}" if owner_id is not None else "guest"
    return hmac.new(
        get_settings().auth_secret.encode(),
        f"{_AUDIENCE}:{principal}".encode(),
        sha256,
    ).digest()


def _evaluation_digest(evaluation: EvaluateOccasionRequest, key: bytes) -> str:
    payload = json.dumps(
        evaluation.model_dump(mode="json"),
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )
    return hmac.new(key, payload.encode("utf-8"), sha256).hexdigest()


def _answers_digest(answers: tuple[OccasionAnswerInput, ...], key: bytes) -> str:
    payload = json.dumps(
        [a.model_dump(mode="json") for a in answers],
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )
    return hmac.new(key, payload.encode("utf-8"), sha256).hexdigest()


def _decode_continuation(token: str, key: bytes) -> tuple[_ContinuationState, int]:
    try:
        claims = jwt.decode(
            token,
            key,
            algorithms=["HS256"],
            audience=_AUDIENCE,
            options={"require": ["aud", "iat", "exp", "state"]},
        )
        return _ContinuationState.model_validate(claims["state"]), int(claims["exp"])
    except (jwt.InvalidTokenError, ValueError, TypeError, KeyError):
        raise conflict("invalid_occasion_continuation") from None


# ---------------------------------------------------------------------------
# Reference & Request Assembly
# ---------------------------------------------------------------------------


def _resolve_reference(
    ref: OccasionRecordReference,
    *,
    owner_id: UUID | None,
    wardrobe_records: dict[str, Any],
    saved_looks: SavedLookRepository | None,
    catalog: ProductCandidateRepository | None,
    availability_map: dict[str, str],
) -> list[k13.PracticalGarmentItem]:
    if ref.kind == "wardrobe":
        if owner_id is None:
            raise not_found()
        rec = wardrobe_records.get(str(ref.record_id))
        if rec is None or getattr(rec, "user_id", None) != owner_id:
            raise not_found()
        return [guidance.item_from_wardrobe(rec, availability_override=availability_map.get(str(ref.record_id)))]

    if ref.kind == "saved_look":
        if owner_id is None or saved_looks is None:
            raise not_found()
        look = saved_looks.get_for_user(user_id=owner_id, saved_look_id=ref.record_id)
        if look is None or getattr(look, "user_id", owner_id) != owner_id:
            raise not_found()
        snapshot = getattr(look, "snapshot", None) if isinstance(getattr(look, "snapshot", None), dict) else {}
        raw_items = getattr(look, "items", None) or getattr(look, "components", None) or snapshot.get("items") or snapshot.get("components") or ()
        return [
            guidance.item_from_saved_look_component(comp, wardrobe_records=wardrobe_records)
            for comp in raw_items
        ]

    if ref.kind == "catalog":
        if catalog is None:
            raise not_found()
        product = None
        if hasattr(catalog, "get_by_id"):
            product = catalog.get_by_id(ref.record_id)
        elif hasattr(catalog, "get_products_by_ids"):
            found = catalog.get_products_by_ids([ref.record_id])
            product = found[0] if found else None
        if product is None:
            raise not_found()
        return [guidance.item_from_catalog(product)]

    raise not_found()


def _build_k13_request(
    payload: EvaluateOccasionRequest,
    *,
    owner_id: UUID | None = None,
    owners: UserStateRepository | None = None,
    wardrobe: WardrobeItemRepository | None = None,
    saved_looks: SavedLookRepository | None = None,
    catalog: ProductCandidateRepository | None = None,
    events: UserEventRepository | None = None,
    provider_weather: DomainWeatherContext | None = None,
    eligibility: k13.OccasionKnowledgeEligibility,
) -> tuple[k13.OccasionPracticalRequest, dict[str, Any]]:
    availability_map = {a.item_id: a.availability_state for a in payload.availability_overrides}
    wardrobe_records: dict[str, Any] = {}
    wardrobe_list: list[Any] = []
    meta: dict[str, Any] = {
        "budget_currency": payload.budget_currency,
        "incomplete_wardrobe_retrieval": False,
        "retrieved_wardrobe_count": None,
        "total_wardrobe_count": None,
        "event_context": None,
    }

    if owner_id is None:
        if payload.record_references or payload.event_id is not None or any(a.adds_record_references for a in payload.alternatives):
            raise not_found()
        user_ctx = guidance.guest_user_context()
    else:
        profile = owners.get_profile(user_id=owner_id) if owners is not None else None
        if wardrobe is not None:
            wardrobe_list, complete, total_w, _ = guidance.load_owner_wardrobe(owner_id, wardrobe)
            wardrobe_records = {
                str(getattr(r, "id", None) or getattr(r, "item_id", "")): r
                for r in wardrobe_list
                if getattr(r, "id", None) or getattr(r, "item_id", None)
            }
            if not complete:
                meta["incomplete_wardrobe_retrieval"] = True
                meta["retrieved_wardrobe_count"] = len(wardrobe_list)
                meta["total_wardrobe_count"] = total_w
        user_ctx = guidance.user_context_from_owner(profile, wardrobe_list)
        if meta["budget_currency"] is None and user_ctx.budget_currency:
            meta["budget_currency"] = user_ctx.budget_currency

    resolved_items: list[k13.PracticalGarmentItem] = []
    for ref in payload.record_references:
        resolved_items.extend(
            _resolve_reference(
                ref,
                owner_id=owner_id,
                wardrobe_records=wardrobe_records,
                saved_looks=saved_looks,
                catalog=catalog,
                availability_map=availability_map,
            )
        )
    for temp in payload.items:
        item = guidance.item_from_temporary(temp)
        if item.item_id and item.item_id in availability_map:
            item = replace(item, availability_state=availability_map[item.item_id])
        resolved_items.append(item)

    # Event resolution
    eff_occasion = payload.occasion
    eff_location = payload.location
    if payload.event_id is not None:
        if owner_id is None or events is None:
            raise not_found()
        ev = events.get_for_user(user_id=owner_id, event_id=payload.event_id)
        if ev is None or getattr(ev, "user_id", owner_id) != owner_id:
            raise not_found()
        ev_ctx = guidance.resolve_event_context(ev)
        if ev_ctx["is_historical"] and not payload.allow_historical_event:
            ev_ctx["ignored_as_expired"] = True
        else:
            eff_occasion = eff_occasion or ev_ctx["event_type"]
            eff_location = eff_location or ev_ctx["location"]
        meta["event_context"] = ev_ctx

    # Weather resolution (provider weather takes precedence over self-reported)
    occasion_date: date | None = None
    if meta["event_context"] and meta["event_context"].get("event_date"):
        try:
            occasion_date = date.fromisoformat(str(meta["event_context"]["event_date"]))
        except ValueError:
            occasion_date = None
    elif payload.date_or_time:
        try:
            occasion_date = date.fromisoformat(payload.date_or_time.strip()[:10])
        except ValueError:
            occasion_date = None

    weather_ctx = guidance.resolve_weather_context(
        provider_weather,
        self_reported=payload.weather.model_dump() if payload.weather is not None else None,
        occasion_date=occasion_date,
    )

    # Alternatives resolution
    alt_specs: list[k13.PracticalAlternativeSpec] = []
    for alt in payload.alternatives:
        adds: list[k13.PracticalGarmentItem] = []
        for ref in alt.adds_record_references:
            adds.extend(
                _resolve_reference(
                    ref,
                    owner_id=owner_id,
                    wardrobe_records=wardrobe_records,
                    saved_looks=saved_looks,
                    catalog=catalog,
                    availability_map=availability_map,
                )
            )
        for temp in alt.adds_items:
            adds.append(guidance.item_from_temporary(temp))
        alt_specs.append(
            k13.PracticalAlternativeSpec(
                alternative_id=alt.alternative_id,
                replaces_item_ids=alt.replaces_item_ids,
                removes_item_ids=alt.removes_item_ids,
                adds_items=tuple(adds),
                preserves=alt.preserves,
                conceptual_only=alt.conceptual_only,
            )
        )

    req_specs = tuple(
        k13.ExplicitRequirement(
            requirement_id=r.requirement_id,
            source=r.source,
            category=r.category,
            value=r.value,
            hard=r.hard,
        )
        for r in payload.explicit_requirements
    )
    ctx_specs = tuple(
        k13.MultiContextSpec(
            context_id=c.context_id,
            occasion=c.occasion,
            operational_vocabulary=c.operational_vocabulary,
            operational_code=c.operational_code,
            activity=c.activity,
            venue=c.venue,
            exposure=c.exposure,
            explicit_requirements=tuple(
                k13.ExplicitRequirement(r.requirement_id, r.source, r.category, r.value, r.hard)
                for r in c.explicit_requirements
            ),
            weather=guidance.resolve_weather_context(
                None,
                self_reported=c.weather.model_dump() if c.weather is not None else None,
            ) if c.weather is not None else None,
            preparation_time_minutes=c.preparation_time_minutes,
            duration_hours=c.duration_hours,
        )
        for c in payload.contexts
    )

    eval_index = guidance.default_index()
    k11_findings, k12_findings = guidance.resolve_lower_evaluator_findings(
        resolved_items,
        occasion=eff_occasion,
        desired_expression=payload.desired_expression,
        user_context=user_ctx,
        eligibility=eligibility,
        evaluation_index=eval_index,
    )

    k13_req = k13.OccasionPracticalRequest(
        purpose=payload.purpose,
        occasion=eff_occasion,
        operational_vocabulary=payload.operational_vocabulary,
        operational_code=payload.operational_code,
        activity=payload.activity,
        venue=payload.venue,
        location=eff_location,
        exposure=payload.exposure,
        date_or_time=payload.date_or_time,
        cultural_or_regional_context=payload.cultural_or_regional_context,
        explicit_requirements=req_specs,
        desired_expression=payload.desired_expression,
        temporary_practical_requirements=payload.temporary_practical_requirements,
        weather=weather_ctx,
        preparation_time_minutes=payload.preparation_time_minutes,
        duration_hours=payload.duration_hours,
        trip_duration_days=payload.trip_duration_days,
        contexts=ctx_specs,
        items=tuple(resolved_items),
        selected_item_ids=payload.selected_item_ids,
        preserved_item_ids=payload.preserved_item_ids,
        alternatives=tuple(alt_specs),
        inventory_completeness="incomplete" if meta["incomplete_wardrobe_retrieval"] else ("complete" if owner_id is not None else "unknown"),
        max_budget=payload.max_budget,
        budget_currency=payload.budget_currency,
        soft_budget_cap=payload.soft_budget_cap,
        owned_only=payload.owned_only,
        no_purchase=payload.no_purchase,
        no_acquisition=payload.no_acquisition,
        user_context=user_ctx,
        k11_findings=k11_findings,
        k12_findings=k12_findings,
        knowledge_eligibility=eligibility,
        evaluation_index=eval_index,
    )
    return k13_req, meta


def _verify_and_replay(
    *,
    token: str,
    initial: EvaluateOccasionRequest,
    answers: tuple[OccasionAnswerInput, ...],
    key: bytes,
    owner_id: UUID | None,
    owners: UserStateRepository | None,
    wardrobe: WardrobeItemRepository | None,
    saved_looks: SavedLookRepository | None,
    catalog: ProductCandidateRepository | None,
    events: UserEventRepository | None,
    provider_weather: DomainWeatherContext | None,
    eligibility: k13.OccasionKnowledgeEligibility,
    require_answer_slot: bool = False,
) -> tuple[k13.OccasionPracticalInteraction, k13.OccasionPracticalRequest, dict[str, Any], str, int]:
    continuation, expires = _decode_continuation(token, key)
    if require_answer_slot and continuation.answer_count >= _MAX_ANSWERS:
        raise conflict("occasion_continuation_limit")
    if len(answers) != continuation.answer_count:
        raise conflict("occasion_continuation_history_mismatch")
    if not hmac.compare_digest(continuation.answers_digest, _answers_digest(answers, key)):
        raise conflict("occasion_continuation_history_mismatch")
    if not hmac.compare_digest(
        continuation.evaluation_digest, _evaluation_digest(initial, key)
    ):
        raise conflict("occasion_continuation_binding_mismatch")
    req, meta = _build_k13_request(
        initial,
        owner_id=owner_id,
        owners=owners,
        wardrobe=wardrobe,
        saved_looks=saved_looks,
        catalog=catalog,
        events=events,
        provider_weather=provider_weather,
        eligibility=eligibility,
    )
    interaction = k13.OccasionPracticalInteraction.create(req)
    for prior in answers:
        try:
            interaction = interaction.answer(prior.question_id, prior.value)
        except ValueError:
            raise conflict("stale_occasion_continuation") from None
    return interaction, req, meta, continuation.evaluation_digest, expires


def _execute(
    payload: OccasionGuidanceRequest,
    *,
    response: Response,
    owner_id: UUID | None = None,
    owners: UserStateRepository | None = None,
    wardrobe: WardrobeItemRepository | None = None,
    saved_looks: SavedLookRepository | None = None,
    catalog: ProductCandidateRepository | None = None,
    events: UserEventRepository | None = None,
    provider_weather: DomainWeatherContext | None = None,
    eligibility: k13.OccasionKnowledgeEligibility,
) -> OccasionGuidanceResponse:
    key = _continuation_key(owner_id)
    now = int(time.time())

    if isinstance(payload, EvaluateOccasionRequest):
        initial = payload
        answers: tuple[OccasionAnswerInput, ...] = ()
        digest = _evaluation_digest(initial, key)
        expires = now + _CONTINUATION_SECONDS
        req, meta = _build_k13_request(
            initial,
            owner_id=owner_id,
            owners=owners,
            wardrobe=wardrobe,
            saved_looks=saved_looks,
            catalog=catalog,
            events=events,
            provider_weather=provider_weather,
            eligibility=eligibility,
        )
        interaction = k13.OccasionPracticalInteraction.create(req)
        evaluation = interaction.evaluation

    elif isinstance(payload, AnswerOccasionRequest):
        initial = payload.initial
        interaction, req, meta, digest, expires = _verify_and_replay(
            token=payload.continuation,
            initial=initial,
            answers=payload.answers,
            key=key,
            owner_id=owner_id,
            owners=owners,
            wardrobe=wardrobe,
            saved_looks=saved_looks,
            catalog=catalog,
            events=events,
            provider_weather=provider_weather,
            eligibility=eligibility,
            require_answer_slot=True,
        )
        answers = (*payload.answers, payload.answer)
        try:
            interaction = interaction.answer(payload.answer.question_id, payload.answer.value)
        except ValueError as exc:
            raise validation([{"field": "answer", "message": str(exc)}]) from None
        evaluation = interaction.evaluation

    elif isinstance(payload, CorrectOccasionRequest):
        allowed_fields = _EVALUATION_CORRECTION_FIELDS if payload.item_id is None else _CORRECTION_FIELDS
        bad_fields = set(payload.corrections.keys()) - allowed_fields
        if bad_fields:
            raise validation([{
                "field": "corrections",
                "message": f"Unsupported or protected correction fields: {', '.join(sorted(bad_fields))}",
            }])
        initial = payload.evaluation
        if payload.continuation is not None:
            answers = payload.answers
            interaction, req, meta, digest, expires = _verify_and_replay(
                token=payload.continuation,
                initial=initial,
                answers=answers,
                key=key,
                owner_id=owner_id,
                owners=owners,
                wardrobe=wardrobe,
                saved_looks=saved_looks,
                catalog=catalog,
                events=events,
                provider_weather=provider_weather,
                eligibility=eligibility,
            )
        else:
            answers = ()
            digest = _evaluation_digest(initial, key)
            expires = now + _CONTINUATION_SECONDS
            req, meta = _build_k13_request(
                initial,
                owner_id=owner_id,
                owners=owners,
                wardrobe=wardrobe,
                saved_looks=saved_looks,
                catalog=catalog,
                events=events,
                provider_weather=provider_weather,
                eligibility=eligibility,
            )
            interaction = k13.OccasionPracticalInteraction.create(req)

        if payload.item_id is None:
            try:
                evaluation = interaction.correct_requirement(**payload.corrections).evaluation
            except (ValueError, TypeError) as exc:
                raise validation([{"field": "corrections", "message": str(exc)}]) from None
        else:
            target_item = next((i for i in req.items if i.effective_id() == payload.item_id), None)
            if target_item is not None and target_item.evidence_source in {"wardrobe", "catalog", "saved_look"}:
                non_avail = set(payload.corrections.keys()) - {"availability_state"}
                if non_avail:
                    raise validation([{
                        "field": "corrections",
                        "message": "Temporary corrections cannot overwrite authoritative wardrobe or catalog fields.",
                    }])
            try:
                evaluation = interaction.correct_item(
                    payload.item_id, **payload.corrections
                ).evaluation
            except ValueError as exc:
                raise validation([{"field": "corrections", "message": str(exc)}]) from None

    elif isinstance(payload, AlternativeOccasionRequest):
        if payload.continuation is not None:
            answers = payload.answers
            interaction, req, meta, _, expires = _verify_and_replay(
                token=payload.continuation,
                initial=payload.evaluation,
                answers=answers,
                key=key,
                owner_id=owner_id,
                owners=owners,
                wardrobe=wardrobe,
                saved_looks=saved_looks,
                catalog=catalog,
                events=events,
                provider_weather=provider_weather,
                eligibility=eligibility,
            )
            initial = payload.evaluation.model_copy(update={"alternatives": payload.alternatives})
            digest = _evaluation_digest(initial, key)
            alt_req = _build_k13_request(
                initial,
                owner_id=owner_id,
                owners=owners,
                wardrobe=wardrobe,
                saved_looks=saved_looks,
                catalog=catalog,
                events=events,
                provider_weather=provider_weather,
                eligibility=eligibility,
            )[0]
            # Preserve answered interaction state alongside alternatives
            updated_req = replace(
                interaction.request,
                alternatives=alt_req.alternatives,
            )
            evaluation = k13.evaluate_occasion_practical(updated_req)
            interaction = replace(interaction, request=updated_req, evaluation=evaluation)
        else:
            initial = payload.evaluation.model_copy(update={"alternatives": payload.alternatives})
            answers = ()
            digest = _evaluation_digest(initial, key)
            expires = now + _CONTINUATION_SECONDS
            req, meta = _build_k13_request(
                initial,
                owner_id=owner_id,
                owners=owners,
                wardrobe=wardrobe,
                saved_looks=saved_looks,
                catalog=catalog,
                events=events,
                provider_weather=provider_weather,
                eligibility=eligibility,
            )
            evaluation = k13.evaluate_occasion_practical(req)
            interaction = k13.OccasionPracticalInteraction(req, evaluation)
    else:
        raise validation([{"field": "operation", "message": "Unsupported operation."}])

    if evaluation.overall_status == "knowledge_unavailable":
        response.status_code = 503
    elif owner_id is not None and (evaluation.clarification_questions or answers) and len(answers) < _MAX_ANSWERS:
        state = _ContinuationState(
            evaluation_digest=digest,
            answers_digest=_answers_digest(answers, key),
            answer_count=len(answers),
        )
        response.headers[_HEADER] = jwt.encode(
            {"aud": _AUDIENCE, "iat": now, "exp": expires, "state": state.model_dump(mode="json")},
            key,
            algorithm="HS256",
        )
        response.headers["Access-Control-Expose-Headers"] = _HEADER

    projected = guidance.project(evaluation, source_context=initial.source_context, **meta)
    projected["decision_request_context"] = k13.decision_request_context(interaction.request)
    return OccasionGuidanceResponse(**projected)


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------


@router.post(
    "/ephemeral",
    response_model=OccasionGuidanceResponse,
    responses={503: {"model": OccasionGuidanceResponse}},
)
def guest_occasion_guidance(
    payload: OccasionGuidanceRequest,
    response: Response,
    _: None = Depends(ephemeral_rate_limit),
    gate: k13.OccasionKnowledgeEligibility | None = Depends(get_occasion_guidance_gate),
    catalog: ProductCandidateRepository = Depends(get_occasion_guidance_catalog_repository),
    provider_weather: DomainWeatherContext | None = Depends(get_occasion_guidance_weather_context),
) -> OccasionGuidanceResponse:
    response.headers["Cache-Control"] = "no-store"
    if isinstance(payload, AnswerOccasionRequest) or getattr(payload, "continuation", None) is not None:
        raise validation([{
            "field": "operation",
            "message": "Guest continuation is not supported on ephemeral evaluations.",
        }])
    if gate is None:
        response.status_code = 503
        eval_payload = (
            payload if isinstance(payload, EvaluateOccasionRequest)
            else payload.initial if isinstance(payload, AnswerOccasionRequest)
            else payload.evaluation
        )
        return OccasionGuidanceResponse(**guidance.unavailable_payload(
            evaluation_purpose=eval_payload.purpose,
            source_context=eval_payload.source_context,
        ))
    return _execute(
        payload,
        response=response,
        catalog=catalog,
        provider_weather=provider_weather,
        eligibility=gate,
    )


@router.post(
    "",
    response_model=OccasionGuidanceResponse,
    responses={503: {"model": OccasionGuidanceResponse}},
)
def owner_occasion_guidance(
    payload: OccasionGuidanceRequest,
    response: Response,
    owner_id: UUID = Depends(get_current_user_id),
    owners: UserStateRepository = Depends(get_occasion_guidance_owner_repository),
    wardrobe: WardrobeItemRepository = Depends(get_occasion_guidance_wardrobe_repository),
    saved_looks: SavedLookRepository = Depends(get_occasion_guidance_saved_look_repository),
    catalog: ProductCandidateRepository = Depends(get_occasion_guidance_catalog_repository),
    events: UserEventRepository = Depends(get_occasion_guidance_event_repository),
    provider_weather: DomainWeatherContext | None = Depends(get_occasion_guidance_weather_context),
    gate: k13.OccasionKnowledgeEligibility | None = Depends(get_occasion_guidance_gate),
) -> OccasionGuidanceResponse:
    response.headers["Cache-Control"] = "no-store"
    if gate is None:
        response.status_code = 503
        eval_payload = (
            payload if isinstance(payload, EvaluateOccasionRequest)
            else payload.initial if isinstance(payload, AnswerOccasionRequest)
            else payload.evaluation
        )
        return OccasionGuidanceResponse(**guidance.unavailable_payload(
            evaluation_purpose=eval_payload.purpose,
            source_context=eval_payload.source_context,
        ))
    return _execute(
        payload,
        response=response,
        owner_id=owner_id,
        owners=owners,
        wardrobe=wardrobe,
        saved_looks=saved_looks,
        catalog=catalog,
        events=events,
        provider_weather=provider_weather,
        eligibility=gate,
    )
