"""Typed scalar history inputs. The current profile is still authoritative."""

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime, timezone
import re
from enum import StrEnum
from uuid import UUID

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, ValidationInfo, field_validator

from app.domain.facial_profile import ATTRIBUTE_STATUSES, EVIDENCE_QUALITIES, FacialAttributeEvidence
from app.domain.style_scalars import STYLE_PROFILE_DB_KEYS


class AttributeEventKind(StrEnum):
    OBSERVATION = "observation"
    SUBMISSION = "submission"
    CORRECTION = "correction"
    CONFIRMATION = "confirmation"
    CLEAR = "clear"
    REPROCESSING = "reprocessing"


class AttributeOutcome(StrEnum):
    ACCEPTED = "accepted"
    REJECTED = "rejected"


class AttributeReason(StrEnum):
    USER_PROTECTED = "user_protected"
    LOWER_CONFIDENCE = "lower_confidence"
    INSUFFICIENT_EVIDENCE = "insufficient_evidence"
    SUPERSEDED = "superseded"


class EvidenceLimitation(StrEnum):
    LIGHTING = "lighting"
    POSE = "pose"
    OCCLUSION = "occlusion"
    IMAGE_QUALITY = "image_quality"
    UNCALIBRATED_CONFIDENCE = "uncalibrated_confidence"
    EXPERIMENTAL = "experimental"


class AttributeHistoryEvidence(BaseModel):
    """Evidence for the candidate or observation, even if it was rejected."""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    source: str | None = Field(default=None, pattern=r"^[A-Za-z0-9][A-Za-z0-9_.:+-]{0,79}$")
    status: str | None = None
    confidence: float | None = Field(default=None, ge=0, le=1, allow_inf_nan=False)
    observed_at: AwareDatetime | None = None
    analysis_timestamp: AwareDatetime | None = None
    confirmed_by_user: bool | None = None
    confirmed_at: AwareDatetime | None = None
    model_version: str | None = Field(default=None, pattern=r"^[A-Za-z0-9][A-Za-z0-9_.:+-]{0,79}$")
    algorithm_version: str | None = Field(default=None, pattern=r"^[A-Za-z0-9][A-Za-z0-9_.:+-]{0,79}$")
    evidence_quality: str | None = None
    limitations: tuple[EvidenceLimitation, ...] = ()

    @field_validator("status")
    @classmethod
    def allowed_status(cls, value: str | None) -> str | None:
        if value is not None and value not in ATTRIBUTE_STATUSES:
            raise ValueError("unsupported evidence status")
        return value

    @field_validator("evidence_quality")
    @classmethod
    def allowed_quality(cls, value: str | None) -> str | None:
        if value is not None and value not in EVIDENCE_QUALITIES:
            raise ValueError("unsupported evidence quality")
        return value

    @field_validator("confirmed_at")
    @classmethod
    def require_confirmation(cls, value: datetime | None, info: ValidationInfo) -> datetime | None:
        if value is not None and info.data.get("confirmed_by_user") is not True:
            raise ValueError("a confirmation timestamp requires explicit confirmation")
        return value.astimezone(timezone.utc) if value is not None else None

    @field_validator("observed_at", "analysis_timestamp")
    @classmethod
    def normalize_timestamp(cls, value: datetime | None) -> datetime | None:
        return value.astimezone(timezone.utc) if value is not None else None


class AttributeHistoryEvent(BaseModel):
    """Inputs are already reconciled. Null values use the event's lifecycle semantics."""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    attribute_key: str
    event_kind: AttributeEventKind
    outcome: AttributeOutcome
    previous_value: str | None
    candidate_value: str | None
    accepted_value: str | None
    profile_version_before: int = Field(ge=0)
    profile_version_after: int = Field(ge=0)
    operation_key: UUID
    event_ordinal: int = Field(ge=0)
    reason_code: AttributeReason | None = None
    evidence: AttributeHistoryEvidence | None = None
    source_run_id: UUID | None = None

    @field_validator("attribute_key")
    @classmethod
    def allowed_attribute(cls, value: str) -> str:
        if value not in STYLE_PROFILE_DB_KEYS:
            raise ValueError("unsupported scalar attribute")
        return value


