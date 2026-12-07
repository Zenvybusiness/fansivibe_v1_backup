"""Application adapter and orchestration layer for K13.3 Occasion, Lifestyle, and Practical Intelligence.

Connects the K13.2 pure evaluator (`occasion_practical_intelligence.py`) to
authoritative OwnerContext, wardrobe/catalog/saved-look/event repositories,
existing Open-Meteo weather infrastructure, guest ephemeral evaluation,
bounded multi-context/trip-duration orchestration, and feature adapters.

No second recommendation engine, no duplicate User Model, no persistent
UserState writes, no automatic learning, and fail-closed knowledge eligibility.
"""
from __future__ import annotations

from dataclasses import replace
from datetime import date, datetime, timezone
from functools import lru_cache
from typing import Any, Iterable, Mapping
from uuid import UUID

from app.application import aesthetic_intelligence as k12
from app.application import occasion_practical_intelligence as k13
from app.application import outfit_intelligence as k11
from app.config import get_settings
from app.data.ffo import corpus
from app.domain.owner_context import OwnerContext
from app.domain.value_objects import WeatherContext as DomainWeatherContext

CONTRACT_VERSION = "k13.3.v1"
RESULT_TYPE = "occasion_practical_guidance"

SUPPORTED_OPERATIONS = ("evaluate", "answer", "correct", "alternative")
SUPPORTED_PURPOSES = k13.EVALUATION_PURPOSES


@lru_cache(maxsize=1)
def default_index() -> dict[str, Any]:
    """Cached FFO corpus index to avoid repeated corpus construction."""
    return corpus.build_index(corpus.load_documents())


def _field(value: object, name: str, default: object = None) -> object:
    if isinstance(value, Mapping):
        return value.get(name, default)
    return getattr(value, name, default)


def _text(value: object) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _texts(value: object) -> tuple[str, ...]:
    if value is None:
        return ()
    if isinstance(value, str):
        return (value.strip(),) if value.strip() else ()
    if isinstance(value, Iterable):
        return tuple(str(v).strip() for v in value if v is not None and str(v).strip())
    return ()


def _num(value: object) -> float | None:
    if isinstance(value, bool) or value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _attributes(source: object) -> dict[str, Any]:
    raw = _field(source, "attributes")
    return dict(raw) if isinstance(raw, Mapping) else {}


# ---------------------------------------------------------------------------
# Bounded Wardrobe Pagination (reuses K9/K11 safe pattern)
# ---------------------------------------------------------------------------


def load_owner_wardrobe(
    owner_id: UUID,
    wardrobe_repo: Any,
    *,
    page_size: int = 100,
    max_pages: int = 100,
) -> tuple[list[Any], bool, int, int]:
    """Retrieve owner-scoped wardrobe pages with bounded pagination and deduplication."""
    page = 1
    records: list[Any] = []
    seen_ids: set[str] = set()
    total = 0
    while page <= max_pages:
        batch, reported_total = wardrobe_repo.get_for_user(
            user_id=owner_id, page=page, page_size=page_size
        )
        total = int(reported_total or 0)
        for rec in batch:
            rid = str(_field(rec, "id") or _field(rec, "item_id") or "")
            if rid and rid in seen_ids:
                continue
            if rid:
                seen_ids.add(rid)
            records.append(rec)
        if len(records) >= total or not batch:
            break
        page += 1
    pages_read = min(page, max_pages)
    complete = len(records) >= total
    return records, complete, total, pages_read


# ---------------------------------------------------------------------------
# Authoritative Item Resolution
# ---------------------------------------------------------------------------


