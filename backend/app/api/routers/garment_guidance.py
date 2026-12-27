"""K10.3 typed garment-guidance API. The default dependency has no release authority."""

from dataclasses import replace
from datetime import datetime
from hashlib import sha256
import hmac
import json
import time
from typing import Annotated, Literal
from uuid import UUID

import jwt
from fastapi import APIRouter, Body, Depends, Response
from pydantic import BaseModel, ConfigDict, Field, StrictBool, StringConstraints
from sqlalchemy.orm import Session

from app.api.deps import get_current_user_id
from app.api.errors import ApiError, conflict, not_found, validation
from app.api.rate_limit import ephemeral_rate_limit
from app.application import garment_guidance as guidance
from app.application import garment_intelligence as gi
from app.config.settings import get_settings
from app.domain.ports.repositories import UserStateRepository, WardrobeItemRepository
from app.infrastructure.db.repositories import (
    UserStateRepositorySQL,
    WardrobeItemRepositorySQL,
)
from app.infrastructure.db.session import get_db

router = APIRouter(prefix="/garment/guidance/v1")

_AUDIENCE = "garment-guidance-continuation-v1"
_CONTINUATION_SECONDS = 600
_MAX_ANSWERS = 3
_HEADER = "Garment-Continuation"
Status = Literal[
    "supported",
    "supported_with_conditions",
    "needs_information",
    "conflict",
    "blocked",
    "no_alternative",
    "knowledge_unavailable",
    "evidence_insufficient",
    "processing_failure",
]
Purpose = Literal[
    "general",
    "comparison",
    "fit_direction",
    "physical_fit",
    "visual",
    "practical",
    "alternatives",
    "personalized",
]

_Text = Annotated[str, StringConstraints(strict=True, min_length=1, max_length=96)]
_OptionalText = Annotated[str, StringConstraints(strict=True, max_length=96)] | None
_Names = Annotated[tuple[_Text, ...], Field(max_length=12)]
_Properties = Annotated[dict[str, object], Field(max_length=20)]


