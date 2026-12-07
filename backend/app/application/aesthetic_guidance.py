"""Application adapter for K12.3 Style Identity and Aesthetic Intelligence.

Connects K12.2 (`aesthetic_intelligence.py`) to authoritative owner context,
wardrobe/catalog/saved-look records, guest ephemeral evaluation, bounded
structured intent resolution, temporary interactions, and feature adapters.

No second recommendation engine, no persistent writes, no automatic learning,
and no production customer activation (default KnowledgeEligibility fails closed).
"""
from __future__ import annotations

from dataclasses import replace
from typing import Any, Iterable, Mapping

from app.application import aesthetic_intelligence as k12
from app.application import color_intelligence as k9
from app.data.ffo import aesthetic_access
from app.domain.learning_controls import LearningControls

CONTRACT_VERSION = "k12.3.v1"
RESULT_TYPE = "aesthetic_guidance"

SUPPORTED_OPERATIONS = ("evaluate", "answer", "correct", "alternative")
SUPPORTED_PURPOSES = k12.EVALUATION_PURPOSES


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


def _id(item: k12.AestheticItem | Mapping[str, Any]) -> str:
    if isinstance(item, k12.AestheticItem):
        return item.effective_id()
    return str(_field(item, "item_id") or _field(item, "id") or "")


def aesthetic_item(
    value: object,
    *,
    source: str | None = None,
    owned: bool | None = None,
    ownership_state: str | None = None,
) -> k12.AestheticItem:
    if isinstance(value, k12.AestheticItem) and source is None and owned is None and ownership_state is None:
        return value
    attrs = _attributes(value)
    item_id = _field(value, "item_id") or _field(value, "itemId") or _field(value, "id")
    raw_owned = _field(value, "owned")
    actual_owned = (raw_owned if isinstance(raw_owned, bool) else None) if owned is None else owned
    available = _field(value, "available")
    if available is None:
        available = _field(value, "availability")
    colors = _texts(_field(value, "colors") or attrs.get("colors"))
    color = _text(_field(value, "color") or attrs.get("color"))
    construction = _text(_field(value, "construction") or attrs.get("construction"))
    if not construction:
        c_list = _texts(_field(value, "construction") or attrs.get("construction"))
        construction = c_list[0] if c_list else None
    src = source or _text(_field(value, "source")) or "unknown"
    eff_ownership = ownership_state or _text(_field(value, "ownership_state")) or (
        "illustrative" if src == "illustrative"
        else "catalog" if src == "catalog"
        else "verified_owned" if (actual_owned is True and src in {"wardrobe", "saved_look", "generated_outfit"})
        else "self_reported_owned" if (actual_owned is True and src in {"temporary", "request"})
        else "unowned" if actual_owned is False
        else "unknown"
    )
    raw_props = _field(value, "properties", {}) or {}
    props = {**attrs, **(dict(raw_props) if isinstance(raw_props, Mapping) else {})}
    return k12.AestheticItem(
        item_id=str(item_id) if item_id is not None else None,
        name=_text(_field(value, "name") or _field(value, "title")),
        category=_text(_field(value, "category") or attrs.get("category")),
        subcategory=_text(_field(value, "subcategory") or attrs.get("subcategory")),
        role=_text(_field(value, "role") or attrs.get("role")),
        color=color,
        colors=colors,
        material=_text(_field(value, "material") or attrs.get("material")),
        texture=_text(_field(value, "texture") or attrs.get("texture")),
        finish=_text(_field(value, "finish") or attrs.get("finish")),
        pattern=_text(_field(value, "pattern") or attrs.get("pattern")),
        construction=construction,
        fit=_text(_field(value, "fit") or attrs.get("fit") or attrs.get("intended_fit")),
        silhouette=_text(_field(value, "silhouette") or attrs.get("silhouette")),
        detailing=_text(_field(value, "detailing") or attrs.get("detailing")),
        footwear_subtype=_text(_field(value, "footwear_subtype") or attrs.get("footwear_subtype")),
        accessory_subtype=_text(_field(value, "accessory_subtype") or attrs.get("accessory_subtype")),
        catalog_style_tags=_texts(_field(value, "catalog_style_tags") or _field(value, "style_tags") or attrs.get("style_tags")),
        evidence_source=src,
        ownership_state=eff_ownership,
        owned=actual_owned,
        price=_num(_field(value, "price")),
        currency=_text(_field(value, "currency")),
        available=available if isinstance(available, bool) else None,
        requires_purchase=bool(_field(value, "requires_purchase", False)),
        properties=props,
        information_state=_text(_field(value, "information_state") or attrs.get("information_state")) or "unknown",
    )


