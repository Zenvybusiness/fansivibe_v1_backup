"""WP-M3-4 Face and Facial Geometry Intelligence regression suite.

Covers deterministic facial geometry, roll/pose handling, partial facial crop
profiles, APP-01 forehead/hairline abstention, APP-02 cheekbone proxy honesty,
APP-03 suitability per-subject readiness, VLM/MediaPipe reconciliation,
SharedFacialProfile authority & redaction, EXT-07 confusion matrix &
anatomical MAE separation, and carried-forward safety boundaries.
"""

from __future__ import annotations

from dataclasses import replace
from datetime import datetime, timedelta, timezone
import math
from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.ai.mediapipe_face_adapter import (
    ADAPTER_ID as MP_ADAPTER_ID,
    build_raw_mediapipe_output_from_landmarks,
    validate_and_extract_pose,
)
from app.ai.vision_appearance_adapter import (
    AppearanceAnalysisError,
    LEGACY_PROMPT_VERSION,
    OllamaVisionAppearanceAdapter,
    PRODUCTION_PROMPT_VERSION,
)
from app.application.facial_profile import (
    FacialProfileService,
    JOURNEY_REQUIRED_SUBJECTS,
)
from app.domain.facial_interpretation import (
    ALGORITHM_VERSION,
    FacialInterpretationEngine,
    InterpretationConfig,
    RawMediaPipeOutput,
)
from app.domain.facial_profile import (
    FACIAL_SUBJECT_KEYS,
    FacialAttributeEvidence,
    SharedFacialProfile,
    normalize_facial_shape,
    project_facial_result,
)
from app.domain.services.appearance_extraction_eval import (
    AppearanceFixtureEntry,
    AppearanceFixtureManifest,
    AppearanceRunResult,
    ExpectedAttribute,
    ModelRuntimeConfig,
    ObservedAttribute,
    evaluate_appearance_runs,
)
from app.domain.services.image_suitability import assess_face_suitability
from app.domain.skin_body_observations import validate_skin_reference


def _lm(x: float, y: float, z: float = 0.0) -> SimpleNamespace:
    return SimpleNamespace(x=x, y=y, z=z)


def _symmetric_landmarks() -> list[SimpleNamespace]:
    pts = [_lm(0.5, 0.5, 0.0) for _ in range(478)]
    pts[1] = _lm(0.50, 0.50, -0.05)
    pts[10] = _lm(0.50, 0.15, 0.0)
    pts[9] = _lm(0.50, 0.35, 0.0)
    pts[2] = _lm(0.50, 0.60, 0.0)
    pts[152] = _lm(0.50, 0.85, 0.0)
    pts[234] = _lm(0.25, 0.50, 0.0)
    pts[454] = _lm(0.75, 0.50, 0.0)
    pts[93] = _lm(0.28, 0.55, 0.0)
    pts[323] = _lm(0.72, 0.55, 0.0)
    pts[172] = _lm(0.32, 0.72, 0.0)
    pts[397] = _lm(0.68, 0.72, 0.0)
    pts[103] = _lm(0.30, 0.22, 0.0)
    pts[332] = _lm(0.70, 0.22, 0.0)
    pts[127] = _lm(0.26, 0.42, 0.0)
    pts[356] = _lm(0.74, 0.42, 0.0)
    pts[132] = _lm(0.29, 0.62, 0.0)
    pts[361] = _lm(0.71, 0.62, 0.0)
    pts[136] = _lm(0.35, 0.78, 0.0)
    pts[365] = _lm(0.65, 0.78, 0.0)
    return pts


def _neutral_pose(roll_deg: float = 0.0, yaw_deg: float = 0.0, pitch_deg: float = 0.0) -> dict:
    return {
        "yaw_deg": yaw_deg,
        "pitch_deg": pitch_deg,
        "roll_deg": roll_deg,
        "orthogonality_error": 0.001,
        "determinant": 1.0,
    }


def _rot_matrix(yaw_deg: float = 0.0, pitch_deg: float = 0.0, roll_deg: float = 0.0) -> list[list[float]]:
    y, p, r = math.radians(yaw_deg), math.radians(pitch_deg), math.radians(roll_deg)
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


