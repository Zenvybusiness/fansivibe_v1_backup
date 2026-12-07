from __future__ import annotations

from dataclasses import replace
import math
from typing import Any, Iterable, Mapping

from app.application import outfit_intelligence as k11
from app.application.garment_guidance import measurement_from_wire
from app.domain.learning_controls import LearningControls

CONTRACT_VERSION = "k11.3.v1"
RESULT_TYPE = "outfit_guidance"
AUTHORIZATION = "synthetic_internal"

_REPLACEMENT_KINDS = {
    "replacement", "replace", "footwear_replacement", "accessory_replacement",
    "more_formal", "more-casual",
}
_INFORMATION_STATES = set(k11.INFORMATION_STATES)
_TEMPORARY_SOURCES = {"request", "temporary", "illustrative", "dream", "knowledge_only", "unknown", ""}


def _field(value: object, name: str, default: object = None) -> object:
    if isinstance(value, Mapping):
        return value.get(name, default)
    return getattr(value, name, default)


def _text(value: object) -> str | None:
    return value.strip() if isinstance(value, str) and value.strip() else None


def _texts(value: object) -> tuple[str, ...]:
    if isinstance(value, str):
        return (value.strip(),) if value.strip() else ()
    if isinstance(value, (list, tuple, set, frozenset)):
        return tuple(item.strip() for item in value if isinstance(item, str) and item.strip())
    return ()


def _num(value: object) -> float | None:
    if type(value) not in (int, float) or isinstance(value, bool):
        return None
    number = float(value)
    return number if math.isfinite(number) and number >= 0 else None


def _mapping_list(value: object) -> tuple[dict, ...]:
    if not isinstance(value, (list, tuple)):
        return ()
    return tuple(dict(item) for item in value if isinstance(item, Mapping))


def _attributes(source: object) -> dict[str, Any]:
    value = _field(source, "attributes", {}) or _field(source, "properties", {}) or {}
    return dict(value) if isinstance(value, Mapping) else {}


def _measurements(source: object) -> tuple:
    output = []
    for measurement in _field(source, "measurements", ()) or ():
        if hasattr(measurement, "point"):
            output.append(measurement)
        else:
            output.append(measurement_from_wire(measurement))
    return tuple(output)


def _information_state(value: object) -> str:
    state = _text(value) or "unknown"
    if state not in _INFORMATION_STATES:
        raise ValueError("unsupported information_state")
    return state


def outfit_item(value: object, *, source: str | None = None, owned: bool | None = None) -> k11.CompleteOutfitItem:
    if isinstance(value, k11.CompleteOutfitItem) and source is None and owned is None:
        return value
    attrs = _attributes(value)
    item_id = _field(value, "item_id") or _field(value, "itemId") or _field(value, "id")
    original_owned = _field(value, "owned")
    actual_owned = (original_owned if isinstance(original_owned, bool) else None) if owned is None else owned
    available = _field(value, "available")
    if available is None:
        available = _field(value, "availability")
    name = _field(value, "name") or _field(value, "title")
    material = _field(value, "material") or attrs.get("material")
    color = _field(value, "color") or attrs.get("color")
    construction = _texts(_field(value, "construction") or attrs.get("construction") or ())
    provenance = _mapping_list(_field(value, "provenance"))
    evidence = _mapping_list(_field(value, "evidence_refs"))
    props = dict(attrs)
    raw_props = _field(value, "properties", {}) or {}
    if isinstance(raw_props, Mapping):
        props.update(raw_props)
    return k11.CompleteOutfitItem(
        item_id=str(item_id) if item_id is not None else None,
        name=_text(name),
        category=_text(_field(value, "category") or attrs.get("category")),
        subcategory=_text(_field(value, "subcategory") or attrs.get("subcategory")),
        construction=construction,
        fit=_text(_field(value, "fit") or attrs.get("fit") or attrs.get("intended_fit")),
        fit_confidence=_num(_field(value, "fit_confidence", attrs.get("fit_confidence"))),
        silhouette=_text(_field(value, "silhouette") or attrs.get("silhouette")),
        material=_text(material),
        textile=_text(_field(value, "textile") or attrs.get("textile")),
        pattern=_text(_field(value, "pattern") or attrs.get("pattern")),
        color=_text(color),
        size_label=_text(_field(value, "size_label") or attrs.get("size_label") or _field(value, "size")),
        measurements=_measurements(value),
        stretch=_field(value, "stretch", attrs.get("stretch")) if isinstance(_field(value, "stretch", attrs.get("stretch")), bool) else None,
        properties=props,
        owned=actual_owned,
        available=available if isinstance(available, bool) else None,
        price=_num(_field(value, "price")),
        currency=_text(_field(value, "currency")),
        source=source or _text(_field(value, "source")) or "unknown",
        role=_text(_field(value, "role") or attrs.get("role")),
        information_state=_information_state(_field(value, "information_state") or attrs.get("information_state") or "unknown"),
        provenance=provenance,
        evidence_refs=evidence,
    )


