"""K10.3 garment-guidance adapter over the K10.2 internal evaluator.

This module is the only seam between existing feature records and
`garment_intelligence`. It maps records and validated wire payloads into the
evaluator, resolves guest/owner context, and never writes user data or grants
customer eligibility. Feature helpers return ``None`` when no internal
knowledge gate is supplied.
"""

from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Any, Iterable, Mapping

from app.application import garment_intelligence as gi

CONTRACT_VERSION = "k10.3.v1"
RESULT_TYPE = "garment_guidance"
AUTHORIZATION = "synthetic_internal"

_SUMMARIES = {
    "supported": "The supplied garment information is supported for this request.",
    "supported_with_conditions": "The garment guidance is supported with conditions; review the limitations.",
    "needs_information": "More garment information is needed before guidance can be completed.",
    "conflict": "The request conflicts with a saved or explicit preference.",
    "blocked": "An explicit exclusion blocks this garment selection.",
    "no_alternative": "No suitable alternative was found under the supplied constraints.",
    "knowledge_unavailable": "Current garment knowledge is unavailable for this request.",
    "evidence_insufficient": "The supplied evidence is insufficient for the requested conclusion.",
    "processing_failure": "Garment guidance could not be prepared.",
}

_MEASUREMENT_KINDS = {"body", "garment", "brand_body_chart", "brand_garment_chart"}
_MEASUREMENT_DEFINITIONS = {"circumference", "flat_width", "length"}
_MEASUREMENT_VERIFICATION = {
    "unknown", "customer_reported", "manufacturer_specification",
    "verified_measurement", "synthetic_test",
}


@dataclass(frozen=True)
class GarmentSelection:
    """Feature- and wire-independent selection accepted by the evaluator."""

    items: tuple[gi.GarmentItem, ...] = ()
    purpose: str = "general"
    desired_fit: str | None = None
    desired_silhouette: str | None = None
    desired_effect: str | None = None
    desired_changes: tuple[str, ...] = ()
    preserve: tuple[str, ...] = ()
    acceptable_tradeoffs: tuple[str, ...] = ()
    occasion: str | None = None
    temporary_preferred_fit: str | None = None
    temporary_comfort_requirements: tuple[str, ...] = ()
    temporary_dress_requirements: tuple[str, ...] = ()
    movement_required: bool = False
    sitting_walking: bool = False
    virtual_tryon: bool = False
    physical_fit_requested: bool = False
    visual_requested: bool = True
    practical_requested: bool = True
    wants_alternatives: bool = False
    owned_only: bool = False
    no_purchase: bool = False
    candidate_items: tuple[gi.GarmentItem, ...] = ()
    feedback: str | None = None

    def request(self) -> gi.GarmentRequest:
        return gi.GarmentRequest(
            items=self.items,
            purpose=self.purpose,
            desired_fit=self.desired_fit,
            desired_silhouette=self.desired_silhouette,
            desired_effect=self.desired_effect,
            desired_changes=self.desired_changes,
            preserve=self.preserve,
            acceptable_tradeoffs=self.acceptable_tradeoffs,
            occasion=self.occasion,
            temporary_preferred_fit=self.temporary_preferred_fit,
            temporary_comfort_requirements=self.temporary_comfort_requirements,
            temporary_dress_requirements=self.temporary_dress_requirements,
            movement_required=self.movement_required,
            sitting_walking=self.sitting_walking,
            virtual_tryon=self.virtual_tryon,
            physical_fit_requested=self.physical_fit_requested,
            visual_requested=self.visual_requested,
            practical_requested=self.practical_requested,
            wants_alternatives=self.wants_alternatives,
            owned_only=self.owned_only,
            no_purchase=self.no_purchase,
            candidate_items=self.candidate_items,
            feedback=self.feedback,
        )


def _field(value: object, name: str, default: object = None) -> object:
    if isinstance(value, Mapping):
        return value.get(name, default)
    return getattr(value, name, default)


def _text(value: object) -> str | None:
    if isinstance(value, str) and value.strip():
        return value.strip()
    return None


def _texts(value: object) -> tuple[str, ...]:
    if isinstance(value, str):
        return (value.strip(),) if value.strip() else ()
    if isinstance(value, (list, tuple, set, frozenset)):
        return tuple(
            item.strip() for item in value if isinstance(item, str) and item.strip()
        )
    return ()


