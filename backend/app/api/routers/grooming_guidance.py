"""Opt-in grooming guidance API. The default dependency has no release authority."""

from hashlib import sha256
import hmac
import time
from typing import Annotated, Literal
from uuid import UUID

import jwt
from fastapi import APIRouter, Body, Depends, Response
from pydantic import BaseModel, ConfigDict, Field, StrictBool, StringConstraints, model_validator
from sqlalchemy.orm import Session

from app.api.deps import get_current_user_id
from app.api.errors import ApiError, conflict, not_found, validation
from app.api.rate_limit import ephemeral_rate_limit
from app.application.grooming_customer import EligibleGroomingInteraction, EligibleGroomingResponse
from app.application.grooming_eligible import GroomingAdmission, general_scope
from app.application.grooming_interaction import GroomingSelection
from app.application.knowledge_resolution import resolve_conditional_guidance
from app.application.grooming_pilot import _CONSTRUCTIONS
from app.config.settings import get_settings
from app.data.ffo.approval_receipts import ReceiptBundleResult
from app.data.ffo.grooming_access import _CROSS_REGION, _GENERAL, _REGIONAL_OBJECTIVES
from app.domain.services.context_builder import ContextBuilder
from app.domain.ports.repositories import UserStateRepository
from app.infrastructure.db.repositories import UserStateRepositorySQL
from app.infrastructure.db.session import get_db

router = APIRouter(prefix="/grooming/guidance/v1")

_AUDIENCE = "grooming-guidance-continuation-v1"
_CONTINUATION_SECONDS = 600
_MAX_ANSWERS = 8
_HEADER = "Grooming-Continuation"
_CAPABILITIES = {"grooming": "grooming.direct", "composed": "grooming.composed",
                 "supporting": "grooming.supporting"}