# ---------------------------------------------------------------------------
# 1. Deterministic Geometry & Coordinate Audit
# ---------------------------------------------------------------------------


def test_non_square_aspect_ratio_and_coordinate_scaling():
    pts = _symmetric_landmarks()
    # In 800x600: face_width = 0.50*800 = 400px, face_height = 0.70*600 = 420px
    raw = build_raw_mediapipe_output_from_landmarks(
        landmarks=pts,
        width=800,
        height=600,
        pose=_neutral_pose(),
        model_version="test-v1",
    )
    assert raw.face_width_px == pytest.approx(400.0)
    assert raw.face_height_px == pytest.approx(420.0)
    assert raw.cheek_region_width_px == pytest.approx(0.44 * 800)
    assert raw.jaw_width_px == pytest.approx(0.36 * 800)

    res = FacialInterpretationEngine().interpret(raw)
    wl = res.profile.face_width_length.value
    assert wl["width_to_height_ratio"] == pytest.approx(round(400.0 / 420.0, 4))
    assert res.profile.cheekbones.value["cheek_to_face_width_ratio"] == pytest.approx(0.88)
    assert res.profile.jawline_chin.value["jaw_to_face_width_ratio"] == pytest.approx(0.72)
    # Physical mm/cm measurements must never be present
    for key in FACIAL_SUBJECT_KEYS:
        subj = res.profile.subject(key)
        raw_m = subj.raw_measurements or {}
        assert not any(k.endswith("_mm") or k.endswith("_cm") for k in raw_m)


def test_zero_denominators_invalid_dimensions_and_non_finite_coordinates():
    pts = _symmetric_landmarks()
    with pytest.raises(AppearanceAnalysisError, match="invalid_image"):
        build_raw_mediapipe_output_from_landmarks(
            landmarks=pts, width=0, height=500, pose=_neutral_pose(), model_version="v1"
        )

    pts_zero = _symmetric_landmarks()
    pts_zero[234] = _lm(0.50, 0.50)
    pts_zero[454] = _lm(0.50, 0.50)
    with pytest.raises(AppearanceAnalysisError, match="invalid_landmark_data"):
        build_raw_mediapipe_output_from_landmarks(
            landmarks=pts_zero, width=500, height=500, pose=_neutral_pose(), model_version="v1"
        )

    pts_nan = _symmetric_landmarks()
    pts_nan[93] = _lm(float("nan"), 0.55)
    with pytest.raises(AppearanceAnalysisError, match="invalid_landmark_data"):
        build_raw_mediapipe_output_from_landmarks(
            landmarks=pts_nan, width=500, height=500, pose=_neutral_pose(), model_version="v1"
        )

    # Non-finite symmetry deviation in RawMediaPipeOutput is safely ignored
    raw_bad_sym = RawMediaPipeOutput(
        landmark_count=478,
        expected_landmark_count=478,
        image_width=500,
        image_height=500,
        face_width_px=200.0,
        face_height_px=260.0,
        cheek_region_width_px=175.0,
        jaw_width_px=140.0,
        upper_face_width_px=160.0,
        upper_third_px=80.0,
        middle_third_px=90.0,
        lower_third_px=90.0,
        symmetry_pair_deviations=(float("nan"), -0.1),
        yaw_deg=0.0,
        pitch_deg=0.0,
        roll_deg=0.0,
        orthogonality_error=0.001,
        determinant=1.0,
    )
    res = FacialInterpretationEngine().interpret(raw_bad_sym)
    assert res.profile.facial_symmetry.status == "insufficient_evidence"


