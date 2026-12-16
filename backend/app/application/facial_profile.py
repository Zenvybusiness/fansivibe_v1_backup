"""Shared FacialProfileService — single central facial intelligence service.

Implements the core Fansivibe principle:
"Analyze once, preserve the evidence, reuse valid information, and analyze only
what is missing or outdated."

Used by:
- Initial Scan (``CreateOutfitRun`` / ``EphemeralOutfitAnalysis``)
- Hairstyle Scan (``CreateHairstyleRun`` / ``CreateHairstyleImageRun`` / ``EphemeralHairstyleAnalysis``)
- Beard Scan & Grooming Scan (``CreateGroomingRun`` / ``EphemeralGroomingAnalysis``)
- Profile surface (``GET /v1/users/me/facial-profile``, ``GET /v1/users/me``)
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import datetime, timedelta, timezone
from typing import Any, Callable, Optional
from uuid import UUID, uuid4

from app.ai.mediapipe_face_adapter import MediaPipeFaceLandmarkerAdapter
from app.ai.vision_appearance_adapter import AppearanceAnalysisError
from app.domain.attribute_history import AttributeHistoryOperation
from app.domain.facial_interpretation import (
    FacialInterpretationEngine,
    InvalidFacialSnapshot,
)
from app.domain.facial_profile import (
    normalize_facial_shape,
    FACIAL_SUBJECT_KEYS,
    FacialAttributeEvidence,
    SharedFacialProfile,
)
from app.domain.ports.repositories import UserStateRepository, scalar_attribute_provenance
from app.domain.value_objects import AppearanceProfile

SUPPORTED_JOURNEYS: frozenset[str] = frozenset(
    {"initial", "hairstyle", "beard", "grooming"}
)

# Journey-specific required subjects for reuse eligibility.
# Hairstyle requires both face_shape and core frontal landmark geometry;
# a non-empty face_shape alone is not sufficient.
JOURNEY_REQUIRED_SUBJECTS: dict[str, tuple[str, ...]] = {
    "initial": ("face_shape",),
    "hairstyle": (
        "face_shape",
        "face_proportions",
        "face_width_length",
        "facial_landmarks",
    ),
    "beard": ("face_shape",),
    "grooming": ("face_shape",),
}

# Geometry subjects needed when a journey benefits from landmark geometry.
_GEOMETRY_SUBJECTS: tuple[str, ...] = (
    "face_proportions",
    "face_width_length",
    "jawline_chin",
    "cheekbones",
    "facial_landmarks",
)


def _parse_iso(raw: Optional[str]) -> Optional[datetime]:
    if not raw or not isinstance(raw, str):
        return None
    try:
        dt = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt
    except ValueError:
        return None


@dataclass(frozen=True)
class FacialProfileAssessment:
    """Reuse, missing/outdated attribute, and journey-readiness assessment."""

    journey: str
    can_reuse_facial_profile: bool
    needs_facial_scan: bool
    needs_journey_analysis: bool
    journey_completed: bool
    available_subjects: tuple[str, ...]
    missing_subjects: tuple[str, ...]
    outdated_subjects: tuple[str, ...]
    insufficient_subjects: tuple[str, ...]
    recommended_action: str
    required_subjects: tuple[str, ...] = ()
    face_shape: Optional[str] = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "journey": self.journey,
            "canReuseFacialProfile": self.can_reuse_facial_profile,
            "needsFacialScan": self.needs_facial_scan,
            "needsJourneyAnalysis": self.needs_journey_analysis,
            "journeyCompleted": self.journey_completed,
            "requiredSubjects": list(self.required_subjects),
            "availableSubjects": list(self.available_subjects),
            "missingSubjects": list(self.missing_subjects),
            "outdatedSubjects": list(self.outdated_subjects),
            "insufficientSubjects": list(self.insufficient_subjects),
            "recommendedAction": self.recommended_action,
            "faceShape": self.face_shape,
        }


class FacialProfileService:
    """Central service for reading, assessing, merging, and persisting the
    8-subject ``SharedFacialProfile`` in PostgreSQL ``user_state.style_profile``.
    """

    def __init__(
        self,
        *,
        user_state: Optional[UserStateRepository] = None,
        mediapipe_adapter: Optional[MediaPipeFaceLandmarkerAdapter] = None,
        interpretation_engine: Optional[FacialInterpretationEngine] = None,
        max_age_days: Optional[int] = None,
    ) -> None:
        from app.config.settings import get_settings

        settings = get_settings()
        self._user_state = user_state
        self._mediapipe = mediapipe_adapter or MediaPipeFaceLandmarkerAdapter()
        self._interpreter = interpretation_engine or FacialInterpretationEngine()
        self._max_age_days = (
            max_age_days
            if max_age_days is not None
            else settings.facial_profile_max_age_days
        )

    @staticmethod
    def profile_from_style_dict(
        style_profile: Optional[dict[str, Any]], *, hydrate_scalar: bool = True
    ) -> SharedFacialProfile:
        """Reconstruct ``SharedFacialProfile`` from ``user_state.style_profile``."""
        if not style_profile or not isinstance(style_profile, dict):
            return SharedFacialProfile()

        raw_fp = style_profile.get("facial_profile")
        profile = (
            SharedFacialProfile.from_dict(raw_fp)
            if isinstance(raw_fp, dict)
            else SharedFacialProfile()
        )

        if not hydrate_scalar:
            return profile

        scalar = scalar_attribute_provenance(style_profile, "face_shape")
        authoritative = scalar and (
            scalar.get("source") == "user" or scalar.get("confirmed_by_user") is True
        )
        facial_shape = profile.canonical_face_shape()
        if profile.face_shape.confirmed_by_user and facial_shape is not None and (
            not authoritative or facial_shape == normalize_facial_shape(scalar["value"])
        ):
            return profile
        if not authoritative and (
            facial_shape is not None or profile.face_shape.status == "insufficient_evidence"
        ):
            return profile
        value = normalize_facial_shape(scalar.get("value")) if scalar else None
        if value is not None:
            source = scalar.get("source") or "unknown"
            confirmed = scalar.get("confirmed_by_user") is True
            status = "unknown"
            if confirmed:
                status = "confirmed"
            elif source not in {"legacy", "unknown", "user"}:
                status = scalar.get("status") or "estimated"
            profile = replace(
                profile,
                face_shape=FacialAttributeEvidence.from_dict({
                    **scalar,
                    "value": value,
                    "source": source,
                    "status": status,
                    "analysis_timestamp": scalar.get("analysis_timestamp") or (
                        scalar.get("observed_at") if source not in {"legacy", "unknown", "user"} else None
                    ),
                    "confirmed_by_user": confirmed,
                }),
            )

        return profile

    def get_profile(self, *, user_id: UUID) -> SharedFacialProfile:
        """Retrieve the owner's shared facial profile from PostgreSQL."""
        if self._user_state is None:
            return SharedFacialProfile()
        style_profile = self._user_state.get_style_profile(user_id=user_id)
        return self.profile_from_style_dict(style_profile)

    def _is_outdated(
        self, ev: FacialAttributeEvidence, *, now: datetime
    ) -> bool:
        if ev.confirmed_by_user:
            return False
        if ev.status == "outdated":
            return True
        if self._max_age_days <= 0:
            return False
        ts = _parse_iso(ev.capture_timestamp) or _parse_iso(ev.analysis_timestamp)
        if ts is None:
            return False
        return (now - ts) > timedelta(days=self._max_age_days)

    def assess(
        self,
        profile: SharedFacialProfile,
        *,
        journey: str = "initial",
        now: Optional[datetime] = None,
    ) -> FacialProfileAssessment:
        """Evaluate available, missing, outdated, and insufficient subjects
        and determine reuse/skip behavior for ``journey``.
        """
        norm_journey = journey.strip().lower() if journey else "initial"
        if norm_journey not in SUPPORTED_JOURNEYS:
            norm_journey = "initial"
        ref_now = now or datetime.now(timezone.utc)

        available: list[str] = []
        missing: list[str] = []
        outdated: list[str] = []
        insufficient: list[str] = []

        for key in FACIAL_SUBJECT_KEYS:
            ev = profile.subject(key)
            if self._is_outdated(ev, now=ref_now) and ev.value is not None:
                outdated.append(key)
            elif ev.is_usable() and (key != "face_shape" or profile.canonical_face_shape() is not None):
                available.append(key)
            elif ev.status == "insufficient_evidence":
                insufficient.append(key)
            else:
                missing.append(key)

        required_subjects = JOURNEY_REQUIRED_SUBJECTS.get(
            norm_journey, ("face_shape",)
        )
        has_usable_face_shape = "face_shape" in available
        face_shape_outdated = "face_shape" in outdated
        required_missing = [
            s for s in required_subjects if s in missing or s in insufficient
        ]
        required_outdated = [s for s in required_subjects if s in outdated]

        # Reuse requires all journey-specific required subjects to be usable
        # and fresh (never outdated). A non-empty face_shape alone is not
        # sufficient for journeys that require landmark geometry (e.g. hairstyle).
        can_reuse = not required_missing and not required_outdated
        needs_facial_scan = not can_reuse

        journey_completed = norm_journey in profile.journey_completions
        # Journey-specific analysis is independent of shared facial scan!
        needs_journey_analysis = not journey_completed

        if required_outdated:
            action = "rescan_outdated"
        elif not can_reuse:
            action = (
                "run_initial_scan"
                if norm_journey == "initial" and not has_usable_face_shape
                else "complete_missing"
            )
        elif needs_journey_analysis:
            action = "run_journey_analysis"
        else:
            action = "reuse_profile"

        return FacialProfileAssessment(
            journey=norm_journey,
            can_reuse_facial_profile=can_reuse,
            needs_facial_scan=needs_facial_scan,
            needs_journey_analysis=needs_journey_analysis,
            journey_completed=journey_completed,
            required_subjects=required_subjects,
            available_subjects=tuple(available),
            missing_subjects=tuple(missing),
            outdated_subjects=tuple(outdated),
            insufficient_subjects=tuple(insufficient),
            recommended_action=action,
            face_shape=(
                profile.canonical_face_shape()
                if has_usable_face_shape and not face_shape_outdated
                else None
            ),
        )

    def merge_profiles(
        self,
        existing: SharedFacialProfile,
        incoming: SharedFacialProfile,
        *,
        now: Optional[datetime] = None,
    ) -> SharedFacialProfile:
        """Merge ``incoming`` into ``existing`` without overwriting confirmed
        attributes or higher-confidence non-outdated evidence.
        """
        ref_now = now or datetime.now(timezone.utc)
        merged_subjects: dict[str, FacialAttributeEvidence] = {}

        for key in FACIAL_SUBJECT_KEYS:
            cur = existing.subject(key)
            new = incoming.subject(key)

            if (cur.confirmed_by_user and cur.is_usable()) or (
                key == "face_shape" and cur.source == "user" and cur.value is not None
            ):
                merged_subjects[key] = cur
                continue

            if not new.is_usable() and new.status != "insufficient_evidence":
                merged_subjects[key] = cur
                continue

            if cur.is_usable() and not self._is_outdated(cur, now=ref_now):
                if not new.is_usable():
                    merged_subjects[key] = cur
                    continue
                if (
                    cur.confidence is not None
                    and (new.confidence is None or new.confidence < cur.confidence)
                    and not new.confirmed_by_user
                ):
                    merged_subjects[key] = cur
                    continue

            merged_subjects[key] = new

        completions = dict(existing.journey_completions)
        completions.update(incoming.journey_completions)

        return SharedFacialProfile(
            **merged_subjects,
            schema_version=existing.schema_version,
            updated_at=ref_now.isoformat(),
            journey_completions=completions,
            raw_measurements_snapshot=(
                incoming.raw_measurements_snapshot
                if incoming.raw_measurements_snapshot is not None
                else existing.raw_measurements_snapshot
            ),
        )

    def _profile_from_appearance(
        self,
        *,
        appearance_profile: Optional[AppearanceProfile],
        source_run_id: Optional[str],
        source: str,
        confidence: Optional[float],
        now_iso: str,
    ) -> SharedFacialProfile:
        if appearance_profile is None:
            return SharedFacialProfile(updated_at=now_iso)
        shape = normalize_facial_shape(appearance_profile.faceShape)
        if shape is None:
            return SharedFacialProfile(updated_at=now_iso)
        recorded = appearance_profile.face_shape_evidence
        ev = (
            replace(recorded, value=shape, source_run_id=source_run_id or recorded.source_run_id)
            if recorded is not None
            else FacialAttributeEvidence(
                value=shape,
                status="inferred" if source == "development-hash" else "estimated",
                source=source,
                source_run_id=source_run_id,
                analysis_timestamp=now_iso,
                confidence=confidence,
            )
        )
        return SharedFacialProfile(face_shape=ev, updated_at=now_iso)

    def run_mediapipe_safe(
        self,
        *,
        image_bytes: bytes,
        user_id: Optional[UUID] = None,
        source_run_id: Optional[str] = None,
    ) -> tuple[Optional[SharedFacialProfile], Optional[str]]:
        """Run MediaPipe landmark extraction and interpret via FacialInterpretationEngine.

        Returns ``(profile, None)`` on success, or ``(None, reason)`` when
        MediaPipe is disabled, model asset is missing, or detection fails,
        without breaking the caller's primary flow.
        """
        try:
            if hasattr(self._mediapipe, "extract_raw_measurements"):
                raw = self._mediapipe.extract_raw_measurements(
                    image_bytes=image_bytes,
                    user_id=user_id,
                    source_run_id=source_run_id,
                )
                mp_profile = self._interpreter.interpret(raw).profile
            else:
                mp_profile = self._mediapipe.analyze_image(
                    image_bytes=image_bytes,
                    user_id=user_id,
                    source_run_id=source_run_id,
                )
            return mp_profile, None
        except AppearanceAnalysisError as exc:
            return None, exc.reason

    def reprocess_stored_measurements(
        self,
        *,
        user_id: UUID,
        journey: str = "initial",
    ) -> tuple[SharedFacialProfile, FacialProfileAssessment]:
        """Re-run the FacialInterpretationEngine on stored raw measurements
        without overwriting user-confirmed attributes.
        """
        operation = (
            AttributeHistoryOperation(key=uuid4())
            if getattr(self._user_state, "records_attribute_history", False) is True else None
        )
        now = datetime.now(timezone.utc)
        style = (self._user_state.get_style_profile(user_id=user_id) or {}) if self._user_state else {}
        existing = self.profile_from_style_dict(style)
        if not existing.raw_measurements_snapshot:
            return existing, self.assess(existing, journey=journey, now=now)

        try:
            reinterpreted = self._interpreter.reprocess(
                existing.raw_measurements_snapshot,
                reprocess_timestamp=now.isoformat(),
            ).profile
        except InvalidFacialSnapshot:
            return existing, self.assess(existing, journey=journey, now=now)
        def reconcile(latest: dict) -> tuple[str | None, dict] | None:
            current = self.profile_from_style_dict(latest)
            if (
                current.raw_measurements_snapshot != existing.raw_measurements_snapshot
                or current.face_shape != existing.face_shape
                or latest.get("face_shape") != style.get("face_shape")
            ):
                return None
            merged = self.merge_profiles(current, reinterpreted, now=now)
            if latest.get("face_shape") is None and current.face_shape.value is None:
                # Reinterpreting old measurements is not a new capture after a clear.
                merged = replace(merged, face_shape=current.face_shape)
            return self._facial_update(latest, current, merged)

        merged = self._reconcile_facial_profile(
            user_id=user_id, reconcile=reconcile, reprocessing_operation=operation,
        )
        return merged, self.assess(merged, journey=journey, now=now)

    def analyze_ephemeral(
        self,
        *,
        image_bytes: Optional[bytes] = None,
        appearance_profile: Optional[AppearanceProfile] = None,
        source_run_id: Optional[str] = None,
        appearance_source: str = "ollama-vision-v1",
        appearance_confidence: Optional[float] = None,
    ) -> SharedFacialProfile:
        """Stateless guest facial analysis (zero DB reads/writes)."""
        now_iso = datetime.now(timezone.utc).isoformat()
        merged = self._profile_from_appearance(
            appearance_profile=appearance_profile,
            source_run_id=source_run_id,
            source=appearance_source,
            confidence=appearance_confidence,
            now_iso=now_iso,
        )
        if image_bytes:
            mp_profile, mp_reason = self.run_mediapipe_safe(
                image_bytes=image_bytes,
                source_run_id=source_run_id,
            )
            if mp_reason == "ambiguous_subject":
                raise AppearanceAnalysisError("ambiguous_subject")
            if mp_profile is not None:
                merged = self.merge_profiles(merged, mp_profile)
        return merged

    def analyze_and_persist(
        self,
        *,
        user_id: UUID,
        journey: str,
        image_bytes: Optional[bytes] = None,
        appearance_profile: Optional[AppearanceProfile] = None,
        source_run_id: Optional[str] = None,
        appearance_source: str = "ollama-vision-v1",
        appearance_confidence: Optional[float] = None,
        mark_journey_complete: bool = True,
        include_scalar_observations: bool = False,
    ) -> tuple[SharedFacialProfile, FacialProfileAssessment]:
        """Merge new facial evidence with existing shared profile and persist
        atomically to ``user_state.style_profile``.
        """
        now = datetime.now(timezone.utc)
        now_iso = now.isoformat()
        candidates = []
        if appearance_profile is not None:
            candidates.append(self._profile_from_appearance(
                appearance_profile=appearance_profile,
                source_run_id=source_run_id,
                source=appearance_source,
                confidence=appearance_confidence,
                now_iso=now_iso,
            ))
        if image_bytes:
            measured, mp_reason = self.run_mediapipe_safe(
                image_bytes=image_bytes,
                user_id=user_id,
                source_run_id=source_run_id,
            )
            if mp_reason == "ambiguous_subject":
                raise AppearanceAnalysisError("ambiguous_subject")
            if measured is not None:
                candidates.append(measured)

        def reconcile(style: dict) -> tuple[str | None, dict]:
            existing = self.profile_from_style_dict(style)
            merged = existing
            for candidate in candidates:
                merged = self.merge_profiles(merged, candidate, now=now)
            if mark_journey_complete and journey in SUPPORTED_JOURNEYS:
                completed_at = datetime.now(timezone.utc).isoformat()
                completions = {**merged.journey_completions, journey: completed_at}
                merged = replace(merged, journey_completions=completions, updated_at=completed_at)
            return self._facial_update(style, existing, merged)

        scalar_observations = None
        if include_scalar_observations and appearance_profile is not None:
            scalar_observations = {
                "skin_tone": appearance_profile.skinTone,
                "body_type": appearance_profile.bodyType,
                "style_type": appearance_profile.styleType,
            }
        merged = self._reconcile_facial_profile(
            user_id=user_id, reconcile=reconcile, source_run_id=source_run_id,
            scalar_observations=scalar_observations,
            observation_source=appearance_source if include_scalar_observations else None,
        )
        return merged, self.assess(merged, journey=journey, now=now)

    def _facial_update(
        self, style: dict, existing: SharedFacialProfile, merged: SharedFacialProfile
    ) -> tuple[str | None, dict]:
        if merged.face_shape is existing.face_shape:
            stored = self.profile_from_style_dict(style, hydrate_scalar=False)
            return None, replace(merged, face_shape=stored.face_shape).to_dict()
        return merged.canonical_face_shape(), merged.to_dict()

    def _reconcile_facial_profile(
        self,
        *,
        user_id: UUID,
        reconcile: Callable[[dict], tuple[str | None, dict] | None],
        source_run_id: Optional[str] = None,
        scalar_observations: dict[str, str] | None = None,
        observation_source: str | None = None,
        reprocessing_operation: AttributeHistoryOperation | None = None,
    ) -> SharedFacialProfile:
        persist = getattr(self._user_state, "reconcile_facial_profile", None)
        if persist is not None:
            extra = {}
            if scalar_observations is not None:
                extra.update(scalar_observations=scalar_observations, observation_source=observation_source)
            if reprocessing_operation is not None:
                extra["reprocessing_operation"] = reprocessing_operation
            style = persist(user_id=user_id, reconcile=reconcile, source_run_id=source_run_id, **extra)
            if style is None:
                raise RuntimeError("Unable to persist the owner's facial profile")
            return self.profile_from_style_dict(style)

        # Stateless use and in-memory adapters do not share a writable database row.
        style = (self._user_state.get_style_profile(user_id=user_id) or {}) if self._user_state else {}
        update = reconcile(style)
        if update is None:
            return self.profile_from_style_dict(style)
        face_shape, facial = update
        if self._user_state is not None:
            saved = self._user_state.update_style_profile(
                user_id=user_id, face_shape=face_shape, facial_profile=facial,
                source_run_id=source_run_id, max_retries=2,
            )
            if saved is False:
                raise RuntimeError("Unable to persist the owner's facial profile")
        if face_shape is not None:
            style = {**style, "face_shape": face_shape}
        return self.profile_from_style_dict({**style, "facial_profile": facial})

    def mark_journey_completed(
        self,
        *,
        user_id: UUID,
        journey: str,
        source_run_id: Optional[str] = None,
    ) -> SharedFacialProfile:
        """Record only the requested completion in the latest facial profile."""
        def reconcile(style: dict) -> tuple[str | None, dict] | None:
            if journey not in SUPPORTED_JOURNEYS:
                return None
            current = style.get("facial_profile")
            facial = dict(current) if isinstance(current, dict) else SharedFacialProfile().to_dict()
            previous = facial.get("journey_completions") or facial.get("journeyCompletions")
            completions = dict(previous) if isinstance(previous, dict) else {}
            timestamp = datetime.now(timezone.utc).isoformat()
            completions[journey] = timestamp
            facial["journey_completions"] = completions
            facial["updated_at"] = timestamp
            return None, facial

        return self._reconcile_facial_profile(user_id=user_id, reconcile=reconcile)