def temporary_item(value: object, *, source: str | None = None) -> k12.AestheticItem:
    raw_owned = _field(value, "owned")
    owned = raw_owned if isinstance(raw_owned, bool) else None
    src = source or "temporary"
    ownership_state = (
        "illustrative" if src == "illustrative"
        else "self_reported_owned" if owned is True
        else "unowned" if owned is False
        else "unknown"
    )
    return aesthetic_item(value, source=src, owned=owned, ownership_state=ownership_state)


def item_from_wardrobe(
    record: object,
    *,
    source: str = "wardrobe",
    provenance_extra: Mapping[str, Any] | None = None,
) -> k12.AestheticItem:
    item_id = _field(record, "id") or _field(record, "item_id")
    base = aesthetic_item(record, source=source, owned=True, ownership_state="verified_owned")
    props = dict(base.properties)
    props["provenance"] = {
        "source": source,
        "record_id": str(item_id) if item_id is not None else None,
        **({"owner_scope": "authenticated_owner"} if _field(record, "user_id") is not None else {}),
        **(dict(provenance_extra) if provenance_extra else {}),
    }
    return replace(
        base,
        item_id=str(item_id) if item_id is not None else base.item_id,
        name=_text(_field(record, "name")) or base.name,
        category=_text(_field(record, "category")) or base.category,
        subcategory=_text(_field(record, "subcategory")) or base.subcategory,
        color=_text(_field(record, "color")) or base.color,
        material=_text(_field(record, "material")) or base.material,
        fit=_text(_field(record, "fit")) or base.fit,
        price=None,
        currency=None,
        available=None,
        evidence_source=source,
        ownership_state="verified_owned",
        owned=True,
        information_state="confirmed",
        properties=props,
    )


def item_from_catalog(product: object) -> k12.AestheticItem:
    attrs = _attributes(product)
    product_id = _field(product, "id") or _field(product, "product_id")
    base = aesthetic_item(product, source="catalog", owned=False, ownership_state="catalog")
    avail = _field(product, "availability")
    if not isinstance(avail, bool):
        avail = _field(product, "available")
    props = dict(base.properties)
    props["provenance"] = {"source": "catalog", "record_id": str(product_id) if product_id is not None else None}
    return replace(
        base,
        item_id=str(product_id) if product_id is not None else base.item_id,
        name=_text(_field(product, "title") or _field(product, "name")) or base.name,
        category=_text(_field(product, "category")) or base.category,
        subcategory=_text(_field(product, "subcategory")) or base.subcategory,
        color=_text(attrs.get("color") or _field(product, "color")) or base.color,
        material=_text(attrs.get("material") or _field(product, "material")) or base.material,
        fit=_text(attrs.get("fit") or _field(product, "fit")) or base.fit,
        silhouette=_text(attrs.get("silhouette") or _field(product, "silhouette")) or base.silhouette,
        pattern=_text(attrs.get("pattern") or _field(product, "pattern")) or base.pattern,
        catalog_style_tags=_texts(_field(product, "style_tags") or attrs.get("style_tags")) or base.catalog_style_tags,
        owned=False,
        ownership_state="catalog",
        available=avail if isinstance(avail, bool) else None,
        price=_num(_field(product, "price")),
        currency=_text(_field(product, "currency")),
        evidence_source="catalog",
        requires_purchase=True,
        information_state=_text(attrs.get("information_state")) or "unknown",
        properties=props,
    )