def temporary_item(value: object, *, source: str | None = None) -> k11.CompleteOutfitItem:
    raw_owned = _field(value, "owned")
    owned = raw_owned if isinstance(raw_owned, bool) else None
    item = outfit_item(value, source=source or "temporary", owned=owned)
    return replace(item, available=_field(value, "available") if isinstance(_field(value, "available"), bool) else item.available)


def item_from_wardrobe(record: object, *, source: str = "wardrobe", provenance_extra: Mapping[str, Any] | None = None) -> k11.CompleteOutfitItem:
    item_id = _field(record, "id") or _field(record, "item_id")
    user_id = _field(record, "user_id")
    provenance = {"source": source, "record_id": str(item_id) if item_id is not None else None}
    if user_id is not None:
        provenance["owner_scope"] = "authenticated_owner"
    if provenance_extra:
        provenance.update(provenance_extra)
    provenance = {key: value for key, value in provenance.items() if value is not None}
    item = outfit_item(record, source=source, owned=True)
    return replace(
        item,
        name=_text(_field(record, "name")) or item.name,
        category=_text(_field(record, "category")) or item.category,
        subcategory=_text(_field(record, "subcategory")) or item.subcategory,
        color=_text(_field(record, "color")) or item.color,
        material=_text(_field(record, "material")) or item.material,
        fit=_text(_field(record, "fit")) or item.fit,
        price=None,
        currency=None,
        available=None,
        source=source,
        information_state="confirmed",
        provenance=(provenance,),
    )


def item_from_catalog(product: object) -> k11.CompleteOutfitItem:
    attrs = _attributes(product)
    product_id = _field(product, "id") or _field(product, "product_id")
    base = outfit_item(product, source="catalog", owned=False)
    return replace(
        base,
        name=_text(_field(product, "title") or _field(product, "name")) or base.name,
        category=_text(_field(product, "category")) or base.category,
        subcategory=_text(_field(product, "subcategory")) or base.subcategory,
        color=_text(attrs.get("color") or _field(product, "color")) or base.color,
        material=_text(attrs.get("material") or _field(product, "material")) or base.material,
        fit=_text(attrs.get("fit") or _field(product, "fit")) or base.fit,
        silhouette=_text(attrs.get("silhouette") or _field(product, "silhouette")) or base.silhouette,
        pattern=_text(attrs.get("pattern") or _field(product, "pattern")) or base.pattern,
        textile=_text(attrs.get("textile") or _field(product, "textile")) or base.textile,
        construction=_texts(attrs.get("construction") or _field(product, "construction") or ()),
        properties=attrs,
        owned=False,
        available=_field(product, "availability") if isinstance(_field(product, "availability"), bool) else _field(product, "available") if isinstance(_field(product, "available"), bool) else None,
        price=_num(_field(product, "price")),
        currency=_text(_field(product, "currency")),
        source="catalog",
        information_state=_information_state(attrs.get("information_state") or "unknown"),
        provenance=({"source": "catalog", "record_id": str(product_id) if product_id is not None else None},),
    )


