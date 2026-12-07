"""K9.3 typed color-guidance API. The default dependency has no release authority."""

from hashlib import sha256
import hmac
import time
from typing import Annotated, Literal
from uuid import UUID

import jwt
from fastapi import APIRouter, Body, Depends, Response
from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StrictBool,
    StringConstraints,
)
from sqlalchemy.orm import Session

from app.api.deps import get_current_user_id
from app.api.errors import ApiError, conflict, not_found, validation
from app.api.rate_limit import ephemeral_rate_limit
from app.application import color_guidance as guidance
from app.application import color_intelligence as ci
from app.config.settings import get_settings
from app.domain.ports.repositories import UserStateRepository, WardrobeItemRepository
from app.infrastructure.db.repositories import (
    UserStateRepositorySQL,
    WardrobeItemRepositorySQL,
)
from app.infrastructure.db.session import get_db

router = APIRouter(prefix="/color/guidance/v1")

_AUDIENCE = "color-guidance-continuation-v1"
_CONTINUATION_SECONDS = 600
_MAX_ANSWERS = 3
_HEADER = "Color-Continuation"
Status = Literal[
    "supported",
    "supported_with_conditions",
    "needs_information",
    "partial",
    "conflict",
    "blocked",
    "no_alternative",
    "knowledge_unavailable",
    "processing_failure",
]

_ColorText = Annotated[
    str, StringConstraints(strict=True, min_length=1, max_length=64)
]
_ColorNames = Annotated[tuple[_ColorText, ...], Field(max_length=12)]
_OptionalColorText = Annotated[
    str, StringConstraints(strict=True, max_length=64)
] | None