def item_from_look(item: object) -> k12.AestheticItem:
    source = _text(_field(item, "source")) or "unknown"
    owned = True if source == "wardrobe" else (False if source in {"catalog", "illustrative"} else None)
    ownership_state = (
        "verified_owned" if source == "wardrobe"
        else "catalog" if source == "catalog"
        else "illustrative" if source == "illustrative"
        else "unknown"
    )
    base = aesthetic_item(item, source=source, owned=owned, ownership_state=ownership_state)
    item_id = _field(item, "item_id") or _field(item, "id")
    price = None if owned is True or source == "illustrative" else _num(_field(item, "price"))
    currency = None if owned is True or source == "illustrative" else _text(_field(item, "currency"))
    avail = _field(item, "available")
    if avail is None and not owned and source != "illustrative":
        avail = _field(item, "availability")
    return replace(
        base,
        item_id=str(item_id) if item_id is not None else base.item_id,
        name=_text(_field(item, "title") or _field(item, "name")) or base.name,
        owned=owned,
        ownership_state=ownership_state,
        available=avail if isinstance(avail, bool) else None,
        price=price,
        currency=currency,
        evidence_source=source,
        information_state="confirmed" if source == "wardrobe" else "unknown",
    )


def resolve_structured_aesthetic_intent(
    index: Mapping[str, Any],
    *,
    aesthetics: Iterable[str] = (),
    desired_expression: str | None = None,
    temporary_direction: str | None = None,
    fit: str | None = None,
    occasion: str | None = None,
    dress_code: str | None = None,
    mood: str | None = None,
    trend_direction: str | None = None,
    free_text: str | None = None,
) -> dict[str, Any]:
    """Bounded structured intent resolution using K12.1 access functions.

    Preserves semantic distinctions (e.g. minimalist != slim/office, polished != formal,
    relaxed != casual, sporty != athleisure, Indian fashion != one aesthetic,
    old-money-inspired != exact quiet-luxury alias). Uninterpreted free text remains
    explicitly marked uninterpreted.
    """
    resolved_aesthetics: list[dict[str, Any]] = []
    for raw in aesthetics:
        res = aesthetic_access.resolve_style_concept(index, raw)
        resolved_aesthetics.append(res)

    expr_res = (
        aesthetic_access.resolve_visual_expression(index, desired_expression)
        if desired_expression
        else None
    )
    temp_res = (
        aesthetic_access.resolve_style_concept(index, temporary_direction)
        if temporary_direction
        else None
    )

    return {
        "aesthetic_identities": resolved_aesthetics,
        "desired_expression": expr_res,
        "temporary_direction": temp_res,
        "explicit_fit": _text(fit),
        "explicit_occasion": _text(occasion),
        "explicit_dress_code": _text(dress_code),
        "mood": _text(mood),
        "trend_direction": _text(trend_direction),
        "uninterpreted_free_text": _text(free_text),
        "free_text_interpreted": False,
    }


def _owner_profile(profile: object | None) -> object:
    return profile if profile is not None else {"preferences": {}}


def _learning_controls(profile: object | None) -> LearningControls:
    if profile is None:
        return LearningControls()
    prefs = profile.get("preferences") if isinstance(profile, Mapping) else getattr(profile, "preferences", None)
    if isinstance(prefs, Mapping):
        return LearningControls.from_preferences(prefs)
    return LearningControls()


def _protected(request: k12.AestheticEvaluationRequest, spec: k12.AestheticAlternativeSpec | None = None) -> set[str]:
    protected = set(request.pinned_item_ids) | set(request.preserved_item_ids)
    protected.update(request.user_context.pinned_item_ids)
    protected.update(request.user_context.preserved_item_ids)
    preserve = tuple(request.preserve) + (spec.preserve if spec else ())
    if any("preserve" in str(p).lower() or str(p).lower() == "keep_selected" for p in preserve):
        protected.update(request.selected_item_ids)
        protected.update(request.user_context.selected_item_ids)
    return {item_id for item_id in protected if item_id}


