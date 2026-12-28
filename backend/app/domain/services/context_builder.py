"""Pure-domain ContextBuilder and ResolutionTrace for Module 4 (D1.2).

Pure Python (BA-3: no FastAPI, no SQLAlchemy, no HTTP, no DB/repo I/O,
no environment reads, and no hidden wall-clock calls).

Assembles a resolved Stage-1 `DecisionContext` from already-supplied,
appropriately scoped User Model inputs, run-scoped observations, request
context, and non-authoritative knowledge metadata according to established
User Model policies.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field, replace
from datetime import date, datetime, timedelta, timezone
from types import MappingProxyType
from typing import Any

from app.domain.current_hair_beard import BEARD_DETAILS, CHOICES as HAIR_BEARD_CHOICES, manual_length
from app.domain.facial_profile import (
    FACIAL_SUBJECT_KEYS,
    FacialAttributeEvidence,
    SharedFacialProfile,
    normalize_facial_shape,
)
from app.domain.hair_beard_observations import HairBeardObservations
from app.domain.learning_controls import LearningControls
from app.domain.owner_context import OwnerContext
from app.domain.services.decision_context import (
    AppearanceSnapshot,
    AttributeEvidenceSnapshot,
    BeardGroomingSnapshot,
    BodyProfileSnapshot,
    DecisionContext,
    EvidenceSnapshot,
    FaceProfileSnapshot,
    GoalsSnapshot,
    HairProfileSnapshot,
    HistoryAndLearningSnapshot,
    KnowledgeMetadataSnapshot,
    OwnerScope,
    PersistentLifestyleContext,
    PreferencesSnapshot,
    RequestContext,
    SkinProfileSnapshot,
    StructuredGoalSnapshot,
    _clean_optional_bool,
    _clean_optional_float,
    _clean_optional_int,
    _clean_optional_str,
    _clean_raw_str_tuple,
    _clean_str_tuple,
    _freeze_value,
)
from app.domain.skin_body_observations import SkinBodyObservations
from app.domain.skin_body_profile import (
    CHOICES as SKIN_BODY_CHOICES,
    FIELDS as SKIN_BODY_FIELDS,
    MEASUREMENTS as BODY_MEASUREMENTS,
    body_proportions as compute_body_proportions,
    positive_cm,
)
from app.domain.style_preferences import ExplicitStylePreferences
from app.domain.style_scalars import _STYLE_SCALARS
from app.domain.value_objects import AppearanceProfile, WeatherContext


class OwnerIsolationError(ValueError):
    """Raised when guest scope receives persisted owner data or owner IDs mismatch."""


@dataclass(frozen=True)
class FieldResolutionTrace:
    """Structured resolution trace for one attribute or field group."""

    attribute_id: str
    selected_value: Any
    selected_source: str
    precedence_rule: str
    selection_reason: str
    status: str = "unknown"
    is_unknown: bool = False
    is_explicitly_cleared: bool = False
    has_conflict: bool = False
    is_stale: bool = False
    # False when an age policy applies but no timestamp exists: missing
    # timestamps are never evidence of freshness.
    freshness_known: bool = True
    alternate_value: Any = None
    alternate_source: str | None = None
    source_evidence: AttributeEvidenceSnapshot | None = None
    unresolved_policy: str | None = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "selected_value", _freeze_value(self.selected_value))
        object.__setattr__(self, "alternate_value", _freeze_value(self.alternate_value))


@dataclass(frozen=True)
class SignalResolutionOutcome:
    """Resolution outcome for one behavioral feedback signal under E7C."""

    signal: Mapping[str, Any]
    eligible: bool
    reason: str
    timestamp: datetime | None = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "signal", _freeze_value(self.signal))


@dataclass(frozen=True)
class ResolutionTrace:
    """Immutable structured resolution trace for D1.2 (suitable for D7/D8)."""

    fields: Mapping[str, FieldResolutionTrace] = field(
        default_factory=lambda: MappingProxyType({})
    )
    signal_outcomes: tuple[SignalResolutionOutcome, ...] = ()
    eligible_feedback_signals: tuple[Mapping[str, Any], ...] = ()
    excluded_feedback_signals: tuple[Mapping[str, Any], ...] = ()
    unresolved_policies: tuple[str, ...] = ()
    limitations: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        object.__setattr__(self, "fields", _freeze_value(self.fields))
        object.__setattr__(self, "signal_outcomes", tuple(self.signal_outcomes))
        object.__setattr__(
            self, "eligible_feedback_signals", _freeze_value(self.eligible_feedback_signals)
        )
        object.__setattr__(
            self, "excluded_feedback_signals", _freeze_value(self.excluded_feedback_signals)
        )
        object.__setattr__(self, "unresolved_policies", tuple(self.unresolved_policies))
        object.__setattr__(self, "limitations", tuple(self.limitations))


@dataclass(frozen=True)
class ContextBuildResult:
    """Combined output of `ContextBuilder.build`: shared `DecisionContext` + `ResolutionTrace`."""

    context: DecisionContext
    trace: ResolutionTrace


# ---------------------------------------------------------------------------
# Internal pure-domain helpers
# ---------------------------------------------------------------------------

_PROTECTED_SOURCES = frozenset({"user", "manual_correction"})

_HAIR_BEARD_WIRE_MAP: dict[str, str] = {
    "hair_type": "hairType",
    "hair_density": "hairDensity",
    "hair_texture": "hairTexture",
    "hair_length_category": "hairLengthCategory",
    "hair_length_cm": "hairLengthCm",
    "hair_color": "hairColor",
    "hairline_boundary_shape": "hairlineBoundaryShape",
    "hair_coverage_pattern": "hairCoveragePattern",
    "hair_growth_direction": "hairGrowthDirection",
    "cowlick_present": "cowlickPresent",
    "current_hairstyle_id": "currentHairstyleId",
    "beard_present": "beardPresent",
    "current_beard_style_id": "currentBeardStyleId",
    "beard_density": "beardDensity",
    "beard_length_category": "beardLengthCategory",
    "beard_length_cm": "beardLengthCm",
    "beard_color": "beardColor",
    "beard_coverage_pattern": "beardCoveragePattern",
    "beard_growth_direction": "beardGrowthDirection",
    "forehead_height_category": "foreheadHeightCategory",
    "jawline_shape": "jawlineShape",
    "chin_shape": "chinShape",
    "cheekbone_prominence": "cheekboneProminence",
}

_SKIN_BODY_WIRE_MAP: dict[str, str] = {
    "skin_tone": "skinTone",
    "skin_undertone": "skinUndertone",
    "skin_surface_appearance": "skinSurfaceAppearance",
    "skin_visible_texture": "skinVisibleTexture",
    "skin_tone_evenness": "skinToneEvenness",
    "body_type": "bodyType",
    "body_shape": "bodyShape",
    "torso_leg_proportion": "torsoLegProportion",
    "shoulder_slope": "shoulderSlope",
    "usual_posture_appearance": "usualPostureAppearance",
}
_BODY_MEASUREMENT_WIRE_MAP: dict[str, str] = {
    db_key: wire_key for wire_key, db_key in SKIN_BODY_FIELDS.items() if db_key in BODY_MEASUREMENTS
}


def _parse_iso_datetime(value: Any) -> datetime | None:
    if isinstance(value, datetime):
        return value if value.utcoffset() is not None else value.replace(tzinfo=timezone.utc)
    if isinstance(value, str) and value.strip():
        try:
            parsed = datetime.fromisoformat(value.strip())
            if parsed.utcoffset() is None:
                return None
            return parsed.astimezone(timezone.utc)
        except ValueError:
            return None
    return None


def _parse_aware_datetime(value: Any) -> datetime | None:
    """Parse strictly timezone-aware datetime (for E7C cutoff checks)."""
    if isinstance(value, datetime):
        return value.astimezone(timezone.utc) if value.utcoffset() is not None else None
    if isinstance(value, str) and value.strip():
        try:
            parsed = datetime.fromisoformat(value.strip())
            return parsed.astimezone(timezone.utc) if parsed.utcoffset() is not None else None
        except ValueError:
            return None
    return None


def _is_user_protected(meta: Mapping[str, Any] | None) -> bool:
    if not isinstance(meta, Mapping):
        return False
    return (
        meta.get("confirmed_by_user") is True
        or meta.get("source") in _PROTECTED_SOURCES
        or meta.get("entry_method") == "explicit_correction"
    )


def _is_explicit_correction(meta: Mapping[str, Any] | None) -> bool:
    if not isinstance(meta, Mapping):
        return False
    return (
        meta.get("entry_method") == "explicit_correction"
        or meta.get("source") == "manual_correction"
        or meta.get("event_kind") == "correction"
    )


def _normalize_appearance_attr(key: str, raw: Any) -> Any:
    if raw is None:
        return None
    if key == "face_shape":
        return normalize_facial_shape(raw)
    if key in ("beard_present", "cowlick_present"):
        return raw if type(raw) is bool else None
    if key in ("hair_length_cm", "beard_length_cm"):
        wire = _HAIR_BEARD_WIRE_MAP[key]
        return manual_length(wire, raw)
    if key in BODY_MEASUREMENTS:
        return positive_cm(raw)
    if key in _STYLE_SCALARS:
        scalar = _STYLE_SCALARS[key]
        if not isinstance(raw, str) or not raw.strip():
            return None
        norm = raw.strip().lower()
        norm = scalar.aliases.get(norm, norm)
        return norm if scalar.choices is None or norm in scalar.choices else None
    if key in _HAIR_BEARD_WIRE_MAP:
        wire = _HAIR_BEARD_WIRE_MAP[key]
        if wire in HAIR_BEARD_CHOICES:
            return raw if isinstance(raw, str) and raw in HAIR_BEARD_CHOICES[wire] else None
        return _clean_optional_str(raw)
    if key in _SKIN_BODY_WIRE_MAP:
        wire = _SKIN_BODY_WIRE_MAP[key]
        if wire in SKIN_BODY_CHOICES:
            return raw if isinstance(raw, str) and raw in SKIN_BODY_CHOICES[wire] else None
        return _clean_optional_str(raw)
    return _clean_optional_str(raw)


def _freshness_known(
    snapshot: AttributeEvidenceSnapshot | None, max_age_days: int
) -> bool:
    """Missing timestamps under an age policy mean unknown, never fresh."""
    if snapshot is None or max_age_days <= 0:
        return True
    return snapshot.is_stale is not None


def _to_evidence_snapshot(
    key: str,
    raw: Mapping[str, Any],
    *,
    evaluation_time: datetime | None = None,
    max_age_days: int = 0,
) -> AttributeEvidenceSnapshot:
    confirmed = _clean_optional_bool(raw.get("confirmed_by_user"))
    status = _clean_optional_str(raw.get("status")) or "unknown"
    observed_raw = raw.get("observed_at") or raw.get("analysis_timestamp")
    explicit_stale = _clean_optional_bool(raw.get("is_stale"))
    is_stale = explicit_stale
    if status == "outdated":
        is_stale = True
    elif (
        is_stale is None
        and evaluation_time is not None
        and max_age_days > 0
        and confirmed is not True
    ):
        ts = _parse_iso_datetime(raw.get("capture_timestamp")) or _parse_iso_datetime(observed_raw)
        if ts is not None:
            eval_utc = (
                evaluation_time.astimezone(timezone.utc)
                if evaluation_time.utcoffset() is not None
                else evaluation_time.replace(tzinfo=timezone.utc)
            )
            is_stale = (eval_utc - ts) > timedelta(days=max_age_days)

    return AttributeEvidenceSnapshot(
        attribute_key=key,
        value=raw.get("value"),
        status=status,
        source=_clean_optional_str(raw.get("source")),
        confidence=_clean_optional_float(raw.get("confidence")),
        observed_at=observed_raw,
        confirmed_by_user=confirmed,
        confirmed_at=raw.get("confirmed_at"),
        source_run_id=_clean_optional_str(raw.get("source_run_id")),
        evidence_quality=_clean_optional_str(raw.get("evidence_quality")),
        is_stale=is_stale,
        has_conflict=_clean_optional_bool(raw.get("has_conflict")),
        limitations=tuple(
            str(lim) for lim in (raw.get("limitations") or ()) if isinstance(lim, str)
        ),
    )


def _extract_owner_id(mapping: Mapping[str, Any] | None) -> str | None:
    if not isinstance(mapping, Mapping):
        return None
    for key in ("owner_id", "user_id", "ownerId", "userId"):
        val = _clean_optional_str(mapping.get(key))
        if val is not None:
            return val
    return None


def _validate_owner_isolation(
    *,
    owner: OwnerScope,
    style_profile: Mapping[str, Any] | None,
    preferences: Mapping[str, Any] | None,
    facial_profile: Mapping[str, Any] | None,
    saved_look_ids: Sequence[str] | None,
    favorite_product_ids: Sequence[str] | None,
    wardrobe_item_ids: Sequence[str] | None,
    wardrobe_item_count: int | None,
    feedback_signals: Sequence[Mapping[str, Any]] | None,
    attribute_history_records: Sequence[Any] | None,
) -> None:
    """Enforce guest isolation and owner-ID consistency across supplied inputs."""
    if not owner.is_authenticated:
        if (
            saved_look_ids is not None
            or favorite_product_ids is not None
            or wardrobe_item_ids is not None
            or wardrobe_item_count is not None
            or attribute_history_records is not None
        ):
            raise OwnerIsolationError(
                "Guest OwnerScope cannot receive persisted owner-specific records"
            )
        if isinstance(style_profile, Mapping) and (
            style_profile.get("version") is not None or _extract_owner_id(style_profile) is not None
        ):
            raise OwnerIsolationError(
                "Guest OwnerScope cannot receive persisted owner style_profile"
            )
        if isinstance(preferences, Mapping) and _extract_owner_id(preferences) is not None:
            raise OwnerIsolationError(
                "Guest OwnerScope cannot receive owner-bound preferences"
            )
        return

    for label, container in (
        ("style_profile", style_profile),
        ("preferences", preferences),
        ("facial_profile", facial_profile),
    ):
        found_id = _extract_owner_id(container)
        if found_id is not None and found_id != owner.owner_id:
            raise OwnerIsolationError(
                f"Owner mismatch in {label}: expected {owner.owner_id}, got {found_id}"
            )
    if feedback_signals is not None:
        for idx, sig in enumerate(feedback_signals):
            if isinstance(sig, Mapping):
                found_id = _extract_owner_id(sig)
                if found_id is not None and found_id != owner.owner_id:
                    raise OwnerIsolationError(
                        f"Owner mismatch in feedback_signals[{idx}]: expected {owner.owner_id}, got {found_id}"
                    )


# ---------------------------------------------------------------------------
# Pure-Domain ContextBuilder (Module 4 — D1.2)
# ---------------------------------------------------------------------------


class ContextBuilder:
    """Pure-domain Stage-1 information resolver producing `DecisionContext` + `ResolutionTrace`."""

    @classmethod
    def build_context(
        cls,
        **kwargs: Any,
    ) -> DecisionContext:
        """Convenience wrapper returning only the resolved `DecisionContext`."""
        return cls.build(**kwargs).context

    @classmethod
    def build(
        cls,
        *,
        owner: OwnerScope | None = None,
        display_name: str | None = None,
        style_profile: Mapping[str, Any] | None = None,
        preferences: Mapping[str, Any] | None = None,
        facial_profile: Mapping[str, Any] | None = None,
        observations: Mapping[str, Any] | None = None,
        hair_beard_observations: HairBeardObservations | None = None,
        skin_body_observations: SkinBodyObservations | None = None,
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
        evaluation_time: datetime | None = None,
        appearance_max_age_days: int = 0,
        weather_max_age_seconds: int | None = None,
    ) -> ContextBuildResult:
        resolved_owner = owner or OwnerScope.guest()
        _validate_owner_isolation(
            owner=resolved_owner,
            style_profile=style_profile,
            preferences=preferences,
            facial_profile=facial_profile,
            saved_look_ids=saved_look_ids,
            favorite_product_ids=favorite_product_ids,
            wardrobe_item_ids=wardrobe_item_ids,
            wardrobe_item_count=wardrobe_item_count,
            feedback_signals=feedback_signals,
            attribute_history_records=attribute_history_records,
        )

        from app.domain.privacy_controls import PrivacyControls
        if not PrivacyControls.from_preferences(preferences or {}).allows_shared_context:
            style_profile = None
            facial_profile = None
            completeness = None
            saved_look_ids = None
            favorite_product_ids = None
            feedback_signals = None
            clothing_sizes = None
            attribute_history_records = None
            preferred_look_ids = ()
            excluded_look_ids = ()
            learning_controls = LearningControls(enabled=False)
            preferences = {}
        sp = style_profile if isinstance(style_profile, Mapping) else {}
        prefs = preferences if isinstance(preferences, Mapping) else {}
        raw_fp = facial_profile if isinstance(facial_profile, Mapping) else sp.get("facial_profile")
        shared_fp = SharedFacialProfile.from_dict(dict(raw_fp)) if isinstance(raw_fp, Mapping) else SharedFacialProfile()

        trace_fields: dict[str, FieldResolutionTrace] = {}
        unresolved_policies: list[str] = []
        limitations: list[str] = []

        # Collect run-scoped observations from explicit dict + typed VOs
        obs_by_key: dict[str, FacialAttributeEvidence] = {}
        if isinstance(observations, Mapping):
            for obs_key, obs_val in observations.items():
                if isinstance(obs_val, FacialAttributeEvidence):
                    obs_by_key[obs_key] = obs_val
                elif isinstance(obs_val, Mapping):
                    obs_by_key[obs_key] = FacialAttributeEvidence.from_dict(dict(obs_val))

        run_id = _clean_optional_str(
            (legacy_appearance.sourceRunId if legacy_appearance else None) or sp.get("source_run_id")
        )
        effective_hb_obs = hair_beard_observations or (
            legacy_appearance.hair_beard_observations if legacy_appearance else None
        )
        if effective_hb_obs is not None:
            for wire_key, raw_ev in effective_hb_obs.to_wire(run_id or "").items():
                obs_by_key.setdefault(wire_key, FacialAttributeEvidence.from_dict(raw_ev))

        effective_sb_obs = skin_body_observations or (
            legacy_appearance.skin_body_observations if legacy_appearance else None
        )
        if effective_sb_obs is not None:
            for wire_key, raw_ev in effective_sb_obs.to_wire(run_id or "").items():
                obs_by_key.setdefault(wire_key, FacialAttributeEvidence.from_dict(raw_ev))

        # Collect stored attribute_evidence + _provenance_<key>
        raw_attr_ev = sp.get("attribute_evidence")
        ev_map: dict[str, AttributeEvidenceSnapshot] = {}
        corrections_map: dict[str, Any] = {}
        if isinstance(raw_attr_ev, Mapping):
            for key, raw_item in raw_attr_ev.items():
                if isinstance(key, str) and isinstance(raw_item, Mapping):
                    snap = _to_evidence_snapshot(
                        key, raw_item, evaluation_time=evaluation_time, max_age_days=appearance_max_age_days
                    )
                    ev_map[key] = snap
                    if _is_explicit_correction(raw_item):
                        corrections_map[key] = snap.value

        def resolve_attr(
            key: str,
            *,
            wire: str | None = None,
            legacy_val: Any = None,
            precedence_rule: str = "user_protected_over_stored_over_usable_observation",
        ) -> Any:
            stored_norm = _normalize_appearance_attr(key, sp.get(key))
            if stored_norm is None and legacy_val is not None:
                stored_norm = _normalize_appearance_attr(key, legacy_val)

            prov_raw = sp.get(f"_provenance_{key}")
            if not isinstance(prov_raw, Mapping) or _normalize_appearance_attr(key, prov_raw.get("value")) != stored_norm:
                prov_raw = None

            ev_snap = ev_map.get(key)
            if ev_snap is None and prov_raw is not None:
                ev_snap = _to_evidence_snapshot(
                    key, prov_raw, evaluation_time=evaluation_time, max_age_days=appearance_max_age_days
                )
                ev_map[key] = ev_snap
                if _is_explicit_correction(prov_raw):
                    corrections_map[key] = ev_snap.value

            obs_ev = obs_by_key.get(key) or (obs_by_key.get(wire) if wire else None)
            obs_norm = (
                _normalize_appearance_attr(key, obs_ev.value)
                if obs_ev is not None and obs_ev.is_usable()
                else None
            )

            protected = (
                _is_user_protected(prov_raw)
                or (
                    ev_snap is not None
                    and (ev_snap.confirmed_by_user is True or ev_snap.source in _PROTECTED_SOURCES)
                )
            )

            selected = None
            selected_source = "none"
            reason = "missing"
            status = "unknown"
            has_conflict = bool(ev_snap.has_conflict) if ev_snap and ev_snap.has_conflict is not None else False
            is_stale = bool(ev_snap.is_stale) if ev_snap and ev_snap.is_stale is not None else False
            alt_val = None
            alt_src = None

            if stored_norm is not None:
                selected = stored_norm
                selected_source = (
                    (ev_snap.source if ev_snap and ev_snap.source else None)
                    or ("user" if protected else "style_profile")
                )
                status = (
                    "confirmed"
                    if (ev_snap and ev_snap.confirmed_by_user is True)
                    else (ev_snap.status if ev_snap and ev_snap.status != "unknown" else ("manual" if protected else "stored"))
                )
                reason = "user_protected_preserved" if protected else "stored_profile_preserved"
                if obs_norm is not None and obs_norm != stored_norm:
                    has_conflict = True
                    alt_val = obs_norm
                    alt_src = obs_ev.source if obs_ev else "observation"
                    if ev_snap is not None:
                        ev_map[key] = replace(ev_snap, has_conflict=True)
            elif obs_norm is not None and obs_ev is not None:
                selected = obs_norm
                selected_source = obs_ev.source
                status = obs_ev.status  # never auto-confirmed
                reason = "usable_observation_selected_unconfirmed"
                obs_snap = _to_evidence_snapshot(
                    key, obs_ev.to_dict(), evaluation_time=evaluation_time, max_age_days=appearance_max_age_days
                )
                is_stale = bool(obs_snap.is_stale)
                ev_map[key] = obs_snap
            elif obs_ev is not None and obs_ev.status in ("outdated", "insufficient_evidence"):
                status = obs_ev.status
                reason = f"observation_{obs_ev.status}"
                is_stale = obs_ev.status == "outdated"

            trace_fields[key] = FieldResolutionTrace(
                attribute_id=key,
                selected_value=selected,
                selected_source=selected_source,
                precedence_rule=precedence_rule,
                selection_reason=reason,
                status=status,
                is_unknown=selected is None,
                has_conflict=has_conflict,
                is_stale=is_stale,
                freshness_known=_freshness_known(
                    ev_map.get(key) or ev_snap, appearance_max_age_days
                ),
                alternate_value=alt_val,
                alternate_source=alt_src,
                source_evidence=ev_map.get(key),
            )
            return selected

        # Face shape uses FacialProfileService precedence
        face_shape = cls._resolve_face_shape(
            sp=sp,
            shared_fp=shared_fp,
            obs_ev=obs_by_key.get("face_shape") or obs_by_key.get("faceShape"),
            legacy_appearance=legacy_appearance,
            ev_map=ev_map,
            corrections_map=corrections_map,
            trace_fields=trace_fields,
            evaluation_time=evaluation_time,
            max_age_days=appearance_max_age_days,
        )

        face = FaceProfileSnapshot(
            face_shape=face_shape,
            forehead_height_category=resolve_attr("forehead_height_category", wire="foreheadHeightCategory"),
            jawline_shape=resolve_attr("jawline_shape", wire="jawlineShape"),
            chin_shape=resolve_attr("chin_shape", wire="chinShape"),
            cheekbone_prominence=resolve_attr("cheekbone_prominence", wire="cheekboneProminence"),
            hairline_boundary_shape=resolve_attr("hairline_boundary_shape", wire="hairlineBoundaryShape"),
            facial_profile_subjects=(
                _freeze_value(dict(raw_fp)) if isinstance(raw_fp, Mapping) else None
            ),
        )

        hair = HairProfileSnapshot(
            hair_type=resolve_attr("hair_type", wire="hairType"),
            hair_density=resolve_attr("hair_density", wire="hairDensity"),
            hair_texture=resolve_attr("hair_texture", wire="hairTexture"),
            hair_length_category=resolve_attr("hair_length_category", wire="hairLengthCategory"),
            hair_length_cm=resolve_attr("hair_length_cm", wire="hairLengthCm"),
            hair_color=resolve_attr("hair_color", wire="hairColor"),
            hairline_boundary_shape=face.hairline_boundary_shape,
            hair_coverage_pattern=resolve_attr("hair_coverage_pattern", wire="hairCoveragePattern"),
            hair_growth_direction=resolve_attr("hair_growth_direction", wire="hairGrowthDirection"),
            cowlick_present=resolve_attr("cowlick_present", wire="cowlickPresent"),
            current_hairstyle_id=resolve_attr("current_hairstyle_id", wire="currentHairstyleId"),
        )

        beard_present = resolve_attr("beard_present", wire="beardPresent")
        if beard_present is False:
            # Atomic clear rule from current_hair_beard.py
            for detail_key in BEARD_DETAILS:
                trace_fields[detail_key] = FieldResolutionTrace(
                    attribute_id=detail_key,
                    selected_value=None,
                    selected_source="none",
                    precedence_rule="beard_present_false_atomic_clear",
                    selection_reason="cleared_because_beard_present_is_false",
                    status="cleared",
                    is_unknown=False,
                    is_explicitly_cleared=True,
                )
            beard = BeardGroomingSnapshot(beard_present=False)
        else:
            beard = BeardGroomingSnapshot(
                beard_present=beard_present,
                current_beard_style_id=resolve_attr("current_beard_style_id", wire="currentBeardStyleId"),
                beard_density=resolve_attr("beard_density", wire="beardDensity"),
                beard_length_category=resolve_attr("beard_length_category", wire="beardLengthCategory"),
                beard_length_cm=resolve_attr("beard_length_cm", wire="beardLengthCm"),
                beard_color=resolve_attr("beard_color", wire="beardColor"),
                beard_coverage_pattern=resolve_attr("beard_coverage_pattern", wire="beardCoveragePattern"),
                beard_growth_direction=resolve_attr("beard_growth_direction", wire="beardGrowthDirection"),
            )

        skin = SkinProfileSnapshot(
            skin_tone=resolve_attr(
                "skin_tone",
                wire="skinTone",
                legacy_val=legacy_appearance.skinTone if legacy_appearance else None,
            ),
            skin_undertone=resolve_attr("skin_undertone", wire="skinUndertone"),
            skin_surface_appearance=resolve_attr("skin_surface_appearance", wire="skinSurfaceAppearance"),
            skin_visible_texture=resolve_attr("skin_visible_texture", wire="skinVisibleTexture"),
            skin_tone_evenness=resolve_attr("skin_tone_evenness", wire="skinToneEvenness"),
        )

        resolved_body_measurements = {
            m_key: resolve_attr(m_key, wire=_BODY_MEASUREMENT_WIRE_MAP.get(m_key))
            for m_key in sorted(BODY_MEASUREMENTS)
        }
        derived_proportions = compute_body_proportions(resolved_body_measurements)
        body = BodyProfileSnapshot(
            body_type=resolve_attr(
                "body_type",
                wire="bodyType",
                legacy_val=legacy_appearance.bodyType if legacy_appearance else None,
            ),
            body_shape=resolve_attr("body_shape", wire="bodyShape"),
            height_cm=resolved_body_measurements["height_cm"],
            shoulder_width_cm=resolved_body_measurements["shoulder_width_cm"],
            chest_circumference_cm=resolved_body_measurements["chest_circumference_cm"],
            waist_circumference_cm=resolved_body_measurements["waist_circumference_cm"],
            hip_circumference_cm=resolved_body_measurements["hip_circumference_cm"],
            neck_circumference_cm=resolved_body_measurements["neck_circumference_cm"],
            upper_arm_circumference_cm=resolved_body_measurements["upper_arm_circumference_cm"],
            thigh_circumference_cm=resolved_body_measurements["thigh_circumference_cm"],
            inseam_cm=resolved_body_measurements["inseam_cm"],
            arm_length_cm=resolved_body_measurements["arm_length_cm"],
            torso_length_cm=resolved_body_measurements["torso_length_cm"],
            foot_length_cm=resolved_body_measurements["foot_length_cm"],
            torso_leg_proportion=resolve_attr("torso_leg_proportion", wire="torsoLegProportion"),
            shoulder_slope=resolve_attr("shoulder_slope", wire="shoulderSlope"),
            usual_posture_appearance=resolve_attr("usual_posture_appearance", wire="usualPostureAppearance"),
            body_proportions=derived_proportions or None,
        )

        style_type = resolve_attr(
            "style_type",
            wire="styleType",
            legacy_val=legacy_appearance.styleType if legacy_appearance else None,
        )
        appearance_snapshot = AppearanceSnapshot(
            display_name=_clean_optional_str(display_name),
            style_type=style_type,
            source_run_id=run_id,
            face=face,
            hair=hair,
            beard=beard,
            skin=skin,
            body=body,
            legacy_appearance=legacy_appearance,
            completeness=_clean_optional_float(completeness),
        )

        # Subject 2: Goals (POL-15 remains inactive)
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
                    preserve_characteristics=_clean_optional_str(g.get("preserveCharacteristics")),
                    acceptable_tradeoffs=_clean_optional_str(g.get("acceptableTradeoffs")),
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
        goals_cleared = goals_snapshot.appearance_goals is None and goals_snapshot.structured_goals == ()
        goals_has_explicit = bool(goals_snapshot.appearance_goals or goals_snapshot.structured_goals)
        if goals_snapshot.appearance_goals is not None or goals_snapshot.structured_goals is not None:
            unresolved_policies.append("POL-15")
        selected_goal_value: Any = goals_snapshot.appearance_goals
        if selected_goal_value is None and goals_snapshot.structured_goals:
            selected_goal_value = tuple(
                g.desired_outcome or g.category for g in goals_snapshot.structured_goals
            )
        trace_fields["goals"] = FieldResolutionTrace(
            attribute_id="goals",
            selected_value=selected_goal_value,
            selected_source="preferences" if goals_snapshot.appearance_goals or goals_snapshot.structured_goals is not None else "none",
            precedence_rule="owner_authored_preserved_without_ranking_promotion",
            selection_reason="explicitly_cleared" if goals_cleared else ("explicit_goals_preserved" if goals_has_explicit else "unset"),
            status="cleared" if goals_cleared else ("explicit" if goals_has_explicit else "unknown"),
            is_unknown=goals_snapshot.appearance_goals is None and goals_snapshot.structured_goals is None,
            is_explicitly_cleared=goals_cleared,
            unresolved_policy="POL-15" if (goals_snapshot.appearance_goals or goals_snapshot.structured_goals) else None,
        )

        # Subject 3: Preferences (E5A + G4, POL-19 inactive)
        explicit_prefs_raw = (
            prefs.get("explicit_style_preferences")
            if isinstance(prefs.get("explicit_style_preferences"), Mapping)
            else {}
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
            appearance_boundaries=_clean_optional_str(prefs.get("appearance_boundaries")),
        )
        for g4_name, g4_val in (
            ("preferred_patterns", preferences_snapshot.preferred_patterns),
            ("disliked_patterns", preferences_snapshot.disliked_patterns),
            ("preferred_garment_categories", preferences_snapshot.preferred_garment_categories),
            ("excluded_garment_categories", preferences_snapshot.excluded_garment_categories),
            ("appearance_boundaries", preferences_snapshot.appearance_boundaries),
        ):
            if g4_val is not None:
                if "POL-19" not in unresolved_policies:
                    unresolved_policies.append("POL-19")
            trace_fields[g4_name] = FieldResolutionTrace(
                attribute_id=g4_name,
                selected_value=g4_val,
                selected_source="explicit_preferences" if g4_val is not None else "none",
                precedence_rule="explicit_clear_empty_tuple_vs_none_unset",
                selection_reason="explicitly_cleared" if g4_val == () else ("explicit_value" if g4_val is not None else "unset"),
                status="cleared" if g4_val == () else ("explicit" if g4_val is not None else "unknown"),
                is_unknown=g4_val is None,
                is_explicitly_cleared=g4_val == (),
                unresolved_policy="POL-19" if g4_val is not None else None,
            )

        # Subject 4: Persistent lifestyle & Temporary request context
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
                _freeze_value(s) for s in raw_sizes if isinstance(s, Mapping)
            )
        lifestyle_snapshot = PersistentLifestyleContext(
            owner_context=owner_ctx,
            maintenance_preference=_clean_optional_str(prefs.get("maintenance_preference")),
            practical_restrictions=_clean_optional_str(prefs.get("practical_restrictions")),
            clothing_sizes=frozen_sizes,
            wardrobe_item_ids=_clean_raw_str_tuple(wardrobe_item_ids),
            wardrobe_item_count=(
                _clean_optional_int(wardrobe_item_count)
                if wardrobe_item_count is not None
                else (len(wardrobe_item_ids) if wardrobe_item_ids is not None else None)
            ),
        )
        for ls_name, ls_val, ls_pol in (
            ("lifestyle.daily_routine", owner_ctx.daily_routine, "POL-17"),
            ("lifestyle.work_environment", owner_ctx.work_environment, "POL-17"),
            ("lifestyle.regular_activities", owner_ctx.regular_activities, "POL-17"),
            ("lifestyle.comfort_requirements", owner_ctx.comfort_requirements, "POL-17"),
            ("lifestyle.dress_requirements", owner_ctx.dress_requirements, "POL-17"),
            ("lifestyle.lifestyle_note", owner_ctx.lifestyle_note, "POL-17"),
            ("practical.min_budget", owner_ctx.min_budget, "POL-09"),
            ("practical.max_budget", owner_ctx.max_budget, "POL-09"),
            ("practical.budget_currency", owner_ctx.budget_currency, "POL-09"),
            ("practical.daily_styling_minutes", owner_ctx.daily_styling_minutes, "POL-17"),
            ("practical.weekly_maintenance_minutes", owner_ctx.weekly_maintenance_minutes, "POL-17"),
            ("practical.practical_restrictions", lifestyle_snapshot.practical_restrictions, "POL-17"),
            ("practical.maintenance_preference", lifestyle_snapshot.maintenance_preference, "POL-17"),
        ):
            is_cleared = ls_val == ()
            is_set = ls_val is not None and not is_cleared
            if is_set and ls_pol not in unresolved_policies:
                unresolved_policies.append(ls_pol)
            trace_fields[ls_name] = FieldResolutionTrace(
                attribute_id=ls_name,
                selected_value=ls_val,
                selected_source="preferences" if ls_val is not None else "none",
                precedence_rule="explicit_clear_empty_tuple_vs_none_unset",
                selection_reason="explicitly_cleared" if is_cleared else ("explicit_value" if is_set else "unset"),
                status="cleared" if is_cleared else ("explicit" if is_set else "unknown"),
                is_unknown=ls_val is None,
                is_explicitly_cleared=is_cleared,
                unresolved_policy=ls_pol if is_set else None,
            )

        req = cls.resolve_request_context(
            request_context or RequestContext(),
            evaluation_time=evaluation_time,
            weather_max_age_seconds=weather_max_age_seconds,
            trace_fields=trace_fields,
        )

        # Subject 5: Evidence
        evidence_snapshot = EvidenceSnapshot(
            attribute_evidence=MappingProxyType(ev_map),
            explicit_corrections=MappingProxyType(corrections_map),
            face_shape_evidence=(
                legacy_appearance.face_shape_evidence
                if legacy_appearance and legacy_appearance.face_shape_evidence is not None
                else (shared_fp.face_shape if shared_fp.face_shape.is_usable() else None)
            ),
            hair_beard_observations=effective_hb_obs,
            skin_body_observations=effective_sb_obs,
        )

        # Subjects 6 & 7: History & E7C Behavioral Learning
        effective_learning = (
            learning_controls
            if learning_controls is not None
            else LearningControls.from_preferences(dict(prefs))
        )
        signal_outcomes, eligible_signals, excluded_signals = cls._resolve_behavioral_signals(
            feedback_signals=feedback_signals,
            learning_controls=effective_learning,
        )
        if attribute_history_enabled:
            limitations.append("attribute_history_records_passed_through_without_reconstruction")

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
                eligible_signals if feedback_signals is not None else None
            ),
            learning_controls=effective_learning,
            style_profile_version=_clean_optional_int(sp.get("version")),
        )

        # Knowledge metadata (non-authoritative descriptive only)
        km = knowledge or KnowledgeMetadataSnapshot()
        if km.receipt_verified or km.customer_guidance_eligible or not km.published_only_enforced:
            limitations.append(
                "knowledge_metadata_is_descriptive_only_and_does_not_authorize_production_gates"
            )

        ctx = DecisionContext(
            owner=resolved_owner,
            appearance=appearance_snapshot,
            goals=goals_snapshot,
            preferences=preferences_snapshot,
            lifestyle=lifestyle_snapshot,
            request=req,
            evidence=evidence_snapshot,
            history_learning=history_learning,
            knowledge=km,
        )
        trace = ResolutionTrace(
            fields=MappingProxyType(trace_fields),
            signal_outcomes=signal_outcomes,
            eligible_feedback_signals=eligible_signals,
            excluded_feedback_signals=excluded_signals,
            unresolved_policies=tuple(unresolved_policies),
            limitations=tuple(limitations),
        )
        return ContextBuildResult(context=ctx, trace=trace)

    @classmethod
    def _resolve_face_shape(
        cls,
        *,
        sp: Mapping[str, Any],
        shared_fp: SharedFacialProfile,
        obs_ev: FacialAttributeEvidence | None,
        legacy_appearance: AppearanceProfile | None,
        ev_map: dict[str, AttributeEvidenceSnapshot],
        corrections_map: dict[str, Any],
        trace_fields: dict[str, FieldResolutionTrace],
        evaluation_time: datetime | None,
        max_age_days: int,
    ) -> str | None:
        stored_shape = normalize_facial_shape(sp.get("face_shape"))
        prov_raw = sp.get("_provenance_face_shape")
        if not isinstance(prov_raw, Mapping) or normalize_facial_shape(prov_raw.get("value")) != stored_shape:
            prov_raw = None

        ev_snap = ev_map.get("face_shape")
        if ev_snap is None and prov_raw is not None:
            ev_snap = _to_evidence_snapshot(
                "face_shape", prov_raw, evaluation_time=evaluation_time, max_age_days=max_age_days
            )
            ev_map["face_shape"] = ev_snap
            if _is_explicit_correction(prov_raw):
                corrections_map["face_shape"] = ev_snap.value

        scalar_protected = stored_shape is not None and (
            _is_user_protected(prov_raw)
            or (
                ev_snap is not None
                and (ev_snap.confirmed_by_user is True or ev_snap.source in _PROTECTED_SOURCES)
            )
        )
        fp_shape = shared_fp.canonical_face_shape()
        obs_shape = (
            normalize_facial_shape(obs_ev.value)
            if obs_ev is not None and obs_ev.is_usable()
            else None
        )
        legacy_shape = normalize_facial_shape(legacy_appearance.faceShape) if legacy_appearance else None

        selected: str | None = None
        selected_source = "none"
        reason = "missing"
        status = "unknown"
        has_conflict = bool(ev_snap.has_conflict) if ev_snap and ev_snap.has_conflict is not None else False
        is_stale = bool(ev_snap.is_stale) if ev_snap and ev_snap.is_stale is not None else False
        alt_val: str | None = None
        alt_src: str | None = None

        if scalar_protected:
            selected = stored_shape
            selected_source = (ev_snap.source if ev_snap and ev_snap.source else None) or "user"
            status = "confirmed" if (ev_snap and ev_snap.confirmed_by_user is True) else "manual"
            reason = "scalar_user_protected_over_facial_profile_and_observation"
            if fp_shape is not None and fp_shape != stored_shape:
                has_conflict = True
                alt_val = fp_shape
                alt_src = shared_fp.face_shape.source
            elif obs_shape is not None and obs_shape != stored_shape:
                has_conflict = True
                alt_val = obs_shape
                alt_src = obs_ev.source if obs_ev else "observation"
        elif shared_fp.face_shape.confirmed_by_user and fp_shape is not None:
            selected = fp_shape
            selected_source = shared_fp.face_shape.source
            status = "confirmed"
            reason = "facial_profile_confirmed_by_user"
            if obs_shape is not None and obs_shape != fp_shape:
                has_conflict = True
                alt_val = obs_shape
                alt_src = obs_ev.source if obs_ev else "observation"
        elif fp_shape is not None:
            selected = fp_shape
            selected_source = shared_fp.face_shape.source
            status = shared_fp.face_shape.status
            reason = "facial_profile_usable_subject"
            if stored_shape is not None and stored_shape != fp_shape:
                has_conflict = True
                alt_val = stored_shape
                alt_src = "style_profile"
            elif obs_shape is not None and obs_shape != fp_shape:
                has_conflict = True
                alt_val = obs_shape
                alt_src = obs_ev.source if obs_ev else "observation"
        elif stored_shape is not None:
            selected = stored_shape
            selected_source = (ev_snap.source if ev_snap and ev_snap.source else None) or "style_profile"
            status = ev_snap.status if ev_snap and ev_snap.status != "unknown" else "stored"
            reason = "stored_scalar_face_shape"
            if obs_shape is not None and obs_shape != stored_shape:
                has_conflict = True
                alt_val = obs_shape
                alt_src = obs_ev.source if obs_ev else "observation"
        elif obs_shape is not None and obs_ev is not None:
            selected = obs_shape
            selected_source = obs_ev.source
            status = obs_ev.status
            reason = "usable_observation_selected_unconfirmed"
            ev_map["face_shape"] = _to_evidence_snapshot(
                "face_shape", obs_ev.to_dict(), evaluation_time=evaluation_time, max_age_days=max_age_days
            )
        elif legacy_shape is not None:
            selected = legacy_shape
            selected_source = "legacy_appearance"
            status = "stored"
            reason = "legacy_appearance_fallback"

        if has_conflict and "face_shape" in ev_map:
            ev_map["face_shape"] = replace(ev_map["face_shape"], has_conflict=True)

        trace_fields["face_shape"] = FieldResolutionTrace(
            attribute_id="face_shape",
            selected_value=selected,
            selected_source=selected_source,
            precedence_rule="facial_profile_service_and_scalar_protection",
            selection_reason=reason,
            status=status,
            is_unknown=selected is None,
            has_conflict=has_conflict,
            is_stale=is_stale,
            freshness_known=_freshness_known(
                ev_map.get("face_shape") or ev_snap, max_age_days
            ),
            alternate_value=alt_val,
            alternate_source=alt_src,
            source_evidence=ev_map.get("face_shape"),
        )
        return selected

    @classmethod
    def resolve_request_context(
        cls,
        req: RequestContext,
        *,
        evaluation_time: datetime | None = None,
        weather_max_age_seconds: int | None = None,
        trace_fields: dict[str, FieldResolutionTrace],
    ) -> RequestContext:
        """Resolve task-scoped request fields and weather freshness into `trace_fields`."""
        resolved_req = cls._apply_weather_freshness(
            req,
            evaluation_time=evaluation_time,
            weather_max_age_seconds=weather_max_age_seconds,
            trace_fields=trace_fields,
        )
        task_entries: tuple[tuple[str, Any, str], ...] = (
            ("request.occasion", resolved_req.occasion, "request_occasion"),
            ("request.activity", resolved_req.activity, "request_activity"),
            ("request.dated_event_type", resolved_req.dated_event_type, "request_dated_event_type"),
            ("request.dated_event_date", resolved_req.dated_event_date, "request_dated_event_date"),
            ("request.dated_event_time", resolved_req.dated_event_time, "request_dated_event_time"),
            ("request.request_budget_cap", resolved_req.request_budget_cap, "request_budget_cap"),
            ("request.request_budget_currency", resolved_req.request_budget_currency, "request_budget_currency"),
            ("request.request_styling_minutes", resolved_req.request_styling_minutes, "request_styling_minutes"),
            ("request.dress_requirement_override", resolved_req.dress_requirement_override, "request_dress_requirement_override"),
            (
                "request.request_timestamp",
                resolved_req.request_timestamp.isoformat()
                if resolved_req.request_timestamp is not None
                else None,
                "request_timestamp",
            ),
            (
                "request.answer_provenance",
                tuple(dict(entry) for entry in resolved_req.answer_provenance)
                if resolved_req.answer_provenance
                else None,
                "temporary_clarification_provenance",
            ),
        )
        for attr_id, val, rule in task_entries:
            if val is not None:
                is_cleared = val == ()
                trace_fields[attr_id] = FieldResolutionTrace(
                    attribute_id=attr_id,
                    selected_value=val,
                    selected_source="request_context",
                    precedence_rule=rule,
                    selection_reason=(
                        "explicitly_cleared" if is_cleared else "task_scoped_request_context"
                    ),
                    status="cleared" if is_cleared else "explicit",
                    is_unknown=False,
                    is_explicitly_cleared=is_cleared,
                )
        return resolved_req

    @classmethod
    def _apply_weather_freshness(
        cls,
        req: RequestContext,
        *,
        evaluation_time: datetime | None,
        weather_max_age_seconds: int | None,
        trace_fields: dict[str, FieldResolutionTrace],
    ) -> RequestContext:
        weather = req.weather
        if weather is None:
            return req

        is_stale = False
        reason = "weather_freshness_not_evaluated"
        if evaluation_time is not None and weather_max_age_seconds is not None:
            eval_utc = (
                evaluation_time.astimezone(timezone.utc)
                if evaluation_time.utcoffset() is not None
                else evaluation_time.replace(tzinfo=timezone.utc)
            )
            retrieved = weather.retrieved_at
            if retrieved.tzinfo is None:
                retrieved = retrieved.replace(tzinfo=timezone.utc)
            forecast_ts = weather.forecast_timestamp
            if forecast_ts.tzinfo is None:
                forecast_ts = forecast_ts.replace(tzinfo=timezone.utc)
            age_seconds = (eval_utc - retrieved).total_seconds()
            forecast_age_seconds = (eval_utc - forecast_ts).total_seconds()
            occasion_date: date | None = None
            if req.dated_event_date:
                try:
                    occasion_date = date.fromisoformat(req.dated_event_date)
                except ValueError:
                    occasion_date = None
            period_mismatch = (
                occasion_date is not None
                and abs((forecast_ts.astimezone(timezone.utc).date() - occasion_date).days) > 1
            )
            if (
                age_seconds > weather_max_age_seconds
                or age_seconds < 0
                or forecast_age_seconds > weather_max_age_seconds
                or period_mismatch
            ):
                is_stale = True
                reason = "weather_stale_by_occasion_practical_guidance_rule"
            else:
                reason = "weather_fresh_within_max_age"

        if req.weather_freshness_timestamp is None:
            req = replace(req, weather_freshness_timestamp=weather.retrieved_at)

        trace_fields["request.weather"] = FieldResolutionTrace(
            attribute_id="request.weather",
            selected_value=weather.condition_code,
            selected_source="weather_context",
            precedence_rule="occasion_practical_guidance_weather_freshness",
            selection_reason=reason,
            status="stale" if is_stale else "fresh",
            is_stale=is_stale,
        )
        return req

    @classmethod
    def _resolve_behavioral_signals(
        cls,
        *,
        feedback_signals: Sequence[Mapping[str, Any]] | None,
        learning_controls: LearningControls,
    ) -> tuple[
        tuple[SignalResolutionOutcome, ...],
        tuple[Mapping[str, Any], ...],
        tuple[Mapping[str, Any], ...],
    ]:
        if not feedback_signals:
            return (), (), ()

        outcomes: list[SignalResolutionOutcome] = []
        eligible: list[Mapping[str, Any]] = []
        excluded: list[Mapping[str, Any]] = []

        for raw_sig in feedback_signals:
            if not isinstance(raw_sig, Mapping):
                continue
            ts = None
            for ts_key in ("observed_at", "created_at", "timestamp"):
                if ts_key in raw_sig and raw_sig[ts_key] is not None:
                    ts = _parse_aware_datetime(raw_sig[ts_key])
                    break

            if not learning_controls.enabled:
                outcomes.append(
                    SignalResolutionOutcome(
                        signal=raw_sig,
                        eligible=False,
                        reason="learning_disabled",
                        timestamp=ts,
                    )
                )
                excluded.append(raw_sig)
                continue

            if learning_controls.cutoff is not None:
                if ts is None:
                    outcomes.append(
                        SignalResolutionOutcome(
                            signal=raw_sig,
                            eligible=False,
                            reason="missing_or_naive_timestamp_with_cutoff",
                            timestamp=None,
                        )
                    )
                    excluded.append(raw_sig)
                    continue
                if not learning_controls.allows(ts):
                    outcomes.append(
                        SignalResolutionOutcome(
                            signal=raw_sig,
                            eligible=False,
                            reason="at_or_before_cutoff",
                            timestamp=ts,
                        )
                    )
                    excluded.append(raw_sig)
                    continue

            outcomes.append(
                SignalResolutionOutcome(
                    signal=raw_sig,
                    eligible=True,
                    reason="eligible_under_learning_controls",
                    timestamp=ts,
                )
            )
            eligible.append(raw_sig)

        return tuple(outcomes), tuple(eligible), tuple(excluded)
