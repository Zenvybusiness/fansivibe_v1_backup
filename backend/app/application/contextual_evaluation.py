"""Internal contextual findings over a resolved D1 request and trusted evaluations."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from datetime import date, datetime, timezone
from math import isfinite
from types import MappingProxyType
from typing import TYPE_CHECKING, Literal

from app.application.occasion_practical_intelligence import (
    ExplicitRequirement,
    OccasionPracticalRequest,
    PracticalUserContext,
    _evaluate_comfort_and_time,
    PracticalGarmentItem,
    _evaluate_dress_codes_and_conflicts,
)
from app.application.occasion_practical_guidance import default_index, item_from_wardrobe
from app.config import get_settings
from app.data.ffo import corpus, occasion_practical_access
from app.domain.ports.repositories import WardrobeItemRecord
from app.domain.services.appearance_evaluation import (
    CONDITIONAL_FEASIBILITY,
    CONFLICTING_INFORMATION,
    INFORMATION_AVAILABLE,
    INELIGIBLE_KNOWLEDGE,
    NOT_EVALUATED,
    POLICY_BLOCKED,
    SUPPORTED_COMPATIBLE,
    SUPPORTED_CONSTRAINT,
    SUPPORTED_FEASIBLE,
    SUPPORTED_INCOMPATIBLE,
    UNKNOWN,
    UNSUPPORTED_KNOWLEDGE,
    DimensionEvaluation,
)
from app.domain.services.decision_context import DecisionContext, RequestContext
from app.domain.services.combined_appearance_evaluation import (
    CombinedAppearanceHarmonyResult,
    CombinedAppearanceRequest,
)
from app.domain.services.fashion_evaluation import (
    FashionCandidateEvaluation,
    FashionCandidateInput,
    FashionEvaluationResult,
)
from app.domain.services.material_evaluation import (
    MaterialEvaluationResult,
    evaluate_contextual_material_requirements,
)
from app.domain.services.outfit_evaluation import OutfitComponentInput, evaluate_outfit_budget
from app.domain.practical_constraints import CURRENCIES
from app.domain.services.analysis_rules import _weather_points
from app.domain.services.context_builder import ContextBuildResult, OwnerIsolationError


if TYPE_CHECKING:
    from app.application.decision_composition import SharedDecisionSession


@dataclass(frozen=True)
class ContextualEvaluation:
    candidate_id: str
    context_result: ContextBuildResult
    evaluation_time: datetime
    dimensions: Mapping[str, DimensionEvaluation]
    knowledge_snapshot_digest: str
    usage_purpose: Literal["decision_evaluation"] = "decision_evaluation"
    is_synthetic: bool = False
    is_test_only: bool = False
    customer_eligible: Literal[False] = False

    def __post_init__(self) -> None:
        object.__setattr__(self, "dimensions", MappingProxyType(dict(self.dimensions)))


def _finding(dimension: str, status: str, reason: str, *fields: str) -> DimensionEvaluation:
    return DimensionEvaluation(
        dimension, status, reasons=(reason,), consumed_personal_fields=fields
    )


def _label(value: str | None) -> str:
    return (value or "").strip().lower().replace("-", "_").replace(" ", "_")


def _occasion_findings(
    request: RequestContext,
    index: dict,
    *,
    candidate_occasions: tuple[str | None, ...] = (),
    items: tuple[PracticalGarmentItem, ...] = (),
    concept_suitability: DimensionEvaluation | None = None,
    recurring_dress: tuple[str, ...] | None = None,
) -> tuple[DimensionEvaluation, ...]:
    occasion_field = "request.occasion"
    event_field = "request.dated_event_type"
    occasion = occasion_practical_access.resolve_occasion(index, request.occasion)
    event = occasion_practical_access.resolve_occasion(index, request.dated_event_type)

    def equivalent(left: dict, right: dict) -> bool:
        return bool(
            left["canonical_id"]
            and left["canonical_id"] == right["canonical_id"]
            and left["resolution"] in {"exact", "alias"}
            and right["resolution"] in {"exact", "alias"}
            and left["identity"]["status"] == right["identity"]["status"] == "published"
        )

    def match(left: str | None, right: str | None) -> bool:
        return bool(left and right and (_label(left) == _label(right)))

    if request.occasion and request.dated_event_type and not (
        match(request.occasion, request.dated_event_type) or equivalent(occasion, event)
    ):
        occasion_result = DimensionEvaluation(
            "occasion_suitability", CONFLICTING_INFORMATION,
            consumed_personal_fields=(occasion_field, event_field),
            policy_blockers=("POL-09",),
            reasons=("occasion_event_precedence_unresolved",),
        )
    elif not request.occasion and not request.dated_event_type:
        occasion_result = _finding("occasion_suitability", UNKNOWN, "occasion_unset")
    else:
        target = request.occasion or request.dated_event_type
        field = occasion_field if request.occasion else event_field
        resolved = occasion if request.occasion else event
        if resolved["resolution"] == "ambiguous":
            occasion_result = _finding(
                "occasion_suitability", CONFLICTING_INFORMATION, "ambiguous_occasion", field
            )
        elif candidate_occasions and all(match(value, target) for value in candidate_occasions):
            occasion_result = _finding(
                "occasion_suitability", SUPPORTED_COMPATIBLE, "explicit_candidate_occasion_match", field
            )
        elif concept_suitability is not None and request.occasion:
            occasion_result = concept_suitability
        elif resolved.get("identity") and resolved["identity"]["status"] != "published":
            occasion_result = _finding(
                "occasion_suitability", INELIGIBLE_KNOWLEDGE, "occasion_identity_only", field
            )
        else:
            occasion_result = _finding(
                "occasion_suitability", UNSUPPORTED_KNOWLEDGE,
                "no_applicable_candidate_occasion_relationship", field,
            )

    event_fields = tuple(
        f"request.{name}" for name in ("dated_event_type", "dated_event_date", "dated_event_time")
        if getattr(request, name) is not None
    )
    event_result = _finding(
        "event_applicability",
        INFORMATION_AVAILABLE if event_fields else NOT_EVALUATED,
        "event_context_available" if event_fields else "no_dated_event",
        *event_fields,
    )
    requirement_field = "request.dress_requirement_override"
    codes = request.dress_requirement_override
    if codes is None and recurring_dress:
        dress = _finding(
            "dress_requirement_suitability", INFORMATION_AVAILABLE,
            "recurring_dress_requirement_available",
            "lifestyle.owner_context.dress_requirements",
        )
    elif not codes:
        dress = _finding(
            "dress_requirement_suitability", NOT_EVALUATED,
            "dress_requirement_cleared" if codes == () else "no_situational_dress_requirement",
            *((requirement_field,) if codes == () else ()),
        )
    else:
        reqs = {
            "explicit_situational": tuple(
                ExplicitRequirement(f"request_{i}", requirement_field, "dress_code", code)
                for i, code in enumerate(codes)
            ),
            "recurring_requirements": (),
            "safety_requirements": (),
            "personal_boundaries": (),
        }
        _, _, conflicts, _ = _evaluate_dress_codes_and_conflicts(index, reqs, items)
        hard_conflicts = tuple(
            conflict.conflict_id for conflict in conflicts
            if conflict.conflict_id != "conflicting_hard_dress_codes"
        )
        if hard_conflicts:
            dress = DimensionEvaluation(
                "dress_requirement_suitability", SUPPORTED_INCOMPATIBLE,
                consumed_personal_fields=(requirement_field,), reasons=hard_conflicts,
            )
        elif conflicts or (
            recurring_dress and {_label(v) for v in recurring_dress} != {_label(v) for v in codes}
        ):
            dress = DimensionEvaluation(
                "dress_requirement_suitability", POLICY_BLOCKED,
                consumed_personal_fields=(requirement_field,),
                policy_blockers=("POL-09",),
                reasons=("dress_requirement_precedence_unresolved",),
            )
        elif len(codes) == 1 and items and all(
            _label(codes[0]) in item.formality_signals for item in items
        ):
            dress = _finding(
                "dress_requirement_suitability", CONDITIONAL_FEASIBILITY,
                "declared_formality_matches_requirement_full_compliance_unverified", requirement_field,
            )
        else:
            dress = _finding(
                "dress_requirement_suitability", UNKNOWN, "complete_dress_compliance_unverified",
                requirement_field,
            )
    if request.occasion or request.dated_event_type:
        identity_notes = tuple(
            f"{field}:{resolution['resolution']}:{resolution['canonical_id'] or 'unresolved'}"
            for field, value, resolution in (
                (occasion_field, request.occasion, occasion),
                (event_field, request.dated_event_type, event),
            ) if value
        )
        occasion_result = replace(
            occasion_result, evidence_notes=(*occasion_result.evidence_notes, *identity_notes),
        )
    return occasion_result, event_result, dress


def _environment(
    context: ContextBuildResult,
    items: tuple[PracticalGarmentItem, ...],
    evaluation_time: datetime,
) -> DimensionEvaluation:
    name = "environmental_suitability"
    field = "request.weather"
    request = context.context.request
    weather = request.weather
    trace = context.trace.fields.get(field)
    if weather is None:
        return _finding(name, UNKNOWN, "weather_unset")
    if request.dated_event_date:
        try:
            date.fromisoformat(request.dated_event_date)
        except ValueError:
            return _finding(name, UNKNOWN, "invalid_event_date", field, "request.dated_event_date")
    # The domain value holds a forecast timestamp, including for near-current data.
    # A future forecast with no event cannot establish present conditions.
    forecast = weather.forecast_timestamp
    if forecast.tzinfo is None:
        forecast = forecast.replace(tzinfo=timezone.utc)
    if not request.dated_event_date and forecast > evaluation_time:
        return _finding(name, UNKNOWN, "future_forecast_without_event", field)
    if trace is None or trace.selection_reason != "weather_fresh_within_max_age":
        return _finding(name, UNKNOWN, "weather_stale_or_freshness_unverified", field)
    if weather.is_raining and any("waterproof" in item.weather_protection for item in items):
        return _finding(
            name, CONDITIONAL_FEASIBILITY,
            "verified_waterproof_component_in_rain_exposure_and_location_unverified", field,
        )
    if not items:
        return _finding(name, INFORMATION_AVAILABLE, "weather_available_without_fashion_candidate", field)
    advisory = _weather_points(
        [{"category": item.category, "material": item.material} for item in items], weather
    )
    reason = (
        "legacy_weather_advisory_positive" if advisory > 0 else
        "legacy_weather_advisory_negative" if advisory < 0 else
        "no_applicable_verified_environmental_relationship"
    )
    return _finding(name, INFORMATION_AVAILABLE, reason, field)


def _activity_and_lifestyle(
    context: DecisionContext,
    items: tuple[PracticalGarmentItem, ...],
    candidate_activities: tuple[str | None, ...],
) -> tuple[DimensionEvaluation, DimensionEvaluation]:
    owner = context.lifestyle.owner_context
    activity = context.request.activity
    request = OccasionPracticalRequest(
        activity=activity,
        user_context=PracticalUserContext(
            daily_routine=owner.daily_routine,
            regular_activities=owner.regular_activities,
            comfort_requirements=owner.comfort_requirements,
        ),
    )
    activity_only = replace(request, user_context=PracticalUserContext())
    _, _, _, _, activity_conflicts = _evaluate_comfort_and_time(activity_only, items)
    if not activity:
        activity_result = _finding("activity_suitability", NOT_EVALUATED, "activity_unset")
    elif activity_conflicts:
        activity_result = _finding(
            "activity_suitability", SUPPORTED_CONSTRAINT, "explicit_movement_limitation",
            "request.activity",
        )
    elif any(_label(tag) == _label(activity) for tag in candidate_activities):
        activity_result = _finding(
            "activity_suitability", CONDITIONAL_FEASIBILITY,
            "candidate_activity_match_without_complete_functional_verification", "request.activity",
        )
    else:
        activity_result = _finding(
            "activity_suitability", UNKNOWN, "activity_capabilities_unverified", "request.activity"
        )

    fields = tuple(
        f"lifestyle.owner_context.{name}"
        for name in (
            "daily_routine", "work_environment", "regular_activities",
            "comfort_requirements", "dress_requirements", "lifestyle_note",
        )
        if getattr(owner, name) is not None
    )
    owner_only = replace(request, activity=None)
    _, _, _, _, owner_conflicts = _evaluate_comfort_and_time(owner_only, items)
    if owner_conflicts:
        lifestyle = _finding(
            "lifestyle_suitability", SUPPORTED_CONSTRAINT,
            "explicit_comfort_or_movement_constraint", *fields,
        )
    else:
        lifestyle = _finding(
            "lifestyle_suitability", INFORMATION_AVAILABLE if fields else UNKNOWN,
            "lifestyle_information_without_verified_compatibility" if fields else "lifestyle_unset",
            *fields,
        )
    return activity_result, lifestyle


def _practical_findings(
    context: DecisionContext,
    materials: tuple[MaterialEvaluationResult, ...],
    parts: tuple[FashionCandidateInput | OutfitComponentInput, ...],
) -> tuple[DimensionEvaluation, ...]:
    findings = []
    by_id = {
        part.component_id if isinstance(part, OutfitComponentInput) else part.candidate_id: part
        for part in parts
    }
    for material in materials:
        part = by_id.get(material.candidate_id)
        features = {}
        if part and part.source_kind in {"catalog_product", "wardrobe_item"}:
            features = {
                name: value for name, value in {
                    **part.practical_features, **part.functional_characteristics,
                }.items() if isinstance(value, bool)
            }
        findings.extend(evaluate_contextual_material_requirements(
            candidate_id=material.candidate_id,
            composition_state=material.composition_state,
            practical_restrictions=context.lifestyle.practical_restrictions,
            verified_functional_features=features,
        ))
        preference = material.personal_material_preference_alignment
        if (
            "preferences.explicit_style_preferences.excluded_materials" in preference.consumed_personal_fields
            and preference.status in {
                SUPPORTED_INCOMPATIBLE, SUPPORTED_CONSTRAINT, UNKNOWN, CONFLICTING_INFORMATION,
            }
        ):
            findings.append(replace(preference, dimension=f"material_exclusions:{material.candidate_id}"))
    if not findings:
        provided = context.lifestyle.practical_restrictions is not None
        findings.append(_finding(
            "practical_restrictions", UNKNOWN if provided else NOT_EVALUATED,
            "restriction_compliance_unverified" if provided else "no_practical_restriction",
            *(("lifestyle.practical_restrictions",) if provided else ()),
        ))
    return tuple(findings)


def _affordability(
    name: str,
    cap: float | None,
    currency: str | None,
    field: str,
    *,
    components: tuple[OutfitComponentInput, ...],
    price: float | None,
    candidate_currency: str | None,
    owned: bool,
) -> DimensionEvaluation:
    if cap is None:
        return _finding(name, NOT_EVALUATED, "budget_unset")

    def valid_amount(value: float | None) -> bool:
        return type(value) in (int, float) and isfinite(value) and value >= 0

    def currency_code(value: str | None) -> str:
        return (value or "").strip().upper()

    if not valid_amount(cap):
        return _finding(name, UNKNOWN, "invalid_budget_cap", field)

    purchases = {}
    for component in components:
        if component.source_kind == "wardrobe_item":
            continue
        terms = (component.price, currency_code(component.currency))
        if component.component_id in purchases and purchases[component.component_id] != terms:
            return _finding(name, UNKNOWN, "conflicting_duplicate_purchase_terms", field)
        purchases[component.component_id] = terms

    monetary_inputs = list(purchases.values())
    if not components and not owned:
        monetary_inputs.append((price, currency_code(candidate_currency)))
    if any(not valid_amount(amount) for amount, _ in monetary_inputs):
        return _finding(name, UNKNOWN, "missing_or_invalid_purchase_price", field)

    currencies = {code for _, code in monetary_inputs}
    if monetary_inputs and (currency_code(currency) not in CURRENCIES or currencies - CURRENCIES.keys()):
        return _finding(name, UNKNOWN, "missing_or_unsupported_currency", field)

    summary = evaluate_outfit_budget(
        components=components,
        fallback_price=0.0 if owned else price,
        fallback_currency=None if owned else candidate_currency,
        request_budget_cap=cap,
        request_budget_currency=currency,
    )
    if summary.total_catalog_price is not None and not valid_amount(summary.total_catalog_price):
        return _finding(name, UNKNOWN, "invalid_purchase_subtotal", field)
    if summary.within_budget is None:
        return _finding(
            name, UNKNOWN,
            "mixed_purchase_currencies" if summary.mixed_currencies else "budget_currency_mismatch",
            field,
        )
    return DimensionEvaluation(
        name,
        SUPPORTED_FEASIBLE if summary.within_budget else SUPPORTED_CONSTRAINT,
        consumed_personal_fields=(field,),
        reasons=("within_budget" if summary.within_budget else "above_budget",),
        evidence_notes=(f"additional_purchase_subtotal={summary.total_catalog_price}",),
    )


def _fashion_item(candidate: FashionCandidateInput | OutfitComponentInput) -> PracticalGarmentItem:
    item_id = (
        candidate.component_id if isinstance(candidate, OutfitComponentInput)
        else candidate.candidate_id
    )
    features = {**candidate.practical_features, **candidate.functional_characteristics}
    operational = candidate.source_kind in {"catalog_product", "wardrobe_item"}
    care = features.get("care_instructions")
    return PracticalGarmentItem(
        item_id=item_id,
        category=candidate.category,
        role=candidate.slot if isinstance(candidate, OutfitComponentInput) else candidate.category,
        material=candidate.material,
        fit=candidate.fit if operational else None,
        formality_signals=(_label(candidate.formality),) if candidate.formality and operational else (),
        weather_protection=("waterproof",) if operational and features.get("waterproof") is True else (),
        footwear_support=features.get("footwear_support") if operational else None,
        movement_ease=features.get("movement_ease") if operational else None,
        maintenance_effort=features.get("maintenance_effort") if operational else None,
        care_instructions=(
            tuple(value for value in care if isinstance(value, str) and value.strip())
            if operational and isinstance(care, (tuple, list)) else ()
        ),
    )


def _maintenance(
    context: DecisionContext, items: tuple[PracticalGarmentItem, ...]
) -> DimensionEvaluation:
    lifestyle = context.lifestyle
    owner = lifestyle.owner_context
    preference = lifestyle.maintenance_preference
    request_minutes = context.request.request_styling_minutes
    fields = tuple(
        field for field, value in (
            ("lifestyle.maintenance_preference", preference),
            ("lifestyle.owner_context.daily_styling_minutes", owner.daily_styling_minutes),
            ("lifestyle.owner_context.weekly_maintenance_minutes", owner.weekly_maintenance_minutes),
            ("request.request_styling_minutes", request_minutes),
        ) if value is not None
    )
    if preference == "low" and any(_label(item.maintenance_effort) == "high" for item in items):
        return _finding(
            "maintenance_feasibility", CONDITIONAL_FEASIBILITY,
            "verified_effort_conflicts_with_qualitative_preference", "lifestyle.maintenance_preference",
        )
    if (
        request_minutes is not None
        or owner.daily_styling_minutes is not None
        or owner.weekly_maintenance_minutes is not None
    ):
        return DimensionEvaluation(
            "maintenance_feasibility", POLICY_BLOCKED,
            policy_blockers=("POL-18",), consumed_personal_fields=fields,
            reasons=("maintenance_precedence_unresolved", "candidate_maintenance_duration_unverified"),
        )
    return _finding(
        "maintenance_feasibility", UNKNOWN if fields else NOT_EVALUATED,
        "candidate_maintenance_demand_unverified" if fields else "maintenance_context_unset",
        *fields,
    )


def _wardrobe_findings(
    context: DecisionContext,
    candidate: FashionCandidateInput,
    wardrobe_items: Sequence[WardrobeItemRecord],
) -> tuple[DimensionEvaluation, ...]:
    owner = context.owner
    records = {}
    for record in wardrobe_items:
        if not owner.is_authenticated or str(record.user_id) != owner.owner_id:
            raise OwnerIsolationError("Contextual wardrobe record does not match the decision owner")
        key = str(record.id)
        if key in records and records[key] != record:
            raise ValueError("Conflicting records for the same wardrobe item")
        records[key] = record

    ids = tuple(dict.fromkeys(
        component.wardrobe_item_id or component.component_id
        for component in candidate.outfit_components if component.source_kind == "wardrobe_item"
    ))
    if candidate.source_kind == "wardrobe_item":
        ids = (candidate.operational_id or candidate.candidate_id,)
    if not ids:
        return (_finding("wardrobe_availability", NOT_EVALUATED, "no_selected_wardrobe_items"),)
    if not owner.is_authenticated:
        raise OwnerIsolationError("Guest cannot evaluate owner-scoped wardrobe candidates")

    findings = []
    for item_id in ids:
        record = records.get(item_id)
        snapshot_owned = item_id in (context.lifestyle.wardrobe_item_ids or ())
        ownership = (
            _finding(f"wardrobe_ownership:{item_id}", INFORMATION_AVAILABLE, "owner_record_matched")
            if record else
            _finding(
                f"wardrobe_ownership:{item_id}", INFORMATION_AVAILABLE, "owner_snapshot_item_matched",
                "lifestyle.wardrobe_item_ids",
            ) if snapshot_owned else
            _finding(f"wardrobe_ownership:{item_id}", UNKNOWN, "owner_item_unverified")
        )
        state = item_from_wardrobe(record).effective_availability_state() if record else "unknown"
        status, reason = {
            "available": (SUPPORTED_FEASIBLE, "wardrobe_item_available"),
            "unavailable": (SUPPORTED_CONSTRAINT, "wardrobe_item_unavailable"),
        }.get(state, (UNKNOWN, "wardrobe_item_availability_unverified"))
        findings.extend((ownership, _finding(f"wardrobe_availability:{item_id}", status, reason)))
    return tuple(findings)


def _scope(
    session: SharedDecisionSession,
    request: RequestContext | None,
    evaluation_time: datetime | None,
) -> tuple[ContextBuildResult, datetime]:
    when = evaluation_time or session.evaluation_time or datetime.now(timezone.utc)
    when = when.replace(tzinfo=timezone.utc) if when.utcoffset() is None else when
    max_age = session.weather_max_age_seconds
    if max_age is None:
        max_age = get_settings().weather_cache_ttl_s
    return session.for_task_request(
        request if request is not None else session.base_context_result.context.request,
        evaluation_time=when,
        weather_max_age_seconds=max_age,
    ), when


def _common_findings(
    scoped: ContextBuildResult,
    when: datetime,
    items: tuple[PracticalGarmentItem, ...],
    *,
    candidate_occasions: tuple[str | None, ...] = (),
    candidate_activities: tuple[str | None, ...] = (),
    concept_suitability: DimensionEvaluation | None = None,
) -> tuple[DimensionEvaluation, ...]:
    context = scoped.context
    return (
        *_occasion_findings(
            context.request, default_index(), candidate_occasions=candidate_occasions,
            items=items, concept_suitability=concept_suitability,
            recurring_dress=context.lifestyle.owner_context.dress_requirements,
        ),
        _environment(scoped, items, when),
        _finding("climate_suitability", UNSUPPORTED_KNOWLEDGE, "no_applicable_climate_evidence"),
        *_activity_and_lifestyle(context, items, candidate_activities),
    )


def _fashion_findings(
    scoped: ContextBuildResult,
    when: datetime,
    candidate: FashionCandidateInput,
    evaluated: FashionCandidateEvaluation,
    wardrobe_items: Sequence[WardrobeItemRecord],
    snapshot_digest: str,
) -> ContextualEvaluation:
    if candidate.candidate_id != evaluated.candidate_id:
        raise ValueError("Contextual fashion evaluation does not match the candidate")
    context = scoped.context
    parts = candidate.outfit_components or (candidate,)
    items = tuple(_fashion_item(part) for part in parts)
    supported_parts = tuple(
        part for part in parts if part.source_kind in {"catalog_product", "wardrobe_item"}
    )
    materials = (
        tuple(
            part.material_evaluation for part in evaluated.outfit_evaluation.component_evaluations
            if part.material_evaluation is not None
        ) if evaluated.outfit_evaluation else
        (evaluated.material_evaluation,) if evaluated.material_evaluation else ()
    )
    wardrobe = _wardrobe_findings(context, candidate, wardrobe_items)
    unverified_ownership = any(
        finding.dimension.startswith("wardrobe_ownership:") and finding.status == UNKNOWN
        for finding in wardrobe
    )
    request = context.request
    owner = context.lifestyle.owner_context
    budgets = []
    for name, cap, currency, field in (
        ("budget_feasibility", request.request_budget_cap, request.request_budget_currency,
         "request.request_budget_cap"),
        ("persistent_budget_feasibility", owner.max_budget, owner.budget_currency,
         "lifestyle.owner_context.max_budget"),
    ):
        if cap is not None and unverified_ownership:
            budgets.append(_finding(name, UNKNOWN, "wardrobe_purchase_cost_unverified", field))
        else:
            budgets.append(_affordability(
                name, cap, currency, field, components=candidate.outfit_components,
                price=candidate.price, candidate_currency=candidate.currency,
                owned=candidate.source_kind == "wardrobe_item",
            ))
    findings = (
        *_common_findings(
            scoped, when, items,
            candidate_occasions=(
                (candidate.occasion,) if candidate.occasion and not evaluated.is_synthetic
                else tuple(part.occasion for part in supported_parts)
                if len(supported_parts) == len(parts) else ()
            ),
            candidate_activities=tuple(part.activity for part in supported_parts),
            concept_suitability=evaluated.request_occasion_suitability,
        ),
        *_practical_findings(context, materials, parts),
        *budgets,
        _maintenance(context, items),
        _finding(
            "care_information",
            INFORMATION_AVAILABLE if any(item.care_instructions for item in items) else UNKNOWN,
            "verified_care_available_for_selected_components"
            if any(item.care_instructions for item in items) else "verified_care_unavailable",
        ),
        *wardrobe,
        evaluated.evidence_and_uncertainty,
        evaluated.knowledge_eligibility,
    )
    return ContextualEvaluation(
        candidate.candidate_id, scoped, when, {finding.dimension: finding for finding in findings},
        knowledge_snapshot_digest=snapshot_digest, is_synthetic=evaluated.is_synthetic,
        is_test_only=evaluated.classification == "isolated_test_only",
    )


def evaluate_contextual_fashion_internal(
    session: SharedDecisionSession,
    candidates: Sequence[FashionCandidateInput],
    *,
    request_context: RequestContext | None = None,
    evaluation_time: datetime | None = None,
    wardrobe_items: Sequence[WardrobeItemRecord] = (),
) -> tuple[FashionEvaluationResult, tuple[ContextualEvaluation, ...]]:
    """Reevaluate D3 and D4 with the exact owner, candidate and request used for D5."""
    from app.application.fashion_evaluation import evaluate_fashion_candidates_internal

    candidates = tuple(candidates)
    if len({candidate.candidate_id for candidate in candidates}) != len(candidates):
        raise ValueError("Contextual fashion candidates require unique identities")
    candidates = tuple(
        replace(
            candidate, ffo_bridge_result=None,
            outfit_components=tuple(
                replace(part, ffo_bridge_result=None) if part.ffo_bridge_result else part
                for part in candidate.outfit_components
            ),
        ) if candidate.ffo_bridge_result or any(
            part.ffo_bridge_result for part in candidate.outfit_components
        ) else candidate
        for candidate in candidates
    )
    scoped, when = _scope(session, request_context, evaluation_time)
    documents = (
        list(session.development_knowledge_documents)
        if session.development_knowledge_documents is not None
        else list(default_index()["by_id"].values())
    )
    snapshot_digest = corpus.content_digest(documents)
    evaluated = evaluate_fashion_candidates_internal(
        scoped, candidates, decision_task="contextual_fashion",
        operational_source=session.operational_source, evaluation_time=when,
        wardrobe_items=wardrobe_items, include_d2_appearance=True,
        corpus_documents=documents,
    )
    return evaluated, tuple(
        _fashion_findings(scoped, when, candidate, finding, wardrobe_items, snapshot_digest)
        for candidate, finding in zip(candidates, evaluated.evaluations, strict=True)
    )


def evaluate_contextual_appearance_internal(
    session: SharedDecisionSession,
    request: CombinedAppearanceRequest,
    *,
    request_context: RequestContext | None = None,
    evaluation_time: datetime | None = None,
) -> tuple[CombinedAppearanceHarmonyResult, tuple[ContextualEvaluation, ...]]:
    """Preserve each hairstyle and beard maintenance outcome in its own context."""
    from app.application.combined_appearance_evaluation import evaluate_combined_appearance_internal

    scoped, when = _scope(session, request_context, evaluation_time)
    documents = (
        list(session.development_knowledge_documents)
        if session.development_knowledge_documents is not None
        else list(default_index()["by_id"].values())
    )
    snapshot_digest = corpus.content_digest(documents)
    evaluated = evaluate_combined_appearance_internal(
        scoped, request=request, operational_source=session.operational_source,
        corpus_documents=documents, evaluation_time=when,
    )
    common = _common_findings(scoped, when, ())
    contextual = []
    for domain in (evaluated.hairstyle_result, evaluated.grooming_result):
        if domain is None:
            continue
        for candidate in domain.candidate_evaluations:
            findings = (*common, candidate.maintenance_feasibility, candidate.evidence_and_uncertainty)
            contextual.append(ContextualEvaluation(
                candidate.candidate_id, scoped, when,
                {finding.dimension: finding for finding in findings},
                knowledge_snapshot_digest=snapshot_digest,
                is_synthetic=candidate.is_synthetic_evaluation,
                is_test_only=candidate.test_only,
            ))
    return evaluated, tuple(contextual)