@pytest.mark.parametrize("roll", [0.0, 20.0, 45.0, -45.0])
@pytest.mark.parametrize("experimental", [False, True])
def test_roll_diagnostics_and_opt_in_geometry(roll, experimental):
    pose = validate_and_extract_pose(
        _rot_matrix(roll_deg=roll),
        enforce_experimental_roll_thresholds=experimental,
    )
    raw = build_raw_mediapipe_output_from_landmarks(
        landmarks=_symmetric_landmarks(), width=500, height=500, pose=pose,
        model_version="v1",
    )
    result = FacialInterpretationEngine(InterpretationConfig(
        enforce_experimental_roll_thresholds=experimental,
    )).interpret(raw)
    rejected = experimental and abs(roll) == 45.0
    limited = experimental and roll == 20.0
    assert pose["roll_deg"] == roll
    assert pose["experimental_roll_thresholds_enforced"] is experimental
    assert pose["pose_quality"] == (
        "geometry_rejected" if rejected else "geometry_limited" if limited else "geometry_eligible"
    )
    assert result.pose_evaluation.suitability == (
        "unsuitable_for_frontal" if rejected else "pose_limited" if limited else "frontal_suitable"
    )
    assert result.pose_evaluation.direction == ("tilted_roll" if rejected or limited else "frontal")
    assert result.pose_evaluation.recommended_action == (
        "request_frontal_photograph" if rejected else None
    )
    assert result.profile.face_proportions.status == (
        "insufficient_evidence" if rejected or limited else "estimated"
    )
    assert result.profile.face_width_length.status == result.profile.face_proportions.status
    assert result.profile.face_proportions.experimental is True
    symmetry = result.profile.facial_symmetry
    assert symmetry.status == ("estimated" if roll == 0.0 else "insufficient_evidence")
    if roll:
        assert symmetry.value is None
        assert symmetry.confidence is None
        assert symmetry.limitations
    quality = assess_face_suitability(
        face_count=1, pose_quality=result.pose_evaluation.suitability,
        facial_subject_statuses={key: ev.status for key, ev in result.profile.subjects_dict().items()},
    )
    if roll:
        assert quality.metadata["subject_assessability"]["facial_symmetry"].startswith("unassessable")
    assert ("pose_out_of_bounds" in quality.reasons) is rejected


def test_missing_pose_withholds_geometry_without_inventing_measurements():
    raw = build_raw_mediapipe_output_from_landmarks(
        landmarks=_symmetric_landmarks(), width=500, height=500,
        pose=_neutral_pose(), model_version="v1",
    )
    result = FacialInterpretationEngine().interpret(replace(raw, roll_deg=float("nan")))
    assert result.pose_evaluation.suitability == "unknown"
    assert result.pose_evaluation.roll_deg is None
    assert result.pose_evaluation.recommended_action is None
    assert result.raw_snapshot["roll_deg"] is None
    assert result.profile.face_proportions.confidence is None
    assert result.profile.facial_symmetry.value is None
    assert result.profile.facial_landmarks.value["landmark_count"] == len(_symmetric_landmarks())

    too_few = FacialInterpretationEngine().interpret(replace(raw, landmark_count=10))
    assert too_few.image_quality == "too_low"
    assert too_few.profile.face_proportions.status == "insufficient_evidence"
    assert too_few.profile.facial_symmetry.status == "insufficient_evidence"


def test_roll_invariant_symmetry():
    # Rotate symmetric landmarks by 10 degrees in-plane around (0.5, 0.5)
    pts = _symmetric_landmarks()
    theta = math.radians(10.0)
    cos_t, sin_t = math.cos(theta), math.sin(theta)
    rotated = []
    for pt in pts:
        dx, dy = pt.x - 0.5, pt.y - 0.5
        rotated.append(_lm(0.5 + dx * cos_t - dy * sin_t, 0.5 + dx * sin_t + dy * cos_t, pt.z))
    raw_rot10 = build_raw_mediapipe_output_from_landmarks(
        landmarks=rotated,
        width=500,
        height=500,
        pose=_neutral_pose(roll_deg=10.0),
        model_version="v1",
    )
    # Perpendicular midline projection preserves near-zero deviation under 10 deg roll
    assert all(d < 1e-6 for d in raw_rot10.symmetry_pair_deviations)