class AttributeHistoryRecord(AttributeHistoryEvent):
    id: UUID
    user_id: UUID
    recorded_at: AwareDatetime


class AttributeHistoryCollision(Exception):
    """The owner already used this operation and ordinal for different content."""


class AttributeHistoryRunUnavailable(AttributeHistoryCollision):
    """A run-linked history operation cannot proceed without its owned run."""


@dataclass(frozen=True)
class AttributeHistoryOperation:
    """Allocate a request or reprocessing key once, before transactional retries."""

    key: UUID
    source_run_id: UUID | None = None


@dataclass(frozen=True)
class ScalarHistoryDecision:
    """One final, explicitly adjudicated scalar decision from the write boundary."""

    attribute_key: str
    event_kind: AttributeEventKind
    outcome: AttributeOutcome
    previous_value: str | None
    candidate_value: str | None
    accepted_value: str | None
    profile_version_before: int
    profile_version_after: int
    evidence: AttributeHistoryEvidence | None = None
    reason_code: AttributeReason | None = None


def build_attribute_history_events(
    operation: AttributeHistoryOperation, decisions: Iterable[ScalarHistoryDecision]
) -> tuple[AttributeHistoryEvent, ...]:
    """Project committed or staged decisions without guessing their outcome.

    Equivalent scalar and facial face-shape decisions collapse to one event.
    Competing decisions must be reconciled by the caller before using this builder.
    """
    ordinals = {key: ordinal for ordinal, key in enumerate(STYLE_PROFILE_DB_KEYS)}
    events: dict[int, AttributeHistoryEvent] = {}
    for decision in decisions:
        if decision.attribute_key not in ordinals:
            raise ValueError("unsupported scalar attribute")
        if (
            decision.event_kind == AttributeEventKind.CLEAR
            and decision.outcome == AttributeOutcome.ACCEPTED
            and decision.previous_value is None
            and decision.candidate_value is None
            and decision.accepted_value is None
        ):
            continue

        ordinal = ordinals[decision.attribute_key]
        event = AttributeHistoryEvent(
            attribute_key=decision.attribute_key,
            event_kind=decision.event_kind,
            outcome=decision.outcome,
            previous_value=decision.previous_value,
            candidate_value=decision.candidate_value,
            accepted_value=decision.accepted_value,
            profile_version_before=decision.profile_version_before,
            profile_version_after=decision.profile_version_after,
            evidence=decision.evidence,
            reason_code=decision.reason_code,
            source_run_id=operation.source_run_id,
            operation_key=operation.key,
            event_ordinal=ordinal,
        )
        if ordinal in events and event != events[ordinal]:
            raise AttributeHistoryCollision("one operation contains conflicting scalar decisions")
        events[ordinal] = event
    return tuple(events[ordinal] for ordinal in sorted(events))


def history_evidence_from_facial(candidate: FacialAttributeEvidence) -> AttributeHistoryEvidence:
    """Project explicit facial evidence without copying raw or free-form metadata."""
    def identifier(value: str | None) -> str | None:
        if value and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.:+-]{0,79}", value):
            return value
        return None

    timestamp = None
    if candidate.analysis_timestamp is not None:
        try:
            parsed = datetime.fromisoformat(candidate.analysis_timestamp)
        except ValueError:
            pass
        else:
            if parsed.utcoffset() is not None:
                timestamp = parsed

    limitations = []
    if "Model-reported confidence is uncalibrated." in candidate.limitations:
        limitations.append(EvidenceLimitation.UNCALIBRATED_CONFIDENCE)
    if candidate.experimental:
        limitations.append(EvidenceLimitation.EXPERIMENTAL)

    return AttributeHistoryEvidence(
        source=identifier(candidate.source),
        status=candidate.status if candidate.status in ATTRIBUTE_STATUSES else None,
        confidence=candidate.confidence,
        analysis_timestamp=timestamp,
        confirmed_by_user=candidate.confirmed_by_user,
        model_version=identifier(candidate.model_version),
        algorithm_version=identifier(candidate.algorithm_version),
        evidence_quality=candidate.evidence_quality if candidate.evidence_quality in EVIDENCE_QUALITIES else None,
        limitations=tuple(limitations),
    )