def item_from_look(item: object) -> k11.CompleteOutfitItem:
    source = _text(_field(item, "source")) or "unknown"
    owned = source == "wardrobe"
    attrs = _attributes(item)
    base = outfit_item(item, source=source, owned=owned)
    item_id = _field(item, "item_id") or _field(item, "id")
    title = _field(item, "title") or _field(item, "name")
    price = None if owned else _num(_field(item, "price"))
    currency = None if owned else _text(_field(item, "currency"))
    available = _field(item, "available")
    if available is None and not owned:
        available = _field(item, "availability")
    return replace(
        base,
        name=_text(title) or base.name,
        item_id=str(item_id) if item_id is not None else None,
        category=_text(_field(item, "category")) or base.category,
        subcategory=_text(_field(item, "subcategory")) or base.subcategory,
        color=_text(_field(item, "color")) or base.color,
        material=_text(_field(item, "material")) or base.material,
        fit=_text(_field(item, "fit")) or base.fit,
        silhouette=_text(_field(item, "silhouette")) or base.silhouette,
        owned=owned,
        available=available if isinstance(available, bool) else None,
        price=price,
        currency=currency,
        properties={**attrs, **{
            "is_synthetic": bool(_field(item, "is_synthetic", False)),
            "is_fixture": bool(_field(item, "is_fixture", False)),
            "ffo_concepts": list(_field(item, "ffo_concepts", ()) or ()),
        }},
        source="wardrobe" if owned else "catalog" if source == "catalog" else source,
        information_state="confirmed" if owned else "unknown",
        provenance=({"source": source, "record_id": str(item_id) if item_id is not None else None},),
    )


def _protected(request: k11.CompleteOutfitRequest, spec: k11.OutfitAlternativeSpec | None = None) -> set[str]:
    protected = set(request.pinned_item_ids) | set(request.preserved_item_ids)
    preserve = tuple(request.preserve) + (spec.preserve if spec else ())
    if any("preserve" in k11._norm(phrase) or phrase == "keep_selected" for phrase in preserve):
        protected.update(request.selected_item_ids)
    return protected


def _item_view(item: k11.CompleteOutfitItem | Mapping[str, Any]) -> dict[str, Any]:
    get = (lambda key, default=None: item.get(key, default)) if isinstance(item, Mapping) else (lambda key, default=None: getattr(item, key, default))
    return {
        "item_id": get("item_id"),
        "name": get("name"),
        "category": get("category"),
        "subcategory": get("subcategory"),
        "role": get("role"),
        "source": get("source"),
        "owned": get("owned"),
        "available": get("available"),
        "price": get("price"),
        "currency": get("currency"),
    }


def _id(item: k11.CompleteOutfitItem | Mapping[str, Any]) -> str:
    value = _field(item, "item_id") or _field(item, "name") or ""
    return str(value)


def transformation_report(
    original_items: Iterable[k11.CompleteOutfitItem],
    result: k11.OutfitAlternative,
    spec: k11.OutfitAlternativeSpec,
    *,
    protected_item_ids: Iterable[str] = (),
    unresolved_requirements: Iterable[str] = (),
) -> dict[str, Any]:
    originals = { _id(item): item for item in original_items if _id(item) }
    revised_evaluation = result.evaluation or {}
    revised_raw = revised_evaluation.get("resolved_outfit_items") or []
    revised = { _id(item): item for item in revised_raw if _id(item) } if revised_raw else originals
    original_ids = list(originals)
    revised_ids = list(revised)
    original_set = set(original_ids)
    revised_set = set(revised_ids)
    added_ids = revised_set - original_set
    removed_ids = original_set - revised_set
    replaced = []
    removes = spec.removes_item_id or (spec.replaces_item_id if spec.kind in _REPLACEMENT_KINDS or spec.kind in {"replacement", "replace"} else None)
    replacement_id = _id(spec.item) if spec.item is not None else None
    if spec.kind in _REPLACEMENT_KINDS or spec.kind in {"replacement", "replace"}:
        if removes:
            removed_ids.discard(removes)
            if replacement_id:
                added_ids.discard(replacement_id)
            replaced.append({
                "removed_item_id": removes,
                "replacement_item_id": replacement_id,
                "removed": _item_view(originals[removes]) if removes in originals else None,
                "added": _item_view(revised[replacement_id]) if replacement_id in revised else _item_view(spec.item) if spec.item else None,
            })
    preserved_ids = original_set & revised_set
    preserved_ids -= {removes} if removes else set()
    preserved_ids -= added_ids
    unchanged_ids = {item_id for item_id in original_set & revised_set if originals[item_id].to_dict() == (revised[item_id].to_dict() if isinstance(revised[item_id], k11.CompleteOutfitItem) else revised[item_id])}
    protected = set(protected_item_ids) & revised_set
    unresolved = tuple(dict.fromkeys(list(result.unresolved_requirements) + list(unresolved_requirements)))
    return {
        "added": [_item_view(revised[item_id]) for item_id in sorted(added_ids)],
        "removed": [_item_view(originals[item_id]) for item_id in sorted(removed_ids)],
        "replaced": replaced,
        "preserved": [_item_view(revised[item_id]) for item_id in sorted(preserved_ids)],
        "added_item_ids": sorted(added_ids),
        "removed_item_ids": sorted(removed_ids),
        "replaced_item_ids": [entry["removed_item_id"] for entry in replaced],
        "replacement_item_ids": [entry["replacement_item_id"] for entry in replaced if entry["replacement_item_id"]],
        "preserved_item_ids": sorted(preserved_ids),
        "unchanged_item_ids": sorted(unchanged_ids),
        "protected_preserved_item_ids": sorted(protected),
        "unresolved_requirements": list(unresolved),
    }


