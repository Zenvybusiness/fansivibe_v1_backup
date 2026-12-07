"""Shared K9.3 color-guidance adapter over the K9.2 evaluator.

This module is the only seam between existing feature records and
`color_intelligence`. It maps records/selections into `ColorRequest` /
`ColorUserContext`, and it never writes user data or grants customer
eligibility. Feature helpers return `None` when no internal knowledge
gate is supplied, so draft-dependent guidance stays withheld.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Iterable, Mapping

from app.application import color_intelligence as ci

CONTRACT_VERSION = "k9.3.v1"
RESULT_TYPE = "color_guidance"
AUTHORIZATION = "synthetic_internal"

_SUMMARIES = {
    "supported": "The supplied colors are supported for this request.",
    "supported_with_conditions": "The supplied colors are supported with conditions; review the limitations.",
    "needs_information": "More color information is needed before guidance can be completed.",
    "partial": "Only part of the requested color assessment could be completed.",
    "conflict": "The request conflicts with a saved or explicit preference.",
    "blocked": "An explicit exclusion blocks this color selection.",
    "no_alternative": "No supported available alternative was found.",
    "knowledge_unavailable": "Current color knowledge is unavailable for this request.",
    "processing_failure": "Color guidance could not be prepared.",
}


@dataclass(frozen=True)
class ColorSelection:
    """Feature- and wire-independent selection accepted by the evaluator."""

    items: tuple[ci.ColorWardrobeItem, ...] = ()
    palette: str | None = None
    occasion: str | None = None
    dress_requirements: tuple[str, ...] = ()
    desired_effect: str | None = None
    temporary_preferred_colors: tuple[str, ...] | None = None
    temporary_disliked_colors: tuple[str, ...] | None = None
    exclusions: tuple[str, ...] | None = None
    keep_item_id: str | None = None
    lighting: str | None = None
    wants_alternatives: bool = False

    def request(self) -> ci.ColorRequest:
        return ci.ColorRequest(
            items=self.items,
            palette=self.palette,
            occasion=self.occasion,
            dress_requirements=self.dress_requirements,
            desired_effect=self.desired_effect,
            temporary_preferred_colors=self.temporary_preferred_colors,
            temporary_disliked_colors=self.temporary_disliked_colors,
            exclusions=self.exclusions,
            keep_item_id=self.keep_item_id,
            lighting=self.lighting,
            wants_alternatives=self.wants_alternatives,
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
        return (value,) if value.strip() else ()
    if isinstance(value, (list, tuple, set, frozenset)):
        return tuple(
            item.strip() for item in value if isinstance(item, str) and item.strip()
        )
    return ()


def color_item(value: object) -> ci.ColorWardrobeItem:
    """Map a feature record (wardrobe item, look item, candidate) to the evaluator item."""
    product = _field(value, "product")
    source = product if product is not None else value
    item_id = _field(source, "item_id") or _field(source, "id")
    name = _field(source, "name") or _field(source, "title")
    return ci.ColorWardrobeItem(
        color=_text(_field(source, "color")) or "",
        item_id=str(item_id) if item_id is not None else None,
        name=_text(name),
        role=_text(_field(source, "role")),
        category=_text(_field(source, "category")),
        material=_text(_field(source, "material")),
        finish=_text(_field(source, "finish")),
        available=_field(source, "available"),
        owned=_field(source, "owned"),
        price=_field(source, "price"),
        currency=_text(_field(source, "currency")),
    )


def selection_from_wire(payload: object) -> ColorSelection:
    """Map a validated API request model to the evaluator selection."""
    return ColorSelection(
        items=tuple(color_item(item) for item in (_field(payload, "items", ()) or ())),
        palette=_text(_field(payload, "palette")),
        occasion=_text(_field(payload, "occasion")),
        dress_requirements=_texts(_field(payload, "dress_requirements")),
        desired_effect=_text(_field(payload, "desired_effect")),
        temporary_preferred_colors=(
            None
            if _field(payload, "temporary_preferred_colors") is None
            else _texts(_field(payload, "temporary_preferred_colors"))
        ),
        temporary_disliked_colors=(
            None
            if _field(payload, "temporary_disliked_colors") is None
            else _texts(_field(payload, "temporary_disliked_colors"))
        ),
        exclusions=(
            None
            if _field(payload, "exclusions") is None
            else _texts(_field(payload, "exclusions"))
        ),
        keep_item_id=_text(_field(payload, "keep_item_id")),
        lighting=_text(_field(payload, "lighting")),
        wants_alternatives=bool(_field(payload, "wants_alternatives", False)),
    )


def owner_context(
    profile: object,
    wardrobe: Iterable[object] = (),
    *,
    appearance_consent: bool = False,
) -> ci.ColorUserContext:
    return ci.ColorUserContext.from_owner(
        profile, tuple(wardrobe), appearance_consent=appearance_consent
    )


def guest_context() -> ci.ColorUserContext:
    return ci.ColorUserContext()


def interaction(
    selection: ColorSelection,
    context: ci.ColorUserContext | None = None,
    gate: ci.ColorKnowledgeGate | None = None,
) -> ci.ColorInteraction | None:
    """Return a continuation-capable interaction, or None when withheld."""
    if gate is None:
        return None
    return ci.ColorInteraction.create(
        selection.request(), context or guest_context(), gate, index=gate.index
    )


def evaluate_selection(
    selection: ColorSelection,
    context: ci.ColorUserContext | None = None,
    gate: ci.ColorKnowledgeGate | None = None,
) -> ci.ColorEvaluation | None:
    if gate is None:
        return None
    return ci.evaluate(gate.index, selection.request(), context or guest_context(), gate)


def evaluate_items(
    items: Iterable[object],
    *,
    context: ci.ColorUserContext | None = None,
    gate: ci.ColorKnowledgeGate | None = None,
    palette: str | None = None,
    occasion: str | None = None,
    dress_requirements: Iterable[str] = (),
    desired_effect: str | None = None,
    temporary_preferred_colors: Iterable[str] | None = None,
    temporary_disliked_colors: Iterable[str] | None = None,
    exclusions: Iterable[str] | None = None,
    keep_item_id: str | None = None,
    lighting: str | None = None,
    wants_alternatives: bool = False,
) -> ci.ColorEvaluation | None:
    selection = ColorSelection(
        items=tuple(color_item(item) for item in items),
        palette=palette,
        occasion=occasion,
        dress_requirements=tuple(dress_requirements),
        desired_effect=desired_effect,
        temporary_preferred_colors=(
            None
            if temporary_preferred_colors is None
            else tuple(temporary_preferred_colors)
        ),
        temporary_disliked_colors=(
            None
            if temporary_disliked_colors is None
            else tuple(temporary_disliked_colors)
        ),
        exclusions=None if exclusions is None else tuple(exclusions),
        keep_item_id=keep_item_id,
        lighting=lighting,
        wants_alternatives=wants_alternatives,
    )
    return evaluate_selection(selection, context, gate)


def _context_for(profile: object | None, wardrobe: Iterable[object]) -> ci.ColorUserContext:
    return guest_context() if profile is None else owner_context(profile, wardrobe)


def evaluate_today(
    recommendation: object,
    *,
    profile: object | None = None,
    wardrobe: Iterable[object] = (),
    gate: ci.ColorKnowledgeGate | None = None,
) -> ci.ColorEvaluation | None:
    """Fixture seam for the Home/Today derived look."""
    return evaluate_items(
        _field(recommendation, "components", ()) or (),
        context=_context_for(profile, wardrobe),
        gate=gate,
        occasion=_text(_field(recommendation, "occasion")),
    )


def evaluate_discovery(
    candidates: Iterable[object],
    *,
    profile: object | None = None,
    wardrobe: Iterable[object] = (),
    gate: ci.ColorKnowledgeGate | None = None,
    palette: str | None = None,
    occasion: str | None = None,
) -> ci.ColorEvaluation | None:
    """Fixture seam for Discovery/For You candidates and palette requests."""
    return evaluate_items(
        candidates,
        context=_context_for(profile, wardrobe),
        gate=gate,
        palette=palette,
        occasion=occasion,
    )


def evaluate_complete_look(
    look: object,
    *,
    profile: object | None = None,
    wardrobe: Iterable[object] = (),
    gate: ci.ColorKnowledgeGate | None = None,
    palette: str | None = None,
    occasion: str | None = None,
) -> ci.ColorEvaluation | None:
    """Fixture seam for AI Stylist/Complete Looks assembly."""
    slots = _field(look, "slots", {}) or {}
    return evaluate_items(
        tuple(slots.values()) if isinstance(slots, Mapping) else slots,
        context=_context_for(profile, wardrobe),
        gate=gate,
        palette=palette,
        occasion=occasion,
    )


def evaluate_wardrobe_item(
    record: object,
    *,
    profile: object | None = None,
    wardrobe: Iterable[object] = (),
    gate: ci.ColorKnowledgeGate | None = None,
    occasion: str | None = None,
    temporary_disliked_colors: Iterable[str] | None = None,
    exclusions: Iterable[str] | None = None,
    wants_alternatives: bool = True,
) -> ci.ColorEvaluation | None:
    """Fixture seam for one Digital Wardrobe item and owned alternatives."""
    return evaluate_items(
        (record,),
        context=_context_for(profile, wardrobe),
        gate=gate,
        occasion=occasion,
        temporary_disliked_colors=temporary_disliked_colors,
        exclusions=exclusions,
        wants_alternatives=wants_alternatives,
    )


def summary(status: str) -> str:
    return _SUMMARIES.get(status, _SUMMARIES["partial"])


def project(evaluation: ci.ColorEvaluation) -> dict[str, Any]:
    """Compact wire projection with K9.3 metadata."""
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
    "ColorSelection",
    "RESULT_TYPE",
    "color_item",
    "evaluate_complete_look",
    "evaluate_discovery",
    "evaluate_items",
    "evaluate_selection",
    "evaluate_today",
    "evaluate_wardrobe_item",
    "guest_context",
    "interaction",
    "owner_context",
    "project",
    "selection_from_wire",
    "summary",
]