class _Model(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class ColorItemInput(_Model):
    color: _ColorText
    item_id: _OptionalColorText = None
    name: Annotated[str, StringConstraints(strict=True, max_length=120)] | None = None
    role: _OptionalColorText = None
    category: _OptionalColorText = None
    material: _OptionalColorText = None
    finish: _OptionalColorText = None
    available: StrictBool | None = None
    owned: StrictBool | None = None
    price: Annotated[float, Field(strict=True, ge=0, le=1_000_000_000)] | None = None
    currency: Annotated[str, StringConstraints(strict=True, max_length=8)] | None = None


class EvaluateColors(_Model):
    contract_version: Literal["k9.3.v1"]
    operation: Literal["evaluate"]
    items: Annotated[tuple[ColorItemInput, ...], Field(max_length=12)] = ()
    palette: _OptionalColorText = None
    occasion: _OptionalColorText = None
    dress_requirements: _ColorNames = ()
    desired_effect: Annotated[
        str, StringConstraints(strict=True, max_length=96)
    ] | None = None
    temporary_preferred_colors: _ColorNames | None = None
    temporary_disliked_colors: _ColorNames | None = None
    exclusions: _ColorNames | None = None
    keep_item_id: _OptionalColorText = None
    lighting: _OptionalColorText = None
    wants_alternatives: StrictBool = False


class ColorAnswer(_Model):
    key: Annotated[str, StringConstraints(strict=True, min_length=1, max_length=96)]
    value: Annotated[str, StringConstraints(strict=True, min_length=1, max_length=64)]


class AnswerColors(_Model):
    contract_version: Literal["k9.3.v1"]
    operation: Literal["answer"]
    continuation: Annotated[
        str, StringConstraints(strict=True, min_length=1, max_length=16384)
    ]
    answer: ColorAnswer


ColorRequest = Annotated[EvaluateColors | AnswerColors, Body(discriminator="operation")]


class _Continuation(_Model):
    initial: EvaluateColors
    answers: tuple[ColorAnswer, ...] = Field(default=(), max_length=_MAX_ANSWERS)


class ColorFindingResponse(_Model):
    subject: str
    status: str
    statement: str
    claim_refs: tuple[dict, ...] = ()
    evidence_refs: tuple[dict, ...] = ()
    conditions: tuple[str, ...] = ()
    limitations: tuple[str, ...] = ()


class ColorDimensionResponse(_Model):
    status: str
    findings: tuple[ColorFindingResponse, ...] = ()
    conditions: tuple[str, ...] = ()
    limitations: tuple[str, ...] = ()
    claim_refs: tuple[dict, ...] = ()
    evidence_refs: tuple[dict, ...] = ()


class ColorAlternativeResponse(_Model):
    replaces_item_id: str | None = None
    replaces_color: str
    alternative_item_id: str | None = None
    alternative_color: str
    alternative_canonical_id: str | None = None
    kind: str
    available: bool | None = None
    owned: bool | None = None
    affordability: str
    reason: str
    claim_refs: tuple[dict, ...] = ()
    evidence_refs: tuple[dict, ...] = ()


class ColorQuestionResponse(_Model):
    question_id: str
    prompt: str
    reason: str
    affects: tuple[str, ...] = ()
    kind: str
    options: tuple[str, ...] = ()
    raw_value: str | None = None
    item_ids: tuple[str, ...] = ()


class ColorGuidanceResponse(_Model):
    contract_version: Literal["k9.3.v1"] = "k9.3.v1"
    result_type: Literal["color_guidance"] = "color_guidance"
    customer_eligible: Literal[False] = False
    authorization: Literal["synthetic_internal"] = "synthetic_internal"
    status: Status
    summary: str
    dimensions: dict[str, ColorDimensionResponse] = Field(default_factory=dict)
    resolved_items: tuple[dict, ...] = ()
    palette: dict = Field(default_factory=dict)
    preferences: dict = Field(default_factory=dict)
    context: dict = Field(default_factory=dict)
    appearance: dict = Field(default_factory=dict)
    alternatives: tuple[ColorAlternativeResponse, ...] = ()
    questions: tuple[ColorQuestionResponse, ...] = ()
    limitations: tuple[str, ...] = ()
    information: dict = Field(default_factory=dict)
    eligibility: dict = Field(default_factory=dict)
    evidence: tuple[dict, ...] = ()
    learning: dict = Field(default_factory=dict)
    coverage: dict[str, str] = Field(default_factory=dict)


def get_color_guidance_gate() -> ci.ColorKnowledgeGate | None:
    """Only an isolated test dependency override supplies synthetic knowledge."""
    return None


def get_color_guidance_owner_repository(
    db: Session = Depends(get_db),
) -> UserStateRepository:
    return UserStateRepositorySQL(db)


def get_color_guidance_wardrobe_repository(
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
        raise conflict("invalid_color_continuation") from None


def _unavailable(status: str = "knowledge_unavailable") -> ColorGuidanceResponse:
    return ColorGuidanceResponse(
        status=status,
        summary=guidance.summary(status),
        limitations=(
            "No customer-eligible color conclusion is available for this request.",
        ),
        eligibility={
            "customer_eligible": False,
            "authorization": guidance.AUTHORIZATION,
            "reason": "Draft color knowledge is withheld by default.",
        },
        learning={
            "temporary_only": True,
            "persisted": False,
            "temporary_answers_applied": False,
            "durable_updates": 0,
        },
        coverage={subject: status for subject in ci.SUBJECTS},
    )


def _to_response(evaluation: ci.ColorEvaluation) -> ColorGuidanceResponse:
    data = evaluation.to_dict()
    return ColorGuidanceResponse(
        status=data["status"],
        summary=guidance.summary(data["status"]),
        dimensions={
            key: ColorDimensionResponse(**value)
            for key, value in data["dimensions"].items()
        },
        resolved_items=tuple(data["resolved_items"]),
        palette=data["palette"],
        preferences=data["preferences"],
        context=data["context"],
        appearance=data["appearance"],
        alternatives=tuple(
            ColorAlternativeResponse(**item) for item in data["alternatives"]
        ),
        questions=tuple(ColorQuestionResponse(**item) for item in data["questions"]),
        limitations=tuple(data["limitations"]),
        information=data["information"],
        eligibility=data["eligibility"],
        evidence=tuple(data["evidence"]),
        learning=data["learning"],
        coverage=data["coverage"],
    )


def _evaluate(
    payload: EvaluateColors | AnswerColors,
    response: Response,
    gate: ci.ColorKnowledgeGate | None,
    *,
    owner_id: UUID | None = None,
    owners: UserStateRepository | None = None,
    wardrobe: WardrobeItemRepository | None = None,
) -> ColorGuidanceResponse:
    response.headers["Cache-Control"] = "no-store"
    if gate is None:
        response.status_code = 503
        return _unavailable()

    key = _continuation_key(owner_id)
    now = int(time.time())
    if isinstance(payload, EvaluateColors):
        continuation = _Continuation(initial=payload)
        expires = now + _CONTINUATION_SECONDS
    else:
        continuation, expires = _decode(payload.continuation, key)
        if len(continuation.answers) >= _MAX_ANSWERS:
            raise conflict("color_continuation_limit")

    if owner_id is None:
        context = guidance.guest_context()
    else:
        if owners is None or wardrobe is None:
            raise not_found()
        record = owners.get_profile(user_id=owner_id)
        if record is None or record.user_id != owner_id:
            raise not_found()
        # Owner-scoped pages of 100: never cap the wardrobe at the first page.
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
        context = guidance.owner_context(record, records)

    interaction = guidance.interaction(
        guidance.selection_from_wire(continuation.initial), context, gate
    )
    if interaction is None:
        response.status_code = 503
        return _unavailable()

    exhausted = ("knowledge_unavailable",)
    for answer in continuation.answers:
        if interaction.evaluation.status in exhausted:
            break
        try:
            interaction = interaction.answer(answer.key, answer.value)
        except ValueError:
            raise conflict("stale_color_continuation") from None

    if (
        isinstance(payload, AnswerColors)
        and interaction.evaluation.status not in exhausted
    ):
        try:
            interaction = interaction.answer(payload.answer.key, payload.answer.value)
        except ValueError:
            raise validation(
                [{"field": "answer", "error": "The answer is invalid or was not offered."}]
            ) from None
        continuation = _Continuation(
            initial=continuation.initial,
            answers=(*continuation.answers, payload.answer),
        )

    result = interaction.evaluation
    if result.status in exhausted:
        response.status_code = 503
    elif (
        result.questions or continuation.answers
    ) and len(continuation.answers) < _MAX_ANSWERS:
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


def _respond(payload, response, gate, **owner_context) -> ColorGuidanceResponse:
    try:
        return _evaluate(payload, response, gate, **owner_context)
    except ApiError:
        raise
    except Exception:
        response.status_code = 503
        return _unavailable("processing_failure")


@router.post(
    "/ephemeral",
    response_model=ColorGuidanceResponse,
    responses={503: {"model": ColorGuidanceResponse}},
)
def guest_guidance(
    payload: ColorRequest,
    response: Response,
    _: None = Depends(ephemeral_rate_limit),
    gate: ci.ColorKnowledgeGate | None = Depends(get_color_guidance_gate),
) -> ColorGuidanceResponse:
    return _respond(payload, response, gate)


@router.post(
    "",
    response_model=ColorGuidanceResponse,
    responses={503: {"model": ColorGuidanceResponse}},
)
def owner_guidance(
    payload: ColorRequest,
    response: Response,
    owner_id: UUID = Depends(get_current_user_id),
    owners: UserStateRepository = Depends(get_color_guidance_owner_repository),
    wardrobe: WardrobeItemRepository = Depends(get_color_guidance_wardrobe_repository),
    gate: ci.ColorKnowledgeGate | None = Depends(get_color_guidance_gate),
) -> ColorGuidanceResponse:
    return _respond(
        payload, response, gate, owner_id=owner_id, owners=owners, wardrobe=wardrobe
    )