def test_partial_facial_crop_preserves_valid_midface_and_abstains_cropped_regions():
    pts = _symmetric_landmarks()
    # Crop lower face out of frame (chin 152 and jaw 172/397 below y=1.0)
    pts[152] = _lm(0.50, 1.15)
    pts[172] = _lm(0.32, 1.05)
    pts[397] = _lm(0.68, 1.05)

    raw = build_raw_mediapipe_output_from_landmarks(
        landmarks=pts,
        width=512,
        height=512,
        pose=_neutral_pose(),
        model_version="v1",
    )
    assert raw.lower_face_in_frame is False
    assert raw.midface_in_frame is True
    assert raw.upper_face_in_frame is True

    res = FacialInterpretationEngine().interpret(raw)
    assert res.profile.jawline_chin.status == "insufficient_evidence"
    assert res.profile.face_width_length.status == "insufficient_evidence"
    assert res.profile.face_proportions.status == "insufficient_evidence"
    # Midface cheekbones & landmarks remain valid in partial profile
    assert res.profile.cheekbones.status == "estimated"
    assert res.profile.cheekbones.raw_measurements["proxy_classification"] == "experimental_image_space_proxy"
    assert res.profile.cheekbones.raw_measurements["anatomical_bizygomatic_validated"] is False
    assert res.profile.facial_landmarks.status == "estimated"
    # APP-01 forehead never invents hairline
    assert res.profile.forehead.status == "insufficient_evidence"
    assert res.profile.forehead.raw_measurements["forehead_height_observable"] is False


# ---------------------------------------------------------------------------
# 2. Face Suitability Readiness & Multi-Subject Safety
# ---------------------------------------------------------------------------


def test_assess_face_suitability_per_subject_readiness():
    partial = assess_face_suitability(
        face_count=1,
        pose_quality="geometry_eligible",
        face_width_px=200.0,
        upper_face_visible=True,
        lower_face_visible=False,
        hairline_visible=False,
    )
    assert partial.assessable is True
    sa = partial.metadata["subject_assessability"]
    assert sa["face_shape"] == "assessable"
    assert sa["forehead"] == "unassessable_hairline_not_observed"
    assert sa["jawline_chin"] == "unassessable_lower_face_not_visible"
    assert sa["cheekbones"] == "assessable_experimental_proxy"
    assert sa["face_proportions"] == "unassessable_partial_crop"

    multi = assess_face_suitability(face_count=2)
    assert multi.assessable is False
    assert "ambiguous_subject" in multi.reasons
    assert all(v == "unassessable" for v in multi.metadata["subject_assessability"].values())


# ---------------------------------------------------------------------------
# 3. Semantic Face Shape, SharedFacialProfile, Redaction & Carried-Forward Safety
# ---------------------------------------------------------------------------


def test_face_shape_normalization_and_production_prompt_boundary():
    assert normalize_facial_shape("rectangle") == "rectangular"
    assert normalize_facial_shape("OVAL") == "oval"
    assert normalize_facial_shape("unknown_shape") is None
    assert PRODUCTION_PROMPT_VERSION == LEGACY_PROMPT_VERSION == "appearance-prompt-v1"
    adapter = OllamaVisionAppearanceAdapter(chat_fn=lambda **_: {"face_shape": "rectangle", "confidence": 0.8})
    assert adapter._prompt_version == "appearance-prompt-v1"


def test_shared_facial_profile_redaction_and_authority():
    raw = build_raw_mediapipe_output_from_landmarks(
        landmarks=_symmetric_landmarks(),
        width=512,
        height=512,
        pose=_neutral_pose(),
        model_version="v1",
    )
    profile = FacialInterpretationEngine().interpret(raw).profile
    wire = profile.to_wire_dict()
    assert "raw_measurements_snapshot" not in wire
    for subj in wire["subjects"].values():
        assert "raw_measurements" not in subj
        assert "evidence" not in subj
        assert "summary" not in subj

    # project_facial_result strips diagnostics from stored snapshots
    projected = project_facial_result({"facialProfile": profile.to_dict()})
    assert "raw_measurements_snapshot" not in projected["facialProfile"]

    # Manual correction authority is never overwritten by AI output
    svc = FacialProfileService()
    confirmed = SharedFacialProfile(
        face_shape=FacialAttributeEvidence(
            value="heart", status="confirmed", source="user", confirmed_by_user=True
        )
    )
    incoming_ai = SharedFacialProfile(
        face_shape=FacialAttributeEvidence(
            value="oval", status="estimated", source="ollama-vision-v1", confidence=0.95
        )
    )
    merged = svc.merge_profiles(confirmed, incoming_ai)
    assert merged.face_shape.value == "heart"
    assert merged.face_shape.confirmed_by_user is True

    # Journey contract preserved
    assert JOURNEY_REQUIRED_SUBJECTS["initial"] == ("face_shape",)
    assert JOURNEY_REQUIRED_SUBJECTS["hairstyle"] == (
        "face_shape",
        "face_proportions",
        "face_width_length",
        "facial_landmarks",
    )
    assert JOURNEY_REQUIRED_SUBJECTS["beard"] == ("face_shape",)
    assert JOURNEY_REQUIRED_SUBJECTS["grooming"] == ("face_shape",)