def item_from_wardrobe(
    record: object,
    *,
    source: str = "wardrobe",
    availability_override: str | None = None,
) -> k13.PracticalGarmentItem:
    """Convert an authoritative owner wardrobe record into a PracticalGarmentItem.

    Does not invent price, currency, or laundry/repair availability.
    """
    attrs = _attributes(record)
    item_id = _field(record, "id") or _field(record, "item_id")
    stored_avail = _text(_field(record, "availability_state") or attrs.get("availability_state"))
    avail_state = availability_override or stored_avail or "unknown"
    return k13.PracticalGarmentItem(
        item_id=str(item_id) if item_id is not None else None,
        name=_text(_field(record, "name") or _field(record, "title")),
        category=_text(_field(record, "category") or attrs.get("category")),
        subcategory=_text(_field(record, "subcategory") or attrs.get("subcategory")),
        role=_text(_field(record, "role") or attrs.get("role") or _field(record, "category")),
        colors=tuple(dict.fromkeys((*_texts(_field(record, "color")), *_texts(attrs.get("colors"))))),
        material=_text(_field(record, "material") or attrs.get("material")),
        construction=_text(_field(record, "construction") or attrs.get("construction")),
        fit=_text(_field(record, "fit") or attrs.get("fit")),
        silhouette=_text(_field(record, "silhouette") or attrs.get("silhouette")),
        detailing=_text(_field(record, "detailing") or attrs.get("detailing")),
        finish=_text(_field(record, "finish") or attrs.get("finish")),
        coverage=_text(_field(record, "coverage") or attrs.get("coverage")),
        formality_signals=_texts(_field(record, "formality_signals") or attrs.get("formality_signals")),
        aesthetics=_texts(_field(record, "aesthetics") or attrs.get("aesthetics")),
        weather_protection=_texts(_field(record, "weather_protection") or attrs.get("weather_protection")),
        movement_ease=_text(_field(record, "movement_ease") or attrs.get("movement_ease")),
        footwear_support=_text(_field(record, "footwear_support") or attrs.get("footwear_support")),
        preparation_minutes=attrs.get("preparation_minutes") if isinstance(attrs.get("preparation_minutes"), int) else None,
        already_prepared=attrs.get("already_prepared") if isinstance(attrs.get("already_prepared"), bool) else None,
        care_instructions=_texts(_field(record, "care_instructions") or attrs.get("care_instructions")),
        owned=True,
        ownership_state="verified_owned",
        availability_state=avail_state,
        price=None,
        currency=None,
        requires_purchase=False,
        evidence_source=source,
        properties=attrs,
    )


def item_from_catalog(product: object) -> k13.PracticalGarmentItem:
    """Convert an authoritative catalog product record into a PracticalGarmentItem."""
    attrs = _attributes(product)
    item_id = _field(product, "id") or _field(product, "item_id")
    price = _num(_field(product, "price"))
    currency = _text(_field(product, "currency"))
    availability = _field(product, "availability")
    avail_state = "available" if availability is True else ("unavailable" if availability is False else "unknown")
    return k13.PracticalGarmentItem(
        item_id=str(item_id) if item_id is not None else None,
        name=_text(_field(product, "title") or _field(product, "name")),
        category=_text(_field(product, "category") or attrs.get("category")),
        subcategory=_text(_field(product, "subcategory") or attrs.get("subcategory")),
        role=_text(_field(product, "role") or attrs.get("role") or _field(product, "category")),
        colors=_texts(_field(product, "colors") or attrs.get("colors") or _field(product, "color") or attrs.get("color")),
        material=_text(_field(product, "material") or attrs.get("material")),
        construction=_text(_field(product, "construction") or attrs.get("construction")),
        fit=_text(_field(product, "fit") or attrs.get("fit")),
        silhouette=_text(_field(product, "silhouette") or attrs.get("silhouette")),
        detailing=_text(_field(product, "detailing") or attrs.get("detailing")),
        finish=_text(_field(product, "finish") or attrs.get("finish")),
        coverage=_text(_field(product, "coverage") or attrs.get("coverage")),
        formality_signals=_texts(attrs.get("formality_signals")),
        aesthetics=_texts(_field(product, "style_tags") or attrs.get("aesthetics")),
        weather_protection=_texts(attrs.get("weather_protection")),
        movement_ease=_text(attrs.get("movement_ease")),
        footwear_support=_text(attrs.get("footwear_support")),
        care_instructions=_texts(attrs.get("care_instructions")),
        owned=False,
        ownership_state="catalog",
        availability_state=avail_state,
        price=price,
        currency=currency.upper() if currency else None,
        requires_purchase=True if (price is None or price > 0.0) else False,
        evidence_source="catalog",
        properties=attrs,
    )


def item_from_saved_look_component(
    component: object,
    *,
    wardrobe_records: Mapping[str, Any] | None = None,
) -> k13.PracticalGarmentItem:
    """Resolve a saved-look component without inferring ownership from saving a look."""
    comp_id = str(_field(component, "item_id") or _field(component, "id") or "")
    if comp_id and wardrobe_records and comp_id in wardrobe_records:
        return item_from_wardrobe(wardrobe_records[comp_id], source="saved_look")
    attrs = _attributes(component)
    price = _num(_field(component, "price"))
    currency = _text(_field(component, "currency"))
    return k13.PracticalGarmentItem(
        item_id=comp_id or None,
        name=_text(_field(component, "name") or _field(component, "title")),
        category=_text(_field(component, "category") or attrs.get("category")),
        subcategory=_text(_field(component, "subcategory") or attrs.get("subcategory")),
        role=_text(_field(component, "role") or attrs.get("role") or _field(component, "category")),
        colors=_texts(_field(component, "colors") or _field(component, "color") or attrs.get("colors")),
        material=_text(_field(component, "material") or attrs.get("material")),
        construction=_text(_field(component, "construction") or attrs.get("construction")),
        fit=_text(_field(component, "fit") or attrs.get("fit")),
        silhouette=_text(_field(component, "silhouette") or attrs.get("silhouette")),
        footwear_support=_text(_field(component, "footwear_support") or attrs.get("footwear_support")),
        owned=None,
        ownership_state="saved_look_unowned",
        availability_state="unknown",
        price=price,
        currency=currency.upper() if currency else None,
        requires_purchase=False,
        evidence_source="saved_look",
        properties=attrs,
    )


