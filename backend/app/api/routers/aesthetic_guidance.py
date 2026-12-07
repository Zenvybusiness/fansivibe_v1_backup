from __future__ import annotations

from dataclasses import replace
from typing import Annotated, Any, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Response
from pydantic import BaseModel, ConfigDict, Field, StrictBool, StringConstraints
from sqlalchemy.orm import Session

from app.api.deps import get_current_user_id
from app.api.errors import not_found, validation
from app.api.rate_limit import ephemeral_rate_limit
from app.application import aesthetic_guidance as guidance
from app.application import aesthetic_intelligence as k12
from app.application import color_intelligence as k9
from app.domain.ports.repositories import (
    ProductCandidateRepository,
    SavedLookRepository,
    UserStateRepository,
    WardrobeItemRepository,
)
from app.infrastructure.db.repositories import (
    DiscoveryRepositorySQL,
    SavedLookRepositorySQL,
    UserStateRepositorySQL,
    WardrobeItemRepositorySQL,
)
from app.infrastructure.db.session import get_db

router = APIRouter(prefix="/aesthetic/guidance/v1")

CONTRACT_VERSION = guidance.CONTRACT_VERSION
EVALUATION_VERSION = k12.EVALUATION_VERSION
RESULT_TYPE = guidance.RESULT_TYPE

_Text = Annotated[str, StringConstraints(strict=True, min_length=1, max_length=96)]
_OptionalText = Annotated[str, StringConstraints(strict=True, max_length=96)] | None
_LongText = Annotated[str, StringConstraints(strict=True, max_length=500)] | None
_Names = Annotated[tuple[_Text, ...], Field(max_length=12)]
_Properties = Annotated[dict[str, object], Field(max_length=20)]
_TemporarySource = Literal["request", "temporary", "illustrative", "dream", "unknown"]
_ReferenceKind = Literal["wardrobe", "catalog", "saved_look"]
_Purpose = Literal[
    "general_understanding",
    "garment_evaluation",
    "outfit_evaluation",
    "personal_style_alignment",
    "desired_expression",
    "aesthetic_comparison",
    "aesthetic_blending",
    "transformation",
    "alternative_comparison",
]
_CorrectionFields = {
    "name", "category", "subcategory", "role", "color", "colors",
    "material", "texture", "finish", "pattern", "construction",
    "fit", "silhouette", "detailing", "footwear_subtype", "accessory_subtype",
}


