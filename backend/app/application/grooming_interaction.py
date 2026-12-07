"""Offline, request-scoped grooming interaction over the existing decision pilot."""

from copy import deepcopy
from dataclasses import dataclass, field, replace
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.application.grooming_pilot import evaluate_grooming
from app.application.grooming_pilot_context import GroomingContext, RegionalObservation, owner_grooming_fields
from app.domain.ports.repositories import UserProfileRecord
from app.infrastructure.external.knowledge import CatalogKnowledgeSource


class GroomingSelection(BaseModel):
    """Untrusted request data. Owner selection belongs to the calling server."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    profiles: tuple[str, ...] = ()
    general: tuple[tuple[str, str | None], ...] = ()
    context: GroomingContext = Field(default_factory=GroomingContext)


_FIELDS = {
    "tools": "tools",
    "electric_mode": "electric_mode",
    "shave_prep": "existing_products",
    "prep_tolerance": "product_tolerance",
    "discomfort": "reported_discomfort",
    "clear_regions": "clear_regions",
    "cadence": "cadence",
    "daily_allowance": "daily_styling_minutes",
    "periodic_allowance": "weekly_maintenance_minutes",
    "requested_activity": "requested_activity",
    "routine_activities": "activities",
}
_REGION_FIELDS = {"coverage": "coverage", "length": "length", "connection": "connection",
                  "edge": "edge", "view": "clear_view", "stubble": "coverage_and_length"}


@dataclass(frozen=True)
class GroomingQuestion:
    key: str
    question: str
    affected: tuple[str, ...]
    priority: int
    answer_target: str | None


def _answer_target(key: str) -> str | None:
    if key in _FIELDS:
        return _FIELDS[key]
    area, _, detail = key.partition(":")
    if area == "boundary":
        return f"boundary_confirmations.{key}"
    if detail in _REGION_FIELDS:
        return f"regions.{area}.{_REGION_FIELDS[detail]}"
    # Durable conflicts and unresolved preservation interpretation require
    # an existing correction path or further bounded evidence.
    return None


def _apply_answer(context: GroomingContext, key: str, value: object) -> GroomingContext:
    data = context.model_dump()
    if value is None:
        raise ValueError("A temporary answer must provide a value.")
    if key in _FIELDS:
        if (key == "cadence" and value == "unresolved") or (key == "routine_activities" and not value):
            raise ValueError("Choose a supported cadence or at least one requested activity.")
        data[_FIELDS[key]] = value
    elif key.startswith("boundary:"):
        if type(value) is not bool:
            raise ValueError("An edge confirmation must be true or false.")
        data["boundary_confirmations"][key] = value
    else:
        area, detail = key.split(":", 1)
        if detail == "stubble":
            if (not isinstance(value, dict) or not value.keys() <= {"coverage", "length"}
                    or value.get("coverage") is None
                    or (value["coverage"] != "none" and value.get("length") is None)):
                raise ValueError("Supply visible coverage and, when hair is present, usable length.")
            patch = {"coverage": value["coverage"], "length": value.get("length")}
        else:
            patch = {_REGION_FIELDS[detail]: value}
        previous = data["regions"].get(area, {})
        data["regions"][area] = RegionalObservation.model_validate({**previous, **patch})
    return GroomingContext.model_validate(data)


@dataclass(frozen=True)
class GroomingInteraction:
    """Internal result and continuation. Only questions are prepared for presentation."""

    journey: Literal["guest", "returning"]
    context: GroomingContext = field(repr=False)
    assessment: dict = field(repr=False)
    resolved_inputs: dict = field(repr=False)
    questions: tuple[GroomingQuestion, ...]
    _selection: GroomingSelection = field(repr=False)
    _style_profile: dict = field(repr=False)
    _preferences: dict = field(repr=False)
    _observations: dict = field(repr=False)
    _knowledge: CatalogKnowledgeSource | None = field(repr=False)
    _answered: frozenset[str] = field(default=frozenset(), repr=False)

    @classmethod
    def guest(
        cls, selection: GroomingSelection, *, observations: dict | None = None,
        knowledge: CatalogKnowledgeSource | None = None,
    ) -> "GroomingInteraction":
        """Use explicit request context and permitted observation fixtures."""
        return cls._start("guest", selection, {}, {}, observations, knowledge)

    @classmethod
    def returning(
        cls, selection: GroomingSelection, *, owner: UserProfileRecord,
        observations: dict | None = None, knowledge: CatalogKnowledgeSource | None = None,
    ) -> "GroomingInteraction":
        """Consume a profile already resolved by trusted server-side context."""
        style, preferences = owner_grooming_fields(owner.style_profile, owner.preferences)
        return cls._start("returning", selection, style, preferences, observations, knowledge)

    @classmethod
    def _start(cls, journey, selection, style, preferences, observations, knowledge):
        selection = selection.model_copy(deep=True)
        state = cls(journey, selection.context, {}, {}, (), selection, deepcopy(style),
                    deepcopy(preferences), deepcopy(observations or {}), knowledge)
        return state._evaluate()

    def _evaluate(self) -> "GroomingInteraction":
        result = evaluate_grooming(
            self._style_profile, self._preferences, observations=self._observations,
            context=self.context, profiles=self._selection.profiles, general=self._selection.general,
            knowledge=self._knowledge,
        )
        inputs = result.pop("inputs")
        questions = tuple(
            GroomingQuestion(item["key"], item["question"], tuple(item["affected"]), item["priority"],
                             _answer_target(item["key"]))
            for item in result.pop("follow_up_questions")
        )
        return replace(self, assessment=result, resolved_inputs=inputs, questions=questions)

    def refresh(self, knowledge) -> "GroomingInteraction":
        """Re-evaluate the current inputs with a newly opened knowledge reader."""
        return replace(self, _knowledge=knowledge)._evaluate()

    def _with_answer(self, key: str, value: object) -> "GroomingInteraction":
        offered = any(question.key == key and question.answer_target for question in self.questions)
        if not offered and key not in self._answered:
            raise ValueError("This interaction has not requested that temporary answer.")
        context = _apply_answer(self.context, key, value)
        return replace(self, context=context, _answered=self._answered | {key})

    def answer(self, key: str, value: object) -> "GroomingInteraction":
        """Apply one offered answer or correct a temporary answer from this interaction."""
        return self._with_answer(key, value)._evaluate()
