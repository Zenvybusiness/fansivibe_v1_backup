"""Shared typed DecisionContext for Module 4 (D1.1).

Pure domain value object (BA-3: no FastAPI, no SQLAlchemy, no HTTP, no I/O).
Represents an immutable snapshot of decision inputs across all seven User Model
subjects, appearance observations, request context, and knowledge metadata.

This contract does NOT replace Module 2 User Model models, does NOT perform
information precedence resolution (D1.2), does NOT retrieve knowledge (D1.3),
and does NOT modify scoring, filtering, ranking, or recommendation behavior.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field, replace
from datetime import datetime
from math import isfinite
from types import MappingProxyType
from typing import TYPE_CHECKING, Any

from app.data.ffo import FFO_VERSION
from app.domain.facial_profile import FacialAttributeEvidence, normalize_facial_shape
from app.domain.hair_beard_observations import HairBeardObservations
from app.domain.learning_controls import LearningControls
from app.domain.owner_context import OwnerContext
from app.domain.skin_body_observations import SkinBodyObservations
from app.domain.skin_body_profile import body_proportions as compute_body_proportions
from app.domain.style_preferences import ExplicitStylePreferences
from app.domain.value_objects import (
    AppearanceProfile,
    HairstylePreferences,
    WeatherContext,
)

if TYPE_CHECKING:
    from app.domain.services.analysis_rules import DecisionContext as HairstyleDecisionContext
    from app.domain.services.grooming_rules import DecisionContext as GroomingDecisionContext


def _freeze_value(value: Any) -> Any:
    """Recursively freeze nested mappings, sequences, and sets so no mutable state leaks."""
    if isinstance(value, MappingProxyType):
        return MappingProxyType({k: _freeze_value(v) for k, v in value.items()})
    if isinstance(value, Mapping):
        return MappingProxyType({k: _freeze_value(v) for k, v in value.items()})
    if isinstance(value, list):
        return tuple(_freeze_value(item) for item in value)
    if isinstance(value, tuple):
        return tuple(_freeze_value(item) for item in value)
    if isinstance(value, (set, frozenset)):
        return frozenset(_freeze_value(item) for item in value)
    return value


def _freeze_facial_evidence(
    evidence: FacialAttributeEvidence | None,
) -> FacialAttributeEvidence | None:
    if evidence is None:
        return None
    return replace(
        evidence,
        value=_freeze_value(evidence.value),
        raw_measurements=_freeze_value(evidence.raw_measurements),
    )


def _freeze_appearance_profile(
    appearance: AppearanceProfile | None,
) -> AppearanceProfile | None:
    if appearance is None:
        return None
    return replace(
        appearance,
        face_shape_evidence=_freeze_facial_evidence(appearance.face_shape_evidence),
    )


def _clean_optional_str(value: Any) -> str | None:
    if isinstance(value, str):
        stripped = value.strip()
        return stripped if stripped else None
    return None


def _clean_optional_bool(value: Any) -> bool | None:
    return value if type(value) is bool else None


def _clean_optional_float(value: Any) -> float | None:
    if type(value) in (int, float) and isfinite(value):
        return float(value)
    return None


def _clean_optional_int(value: Any) -> int | None:
    return value if type(value) is int else None


def _clean_str_tuple(values: Any) -> tuple[str, ...] | None:
    """Preserve None (unset) vs () (explicitly cleared/empty) vs canonical tuple."""
    if values is None:
        return None
    if isinstance(values, (list, tuple, set, frozenset)):
        seen: set[str] = set()
        cleaned: list[str] = []
        for item in values:
            if isinstance(item, str):
                norm = item.strip().lower()
                if norm and norm not in seen:
                    seen.add(norm)
                    cleaned.append(norm)
        return tuple(cleaned)
    return None


def _clean_raw_str_tuple(values: Any) -> tuple[str, ...] | None:
    if values is None:
        return None
    if isinstance(values, (list, tuple, set, frozenset)):
        seen: set[str] = set()
        cleaned: list[str] = []
        for item in values:
            if isinstance(item, str):
                norm = item.strip()
                if norm and norm not in seen:
                    seen.add(norm)
                    cleaned.append(norm)
        return tuple(cleaned)
    return None


# ---------------------------------------------------------------------------
# Owner & Session Isolation
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class OwnerScope:
    """Authenticated owner identity vs guest/ephemeral session boundary."""

    is_authenticated: bool = False
    owner_id: str | None = None
    session_id: str | None = None
    request_id: str | None = None

    def __post_init__(self) -> None:
        if self.is_authenticated and not _clean_optional_str(self.owner_id):
            raise ValueError("Authenticated OwnerScope requires a non-empty owner_id")
        if not self.is_authenticated and self.owner_id is not None:
            raise ValueError("Guest OwnerScope must not carry an authenticated owner_id")

    @classmethod
    def guest(
        cls, *, session_id: str | None = None, request_id: str | None = None
    ) -> "OwnerScope":
        return cls(
            is_authenticated=False,
            owner_id=None,
            session_id=_clean_optional_str(session_id),
            request_id=_clean_optional_str(request_id),
        )

    @classmethod
    def authenticated(
        cls,
        owner_id: str,
        *,
        session_id: str | None = None,
        request_id: str | None = None,
    ) -> "OwnerScope":
        return cls(
            is_authenticated=True,
            owner_id=_clean_optional_str(owner_id),
            session_id=_clean_optional_str(session_id),
            request_id=_clean_optional_str(request_id),
        )


# ---------------------------------------------------------------------------
# Subject 1 — Understanding the Person (Personal Baseline & Appearance)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class FaceProfileSnapshot:
    """Existing supported facial observations and G1 manual descriptors."""

    face_shape: str | None = None
    forehead_height_category: str | None = None
    jawline_shape: str | None = None
    chin_shape: str | None = None
    cheekbone_prominence: str | None = None
    hairline_boundary_shape: str | None = None
    facial_profile_subjects: Mapping[str, Any] | None = None

    def __post_init__(self) -> None:
        if self.facial_profile_subjects is not None:
            object.__setattr__(
                self, "facial_profile_subjects", _freeze_value(self.facial_profile_subjects)
            )


@dataclass(frozen=True)
class HairProfileSnapshot:
    """Existing supported hair attributes (M1, E2A, G2)."""

    hair_type: str | None = None
    hair_density: str | None = None
    hair_texture: str | None = None
    hair_length_category: str | None = None
    hair_length_cm: float | None = None
    hair_color: str | None = None
    hairline_boundary_shape: str | None = None
    hair_coverage_pattern: str | None = None
    hair_growth_direction: str | None = None
    cowlick_present: bool | None = None
    current_hairstyle_id: str | None = None


@dataclass(frozen=True)
class BeardGroomingSnapshot:
    """Existing supported beard and grooming attributes (E2A, G2)."""

    beard_present: bool | None = None
    current_beard_style_id: str | None = None
    beard_density: str | None = None
    beard_length_category: str | None = None
    beard_length_cm: float | None = None
    beard_color: str | None = None
    beard_coverage_pattern: str | None = None
    beard_growth_direction: str | None = None


@dataclass(frozen=True)
class SkinProfileSnapshot:
    """Existing supported skin observations (M1, G3)."""

    skin_tone: str | None = None
    skin_undertone: str | None = None
    skin_surface_appearance: str | None = None
    skin_visible_texture: str | None = None
    skin_tone_evenness: str | None = None


@dataclass(frozen=True)
class BodyProfileSnapshot:
    """Existing supported body attributes, measurements, and proportions (M1, E3A, G3)."""

    body_type: str | None = None
    body_shape: str | None = None
    height_cm: float | None = None
    shoulder_width_cm: float | None = None
    chest_circumference_cm: float | None = None
    waist_circumference_cm: float | None = None
    hip_circumference_cm: float | None = None
    neck_circumference_cm: float | None = None
    upper_arm_circumference_cm: float | None = None
    thigh_circumference_cm: float | None = None
    inseam_cm: float | None = None
    arm_length_cm: float | None = None
    torso_length_cm: float | None = None
    foot_length_cm: float | None = None
    torso_leg_proportion: str | None = None
    shoulder_slope: str | None = None
    usual_posture_appearance: str | None = None
    body_proportions: Mapping[str, Any] | None = None

    def __post_init__(self) -> None:
        if self.body_proportions is not None:
            object.__setattr__(self, "body_proportions", _freeze_value(self.body_proportions))


@dataclass(frozen=True)
class AppearanceSnapshot:
    """Combined Subject 1 personal baseline and appearance snapshot."""

    display_name: str | None = None
    style_type: str | None = None
    source_run_id: str | None = None
    face: FaceProfileSnapshot = field(default_factory=FaceProfileSnapshot)
    hair: HairProfileSnapshot = field(default_factory=HairProfileSnapshot)
    beard: BeardGroomingSnapshot = field(default_factory=BeardGroomingSnapshot)
    skin: SkinProfileSnapshot = field(default_factory=SkinProfileSnapshot)
    body: BodyProfileSnapshot = field(default_factory=BodyProfileSnapshot)
    legacy_appearance: AppearanceProfile | None = None
    completeness: float | None = None

    def __post_init__(self) -> None:
        if self.legacy_appearance is not None:
            object.__setattr__(
                self,
                "legacy_appearance",
                _freeze_appearance_profile(self.legacy_appearance),
            )


# ---------------------------------------------------------------------------
# Subject 2 — Goals and Desired Change
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class StructuredGoalSnapshot:
    """Immutable view of one structured goal from `structured_goals.py`."""

    category: str
    goal_id: str | None = None
    target_subject: str | None = None
    desired_outcome: str | None = None
    priority: str | int | None = None
    target_date: str | None = None
    success_criteria: str | None = None
    status: str | None = None
    desired_changes: str | None = None
    preserve_characteristics: str | None = None
    acceptable_tradeoffs: str | None = None
    source: str | None = None
    created_at: str | None = None
    updated_at: str | None = None


@dataclass(frozen=True)
class GoalsSnapshot:
    """Existing appearance goals and structured goals (Subject 2)."""

    appearance_goals: str | None = None
    structured_goals: tuple[StructuredGoalSnapshot, ...] | None = None

    def __post_init__(self) -> None:
        if self.structured_goals is not None:
            object.__setattr__(self, "structured_goals", tuple(self.structured_goals))


# ---------------------------------------------------------------------------
# Subject 3 — Preferences and Style Identity
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class PreferencesSnapshot:
    """Explicit style identity, E5A, G4, and legacy look preferences (Subject 3)."""

    explicit_style_preferences: ExplicitStylePreferences = field(
        default_factory=ExplicitStylePreferences
    )
    preferred_patterns: tuple[str, ...] | None = None
    disliked_patterns: tuple[str, ...] | None = None
    preferred_garment_categories: tuple[str, ...] | None = None
    excluded_garment_categories: tuple[str, ...] | None = None
    style_type: str | None = None
    preferred_fits: tuple[str, ...] | None = None
    preferred_fits_by_category: Mapping[str, str] | None = None
    preferred_occasions: tuple[str, ...] | None = None
    excluded_look_ids: frozenset[str] = field(default_factory=frozenset)
    preferred_look_ids: frozenset[str] = field(default_factory=frozenset)
    dislikes_note: str | None = None
    appearance_boundaries: str | None = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "excluded_look_ids", frozenset(self.excluded_look_ids))
        object.__setattr__(self, "preferred_look_ids", frozenset(self.preferred_look_ids))
        if self.preferred_fits_by_category is not None:
            object.__setattr__(
                self,
                "preferred_fits_by_category",
                MappingProxyType(dict(self.preferred_fits_by_category)),
            )

    def to_hairstyle_preferences(self) -> HairstylePreferences:
        return HairstylePreferences(
            excludedLookIds=self.excluded_look_ids,
            preferredLookIds=self.preferred_look_ids,
        )


# ---------------------------------------------------------------------------
# Subject 4 — Lifestyle, Context and Constraints (Persistent vs Temporary)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class PersistentLifestyleContext:
    """Durable owner lifestyle, practical constraints, and wardrobe summary."""

    owner_context: OwnerContext = field(default_factory=OwnerContext)
    maintenance_preference: str | None = None
    practical_restrictions: str | None = None
    clothing_sizes: tuple[Mapping[str, Any], ...] | None = None
    wardrobe_item_ids: tuple[str, ...] | None = None
    wardrobe_item_count: int | None = None

    def __post_init__(self) -> None:
        if self.clothing_sizes is not None:
            object.__setattr__(self, "clothing_sizes", _freeze_value(self.clothing_sizes))
        if self.wardrobe_item_ids is not None:
            object.__setattr__(self, "wardrobe_item_ids", tuple(self.wardrobe_item_ids))


@dataclass(frozen=True)
class RequestContext:
    """Temporary, request-scoped occasion, event, weather, and budget overrides."""

    occasion: str | None = None
    activity: str | None = None
    weather: WeatherContext | None = None
    weather_freshness_timestamp: datetime | None = None
    dated_event_type: str | None = None
    dated_event_date: str | None = None
    dated_event_time: str | None = None
    request_budget_cap: float | None = None
    request_budget_currency: str | None = None
    request_styling_minutes: int | None = None
    dress_requirement_override: tuple[str, ...] | None = None
    request_timestamp: datetime | None = None
    answer_provenance: tuple[Mapping[str, Any], ...] = ()

    @classmethod
    def from_k13_projection(
        cls,
        projection: Mapping[str, Any],
        *,
        weather: WeatherContext | None = None,
        weather_freshness_timestamp: datetime | None = None,
        dated_event_type: str | None = None,
        dated_event_date: str | None = None,
        dated_event_time: str | None = None,
        dress_requirement_override: tuple[str, ...] | None = None,
        request_timestamp: datetime | None = None,
    ) -> RequestContext:
        """Build a request-scoped RequestContext from a K13 decision_request_context projection.

        Preserves temporary clarification answer provenance without mutating
        persistent customer preferences.
        """
        if not isinstance(projection, Mapping):
            raise ValueError("projection must be a mapping")
        raw_provenance = projection.get("answer_provenance", ())
        if raw_provenance is None:
            raw_provenance = ()
        if isinstance(raw_provenance, (str, bytes, Mapping)):
            raise ValueError("answer_provenance must be a sequence of provenance mappings")
        return cls(
            occasion=projection.get("occasion"),
            activity=projection.get("activity"),
            weather=weather,
            weather_freshness_timestamp=weather_freshness_timestamp,
            dated_event_type=dated_event_type,
            dated_event_date=dated_event_date,
            dated_event_time=dated_event_time,
            request_budget_cap=projection.get("request_budget_cap"),
            request_budget_currency=projection.get("request_budget_currency"),
            request_styling_minutes=projection.get("request_styling_minutes"),
            dress_requirement_override=dress_requirement_override,
            request_timestamp=request_timestamp,
            answer_provenance=tuple(raw_provenance),
        )

    def __post_init__(self) -> None:
        if self.occasion is not None:
            if not isinstance(self.occasion, str):
                raise ValueError("occasion must be a string or None")
            clean_occasion = self.occasion.strip()
            object.__setattr__(self, "occasion", clean_occasion or None)

        if self.activity is not None:
            if not isinstance(self.activity, str):
                raise ValueError("activity must be a string or None")
            clean_activity = (
                self.activity.strip().lower().replace("-", "_").replace(" ", "_")
            )
            object.__setattr__(self, "activity", clean_activity or None)

        if self.request_budget_cap is not None:
            if (
                isinstance(self.request_budget_cap, bool)
                or not isinstance(self.request_budget_cap, (int, float))
                or not isfinite(self.request_budget_cap)
                or self.request_budget_cap < 0
                or self.request_budget_cap > 1_000_000
            ):
                raise ValueError(
                    "request_budget_cap must be a finite number between 0 and 1000000"
                )
            object.__setattr__(self, "request_budget_cap", float(self.request_budget_cap))

        if self.request_budget_currency is not None:
            if not isinstance(self.request_budget_currency, str):
                raise ValueError("request_budget_currency must be a string or None")
            clean_currency = self.request_budget_currency.strip().upper()
            object.__setattr__(self, "request_budget_currency", clean_currency or None)

        if self.request_styling_minutes is not None:
            if (
                isinstance(self.request_styling_minutes, bool)
                or not isinstance(self.request_styling_minutes, int)
                or self.request_styling_minutes < 0
                or self.request_styling_minutes > 1440
            ):
                raise ValueError(
                    "request_styling_minutes must be an integer between 0 and 1440"
                )

        if self.dress_requirement_override is not None:
            if isinstance(self.dress_requirement_override, (str, bytes)):
                raise ValueError("dress_requirement_override must be a sequence of strings")
            normalized_dress: list[str] = []
            for item in self.dress_requirement_override:
                if not isinstance(item, str):
                    raise ValueError("dress_requirement_override entries must be strings")
                clean_item = item.strip().lower().replace("-", "_").replace(" ", "_")
                if clean_item:
                    normalized_dress.append(clean_item)
            object.__setattr__(
                self,
                "dress_requirement_override",
                tuple(sorted(dict.fromkeys(normalized_dress))),
            )

        if self.answer_provenance is None:
            object.__setattr__(self, "answer_provenance", ())
        else:
            if isinstance(self.answer_provenance, (str, bytes, Mapping)):
                raise ValueError("answer_provenance must be a sequence of provenance mappings")
            normalized_prov: list[Mapping[str, Any]] = []
            for entry in self.answer_provenance:
                if not isinstance(entry, Mapping):
                    raise ValueError("answer_provenance entries must be mappings")
                question_id = entry.get("question_id")
                source = entry.get("source")
                if not isinstance(question_id, str) or not question_id.strip():
                    raise ValueError("answer_provenance entries require a non-empty question_id")
                if not isinstance(source, str) or not source.strip():
                    raise ValueError("answer_provenance entries require a non-empty source")
                normalized_prov.append(MappingProxyType({
                    "question_id": question_id.strip(),
                    "value": entry.get("value"),
                    "source": source.strip(),
                }))
            object.__setattr__(self, "answer_provenance", tuple(normalized_prov))


# ---------------------------------------------------------------------------
# Subject 5 — Evidence, Confidence and Uncertainty
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class AttributeEvidenceSnapshot:
    """Immutable evidence record for a single attribute or observation."""

    attribute_key: str
    value: Any = None
    status: str = "unknown"
    source: str | None = None
    confidence: float | None = None
    observed_at: datetime | str | None = None
    confirmed_by_user: bool | None = None
    confirmed_at: datetime | str | None = None
    source_run_id: str | None = None
    evidence_quality: str | None = None
    is_stale: bool | None = None
    has_conflict: bool | None = None
    limitations: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        object.__setattr__(self, "value", _freeze_value(self.value))
        object.__setattr__(self, "limitations", tuple(self.limitations))


@dataclass(frozen=True)
class EvidenceSnapshot:
    """Preserved evidence, provenance, explicit corrections, and uncertainty (Subject 5)."""

    attribute_evidence: Mapping[str, AttributeEvidenceSnapshot] = field(
        default_factory=lambda: MappingProxyType({})
    )
    explicit_corrections: Mapping[str, Any] = field(
        default_factory=lambda: MappingProxyType({})
    )
    face_shape_evidence: FacialAttributeEvidence | None = None
    hair_beard_observations: HairBeardObservations | None = None
    skin_body_observations: SkinBodyObservations | None = None

    def __post_init__(self) -> None:
        object.__setattr__(
            self, "attribute_evidence", _freeze_value(self.attribute_evidence)
        )
        object.__setattr__(
            self, "explicit_corrections", _freeze_value(self.explicit_corrections)
        )
        if self.face_shape_evidence is not None:
            object.__setattr__(
                self,
                "face_shape_evidence",
                _freeze_facial_evidence(self.face_shape_evidence),
            )


# ---------------------------------------------------------------------------
# Subjects 6 & 7 — History, Corrections, and Behavioral Learning
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class HistoryAndLearningSnapshot:
    """Permitted history, saved looks, feedback signals, and learning controls (Subjects 6 & 7)."""

    attribute_history_enabled: bool = False
    attribute_history_records: tuple[Any, ...] | None = None
    saved_look_ids: tuple[str, ...] | None = None
    favorite_product_ids: tuple[str, ...] | None = None
    feedback_signals: tuple[Mapping[str, Any], ...] | None = None
    learning_controls: LearningControls = field(default_factory=LearningControls)
    style_profile_version: int | None = None

    def __post_init__(self) -> None:
        if not self.attribute_history_enabled:
            object.__setattr__(self, "attribute_history_records", None)
        elif self.attribute_history_records is not None:
            object.__setattr__(
                self,
                "attribute_history_records",
                _freeze_value(self.attribute_history_records),
            )
        if self.saved_look_ids is not None:
            object.__setattr__(self, "saved_look_ids", tuple(self.saved_look_ids))
        if self.favorite_product_ids is not None:
            object.__setattr__(
                self, "favorite_product_ids", tuple(self.favorite_product_ids)
            )
        if self.feedback_signals is not None:
            object.__setattr__(
                self, "feedback_signals", _freeze_value(self.feedback_signals)
            )


# ---------------------------------------------------------------------------
# Module 3 Knowledge Metadata Boundary
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class KnowledgeMetadataSnapshot:
    """Non-authoritative descriptive knowledge and catalog version metadata.

    This snapshot does NOT authorize customer guidance, relax published-only
    restrictions, or establish trusted production evidence. Production
    eligibility remains governed by `application/knowledge_gates.py` and
    `data/ffo/approval_receipts.py` (all K8-K14 gates remain dormant).
    """

    catalog_knowledge_version: str = ""
    ffo_version: str = FFO_VERSION
    corpus_digest: str | None = None
    published_only_enforced: bool = True
    customer_guidance_eligible: bool = False
    receipt_verified: bool = False

    def __post_init__(self) -> None:
        if self.customer_guidance_eligible and not self.receipt_verified:
            raise ValueError(
                "Context construction cannot mark customer_guidance_eligible=True "
                "without verified approval receipts"
            )
        if not self.published_only_enforced and not self.receipt_verified:
            raise ValueError(
                "Context construction cannot relax published_only_enforced "
                "without verified approval receipts"
            )


# ---------------------------------------------------------------------------
# Shared Typed DecisionContext (Module 4 — D1.1)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class DecisionContext:
    """Shared immutable Stage-1 decision input snapshot for Module 4."""

    owner: OwnerScope = field(default_factory=OwnerScope.guest)
    appearance: AppearanceSnapshot = field(default_factory=AppearanceSnapshot)
    goals: GoalsSnapshot = field(default_factory=GoalsSnapshot)
    preferences: PreferencesSnapshot = field(default_factory=PreferencesSnapshot)
    lifestyle: PersistentLifestyleContext = field(
        default_factory=PersistentLifestyleContext
    )
    request: RequestContext = field(default_factory=RequestContext)
    evidence: EvidenceSnapshot = field(default_factory=EvidenceSnapshot)
    history_learning: HistoryAndLearningSnapshot = field(
        default_factory=HistoryAndLearningSnapshot
    )
    knowledge: KnowledgeMetadataSnapshot = field(
        default_factory=KnowledgeMetadataSnapshot
    )

    @classmethod
    def guest(
        cls,
        *,
        session_id: str | None = None,
        request_id: str | None = None,
        request_context: RequestContext | None = None,
        knowledge: KnowledgeMetadataSnapshot | None = None,
    ) -> "DecisionContext":
        """Construct a minimal ephemeral guest DecisionContext with no owner data."""
        return cls(
            owner=OwnerScope.guest(session_id=session_id, request_id=request_id),
            request=request_context or RequestContext(),
            knowledge=knowledge or KnowledgeMetadataSnapshot(),
        )

    @classmethod
    def from_user_state(
        cls,
        *,
        is_authenticated: bool = False,
        owner_id: str | None = None,
        session_id: str | None = None,
        request_id: str | None = None,
        display_name: str | None = None,
        style_profile: Mapping[str, Any] | None = None,
        preferences: Mapping[str, Any] | None = None,
        facial_profile: Mapping[str, Any] | None = None,
        legacy_appearance: AppearanceProfile | None = None,
        completeness: float | None = None,
        excluded_look_ids: Sequence[str] | frozenset[str] = (),
        preferred_look_ids: Sequence[str] | frozenset[str] = (),
        saved_look_ids: Sequence[str] | None = None,
        favorite_product_ids: Sequence[str] | None = None,
        feedback_signals: Sequence[Mapping[str, Any]] | None = None,
        wardrobe_item_ids: Sequence[str] | None = None,
        wardrobe_item_count: int | None = None,
        clothing_sizes: Sequence[Mapping[str, Any]] | None = None,
        learning_controls: LearningControls | None = None,
        request_context: RequestContext | None = None,
        knowledge: KnowledgeMetadataSnapshot | None = None,
        attribute_history_enabled: bool = False,
        attribute_history_records: Sequence[Any] | None = None,
    ) -> "DecisionContext":
        """Assemble a pure immutable DecisionContext from existing User Model payloads."""
        owner = (
            OwnerScope.authenticated(
                owner_id or "", session_id=session_id, request_id=request_id
            )
            if is_authenticated
            else OwnerScope.guest(session_id=session_id, request_id=request_id)
        )

        sp = style_profile if isinstance(style_profile, Mapping) else {}
        prefs = preferences if isinstance(preferences, Mapping) else {}
        explicit_prefs_raw = (
            prefs.get("explicit_style_preferences")
            if isinstance(prefs.get("explicit_style_preferences"), Mapping)
            else {}
        )

        raw_face_shape = (
            legacy_appearance.faceShape
            if legacy_appearance is not None and legacy_appearance.faceShape
            else sp.get("face_shape")
        )
        face_shape = normalize_facial_shape(raw_face_shape)

        face = FaceProfileSnapshot(
            face_shape=face_shape,
            forehead_height_category=_clean_optional_str(
                sp.get("forehead_height_category")
            ),
            jawline_shape=_clean_optional_str(sp.get("jawline_shape")),
            chin_shape=_clean_optional_str(sp.get("chin_shape")),
            cheekbone_prominence=_clean_optional_str(sp.get("cheekbone_prominence")),
            hairline_boundary_shape=_clean_optional_str(
                sp.get("hairline_boundary_shape")
            ),
            facial_profile_subjects=(
                _freeze_value(facial_profile)
                if isinstance(facial_profile, Mapping)
                else None
            ),
        )

        hair = HairProfileSnapshot(
            hair_type=_clean_optional_str(sp.get("hair_type")),
            hair_density=_clean_optional_str(sp.get("hair_density")),
            hair_texture=_clean_optional_str(sp.get("hair_texture")),
            hair_length_category=_clean_optional_str(sp.get("hair_length_category")),
            hair_length_cm=_clean_optional_float(sp.get("hair_length_cm")),
            hair_color=_clean_optional_str(sp.get("hair_color")),
            hairline_boundary_shape=_clean_optional_str(
                sp.get("hairline_boundary_shape")
            ),
            hair_coverage_pattern=_clean_optional_str(sp.get("hair_coverage_pattern")),
            hair_growth_direction=_clean_optional_str(sp.get("hair_growth_direction")),
            cowlick_present=_clean_optional_bool(sp.get("cowlick_present")),
            current_hairstyle_id=_clean_optional_str(sp.get("current_hairstyle_id")),
        )

        beard = BeardGroomingSnapshot(
            beard_present=_clean_optional_bool(sp.get("beard_present")),
            current_beard_style_id=_clean_optional_str(sp.get("current_beard_style_id")),
            beard_density=_clean_optional_str(sp.get("beard_density")),
            beard_length_category=_clean_optional_str(sp.get("beard_length_category")),
            beard_length_cm=_clean_optional_float(sp.get("beard_length_cm")),
            beard_color=_clean_optional_str(sp.get("beard_color")),
            beard_coverage_pattern=_clean_optional_str(sp.get("beard_coverage_pattern")),
            beard_growth_direction=_clean_optional_str(sp.get("beard_growth_direction")),
        )

        skin = SkinProfileSnapshot(
            skin_tone=_clean_optional_str(
                (legacy_appearance.skinTone if legacy_appearance else None)
                or sp.get("skin_tone")
            ),
            skin_undertone=_clean_optional_str(sp.get("skin_undertone")),
            skin_surface_appearance=_clean_optional_str(
                sp.get("skin_surface_appearance")
            ),
            skin_visible_texture=_clean_optional_str(sp.get("skin_visible_texture")),
            skin_tone_evenness=_clean_optional_str(sp.get("skin_tone_evenness")),
        )

        derived_proportions = compute_body_proportions(dict(sp)) if sp else {}
        body = BodyProfileSnapshot(
            body_type=_clean_optional_str(
                (legacy_appearance.bodyType if legacy_appearance else None)
                or sp.get("body_type")
            ),
            body_shape=_clean_optional_str(sp.get("body_shape")),
            height_cm=_clean_optional_float(sp.get("height_cm")),
            shoulder_width_cm=_clean_optional_float(sp.get("shoulder_width_cm")),
            chest_circumference_cm=_clean_optional_float(
                sp.get("chest_circumference_cm")
            ),
            waist_circumference_cm=_clean_optional_float(
                sp.get("waist_circumference_cm")
            ),
            hip_circumference_cm=_clean_optional_float(sp.get("hip_circumference_cm")),
            neck_circumference_cm=_clean_optional_float(sp.get("neck_circumference_cm")),
            upper_arm_circumference_cm=_clean_optional_float(
                sp.get("upper_arm_circumference_cm")
            ),
            thigh_circumference_cm=_clean_optional_float(
                sp.get("thigh_circumference_cm")
            ),
            inseam_cm=_clean_optional_float(sp.get("inseam_cm")),
            arm_length_cm=_clean_optional_float(sp.get("arm_length_cm")),
            torso_length_cm=_clean_optional_float(sp.get("torso_length_cm")),
            foot_length_cm=_clean_optional_float(sp.get("foot_length_cm")),
            torso_leg_proportion=_clean_optional_str(sp.get("torso_leg_proportion")),
            shoulder_slope=_clean_optional_str(sp.get("shoulder_slope")),
            usual_posture_appearance=_clean_optional_str(
                sp.get("usual_posture_appearance")
            ),
            body_proportions=derived_proportions or None,
        )

        style_type = _clean_optional_str(
            (legacy_appearance.styleType if legacy_appearance else None)
            or sp.get("style_type")
        )
        source_run_id = _clean_optional_str(
            (legacy_appearance.sourceRunId if legacy_appearance else None)
            or sp.get("source_run_id")
        )

        appearance_snapshot = AppearanceSnapshot(
            display_name=_clean_optional_str(display_name),
            style_type=style_type,
            source_run_id=source_run_id,
            face=face,
            hair=hair,
            beard=beard,
            skin=skin,
            body=body,
            legacy_appearance=legacy_appearance,
            completeness=_clean_optional_float(completeness),
        )

        raw_goals = prefs.get("structured_goals")
        structured_goals: tuple[StructuredGoalSnapshot, ...] | None = None
        if isinstance(raw_goals, (list, tuple)):
            structured_goals = tuple(
                StructuredGoalSnapshot(
                    category=str(g.get("category", "other")),
                    goal_id=_clean_optional_str(g.get("goalId")),
                    target_subject=_clean_optional_str(g.get("targetSubject")),
                    desired_outcome=_clean_optional_str(g.get("desiredOutcome")),
                    priority=g.get("priority"),
                    target_date=_clean_optional_str(g.get("targetDate")),
                    success_criteria=_clean_optional_str(g.get("successCriteria")),
                    status=_clean_optional_str(g.get("status")),
                    desired_changes=_clean_optional_str(g.get("desiredChanges")),
                    preserve_characteristics=_clean_optional_str(
                        g.get("preserveCharacteristics")
                    ),
                    acceptable_tradeoffs=_clean_optional_str(
                        g.get("acceptableTradeoffs")
                    ),
                    source=_clean_optional_str(g.get("source")),
                    created_at=_clean_optional_str(g.get("createdAt")),
                    updated_at=_clean_optional_str(g.get("updatedAt")),
                )
                for g in raw_goals
                if isinstance(g, Mapping)
            )

        goals_snapshot = GoalsSnapshot(
            appearance_goals=_clean_optional_str(prefs.get("appearance_goals")),
            structured_goals=structured_goals,
        )

        explicit_style = ExplicitStylePreferences.from_preferences(prefs)
        raw_fits_by_cat = prefs.get("preferred_fits_by_category")
        fits_by_cat: dict[str, str] | None = None
        if isinstance(raw_fits_by_cat, Mapping):
            fits_by_cat = {
                str(k).strip().lower(): str(v).strip().lower()
                for k, v in raw_fits_by_cat.items()
                if isinstance(k, str) and k.strip() and isinstance(v, str) and v.strip()
            }
        preferences_snapshot = PreferencesSnapshot(
            explicit_style_preferences=explicit_style,
            preferred_patterns=explicit_style.preferred_patterns,
            disliked_patterns=explicit_style.disliked_patterns,
            preferred_garment_categories=explicit_style.preferred_garment_categories,
            excluded_garment_categories=explicit_style.excluded_garment_categories,
            style_type=style_type,
            preferred_fits=_clean_str_tuple(prefs.get("preferred_fits")),
            preferred_fits_by_category=fits_by_cat,
            preferred_occasions=_clean_str_tuple(prefs.get("preferred_occasions")),
            excluded_look_ids=frozenset(excluded_look_ids),
            preferred_look_ids=frozenset(preferred_look_ids),
            dislikes_note=_clean_optional_str(prefs.get("dislikes")),
            appearance_boundaries=_clean_optional_str(
                prefs.get("appearance_boundaries")
            ),
        )

        owner_ctx = OwnerContext.from_preferences(dict(prefs))
        frozen_sizes: tuple[Mapping[str, Any], ...] | None = None
        raw_sizes = (
            prefs.get("clothing_sizes")
            if isinstance(prefs.get("clothing_sizes"), (list, tuple))
            else sp.get("clothing_sizes")
        )
        if clothing_sizes is not None:
            frozen_sizes = tuple(_freeze_value(s) for s in clothing_sizes)
        elif isinstance(raw_sizes, (list, tuple)):
            frozen_sizes = tuple(
                _freeze_value(s)
                for s in raw_sizes
                if isinstance(s, Mapping)
            )

        lifestyle_snapshot = PersistentLifestyleContext(
            owner_context=owner_ctx,
            maintenance_preference=_clean_optional_str(
                prefs.get("maintenance_preference")
            ),
            practical_restrictions=_clean_optional_str(
                prefs.get("practical_restrictions")
            ),
            clothing_sizes=frozen_sizes,
            wardrobe_item_ids=_clean_raw_str_tuple(wardrobe_item_ids),
            wardrobe_item_count=(
                _clean_optional_int(wardrobe_item_count)
                if wardrobe_item_count is not None
                else (len(wardrobe_item_ids) if wardrobe_item_ids is not None else None)
            ),
        )

        raw_attr_ev = sp.get("attribute_evidence")
        ev_map: dict[str, AttributeEvidenceSnapshot] = {}
        corrections_map: dict[str, Any] = {}
        if isinstance(raw_attr_ev, Mapping):
            for key, raw_item in raw_attr_ev.items():
                if not isinstance(key, str) or not isinstance(raw_item, Mapping):
                    continue
                confirmed = _clean_optional_bool(raw_item.get("confirmed_by_user"))
                status = _clean_optional_str(raw_item.get("status")) or "unknown"
                ev_snap = AttributeEvidenceSnapshot(
                    attribute_key=key,
                    value=raw_item.get("value"),
                    status=status,
                    source=_clean_optional_str(raw_item.get("source")),
                    confidence=_clean_optional_float(raw_item.get("confidence")),
                    observed_at=raw_item.get("observed_at")
                    or raw_item.get("analysis_timestamp"),
                    confirmed_by_user=confirmed,
                    confirmed_at=raw_item.get("confirmed_at"),
                    source_run_id=_clean_optional_str(raw_item.get("source_run_id")),
                    evidence_quality=_clean_optional_str(
                        raw_item.get("evidence_quality")
                    ),
                    is_stale=_clean_optional_bool(raw_item.get("is_stale")),
                    has_conflict=_clean_optional_bool(raw_item.get("has_conflict")),
                    limitations=tuple(
                        str(lim)
                        for lim in (raw_item.get("limitations") or ())
                        if isinstance(lim, str)
                    ),
                )
                ev_map[key] = ev_snap
                is_correction = (
                    raw_item.get("entry_method") == "explicit_correction"
                    or raw_item.get("source") == "manual_correction"
                    or raw_item.get("event_kind") == "correction"
                )
                if is_correction:
                    corrections_map[key] = ev_snap.value

        evidence_snapshot = EvidenceSnapshot(
            attribute_evidence=MappingProxyType(ev_map),
            explicit_corrections=MappingProxyType(corrections_map),
            face_shape_evidence=(
                legacy_appearance.face_shape_evidence if legacy_appearance else None
            ),
            hair_beard_observations=(
                legacy_appearance.hair_beard_observations if legacy_appearance else None
            ),
            skin_body_observations=(
                legacy_appearance.skin_body_observations if legacy_appearance else None
            ),
        )

        effective_learning = (
            learning_controls
            if learning_controls is not None
            else LearningControls.from_preferences(dict(prefs))
        )
        history_learning = HistoryAndLearningSnapshot(
            attribute_history_enabled=attribute_history_enabled,
            attribute_history_records=(
                tuple(attribute_history_records)
                if attribute_history_enabled and attribute_history_records is not None
                else None
            ),
            saved_look_ids=_clean_raw_str_tuple(saved_look_ids),
            favorite_product_ids=_clean_raw_str_tuple(favorite_product_ids),
            feedback_signals=(
                tuple(_freeze_value(sig) for sig in feedback_signals)
                if feedback_signals is not None
                else None
            ),
            learning_controls=effective_learning,
            style_profile_version=_clean_optional_int(sp.get("version")),
        )

        return cls(
            owner=owner,
            appearance=appearance_snapshot,
            goals=goals_snapshot,
            preferences=preferences_snapshot,
            lifestyle=lifestyle_snapshot,
            request=request_context or RequestContext(),
            evidence=evidence_snapshot,
            history_learning=history_learning,
            knowledge=knowledge or KnowledgeMetadataSnapshot(),
        )

    @classmethod
    def from_legacy_context(
        cls,
        legacy: Any,
        *,
        owner: OwnerScope | None = None,
        ffo_version: str = FFO_VERSION,
    ) -> "DecisionContext":
        """Adapt an existing hairstyle or grooming `DecisionContext` into the shared contract."""
        appearance: AppearanceProfile = legacy.appearance
        prefs: HairstylePreferences = legacy.preferences
        face_shape = normalize_facial_shape(appearance.faceShape)
        return cls(
            owner=owner or OwnerScope.guest(),
            appearance=AppearanceSnapshot(
                style_type=_clean_optional_str(appearance.styleType),
                source_run_id=_clean_optional_str(appearance.sourceRunId),
                face=FaceProfileSnapshot(face_shape=face_shape),
                skin=SkinProfileSnapshot(
                    skin_tone=_clean_optional_str(appearance.skinTone)
                ),
                body=BodyProfileSnapshot(
                    body_type=_clean_optional_str(appearance.bodyType)
                ),
                legacy_appearance=appearance,
                completeness=_clean_optional_float(legacy.completeness),
            ),
            preferences=PreferencesSnapshot(
                style_type=_clean_optional_str(appearance.styleType),
                excluded_look_ids=prefs.excludedLookIds,
                preferred_look_ids=prefs.preferredLookIds,
            ),
            evidence=EvidenceSnapshot(
                face_shape_evidence=appearance.face_shape_evidence,
                hair_beard_observations=appearance.hair_beard_observations,
                skin_body_observations=appearance.skin_body_observations,
            ),
            knowledge=KnowledgeMetadataSnapshot(
                catalog_knowledge_version=str(getattr(legacy, "knowledge_version", "") or ""),
                ffo_version=ffo_version,
            ),
        )

    def to_hairstyle_context(self) -> "HairstyleDecisionContext":
        """Project into the legacy `analysis_rules.DecisionContext` without changing behavior."""
        from app.domain.services.analysis_rules import (
            DecisionContext as HairstyleDecisionContext,
            _completeness,
        )

        appearance = self._resolve_legacy_appearance()
        completeness = (
            self.appearance.completeness
            if self.appearance.completeness is not None
            else _completeness(appearance)
        )
        return HairstyleDecisionContext(
            appearance=appearance,
            preferences=self.preferences.to_hairstyle_preferences(),
            completeness=completeness,
            knowledge_version=self.knowledge.catalog_knowledge_version,
        )

    def to_grooming_context(self) -> "GroomingDecisionContext":
        """Project into the legacy `grooming_rules.DecisionContext` without changing behavior."""
        from app.domain.services.grooming_rules import (
            DecisionContext as GroomingDecisionContext,
            _completeness,
        )

        appearance = self._resolve_legacy_appearance()
        completeness = (
            self.appearance.completeness
            if self.appearance.completeness is not None
            else _completeness(appearance)
        )
        return GroomingDecisionContext(
            appearance=appearance,
            preferences=self.preferences.to_hairstyle_preferences(),
            completeness=completeness,
            knowledge_version=self.knowledge.catalog_knowledge_version,
        )

    def _resolve_legacy_appearance(self) -> AppearanceProfile:
        if self.appearance.legacy_appearance is not None:
            return self.appearance.legacy_appearance
        return AppearanceProfile(
            faceShape=self.appearance.face.face_shape or "",
            skinTone=self.appearance.skin.skin_tone or "",
            bodyType=self.appearance.body.body_type or "",
            styleType=self.appearance.style_type or "",
            sourceRunId=self.appearance.source_run_id or "",
            face_shape_evidence=self.evidence.face_shape_evidence,
            hair_beard_observations=self.evidence.hair_beard_observations,
            skin_body_observations=self.evidence.skin_body_observations,
        )