class AttributeHistoryView(BaseModel):
    """Allowlisted, owner-facing projection of one history record.

    Excludes internal diagnostics (operation identity, ordinal, raw owner id)
    and never carries provider payloads, images, landmarks or measurements.
    """

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    id: UUID
    attribute_key: str
    event_kind: AttributeEventKind
    outcome: AttributeOutcome
    reason_code: AttributeReason | None = None
    previous_value: str | None
    candidate_value: str | None
    accepted_value: str | None
    profile_version_before: int = Field(ge=0)
    profile_version_after: int = Field(ge=0)
    recorded_at: AwareDatetime
    source_run_id: UUID | None = None
    evidence: AttributeHistoryEvidence | None = None


def project_attribute_history(
    record: AttributeHistoryRecord, *, cleared_attribute_keys: Iterable[str] = ()
) -> AttributeHistoryView | None:
    """Project one record for owner-facing access, failing closed by default.

    Rejected candidates are never exposed. A record for an attribute the owner
    has currently cleared is withheld entirely until the cleared-attribute
    visibility policy is approved. No field is fabricated.
    """
    if record.outcome == AttributeOutcome.REJECTED:
        return None
    if record.attribute_key in set(cleared_attribute_keys):
        return None
    return AttributeHistoryView(
        id=record.id,
        attribute_key=record.attribute_key,
        event_kind=record.event_kind,
        outcome=record.outcome,
        reason_code=record.reason_code,
        previous_value=record.previous_value,
        candidate_value=record.candidate_value,
        accepted_value=record.accepted_value,
        profile_version_before=record.profile_version_before,
        profile_version_after=record.profile_version_after,
        recorded_at=record.recorded_at,
        source_run_id=record.source_run_id,
        evidence=record.evidence,
    )


def query_owner_history(
    records: Iterable[AttributeHistoryRecord],
    *,
    user_id: UUID,
    attribute_key: str | None = None,
    limit: int = 50,
    offset: int = 0,
    cleared_attribute_keys: Iterable[str] = (),
) -> list[AttributeHistoryView]:
    """Owner-scoped, newest-first, bounded history read over in-memory records.

    Enforces owner isolation even if handed a mixed iterable. Rejected and
    currently-cleared records are withheld. Ordering is deterministic by
    ``(recorded_at, id)`` descending. Reading never mutates the records.
    """
    if attribute_key is not None and attribute_key not in STYLE_PROFILE_DB_KEYS:
        raise ValueError("unsupported scalar attribute")
    if not 1 <= limit <= 100:
        raise ValueError("history limit must be between 1 and 100")
    if offset < 0:
        raise ValueError("history offset must be nonnegative")
    cleared = set(cleared_attribute_keys)
    scoped = [
        record
        for record in records
        if record.user_id == user_id
        and (attribute_key is None or record.attribute_key == attribute_key)
    ]
    scoped.sort(key=lambda record: (record.recorded_at, record.id), reverse=True)
    projected: list[AttributeHistoryView] = []
    for record in scoped:
        if (
            record.event_kind == AttributeEventKind.CLEAR
            and record.outcome == AttributeOutcome.ACCEPTED
        ):
            cleared.add(record.attribute_key)
            continue
        view = project_attribute_history(record, cleared_attribute_keys=cleared)
        if view is not None:
            projected.append(view)
    return projected[offset : offset + limit]