class _Model(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class MeasurementInput(_Model):
    point: _Text
    value: Annotated[
        float, Field(strict=True, gt=0, le=1_000_000_000, allow_inf_nan=False)
    ]
    unit: Annotated[str, StringConstraints(strict=True, min_length=1, max_length=8)] = "cm"
    definition: Literal["circumference", "flat_width", "length"] = "circumference"
    kind: Literal["body", "garment", "brand_body_chart", "brand_garment_chart"] = "garment"
    source: Annotated[str, StringConstraints(strict=True, max_length=64)] = "unknown"
    confirmed: StrictBool = False
    uncertainty: Annotated[
        float, Field(strict=True, ge=0, le=1, allow_inf_nan=False)
    ] | None = None
    verification_status: Literal["unknown", "customer_reported"] = "unknown"
    measured_at: datetime | None = None
    variant_id: Annotated[str, StringConstraints(strict=True, min_length=1, max_length=100)] | None = None


class GarmentItemInput(_Model):
    item_id: _OptionalText = None
    name: Annotated[str, StringConstraints(strict=True, max_length=120)] | None = None
    category: _OptionalText = None
    subcategory: _OptionalText = None
    construction: _Names = ()
    fit: _OptionalText = None
    fit_confidence: Annotated[
        float, Field(strict=True, ge=0, le=1, allow_inf_nan=False)
    ] | None = None
    silhouette: _OptionalText = None
    material: _OptionalText = None
    textile: _OptionalText = None
    pattern: _OptionalText = None
    color: _OptionalText = None
    size_label: _OptionalText = None
    measurements: Annotated[tuple[MeasurementInput, ...], Field(max_length=20)] = ()
    stretch: StrictBool | None = None
    properties: _Properties = Field(default_factory=dict)
    owned: StrictBool = False
    available: StrictBool | None = None
    price: Annotated[
        float, Field(strict=True, ge=0, le=1_000_000_000, allow_inf_nan=False)
    ] | None = None
    currency: Annotated[str, StringConstraints(strict=True, max_length=8)] | None = None
    source: Annotated[str, StringConstraints(strict=True, max_length=64)] = "request"


class EvaluateGarment(_Model):
    contract_version: Literal["k10.3.v1"]
    operation: Literal["evaluate"]
    purpose: Purpose = "general"
    items: Annotated[tuple[GarmentItemInput, ...], Field(max_length=12)] = ()
    desired_fit: _OptionalText = None
    desired_silhouette: _OptionalText = None
    desired_effect: _OptionalText = None
    desired_changes: _Names = ()
    preserve: _Names = ()
    acceptable_tradeoffs: _Names = ()
    occasion: _OptionalText = None
    temporary_preferred_fit: _OptionalText = None
    temporary_comfort_requirements: _Names = ()
    temporary_dress_requirements: _Names = ()
    movement_required: StrictBool = False
    sitting_walking: StrictBool = False
    virtual_tryon: StrictBool = False
    physical_fit_requested: StrictBool = False
    visual_requested: StrictBool = True
    practical_requested: StrictBool = True
    wants_alternatives: StrictBool = False
    owned_only: StrictBool = False
    no_purchase: StrictBool = False
    candidate_items: Annotated[
        tuple[GarmentItemInput, ...], Field(max_length=12)
    ] = ()
    feedback: _OptionalText = None


class GarmentAnswer(_Model):
    key: Annotated[str, StringConstraints(strict=True, min_length=1, max_length=96)]
    value: Annotated[str, StringConstraints(strict=True, min_length=1, max_length=96)]


class AnswerGarment(_Model):
    contract_version: Literal["k10.3.v1"]
    operation: Literal["answer"]
    continuation: Annotated[
        str, StringConstraints(strict=True, min_length=1, max_length=16384)
    ]
    # The initial evaluation and prior answers travel in the request body,
    # never inside the signed-not-encrypted continuation token. Owner context
    # is re-resolved server-side.
    initial: EvaluateGarment
    answers: tuple[GarmentAnswer, ...] = Field(default=(), max_length=_MAX_ANSWERS)
    answer: GarmentAnswer


GarmentRequest = Annotated[
    EvaluateGarment | AnswerGarment, Body(discriminator="operation")
]


class _Continuation(_Model):
    # Only a digest of the validated evaluation and the bounded answer count.
    # No garment, measurement, free text, profile or feedback payload is
    # embedded in the readable signed token.
    evaluation_digest: Annotated[
        str, StringConstraints(strict=True, min_length=64, max_length=64)
    ]
    answer_count: Annotated[int, Field(strict=True, ge=0, le=_MAX_ANSWERS)] = 0


class GarmentGuidanceResponse(_Model):
    contract_version: Literal["k10.3.v1"] = "k10.3.v1"
    result_type: Literal["garment_guidance"] = "garment_guidance"
    customer_eligible: Literal[False] = False
    authorization: Literal["synthetic_internal"] = "synthetic_internal"
    status: Status
    summary: str
    dimensions: dict[str, dict] = Field(default_factory=dict)
    resolved_items: tuple[dict, ...] = ()
    physical_fit: dict = Field(default_factory=dict)
    visual: dict = Field(default_factory=dict)
    practical: dict = Field(default_factory=dict)
    preferences: dict = Field(default_factory=dict)
    context: dict = Field(default_factory=dict)
    color: dict = Field(default_factory=dict)
    alternatives: tuple[dict, ...] = ()
    questions: tuple[dict, ...] = ()
    limitations: tuple[str, ...] = ()
    information: dict = Field(default_factory=dict)
    eligibility: dict = Field(default_factory=dict)
    evidence: tuple[dict, ...] = ()
    learning: dict = Field(default_factory=dict)
    coverage: dict[str, str] = Field(default_factory=dict)


def get_garment_guidance_gate() -> gi.GarmentKnowledgeGate | None:
    """Only an isolated test dependency override supplies synthetic knowledge."""
    return None


def get_garment_guidance_owner_repository(
    db: Session = Depends(get_db),
) -> UserStateRepository:
    return UserStateRepositorySQL(db)


def get_garment_guidance_wardrobe_repository(
    db: Session = Depends(get_db),
) -> WardrobeItemRepository:
    return WardrobeItemRepositorySQL(db)


def _continuation_key(owner_id: UUID | None) -> bytes:
    principal = f"owner:{owner_id}" if owner_id is not None else "guest"
    return hmac.new(
        get_settings().auth_secret.encode(),
        f"{_AUDIENCE}:{principal}".encode(),
        sha256,
    ).digest()


def _decode(token: str, key: bytes) -> tuple[_Continuation, int]:
    try:
        claims = jwt.decode(
            token,
            key,
            algorithms=["HS256"],
            audience=_AUDIENCE,
            options={"require": ["aud", "iat", "exp", "state"]},
        )
        return _Continuation.model_validate(claims["state"]), claims["exp"]
    except (jwt.InvalidTokenError, ValueError, TypeError, KeyError):
        raise conflict("invalid_garment_continuation") from None


def _evaluation_digest(evaluation: EvaluateGarment, key: bytes) -> str:
    """Deterministic, keyed binding of the validated evaluation to a continuation."""
    payload = json.dumps(
        evaluation.model_dump(mode="json"),
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )
    return hmac.new(key, payload.encode("utf-8"), sha256).hexdigest()


def _unavailable(status: str = "knowledge_unavailable") -> GarmentGuidanceResponse:
    return GarmentGuidanceResponse(
        status=status,
        summary=guidance.summary(status),
        limitations=(
            "No customer-eligible garment conclusion is available for this request.",
        ),
        eligibility={
            "customer_eligible": False,
            "authorization": guidance.AUTHORIZATION,
            "reason": "Draft garment knowledge is withheld by default.",
        },
        learning={
            "temporary_only": True,
            "persisted": False,
            "temporary_answers_applied": False,
            "durable_updates": 0,
        },
        coverage={subject: status for subject in gi.K10_SUBJECTS},
    )


def _to_response(evaluation: gi.GarmentEvaluation) -> GarmentGuidanceResponse:
    data = evaluation.to_dict()
    return GarmentGuidanceResponse(
        status=data["status"],
        summary=guidance.summary(data["status"]),
        dimensions=data["dimensions"],
        resolved_items=tuple(data["resolved_items"]),
        physical_fit=data["physical_fit"],
        visual=data["visual"],
        practical=data["practical"],
        preferences=data["preferences"],
        context=data["context"],
        color=data["color"],
        alternatives=tuple(data["alternatives"]),
        questions=tuple(data["questions"]),
        limitations=tuple(data["limitations"]),
        information=data["information"],
        eligibility=data["eligibility"],
        evidence=tuple(data["evidence"]),
        learning=data["learning"],
        coverage=data["coverage"],
    )


def _load_owner_context(
    owner_id: UUID,
    owners: UserStateRepository,
    wardrobe: WardrobeItemRepository,
) -> tuple[gi.GarmentUserContext, bool]:
    record = owners.get_profile(user_id=owner_id)
    if record is None or record.user_id != owner_id:
        raise not_found()
    records: list = []
    page = 1
    while True:
        batch, total = wardrobe.get_for_user(
            user_id=owner_id, page=page, page_size=100
        )
        records.extend(batch)
        if len(records) >= total or not batch:
            break
        page += 1
    return guidance.owner_context(record, records), len(records) >= total


def _validate_owned_references(
    selection: guidance.GarmentSelection,
    owner_id: UUID,
    wardrobe: WardrobeItemRepository,
) -> None:
    ids = {
        item.item_id
        for item in (*selection.items, *selection.candidate_items)
        if item.owned and item.item_id
    }
    if not ids:
        return
    try:
        item_ids = [UUID(item_id) for item_id in ids]
    except (ValueError, TypeError):
        raise validation(
            [{"field": "items", "error": "owned garment references must be UUIDs"}]
        ) from None
    found = {
        str(record.id)
        for record in wardrobe.get_by_ids(user_id=owner_id, item_ids=item_ids)
    }
    if found != {str(item_id) for item_id in item_ids}:
        raise not_found()


def _evaluate(
    payload: EvaluateGarment | AnswerGarment,
    response: Response,
    gate: gi.GarmentKnowledgeGate | None,
    *,
    owner_id: UUID | None = None,
    owners: UserStateRepository | None = None,
    wardrobe: WardrobeItemRepository | None = None,
) -> GarmentGuidanceResponse:
    response.headers["Cache-Control"] = "no-store"
    if gate is None:
        response.status_code = 503
        return _unavailable()

    key = _continuation_key(owner_id)
    now = int(time.time())
    if isinstance(payload, EvaluateGarment):
        initial = payload
        answers: tuple[GarmentAnswer, ...] = ()
        digest = _evaluation_digest(initial, key)
        expires = now + _CONTINUATION_SECONDS
    else:
        continuation, expires = _decode(payload.continuation, key)
        if continuation.answer_count >= _MAX_ANSWERS:
            raise conflict("garment_continuation_limit")
        if len(payload.answers) != continuation.answer_count:
            raise conflict("garment_continuation_history_mismatch")
        if not hmac.compare_digest(
            continuation.evaluation_digest, _evaluation_digest(payload.initial, key)
        ):
            raise conflict("garment_continuation_binding_mismatch")
        initial = payload.initial
        answers = payload.answers
        digest = continuation.evaluation_digest

    if owner_id is None:
        context = guidance.guest_context()
        selection = guidance.selection_from_wire(initial)
        retrieval_complete = True
    else:
        if owners is None or wardrobe is None:
            raise not_found()
        context, retrieval_complete = _load_owner_context(
            owner_id, owners, wardrobe
        )
        selection = guidance.selection_from_wire(initial)
        _validate_owned_references(selection, owner_id, wardrobe)

    interaction = guidance.interaction(selection, context, gate)
    if interaction is None:
        response.status_code = 503
        return _unavailable()

    exhausted = ("knowledge_unavailable",)
    for answer in answers:
        if interaction.evaluation.status in exhausted:
            break
        try:
            interaction = interaction.answer(answer.key, answer.value)
        except ValueError:
            raise conflict("stale_garment_continuation") from None

    if (
        isinstance(payload, AnswerGarment)
        and interaction.evaluation.status not in exhausted
    ):
        try:
            interaction = interaction.answer(
                payload.answer.key, payload.answer.value
            )
        except ValueError:
            raise validation(
                [{"field": "answer", "error": "The answer is invalid or was not offered."}]
            ) from None
        answers = (*answers, payload.answer)

    result = interaction.evaluation
    if not retrieval_complete:
        information = dict(result.information)
        information["retrieval"] = {
            "wardrobe_complete": False,
            "limitation": "Wardrobe retrieval was incomplete; no false no-alternative conclusion is made.",
        }
        if result.status == "no_alternative":
            result = replace(
                result,
                status="evidence_insufficient",
                information=information,
                limitations=(
                    *result.limitations,
                    "Wardrobe retrieval was incomplete, so no definitive no-alternative conclusion is made.",
                ),
            )
        else:
            result = replace(result, information=information)
    if result.status in exhausted:
        response.status_code = 503
    elif (result.questions or answers) and len(answers) < _MAX_ANSWERS:
        continuation = _Continuation(
            evaluation_digest=digest, answer_count=len(answers)
        )
        response.headers[_HEADER] = jwt.encode(
            {
                "aud": _AUDIENCE,
                "iat": now,
                "exp": expires,
                "state": continuation.model_dump(mode="json"),
            },
            key,
            algorithm="HS256",
        )
        response.headers["Access-Control-Expose-Headers"] = _HEADER
    return _to_response(result)


def _respond(payload, response, gate, **owner_context) -> GarmentGuidanceResponse:
    try:
        return _evaluate(payload, response, gate, **owner_context)
    except ApiError:
        raise
    except Exception:
        response.status_code = 503
        return _unavailable("processing_failure")


@router.post(
    "/ephemeral",
    response_model=GarmentGuidanceResponse,
    responses={503: {"model": GarmentGuidanceResponse}},
)
def guest_guidance(
    payload: GarmentRequest,
    response: Response,
    _: None = Depends(ephemeral_rate_limit),
    gate: gi.GarmentKnowledgeGate | None = Depends(get_garment_guidance_gate),
) -> GarmentGuidanceResponse:
    return _respond(payload, response, gate)


@router.post(
    "",
    response_model=GarmentGuidanceResponse,
    responses={503: {"model": GarmentGuidanceResponse}},
)
def owner_guidance(
    payload: GarmentRequest,
    response: Response,
    owner_id: UUID = Depends(get_current_user_id),
    owners: UserStateRepository = Depends(get_garment_guidance_owner_repository),
    wardrobe: WardrobeItemRepository = Depends(
        get_garment_guidance_wardrobe_repository
    ),
    gate: gi.GarmentKnowledgeGate | None = Depends(get_garment_guidance_gate),
) -> GarmentGuidanceResponse:
    return _respond(
        payload, response, gate, owner_id=owner_id, owners=owners, wardrobe=wardrobe
    )
