from __future__ import annotations

from dataclasses import replace
from functools import lru_cache
from typing import Annotated, Any, Literal
from uuid import UUID

from fastapi import APIRouter, Body, Depends, Response
from pydantic import BaseModel, ConfigDict, Field, StrictBool, StringConstraints
from sqlalchemy.orm import Session

from app.api.deps import get_current_user_id
from app.api.errors import ApiError, not_found, validation
from app.api.rate_limit import ephemeral_rate_limit
from app.api.routers.garment_guidance import MeasurementInput
from app.application import outfit_guidance as guidance
from app.application import outfit_intelligence as k11
from app.application.garment_guidance import measurement_from_wire
from app.data.ffo import corpus
from app.domain.ports.repositories import (
    CatalogProductRecord,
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

router = APIRouter(prefix="/outfit/guidance/v1")

CONTRACT_VERSION = guidance.CONTRACT_VERSION
EVALUATION_VERSION = k11.EVALUATION_VERSION
RESULT_TYPE = guidance.RESULT_TYPE
AUTHORIZATION = guidance.AUTHORIZATION
HEADER = "Outfit-Guidance"

_Text = Annotated[str, StringConstraints(strict=True, min_length=1, max_length=96)]
_OptionalText = Annotated[str, StringConstraints(strict=True, max_length=96)] | None
_LongText = Annotated[str, StringConstraints(strict=True, max_length=500)] | None
_Names = Annotated[tuple[_Text, ...], Field(max_length=12)]
_Properties = Annotated[dict[str, object], Field(max_length=20)]
_Status = Literal[
    "supported", "supported_with_conditions", "needs_information", "conflict",
    "blocked", "no_alternative", "knowledge_unavailable",
]
_Operation = Literal["evaluate", "answer", "correct", "alternative"]
_TemporarySource = Literal["request", "temporary", "illustrative", "dream", "knowledge_only", "unknown"]
_InformationState = Literal["confirmed", "observed", "estimated", "accepted_estimate", "unknown"]
_ReferenceKind = Literal["warehouse", "wardrobe", "catalog", "saved_look", "saved_outfit", "generated_outfit"]
_AlternativeKind = Literal[
    "addition", "add", "replacement", "replace", "removal", "remove", "no_alternative", "none",
    "footwear_replacement", "accessory_replacement", "more_formal", "more-casual",
]
_CorrectionFields = {
    "name", "category", "subcategory", "construction", "fit", "fit_confidence", "silhouette",
    "material", "textile", "pattern", "color", "size_label", "measurements", "stretch",
    "properties", "role", "information_state",
}
_TEMPORARY_SOURCES = {"request", "temporary", "illustrative", "dream", "knowledge_only", "unknown"}


class _Model(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class OutfitItemInput(_Model):
    item_id: _OptionalText = None
    name: Annotated[str, StringConstraints(strict=True, max_length=120)] | None = None
    category: _OptionalText = None
    subcategory: _OptionalText = None
    construction: _Names = ()
    fit: _OptionalText = None
    fit_confidence: Annotated[float, Field(strict=True, ge=0, le=1, allow_inf_nan=False)] | None = None
    silhouette: _OptionalText = None
    material: _OptionalText = None
    textile: _OptionalText = None
    pattern: _OptionalText = None
    color: _OptionalText = None
    size_label: _OptionalText = None
    measurements: Annotated[tuple[MeasurementInput, ...], Field(max_length=20)] = ()
    stretch: StrictBool | None = None
    properties: _Properties = Field(default_factory=dict)
    owned: StrictBool | None = None
    available: StrictBool | None = None
    price: Annotated[float, Field(strict=True, ge=0, le=1_000_000_000, allow_inf_nan=False)] | None = None
    currency: Annotated[str, StringConstraints(strict=True, max_length=8)] | None = None
    source: _TemporarySource = "request"
    role: _OptionalText = None
    information_state: _InformationState = "unknown"


class OutfitRecordReference(_Model):
    kind: _ReferenceKind = "warehouse"
    id: UUID


class OutfitAlternativeInput(_Model):
    kind: _AlternativeKind = "replacement"
    alternative_id: _Text
    item: OutfitItemInput | None = None
    item_reference: OutfitRecordReference | None = None
    replaces_item_id: _OptionalText = None
    removes_item_id: _OptionalText = None
    preserve: _Names = ()
    tradeoffs: _Names = ()
    changes: _Names = ()


class OutfitCorrectionChanges(_Model):
    name: _OptionalText = None
    category: _OptionalText = None
    subcategory: _OptionalText = None
    construction: _Names | None = None
    fit: _OptionalText = None
    fit_confidence: Annotated[float, Field(strict=True, ge=0, le=1, allow_inf_nan=False)] | None = None
    silhouette: _OptionalText = None
    material: _OptionalText = None
    textile: _OptionalText = None
    pattern: _OptionalText = None
    color: _OptionalText = None
    size_label: _OptionalText = None
    measurements: Annotated[tuple[MeasurementInput, ...], Field(max_length=20)] | None = None
    stretch: StrictBool | None = None
    properties: _Properties | None = None
    role: _OptionalText = None
    information_state: _InformationState | None = None


class OutfitCorrection(_Model):
    item_id: _Text
    changes: OutfitCorrectionChanges


class OutfitAnswer(_Model):
    question_id: _Text
    value: _Text


class FeedbackEventInput(_Model):
    event_type: _Text
    item_ids: _Names = ()
    combination_item_ids: _Names = ()
    occasion: _OptionalText = None
    dimension: _OptionalText = None
    correction: StrictBool = False
    reversal: StrictBool = False
    value: _OptionalText = None
    attribution: _OptionalText = None


class EvaluateOutfit(_Model):
    contract_version: Literal["k11.3.v1"]
    operation: _Operation = "evaluate"
    source_context: _OptionalText = None
    feature_context: _OptionalText = None
    current_items: Annotated[tuple[OutfitItemInput, ...], Field(max_length=24)] = ()
    references: Annotated[tuple[OutfitRecordReference, ...], Field(max_length=24)] = ()
    formula_id: _OptionalText = None
    desired_direction: _OptionalText = None
    desired_outcome: _OptionalText = None
    desired_changes: _Names = ()
    preserve: _Names = ()
    acceptable_tradeoffs: _Names = ()
    priority: _OptionalText = None
    success_criteria: _Names = ()
    pinned_item_ids: _Names = ()
    selected_item_ids: _Names = ()
    preserved_item_ids: _Names = ()
    occasion: _OptionalText = None
    dress_requirements: _Names = ()
    comfort_requirements: _Names = ()
    practical_restrictions: _LongText = None
    appearance_boundaries: _LongText = None
    temporary_requirements: _Names = ()
    hard_requirements: _Names = ()
    no_purchase: StrictBool = False
    owned_only: StrictBool = False
    min_budget: Annotated[float, Field(strict=True, ge=0, le=1_000_000_000, allow_inf_nan=False)] | None = None
    max_budget: Annotated[float, Field(strict=True, ge=0, le=1_000_000_000, allow_inf_nan=False)] | None = None
    budget_currency: Annotated[str, StringConstraints(strict=True, max_length=8)] | None = None
    color_exclusions: _Names = ()
    excluded_materials: _Names = ()
    excluded_garment_categories: _Names = ()
    weather_context: _OptionalText = None
    palette: _OptionalText = None
    feedback_events: Annotated[tuple[FeedbackEventInput, ...], Field(max_length=12)] = ()
    alternatives: Annotated[tuple[OutfitAlternativeInput, ...], Field(max_length=6)] = ()
    alternative: OutfitAlternativeInput | None = None
    answer: OutfitAnswer | None = None
    correction: OutfitCorrection | None = None


OutfitRequest = Annotated[EvaluateOutfit, Body()]


class OutfitFindingResponse(_Model):
    subject: str
    status: str
    statement: str
    claim_refs: tuple[dict, ...] = ()
    evidence_refs: tuple[dict, ...] = ()
    conditions: tuple[str, ...] = ()
    limitations: tuple[str, ...] = ()


class OutfitDimensionResponse(_Model):
    status: str
    findings: tuple[OutfitFindingResponse, ...] = ()
    conditions: tuple[str, ...] = ()
    limitations: tuple[str, ...] = ()
    claim_refs: tuple[dict, ...] = ()
    evidence_refs: tuple[dict, ...] = ()


class OutfitQuestionResponse(_Model):
    question_id: str
    prompt: str
    reason: str
    affects: tuple[str, ...] = ()
    kind: str
    options: tuple[str, ...] = ()


class OutfitAlternativeResponse(_Model):
    alternative_id: str
    kind: str
    status: str
    changes: tuple[str, ...] = ()
    preserves: tuple[str, ...] = ()
    tradeoffs: tuple[str, ...] = ()
    unresolved_requirements: tuple[str, ...] = ()
    conflicts: tuple[str, ...] = ()
    claim_refs: tuple[dict, ...] = ()
    evidence_refs: tuple[dict, ...] = ()
    evaluation: dict | None = None


class OutfitGuidanceResponse(_Model):
    contract_version: Literal["k11.3.v1"] = CONTRACT_VERSION
    evaluation_version: Literal["k11.2.v1"] = EVALUATION_VERSION
    result_type: Literal["outfit_guidance"] = RESULT_TYPE
    customer_eligible: Literal[False] = False
    authorization: Literal["synthetic_internal"] = AUTHORIZATION
    overall_status: _Status
    summary: str
    source_context: str | None = None
    feature_context: str | None = None
    resolved_outfit_items: tuple[dict, ...] = ()
    source_and_ownership: tuple[dict, ...] = ()
    composition_roles: tuple[dict, ...] = ()
    applicable_formula: dict | None = None
    dimensions: dict[str, OutfitDimensionResponse]
    physical_feasibility_findings: tuple[OutfitFindingResponse, ...] = ()
    visual_coordination_findings: tuple[OutfitFindingResponse, ...] = ()
    practical_suitability_findings: tuple[OutfitFindingResponse, ...] = ()
    personalization_findings: tuple[OutfitFindingResponse, ...] = ()
    context_findings: tuple[OutfitFindingResponse, ...] = ()
    missing_required_roles: tuple[str, ...] = ()
    optional_additions: tuple[str, ...] = ()
    conflicts: tuple[str, ...] = ()
    blocked: tuple[str, ...] = ()
    alternatives: tuple[OutfitAlternativeResponse, ...] = ()
    clarification_questions: tuple[OutfitQuestionResponse, ...] = ()
    limitations: tuple[str, ...] = ()
    claim_references: tuple[dict, ...] = ()
    evidence_references: tuple[dict, ...] = ()
    knowledge_eligibility: dict
    information_consumption: tuple[dict, ...] = ()
    learning_boundary: dict
    candidate_retrieval_completeness: dict
    transformation: dict = Field(default_factory=dict)
    alternative_transformations: tuple[dict, ...] = ()


def get_outfit_guidance_gate() -> k11.KnowledgeEligibility | None:
    return None


def get_outfit_guidance_owner_repository(db: Session = Depends(get_db)) -> UserStateRepository:
    return UserStateRepositorySQL(db)


def get_outfit_guidance_wardrobe_repository(db: Session = Depends(get_db)) -> WardrobeItemRepository:
    return WardrobeItemRepositorySQL(db)


def get_outfit_guidance_saved_look_repository(db: Session = Depends(get_db)) -> SavedLookRepository:
    return SavedLookRepositorySQL(db)


def get_outfit_guidance_catalog_repository(db: Session = Depends(get_db)) -> ProductCandidateRepository:
    return DiscoveryRepositorySQL(db)


def _unavailable(status: str = "knowledge_unavailable") -> OutfitGuidanceResponse:
    subjects = k11.K11_SUBJECTS
    dimensions = {
        subject: OutfitDimensionResponse(
            status=status,
            findings=(OutfitFindingResponse(subject=subject, status=status, statement="Required evaluation knowledge is unavailable.", limitations=("No verified K11 conclusion can be emitted.",)),),
            limitations=("No verified K11 conclusion can be emitted.",),
        )
        for subject in subjects
    }
    return OutfitGuidanceResponse(
        overall_status=status if status in k11.OVERALL_STATUSES else "knowledge_unavailable",
        summary="Current outfit knowledge is unavailable for this request.",
        dimensions=dimensions,
        limitations=("No customer-eligible K11 conclusion is available for this request.",),
        knowledge_eligibility={"synthetic_internal": False, "customer_eligible": False, "published": False, "required_claims_available": False, "no_customer_authorization_inferred": True},
        learning_boundary={"temporary_only": True, "persisted": False, "automatic_learning": False, "durable_updates": 0, "writes": 0, "no_permanent_preference_inference": True},
        candidate_retrieval_completeness={"complete": False, "bounded": True, "source": "request", "reason": "Knowledge unavailable."},
    )


def _fail(field: str, error: str) -> ApiError:
    return validation([{"field": field, "error": error}])


@lru_cache(maxsize=1)
def _evaluation_index() -> dict:
    return corpus.build_index(corpus.load_documents())


def _uuid(value: object, field: str) -> UUID:
    if isinstance(value, UUID):
        return value
    try:
        return UUID(str(value))
    except (ValueError, TypeError, AttributeError):
        raise _fail(field, "must be a UUID") from None


def _temporary(value: OutfitItemInput) -> k11.CompleteOutfitItem:
    source = value.source if value.source in _TEMPORARY_SOURCES else "request"
    return k11.CompleteOutfitItem(
        item_id=value.item_id,
        name=value.name,
        category=value.category,
        subcategory=value.subcategory,
        construction=value.construction,
        fit=value.fit,
        fit_confidence=value.fit_confidence,
        silhouette=value.silhouette,
        material=value.material,
        textile=value.textile,
        pattern=value.pattern,
        color=value.color,
        size_label=value.size_label,
        measurements=tuple(measurement_from_wire(item.model_dump(mode="json")) for item in value.measurements),
        stretch=value.stretch,
        properties=dict(value.properties),
        owned=value.owned is True,
        available=value.available,
        price=value.price,
        currency=value.currency,
        source=source,
        role=value.role,
        information_state=value.information_state,
    )


def _load_owner_wardrobe(owner_id: UUID, repo: WardrobeItemRepository) -> tuple[list, bool, int, int]:
    page = 1
    page_size = 100
    max_pages = 100
    records: list = []
    total = 0
    while page <= max_pages:
        batch, reported_total = repo.get_for_user(user_id=owner_id, page=page, page_size=page_size)
        total = int(reported_total or 0)
        records.extend(batch)
        if len(records) >= total or not batch:
            break
        page += 1
    pages_read = page
    complete = len(records) >= total
    return records, complete, total, pages_read


def _records_by_id(records: list) -> dict[str, object]:
    output = {}
    for record in records:
        item_id = getattr(record, "id", None) or getattr(record, "item_id", None)
        if item_id is not None:
            output[str(item_id)] = record
    return output


def _reference_kind(kind: str) -> str:
    if kind == "warehouse":
        return "wardrobe"
    if kind == "saved_outfit":
        return "saved_look"
    return kind


def _saved_item_ids(record: object) -> list[UUID]:
    snapshot = getattr(record, "snapshot", {}) or {}
    if not isinstance(snapshot, dict):
        raise _fail("references", "saved look snapshot is invalid")
    raw_ids: list[object] = []
    selected = snapshot.get("selectedItemIds")
    if isinstance(selected, list):
        raw_ids.extend(selected)
    components = snapshot.get("components")
    if isinstance(components, list) and not raw_ids:
        raw_ids.extend(comp.get("id") for comp in components if isinstance(comp, dict) and comp.get("id"))
    if not raw_ids:
        raise _fail("references", "saved look contains no supported wardrobe items")
    ids = [_uuid(raw_id, "references.id") for raw_id in raw_ids]
    return list(dict.fromkeys(ids))


def _resolve_reference(
    reference: OutfitRecordReference,
    *,
    owner_id: UUID | None,
    wardrobe: WardrobeItemRepository | None,
    catalog: ProductCandidateRepository | None,
    saved_looks: SavedLookRepository | None,
    owner_records: list | None = None,
    field: str = "references",
) -> list[k11.CompleteOutfitItem]:
    kind = _reference_kind(reference.kind)
    record_id = reference.id
    if kind in {"wardrobe", "generated_outfit", "saved_look", "saved_outfit"} and owner_id is None:
        raise not_found()
    if kind == "saved_look":
        if saved_looks is None or wardrobe is None or owner_id is None:
            raise not_found()
        saved = saved_looks.get_for_user(user_id=owner_id, saved_look_id=record_id)
        if saved is None or getattr(saved, "source_context", None) not in {"outfit", "daily"}:
            raise not_found()
        ids = _saved_item_ids(saved)
        found_records = wardrobe.get_by_ids(user_id=owner_id, item_ids=ids)
        found = _records_by_id(found_records)
        if set(found) != {str(item_id) for item_id in ids}:
            raise not_found()
        for item in found_records:
            if getattr(item, "user_id", owner_id) != owner_id:
                raise not_found()
        ordered = [found[str(item_id)] for item_id in ids]
        source = "saved_outfit"
        return [replace(guidance.item_from_wardrobe(item, source=source, provenance_extra={"saved_look_id": str(record_id)}) , source=source) for item in ordered]
    if kind in {"wardrobe", "generated_outfit"}:
        if wardrobe is None or owner_id is None:
            raise not_found()
        record = None
        if owner_records:
            record = _records_by_id(owner_records).get(str(record_id))
        if record is None:
            record = wardrobe.get_by_id(user_id=owner_id, item_id=record_id)
        if record is None or getattr(record, "user_id", owner_id) != owner_id:
            raise not_found()
        source = "generated_outfit" if kind == "generated_outfit" else "wardrobe"
        return [guidance.item_from_wardrobe(record, source=source)]
    if kind == "catalog":
        if catalog is None:
            raise not_found()
        product: CatalogProductRecord | None = catalog.get_by_id(record_id)
        if product is None:
            raise not_found()
        return [guidance.item_from_catalog(product)]
    raise _fail(f"{field}.kind", "unsupported authoritative record source")


def _references(
    payload: EvaluateOutfit,
    *,
    owner_id: UUID | None,
    wardrobe: WardrobeItemRepository | None,
    catalog: ProductCandidateRepository | None,
    saved_looks: SavedLookRepository | None,
    owner_records: list | None = None,
) -> list[k11.CompleteOutfitItem]:
    output = []
    for index, reference in enumerate(payload.references):
        output.extend(_resolve_reference(reference, owner_id=owner_id, wardrobe=wardrobe, catalog=catalog, saved_looks=saved_looks, owner_records=owner_records, field=f"references[{index}]"))
    return output


def _build_request(
    payload: EvaluateOutfit,
    *,
    current_items: list[k11.CompleteOutfitItem],
    owner_id: UUID | None,
    profile: object | None,
    owner_wardrobe: list,
    eligibility: k11.KnowledgeEligibility,
    alternatives: tuple[k11.OutfitAlternativeSpec, ...] = (),
) -> k11.CompleteOutfitRequest:
    temporary_context = {"source_context": payload.source_context, "feature_context": payload.feature_context}
    values = dict(
        current_items=tuple(current_items),
        formula_id=payload.formula_id,
        desired_direction=payload.desired_direction,
        desired_outcome=payload.desired_outcome,
        desired_changes=payload.desired_changes,
        preserve=payload.preserve,
        acceptable_tradeoffs=payload.acceptable_tradeoffs,
        priority=payload.priority,
        success_criteria=payload.success_criteria,
        pinned_item_ids=payload.pinned_item_ids,
        selected_item_ids=payload.selected_item_ids,
        preserved_item_ids=payload.preserved_item_ids,
        occasion=payload.occasion,
        dress_requirements=payload.dress_requirements,
        comfort_requirements=payload.comfort_requirements,
        practical_restrictions=payload.practical_restrictions,
        appearance_boundaries=payload.appearance_boundaries,
        temporary_context=temporary_context,
        temporary_requirements=payload.temporary_requirements,
        hard_requirements=payload.hard_requirements,
        no_purchase=payload.no_purchase,
        owned_only=payload.owned_only,
        min_budget=payload.min_budget,
        max_budget=payload.max_budget,
        budget_currency=payload.budget_currency,
        weather_context=payload.weather_context,
        palette=payload.palette,
        feedback_events=tuple(k11.FeedbackEvent(**event.model_dump(), temporary=True, explicit_persistent=False) for event in payload.feedback_events),
        alternatives=alternatives,
        knowledge_eligibility=eligibility,
        evaluation_index=_evaluation_index(),
    )
    if profile is None:
        request = k11.CompleteOutfitRequest(**values)
    else:
        request = k11.CompleteOutfitRequest.from_owner(profile, tuple(owner_wardrobe), **values)
    color_context = replace(
        request.color_context,
        color_exclusions=tuple(request.color_context.color_exclusions or ()) + payload.color_exclusions,
    )
    user_context = replace(
        request.user_context,
        excluded_materials=tuple(request.user_context.excluded_materials or ()) + payload.excluded_materials,
        excluded_categories=tuple(request.user_context.excluded_categories or ()) + payload.excluded_garment_categories,
    )
    return replace(request, color_context=color_context, user_context=user_context)


def _alternative(
    value: OutfitAlternativeInput,
    *,
    owner_id: UUID | None,
    wardrobe: WardrobeItemRepository | None,
    catalog: ProductCandidateRepository | None,
    saved_looks: SavedLookRepository | None,
    owner_records: list | None = None,
) -> k11.OutfitAlternativeSpec:
    item = None
    if value.item_reference is not None and value.item is not None:
        raise _fail("alternative", "provide only one of item or item_reference")
    if value.item_reference is not None:
        if value.item_reference.kind == "saved_look" or value.item_reference.kind == "saved_outfit" or value.item_reference.kind == "generated_outfit":
            raise _fail("alternative.item_reference.kind", "alternative replacement/addition requires a wardrobe or catalog garment")
        resolved = _resolve_reference(value.item_reference, owner_id=owner_id, wardrobe=wardrobe, catalog=catalog, saved_looks=saved_looks, owner_records=owner_records, field="alternative.item_reference")
        if len(resolved) != 1:
            raise _fail("alternative.item_reference", "must identify one garment")
        item = resolved[0]
    elif value.item is not None:
        item = _temporary(value.item)
    kind = "replacement" if value.kind == "replace" else "addition" if value.kind == "add" else "removal" if value.kind == "remove" else value.kind
    proposed_purchase = item is not None and not item.owned
    return k11.OutfitAlternativeSpec(
        kind=kind,
        alternative_id=value.alternative_id,
        item=item,
        replaces_item_id=value.replaces_item_id,
        removes_item_id=value.removes_item_id,
        preserve=value.preserve,
        tradeoffs=value.tradeoffs,
        changes=value.changes,
        requires_purchase=proposed_purchase,
        available=None if item is None else item.available,
        owned=None if item is None else item.owned,
        unowned=proposed_purchase,
    )


def _correction_changes(value: OutfitCorrectionChanges) -> dict[str, Any]:
    changes = value.model_dump(exclude_unset=True, mode="json")
    unknown = set(changes) - _CorrectionFields
    if unknown:
        raise _fail("correction.changes", "unsupported correction fields")
    if "measurements" in changes:
        changes["measurements"] = tuple(measurement_from_wire(item) for item in changes["measurements"])
    return changes


def _correct_item_source(request: k11.CompleteOutfitRequest, item_id: str) -> k11.CompleteOutfitItem:
    for item in request.current_items:
        if item.item_id == item_id or item.name == item_id:
            return item
    raise _fail("correction.item_id", "unknown item")


def _evaluate(
    payload: EvaluateOutfit,
    *,
    owner_id: UUID | None = None,
    owners: UserStateRepository | None = None,
    wardrobe: WardrobeItemRepository | None = None,
    saved_looks: SavedLookRepository | None = None,
    catalog: ProductCandidateRepository | None = None,
    eligibility: k11.KnowledgeEligibility,
) -> tuple[OutfitGuidanceResponse, dict[str, Any]]:
    profile = None
    owner_records: list = []
    retrieval: dict[str, Any] = {"complete": True, "bounded": True, "source": "caller_supplied", "records_read": len(payload.current_items), "total_records": len(payload.current_items)}
    if owner_id is not None:
        if owners is None or wardrobe is None:
            raise not_found()
        profile_record = owners.get_profile(user_id=owner_id)
        if profile_record is None or profile_record.user_id != owner_id:
            raise not_found()
        profile = profile_record
        owner_records, complete, total, pages_read = _load_owner_wardrobe(owner_id, wardrobe)
        retrieval = {
            "complete": complete,
            "bounded": True,
            "page_size": 100,
            "max_pages": 100,
            "pages_read": pages_read,
            "records_read": len(owner_records),
            "total_records": total,
            "source": "owner_wardrobe",
            "limitation": None if complete else "Wardrobe retrieval was incomplete; no definitive no-alternative conclusion is made.",
        }
    else:
        profile = None
        wardrobe = None
        saved_looks = None

    supplied_items = [_temporary(item) for item in payload.current_items]
    referenced_items = _references(payload, owner_id=owner_id, wardrobe=wardrobe, catalog=catalog, saved_looks=saved_looks, owner_records=owner_records)
    current_items = [*supplied_items, *referenced_items]
    known_ids = [item.item_id for item in current_items if item.item_id]
    if len(known_ids) != len(set(known_ids)):
        raise _fail("current_items", "duplicate item identity")
    if retrieval.get("source") == "caller_supplied":
        retrieval["records_read"] = len(current_items)
        retrieval["total_records"] = len(current_items)
    if payload.references:
        retrieval["explicit_references"] = len(payload.references)
        retrieval["source"] = "mixed" if supplied_items else retrieval.get("source", "caller_supplied") if owner_id is None else "owner_and_explicit_references"

    alternatives = tuple(
        _alternative(item, owner_id=owner_id, wardrobe=wardrobe, catalog=catalog, saved_looks=saved_looks, owner_records=owner_records)
        for item in payload.alternatives
    )
    request = _build_request(payload, current_items=current_items, owner_id=owner_id, profile=profile, owner_wardrobe=owner_records, eligibility=eligibility, alternatives=alternatives)
    source_context = payload.source_context
    feature_context = payload.feature_context

    if payload.operation == "answer":
        if payload.answer is None:
            raise _fail("answer", "required for answer operation")
        try:
            interaction = k11.OutfitInteraction.create(replace(request, alternatives=())).answer(payload.answer.question_id, payload.answer.value)
        except ValueError as exc:
            raise _fail("answer", str(exc)) from None
        evaluation = interaction.evaluation
    elif payload.operation == "correct":
        if payload.correction is None:
            raise _fail("correction", "required for correct operation")
        item_id = payload.correction.item_id
        target = _correct_item_source(request, item_id)
        if target.source not in _TEMPORARY_SOURCES:
            raise _fail("correction.item_id", "only temporary items can be corrected; authoritative records are immutable here")
        changes = _correction_changes(payload.correction.changes)
        try:
            interaction = k11.correct_item(replace(request, alternatives=()), target.item_id or target.name or item_id, **changes)
        except ValueError as exc:
            raise _fail("correction", str(exc)) from None
        evaluation = interaction.evaluation
    elif payload.operation == "alternative":
        if payload.alternative is None:
            raise _fail("alternative", "required for alternative operation")
        spec = _alternative(payload.alternative, owner_id=owner_id, wardrobe=wardrobe, catalog=catalog, saved_looks=saved_looks, owner_records=owner_records)
        try:
            result, transformation = guidance.evaluate_alternative_with_report(replace(request, alternatives=()), spec)
        except ValueError as exc:
            raise _fail("alternative", str(exc)) from None
        projected = guidance.project_alternative(result, transformation, original_items=request.current_items, source_context=source_context, candidate_retrieval_completeness=retrieval)
        projected["feature_context"] = feature_context
        projected["contract_version"] = CONTRACT_VERSION
        projected["evaluation_version"] = EVALUATION_VERSION
        projected["result_type"] = RESULT_TYPE
        projected["customer_eligible"] = False
        projected["authorization"] = AUTHORIZATION
        return OutfitGuidanceResponse(**projected), retrieval
    else:
        try:
            evaluation = k11.evaluate_complete_outfit(request)
        except ValueError as exc:
            raise _fail("request", str(exc)) from None

    alternative_transformations = []
    if request.alternatives:
        for index, spec in enumerate(request.alternatives):
            result = evaluation.alternatives[index] if index < len(evaluation.alternatives) else k11.no_alternative(spec.alternative_id)
            alternative_transformations.append(guidance.transformation_report(request.current_items, result, spec, protected_item_ids=set(request.pinned_item_ids) | set(request.preserved_item_ids) | set(request.selected_item_ids)))
    projected = guidance.project(
        evaluation,
        original_items=request.current_items,
        source_context=source_context,
        feature_context=feature_context,
        candidate_retrieval_completeness=retrieval,
        alternative_transformations=alternative_transformations,
    )
    return OutfitGuidanceResponse(**projected), retrieval


def _respond(payload: EvaluateOutfit, response: Response, **context: Any) -> OutfitGuidanceResponse:
    response.headers["Cache-Control"] = "no-store"
    result, _ = _evaluate(payload, **context)
    return result


@router.post("/ephemeral", response_model=OutfitGuidanceResponse, responses={503: {"model": OutfitGuidanceResponse}})
def guest_guidance(
    payload: OutfitRequest,
    response: Response,
    _: None = Depends(ephemeral_rate_limit),
    gate: k11.KnowledgeEligibility | None = Depends(get_outfit_guidance_gate),
    catalog: ProductCandidateRepository = Depends(get_outfit_guidance_catalog_repository),
) -> OutfitGuidanceResponse:
    response.headers["Cache-Control"] = "no-store"
    if gate is None:
        response.status_code = 503
        return _unavailable()
    result, _ = _evaluate(payload, catalog=catalog, eligibility=gate)
    return result


@router.post("", response_model=OutfitGuidanceResponse, responses={503: {"model": OutfitGuidanceResponse}})
def owner_guidance(
    payload: OutfitRequest,
    response: Response,
    owner_id: UUID = Depends(get_current_user_id),
    owners: UserStateRepository = Depends(get_outfit_guidance_owner_repository),
    wardrobe: WardrobeItemRepository = Depends(get_outfit_guidance_wardrobe_repository),
    saved_looks: SavedLookRepository = Depends(get_outfit_guidance_saved_look_repository),
    catalog: ProductCandidateRepository = Depends(get_outfit_guidance_catalog_repository),
    gate: k11.KnowledgeEligibility | None = Depends(get_outfit_guidance_gate),
) -> OutfitGuidanceResponse:
    response.headers["Cache-Control"] = "no-store"
    if gate is None:
        response.status_code = 503
        return _unavailable()
    result, _ = _evaluate(
        payload,
        owner_id=owner_id,
        owners=owners,
        wardrobe=wardrobe,
        saved_looks=saved_looks,
        catalog=catalog,
        eligibility=gate,
    )
    return result