def _validate_alternative_record_identity(request: k11.CompleteOutfitRequest, spec: k11.OutfitAlternativeSpec) -> None:
    if spec.kind in {"no_alternative", "none"}:
        return
    original_ids = {_id(item) for item in request.current_items if _id(item)}
    removes = spec.removes_item_id or spec.replaces_item_id
    if removes and removes not in original_ids:
        raise ValueError("alternative target was not supplied or resolved")
    replacement_kinds = _REPLACEMENT_KINDS | {"replacement", "replace", "footwear-replacement", "accessory-replacement"}
    if spec.kind in replacement_kinds or spec.kind in _REPLACEMENT_KINDS:
        if spec.kind in _REPLACEMENT_KINDS or spec.kind in replacement_kinds:
            if spec.item is None:
                raise ValueError("replacement requires an actual supplied item")
            replacement_id = _id(spec.item)
            if not replacement_id:
                raise ValueError("replacement requires stable record identity")
            if removes and replacement_id == removes:
                raise ValueError("same-record information changes require correct_item, not replacement")
            if replacement_id in original_ids:
                raise ValueError("replacement must not overwrite an existing item identity")


def _purchase_checks(request: k11.CompleteOutfitRequest, spec: k11.OutfitAlternativeSpec, result: k11.OutfitAlternative) -> list[tuple[str, str]]:
    extra: list[tuple[str, str]] = []
    no_purchase = request.no_purchase or request.owned_only or request.user_context.no_purchase
    if no_purchase:
        if spec.requires_purchase or spec.unowned or spec.owned is False:
            extra.append(("blocked", "No-purchase requirement would be violated."))
        if spec.item is not None and spec.kind != "removal" and spec.kind != "remove":
            if spec.item.owned is not True:
                extra.append(("blocked", "No-purchase alternative requires verified ownership."))
    item = spec.item
    if item is None:
        return extra
    proposed_purchase = spec.requires_purchase or item.owned is not True
    if no_purchase:
        proposed_purchase = False
    if not proposed_purchase:
        return extra
    max_budget = request.max_budget if request.max_budget is not None else request.user_context.max_budget
    currency = request.budget_currency or request.user_context.budget_currency
    price = item.price
    if item.available is False:
        extra.append(("conflict", "Proposed purchase is verified unavailable."))
    if max_budget is not None or spec.requires_purchase:
        if price is None:
            extra.append(("needs_information", "Proposed purchase has unknown price; unknown price is not affordable."))
        if not item.currency:
            extra.append(("needs_information", "Proposed purchase has unknown currency."))
        elif currency and item.currency.casefold() != currency.casefold():
            extra.append(("blocked", "Proposed purchase currency is incompatible; no conversion is inferred."))
    if max_budget is not None:
        if price is not None:
            if max_budget == 0 and price > 0:
                extra.append(("blocked", "Proposed purchase exceeds zero budget."))
            elif price > max_budget:
                extra.append(("blocked", "Proposed purchase exceeds maximum budget."))
    return extra


