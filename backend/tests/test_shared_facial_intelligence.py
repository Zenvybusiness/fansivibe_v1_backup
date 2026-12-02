"""Comprehensive tests for the Shared Facial Intelligence System:
- MediaPipeFaceLandmarkerAdapter (all edge cases & validation checks)
- FacialProfileService (8 subjects, provenance, reuse/skip, outdated, isolation)
- Journey integration (Initial, Hairstyle, Beard, Grooming + Ephemeral)
- Users & Analysis API compatibility
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import datetime, timedelta, timezone
from io import BytesIO
import math
from types import SimpleNamespace
from typing import Any, Optional
from uuid import UUID, uuid4

from fastapi.testclient import TestClient
from PIL import Image
import pytest

from app.ai.mediapipe_face_adapter import (
    ADAPTER_ID as MP_ADAPTER_ID,
    MediaPipeFaceLandmarkerAdapter,
    validate_and_extract_pose,
)
from app.ai.vision_appearance_adapter import AppearanceAnalysisError
from app.application.analysis import (
    CreateGroomingRun,
    CreateHairstyleImageRun,
    CreateHairstyleRun,
    CreateOutfitRun,
    EphemeralHairstyleAnalysis,
    EphemeralOutfitAnalysis,
)
from app.application.facial_profile import FacialProfileService
from app.domain.facial_profile import (
    FACIAL_SUBJECT_KEYS,
    FacialAttributeEvidence,
    SharedFacialProfile,
    project_facial_result,
)
from app.domain.ports.appearance_analysis import AppearanceAnalysisPort
from app.domain.ports.garment_analysis import GarmentAnalysisPort
from app.domain.ports.repositories import AnalysisRunRecord, UserProfileRecord
from app.domain.value_objects import AppearanceProfile, GarmentProfile
from app.infrastructure.external.knowledge import CatalogKnowledgeSource


def _png_bytes(width: int = 128, height: int = 128) -> bytes:
    buf = BytesIO()
    Image.new("RGB", (width, height), color=(180, 150, 130)).save(buf, format="PNG")
    return buf.getvalue()


@dataclass
class _FakeLandmark:
    x: float
    y: float
    z: float = 0.0


def _synthetic_478_landmarks() -> list[_FakeLandmark]:
    # Default neutral coordinates inside [0, 1]
    pts = [_FakeLandmark(0.5, 0.5, 0.0) for _ in range(478)]
    # Nose tip / midline
    pts[1] = _FakeLandmark(0.50, 0.52, -0.05)
    # Top of forehead (10), brow bridge (9), subnasale (2), chin (152)
    pts[10] = _FakeLandmark(0.50, 0.15, 0.0)
    pts[9] = _FakeLandmark(0.50, 0.35, 0.0)
    pts[2] = _FakeLandmark(0.50, 0.60, 0.0)
    pts[152] = _FakeLandmark(0.50, 0.85, 0.0)
    # Face width (234-454)
    pts[234] = _FakeLandmark(0.25, 0.50, 0.0)
    pts[454] = _FakeLandmark(0.75, 0.50, 0.0)
    # Cheek region (93-323)
    pts[93] = _FakeLandmark(0.28, 0.55, 0.0)
    pts[323] = _FakeLandmark(0.72, 0.55, 0.0)
    # Jawline (172-397)
    pts[172] = _FakeLandmark(0.32, 0.72, 0.0)
    pts[397] = _FakeLandmark(0.68, 0.72, 0.0)
    # Upper face (103-332)
    pts[103] = _FakeLandmark(0.30, 0.22, 0.0)
    pts[332] = _FakeLandmark(0.70, 0.22, 0.0)
    # Additional symmetry pairs
    pts[127] = _FakeLandmark(0.26, 0.42, 0.0)
    pts[356] = _FakeLandmark(0.74, 0.42, 0.0)
    pts[132] = _FakeLandmark(0.29, 0.62, 0.0)
    pts[361] = _FakeLandmark(0.71, 0.62, 0.0)
    pts[136] = _FakeLandmark(0.35, 0.78, 0.0)
    pts[365] = _FakeLandmark(0.65, 0.78, 0.0)
    return pts


def _rotation_matrix_4x4(yaw_deg: float = 0.0, pitch_deg: float = 0.0, roll_deg: float = 0.0) -> list[list[float]]:
    y = math.radians(yaw_deg)
    p = math.radians(pitch_deg)
    r = math.radians(roll_deg)
    # Simple Y * X * Z rotation
    cy, sy = math.cos(y), math.sin(y)
    cp, sp = math.cos(p), math.sin(p)
    cr, sr = math.cos(r), math.sin(r)
    ry = [[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]
    rx = [[1, 0, 0], [0, cp, -sp], [0, sp, cp]]
    rz = [[cr, -sr, 0], [sr, cr, 0], [0, 0, 1]]

    def mul(a, b):
        return [[sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)] for i in range(3)]

    rot = mul(mul(ry, rx), rz)
    return [
        [rot[0][0], rot[0][1], rot[0][2], 0.0],
        [rot[1][0], rot[1][1], rot[1][2], 0.0],
        [rot[2][0], rot[2][1], rot[2][2], -1.0],
        [0.0, 0.0, 0.0, 1.0],
    ]


class _InMemoryUserStateRepo:
    def __init__(self) -> None:
        self.profiles: dict[UUID, dict[str, Any]] = {}
        self.versions: dict[UUID, int] = {}

    def get_style_profile(self, *, user_id: UUID) -> Optional[dict]:
        p = self.profiles.get(user_id)
        return dict(p) if p is not None else None

    def get_profile(self, *, user_id: UUID) -> Optional[UserProfileRecord]:
        if user_id not in self.profiles:
            return None
        return UserProfileRecord(
            user_id=user_id,
            display_name="Test User",
            style_profile=dict(self.profiles[user_id]),
            preferences={},
            settings={},
            flags={},
            version=self.versions.get(user_id, 1),
        )

    def update_style_profile(
        self,
        *,
        user_id: UUID,
        face_shape: Optional[str] = None,
        skin_tone: Optional[str] = None,
        body_type: Optional[str] = None,
        style_type: Optional[str] = None,
        source_run_id: Optional[str] = None,
        confidence: Optional[float] = None,
        confirmed_by_user: bool = False,
        source: Optional[str] = None,
        facial_profile: Optional[dict[str, Any]] = None,
        expected_version: Optional[int] = None,
        max_retries: int = 0,
    ) -> bool:
        del expected_version, max_retries
        cur = dict(self.profiles.get(user_id, {}))
        now_iso = datetime.now(timezone.utc).isoformat()
        for k, v in (
            ("face_shape", face_shape),
            ("skin_tone", skin_tone),
            ("body_type", body_type),
            ("style_type", style_type),
        ):
            if v:
                prov = cur.get(f"_provenance_{k}")
                if not confirmed_by_user and isinstance(prov, dict):
                    if prov.get("confirmed_by_user") is True:
                        continue
                    if (
                        confidence is not None
                        and prov.get("confidence") is not None
                        and confidence < prov.get("confidence")
                    ):
                        continue
                cur[k] = v
                cur[f"_provenance_{k}"] = {
                    "value": v,
                    "source": source or ("user" if confirmed_by_user else "vision"),
                    "source_run_id": source_run_id,
                    "confidence": confidence,
                    "observed_at": now_iso,
                    "confirmed_by_user": confirmed_by_user,
                    "confirmed_at": now_iso if confirmed_by_user else None,
                }
        if source_run_id:
            cur["source_run_id"] = str(source_run_id)
        if isinstance(facial_profile, dict) and facial_profile:
            cur["facial_profile"] = dict(facial_profile)
        self.profiles[user_id] = cur
        self.versions[user_id] = self.versions.get(user_id, 0) + 1
        return True


class _InMemoryRunsRepo:
    def __init__(self) -> None:
        self.runs: dict[UUID, AnalysisRunRecord] = {}
        self.owners: dict[UUID, UUID] = {}

    def create(self, *, user_id: UUID, run_type: str, **kwargs) -> UUID:
        rid = uuid4()
        self.owners[rid] = user_id
        self.runs[rid] = AnalysisRunRecord(
            id=rid,
            run_type=run_type,
            status="pending",
            created_at=datetime.now(timezone.utc),
            completed_at=None,
            engine_version=kwargs.get("engine_version"),
            knowledge_version=kwargs.get("knowledge_version"),
            input_media=kwargs.get("input_media"),
            result=None,
            error=None,
        )
        return rid

    def get_by_idempotency(self, *, user_id: UUID, idempotency_key: str):
        return None

    def complete(self, *, run_id: UUID, user_id: UUID, status: str, result: dict) -> bool:
        rec = self.runs.get(run_id)
        if rec is None or self.owners.get(run_id) != user_id:
            return False
        self.runs[run_id] = AnalysisRunRecord(
            id=rec.id,
            run_type=rec.run_type,
            status=status,
            created_at=rec.created_at,
            completed_at=datetime.now(timezone.utc),
            engine_version=rec.engine_version,
            knowledge_version=rec.knowledge_version,
            input_media=rec.input_media,
            result=result,
            error=None,
        )
        return True

    def fail(self, *, run_id: UUID, user_id: UUID, error: dict) -> bool:
        rec = self.runs.get(run_id)
        if rec is None or self.owners.get(run_id) != user_id:
            return False
        self.runs[run_id] = AnalysisRunRecord(
            id=rec.id,
            run_type=rec.run_type,
            status="failed",
            created_at=rec.created_at,
            completed_at=datetime.now(timezone.utc),
            engine_version=rec.engine_version,
            knowledge_version=rec.knowledge_version,
            input_media=rec.input_media,
            result=None,
            error=error,
        )
        return True

    def get_for_user(self, *, user_id: UUID, run_id: UUID):
        rec = self.runs.get(run_id)
        return rec if rec and self.owners.get(run_id) == user_id else None


class _StubAppearancePort(AppearanceAnalysisPort):
    adapter_id = "stub-vision-v1"

    def __init__(self, shape: str = "oval") -> None:
        self._shape = shape
        self.calls = 0

    def analyze(self, *, media_ref: dict, user_id: UUID, image_bytes: bytes | None = None) -> AppearanceProfile:
        self.calls += 1
        return AppearanceProfile(faceShape=self._shape, sourceRunId="")

    def validate_result(self, result: dict) -> bool:
        return True


class _StubGarmentPort(GarmentAnalysisPort):
    adapter_id = "stub-garment-v1"

    def analyze(self, *, media_ref: dict, user_id: UUID, image_bytes: bytes | None = None) -> GarmentProfile:
        return GarmentProfile(category="tops", color="navy", confidence=0.9, needs_review=False)


# ---------------------------------------------------------------------------
# 1. MediaPipe Adapter Tests
# ---------------------------------------------------------------------------


def test_mediapipe_adapter_valid_face_produces_8_subjects():
    adapter = MediaPipeFaceLandmarkerAdapter(
        detect_fn=lambda _rgb: SimpleNamespace(
            face_landmarks=[_synthetic_478_landmarks()],
            facial_transformation_matrixes=[_rotation_matrix_4x4(2.0, -3.0, 1.0)],
        )
    )
    profile = adapter.analyze_image(image_bytes=_png_bytes())
    subjects = profile.subjects_dict()
    assert set(subjects.keys()) == set(FACIAL_SUBJECT_KEYS)
    assert profile.face_proportions.status == "estimated"
    assert profile.face_width_length.status == "estimated"
    assert profile.jawline_chin.status == "estimated"
    assert profile.cheekbones.status == "estimated"
    assert profile.facial_landmarks.status == "estimated"
    assert profile.facial_symmetry.status == "estimated"
    # Honesty checks: MediaPipe alone does not classify face_shape or invent hairline
    assert profile.face_shape.status == "insufficient_evidence"
    assert profile.forehead.status == "insufficient_evidence"
    assert profile.forehead.raw_measurements["forehead_height_observable"] is False
    assert profile.facial_symmetry.experimental is True
    assert profile.facial_symmetry.value["approximate"] is True
    assert profile.raw_measurements_snapshot is not None


def test_mediapipe_adapter_no_face_detected():
    adapter = MediaPipeFaceLandmarkerAdapter(
        detect_fn=lambda _rgb: SimpleNamespace(
            face_landmarks=[],
            facial_transformation_matrixes=[],
        )
    )
    with pytest.raises(AppearanceAnalysisError) as exc:
        adapter.analyze_image(image_bytes=_png_bytes())
    assert exc.value.reason == "no_face_detected"


def test_mediapipe_adapter_multiple_faces_rejected():
    pts = _synthetic_478_landmarks()
    adapter = MediaPipeFaceLandmarkerAdapter(
        detect_fn=lambda _rgb: SimpleNamespace(
            face_landmarks=[pts, pts],
            facial_transformation_matrixes=[_rotation_matrix_4x4()],
        )
    )
    with pytest.raises(AppearanceAnalysisError) as exc:
        adapter.analyze_image(image_bytes=_png_bytes())
    assert exc.value.reason == "ambiguous_subject"


def test_mediapipe_adapter_invalid_image():
    adapter = MediaPipeFaceLandmarkerAdapter(detect_fn=lambda _rgb: None)
    with pytest.raises(AppearanceAnalysisError) as exc:
        adapter.analyze_image(image_bytes=b"not-an-image")
    assert exc.value.reason == "invalid_image"


def test_mediapipe_adapter_missing_model_asset():
    adapter = MediaPipeFaceLandmarkerAdapter(
        model_asset_path="/nonexistent/path/face_landmarker.task",
        enabled=True,
    )
    with pytest.raises(AppearanceAnalysisError) as exc:
        adapter.analyze_image(image_bytes=_png_bytes())
    assert exc.value.reason == "model_asset_missing"


def test_mediapipe_adapter_invalid_transformation_matrices():
    # Singular matrix
    singular = [[0.0] * 4 for _ in range(4)]
    with pytest.raises(AppearanceAnalysisError) as exc1:
        validate_and_extract_pose(singular)
    assert exc1.value.reason == "invalid_transformation_matrix"

    # Non-orthogonal matrix
    non_ortho = [
        [2.0, 0.5, 0.0, 0.0],
        [0.0, 1.0, 0.0, 0.0],
        [0.0, 0.0, 1.0, 0.0],
        [0.0, 0.0, 0.0, 1.0],
    ]
    with pytest.raises(AppearanceAnalysisError) as exc2:
        validate_and_extract_pose(non_ortho)
    assert exc2.value.reason == "invalid_transformation_matrix"

    # NaN entry
    nan_mat = _rotation_matrix_4x4()
    nan_mat[0][0] = float("nan")
    with pytest.raises(AppearanceAnalysisError) as exc3:
        validate_and_extract_pose(nan_mat)
    assert exc3.value.reason == "invalid_transformation_matrix"


def test_mediapipe_adapter_invalid_landmark_data():
    pts = _synthetic_478_landmarks()
    pts[10] = _FakeLandmark(float("nan"), 0.2, 0.0)
    adapter = MediaPipeFaceLandmarkerAdapter(
        detect_fn=lambda _rgb: SimpleNamespace(
            face_landmarks=[pts],
            facial_transformation_matrixes=[_rotation_matrix_4x4()],
        )
    )
    with pytest.raises(AppearanceAnalysisError) as exc:
        adapter.analyze_image(image_bytes=_png_bytes())
    assert exc.value.reason == "invalid_landmark_data"


def test_mediapipe_adapter_pose_unsuitable_interpreted_not_forced():
    adapter = MediaPipeFaceLandmarkerAdapter(
        detect_fn=lambda _rgb: SimpleNamespace(
            face_landmarks=[_synthetic_478_landmarks()],
            facial_transformation_matrixes=[_rotation_matrix_4x4(yaw_deg=-48.0, pitch_deg=5.0)],
        )
    )
    profile = adapter.analyze_image(image_bytes=_png_bytes())
    pose_info = profile.facial_landmarks.value["head_pose"]
    assert pose_info["direction"] == "turned_substantially_left"
    assert pose_info["suitability"] == "unsuitable_for_frontal"
    assert pose_info["recommended_action"] == "request_frontal_photograph"
    assert "left" in (profile.facial_landmarks.summary or "").lower()
    assert "frontal photograph" in (profile.facial_landmarks.summary or "").lower()
    # Frontal geometry must NOT be forced when pose is unsuitable
    assert profile.face_proportions.status == "insufficient_evidence"
    assert profile.face_width_length.status == "insufficient_evidence"
    assert profile.jawline_chin.status == "insufficient_evidence"
    assert profile.facial_symmetry.status == "insufficient_evidence"
    assert profile.face_shape.status == "insufficient_evidence"


# ---------------------------------------------------------------------------
# 2. Shared FacialProfileService & Journey Reuse/Skip Logic
# ---------------------------------------------------------------------------


def test_facial_profile_service_reuse_partial_outdated_and_isolation():
    repo = _InMemoryUserStateRepo()
    mp_adapter = MediaPipeFaceLandmarkerAdapter(
        detect_fn=lambda _rgb: SimpleNamespace(
            face_landmarks=[_synthetic_478_landmarks()],
            facial_transformation_matrixes=[_rotation_matrix_4x4()],
        )
    )
    service = FacialProfileService(user_state=repo, mediapipe_adapter=mp_adapter, max_age_days=30)

    user_a = uuid4()
    user_b = uuid4()

    # Empty profile -> needs scan
    empty_a = service.get_profile(user_id=user_a)
    assess_empty = service.assess(empty_a, journey="initial")
    assert assess_empty.can_reuse_facial_profile is False
    assert assess_empty.needs_facial_scan is True

    # Initial scan populates shared profile
    merged, assess_after = service.analyze_and_persist(
        user_id=user_a,
        journey="initial",
        image_bytes=_png_bytes(),
        appearance_profile=AppearanceProfile(faceShape="oval"),
        source_run_id="run-1",
    )
    assert merged.canonical_face_shape() == "oval"
    assert assess_after.journey_completed is True

    # Cross-user isolation: user B still has empty profile
    assert service.get_profile(user_id=user_b).canonical_face_shape() is None

    # Hairstyle journey with existing profile: reuses face, needs hairstyle analysis
    assess_hair = service.assess(merged, journey="hairstyle")
    assert assess_hair.can_reuse_facial_profile is True
    assert assess_hair.needs_facial_scan is False
    assert assess_hair.needs_journey_analysis is True
    assert assess_hair.journey_completed is False
    assert assess_hair.recommended_action == "run_journey_analysis"

    # Beard journey also independent
    assess_beard = service.assess(merged, journey="beard")
    assert assess_beard.can_reuse_facial_profile is True
    assert assess_beard.needs_journey_analysis is True

    # Outdated profile triggers rescan recommendation
    future_now = datetime.now(timezone.utc) + timedelta(days=45)
    assess_old = service.assess(merged, journey="grooming", now=future_now)
    assert "face_shape" in assess_old.outdated_subjects
    assert assess_old.needs_facial_scan is True
    assert assess_old.recommended_action == "rescan_outdated"


def test_hairstyle_journey_requires_geometry_and_freshness():
    service = FacialProfileService(max_age_days=30)
    fresh_ts = datetime.now(timezone.utc).isoformat()
    old_ts = (datetime.now(timezone.utc) - timedelta(days=45)).isoformat()

    # 1. Face-shape-only legacy profile is NOT reusable for hairstyle
    legacy = SharedFacialProfile(
        face_shape=FacialAttributeEvidence(
            value="oval",
            status="estimated",
            source="legacy",
            analysis_timestamp=fresh_ts,
        )
    )
    a_legacy = service.assess(legacy, journey="hairstyle")
    assert a_legacy.can_reuse_facial_profile is False
    assert a_legacy.needs_facial_scan is True
    assert set(a_legacy.required_subjects) == {
        "face_shape",
        "face_proportions",
        "face_width_length",
        "facial_landmarks",
    }
    assert "face_proportions" in a_legacy.missing_subjects

    # 2. User-confirmed face_shape + outdated geometry still triggers rescan_outdated
    outdated_geom = SharedFacialProfile(
        face_shape=FacialAttributeEvidence(
            value="square",
            status="confirmed",
            source="user",
            confirmed_by_user=True,
            analysis_timestamp=old_ts,
        ),
        face_proportions=FacialAttributeEvidence(
            value={"upper": 0.33, "middle": 0.33, "lower": 0.34},
            status="estimated",
            source="mediapipe-face-landmarker-v1",
            analysis_timestamp=old_ts,
        ),
        face_width_length=FacialAttributeEvidence(
            value={"width_to_height": 0.78},
            status="estimated",
            source="mediapipe-face-landmarker-v1",
            analysis_timestamp=fresh_ts,
        ),
        facial_landmarks=FacialAttributeEvidence(
            value={"landmark_count": 478},
            status="estimated",
            source="mediapipe-face-landmarker-v1",
            analysis_timestamp=fresh_ts,
        ),
    )
    a_outdated = service.assess(outdated_geom, journey="hairstyle")
    assert "face_shape" not in a_outdated.outdated_subjects
    assert "face_proportions" in a_outdated.outdated_subjects
    assert a_outdated.can_reuse_facial_profile is False
    assert a_outdated.needs_facial_scan is True
    assert a_outdated.recommended_action == "rescan_outdated"

    # 3. Complete fresh required attributes -> reusable
    complete = SharedFacialProfile(
        face_shape=outdated_geom.face_shape,
        face_proportions=FacialAttributeEvidence(
            value={"upper": 0.33, "middle": 0.33, "lower": 0.34},
            status="estimated",
            source="mediapipe-face-landmarker-v1",
            analysis_timestamp=fresh_ts,
        ),
        face_width_length=outdated_geom.face_width_length,
        facial_landmarks=outdated_geom.facial_landmarks,
    )
    a_complete = service.assess(complete, journey="hairstyle")
    assert a_complete.can_reuse_facial_profile is True
    assert a_complete.needs_facial_scan is False
    assert a_complete.recommended_action == "run_journey_analysis"
    assert a_complete.face_shape == "square"


@pytest.mark.parametrize("journey", ["beard", "grooming"])
def test_beard_and_grooming_require_only_face_shape(journey: str):
    service = FacialProfileService(max_age_days=30)
    fresh_ts = datetime.now(timezone.utc).isoformat()
    old_ts = (datetime.now(timezone.utc) - timedelta(days=45)).isoformat()

    face_only = SharedFacialProfile(
        face_shape=FacialAttributeEvidence(
            value="square",
            status="estimated",
            source="ollama-vision-v1",
            analysis_timestamp=fresh_ts,
        )
    )
    ready = service.assess(face_only, journey=journey)
    assert ready.required_subjects == ("face_shape",)
    assert ready.can_reuse_facial_profile is True
    assert ready.needs_facial_scan is False
    assert ready.needs_journey_analysis is True
    assert ready.journey_completed is False
    assert ready.face_shape == "square"
    assert {
        "face_proportions",
        "face_width_length",
        "facial_landmarks",
    }.issubset(ready.missing_subjects)

    missing = SharedFacialProfile(
        face_shape=FacialAttributeEvidence(status="insufficient_evidence")
    )
    blocked = service.assess(missing, journey=journey)
    assert blocked.can_reuse_facial_profile is False
    assert blocked.needs_facial_scan is True
    assert blocked.recommended_action == "complete_missing"
    assert "face_shape" in blocked.insufficient_subjects

    stale = SharedFacialProfile(
        face_shape=FacialAttributeEvidence(
            value="square",
            status="estimated",
            source="ollama-vision-v1",
            analysis_timestamp=old_ts,
        ),
        face_proportions=FacialAttributeEvidence(
            value={"upper": 0.33},
            status="estimated",
            source="mediapipe-face-landmarker-v1",
            analysis_timestamp=fresh_ts,
        ),
    )
    outdated = service.assess(stale, journey=journey)
    assert outdated.outdated_subjects == ("face_shape",)
    assert "face_proportions" not in outdated.outdated_subjects
    assert outdated.can_reuse_facial_profile is False
    assert outdated.needs_facial_scan is True
    assert outdated.recommended_action == "rescan_outdated"

    confirmed = SharedFacialProfile(
        face_shape=FacialAttributeEvidence(
            value="square",
            status="confirmed",
            source="user",
            confirmed_by_user=True,
            analysis_timestamp=old_ts,
        )
    )
    preserved = service.assess(confirmed, journey=journey)
    assert preserved.can_reuse_facial_profile is True
    assert preserved.needs_facial_scan is False
    assert preserved.face_shape == "square"
    assert "face_shape" not in preserved.outdated_subjects


@pytest.mark.parametrize("journey", ["beard", "grooming"])
def test_beard_and_grooming_preserve_confirmed_shape_and_independent_completions(
    journey: str,
):
    repo = _InMemoryUserStateRepo()
    service = FacialProfileService(
        user_state=repo,
        mediapipe_adapter=MediaPipeFaceLandmarkerAdapter(enabled=False),
        max_age_days=30,
    )
    uid = uuid4()
    now_ts = datetime.now(timezone.utc).isoformat()
    repo.update_style_profile(
        user_id=uid,
        face_shape="square",
        confidence=1.0,
        confirmed_by_user=True,
        source="user",
        facial_profile=SharedFacialProfile(
            face_shape=FacialAttributeEvidence(
                value="square",
                status="confirmed",
                source="user",
                confirmed_by_user=True,
                confidence=1.0,
                analysis_timestamp=now_ts,
            ),
            journey_completions={"initial": now_ts},
        ).to_dict(),
    )

    _, assessment = service.analyze_and_persist(
        user_id=uid,
        journey=journey,
        appearance_profile=AppearanceProfile(faceShape="round"),
        appearance_confidence=0.9,
    )
    assert assessment.required_subjects == ("face_shape",)
    assert assessment.can_reuse_facial_profile is True
    assert assessment.needs_facial_scan is False
    assert assessment.journey_completed is True

    stored = service.get_profile(user_id=uid)
    assert stored.canonical_face_shape() == "square"
    assert stored.face_shape.confirmed_by_user is True
    assert set(stored.journey_completions) == {"initial", journey}

    other = "grooming" if journey == "beard" else "beard"
    other_assessment = service.assess(stored, journey=other)
    assert other_assessment.journey_completed is False
    assert other_assessment.needs_journey_analysis is True
    assert other_assessment.can_reuse_facial_profile is True


def test_confirmed_attribute_is_protected_against_ai_overwrite():
    repo = _InMemoryUserStateRepo()
    service = FacialProfileService(
        user_state=repo,
        mediapipe_adapter=MediaPipeFaceLandmarkerAdapter(enabled=False),
    )
    uid = uuid4()
    repo.update_style_profile(
        user_id=uid,
        face_shape="square",
        confidence=1.0,
        confirmed_by_user=True,
        source="user",
        facial_profile=SharedFacialProfile(
            face_shape=FacialAttributeEvidence(
                value="square",
                status="confirmed",
                source="user",
                confirmed_by_user=True,
                confidence=1.0,
            )
        ).to_dict(),
    )
    merged, _ = service.analyze_and_persist(
        user_id=uid,
        journey="hairstyle",
        appearance_profile=AppearanceProfile(faceShape="round"),
        source_run_id="run-2",
        appearance_confidence=0.8,
    )
    assert merged.canonical_face_shape() == "square"
    assert merged.face_shape.confirmed_by_user is True


# ---------------------------------------------------------------------------
# 3. Four Journeys Integration Tests
# ---------------------------------------------------------------------------


def test_four_journeys_share_one_facial_profile():
    repo = _InMemoryUserStateRepo()
    runs = _InMemoryRunsRepo()
    knowledge = CatalogKnowledgeSource()
    uid = uuid4()
    appearance_port = _StubAppearancePort(shape="diamond")
    garment_port = _StubGarmentPort()

    # 1. Initial Scan (CreateOutfitRun)
    outfit_uc = CreateOutfitRun(
        runs=runs,
        knowledge=knowledge,
        appearance_port=appearance_port,
        garment_port=garment_port,
        user_state=repo,
    )
    img = SimpleNamespace(content_type="image/png", size=128, file=BytesIO(_png_bytes()))
    r1 = outfit_uc(user_id=uid, image=img)
    rec1 = runs.get_for_user(user_id=uid, run_id=r1)
    assert rec1 is not None and rec1.status == "completed"
    assert rec1.result["facialProfile"]["subjects"]["face_shape"]["value"] == "diamond"

    # 2. Hairstyle Scan (profile-only reuse — zero extra appearance_port calls!)
    hair_uc = CreateHairstyleRun(runs=runs, user_state=repo, knowledge=knowledge)
    r2 = hair_uc(user_id=uid)
    rec2 = runs.get_for_user(user_id=uid, run_id=r2)
    assert rec2 is not None and rec2.status == "completed"
    assert rec2.result["appearance"]["faceShape"] == "diamond"
    assert "hairstyle" in rec2.result["facialProfile"]["journeyCompletions"]
    assert appearance_port.calls == 1

    # 3. Beard Scan (CreateGroomingRun with beard inputs)
    groom_uc = CreateGroomingRun(runs=runs, user_state=repo, knowledge=knowledge)
    r3 = groom_uc(user_id=uid, manual_inputs={"beardStyle": "full_beard", "journey": "beard"})
    rec3 = runs.get_for_user(user_id=uid, run_id=r3)
    assert rec3 is not None and rec3.status == "completed"
    assert rec3.result["appearance"]["faceShape"] == "diamond"
    assert "beard" in rec3.result["facialProfile"]["journeyCompletions"]

    # 4. Grooming Scan (CreateGroomingRun without beard journey override)
    r4 = groom_uc(user_id=uid, manual_inputs={"journey": "grooming"})
    rec4 = runs.get_for_user(user_id=uid, run_id=r4)
    assert rec4 is not None and rec4.status == "completed"
    assert "grooming" in rec4.result["facialProfile"]["journeyCompletions"]

    for run_id, journey in ((r3, "beard"), (r4, "grooming")):
        assessment = runs.get_for_user(user_id=uid, run_id=run_id).result[
            "facialProfileAssessment"
        ]
        assert assessment["journey"] == journey
        assert assessment["requiredSubjects"] == ["face_shape"]
        assert assessment["canReuseFacialProfile"] is True
        assert assessment["needsFacialScan"] is False

    # Ephemeral guest path returns facialProfile without touching DB
    eph_hair = EphemeralHairstyleAnalysis(knowledge=knowledge, appearance_port=appearance_port)
    eph_snap = eph_hair(image=SimpleNamespace(content_type="image/png", size=128, file=BytesIO(_png_bytes())))
    assert eph_snap["facialProfile"]["subjects"]["face_shape"]["value"] == "diamond"


def test_journey_completion_does_not_persist_legacy_scalar_evidence():
    from app.application.facial_profile import FacialProfileService

    uid = uuid4()
    repo = _InMemoryUserStateRepo()
    repo.profiles[uid] = {"face_shape": "oval", "source_run_id": "unrelated-run"}
    service = FacialProfileService(user_state=repo)
    face = service.get_profile(user_id=uid).face_shape
    assert face.value == "oval"
    assert face.status == "unknown"
    assert face.source_run_id is None
    assert face.analysis_timestamp is None
    assert face.confidence is None
    assert face.confirmed_by_user is False
    service.mark_journey_completed(user_id=uid, journey="beard")
    stored = repo.profiles[uid]
    assert stored["face_shape"] == "oval"
    assert "_provenance_face_shape" not in stored
    assert stored["facial_profile"]["subjects"]["face_shape"]["value"] is None


def test_users_facial_profile_endpoint_compatibility():
    from app.api.deps import get_current_user_id
    from app.infrastructure.db.session import get_db
    from app.main import app

    uid = uuid4()
    repo = _InMemoryUserStateRepo()
    repo.update_style_profile(
        user_id=uid,
        face_shape="oval",
        confidence=0.9,
        source="ollama-vision-v1",
    )

    class _FakeSession:
        def execute(self, *_args, **_kwargs):
            return None

    # Monkeypatch UserStateRepositorySQL in users router for unit-level API check
    import app.api.routers.users as users_router

    orig_repo_cls = users_router.UserStateRepositorySQL
    users_router.UserStateRepositorySQL = lambda _db: repo
    app.dependency_overrides[get_current_user_id] = lambda: uid
    app.dependency_overrides[get_db] = lambda: _FakeSession()
    try:
        client = TestClient(app)
        resp_init = client.get("/v1/users/me/facial-profile?journey=initial")
        assert resp_init.status_code == 200
        body_init = resp_init.json()
        assert body_init["assessment"]["canReuseFacialProfile"] is True
        assert body_init["assessment"]["faceShape"] == "oval"
        assert body_init["facialProfile"]["subjects"]["face_shape"]["value"] == "oval"

        # Face-shape-only legacy profile is NOT sufficient for Hairstyle Scan
        resp_hair = client.get("/v1/users/me/facial-profile?journey=hairstyle")
        assert resp_hair.status_code == 200
        body_hair = resp_hair.json()
        assert body_hair["assessment"]["canReuseFacialProfile"] is False
        assert body_hair["assessment"]["needsFacialScan"] is True
        assert body_hair["assessment"]["recommendedAction"] == "complete_missing"
        assert "face_proportions" in body_hair["assessment"]["missingSubjects"]
        assert "face_width_length" in body_hair["assessment"]["missingSubjects"]
        assert "facial_landmarks" in body_hair["assessment"]["missingSubjects"]

        # Beard/Grooming need only face_shape; missing geometry must not block.
        for journey in ("beard", "grooming"):
            resp = client.get(f"/v1/users/me/facial-profile?journey={journey}")
            assert resp.status_code == 200
            body = resp.json()
            assert body["assessment"]["requiredSubjects"] == ["face_shape"]
            assert body["assessment"]["canReuseFacialProfile"] is True
            assert body["assessment"]["needsFacialScan"] is False
            assert body["assessment"]["faceShape"] == "oval"
    finally:
        users_router.UserStateRepositorySQL = orig_repo_cls
        app.dependency_overrides.clear()


# ---------------------------------------------------------------------------
# 5. Facial Interpretation Engine (Semantic Layer, Calibration & Reprocessing)
# ---------------------------------------------------------------------------


def test_facial_interpretation_engine_uncalibrated_yaw_refuses_direction():
    from app.domain.facial_interpretation import (
        FacialInterpretationEngine,
        RawMediaPipeOutput,
    )

    raw = RawMediaPipeOutput(
        landmark_count=478,
        expected_landmark_count=478,
        image_width=256,
        image_height=256,
        face_width_px=120.0,
        face_height_px=170.0,
        cheek_region_width_px=108.0,
        jaw_width_px=80.0,
        upper_face_width_px=96.0,
        upper_third_px=55.0,
        middle_third_px=57.0,
        lower_third_px=58.0,
        symmetry_pair_deviations=(0.02, 0.03),
        yaw_deg=-48.0,
        pitch_deg=2.0,
        roll_deg=1.0,
        orthogonality_error=0.001,
        determinant=1.0,
        yaw_sign_calibrated=False,
    )
    res = FacialInterpretationEngine().interpret(raw)
    assert res.pose_evaluation.direction == "yaw_offset_uncalibrated"
    assert res.pose_evaluation.suitability == "unsuitable_for_frontal"
    assert "left" not in res.pose_evaluation.summary.lower()
    assert "right" not in res.pose_evaluation.summary.lower()


def test_facial_interpretation_engine_semantic_ratios_and_honest_limits():
    from app.domain.facial_interpretation import (
        FacialInterpretationEngine,
        RawMediaPipeOutput,
    )

    # Elongated face (110/180 = 0.6111 < 0.72) & tapered jaw (70/110 = 0.6364 < 0.68)
    raw = RawMediaPipeOutput(
        landmark_count=478,
        expected_landmark_count=478,
        image_width=256,
        image_height=256,
        face_width_px=110.0,
        face_height_px=180.0,
        cheek_region_width_px=98.0,
        jaw_width_px=70.0,
        upper_face_width_px=90.0,
        upper_third_px=60.0,
        middle_third_px=60.0,
        lower_third_px=60.0,
        symmetry_pair_deviations=(0.025, 0.03),
        yaw_deg=1.5,
        pitch_deg=-2.0,
        roll_deg=0.5,
        orthogonality_error=0.002,
        determinant=1.0,
        yaw_sign_calibrated=True,
    )
    res = FacialInterpretationEngine().interpret(raw)
    p = res.profile
    assert p.face_proportions.value["classification"] == "relatively_elongated"
    assert p.face_proportions.value["upper_to_face_width_ratio"] == pytest.approx(90 / 110, abs=0.00005)
    assert p.face_proportions.capture_timestamp is None
    partial = FacialInterpretationEngine().interpret(replace(raw, middle_third_px=-1)).profile
    assert partial.face_proportions.status == "insufficient_evidence"
    assert partial.face_proportions.value is None
    assert partial.face_width_length.is_usable()
    assert p.jawline_chin.value["interpretation"] == "moderately_tapered"
    # Must NEVER directly equate width-to-height ratio with face_shape
    assert p.face_shape.status == "insufficient_evidence"
    assert p.forehead.status == "insufficient_evidence"
    assert p.facial_symmetry.value["approximate"] is True
    assert p.facial_symmetry.confidence is not None
    assert len(p.facial_symmetry.limitations) >= 1


@pytest.mark.parametrize("confidence", [None, float("nan"), float("inf"), -0.2, 1.2, True])
def test_invalid_facial_confidence_stays_unknown(confidence):
    evidence = FacialAttributeEvidence.from_dict({
        "value": "oval", "status": "estimated", "confidence": confidence,
        "confirmed_by_user": "false",
    })
    assert evidence.confidence is None
    assert not evidence.confirmed_by_user


def test_public_facial_projection_keeps_interpretation_and_redacts_legacy_diagnostics():
    from app.api.routers.analysis import _run_record_to_schema
    from app.api.routers.looks import _record_to_schema as saved_look_schema

    profile = SharedFacialProfile(
        face_shape=FacialAttributeEvidence(value="Rectangle", status="estimated"),
        facial_landmarks=FacialAttributeEvidence(
            value={"image_quality": "adequate", "landmark_coordinates": [0.1],
                   "head_pose": {"suitability": "frontal_suitable", "yaw_deg": 4.0}},
            status="estimated", raw_measurements={"matrix": [1]},
            evidence=("internal diagnostic",), model_version="fixture-model",
        ),
        updated_at="2026-01-01T00:00:00+00:00",
        raw_measurements_snapshot={"matrix": [2]},
    )
    stored = profile.to_dict()
    legacy = {"facialProfile": stored, "recommendations": ["existing"]}
    wire = project_facial_result(legacy)
    assert wire["recommendations"] == ["existing"]
    projected = wire["facialProfile"]
    assert projected == profile.to_wire_dict()
    assert "rawMeasurementsSnapshot" not in projected
    assert projected["subjects"]["face_shape"]["value"] == "rectangular"
    landmarks = projected["subjects"]["facial_landmarks"]
    assert landmarks["value"] == {
        "image_quality": "adequate", "head_pose": {"suitability": "frontal_suitable"},
    }
    assert landmarks["model_version"] == "fixture-model"
    assert "raw_measurements" not in landmarks and "evidence" not in landmarks
    assert legacy["facialProfile"]["raw_measurements_snapshot"] == {"matrix": [2]}
    now = datetime.now(timezone.utc)
    run = AnalysisRunRecord(
        id=uuid4(), run_type="hairstyle", status="completed", engine_version="test",
        created_at=now, completed_at=now, input_media=None, result=legacy, error=None,
    )
    look = SimpleNamespace(
        id=uuid4(), look_id=None, title="Fixture", source_context="hairstyle",
        snapshot=legacy, source_run_id=run.id, created_at=now,
    )
    assert _run_record_to_schema(run).result == wire
    assert saved_look_schema(look).snapshot == wire


def test_facial_freshness_uses_capture_and_invalid_shape_cannot_satisfy_reuse():
    now = datetime.now(timezone.utc)
    service = FacialProfileService(max_age_days=30)
    profile = SharedFacialProfile(
        face_shape=FacialAttributeEvidence(value="unsupported", status="estimated"),
        face_width_length=FacialAttributeEvidence(
            value={"width_to_height_ratio": 0.75}, status="estimated",
            capture_timestamp=(now - timedelta(days=45)).isoformat(),
            analysis_timestamp=now.isoformat(),
        ),
    )
    assessment = service.assess(profile, journey="hairstyle", now=now)
    assert "face_shape" in assessment.missing_subjects
    assert "face_width_length" in assessment.outdated_subjects
    assert not assessment.can_reuse_facial_profile


def test_profile_view_uses_the_same_authoritative_shape_as_facial_read():
    from app.api.routers.users import _record_to_schema

    style = {
        "face_shape": "square",
        "_provenance_face_shape": {"value": "square", "source": "user", "confirmed_by_user": True},
        "facial_profile": SharedFacialProfile(
            face_shape=FacialAttributeEvidence(value="oval", status="estimated"),
            cheekbones=FacialAttributeEvidence(value="moderate_midface_contour", status="estimated"),
        ).to_dict(),
    }
    record = UserProfileRecord(
        user_id=uuid4(), display_name="Fixture", style_profile=style,
        preferences={"max_budget": 120}, settings={}, flags={}, version=1,
    )
    view = _record_to_schema(record)
    assert view.styleProfile.faceShape == "square"
    assert view.facialProfile["subjects"]["face_shape"]["value"] == "square"
    assert view.facialProfile["subjects"]["cheekbones"]["value"] == "moderate_midface_contour"
    assert view.preferences["maxBudget"] == 120


def test_facial_interpretation_engine_low_resolution_refuses_forcing():
    from app.domain.facial_interpretation import (
        FacialInterpretationEngine,
        RawMediaPipeOutput,
    )

    raw = RawMediaPipeOutput(
        landmark_count=478,
        expected_landmark_count=478,
        image_width=64,
        image_height=64,
        face_width_px=18.0,
        face_height_px=26.0,
        cheek_region_width_px=15.0,
        jaw_width_px=12.0,
        upper_face_width_px=14.0,
        upper_third_px=8.0,
        middle_third_px=9.0,
        lower_third_px=9.0,
        symmetry_pair_deviations=(0.01,),
        yaw_deg=0.0,
        pitch_deg=0.0,
        roll_deg=0.0,
        orthogonality_error=0.001,
        determinant=1.0,
    )
    res = FacialInterpretationEngine().interpret(raw)
    assert res.image_quality == "too_low"
    assert res.profile.face_proportions.status == "insufficient_evidence"
    assert res.profile.jawline_chin.status == "insufficient_evidence"
    assert res.profile.facial_landmarks.status == "insufficient_evidence"
    assert res.profile.facial_landmarks.confidence is None


@pytest.mark.parametrize("missing_pose", [False, True])
def test_facial_profile_reprocessing_preserves_confirmed_attributes(missing_pose):
    from app.domain.facial_interpretation import (
        FacialInterpretationEngine,
        InterpretationConfig,
        ThresholdBand,
    )

    uid = uuid4()
    repo = _InMemoryUserStateRepo()
    mp_adapter = MediaPipeFaceLandmarkerAdapter(
        detect_fn=lambda _rgb: SimpleNamespace(
            face_landmarks=[_synthetic_478_landmarks()],
            facial_transformation_matrixes=[_rotation_matrix_4x4(yaw_deg=1.0)],
        )
    )
    service = FacialProfileService(user_state=repo, mediapipe_adapter=mp_adapter)
    # Initial capture stores interpreted profile + raw_measurements_snapshot
    profile, _ = service.analyze_and_persist(
        user_id=uid,
        journey="initial",
        image_bytes=_png_bytes(),
    )
    assert profile.raw_measurements_snapshot is not None

    # User manually confirms face_shape
    confirmed = FacialAttributeEvidence(
        value="oval",
        status="confirmed",
        source="user",
        confirmed_by_user=True,
        confidence=1.0,
        evidence_quality="high",
    )
    from dataclasses import replace as dc_replace

    stored_profile = dc_replace(profile, face_shape=confirmed).to_dict()
    if missing_pose:
        del stored_profile["raw_measurements_snapshot"]["yaw_deg"]
    repo.update_style_profile(
        user_id=uid,
        face_shape="oval",
        confirmed_by_user=True,
        source="user",
        facial_profile=stored_profile,
    )

    # Reprocess stored measurements with an updated threshold band & version
    upgraded_engine = FacialInterpretationEngine(
        InterpretationConfig(
            algorithm_version="facial-interpretation-v2.0.0",
            width_to_height_band=ThresholdBand(
                low=0.80, high=0.90, calibrated=True, validation_source="pilot_v2"
            ),
        )
    )
    upgraded_service = FacialProfileService(
        user_state=repo,
        mediapipe_adapter=mp_adapter,
        interpretation_engine=upgraded_engine,
    )
    original_version = repo.versions[uid]
    reprocessed, _ = upgraded_service.reprocess_stored_measurements(user_id=uid)
    # Confirmed face_shape must be preserved
    assert reprocessed.face_shape.value == "oval"
    assert reprocessed.face_shape.confirmed_by_user is True
    if missing_pose:
        assert repo.versions[uid] == original_version
        assert reprocessed.face_proportions == profile.face_proportions
        return
    # Reinterpreted proportions use new algorithm version and updated threshold
    assert reprocessed.face_proportions.algorithm_version == "facial-interpretation-v2.0.0"
    assert reprocessed.face_proportions.value["classification"] == "relatively_elongated"


@pytest.mark.parametrize("deviations", [-0.1, [-0.1], [0.01, float("nan")]])
def test_reprocessing_does_not_estimate_symmetry_from_invalid_deviations(deviations):
    from app.domain.facial_interpretation import FacialInterpretationEngine

    adapter = MediaPipeFaceLandmarkerAdapter(
        detect_fn=lambda _rgb: SimpleNamespace(
            face_landmarks=[_synthetic_478_landmarks()],
            facial_transformation_matrixes=[_rotation_matrix_4x4(yaw_deg=1.0)],
        )
    )
    profile = adapter.analyze_image(image_bytes=_png_bytes())
    snapshot = profile.raw_measurements_snapshot
    assert snapshot is not None
    assert profile.facial_symmetry.status == "estimated"
    invalid_snapshot = {**snapshot, "symmetry_pair_deviations": deviations}
    reprocessed = FacialInterpretationEngine().reprocess(invalid_snapshot).profile
    assert reprocessed.facial_symmetry.status == "insufficient_evidence"