def item_from_temporary(raw: object) -> k13.PracticalGarmentItem:
    """Convert a temporary/guest/illustrative item description.

    Never assigns verified_owned or catalog status to temporary descriptions.
    """
    src = _text(_field(raw, "source")) or "temporary"
    if src in {"wardrobe", "catalog", "saved_look"}:
        src = "temporary"
    raw_owned = _field(raw, "owned")
    owned = raw_owned if isinstance(raw_owned, bool) else None
    if src in {"illustrative", "dream"}:
        ownership_state = "illustrative"
        owned = None
    elif owned is True:
        ownership_state = "self_reported_owned"
    elif owned is False:
        ownership_state = "unowned"
    else:
        ownership_state = "unknown"

    avail_state = _text(_field(raw, "availability_state")) or "unknown"
    price = _num(_field(raw, "price"))
    currency = _text(_field(raw, "currency"))
    return k13.PracticalGarmentItem(
        item_id=_text(_field(raw, "item_id")),
        name=_text(_field(raw, "name")),
        category=_text(_field(raw, "category")),
        subcategory=_text(_field(raw, "subcategory")),
        role=_text(_field(raw, "role") or _field(raw, "category")),
        colors=_texts(_field(raw, "colors") or _field(raw, "color")),
        material=_text(_field(raw, "material")),
        construction=_text(_field(raw, "construction")),
        fit=_text(_field(raw, "fit")),
        silhouette=_text(_field(raw, "silhouette")),
        detailing=_text(_field(raw, "detailing")),
        finish=_text(_field(raw, "finish")),
        coverage=_text(_field(raw, "coverage")),
        formality_signals=_texts(_field(raw, "formality_signals")),
        aesthetics=_texts(_field(raw, "aesthetics")),
        weather_protection=_texts(_field(raw, "weather_protection")),
        movement_ease=_text(_field(raw, "movement_ease")),
        footwear_support=_text(_field(raw, "footwear_support")),
        preparation_minutes=_field(raw, "preparation_minutes") if isinstance(_field(raw, "preparation_minutes"), int) else None,
        already_prepared=_field(raw, "already_prepared") if isinstance(_field(raw, "already_prepared"), bool) else None,
        care_instructions=_texts(_field(raw, "care_instructions")),
        owned=owned,
        ownership_state=ownership_state,
        availability_state=avail_state,
        price=price,
        currency=currency.upper() if currency else None,
        requires_purchase=bool(_field(raw, "requires_purchase", False)) and ownership_state != "illustrative",
        evidence_source=src,
        properties=dict(_field(raw, "properties") or {}),
    )


# ---------------------------------------------------------------------------
# Authoritative User Model, Event, and Weather Resolution
# ---------------------------------------------------------------------------


def user_context_from_owner(
    profile: object | None,
    wardrobe: Iterable[object] = (),
) -> k13.PracticalUserContext:
    """Build PracticalUserContext from authoritative UserProfileRecord."""
    if profile is None:
        return k13.PracticalUserContext()
    base = k13.PracticalUserContext.from_owner(profile, wardrobe)
    prefs = dict(_field(profile, "preferences") or {})
    settings = dict(_field(profile, "settings") or {})
    return replace(
        base,
        confirmed_occupation=_text(prefs.get("confirmed_occupation") or settings.get("occupation")),
        desired_expression=_text(prefs.get("desired_expression")),
        work_environment=_text(prefs.get("work_environment") or settings.get("work_environment")),
        maintenance_preference=_text(prefs.get("maintenance_preference") or settings.get("maintenance_preference")),
        color_exclusions=_texts(prefs.get("color_exclusions")) or base.color_exclusions,
    )


def guest_user_context() -> k13.PracticalUserContext:
    """Return an empty PracticalUserContext for ephemeral guest requests."""
    return k13.PracticalUserContext()