class AttributeChangeClassification(StrEnum):
    INITIAL_ACCEPTED = "initial_accepted"
    EXPLICIT_DECLARATION = "explicit_declaration"
    CONFIRMATION = "confirmation"
    CORRECTION = "correction"
    PHYSICAL_CHANGE = "physical_change"
    UNCHANGED_REOBSERVATION = "unchanged_reobservation"


def classify_history_view(view: AttributeHistoryView) -> AttributeChangeClassification:
    """Distinguish corrections, confirmations, declarations, and physical changes (POL-01)."""
    if view.event_kind == AttributeEventKind.CORRECTION:
        return AttributeChangeClassification.CORRECTION
    if view.event_kind == AttributeEventKind.CONFIRMATION:
        return AttributeChangeClassification.CONFIRMATION
    if view.previous_value is None:
        return AttributeChangeClassification.INITIAL_ACCEPTED
    if view.event_kind == AttributeEventKind.SUBMISSION:
        return AttributeChangeClassification.EXPLICIT_DECLARATION
    if view.accepted_value != view.previous_value:
        return AttributeChangeClassification.PHYSICAL_CHANGE
    return AttributeChangeClassification.UNCHANGED_REOBSERVATION


ACCEPTED_HISTORY_RETENTION_DAYS = 365
BEHAVIORAL_EVIDENCE_RETENTION_DAYS = 90
DIAGNOSTIC_RETENTION_MAX_DAYS = 30


def _ensure_utc(stamp: datetime, *, label: str) -> datetime:
    if stamp.tzinfo is None or stamp.utcoffset() is None:
        raise ValueError(f"{label} must be timezone-aware")
    return stamp.astimezone(timezone.utc)


def retention_eligible(
    record: AttributeHistoryRecord, *, now: datetime, duration_days: int | None
) -> bool:
    """Pure retention eligibility check. Disabled unless a policy is configured.

    Never deletes anything and never touches the authoritative current profile.
    ``duration_days`` of ``None`` (the default) means retention is disabled.
    """
    if duration_days is None or duration_days <= 0:
        return False
    if record.recorded_at.tzinfo is None:
        return False
    age = _ensure_utc(now, label="now") - _ensure_utc(record.recorded_at, label="recorded_at")
    return age.total_seconds() >= duration_days * 86400


def accepted_history_retention_eligible(
    record: AttributeHistoryRecord, *, now: datetime, duration_days: int = ACCEPTED_HISTORY_RETENTION_DAYS
) -> bool:
    """POL-05: accepted scalar attribute history retention (365 days default)."""
    return retention_eligible(record, now=now, duration_days=duration_days)


def behavioral_evidence_retention_eligible(
    observed_at: datetime, *, now: datetime, duration_days: int = BEHAVIORAL_EVIDENCE_RETENTION_DAYS
) -> bool:
    """POL-05: behavioral learning evidence eligibility (rolling 90 days default)."""
    if duration_days <= 0:
        return False
    age = _ensure_utc(now, label="now") - _ensure_utc(observed_at, label="observed_at")
    return age.total_seconds() >= duration_days * 86400


def diagnostic_retention_eligible(
    recorded_at: datetime, *, now: datetime, max_days: int = DIAGNOSTIC_RETENTION_MAX_DAYS
) -> bool:
    """POL-02/POL-05: minimal diagnostic record retention (maximum 30 days)."""
    if not 1 <= max_days <= DIAGNOSTIC_RETENTION_MAX_DAYS:
        raise ValueError(f"diagnostic retention must be between 1 and {DIAGNOSTIC_RETENTION_MAX_DAYS} days")
    age = _ensure_utc(now, label="now") - _ensure_utc(recorded_at, label="recorded_at")
    return age.total_seconds() >= max_days * 86400