def evaluate_alternative_checked(request: k11.CompleteOutfitRequest, spec: k11.OutfitAlternativeSpec) -> k11.OutfitAlternative:
    _validate_alternative_record_identity(request, spec)
    result = k11.evaluate_alternative(request, spec)
    if result.status in {"no_alternative", "knowledge_unavailable"}:
        return result
    extra = _purchase_checks(request, spec, result)
    tradeoffs = list(result.tradeoffs)
    status = result.status
    no_purchase = request.no_purchase or request.owned_only or request.user_context.no_purchase
    if no_purchase and spec.item is not None and spec.item.owned is True and spec.item.source in {"temporary", "request", "caller_supplied"}:
        tradeoffs.append("Self-reported temporary ownership is unverified.")
        if status == "supported":
            status = "supported_with_conditions"
    if not extra:
        return replace(result, status=status, tradeoffs=tuple(dict.fromkeys(tradeoffs)))
    conflicts = list(result.conflicts) + [message for _, message in extra]
    blocked_statuses = {"blocked", "conflict"}
    if any(kind == "blocked" for kind, _ in extra):
        status = "blocked"
    elif any(kind == "conflict" for kind, _ in extra) and status not in blocked_statuses:
        status = "conflict"
    elif status in {"supported", "supported_with_conditions"}:
        status = next(kind for kind, _ in extra)
    return replace(result, status=status, conflicts=tuple(dict.fromkeys(conflicts)), tradeoffs=tuple(dict.fromkeys(tradeoffs)))


def evaluate_alternative_with_report(request: k11.CompleteOutfitRequest, spec: k11.OutfitAlternativeSpec) -> tuple[k11.OutfitAlternative, dict[str, Any]]:
    result = evaluate_alternative_checked(request, spec)
    report = transformation_report(
        request.current_items,
        result,
        spec,
        protected_item_ids=_protected(request, spec),
        unresolved_requirements=result.unresolved_requirements,
    )
    return result, report


def _owner_profile(profile: object | None) -> object:
    return profile if profile is not None else {}


def evaluate_items(
    items: Iterable[object],
    *,
    profile: object | None = None,
    wardrobe: Iterable[object] = (),
    temporary: bool = False,
    source_context: str = "request",
    feature_context: str | None = None,
    knowledge_eligibility: k11.KnowledgeEligibility | None = None,
    **overrides: Any,
) -> k11.CompleteOutfitEvaluation:
    mapped = tuple(temporary_item(item) if temporary else outfit_item(item) for item in items)
    eligibility = knowledge_eligibility or k11.KnowledgeEligibility()
    values = {
        "current_items": mapped,
        "temporary_context": {"source_context": source_context, **dict(overrides.pop("temporary_context", {}) or {})},
        "knowledge_eligibility": eligibility,
        **overrides,
    }
    if source_context:
        values["temporary_context"]["feature_context"] = feature_context or source_context
    if profile is None:
        request = k11.CompleteOutfitRequest(**values)
    else:
        request = k11.CompleteOutfitRequest.from_owner(_owner_profile(profile), tuple(wardrobe), **values)
    return k11.evaluate_complete_outfit(request)


def evaluate_knowledge_formula(formula_id: str, *, profile: object | None = None, knowledge_eligibility: k11.KnowledgeEligibility | None = None, **overrides: Any) -> k11.CompleteOutfitEvaluation:
    return evaluate_items((), profile=profile, formula_id=formula_id, knowledge_eligibility=knowledge_eligibility, source_context="knowledge_formula", **overrides)


def evaluate_today(recommendation: object, *, wardrobe: Iterable[object], profile: object | None = None, knowledge_eligibility: k11.KnowledgeEligibility | None = None, **overrides: Any) -> k11.CompleteOutfitEvaluation:
    records = {_id(item_from_wardrobe(record)): record for record in wardrobe}
    raw_records = {_id(item_from_wardrobe(record)): record for record in wardrobe}
    components = _field(recommendation, "components", ()) or ()
    ids = [str(_field(component, "id") or _field(component, "item_id") or "") for component in components]
    missing = [item_id for item_id in ids if item_id not in raw_records]
    if missing:
        raise ValueError("generated outfit references unresolved authoritative wardrobe items")
    items = [item_from_wardrobe(raw_records[item_id], source="generated_outfit", provenance_extra={"feature": "today"}) for item_id in ids]
    records.clear()
    return evaluate_items(items, profile=profile, wardrobe=wardrobe, source_context="today", occasion=_text(_field(recommendation, "occasion")), knowledge_eligibility=knowledge_eligibility, **overrides)


def evaluate_discovery(items: Iterable[object], *, profile: object | None = None, wardrobe: Iterable[object] = (), knowledge_eligibility: k11.KnowledgeEligibility | None = None, **overrides: Any) -> k11.CompleteOutfitEvaluation:
    mapped = tuple(item_from_look(item) if _field(item, "item_id") and _field(item, "title") else outfit_item(item) for item in items)
    return evaluate_items(mapped, profile=profile, wardrobe=wardrobe, source_context="discovery", knowledge_eligibility=knowledge_eligibility, **overrides)


