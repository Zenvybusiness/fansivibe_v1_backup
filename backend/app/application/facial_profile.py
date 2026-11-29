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
from typing import Any, Optional
from uuid import UUID

from app.ai.mediapipe_face_adapter import MediaPipeFaceLandmarkerAdapter
from app.ai.vision_appearance_adapter import AppearanceAnalysisError
from app.domain.facial_interpretation import FacialInterpretationEngine
from app.domain.facial_profile import (
    CANONICAL_FACE_SHAPES,
    FACIAL_SUBJECT_KEYS,
    FacialAttributeEvidence,
    SharedFacialProfile,
)
from app.domain.ports.repositories import UserStateRepository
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

    def profile_from_style_dict(
        self, style_profile: Optional[dict[str, Any]]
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

        # Hydrate face_shape from legacy scalar + _provenance_face_shape when
        # facial_profile.face_shape is not yet populated.
        legacy_face = style_profile.get("face_shape")
        if (
            not profile.face_shape.is_usable()
            and isinstance(legacy_face, str)
            and legacy_face.strip().lower() in CANONICAL_FACE_SHAPES
        ):
            prov = style_profile.get("_provenance_face_shape")
            if isinstance(prov, dict):
                ev = FacialAttributeEvidence(
                    value=legacy_face.strip().lower(),
                    status="confirmed"
                    if prov.get("confirmed_by_user") is True
                    else "estimated",
                    source=str(prov.get("source") or "legacy"),
                    source_run_id=(
                        str(prov["source_run_id"])
                        if prov.get("source_run_id") is not None
                        else None
                    ),
                    analysis_timestamp=(
                        str(prov["observed_at"])
                        if prov.get("observed_at") is not None
                        else None
                    ),
                    confidence=(
                        float(prov["confidence"])
                        if isinstance(prov.get("confidence"), (int, float))
                        and not isinstance(prov.get("confidence"), bool)
                        else None
                    ),
                    evidence_quality="moderate",
                    confirmed_by_user=bool(prov.get("confirmed_by_user", False)),
                )
            else:
                ev = FacialAttributeEvidence(
                    value=legacy_face.strip().lower(),
                    status="estimated",
                    source="legacy",
                    source_run_id=(
                        str(style_profile["source_run_id"])
                        if style_profile.get("source_run_id") is not None
                        else None
                    ),
                    evidence_quality="moderate",
                )
            profile = replace(profile, face_shape=ev)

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
        ts = _parse_iso(ev.analysis_timestamp) or _parse_iso(ev.capture_timestamp)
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
            elif ev.is_usable():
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

            if cur.confirmed_by_user and cur.is_usable():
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
                    and new.confidence is not None
                    and new.confidence < cur.confidence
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
        if (
            appearance_profile is None
            or not appearance_profile.faceShape
            or appearance_profile.faceShape.strip().lower()
            not in CANONICAL_FACE_SHAPES
        ):
            return SharedFacialProfile(updated_at=now_iso)
        ev = FacialAttributeEvidence(
            value=appearance_profile.faceShape.strip().lower(),
            status="estimated",
            source=source,
            source_run_id=source_run_id,
            capture_timestamp=now_iso,
            analysis_timestamp=now_iso,
            confidence=confidence if confidence is not None else 0.7,
            evidence_quality="moderate",
            confirmed_by_user=False,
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
        now = datetime.now(timezone.utc)
        existing = self.get_profile(user_id=user_id)
        if not existing.raw_measurements_snapshot:
            return existing, self.assess(existing, journey=journey, now=now)

        reinterpreted = self._interpreter.reprocess(
            existing.raw_measurements_snapshot,
            reprocess_timestamp=now.isoformat(),
        ).profile
        merged = self.merge_profiles(existing, reinterpreted, now=now)
        if self._user_state is not None:
            self._user_state.update_style_profile(
                user_id=user_id,
                face_shape=merged.canonical_face_shape(),
                confidence=merged.face_shape.confidence,
                source=merged.face_shape.source
                if merged.face_shape.is_usable()
                else None,
                facial_profile=merged.to_dict(),
                max_retries=2,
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
            mp_profile, _ = self.run_mediapipe_safe(
                image_bytes=image_bytes,
                source_run_id=source_run_id,
            )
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
    ) -> tuple[SharedFacialProfile, FacialProfileAssessment]:
        """Merge new facial evidence with existing shared profile and persist
        atomically to ``user_state.style_profile``.
        """
        now = datetime.now(timezone.utc)
        now_iso = now.isoformat()
        existing = self.get_profile(user_id=user_id)

        merged = existing
        if appearance_profile is not None:
            app_fp = self._profile_from_appearance(
                appearance_profile=appearance_profile,
                source_run_id=source_run_id,
                source=appearance_source,
                confidence=appearance_confidence,
                now_iso=now_iso,
            )
            merged = self.merge_profiles(merged, app_fp, now=now)

        if image_bytes:
            mp_profile, _ = self.run_mediapipe_safe(
                image_bytes=image_bytes,
                user_id=user_id,
                source_run_id=source_run_id,
            )
            if mp_profile is not None:
                merged = self.merge_profiles(merged, mp_profile, now=now)

        if mark_journey_complete and journey in SUPPORTED_JOURNEYS:
            completions = dict(merged.journey_completions)
            completions[journey] = now_iso
            merged = replace(merged, journey_completions=completions, updated_at=now_iso)

        if self._user_state is not None:
            self._user_state.update_style_profile(
                user_id=user_id,
                face_shape=merged.canonical_face_shape(),
                source_run_id=source_run_id,
                confidence=merged.face_shape.confidence,
                source=merged.face_shape.source
                if merged.face_shape.is_usable()
                else None,
                facial_profile=merged.to_dict(),
                max_retries=2,
            )

        assessment = self.assess(merged, journey=journey, now=now)
        return merged, assessment

    def mark_journey_completed(
        self,
        *,
        user_id: UUID,
        journey: str,
        source_run_id: Optional[str] = None,
    ) -> SharedFacialProfile:
        """Record completion of a journey without modifying facial attributes."""
        now_iso = datetime.now(timezone.utc).isoformat()
        existing = self.get_profile(user_id=user_id)
        completions = dict(existing.journey_completions)
        if journey in SUPPORTED_JOURNEYS:
            completions[journey] = now_iso
        updated = replace(
            existing, journey_completions=completions, updated_at=now_iso
        )
        if self._user_state is not None:
            self._user_state.update_style_profile(
                user_id=user_id,
                source_run_id=source_run_id,
                facial_profile=updated.to_dict(),
                max_retries=2,
            )
        return updated