def test_skin_reference_approval_and_ext07_b01_reconciliation():
    res = validate_skin_reference(
        {f"w0{i}": f"Warm {i}" for i in range(6)} | {f"c0{i}": f"Cool {i}" for i in range(6)},
        reference_source="test",
        version="1.0",
        calibration_provenance=None,
        owner_approved=True,
        production_authorized=True,
    )
    # Without calibration_provenance, is_calibrated=False -> is_production_authorized=False
    assert res.is_runtime_ready is True
    assert res.is_owner_approved is True
    assert res.is_calibrated is False
    assert res.is_production_authorized is False

    # EXT-07: B01_base triangle vs rectangle prediction -> incorrect_prediction + confusion matrix
    manifest = AppearanceFixtureManifest(
        manifest_version="1.0",
        created_at="2026-12-11T00:00:00Z",
        fixtures=(
            AppearanceFixtureEntry(
                fixture_id="B01_base",
                asset_sha256="sha-b01",
                fixture_category="synthetic_contract",
                evaluation_split="contract_only",
                consent_status="synthetic_generated",
                source_rights="synthetic",
                capture_type="full_body",
                supported_domains=("body",),
                expected_attributes=(
                    ExpectedAttribute(
                        attribute="bodyShape",
                        domain="body",
                        assessable=True,
                        expected_value="triangle",
                        ground_truth_status="known",
                    ),
                ),
            ),
            AppearanceFixtureEntry(
                fixture_id="F01_geom",
                asset_sha256="sha-f01",
                fixture_category="synthetic_contract",
                evaluation_split="contract_only",
                consent_status="synthetic_generated",
                source_rights="synthetic",
                capture_type="face_frontal",
                supported_domains=("face",),
                expected_attributes=(
                    ExpectedAttribute(
                        attribute="width_to_height_ratio",
                        domain="face",
                        assessable=True,
                        expected_numeric=0.80,
                        ground_truth_status="derived_geometric",
                    ),
                ),
            ),
        ),
    )
    runs = (
        AppearanceRunResult(
            fixture_id="B01_base",
            run_index=1,
            observations=(
                ObservedAttribute(
                    attribute="bodyShape",
                    domain="body",
                    emitted=True,
                    predicted_value="rectangle",
                    confidence=0.8,
                ),
            ),
        ),
        AppearanceRunResult(
            fixture_id="F01_geom",
            run_index=1,
            observations=(
                ObservedAttribute(
                    attribute="width_to_height_ratio",
                    domain="face",
                    emitted=True,
                    predicted_numeric=0.84,
                ),
            ),
        ),
    )
    report = evaluate_appearance_runs(
        manifest,
        runs,
        ModelRuntimeConfig(adapter_id="test", model_name="test"),
    )
    body_rep = report["domains"]["body"]
    assert body_rep["outcomes"].get("incorrect_confident_prediction", 0) == 1
    assert body_rep["confusion_matrix"] == {"triangle": {"rectangle": 1}}

    face_rep = report["domains"]["face"]
    assert face_rep["metrics"]["mae"] is None
    assert face_rep["metrics"]["normalized_ratio_mae"] == pytest.approx(0.04)
    assert face_rep["metrics"]["mean_relative_error"] == pytest.approx(0.05)
    assert face_rep["geometry_diagnostics"]["anatomical_mae_available"] is False