def evaluate_complete_look(look: object, *, profile: object | None = None, wardrobe: Iterable[object] = (), knowledge_eligibility: k11.KnowledgeEligibility | None = None, **overrides: Any) -> k11.CompleteOutfitEvaluation:
    slots = _field(look, "slots", {}) or {}
    values = tuple(slots.values()) if isinstance(slots, Mapping) else tuple(slots)
    mapped = [item_from_look(item) for item in values]
    occasion = _text(_field(look, "target_occasion") or _field(look, "occasion")) or overrides.pop("occasion", None)
    aesthetic = _text(_field(look, "target_aesthetic")) or overrides.pop("desired_direction", None)
    return evaluate_items(mapped, profile=profile, wardrobe=wardrobe, source_context="complete_looks", occasion=occasion, desired_direction=aesthetic, knowledge_eligibility=knowledge_eligibility, **overrides)


def evaluate_outfit(outfit: object, *, profile: object | None = None, wardrobe: Iterable[object] = (), source_context: str = "ai_stylist", knowledge_eligibility: k11.KnowledgeEligibility | None = None, **overrides: Any) -> k11.CompleteOutfitEvaluation:
    components = _field(outfit, "components", ()) or ()
    return evaluate_items((outfit_item(component, source="request") for component in components), profile=profile, wardrobe=wardrobe, source_context=source_context, occasion=_text(_field(outfit, "selected_occasion") or _field(outfit, "occasion")), knowledge_eligibility=knowledge_eligibility, **overrides)


def evaluate_ai_stylist(outfit: object, **kwargs: Any) -> k11.CompleteOutfitEvaluation:
    return evaluate_outfit(outfit, source_context="ai_stylist", **kwargs)


def evaluate_outfit_builder(outfit: object, **kwargs: Any) -> k11.CompleteOutfitEvaluation:
    return evaluate_outfit(outfit, source_context="outfit_builder", **kwargs)


def evaluate_wardrobe_item(record: object, *, profile: object | None = None, wardrobe: Iterable[object] = (), knowledge_eligibility: k11.KnowledgeEligibility | None = None, **overrides: Any) -> k11.CompleteOutfitEvaluation:
    return evaluate_items((item_from_wardrobe(record),), profile=profile, wardrobe=wardrobe, source_context="wardrobe", knowledge_eligibility=knowledge_eligibility, **overrides)


def evaluate_saved_look(items: Iterable[k11.CompleteOutfitItem], *, saved_look_id: str, profile: object | None = None, wardrobe: Iterable[object] = (), knowledge_eligibility: k11.KnowledgeEligibility | None = None, **overrides: Any) -> k11.CompleteOutfitEvaluation:
    return evaluate_items(items, profile=profile, wardrobe=wardrobe, source_context="saved_look", feature_context="saved_look", temporary_context={"saved_look_id": saved_look_id}, knowledge_eligibility=knowledge_eligibility, **overrides)


def evaluate_dream_outfit(items: Iterable[object], *, profile: object | None = None, knowledge_eligibility: k11.KnowledgeEligibility | None = None, **overrides: Any) -> k11.CompleteOutfitEvaluation:
    mapped = [temporary_item(item, source="illustrative") for item in items]
    mapped = [replace(item, owned=False, available=None, price=None, currency=None, source="illustrative") for item in mapped]
    return evaluate_items(mapped, profile=profile, source_context="dream_outfit", knowledge_eligibility=knowledge_eligibility, **overrides)


def evaluate_profile(profile: object, *, items: Iterable[object] = (), wardrobe: Iterable[object] = (), knowledge_eligibility: k11.KnowledgeEligibility | None = None, **overrides: Any) -> k11.CompleteOutfitEvaluation:
    return evaluate_items(items, profile=profile, wardrobe=wardrobe, source_context="profile", knowledge_eligibility=knowledge_eligibility, **overrides)