def resolve_event_context(
    event_record: object,
    *,
    today_utc: date | None = None,
) -> dict[str, Any]:
    """Extract authoritative event context without mutating preferences."""
    today = today_utc or datetime.now(timezone.utc).date()
    ev_date = _field(event_record, "event_date")
    is_historical = isinstance(ev_date, date) and ev_date < today
    notes = _text(_field(event_record, "notes"))
    return {
        "event_id": str(_field(event_record, "id") or ""),
        "event_type": _text(_field(event_record, "event_type")),
        "title": _text(_field(event_record, "title")),
        "event_date": ev_date.isoformat() if isinstance(ev_date, date) else _text(ev_date),
        "event_time": str(_field(event_record, "event_time")) if _field(event_record, "event_time") is not None else None,
        "location": _text(_field(event_record, "location")),
        "notes": notes,
        "is_historical": is_historical,
        "source": "authoritative_event_record",
    }


def resolve_weather_context(
    provider_weather: DomainWeatherContext | None = None,
    *,
    self_reported: Mapping[str, Any] | None = None,
    max_age_seconds: int | None = None,
    now_utc: datetime | None = None,
    occasion_date: date | None = None,
) -> k13.WeatherContext:
    """Convert authoritative provider WeatherContext or self-reported weather into K13 WeatherContext.

    Provider weather freshness is computed from actual server-side timestamps and
    `weather_cache_ttl_s`; client-supplied freshness flags are never trusted as
    authoritative provider observations.
    """
    if provider_weather is not None:
        now = now_utc or datetime.now(timezone.utc)
        effective_max_age = (
            max_age_seconds if max_age_seconds is not None else int(get_settings().weather_cache_ttl_s)
        )
        retrieved = provider_weather.retrieved_at
        if retrieved.tzinfo is None:
            retrieved = retrieved.replace(tzinfo=timezone.utc)
        forecast_ts = provider_weather.forecast_timestamp
        if forecast_ts.tzinfo is None:
            forecast_ts = forecast_ts.replace(tzinfo=timezone.utc)
        age_seconds = (now - retrieved).total_seconds()
        forecast_age_seconds = (now - forecast_ts).total_seconds()
        period_mismatch = (
            occasion_date is not None and abs((forecast_ts.date() - occasion_date).days) > 1
        )
        is_stale = (
            age_seconds > effective_max_age
            or age_seconds < 0
            or forecast_age_seconds > effective_max_age
            or period_mismatch
        )
        conds: list[str] = []
        code = (provider_weather.condition_code or "").lower()
        if code in {"rain", "drizzle", "thunderstorm"} or (provider_weather.precipitation_mm or 0.0) > 0.0:
            conds.append("rain")
        if code == "snow":
            conds.append("cold")
        if provider_weather.temperature_c >= 28.0 or provider_weather.apparent_temperature_c >= 30.0:
            conds.append("heat")
        if provider_weather.temperature_c <= 14.0 or provider_weather.apparent_temperature_c <= 12.0:
            conds.append("cold")
        if (provider_weather.relative_humidity_pct or 0.0) >= 75.0:
            conds.append("humidity")
        if (provider_weather.wind_speed_kmh or 0.0) >= 30.0:
            conds.append("wind")
        if not conds and code:
            conds.append(code)
        loc = provider_weather.location.city if provider_weather.location else None
        return k13.WeatherContext(
            kind="observation",
            location=loc,
            timestamp=forecast_ts.isoformat(),
            validity_period=f"{effective_max_age}s",
            is_stale=is_stale,
            temperature_c=provider_weather.temperature_c,
            conditions=tuple(dict.fromkeys(conds)),
            exposure="unknown",
        )

    if self_reported:
        return k13.WeatherContext(
            kind="self_reported",
            location=_text(self_reported.get("location")),
            timestamp=None,
            validity_period=None,
            is_stale=bool(self_reported.get("is_stale", False)),
            temperature_c=_num(self_reported.get("temperature_c")),
            conditions=_texts(self_reported.get("conditions")),
            exposure=_text(self_reported.get("exposure")) or "unknown",
        )

    return k13.WeatherContext(kind="unknown")


# ---------------------------------------------------------------------------
# Feature Adapters (reusing shared K13 evaluator, never duplicating)
# ---------------------------------------------------------------------------