def _validate_alternative_identity(request: k12.AestheticEvaluationRequest, spec: k12.AestheticAlternativeSpec) -> None:
    if spec.kind in {"none", "no_alternative", "conceptual"}:
        return
    if spec.kind == "replace":
        if not spec.replaces_item_id or spec.item is None:
            raise ValueError("replace alternative requires both replaces_item_id and replacement item")
        if spec.replaces_item_id == spec.item.effective_id():
            raise ValueError("unchanged outfit cannot be reported as a successful replacement")
    elif spec.kind == "add":
        if spec.item is None:
            raise ValueError("add alternative requires item")
    elif spec.kind == "remove":
        if not spec.removes_item_id:
            raise ValueError("remove alternative requires removes_item_id")
    elif spec.kind == "outfit_set":
        if not spec.items:
            raise ValueError("outfit_set alternative requires items")
        old_ids = [i.effective_id() for i in request.items]
        new_ids = [i.effective_id() for i in spec.items]
        if old_ids == new_ids:
            raise ValueError("unchanged outfit cannot be reported as a successful replacement")


def evaluate_items(
    items: Iterable[object],
    *,
    profile: object | None = None,
    wardrobe: Iterable[object] = (),
    source_context: str | None = None,
    knowledge_eligibility: k12.AestheticKnowledgeEligibility | None = None,
    evaluation_index: Mapping[str, Any] | None = None,
    purpose: str = "outfit_evaluation",
    target_aesthetics: Iterable[str] = (),
    desired_expression: str | None = None,
    transformation_direction: str | None = None,
    preserve: Iterable[str] = (),
    selected_item_ids: Iterable[str] = (),
    pinned_item_ids: Iterable[str] = (),
    preserved_item_ids: Iterable[str] = (),
    occasion: str | None = None,
    dress_requirements: Iterable[str] = (),
    comfort_requirements: Iterable[str] = (),
    no_purchase: bool = False,
    owned_only: bool = False,
    max_budget: float | None = None,
    budget_currency: str | None = None,
    temporary_context: Mapping[str, Any] | None = None,
    appearance_context: Mapping[str, Any] | None = None,
    alternatives: Iterable[k12.AestheticAlternativeSpec] = (),
    user_context_overrides: Mapping[str, Any] | None = None,
) -> k12.AestheticEvaluation:
    mapped_items = tuple(aesthetic_item(i) for i in items)
    wardrobe_tuple = tuple(wardrobe)
    owner_ctx = k12.AestheticUserContext.from_owner(_owner_profile(profile), wardrobe_tuple)
    if profile is None:
        owner_ctx = replace(owner_ctx, source="guest")
    if user_context_overrides:
        valid_uc_fields = {k: v for k, v in user_context_overrides.items() if hasattr(owner_ctx, k)}
        if valid_uc_fields:
            owner_ctx = replace(owner_ctx, **valid_uc_fields)

    temp_ctx = dict(temporary_context or {})
    if source_context:
        temp_ctx.setdefault("source_context", source_context)

    elig = knowledge_eligibility if knowledge_eligibility is not None else k12.AestheticKnowledgeEligibility()
    req = k12.AestheticEvaluationRequest(
        purpose=purpose,
        items=mapped_items,
        target_aesthetics=tuple(target_aesthetics),
        desired_expression=desired_expression,
        transformation_direction=transformation_direction,
        preserve=tuple(preserve),
        selected_item_ids=tuple(selected_item_ids),
        pinned_item_ids=tuple(pinned_item_ids),
        preserved_item_ids=tuple(preserved_item_ids),
        occasion=occasion,
        dress_requirements=tuple(dress_requirements),
        comfort_requirements=tuple(comfort_requirements),
        no_purchase=no_purchase,
        owned_only=owned_only,
        max_budget=max_budget,
        budget_currency=budget_currency,
        temporary_context=temp_ctx,
        appearance_context=dict(appearance_context or {}),
        user_context=owner_ctx,
        learning_controls=_learning_controls(profile),
        alternatives=tuple(alternatives),
        knowledge_eligibility=elig,
        evaluation_index=evaluation_index,
    )
    for spec in req.alternatives:
        _validate_alternative_identity(req, spec)
    return k12.evaluate_aesthetic(req)


# ---------------------------------------------------------------------------
# Feature Application Adapters (Section 13)
# ---------------------------------------------------------------------------