def evaluate_vto(job: object, *, wardrobe: Iterable[object], profile: object | None = None, knowledge_eligibility: k11.KnowledgeEligibility | None = None, **overrides: Any) -> k11.CompleteOutfitEvaluation:
    records = {str(_field(record, "id") or _field(record, "item_id")): record for record in wardrobe}
    ids = [str(item_id) for item_id in (_field(job, "garment_ids", ()) or ())]
    missing = [item_id for item_id in ids if item_id not in records]
    if missing:
        raise ValueError("VTO references unresolved authoritative wardrobe items")
    items = [item_from_wardrobe(records[item_id]) for item_id in ids]
    result = evaluate_items(items, profile=profile, wardrobe=wardrobe, source_context="vto", knowledge_eligibility=knowledge_eligibility, **overrides)
    limitation = "VTO is visual exploration only; recommendation coverage is not simulation coverage, and physical fit, comfort, safety, footwear, accessory, or full-outfit provider support is not established."
    return replace(result, limitations=tuple(dict.fromkeys(result.limitations + (limitation,))))


def _source_and_ownership(items: Iterable[Mapping[str, Any] | k11.CompleteOutfitItem], original_items: Iterable[k11.CompleteOutfitItem] = ()) -> list[dict[str, Any]]:
    original_sources = {_id(item): item.source for item in original_items}
    output = []
    for item in items:
        item_id = _id(item)
        raw_owned = _field(item, "owned")
        owned = raw_owned if isinstance(raw_owned, bool) else None
        source = _field(item, "source") or original_sources.get(item_id) or "unknown"
        if source == "illustrative":
            ownership_state = "illustrative"
        elif source == "catalog":
            ownership_state = "catalog"
        elif owned is True and source in {"wardrobe", "saved_outfit", "saved_look", "generated_outfit"}:
            ownership_state = "verified_owned"
        elif owned is True and source in {"temporary", "request", "caller_supplied"}:
            ownership_state = "self_reported_owned"
        elif owned is False:
            ownership_state = "unowned"
        else:
            ownership_state = "unknown"
        output.append({
            "item_id": item_id or None,
            "name": _field(item, "name"),
            "source": source,
            "owned": owned,
            "ownership_state": ownership_state,
            "available": _field(item, "available"),
            "price": _field(item, "price"),
            "currency": _field(item, "currency"),
            "provenance": list(_field(item, "provenance", ()) or ()),
        })
    return output


def _unavailable_payload(status: str = "knowledge_unavailable") -> dict[str, Any]:
    dimension = lambda subject: {  # noqa: E731
        "status": status,
        "findings": [{"subject": subject, "status": status, "statement": "Required evaluation knowledge is unavailable.", "claim_refs": [], "evidence_refs": [], "conditions": [], "limitations": ["No verified K11 conclusion can be emitted."]}],
        "conditions": [],
        "limitations": ["No verified K11 conclusion can be emitted."],
        "claim_refs": [],
        "evidence_refs": [],
    }
    return {
        "dimensions": {subject: dimension(subject) for subject in k11.K11_SUBJECTS},
        "limitations": ["No customer-eligible K11 conclusion is available for this request."],
        "knowledge_eligibility": {"synthetic_internal": False, "customer_eligible": False, "published": False, "required_claims_available": False, "no_customer_authorization_inferred": True},
        "learning_boundary": {"temporary_only": True, "persisted": False, "automatic_learning": False, "durable_updates": 0, "writes": 0, "no_permanent_preference_inference": True},
        "candidate_retrieval_completeness": {"complete": True, "bounded": True, "source": "request", "reason": "Knowledge is unavailable before candidate evaluation."},
    }


def project(
    evaluation: k11.CompleteOutfitEvaluation,
    *,
    original_items: Iterable[k11.CompleteOutfitItem] = (),
    source_context: str | None = None,
    feature_context: str | None = None,
    candidate_retrieval_completeness: Mapping[str, Any] | None = None,
    transformation: Mapping[str, Any] | None = None,
    alternative_transformations: Iterable[Mapping[str, Any]] = (),
) -> dict[str, Any]:
    data = evaluation.to_dict()
    originals = tuple(original_items)
    resolved = data["resolved_outfit_items"]
    data.update({
        "contract_version": CONTRACT_VERSION,
        "result_type": RESULT_TYPE,
        "customer_eligible": False,
        "authorization": AUTHORIZATION,
        "overall_status": data.pop("overall_status"),
        "source_context": source_context,
        "feature_context": feature_context,
        "source_and_ownership": _source_and_ownership(resolved, originals),
        "candidate_retrieval_completeness": dict(candidate_retrieval_completeness or {"complete": True, "bounded": True, "source": "caller_supplied", "records_read": len(originals), "total_records": len(originals)}),
        "transformation": dict(transformation or {}),
        "alternative_transformations": [dict(item) for item in alternative_transformations],
    })
    return data