def resolve_lower_evaluator_findings(
    items: Iterable[k13.PracticalGarmentItem],
    *,
    occasion: str | None = None,
    desired_expression: str | None = None,
    user_context: k13.PracticalUserContext | None = None,
    eligibility: k13.OccasionKnowledgeEligibility | None = None,
    evaluation_index: Mapping[str, Any] | None = None,
) -> tuple[tuple[dict[str, Any], ...], tuple[dict[str, Any], ...]]:
    """Invoke K11 (which runs K9+K10) and K12 evaluators when knowledge is eligible.

    Preserves one-directional dependencies and fail-closed knowledge eligibility.
    Only propagates genuine lower-level conflicts or specific limitations.
    """
    item_list = tuple(items)
    if not item_list or eligibility is None or not eligibility.synthetic_internal:
        return (), ()

    idx = dict(evaluation_index) if evaluation_index is not None else default_index()
    uc = user_context or k13.PracticalUserContext()
    k11_items = tuple(
        k11.CompleteOutfitItem(
            item_id=item.item_id,
            name=item.name,
            category=item.category,
            subcategory=item.subcategory,
            construction=(item.construction,) if item.construction else (),
            fit=item.fit,
            silhouette=item.silhouette,
            material=item.material,
            color=item.colors[0] if item.colors else None,
            properties=item.properties,
            owned=bool(item.owned),
            price=item.price,
            currency=item.currency,
            source=item.evidence_source,
        )
        for item in item_list
    )
    k11_eval = k11.evaluate_complete_outfit(
        k11.CompleteOutfitRequest(
            current_items=k11_items,
            occasion=occasion,
            desired_direction=desired_expression,
            comfort_requirements=uc.comfort_requirements or (),
            color_context=k11.k9.ColorUserContext(color_exclusions=uc.color_exclusions),
            knowledge_eligibility=k11.KnowledgeEligibility(synthetic_internal=True),
            evaluation_index=idx,
        )
    )
    k11_findings: list[dict[str, Any]] = []
    k11_lims = tuple(getattr(k11_eval, "limitations", ()) or getattr(k11_eval, "conditional_limitations", ()) or ())
    if k11_eval.overall_status in {"conflict", "blocked"} or k11_eval.conflicts:
        k11_findings.append({
            "status": k11_eval.overall_status,
            "summary": k11_eval.summary,
            "conflicts": list(k11_eval.conflicts),
            "limitations": list(k11_lims),
        })
    elif k11_lims:
        k11_findings.append({
            "status": k11_eval.overall_status,
            "summary": None,
            "limitations": list(k11_lims[:2]),
        })

    k12_findings: list[dict[str, Any]] = []
    if desired_expression:
        k12_items = tuple(
            k12.AestheticItem(
                item_id=item.item_id,
                name=item.name,
                category=item.category,
                subcategory=item.subcategory,
                role=item.role,
                colors=item.colors,
                material=item.material,
                construction=item.construction,
                fit=item.fit,
                silhouette=item.silhouette,
                detailing=item.detailing,
                finish=item.finish,
                catalog_style_tags=item.aesthetics,
                evidence_source=item.evidence_source,
                owned=item.owned,
                price=item.price,
                currency=item.currency,
            )
            for item in item_list
        )
        k12_eval = k12.evaluate_aesthetic(
            k12.AestheticEvaluationRequest(
                items=k12_items,
                desired_expression=desired_expression,
                occasion=occasion,
                knowledge_eligibility=k12.AestheticKnowledgeEligibility(synthetic_internal=True),
                evaluation_index=idx,
            )
        )
        if k12_eval.overall_status in {"conflict", "blocked"} or k12_eval.explicit_conflicts:
            k12_findings.append({
                "status": k12_eval.overall_status,
                "summary": k12_eval.summary,
                "conflicts": list(k12_eval.explicit_conflicts),
                "limitations": list(k12_eval.physical_and_practical_limitations),
            })

    return tuple(k11_findings), tuple(k12_findings)


def evaluate_items(
    items: Iterable[k13.PracticalGarmentItem],
    *,
    purpose: str = "complete_outfit_evaluation",
    occasion: str | None = None,
    user_context: k13.PracticalUserContext | None = None,
    weather: k13.WeatherContext | None = None,
    knowledge_eligibility: k13.OccasionKnowledgeEligibility | None = None,
    **overrides: Any,
) -> k13.OccasionPracticalEvaluation:
    """Shared K13 evaluation entrypoint for feature adapters."""
    req = k13.OccasionPracticalRequest(
        purpose=purpose,
        occasion=occasion,
        items=tuple(items),
        user_context=user_context or k13.PracticalUserContext(),
        weather=weather,
        knowledge_eligibility=knowledge_eligibility or k13.OccasionKnowledgeEligibility(),
        evaluation_index=overrides.pop("evaluation_index", None) or default_index(),
        **overrides,
    )
    return k13.evaluate_occasion_practical(req)