class _Request(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    contract_version: Literal["k8r4.v1"]


class GuidanceSelection(GroomingSelection):
    profiles: tuple[str, ...] = Field(default=(), max_length=3)
    general: tuple[tuple[str, str | None], ...] = Field(default=(), max_length=3)

    @model_validator(mode="before")
    @classmethod
    def bound_context_collections(cls, data):
        if isinstance(data, dict) and isinstance(data.get("context"), dict):
            context = data["context"]
            if context.get("boundary_confirmations"):
                raise ValueError("Edge answers must use a continuation.")
            if any(isinstance(value, (dict, list, tuple, set)) and len(value) > 12
                   for value in context.values()):
                raise ValueError("Too many grooming context values.")
        return data


class InitialGuidance(_Request):
    operation: Literal["evaluate"]
    journey: Literal["beard", "grooming", "composed", "supporting"]
    selection: GuidanceSelection

    @model_validator(mode="after")
    def validate_journey(self):
        profiles, general = self.selection.profiles, self.selection.general
        if self.journey == "beard":
            if not profiles or general or any(profile not in _CONSTRUCTIONS for profile in profiles):
                raise ValueError("Select supported canonical beard profiles.")
        else:
            if profiles or not general:
                raise ValueError("Select objectives for the requested grooming journey.")
            for objective, region in general:
                if objective not in _GENERAL or general_scope(objective, region).capability != _CAPABILITIES[self.journey]:
                    raise ValueError("Select objectives for the requested grooming journey.")
                if region is not None and (region not in _REGIONAL_OBJECTIVES
                                           or objective not in _REGIONAL_OBJECTIVES[region] + _CROSS_REGION):
                    raise ValueError("Select a region supported by the grooming objective.")
        if (self.selection.context.preferred_profiles | self.selection.context.excluded_profiles) - _CONSTRUCTIONS.keys():
            raise ValueError("Select supported canonical beard preferences.")
        return self


_AnswerText = Annotated[str, StringConstraints(strict=True, min_length=1, max_length=64)]
_AnswerMinutes = Annotated[int, Field(strict=True, ge=0, le=10080)]
_AnswerList = Annotated[list[_AnswerText], Field(max_length=12)]


class GuidanceAnswer(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    key: Annotated[str, StringConstraints(strict=True, min_length=1, max_length=96)]
    value: StrictBool | _AnswerMinutes | _AnswerText | _AnswerList | dict[Literal["coverage", "length"], _AnswerText | None]


class ContinueGuidance(_Request):
    operation: Literal["answer"]
    continuation: Annotated[str, StringConstraints(strict=True, min_length=1, max_length=16384)]
    answer: GuidanceAnswer


GuidanceRequest = Annotated[InitialGuidance | ContinueGuidance, Body(discriminator="operation")]


class _Continuation(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    initial: InitialGuidance
    answers: tuple[GuidanceAnswer, ...] = Field(default=(), max_length=_MAX_ANSWERS)


def get_grooming_admission() -> GroomingAdmission | None:
    """Only an isolated test dependency override supplies synthetic admission."""
    return None


def get_conditional_grooming_bundle() -> ReceiptBundleResult | None:
    """No production FFO trust configuration is installed."""
    return None


def get_conditional_grooming_documents() -> list[dict] | None:
    """Use the authoritative FFO corpus unless an isolated test supplies a snapshot."""
    return None


def _conditional_explanations(payload, bundle, documents):
    initial = payload if isinstance(payload, InitialGuidance) else payload.initial
    selection = initial.selection
    if initial.journey != "beard" or "grooming-short-boxed-beard" not in selection.profiles:
        return (), ()
    rules = [
        "rule-grooming-beard-construction",
        "rule-grooming-growth-requirements",
        "rule-grooming-growth-uncertainty",
    ]
    context = selection.context
    if context.activities or context.requested_activity is not None:
        rules.extend(("rule-grooming-maintenance-routine", "rule-grooming-trim-technique-and-tools"))
    if context.cadence is not None or context.weekly_maintenance_minutes is not None:
        rules.append("rule-grooming-maintenance-practicality")
    claims = resolve_conditional_guidance(
        ContextBuilder.build(),
        domain="grooming",
        rule_ids=tuple(dict.fromkeys(rules)),
        receipt_bundle=bundle,
        corpus_documents=documents,
        allow_test_only=bundle.test_only,
    )
    unknown = []
    for region in ("cheeks", "jawline", "chin", "neckline"):
        observation = context.regions.get(region)
        if observation is None or observation.coverage is None:
            unknown.append(f"{region}.coverage")
    if not context.regions:
        unknown.append("regional_growth_direction")
    return claims, tuple(unknown)


def get_grooming_owner_repository(db: Session = Depends(get_db)) -> UserStateRepository:
    return UserStateRepositorySQL(db)


def _continuation_key(owner_id: UUID | None) -> bytes:
    principal = f"owner:{owner_id}" if owner_id is not None else "guest"
    return hmac.new(get_settings().auth_secret.encode(), f"{_AUDIENCE}:{principal}".encode(), sha256).digest()


def _decode(token: str, key: bytes) -> tuple[_Continuation, int]:
    try:
        claims = jwt.decode(token, key, algorithms=["HS256"], audience=_AUDIENCE,
                            options={"require": ["aud", "iat", "exp", "state"]})
        return _Continuation.model_validate(claims["state"]), claims["exp"]
    except (jwt.InvalidTokenError, ValueError, TypeError, KeyError):
        raise conflict("invalid_grooming_continuation") from None


def _evaluate(
    payload: InitialGuidance | ContinueGuidance,
    response: Response,
    admission: GroomingAdmission | None,
    *,
    conditional_bundle: ReceiptBundleResult | None = None,
    conditional_documents: list[dict] | None = None,
    owner_id: UUID | None = None,
    owners: UserStateRepository | None = None,
) -> EligibleGroomingResponse:
    response.headers["Cache-Control"] = "no-store"
    if admission is None:
        if conditional_bundle is not None:
            claims, unknown = _conditional_explanations(payload, conditional_bundle, conditional_documents)
            if claims:
                return EligibleGroomingResponse(
                    authorization="synthetic_only" if conditional_bundle.test_only else "verified_ffo_receipt",
                    customer_eligible=not conditional_bundle.test_only,
                    status="explanation_only",
                    conditional_guidance=claims,
                    unknown_information=unknown,
                )
        response.status_code = 503
        return EligibleGroomingResponse(status="knowledge_unavailable")

    key = _continuation_key(owner_id)
    now = int(time.time())
    if isinstance(payload, InitialGuidance):
        continuation = _Continuation(initial=payload)
        expires = now + _CONTINUATION_SECONDS
    else:
        # Verify principal and expiry before any owner profile retrieval.
        continuation, expires = _decode(payload.continuation, key)
        if len(continuation.answers) >= _MAX_ANSWERS:
            raise conflict("grooming_continuation_limit")

    if owner_id is None:
        interaction = EligibleGroomingInteraction.guest(admission, continuation.initial.selection)
    else:
        record = owners.get_profile(user_id=owner_id)
        if record is None or record.user_id != owner_id:
            raise not_found()
        interaction = EligibleGroomingInteraction.returning(admission, continuation.initial.selection, owner=record)

    exhausted = ("knowledge_unavailable", "processing_failure")
    for answer in continuation.answers:
        if interaction.response.status in exhausted:
            break
        try:
            interaction = interaction.answer(answer.key, answer.value)
        except ValueError:
            raise conflict("stale_grooming_continuation") from None

    if isinstance(payload, ContinueGuidance) and interaction.response.status not in exhausted:
        try:
            interaction = interaction.answer(payload.answer.key, payload.answer.value)
        except ValueError:
            raise validation([{"field": "answer", "error": "The answer is invalid or was not offered."}]) from None
        continuation = _Continuation(initial=continuation.initial, answers=(*continuation.answers, payload.answer))

    result = interaction.response
    if result.status in exhausted:
        response.status_code = 503
    elif (result.questions or continuation.answers) and len(continuation.answers) < _MAX_ANSWERS:
        response.headers[_HEADER] = jwt.encode(
            {"aud": _AUDIENCE, "iat": now, "exp": expires, "state": continuation.model_dump(mode="json")},
            key, algorithm="HS256",
        )
        response.headers["Access-Control-Expose-Headers"] = _HEADER
    if conditional_bundle is not None:
        claims, unknown = _conditional_explanations(payload, conditional_bundle, conditional_documents)
        if claims:
            result = result.model_copy(update={
                "conditional_guidance": claims,
                "unknown_information": unknown,
            })
    return result


def _respond(payload, response, admission, **owner_context) -> EligibleGroomingResponse:
    try:
        return _evaluate(payload, response, admission, **owner_context)
    except ApiError:
        raise
    except Exception:
        response.status_code = 503
        return EligibleGroomingResponse(status="processing_failure")


@router.post("/ephemeral", response_model=EligibleGroomingResponse,
             responses={503: {"model": EligibleGroomingResponse}})
def guest_guidance(
    payload: GuidanceRequest,
    response: Response,
    _: None = Depends(ephemeral_rate_limit),
    admission: GroomingAdmission | None = Depends(get_grooming_admission),
    conditional_bundle: ReceiptBundleResult | None = Depends(get_conditional_grooming_bundle),
    conditional_documents: list[dict] | None = Depends(get_conditional_grooming_documents),
) -> EligibleGroomingResponse:
    return _respond(payload, response, admission, conditional_bundle=conditional_bundle,
                    conditional_documents=conditional_documents)


@router.post("", response_model=EligibleGroomingResponse,
             responses={503: {"model": EligibleGroomingResponse}})
def owner_guidance(
    payload: GuidanceRequest,
    response: Response,
    owner_id: UUID = Depends(get_current_user_id),
    owners: UserStateRepository = Depends(get_grooming_owner_repository),
    admission: GroomingAdmission | None = Depends(get_grooming_admission),
    conditional_bundle: ReceiptBundleResult | None = Depends(get_conditional_grooming_bundle),
    conditional_documents: list[dict] | None = Depends(get_conditional_grooming_documents),
) -> EligibleGroomingResponse:
    return _respond(payload, response, admission, conditional_bundle=conditional_bundle,
                    conditional_documents=conditional_documents, owner_id=owner_id, owners=owners)