def _number(value: object, name: str, *, positive: bool = True) -> float | None:
    if type(value) not in (int, float):
        return None
    try:
        number = float(value)
    except (OverflowError, ValueError):
        return None
    if not math.isfinite(number) or (positive and number <= 0):
        return None
    return number


def measurement_from_wire(value: object) -> gi.GarmentMeasurement:
    """Map a validated measurement payload or existing measurement object."""
    if isinstance(value, gi.GarmentMeasurement):
        return value
    point = _text(_field(value, "point"))
    number = _number(_field(value, "value"), "value")
    unit = _text(_field(value, "unit")) or "cm"
    definition = _text(_field(value, "definition")) or "circumference"
    kind = _text(_field(value, "kind")) or "garment"
    if not point or number is None or kind not in _MEASUREMENT_KINDS:
        raise ValueError("invalid measurement")
    if definition not in _MEASUREMENT_DEFINITIONS:
        raise ValueError("invalid measurement definition")
    verification_status = _text(
        _field(value, "verification_status", _field(value, "verificationStatus"))
    ) or "unknown"
    if verification_status not in _MEASUREMENT_VERIFICATION:
        raise ValueError("invalid measurement verification status")
    measured_at = _text(_field(value, "measured_at", _field(value, "measuredAt")))
    if measured_at is not None:
        from datetime import date
        try:
            date.fromisoformat(measured_at[:10])
        except ValueError as exc:
            raise ValueError("invalid measurement date") from exc
    uncertainty = _field(value, "uncertainty")
    if uncertainty is not None:
        uncertainty = _number(uncertainty, "uncertainty", positive=False)
        if uncertainty is None or uncertainty < 0 or uncertainty > 1:
            raise ValueError("invalid measurement uncertainty")
    return gi.GarmentMeasurement(
        point=point,
        value=number,
        unit=unit,
        definition=definition,
        kind=kind,
        source=_text(_field(value, "source")) or "unknown",
        confirmed=bool(_field(value, "confirmed", False)),
        uncertainty=uncertainty,
        verification_status=verification_status,
        measured_at=measured_at,
        variant_id=_text(_field(value, "variant_id", _field(value, "variantId"))),
    )


def garment_item(value: object) -> gi.GarmentItem:
    """Map a feature record (wardrobe, product, look slot, candidate) to the evaluator item."""
    if isinstance(value, gi.GarmentItem):
        return value
    product = _field(value, "product")
    source = product if product is not None else value
    attributes = _field(source, "attributes", {}) or {}
    attributes = dict(attributes) if isinstance(attributes, Mapping) else {}
    def attribute_value(raw: object) -> object:
        return raw.get("value") if isinstance(raw, Mapping) and "value" in raw else raw
    item_id = (
        _field(source, "item_id")
        or _field(source, "itemId")
        or _field(source, "id")
    )
    name = _field(source, "name") or _field(source, "title")
    owned = _field(source, "owned")
    source_kind = _text(_field(source, "source"))
    if owned is None:
        owned = (
            source_kind == "wardrobe"
            or (_field(source, "user_id") is not None and product is None)
        )
    available = _field(source, "available")
    if available is None:
        available = _field(source, "availability")
    measurements = tuple(
        measurement_from_wire(item)
        for item in (_field(source, "measurements", None) or attributes.get("measurements", ()) or ())
    )
    return gi.GarmentItem(
        item_id=str(item_id) if item_id is not None else None,
        name=_text(name),
        category=_text(_field(source, "category") or attributes.get("category")),
        subcategory=_text(
            _field(source, "subcategory") or attributes.get("subcategory")
        ),
        construction=tuple(
            _text(value)
            for value in (
                _field(source, "construction")
                or attribute_value(attributes.get("construction"))
                or ()
            )
            if _text(value)
        ),
        fit=_text(_field(source, "fit") or attributes.get("fit")),
        fit_confidence=_number(
            _field(source, "fit_confidence", attributes.get("fit_confidence")),
            "fit_confidence",
            positive=False,
        ),
        silhouette=_text(
            _field(source, "silhouette") or attributes.get("silhouette")
        ),
        material=_text(
            _field(source, "material") or attributes.get("material")
        ),
        textile=_text(_field(source, "textile") or attributes.get("textile")),
        pattern=_text(_field(source, "pattern") or attributes.get("pattern")),
        color=_text(_field(source, "color") or attributes.get("color")),
        size_label=_text(
            _field(source, "size_label")
            or attributes.get("size_label")
            or _field(source, "size")
        ),
        measurements=measurements,
        stretch=attribute_value(_field(source, "stretch", attributes.get("stretch"))),
        properties=attributes,
        owned=bool(owned),
        available=available,
        price=_number(_field(source, "price"), "price", positive=False),
        currency=_text(_field(source, "currency")),
        source=_text(_field(source, "source"))
        or ("wardrobe" if owned else "product" if product is not None else "request"),
    )