def evaluate_today_look(
    wardrobe_records: Iterable[object],
    *,
    occasion: str | None = None,
    profile: object | None = None,
    provider_weather: DomainWeatherContext | None = None,
    event_record: object | None = None,
    knowledge_eligibility: k13.OccasionKnowledgeEligibility | None = None,
    **overrides: Any,
) -> k13.OccasionPracticalEvaluation:
    items = [item_from_wardrobe(r) for r in wardrobe_records]
    ev_ctx = resolve_event_context(event_record) if event_record is not None else None
    eff_occasion = occasion or (ev_ctx["event_type"] if ev_ctx and not ev_ctx["is_historical"] else None)
    return evaluate_items(
        items,
        purpose="complete_outfit_evaluation",
        occasion=eff_occasion,
        location=ev_ctx["location"] if ev_ctx else overrides.pop("location", None),
        user_context=user_context_from_owner(profile, wardrobe_records),
        weather=resolve_weather_context(provider_weather),
        knowledge_eligibility=knowledge_eligibility,
        **overrides,
    )


def evaluate_discovery_item(
    product: object,
    *,
    occasion: str | None = None,
    profile: object | None = None,
    knowledge_eligibility: k13.OccasionKnowledgeEligibility | None = None,
    **overrides: Any,
) -> k13.OccasionPracticalEvaluation:
    return evaluate_items(
        [item_from_catalog(product)],
        purpose="garment_evaluation",
        occasion=occasion,
        user_context=user_context_from_owner(profile),
        knowledge_eligibility=knowledge_eligibility,
        **overrides,
    )


def evaluate_complete_look(
    items: Iterable[k13.PracticalGarmentItem],
    *,
    occasion: str | None = None,
    profile: object | None = None,
    knowledge_eligibility: k13.OccasionKnowledgeEligibility | None = None,
    **overrides: Any,
) -> k13.OccasionPracticalEvaluation:
    return evaluate_items(
        items,
        purpose="complete_outfit_evaluation",
        occasion=occasion,
        user_context=user_context_from_owner(profile),
        knowledge_eligibility=knowledge_eligibility,
        **overrides,
    )


def evaluate_dream_outfit(
    illustrative_items: Iterable[object],
    *,
    occasion: str | None = None,
    profile: object | None = None,
    knowledge_eligibility: k13.OccasionKnowledgeEligibility | None = None,
    **overrides: Any,
) -> k13.OccasionPracticalEvaluation:
    """Evaluate illustrative Dream Outfit items without treating them as catalog or wardrobe."""
    items = [item_from_temporary({**(dict(i) if isinstance(i, Mapping) else {"name": str(i)}), "source": "illustrative"}) for i in illustrative_items]
    res = evaluate_items(
        items,
        purpose="complete_outfit_evaluation",
        occasion=occasion,
        user_context=user_context_from_owner(profile),
        knowledge_eligibility=knowledge_eligibility,
        **overrides,
    )
    lim = "Dream Outfit items are illustrative concepts, not verified catalog products or owned wardrobe items."
    return replace(res, conditional_limitations=tuple(dict.fromkeys(res.conditional_limitations + (lim,))))


def evaluate_ai_stylist_outfit(
    items: Iterable[k13.PracticalGarmentItem],
    *,
    occasion: str | None = None,
    profile: object | None = None,
    knowledge_eligibility: k13.OccasionKnowledgeEligibility | None = None,
    **overrides: Any,
) -> k13.OccasionPracticalEvaluation:
    return evaluate_items(
        items,
        purpose="complete_outfit_evaluation",
        occasion=occasion,
        user_context=user_context_from_owner(profile),
        knowledge_eligibility=knowledge_eligibility,
        **overrides,
    )


def evaluate_outfit_builder(
    items: Iterable[k13.PracticalGarmentItem],
    *,
    occasion: str | None = None,
    profile: object | None = None,
    knowledge_eligibility: k13.OccasionKnowledgeEligibility | None = None,
    **overrides: Any,
) -> k13.OccasionPracticalEvaluation:
    return evaluate_items(
        items,
        purpose="complete_outfit_evaluation",
        occasion=occasion,
        user_context=user_context_from_owner(profile),
        knowledge_eligibility=knowledge_eligibility,
        **overrides,
    )


def evaluate_wardrobe_item(
    record: object,
    *,
    occasion: str | None = None,
    profile: object | None = None,
    knowledge_eligibility: k13.OccasionKnowledgeEligibility | None = None,
    **overrides: Any,
) -> k13.OccasionPracticalEvaluation:
    return evaluate_items(
        [item_from_wardrobe(record)],
        purpose="garment_evaluation",
        occasion=occasion,
        user_context=user_context_from_owner(profile, [record]),
        knowledge_eligibility=knowledge_eligibility,
        **overrides,
    )