class _Model(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class AestheticItemInput(_Model):
    item_id: _OptionalText = None
    name: Annotated[str, StringConstraints(strict=True, max_length=120)] | None = None
    category: _OptionalText = None
    subcategory: _OptionalText = None
    role: _OptionalText = None
    color: _OptionalText = None
    colors: _Names = ()
    material: _OptionalText = None
    texture: _OptionalText = None
    finish: _OptionalText = None
    pattern: _OptionalText = None
    construction: _OptionalText = None
    fit: _OptionalText = None
    silhouette: _OptionalText = None
    detailing: _OptionalText = None
    footwear_subtype: _OptionalText = None
    accessory_subtype: _OptionalText = None
    catalog_style_tags: _Names = ()
    source: _TemporarySource = "request"
    owned: StrictBool | None = None
    available: StrictBool | None = None
    price: Annotated[float, Field(strict=True, ge=0, allow_inf_nan=False)] | None = None
    currency: Annotated[str, StringConstraints(strict=True, min_length=3, max_length=8)] | None = None
    requires_purchase: StrictBool = False
    properties: _Properties = Field(default_factory=dict)
    information_state: Literal["confirmed", "observed", "estimated", "accepted_estimate", "unknown"] = "unknown"


class AestheticRecordReference(_Model):
    kind: _ReferenceKind
    record_id: UUID


class AestheticAlternativeInput(_Model):
    alternative_id: _OptionalText = None
    kind: Literal["replace", "add", "remove", "outfit_set", "conceptual", "none", "no_alternative"]
    item: AestheticItemInput | None = None
    record_reference: AestheticRecordReference | None = None
    items: Annotated[tuple[AestheticItemInput, ...], Field(max_length=12)] = ()
    replaces_item_id: _OptionalText = None
    removes_item_id: _OptionalText = None
    preserve: _Names = ()
    changes: _Names = ()
    requires_purchase: StrictBool = False
    owned: StrictBool | None = None


class TemporaryPreferencesInput(_Model):
    preferred_aesthetics: _Names | None = None
    disliked_aesthetics: _Names | None = None
    explicit_exclusions: _Names = ()
    desired_expression: _OptionalText = None
    temporary_direction: _OptionalText = None
    preferred_fit: _OptionalText = None
    occasion: _OptionalText = None
    dress_requirements: _Names = ()
    comfort_requirements: _Names = ()
    max_budget: Annotated[float, Field(strict=True, ge=0, allow_inf_nan=False)] | None = None
    budget_currency: Annotated[str, StringConstraints(strict=True, min_length=3, max_length=8)] | None = None
    no_purchase: StrictBool = False
    owned_only: StrictBool = False
    free_text: _LongText = None


class EvaluateAestheticRequest(_Model):
    operation: Literal["evaluate"] = "evaluate"
    purpose: _Purpose = "outfit_evaluation"
    source_context: _OptionalText = None
    items: Annotated[tuple[AestheticItemInput, ...], Field(max_length=16)] = ()
    record_references: Annotated[tuple[AestheticRecordReference, ...], Field(max_length=16)] = ()
    target_aesthetics: _Names = ()
    desired_expression: _OptionalText = None
    transformation_direction: _OptionalText = None
    preserve: _Names = ()
    selected_item_ids: _Names = ()
    pinned_item_ids: _Names = ()
    preserved_item_ids: _Names = ()
    occasion: _OptionalText = None
    dress_requirements: _Names = ()
    comfort_requirements: _Names = ()
    no_purchase: StrictBool = False
    owned_only: StrictBool = False
    max_budget: Annotated[float, Field(strict=True, ge=0, allow_inf_nan=False)] | None = None
    budget_currency: Annotated[str, StringConstraints(strict=True, min_length=3, max_length=8)] | None = None
    temporary_preferences: TemporaryPreferencesInput | None = None
    appearance_context: dict[str, Any] = Field(default_factory=dict)
    alternatives: Annotated[tuple[AestheticAlternativeInput, ...], Field(max_length=8)] = ()


class AnswerAestheticRequest(_Model):
    operation: Literal["answer"]
    evaluation: EvaluateAestheticRequest
    question_id: _Text
    answer: _Text


class CorrectAestheticRequest(_Model):
    operation: Literal["correct"]
    evaluation: EvaluateAestheticRequest
    item_id: _Text
    corrections: dict[str, Any]


class AlternativeAestheticRequest(_Model):
    operation: Literal["alternative"]
    evaluation: EvaluateAestheticRequest
    alternatives: Annotated[tuple[AestheticAlternativeInput, ...], Field(min_length=1, max_length=8)]


AestheticRequest = Annotated[
    EvaluateAestheticRequest | AnswerAestheticRequest | CorrectAestheticRequest | AlternativeAestheticRequest,
    Field(discriminator="operation"),
]


class AestheticGuidanceResponse(BaseModel):
    model_config = ConfigDict(extra="allow")
    result_type: Literal["aesthetic_guidance"] = RESULT_TYPE
    contract_version: str = CONTRACT_VERSION
    evaluation_version: str = EVALUATION_VERSION
    evaluation_purpose: str
    overall_status: str
    summary: str


def get_aesthetic_guidance_gate() -> k12.AestheticKnowledgeEligibility | None:
    return None


def get_aesthetic_guidance_owner_repository(db: Session = Depends(get_db)) -> UserStateRepository:
    return UserStateRepositorySQL(db)


def get_aesthetic_guidance_wardrobe_repository(db: Session = Depends(get_db)) -> WardrobeItemRepository:
    return WardrobeItemRepositorySQL(db)


def get_aesthetic_guidance_saved_look_repository(db: Session = Depends(get_db)) -> SavedLookRepository:
    return SavedLookRepositorySQL(db)


def get_aesthetic_guidance_catalog_repository(db: Session = Depends(get_db)) -> ProductCandidateRepository:
    return DiscoveryRepositorySQL(db)


def _resolve_reference(
    ref: AestheticRecordReference,
    *,
    owner_id: UUID | None,
    wardrobe_records: dict[str, Any],
    saved_looks: SavedLookRepository | None,
    catalog: ProductCandidateRepository | None,
) -> list[k12.AestheticItem]:
    if ref.kind == "wardrobe":
        if owner_id is None:
            raise not_found()
        rec = wardrobe_records.get(str(ref.record_id))
        if rec is None or getattr(rec, "user_id", None) != owner_id:
            raise not_found()
        return [guidance.item_from_wardrobe(rec)]

    if ref.kind == "saved_look":
        if owner_id is None or saved_looks is None:
            raise not_found()
        look = saved_looks.get_by_id(look_id=ref.record_id, user_id=owner_id)
        if look is None or (getattr(look, "user_id", owner_id) != owner_id):
            raise not_found()
        resolved: list[k12.AestheticItem] = []
        snapshot = getattr(look, "snapshot", None) if isinstance(getattr(look, "snapshot", None), dict) else {}
        raw_items = getattr(look, "items", None) or getattr(look, "components", None) or snapshot.get("items") or snapshot.get("components") or ()
        for comp in raw_items:
            comp_id = str(comp.get("item_id") or comp.get("id") or "") if isinstance(comp, dict) else str(getattr(comp, "id", None) or getattr(comp, "item_id", None) or "")
            if comp_id and comp_id in wardrobe_records:
                resolved.append(guidance.item_from_wardrobe(wardrobe_records[comp_id], source="saved_look"))
            else:
                resolved.append(guidance.item_from_look(comp))
        return resolved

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

    raise validation([{"field": "record_references", "message": "Unsupported record reference kind."}])


def _build_request(
    payload: EvaluateAestheticRequest,
    *,
    owner_id: UUID | None,
    owners: UserStateRepository | None,
    wardrobe: WardrobeItemRepository | None,
    saved_looks: SavedLookRepository | None,
    catalog: ProductCandidateRepository | None,
    eligibility: k12.AestheticKnowledgeEligibility,
) -> tuple[k12.AestheticEvaluationRequest, dict[str, Any]]:
    profile = owners.get_profile(user_id=owner_id) if (owner_id is not None and owners is not None) else None

    wardrobe_list: list[Any] = []
    total_wardrobe = 0
    if owner_id is not None and wardrobe is not None:
        wardrobe_list, total_wardrobe = wardrobe.get_for_user(user_id=owner_id, page=1, page_size=100)
    wardrobe_records = {str(getattr(r, "id", None) or getattr(r, "item_id", None)): r for r in wardrobe_list}

    resolved_items: list[k12.AestheticItem] = []
    for ref in payload.record_references:
        resolved_items.extend(
            _resolve_reference(
                ref,
                owner_id=owner_id,
                wardrobe_records=wardrobe_records,
                saved_looks=saved_looks,
                catalog=catalog,
            )
        )
    for item_in in payload.items:
        resolved_items.append(guidance.temporary_item(item_in.model_dump(), source=item_in.source))

    alt_specs: list[k12.AestheticAlternativeSpec] = []
    for idx, alt in enumerate(payload.alternatives):
        alt_item = None
        if alt.record_reference is not None:
            alt_item = _resolve_reference(
                alt.record_reference,
                owner_id=owner_id,
                wardrobe_records=wardrobe_records,
                saved_looks=saved_looks,
                catalog=catalog,
            )[0]
        elif alt.item is not None:
            alt_item = guidance.temporary_item(alt.item.model_dump(), source=alt.item.source)
        alt_items = tuple(guidance.temporary_item(i.model_dump(), source=i.source) for i in alt.items)
        spec = k12.AestheticAlternativeSpec(
            alternative_id=alt.alternative_id or f"alt-{idx + 1}",
            kind=alt.kind,
            item=alt_item,
            items=alt_items,
            replaces_item_id=alt.replaces_item_id,
            removes_item_id=alt.removes_item_id,
            preserve=alt.preserve,
            changes=alt.changes,
            requires_purchase=alt.requires_purchase,
            owned=alt.owned,
        )
        alt_specs.append(spec)

    owner_ctx = k12.AestheticUserContext.from_owner(profile or {"preferences": {}}, tuple(wardrobe_list))
    if owner_id is None:
        owner_ctx = replace(owner_ctx, source="guest")

    tp = payload.temporary_preferences
    temp_ctx: dict[str, Any] = {}
    if payload.source_context:
        temp_ctx["source_context"] = payload.source_context
    if tp is not None:
        if tp.preferred_aesthetics is not None:
            owner_ctx = replace(owner_ctx, preferred_aesthetics=tp.preferred_aesthetics)
        if tp.disliked_aesthetics is not None:
            owner_ctx = replace(owner_ctx, disliked_aesthetics=tp.disliked_aesthetics)
        if tp.explicit_exclusions:
            owner_ctx = replace(owner_ctx, explicit_exclusions=tuple(dict.fromkeys(owner_ctx.explicit_exclusions + tp.explicit_exclusions)))
        if tp.temporary_direction:
            owner_ctx = replace(owner_ctx, temporary_direction=tp.temporary_direction)
            temp_ctx["desired_direction"] = tp.temporary_direction
        if tp.desired_expression:
            owner_ctx = replace(owner_ctx, desired_expression=tp.desired_expression)
        if tp.free_text:
            temp_ctx["uninterpreted_free_text"] = tp.free_text

    eff_desired_expr = payload.desired_expression or (tp.desired_expression if tp else None)
    eff_occasion = payload.occasion or (tp.occasion if tp else None)
    eff_no_purchase = payload.no_purchase or payload.owned_only or (tp.no_purchase if tp else False) or (tp.owned_only if tp else False)
    eff_max_budget = payload.max_budget if payload.max_budget is not None else (tp.max_budget if tp else None)
    eff_currency = payload.budget_currency or (tp.budget_currency if tp else None)

    req = k12.AestheticEvaluationRequest(
        purpose=payload.purpose,
        items=tuple(resolved_items),
        target_aesthetics=payload.target_aesthetics,
        desired_expression=eff_desired_expr,
        transformation_direction=payload.transformation_direction,
        preserve=payload.preserve,
        selected_item_ids=payload.selected_item_ids,
        pinned_item_ids=payload.pinned_item_ids,
        preserved_item_ids=payload.preserved_item_ids,
        occasion=eff_occasion,
        dress_requirements=payload.dress_requirements + (tp.dress_requirements if tp else ()),
        comfort_requirements=payload.comfort_requirements + (tp.comfort_requirements if tp else ()),
        no_purchase=eff_no_purchase,
        owned_only=payload.owned_only or (tp.owned_only if tp else False),
        max_budget=eff_max_budget,
        budget_currency=eff_currency,
        temporary_context=temp_ctx,
        appearance_context=payload.appearance_context,
        user_context=owner_ctx,
        learning_controls=guidance._learning_controls(profile),
        alternatives=tuple(alt_specs),
        knowledge_eligibility=eligibility,
        evaluation_index=k9.default_index(),
    )
    for spec in req.alternatives:
        try:
            guidance._validate_alternative_identity(req, spec)
        except ValueError as exc:
            raise validation([{"field": "alternatives", "message": str(exc)}]) from exc

    meta = {
        "incomplete_wardrobe_retrieval": total_wardrobe > len(wardrobe_list),
        "retrieved_wardrobe_count": len(wardrobe_list),
        "total_wardrobe_count": total_wardrobe,
    }
    return req, meta


def _execute(
    payload: AestheticRequest,
    *,
    owner_id: UUID | None = None,
    owners: UserStateRepository | None = None,
    wardrobe: WardrobeItemRepository | None = None,
    saved_looks: SavedLookRepository | None = None,
    catalog: ProductCandidateRepository | None = None,
    eligibility: k12.AestheticKnowledgeEligibility,
) -> AestheticGuidanceResponse:
    if payload.operation == "evaluate":
        req, meta = _build_request(
            payload, owner_id=owner_id, owners=owners, wardrobe=wardrobe,
            saved_looks=saved_looks, catalog=catalog, eligibility=eligibility,
        )
        evaluation = k12.evaluate_aesthetic(req)
        projected = guidance.project(evaluation, source_context=payload.source_context, **meta)
        return AestheticGuidanceResponse(**projected)

    if payload.operation == "answer":
        req, meta = _build_request(
            payload.evaluation, owner_id=owner_id, owners=owners, wardrobe=wardrobe,
            saved_looks=saved_looks, catalog=catalog, eligibility=eligibility,
        )
        try:
            evaluation = k12.AestheticInteraction.create(req).answer(
                payload.question_id, payload.answer,
            ).evaluation
        except ValueError as exc:
            raise validation([{"field": "answer", "message": str(exc)}]) from exc
        projected = guidance.project(evaluation, source_context=payload.evaluation.source_context, **meta)
        return AestheticGuidanceResponse(**projected)

    if payload.operation == "correct":
        bad_fields = set(payload.corrections.keys()) - _CorrectionFields
        if bad_fields:
            raise validation([{"field": "corrections", "message": f"Unsupported or protected correction fields: {', '.join(sorted(bad_fields))}"}])
        req, meta = _build_request(
            payload.evaluation, owner_id=owner_id, owners=owners, wardrobe=wardrobe,
            saved_looks=saved_looks, catalog=catalog, eligibility=eligibility,
        )
        try:
            evaluation = k12.AestheticInteraction.create(req).correct_item(
                payload.item_id, **payload.corrections,
            ).evaluation
        except ValueError as exc:
            raise validation([{"field": "corrections", "message": str(exc)}]) from exc
        projected = guidance.project(evaluation, source_context=payload.evaluation.source_context, **meta)
        return AestheticGuidanceResponse(**projected)

    if payload.operation == "alternative":
        merged_eval = payload.evaluation.model_copy(update={"alternatives": payload.alternatives})
        req, meta = _build_request(
            merged_eval, owner_id=owner_id, owners=owners, wardrobe=wardrobe,
            saved_looks=saved_looks, catalog=catalog, eligibility=eligibility,
        )
        evaluation = k12.evaluate_aesthetic(req)
        projected = guidance.project(evaluation, source_context=payload.evaluation.source_context, **meta)
        return AestheticGuidanceResponse(**projected)

    raise validation([{"field": "operation", "message": "Unsupported operation."}])


@router.post("/ephemeral", response_model=AestheticGuidanceResponse, responses={503: {"model": AestheticGuidanceResponse}})
def guest_guidance(
    payload: AestheticRequest,
    response: Response,
    _: None = Depends(ephemeral_rate_limit),
    gate: k12.AestheticKnowledgeEligibility | None = Depends(get_aesthetic_guidance_gate),
    catalog: ProductCandidateRepository = Depends(get_aesthetic_guidance_catalog_repository),
) -> AestheticGuidanceResponse:
    response.headers["Cache-Control"] = "no-store"
    if gate is None:
        response.status_code = 503
        eval_payload = payload if isinstance(payload, EvaluateAestheticRequest) else payload.evaluation
        return AestheticGuidanceResponse(**guidance.unavailable_payload(
            evaluation_purpose=eval_payload.purpose,
            source_context=eval_payload.source_context,
        ))
    return _execute(payload, catalog=catalog, eligibility=gate)


@router.post("", response_model=AestheticGuidanceResponse, responses={503: {"model": AestheticGuidanceResponse}})
def owner_guidance(
    payload: AestheticRequest,
    response: Response,
    owner_id: UUID = Depends(get_current_user_id),
    owners: UserStateRepository = Depends(get_aesthetic_guidance_owner_repository),
    wardrobe: WardrobeItemRepository = Depends(get_aesthetic_guidance_wardrobe_repository),
    saved_looks: SavedLookRepository = Depends(get_aesthetic_guidance_saved_look_repository),
    catalog: ProductCandidateRepository = Depends(get_aesthetic_guidance_catalog_repository),
    gate: k12.AestheticKnowledgeEligibility | None = Depends(get_aesthetic_guidance_gate),
) -> AestheticGuidanceResponse:
    response.headers["Cache-Control"] = "no-store"
    if gate is None:
        response.status_code = 503
        eval_payload = payload if isinstance(payload, EvaluateAestheticRequest) else payload.evaluation
        return AestheticGuidanceResponse(**guidance.unavailable_payload(
            evaluation_purpose=eval_payload.purpose,
            source_context=eval_payload.source_context,
        ))
    return _execute(
        payload,
        owner_id=owner_id,
        owners=owners,
        wardrobe=wardrobe,
        saved_looks=saved_looks,
        catalog=catalog,
        eligibility=gate,
    )