def selection_from_wire(payload: object) -> GarmentSelection:
    """Map a validated API request model to the evaluator selection."""
    return GarmentSelection(
        items=tuple(
            garment_item(item) for item in (_field(payload, "items", ()) or ())
        ),
        purpose=_text(_field(payload, "purpose")) or "general",
        desired_fit=_text(_field(payload, "desired_fit")),
        desired_silhouette=_text(_field(payload, "desired_silhouette")),
        desired_effect=_text(_field(payload, "desired_effect")),
        desired_changes=_texts(_field(payload, "desired_changes")),
        preserve=_texts(_field(payload, "preserve")),
        acceptable_tradeoffs=_texts(_field(payload, "acceptable_tradeoffs")),
        occasion=_text(_field(payload, "occasion")),
        temporary_preferred_fit=_text(_field(payload, "temporary_preferred_fit")),
        temporary_comfort_requirements=_texts(
            _field(payload, "temporary_comfort_requirements")
        ),
        temporary_dress_requirements=_texts(
            _field(payload, "temporary_dress_requirements")
        ),
        movement_required=bool(_field(payload, "movement_required", False)),
        sitting_walking=bool(_field(payload, "sitting_walking", False)),
        virtual_tryon=bool(_field(payload, "virtual_tryon", False)),
        physical_fit_requested=bool(
            _field(payload, "physical_fit_requested", False)
        ),
        visual_requested=bool(_field(payload, "visual_requested", True)),
        practical_requested=bool(_field(payload, "practical_requested", True)),
        wants_alternatives=bool(_field(payload, "wants_alternatives", False)),
        owned_only=bool(_field(payload, "owned_only", False)),
        no_purchase=bool(_field(payload, "no_purchase", False)),
        candidate_items=tuple(
            garment_item(item)
            for item in (_field(payload, "candidate_items", ()) or ())
        ),
        feedback=_text(_field(payload, "feedback")),
    )


def owner_context(
    profile: object,
    wardrobe: Iterable[object] = (),
) -> gi.GarmentUserContext:
    return gi.GarmentUserContext.from_owner(profile, tuple(wardrobe))


def guest_context() -> gi.GarmentUserContext:
    return gi.GarmentUserContext()


def interaction(
    selection: GarmentSelection,
    context: gi.GarmentUserContext | None = None,
    gate: gi.GarmentKnowledgeGate | None = None,
) -> gi.GarmentInteraction | None:
    if gate is None:
        return None
    return gi.GarmentInteraction.create(
        selection.request(), context or guest_context(), gate, index=gate.index
    )


def evaluate_selection(
    selection: GarmentSelection,
    context: gi.GarmentUserContext | None = None,
    gate: gi.GarmentKnowledgeGate | None = None,
) -> gi.GarmentEvaluation | None:
    if gate is None:
        return None
    return gi.evaluate(gate.index, selection.request(), context or guest_context(), gate)


def evaluate_items(
    items: Iterable[object],
    *,
    context: gi.GarmentUserContext | None = None,
    gate: gi.GarmentKnowledgeGate | None = None,
    purpose: str = "general",
    **kwargs: Any,
) -> gi.GarmentEvaluation | None:
    selection = GarmentSelection(
        items=tuple(garment_item(item) for item in items),
        purpose=purpose,
        **kwargs,
    )
    return evaluate_selection(selection, context, gate)


def _context_for(
    profile: object | None, wardrobe: Iterable[object]
) -> gi.GarmentUserContext:
    return guest_context() if profile is None else owner_context(profile, wardrobe)


def _by_id(records: Iterable[object]) -> dict[str, object]:
    result = {}
    for record in records:
        item_id = _field(record, "id") or _field(record, "item_id")
        if item_id is not None:
            result[str(item_id)] = record
    return result


def evaluate_today(
    recommendation: object,
    *,
    profile: object | None = None,
    wardrobe: Iterable[object] = (),
    gate: gi.GarmentKnowledgeGate | None = None,
) -> gi.GarmentEvaluation | None:
    """Callable seam for the existing Today's Look representation."""
    wardrobe = tuple(wardrobe)
    records = _by_id(wardrobe)
    components = _field(recommendation, "components", ()) or ()
    items = []
    for component in components:
        item_id = _field(component, "id")
        record = records.get(str(item_id)) if item_id is not None else None
        items.append(garment_item(record if record is not None else component))
    return evaluate_items(
        items,
        context=_context_for(profile, wardrobe),
        gate=gate,
        occasion=_text(_field(recommendation, "occasion")),
    )