def project_alternative(
    result: k11.OutfitAlternative,
    transformation: Mapping[str, Any],
    *,
    original_items: Iterable[k11.CompleteOutfitItem] = (),
    source_context: str | None = None,
    candidate_retrieval_completeness: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    originals = tuple(original_items)
    revised = (result.evaluation or {}).get("resolved_outfit_items") or [_item_view(item) for item in originals]
    status = result.status
    supported = status in {"supported", "supported_with_conditions", "no_alternative"}
    return {
        "contract_version": CONTRACT_VERSION,
        "evaluation_version": k11.EVALUATION_VERSION,
        "result_type": RESULT_TYPE,
        "customer_eligible": False,
        "authorization": AUTHORIZATION,
        "overall_status": status,
        "summary": result.conflicts[0] if result.conflicts else "No suitable supplied alternative; nothing is invented." if status == "no_alternative" else "Alternative evaluated as a complete revised outfit.",
        "resolved_outfit_items": revised,
        "composition_roles": (result.evaluation or {}).get("composition_roles", []),
        "applicable_formula": (result.evaluation or {}).get("applicable_formula"),
        "dimensions": (result.evaluation or {}).get("dimensions", {subject: {"status": status, "findings": [], "conditions": [], "limitations": [], "claim_refs": [], "evidence_refs": []} for subject in k11.K11_SUBJECTS}),
        "physical_feasibility_findings": (result.evaluation or {}).get("physical_feasibility_findings", []),
        "visual_coordination_findings": (result.evaluation or {}).get("visual_coordination_findings", []),
        "practical_suitability_findings": (result.evaluation or {}).get("practical_suitability_findings", []),
        "personalization_findings": (result.evaluation or {}).get("personalization_findings", []),
        "context_findings": (result.evaluation or {}).get("context_findings", []),
        "missing_required_roles": list(result.unresolved_requirements if status == "needs_information" else (result.evaluation or {}).get("missing_required_roles", [])),
        "optional_additions": list((result.evaluation or {}).get("optional_additions", [])),
        "conflicts": list(result.conflicts),
        "blocked": list(result.conflicts) if status == "blocked" else list((result.evaluation or {}).get("blocked", [])),
        "alternatives": [result.to_dict()],
        "clarification_questions": list((result.evaluation or {}).get("clarification_questions", [])),
        "limitations": list(result.tradeoffs) + list(result.conflicts if not supported else []),
        "claim_references": list(result.claim_refs),
        "evidence_references": list(result.evidence_refs),
        "knowledge_eligibility": (result.evaluation or {}).get("knowledge_eligibility", {"customer_eligible": False, "synthetic_internal": False}),
        "information_consumption": list((result.evaluation or {}).get("information_consumption", [])),
        "learning_boundary": (result.evaluation or {}).get("learning_boundary", {"temporary_only": True, "persisted": False, "writes": 0, "durable_updates": 0, "automatic_learning": False}),
        "source_and_ownership": _source_and_ownership(revised, originals),
        "source_context": source_context,
        "transformation": dict(transformation),
        "alternative_transformations": [dict(transformation)],
        "candidate_retrieval_completeness": dict(candidate_retrieval_completeness or {"complete": True, "bounded": True, "source": "caller_supplied"}),
    }


__all__ = [
    "AUTHORIZATION", "CONTRACT_VERSION", "RESULT_TYPE", "evaluate_ai_stylist", "evaluate_alternative_checked",
    "evaluate_alternative_with_report", "evaluate_complete_look", "evaluate_discovery", "evaluate_dream_outfit",
    "evaluate_items", "evaluate_knowledge_formula", "evaluate_outfit", "evaluate_outfit_builder", "evaluate_profile",
    "evaluate_saved_look", "evaluate_today", "evaluate_vto", "evaluate_wardrobe_item", "item_from_catalog",
    "item_from_look", "item_from_wardrobe", "outfit_item", "project", "project_alternative", "temporary_item",
    "transformation_report",
]