def evaluate_saved_look(
    look_record: object,
    *,
    wardrobe_records: Mapping[str, Any] | None = None,
    occasion: str | None = None,
    profile: object | None = None,
    knowledge_eligibility: k13.OccasionKnowledgeEligibility | None = None,
    **overrides: Any,
) -> k13.OccasionPracticalEvaluation:
    snapshot = _field(look_record, "snapshot")
    snap_dict = snapshot if isinstance(snapshot, Mapping) else {}
    raw_items = _field(look_record, "items") or _field(look_record, "components") or snap_dict.get("items") or snap_dict.get("components") or ()
    items = [item_from_saved_look_component(c, wardrobe_records=wardrobe_records) for c in raw_items]
    return evaluate_items(
        items,
        purpose="complete_outfit_evaluation",
        occasion=occasion,
        user_context=user_context_from_owner(profile),
        knowledge_eligibility=knowledge_eligibility,
        **overrides,
    )


def evaluate_profile_context(
    profile: object,
    *,
    occasion: str | None = None,
    knowledge_eligibility: k13.OccasionKnowledgeEligibility | None = None,
    **overrides: Any,
) -> k13.OccasionPracticalEvaluation:
    return evaluate_items(
        (),
        purpose="general_contextual_guidance",
        occasion=occasion,
        user_context=user_context_from_owner(profile),
        knowledge_eligibility=knowledge_eligibility,
        **overrides,
    )


def evaluate_multi_context(
    contexts: Iterable[k13.MultiContextSpec],
    *,
    items: Iterable[k13.PracticalGarmentItem] = (),
    trip_duration_days: int | None = None,
    profile: object | None = None,
    knowledge_eligibility: k13.OccasionKnowledgeEligibility | None = None,
    **overrides: Any,
) -> k13.OccasionPracticalEvaluation:
    return evaluate_items(
        items,
        purpose="multi_context_evaluation",
        contexts=tuple(contexts),
        trip_duration_days=trip_duration_days,
        user_context=user_context_from_owner(profile),
        knowledge_eligibility=knowledge_eligibility,
        **overrides,
    )


def evaluate_vto_context(
    job: object,
    wardrobe: Iterable[object],
    *,
    occasion: str | None = None,
    profile: object | None = None,
    knowledge_eligibility: k13.OccasionKnowledgeEligibility | None = None,
    **overrides: Any,
) -> k13.OccasionPracticalEvaluation:
    """VTO bounded practical boundary adapter (K7 remains on hold)."""
    records = {str(_field(r, "id") or _field(r, "item_id")): r for r in wardrobe}
    ids = [str(iid) for iid in (_field(job, "garment_ids", ()) or ())]
    missing = [iid for iid in ids if iid not in records]
    if missing:
        raise ValueError("VTO references unresolved authoritative wardrobe items")
    items = [item_from_wardrobe(records[iid]) for iid in ids]
    res = evaluate_items(
        items,
        purpose="complete_outfit_evaluation",
        occasion=occasion,
        user_context=user_context_from_owner(profile, wardrobe),
        knowledge_eligibility=knowledge_eligibility,
        **overrides,
    )
    lim = "Virtual try-on does not prove fit, comfort, weather protection, functional suitability, or dress-code compliance."
    return replace(res, conditional_limitations=tuple(dict.fromkeys(res.conditional_limitations + (lim,))))


# ---------------------------------------------------------------------------
# Wire Projection & Unavailable Payload
# ---------------------------------------------------------------------------