def evaluate_today(
    recommendation: object,
    *,
    wardrobe: Iterable[object],
    profile: object | None = None,
    knowledge_eligibility: k12.AestheticKnowledgeEligibility | None = None,
    **overrides: Any,
) -> k12.AestheticEvaluation:
    """Home — Today's Look adapter using authoritative selected/pinned wardrobe items."""
    records = {str(_field(r, "id") or _field(r, "item_id")): r for r in wardrobe}
    components = _field(recommendation, "components", ()) or ()
    ids = [str(_field(c, "id") or _field(c, "item_id") or "") for c in components]
    missing = [item_id for item_id in ids if item_id not in records]
    if missing:
        raise ValueError("Today's Look references unresolved authoritative wardrobe items")
    items = [item_from_wardrobe(records[item_id], source="generated_outfit", provenance_extra={"feature": "today"}) for item_id in ids]
    occasion = overrides.pop("occasion", None) or _text(_field(recommendation, "occasion"))
    pinned = overrides.pop("pinned_item_ids", None) or tuple(_field(recommendation, "pinned_item_ids", ()) or ())
    return evaluate_items(
        items,
        profile=profile,
        wardrobe=wardrobe,
        source_context="today",
        occasion=occasion,
        selected_item_ids=tuple(ids),
        pinned_item_ids=tuple(str(p) for p in pinned),
        knowledge_eligibility=knowledge_eligibility,
        **overrides,
    )


def evaluate_discovery(
    items: Iterable[object],
    *,
    profile: object | None = None,
    wardrobe: Iterable[object] = (),
    knowledge_eligibility: k12.AestheticKnowledgeEligibility | None = None,
    **overrides: Any,
) -> k12.AestheticEvaluation:
    """Discovery — Individual garment or item list adapter."""
    mapped = tuple(
        item_from_look(item) if (_field(item, "item_id") and _field(item, "title")) else aesthetic_item(item)
        for item in items
    )
    purpose = overrides.pop("purpose", "garment_evaluation" if len(mapped) == 1 else "outfit_evaluation")
    return evaluate_items(
        mapped,
        profile=profile,
        wardrobe=wardrobe,
        source_context="discovery",
        purpose=purpose,
        knowledge_eligibility=knowledge_eligibility,
        **overrides,
    )


def evaluate_complete_look(
    look: object,
    *,
    profile: object | None = None,
    wardrobe: Iterable[object] = (),
    knowledge_eligibility: k12.AestheticKnowledgeEligibility | None = None,
    **overrides: Any,
) -> k12.AestheticEvaluation:
    """Discovery — Complete Looks adapter preserving real wardrobe/catalog references."""
    slots = _field(look, "slots", {}) or {}
    values = tuple(slots.values()) if isinstance(slots, Mapping) else tuple(slots)
    mapped = [item_from_look(item) for item in values]
    occasion = overrides.pop("occasion", None) or _text(_field(look, "target_occasion") or _field(look, "occasion"))
    aesthetic = _text(_field(look, "target_aesthetic"))
    targets = overrides.pop("target_aesthetics", (aesthetic,) if aesthetic else ())
    return evaluate_items(
        mapped,
        profile=profile,
        wardrobe=wardrobe,
        source_context="complete_looks",
        occasion=occasion,
        target_aesthetics=targets,
        knowledge_eligibility=knowledge_eligibility,
        **overrides,
    )


def evaluate_dream_outfit(
    items: Iterable[object],
    *,
    profile: object | None = None,
    knowledge_eligibility: k12.AestheticKnowledgeEligibility | None = None,
    **overrides: Any,
) -> k12.AestheticEvaluation:
    """Dream Outfit 5-slot adapter: treats illustrative pieces strictly as illustrative."""
    mapped = [
        replace(
            temporary_item(item, source="illustrative"),
            owned=False,
            ownership_state="illustrative",
            available=None,
            price=None,
            currency=None,
            evidence_source="illustrative",
        )
        for item in items
    ]
    return evaluate_items(
        mapped,
        profile=profile,
        source_context="dream_outfit",
        knowledge_eligibility=knowledge_eligibility,
        **overrides,
    )