def evaluate_discovery_product(
    product: object,
    *,
    profile: object | None = None,
    wardrobe: Iterable[object] = (),
    gate: gi.GarmentKnowledgeGate | None = None,
    occasion: str | None = None,
) -> gi.GarmentEvaluation | None:
    """Callable seam for one Discovery catalog product."""
    return evaluate_items(
        (product,),
        context=_context_for(profile, wardrobe),
        gate=gate,
        occasion=occasion,
    )


def evaluate_complete_look(
    look: object,
    *,
    profile: object | None = None,
    wardrobe: Iterable[object] = (),
    gate: gi.GarmentKnowledgeGate | None = None,
) -> gi.GarmentEvaluation | None:
    """Callable seam for a Discovery complete look (slots mapping)."""
    slots = _field(look, "slots", {}) or {}
    values = tuple(slots.values()) if isinstance(slots, Mapping) else tuple(slots)
    return evaluate_items(
        values,
        context=_context_for(profile, wardrobe),
        gate=gate,
        occasion=_text(_field(look, "target_occasion")),
    )


def evaluate_outfit(
    outfit: object,
    *,
    profile: object | None = None,
    wardrobe: Iterable[object] = (),
    gate: gi.GarmentKnowledgeGate | None = None,
) -> gi.GarmentEvaluation | None:
    """Callable seam for AI Stylist / Outfit Builder owned components."""
    return evaluate_items(
        _field(outfit, "components", ()) or (),
        context=_context_for(profile, wardrobe),
        gate=gate,
        occasion=_text(_field(outfit, "selected_occasion")),
    )


def evaluate_wardrobe_item(
    record: object,
    *,
    profile: object | None = None,
    wardrobe: Iterable[object] = (),
    gate: gi.GarmentKnowledgeGate | None = None,
    occasion: str | None = None,
    wants_alternatives: bool = True,
) -> gi.GarmentEvaluation | None:
    """Callable seam for one Digital Wardrobe item and owned alternatives."""
    wardrobe = tuple(wardrobe)
    return evaluate_items(
        (record,),
        context=_context_for(profile, wardrobe),
        gate=gate,
        occasion=occasion,
        wants_alternatives=wants_alternatives,
        owned_only=wants_alternatives,
    )


def evaluate_vto(
    job: object,
    *,
    profile: object | None = None,
    wardrobe: Iterable[object] = (),
    gate: gi.GarmentKnowledgeGate | None = None,
) -> gi.GarmentEvaluation | None:
    """Callable VTO boundary seam: visual simulation is never physical-fit evidence."""
    wardrobe = tuple(wardrobe)
    records = _by_id(wardrobe)
    garment_ids = _field(job, "garment_ids", ()) or ()
    items = []
    for garment_id in garment_ids:
        record = records.get(str(garment_id))
        items.append(garment_item(record if record is not None else {"id": garment_id}))
    return evaluate_items(
        items,
        context=_context_for(profile, wardrobe),
        gate=gate,
        virtual_tryon=True,
        physical_fit_requested=True,
    )


def summary(status: str) -> str:
    return _SUMMARIES.get(status, _SUMMARIES["processing_failure"])


def project(evaluation: gi.GarmentEvaluation) -> dict[str, Any]:
    """Compact wire projection with K10.3 metadata."""
    data = evaluation.to_dict()
    data.update(
        {
            "contract_version": CONTRACT_VERSION,
            "result_type": RESULT_TYPE,
            "authorization": AUTHORIZATION,
            "summary": summary(evaluation.status),
        }
    )
    return data


__all__ = [
    "AUTHORIZATION",
    "CONTRACT_VERSION",
    "GarmentSelection",
    "RESULT_TYPE",
    "evaluate_complete_look",
    "evaluate_discovery_product",
    "evaluate_items",
    "evaluate_outfit",
    "evaluate_selection",
    "evaluate_today",
    "evaluate_vto",
    "evaluate_wardrobe_item",
    "garment_item",
    "guest_context",
    "interaction",
    "measurement_from_wire",
    "owner_context",
    "project",
    "selection_from_wire",
    "summary",
]