def unavailable_payload(
    *,
    evaluation_purpose: str = "complete_outfit_evaluation",
    source_context: str | None = None,
    contract_version: str = CONTRACT_VERSION,
) -> dict[str, Any]:
    """Fail-closed 503 / knowledge_unavailable response payload."""
    dim = lambda subject: {  # noqa: E731
        "status": "knowledge_unavailable",
        "findings": [{
            "subject": subject,
            "status": "knowledge_unavailable",
            "statement": "Required occasion and practical evaluation knowledge is unavailable or customer-ineligible.",
            "claim_refs": [],
            "evidence_refs": [],
            "conditions": [],
            "limitations": ["No verified K13 conclusion can be emitted."],
        }],
        "conditions": [],
        "limitations": ["No verified K13 conclusion can be emitted."],
        "claim_refs": [],
        "evidence_refs": [],
    }
    return {
        "result_type": RESULT_TYPE,
        "contract_version": contract_version,
        "evaluation_version": k13.EVALUATION_VERSION,
        "evaluation_purpose": evaluation_purpose,
        "source_context": source_context,
        "overall_status": "knowledge_unavailable",
        "summary": "Essential K13 occasion and practical knowledge is unavailable or customer-ineligible; conclusions withheld.",
        "resolved_occasion": {"query": None, "canonical_id": None, "resolution": "unavailable", "mapping_kind": None},
        "operational_mapping_status": "unavailable",
        "applicable_dress_requirements": {},
        "subject_findings": {s: dim(s) for s in k13.K13_SUBJECTS},
        "contextual_suitability_findings": [],
        "practical_feasibility_findings": [],
        "conflicts": [],
        "conditional_limitations": ["No customer-eligible K13 conclusion is available for this request."],
        "budget_findings": {},
        "currency": None,
        "ownership_and_availability_evidence": [],
        "actual_alternative_evaluations": [],
        "multi_context_findings": {"active": False},
        "preserved_item_identities": [],
        "missing_information": {"essential": ["eligible_k13_knowledge"], "optional": []},
        "clarification_questions": [],
        "user_model_consumption": [],
        "claim_references": [],
        "evidence_references": [],
        "contextual_information_scope": {
            "user_state_mutated": False,
            "temporary_scope": True,
            "persisted": False,
            "writes": 0,
        },
        "knowledge_eligibility_state": {
            "synthetic_internal": False,
            "customer_eligible": False,
            "k13_knowledge_draft_only": True,
            "essential_claims_available": False,
        },
    }


def project(
    evaluation: k13.OccasionPracticalEvaluation,
    *,
    source_context: str | None = None,
    contract_version: str = CONTRACT_VERSION,
    budget_currency: str | None = None,
    event_context: Mapping[str, Any] | None = None,
    incomplete_wardrobe_retrieval: bool = False,
    retrieved_wardrobe_count: int | None = None,
    total_wardrobe_count: int | None = None,
) -> dict[str, Any]:
    """Project K13.2 OccasionPracticalEvaluation to the K13.3 versioned wire contract."""
    raw = evaluation.to_dict()
    budget_dim = raw.get("subject_findings", {}).get("budget_and_affordability_intelligence", {})
    ownership_ev = [
        {
            "item_id": i_id,
            "statement": f.get("statement"),
        }
        for f in raw.get("practical_feasibility_findings", ())
        for i_id in [f.get("subject")]
        if i_id == "wardrobe_availability_and_resource_intelligence"
    ]
    payload: dict[str, Any] = {
        "result_type": RESULT_TYPE,
        "contract_version": contract_version,
        "evaluation_version": k13.EVALUATION_VERSION,
        "evaluation_purpose": raw["evaluation_purpose"],
        "source_context": source_context,
        "overall_status": raw["overall_status"],
        "summary": raw["summary"],
        "resolved_occasion": raw["resolved_occasion"],
        "operational_mapping_status": raw["resolved_occasion"].get("mapping_kind") or raw["resolved_occasion"].get("resolution"),
        "applicable_dress_requirements": raw["relevant_requirements"],
        "subject_findings": raw["subject_findings"],
        "contextual_suitability_findings": raw["contextual_suitability_findings"],
        "practical_feasibility_findings": raw["practical_feasibility_findings"],
        "conflicts": raw["conflicts"],
        "conditional_limitations": raw["conditional_limitations"],
        "budget_findings": budget_dim,
        "currency": budget_currency,
        "ownership_and_availability_evidence": ownership_ev,
        "actual_alternative_evaluations": raw["actual_alternative_evaluations"],
        "multi_context_findings": raw["multi_context_findings"],
        "preserved_item_identities": raw["preserved_item_identities"],
        "missing_information": raw["missing_information"],
        "clarification_questions": raw["clarification_questions"],
        "user_model_consumption": raw["user_model_consumption"],
        "claim_references": raw["claim_references"],
        "evidence_references": raw["evidence_references"],
        "contextual_information_scope": {
            **raw["contextual_information_scope"],
            "persisted": False,
            "writes": 0,
        },
        "knowledge_eligibility_state": {
            **raw["knowledge_eligibility_state"],
            "k13_knowledge_draft_only": True,
        },
    }
    if event_context is not None:
        payload["event_context"] = dict(event_context)
    if incomplete_wardrobe_retrieval:
        payload["wardrobe_retrieval_completeness"] = {
            "complete": False,
            "retrieved_count": retrieved_wardrobe_count,
            "total_count": total_wardrobe_count,
            "note": "Only a paginated subset of wardrobe items was retrieved; inventory completeness not claimed.",
        }
    return payload