def evaluate_ai_stylist(
    outfit: object,
    *,
    structured_intent: Mapping[str, Any] | None = None,
    profile: object | None = None,
    wardrobe: Iterable[object] = (),
    knowledge_eligibility: k12.AestheticKnowledgeEligibility | None = None,
    **overrides: Any,
) -> k12.AestheticEvaluation:
    """AI Stylist structured desired-expression evaluation seam (no LLM calls)."""
    components = _field(outfit, "components", ()) or ()
    mapped = [aesthetic_item(c, source="request") for c in components]
    intent = dict(structured_intent or {})
    desired_expr = overrides.pop("desired_expression", None) or _text(intent.get("desired_expression") or intent.get("mood"))
    occasion = overrides.pop("occasion", None) or _text(_field(outfit, "selected_occasion") or _field(outfit, "occasion") or intent.get("occasion"))
    return evaluate_items(
        mapped,
        profile=profile,
        wardrobe=wardrobe,
        source_context="ai_stylist",
        desired_expression=desired_expr,
        occasion=occasion,
        knowledge_eligibility=knowledge_eligibility,
        **overrides,
    )


def evaluate_outfit_builder(
    outfit: object,
    *,
    profile: object | None = None,
    wardrobe: Iterable[object] = (),
    knowledge_eligibility: k12.AestheticKnowledgeEligibility | None = None,
    **overrides: Any,
) -> k12.AestheticEvaluation:
    """Outfit Builder adapter supporting desired aesthetic refinement with selected/pinned protection."""
    components = _field(outfit, "components", ()) or ()
    mapped = [aesthetic_item(c, source="request") for c in components]
    occasion = overrides.pop("occasion", None) or _text(_field(outfit, "selected_occasion") or _field(outfit, "occasion"))
    return evaluate_items(
        mapped,
        profile=profile,
        wardrobe=wardrobe,
        source_context="outfit_builder",
        occasion=occasion,
        knowledge_eligibility=knowledge_eligibility,
        **overrides,
    )


def evaluate_wardrobe_item(
    record: object,
    *,
    profile: object | None = None,
    wardrobe: Iterable[object] = (),
    knowledge_eligibility: k12.AestheticKnowledgeEligibility | None = None,
    **overrides: Any,
) -> k12.AestheticEvaluation:
    """Wardrobe single-garment aesthetic contribution adapter."""
    purpose = overrides.pop("purpose", "garment_evaluation")
    return evaluate_items(
        (item_from_wardrobe(record),),
        profile=profile,
        wardrobe=wardrobe,
        source_context="wardrobe",
        purpose=purpose,
        knowledge_eligibility=knowledge_eligibility,
        **overrides,
    )


def evaluate_saved_look(
    items: Iterable[k12.AestheticItem | object],
    *,
    saved_look_id: str,
    profile: object | None = None,
    wardrobe: Iterable[object] = (),
    knowledge_eligibility: k12.AestheticKnowledgeEligibility | None = None,
    **overrides: Any,
) -> k12.AestheticEvaluation:
    """Saved Looks snapshot adapter: saving does NOT imply ownership or preference."""
    temp_ctx = dict(overrides.pop("temporary_context", {}) or {})
    temp_ctx["saved_look_id"] = saved_look_id
    return evaluate_items(
        items,
        profile=profile,
        wardrobe=wardrobe,
        source_context="saved_look",
        temporary_context=temp_ctx,
        knowledge_eligibility=knowledge_eligibility,
        **overrides,
    )


def evaluate_profile(
    profile: object,
    *,
    items: Iterable[object] = (),
    wardrobe: Iterable[object] = (),
    knowledge_eligibility: k12.AestheticKnowledgeEligibility | None = None,
    **overrides: Any,
) -> k12.AestheticEvaluation:
    """Profile adapter consuming owner style identity, preferences, and goals."""
    purpose = overrides.pop("purpose", "personal_style_alignment")
    return evaluate_items(
        items,
        profile=profile,
        wardrobe=wardrobe,
        source_context="profile",
        purpose=purpose,
        knowledge_eligibility=knowledge_eligibility,
        **overrides,
    )


def evaluate_vto(
    job: object,
    *,
    wardrobe: Iterable[object],
    profile: object | None = None,
    knowledge_eligibility: k12.AestheticKnowledgeEligibility | None = None,
    **overrides: Any,
) -> k12.AestheticEvaluation:
    """VTO bounded aesthetic interpretation adapter (K7 remains on hold)."""
    records = {str(_field(r, "id") or _field(r, "item_id")): r for r in wardrobe}
    ids = [str(item_id) for item_id in (_field(job, "garment_ids", ()) or ())]
    missing = [item_id for item_id in ids if item_id not in records]
    if missing:
        raise ValueError("VTO references unresolved authoritative wardrobe items")
    items = [item_from_wardrobe(records[item_id]) for item_id in ids]
    result = evaluate_items(
        items,
        profile=profile,
        wardrobe=wardrobe,
        source_context="vto",
        knowledge_eligibility=knowledge_eligibility,
        **overrides,
    )
    limitation = (
        "Visual simulation does not establish aesthetic suitability, physical fit, or comfort; K7 remains on hold."
    )
    return replace(result, limitations=tuple(dict.fromkeys(result.limitations + (limitation,))))


# ---------------------------------------------------------------------------
# Projection & Unavailable Payload (Section 17 & 18)
# ---------------------------------------------------------------------------


def unavailable_payload(
    *,
    evaluation_purpose: str = "outfit_evaluation",
    source_context: str | None = None,
    contract_version: str = CONTRACT_VERSION,
) -> dict[str, Any]:
    dim = lambda subject: {  # noqa: E731
        "status": "knowledge_unavailable",
        "findings": [{
            "subject": subject,
            "status": "knowledge_unavailable",
            "statement": "Required aesthetic evaluation knowledge is unavailable or customer-ineligible.",
            "claim_refs": [],
            "evidence_refs": [],
            "conditions": [],
            "limitations": ["No verified K12 conclusion can be emitted."],
        }],
        "conditions": [],
        "limitations": ["No verified K12 conclusion can be emitted."],
        "claim_refs": [],
        "evidence_refs": [],
    }
    return {
        "result_type": RESULT_TYPE,
        "contract_version": contract_version,
        "evaluation_version": k12.EVALUATION_VERSION,
        "evaluation_purpose": evaluation_purpose,
        "source_context": source_context,
        "overall_status": "knowledge_unavailable",
        "summary": "Required aesthetic knowledge claims are unavailable or customer-ineligible; conclusions withheld.",
        "evaluated_item_identities": [],
        "resolved_aesthetic_concepts": [],
        "resolved_desired_expressions": [],
        "subject_findings": {s: dim(s) for s in k12.K12_SUBJECTS},
        "supporting_characteristics": [],
        "potential_aesthetic_tensions": [],
        "multiple_plausible_interpretations": [],
        "personal_alignment_findings": [],
        "desired_expression_findings": [],
        "blending_and_coherence_findings": [],
        "physical_and_practical_limitations": [],
        "explicit_conflicts": [],
        "blocked_reasons": [],
        "missing_essential_information": [],
        "missing_optional_information": [],
        "actual_alternative_evaluations": [],
        "transformation_details": {},
        "clarification_questions": [],
        "claim_references": [],
        "input_evidence_references": [],
        "eligibility_state": {
            "synthetic_internal": False,
            "customer_eligible": False,
            "essential_claims_available": False,
            "k12_knowledge_draft_only": True,
        },
        "user_model_consumption": [],
        "learning_and_persistence_boundaries": {
            "temporary_only": True,
            "persisted": False,
            "automatic_learning": False,
            "style_battles_session_only": True,
            "writes": 0,
        },
        "limitations": ["No customer-eligible K12 conclusion is available for this request."],
    }


def project(
    evaluation: k12.AestheticEvaluation,
    *,
    source_context: str | None = None,
    contract_version: str = CONTRACT_VERSION,
    incomplete_wardrobe_retrieval: bool = False,
    retrieved_wardrobe_count: int | None = None,
    total_wardrobe_count: int | None = None,
) -> dict[str, Any]:
    payload = evaluation.to_dict()
    payload["result_type"] = RESULT_TYPE
    payload["contract_version"] = contract_version
    payload["source_context"] = source_context
    if incomplete_wardrobe_retrieval:
        payload["wardrobe_retrieval_completeness"] = {
            "complete": False,
            "retrieved_count": retrieved_wardrobe_count,
            "total_count": total_wardrobe_count,
            "note": "Only a paginated subset of wardrobe items was retrieved; inventory completeness not claimed.",
        }
    return payload
