"""Facial Interpretation Engine — semantic layer between MediaPipe and User Model.

Architecture principle:
    **MediaPipe measures. The interpretation engine explains. The User Model remembers.**

Pure Python (no FastAPI, no SQLAlchemy, no HTTP — BA-3).

Responsibilities:
1. Receive raw MediaPipe output (or a preserved numerical snapshot for reprocessing).
2. Validate measurements and coordinate conventions (including yaw-sign calibration).
3. Normalize geometry using appropriate reference landmarks.
4. Evaluate pose and image quality.
5. Determine which measurements are reliable enough to interpret.
6. Convert validated measurements into meaningful semantic attributes.
7. Attach evidence-derived confidence, factual evidence, limitations, and provenance.
8. Return a ``FacialInterpretationResult`` containing the interpreted
   ``SharedFacialProfile`` and preserved supporting numerical measurements.
9. Support reprocessing when interpretation rules or calibration thresholds improve.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
import math
from typing import Any, Mapping, Optional

from app.domain.facial_profile import FacialAttributeEvidence, SharedFacialProfile

ALGORITHM_VERSION = "facial-interpretation-v1.0.2"
DEFAULT_INTERPRETER_SOURCE = "mediapipe-face-landmarker-v1"
EXPECTED_LANDMARK_COUNT = 478


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _finite_positive(val: Any) -> Optional[float]:
    if isinstance(val, (int, float)) and not isinstance(val, bool):
        f = float(val)
        if math.isfinite(f) and f > 0.0:
            return f
    return None


def _finite_float(val: Any) -> Optional[float]:
    if isinstance(val, (int, float)) and not isinstance(val, bool):
        f = float(val)
        if math.isfinite(f):
            return f
    return None


def _normalized_ratio(value: Optional[float], reference: Optional[float]) -> Optional[float]:
    if value is None or reference is None or reference <= 0.0:
        return None
    ratio = value / reference
    return round(ratio, 4) if math.isfinite(ratio) else None


@dataclass(frozen=True)
class ThresholdBand:
    """Explicitly versioned and provenance-tagged interpretation threshold."""

    low: float
    high: float
    calibrated: bool = False
    validation_source: str = "provisional_uncalibrated_proxy"


@dataclass(frozen=True)
class InterpretationConfig:
    """Configuration and calibration thresholds for the Facial Interpretation Engine.

    Thresholds are explicit and tagged with ``calibrated`` / ``validation_source``
    so provisional image-space proxies are never presented as established anatomical facts.
    """

    algorithm_version: str = ALGORITHM_VERSION
    # Pose thresholds (degrees)
    frontal_max_yaw_deg: float = 10.0
    frontal_max_pitch_deg: float = 15.0
    frontal_max_roll_deg: float = 15.0
    limited_max_yaw_deg: float = 25.0
    limited_max_pitch_deg: float = 20.0
    substantial_turn_yaw_deg: float = 30.0
    max_symmetry_rotation_deg: float = 15.0
    enforce_experimental_roll_thresholds: bool = False
    limited_max_roll_deg: float = 30.0
    # Image quality thresholds (pixels)
    min_adequate_face_width_px: float = 48.0
    min_usable_face_width_px: float = 24.0
    max_orthogonality_error: float = 0.05
    # Provisional ratio thresholds (explicitly marked uncalibrated until validated)
    width_to_height_band: ThresholdBand = field(
        default_factory=lambda: ThresholdBand(
            low=0.72,
            high=0.84,
            calibrated=False,
            validation_source="provisional_image_space_proxy",
        )
    )
    jaw_to_face_width_band: ThresholdBand = field(
        default_factory=lambda: ThresholdBand(
            low=0.68,
            high=0.78,
            calibrated=False,
            validation_source="provisional_image_space_proxy",
        )
    )
    cheek_to_face_width_band: ThresholdBand = field(
        default_factory=lambda: ThresholdBand(
            low=0.82,
            high=0.92,
            calibrated=False,
            validation_source="provisional_image_space_proxy",
        )
    )
    symmetry_deviation_band: ThresholdBand = field(
        default_factory=lambda: ThresholdBand(
            low=0.04,
            high=0.10,
            calibrated=False,
            validation_source="provisional_image_space_proxy",
        )
    )


class InvalidFacialSnapshot(ValueError):
    """Stored facial measurements cannot be safely reinterpreted."""


@dataclass(frozen=True)
class RawMediaPipeOutput:
    """Validated raw measurement payload emitted by MediaPipeFaceLandmarkerAdapter.

    Contains only numerical measurements, landmark coordinates, transformation
    pose angles, and coordinate-convention metadata — never semantic interpretations.
    """

    landmark_count: int
    expected_landmark_count: int
    image_width: int
    image_height: int
    # Key landmark pixel distances / coordinates computed by MediaPipe adapter
    face_width_px: float
    face_height_px: float
    cheek_region_width_px: float
    jaw_width_px: float
    upper_face_width_px: float
    upper_third_px: float
    middle_third_px: float
    lower_third_px: float
    symmetry_pair_deviations: tuple[float, ...]
    # Transformation matrix pose angles & validation metrics
    yaw_deg: float
    pitch_deg: float
    roll_deg: float
    orthogonality_error: float
    determinant: float
    # Region visibility flags (landmarks within [0, 1] image frame)
    upper_face_in_frame: bool = True
    midface_in_frame: bool = True
    lower_face_in_frame: bool = True
    # Coordinate-sign calibration metadata
    yaw_sign_calibrated: bool = True
    yaw_left_is_negative: bool = True
    coordinate_convention: str = "mediapipe_image_right_handed_v1"
    # Provenance
    adapter_id: str = DEFAULT_INTERPRETER_SOURCE
    model_version: str = "unknown"
    source_run_id: Optional[str] = None
    capture_timestamp: Optional[str] = None
    analysis_timestamp: Optional[str] = None

    def to_snapshot(self) -> dict[str, Any]:
        """Serialize numerical measurements for audit and future reprocessing."""
        return {
            "snapshot_version": "raw-mediapipe-snapshot-v1",
            "landmark_count": self.landmark_count,
            "expected_landmark_count": self.expected_landmark_count,
            "image_width": self.image_width,
            "image_height": self.image_height,
            "face_width_px": round(self.face_width_px, 4),
            "face_height_px": round(self.face_height_px, 4),
            "cheek_region_width_px": round(self.cheek_region_width_px, 4),
            "jaw_width_px": round(self.jaw_width_px, 4),
            "upper_face_width_px": round(self.upper_face_width_px, 4),
            "upper_third_px": round(self.upper_third_px, 4),
            "middle_third_px": round(self.middle_third_px, 4),
            "lower_third_px": round(self.lower_third_px, 4),
            "symmetry_pair_deviations": [round(d, 6) for d in self.symmetry_pair_deviations],
            "yaw_deg": round(self.yaw_deg, 4) if _finite_float(self.yaw_deg) is not None else None,
            "pitch_deg": round(self.pitch_deg, 4) if _finite_float(self.pitch_deg) is not None else None,
            "roll_deg": round(self.roll_deg, 4) if _finite_float(self.roll_deg) is not None else None,
            "orthogonality_error": round(self.orthogonality_error, 6),
            "determinant": round(self.determinant, 6),
            "upper_face_in_frame": self.upper_face_in_frame,
            "midface_in_frame": self.midface_in_frame,
            "lower_face_in_frame": self.lower_face_in_frame,
            "yaw_sign_calibrated": self.yaw_sign_calibrated,
            "yaw_left_is_negative": self.yaw_left_is_negative,
            "coordinate_convention": self.coordinate_convention,
            "adapter_id": self.adapter_id,
            "model_version": self.model_version,
            "source_run_id": self.source_run_id,
            "capture_timestamp": self.capture_timestamp,
            "analysis_timestamp": self.analysis_timestamp,
        }

    @classmethod
    def from_snapshot(cls, data: Mapping[str, Any]) -> "RawMediaPipeOutput":
        """Reconstruct ``RawMediaPipeOutput`` from a persisted snapshot."""
        yaw = _finite_float(data.get("yaw_deg"))
        pitch = _finite_float(data.get("pitch_deg"))
        roll = _finite_float(data.get("roll_deg"))
        orthogonality_error = _finite_float(data.get("orthogonality_error"))
        if (
            yaw is None or pitch is None or roll is None
            or orthogonality_error is None or orthogonality_error < 0
        ):
            raise InvalidFacialSnapshot("Snapshot is missing valid pose measurements")
        raw_devs = data.get("symmetry_pair_deviations")
        devs = ()
        if isinstance(raw_devs, (list, tuple)) and all(
            (deviation := _finite_float(value)) is not None and deviation >= 0
            for value in raw_devs
        ):
            devs = tuple(float(value) for value in raw_devs)
        return cls(
            landmark_count=int(data.get("landmark_count", 0)),
            expected_landmark_count=int(
                data.get("expected_landmark_count", EXPECTED_LANDMARK_COUNT)
            ),
            image_width=int(data.get("image_width", 0)),
            image_height=int(data.get("image_height", 0)),
            face_width_px=float(data.get("face_width_px", 0.0)),
            face_height_px=float(data.get("face_height_px", 0.0)),
            cheek_region_width_px=float(data.get("cheek_region_width_px", 0.0)),
            jaw_width_px=float(data.get("jaw_width_px", 0.0)),
            upper_face_width_px=float(data.get("upper_face_width_px", 0.0)),
            upper_third_px=float(data.get("upper_third_px", 0.0)),
            middle_third_px=float(data.get("middle_third_px", 0.0)),
            lower_third_px=float(data.get("lower_third_px", 0.0)),
            symmetry_pair_deviations=devs,
            yaw_deg=yaw,
            pitch_deg=pitch,
            roll_deg=roll,
            orthogonality_error=orthogonality_error,
            determinant=float(data.get("determinant", 1.0)),
            upper_face_in_frame=data.get("upper_face_in_frame", True) is True,
            midface_in_frame=data.get("midface_in_frame", True) is True,
            lower_face_in_frame=data.get("lower_face_in_frame", True) is True,
            yaw_sign_calibrated=(
                data.get("yaw_sign_calibrated") is True
                and isinstance(data.get("yaw_left_is_negative"), bool)
            ),
            yaw_left_is_negative=data.get("yaw_left_is_negative") is True,
            coordinate_convention=str(
                data.get("coordinate_convention", "mediapipe_image_right_handed_v1")
            ),
            adapter_id=str(data.get("adapter_id", DEFAULT_INTERPRETER_SOURCE)),
            model_version=str(data.get("model_version", "unknown")),
            source_run_id=(
                str(data["source_run_id"])
                if data.get("source_run_id") is not None
                else None
            ),
            capture_timestamp=(
                str(data["capture_timestamp"])
                if data.get("capture_timestamp") is not None
                else None
            ),
            analysis_timestamp=(
                str(data["analysis_timestamp"])
                if data.get("analysis_timestamp") is not None
                else None
            ),
        )


@dataclass(frozen=True)
class PoseEvaluation:
    """Calibrated head pose and capture suitability evaluation."""

    suitability: str  # "frontal_suitable" | "pose_limited" | "unsuitable_for_frontal" | "unknown"
    direction: str
    yaw_deg: float | None
    pitch_deg: float | None
    roll_deg: float | None
    max_abs_deg: float | None
    yaw_sign_calibrated: bool
    summary: str
    recommended_action: Optional[str] = None


@dataclass(frozen=True)
class FacialInterpretationResult:
    """Output of the Facial Interpretation Engine."""

    profile: SharedFacialProfile
    pose_evaluation: PoseEvaluation
    image_quality: str  # "adequate" | "low_resolution" | "too_low"
    algorithm_version: str
    raw_snapshot: dict[str, Any]


class FacialInterpretationEngine:
    """Converts validated raw MediaPipe measurements into semantic facial
    attributes with explicit confidence, evidence, limitations, and provenance.
    """

    def __init__(self, config: Optional[InterpretationConfig] = None) -> None:
        self._cfg = config or InterpretationConfig()

    @property
    def algorithm_version(self) -> str:
        return self._cfg.algorithm_version

    def evaluate_pose(self, raw: RawMediaPipeOutput) -> PoseEvaluation:
        """Evaluate head pose suitability and calibrated left/right direction."""
        yaw = _finite_float(raw.yaw_deg)
        pitch = _finite_float(raw.pitch_deg)
        roll = _finite_float(raw.roll_deg)
        if yaw is None or pitch is None or roll is None:
            return PoseEvaluation(
                suitability="unknown",
                direction="unknown",
                yaw_deg=yaw,
                pitch_deg=pitch,
                roll_deg=roll,
                max_abs_deg=None,
                yaw_sign_calibrated=raw.yaw_sign_calibrated,
                summary="Head pose could not be established from the available measurements.",
            )

        yaw_abs = abs(yaw)
        pitch_abs = abs(pitch)
        roll_abs = abs(roll)
        max_abs = round(max(yaw_abs, pitch_abs, roll_abs), 2)

        roll_eligible = (
            roll_abs <= self._cfg.frontal_max_roll_deg
            if self._cfg.enforce_experimental_roll_thresholds
            else True
        )
        roll_limited = (
            roll_abs <= self._cfg.limited_max_roll_deg
            if self._cfg.enforce_experimental_roll_thresholds
            else True
        )

        if (
            yaw_abs <= self._cfg.frontal_max_yaw_deg
            and pitch_abs <= self._cfg.frontal_max_pitch_deg
            and roll_eligible
        ):
            suitability = "frontal_suitable"
        elif (
            yaw_abs <= self._cfg.limited_max_yaw_deg
            and pitch_abs <= self._cfg.limited_max_pitch_deg
            and roll_limited
        ):
            suitability = "pose_limited"
        else:
            suitability = "unsuitable_for_frontal"

        # Calibrated direction interpretation
        if not raw.yaw_sign_calibrated:
            direction = (
                "yaw_offset_uncalibrated"
                if yaw_abs > self._cfg.frontal_max_yaw_deg
                else "frontal_uncalibrated_sign"
            )
            if suitability == "unsuitable_for_frontal":
                summary = (
                    f"Substantial head rotation ({yaw:.1f}° yaw, uncalibrated sign convention); "
                    "unsuitable for frontal measurements. Request a frontal photograph if frontal analysis is required."
                )
            elif suitability == "pose_limited":
                summary = (
                    f"Moderate head rotation ({yaw:.1f}° yaw, uncalibrated sign convention); "
                    "frontal geometry reliability is limited."
                )
            else:
                summary = "Head pose is approximately frontal (yaw sign uncalibrated)."
        else:
            if yaw_abs <= self._cfg.frontal_max_yaw_deg:
                direction = "frontal"
                if pitch_abs > self._cfg.frontal_max_pitch_deg:
                    direction = "tilted_up" if pitch > 0 else "tilted_down"
                elif (
                    self._cfg.enforce_experimental_roll_thresholds
                    and roll_abs > self._cfg.frontal_max_roll_deg
                ):
                    direction = "tilted_roll"
            else:
                turned_left = (yaw < 0) if raw.yaw_left_is_negative else (yaw > 0)
                if yaw_abs >= self._cfg.substantial_turn_yaw_deg:
                    direction = (
                        "turned_substantially_left"
                        if turned_left
                        else "turned_substantially_right"
                    )
                else:
                    direction = "turned_left" if turned_left else "turned_right"

            if suitability == "unsuitable_for_frontal":
                dir_phrase = {
                    "turned_substantially_left": "Head turned substantially to the left",
                    "turned_substantially_right": "Head turned substantially to the right",
                    "turned_left": "Head turned to the left",
                    "turned_right": "Head turned to the right",
                    "tilted_up": "Head tilted upward",
                    "tilted_down": "Head tilted downward",
                    "tilted_roll": "Head tilted sideways (roll)",
                }.get(direction, "Head rotated away from frontal")
                summary = (
                    f"{dir_phrase} ({yaw:.1f}° yaw, {pitch:.1f}° pitch); "
                    "unsuitable for frontal measurements. Request a frontal photograph if frontal analysis is required."
                )
            elif suitability == "pose_limited":
                dir_phrase = {
                    "turned_left": "Head slightly turned to the left",
                    "turned_right": "Head slightly turned to the right",
                }.get(direction, "Head slightly angled")
                summary = (
                    f"{dir_phrase} ({yaw:.1f}° yaw, {pitch:.1f}° pitch); "
                    "frontal facial geometry is limited."
                )
            else:
                summary = (
                    f"Head pose ({yaw:.1f}° yaw, {pitch:.1f}° pitch, {roll:.1f}° roll). "
                    "Yaw and pitch support provisional image-space estimation; each observation has separate evidence requirements."
                )

        rec_action = (
            "request_frontal_photograph"
            if suitability == "unsuitable_for_frontal"
            else None
        )

        return PoseEvaluation(
            suitability=suitability,
            direction=direction,
            yaw_deg=round(yaw, 2),
            pitch_deg=round(pitch, 2),
            roll_deg=round(roll, 2),
            max_abs_deg=max_abs,
            yaw_sign_calibrated=raw.yaw_sign_calibrated,
            summary=summary,
            recommended_action=rec_action,
        )

    def _evaluate_image_quality(self, raw: RawMediaPipeOutput) -> str:
        fw = _finite_positive(raw.face_width_px)
        fh = _finite_positive(raw.face_height_px)
        if (
            fw is None
            or fh is None
            or raw.image_width <= 0
            or raw.image_height <= 0
            or raw.landmark_count < 468
            or raw.orthogonality_error > self._cfg.max_orthogonality_error
        ):
            return "too_low"
        if fw < self._cfg.min_usable_face_width_px:
            return "too_low"
        if fw < self._cfg.min_adequate_face_width_px:
            return "low_resolution"
        return "adequate"

    def _compute_evidence_confidence(
        self,
        *,
        pose: PoseEvaluation,
        image_quality: str,
        raw: RawMediaPipeOutput,
        base_ceiling: float,
    ) -> Optional[float]:
        """Compute transparent, evidence-derived confidence (never fabricated)."""
        if pose.suitability != "frontal_suitable" or image_quality == "too_low":
            return None

        # Pose alignment factor: 1.0 at 0 deg, decaying toward 0.70 near boundary
        if pose.yaw_deg is None or pose.pitch_deg is None:
            return None
        yaw_ratio = min(1.0, abs(pose.yaw_deg) / max(1.0, self._cfg.frontal_max_yaw_deg))
        pitch_ratio = min(
            1.0, abs(pose.pitch_deg) / max(1.0, self._cfg.frontal_max_pitch_deg)
        )
        pose_factor = 1.0 - 0.20 * max(yaw_ratio, pitch_ratio)

        # Scale factor: ramps from 0.70 at 24px to 1.0 at 120px+
        scale_factor = min(1.0, max(0.70, raw.face_width_px / 120.0))

        # Matrix quality factor
        ortho_factor = max(0.85, 1.0 - raw.orthogonality_error * 2.0)

        res_penalty = 0.85 if image_quality == "low_resolution" else 1.0

        conf = base_ceiling * pose_factor * scale_factor * ortho_factor * res_penalty
        return round(max(0.10, min(base_ceiling, conf)), 3)

    def interpret(
        self,
        raw: RawMediaPipeOutput,
        *,
        reprocess_timestamp: Optional[str] = None,
    ) -> FacialInterpretationResult:
        """Interpret raw MediaPipe measurements into a ``SharedFacialProfile``."""
        ts = reprocess_timestamp or raw.analysis_timestamp or _now_iso()
        cap_ts = raw.capture_timestamp
        snapshot = raw.to_snapshot()

        pose = self.evaluate_pose(raw)
        image_quality = self._evaluate_image_quality(raw)

        # Normalized ratios (computed only from finite positive references)
        fw = _finite_positive(raw.face_width_px)
        fh = _finite_positive(raw.face_height_px)
        cw = _finite_positive(raw.cheek_region_width_px)
        jw = _finite_positive(raw.jaw_width_px)
        ufw = _finite_positive(raw.upper_face_width_px)

        upper = _finite_positive(raw.upper_third_px)
        middle = _finite_positive(raw.middle_third_px)
        lower = _finite_positive(raw.lower_third_px)
        thirds_val = None
        if upper is not None and middle is not None and lower is not None:
            thirds_total = upper + middle + lower
            if math.isfinite(thirds_total) and thirds_total > 0.0:
                thirds_val = {
                    "upper": round(upper / thirds_total, 4),
                    "middle": round(middle / thirds_total, 4),
                    "lower": round(lower / thirds_total, 4),
                }

        wh_ratio = _normalized_ratio(fw, fh)
        jaw_to_face = _normalized_ratio(jw, fw)
        jaw_to_cheek = _normalized_ratio(jw, cw)
        jaw_norm_h = _normalized_ratio(jw, fh)
        cheek_to_face = _normalized_ratio(cw, fw)
        cheek_norm_h = _normalized_ratio(cw, fh)
        upper_norm_h = _normalized_ratio(ufw, fh)
        upper_to_face = _normalized_ratio(ufw, fw)

        frontal_usable = (
            pose.suitability == "frontal_suitable" and image_quality != "too_low"
        )
        full_face_in_frame = (
            raw.upper_face_in_frame and raw.midface_in_frame and raw.lower_face_in_frame
        )
        if pose.suitability == "unknown" and image_quality != "too_low":
            eq = "unknown"
        elif not frontal_usable:
            eq = "poor" if pose.suitability == "unsuitable_for_frontal" or image_quality == "too_low" else "limited"
        elif image_quality == "low_resolution":
            eq = "limited"
        else:
            eq = "moderate"

        unsuitable_reason = (
            pose.summary
            if pose.suitability != "frontal_suitable"
            else "Image resolution or landmark geometry is too low for reliable interpretation."
        )

        # ------------------------------------------------------------------
        # Subject 1: Face Shape — never equated directly with W:H ratio
        # ------------------------------------------------------------------
        face_shape_ev = FacialAttributeEvidence(
            value=None,
            status="insufficient_evidence",
            source=raw.adapter_id,
            source_run_id=raw.source_run_id,
            capture_timestamp=cap_ts,
            analysis_timestamp=ts,
            confidence=None,
            evidence_quality=eq,
            model_version=raw.model_version,
            algorithm_version=self._cfg.algorithm_version,
            confirmed_by_user=False,
            summary="Face shape cannot be determined from 2D landmark ratios alone.",
            evidence=(
                "Width-to-height ratio is not equated with a face-shape classification.",
            ),
            limitations=(
                "Landmark geometry provides image-space ratios only; face shape requires validated multi-feature classification or user confirmation.",
            ),
            raw_measurements={"width_to_height_ratio": wh_ratio},
            experimental=True,
        )

        # ------------------------------------------------------------------
        # Subject 2: Face Proportions
        # ------------------------------------------------------------------
        prop_conf = self._compute_evidence_confidence(
            pose=pose, image_quality=image_quality, raw=raw, base_ceiling=0.70
        )
        if frontal_usable and full_face_in_frame and thirds_val is not None and wh_ratio is not None:
            band = self._cfg.width_to_height_band
            if wh_ratio < band.low:
                prop_label = "relatively_elongated"
                prop_desc = f"Relatively elongated facial proportions (image-space width-to-height ratio {wh_ratio:.2f})."
            elif wh_ratio > band.high:
                prop_label = "relatively_broad"
                prop_desc = f"Relatively broad facial proportions (image-space width-to-height ratio {wh_ratio:.2f})."
            else:
                prop_label = "balanced_proportions"
                prop_desc = f"Balanced facial width-to-height proportions (image-space ratio {wh_ratio:.2f})."

            proportions_ev = FacialAttributeEvidence(
                value={
                    "classification": prop_label,
                    "thirds": thirds_val,
                    "upper_to_face_width_ratio": upper_to_face,
                    "jaw_to_cheek_ratio": jaw_to_cheek,
                },
                status="estimated",
                source=raw.adapter_id,
                source_run_id=raw.source_run_id,
                capture_timestamp=cap_ts,
                analysis_timestamp=ts,
                confidence=prop_conf,
                evidence_quality=eq,
                model_version=raw.model_version,
                algorithm_version=self._cfg.algorithm_version,
                summary=prop_desc,
                evidence=(
                    f"Frontal pose ({pose.yaw_deg:.1f}° yaw, {pose.pitch_deg:.1f}° pitch).",
                    f"Threshold band [{band.low:.2f}, {band.high:.2f}] ({band.validation_source}).",
                ),
                limitations=(
                    "Image-space vertical thirds and ratio proxies; not validated against anatomical ground truth.",
                    "Does not directly imply a face-shape classification.",
                ),
                raw_measurements={
                    "thirds": thirds_val,
                    "width_to_height_ratio": wh_ratio,
                    "upper_to_face_width_ratio": upper_to_face,
                    "jaw_to_cheek_ratio": jaw_to_cheek,
                },
                experimental=True,
            )
        else:
            proportions_ev = FacialAttributeEvidence(
                value=None,
                status="insufficient_evidence",
                source=raw.adapter_id,
                source_run_id=raw.source_run_id,
                capture_timestamp=cap_ts,
                analysis_timestamp=ts,
                confidence=None,
                evidence_quality=eq,
                model_version=raw.model_version,
                algorithm_version=self._cfg.algorithm_version,
                summary=f"Facial proportions: insufficient evidence. {unsuitable_reason}",
                evidence=(f"Pose suitability: {pose.suitability} ({pose.direction}).",),
                limitations=(unsuitable_reason,),
                raw_measurements={"thirds": thirds_val, "width_to_height_ratio": wh_ratio},
                experimental=True,
            )

        # ------------------------------------------------------------------
        # Subject 3: Face Width and Length
        # ------------------------------------------------------------------
        wl_conf = self._compute_evidence_confidence(
            pose=pose, image_quality=image_quality, raw=raw, base_ceiling=0.72
        )
        if frontal_usable and full_face_in_frame and wh_ratio is not None:
            band = self._cfg.width_to_height_band
            if wh_ratio < band.low:
                wl_label = "relatively_elongated"
            elif wh_ratio > band.high:
                wl_label = "relatively_broad"
            else:
                wl_label = "moderate_width_to_length"
            width_length_ev = FacialAttributeEvidence(
                value={
                    "interpretation": wl_label,
                    "width_to_height_ratio": wh_ratio,
                    "capture_suitability": pose.suitability,
                },
                status="estimated",
                source=raw.adapter_id,
                source_run_id=raw.source_run_id,
                capture_timestamp=cap_ts,
                analysis_timestamp=ts,
                confidence=wl_conf,
                evidence_quality=eq,
                model_version=raw.model_version,
                algorithm_version=self._cfg.algorithm_version,
                summary=f"Facial width-to-length is {wl_label.replace('_', ' ')} (ratio {wh_ratio:.2f}).",
                evidence=(
                    f"Normalized from face width {fw:.1f}px and face height {fh:.1f}px.",
                    f"Provisional ratio band [{band.low:.2f}, {band.high:.2f}] ({band.validation_source}).",
                ),
                limitations=(
                    "2D image-space pixel distance and ratio; subject to camera focal length and pose.",
                ),
                raw_measurements={
                    "facial_width_px": round(fw, 2),
                    "facial_height_px": round(fh, 2),
                    "width_to_height_ratio": wh_ratio,
                },
                experimental=True,
            )
        else:
            width_length_ev = FacialAttributeEvidence(
                value=None,
                status="insufficient_evidence",
                source=raw.adapter_id,
                source_run_id=raw.source_run_id,
                capture_timestamp=cap_ts,
                analysis_timestamp=ts,
                confidence=None,
                evidence_quality=eq,
                model_version=raw.model_version,
                algorithm_version=self._cfg.algorithm_version,
                summary=f"Face width and length: insufficient evidence. {unsuitable_reason}",
                evidence=(f"Pose suitability: {pose.suitability}.",),
                limitations=(unsuitable_reason,),
                raw_measurements={
                    "facial_width_px": round(fw, 2) if fw else None,
                    "facial_height_px": round(fh, 2) if fh else None,
                    "width_to_height_ratio": wh_ratio,
                },
                experimental=True,
            )

        # ------------------------------------------------------------------
        # Subject 4: Forehead Characteristics (do NOT invent a hairline)
        # ------------------------------------------------------------------
        forehead_limitations = [
            "Upper-face width proxy (landmarks 103-332) only; true hairline boundary is not observed by MediaPipe Face Landmarker.",
        ]
        if not raw.upper_face_in_frame:
            forehead_limitations.append(
                "Upper face landmarks (10, 103, 332) are outside the image frame."
            )
        forehead_ev = FacialAttributeEvidence(
            value=None,
            status="insufficient_evidence",
            source=raw.adapter_id,
            source_run_id=raw.source_run_id,
            capture_timestamp=cap_ts,
            analysis_timestamp=ts,
            confidence=None,
            evidence_quality=eq,
            model_version=raw.model_version,
            algorithm_version=self._cfg.algorithm_version,
            summary="Forehead: insufficient evidence. True hairline boundary is not observed by MediaPipe Face Landmarker.",
            evidence=("forehead_height_observable=False",),
            limitations=tuple(forehead_limitations),
            raw_measurements={
                "forehead_width_proxy_normalized": upper_norm_h if raw.upper_face_in_frame else None,
                "forehead_height_observable": False,
                "upper_face_in_frame": raw.upper_face_in_frame,
            },
            experimental=True,
        )

        # ------------------------------------------------------------------
        # Subject 5: Jawline and Chin
        # ------------------------------------------------------------------
        jaw_conf = self._compute_evidence_confidence(
            pose=pose, image_quality=image_quality, raw=raw, base_ceiling=0.68
        )
        if frontal_usable and raw.midface_in_frame and raw.lower_face_in_frame and jaw_to_face is not None:
            jband = self._cfg.jaw_to_face_width_band
            if jaw_to_face < jband.low:
                jaw_label = "moderately_tapered"
                jaw_desc = f"Jawline appears relatively narrow / moderately tapered (jaw-to-face width ratio {jaw_to_face:.2f})."
            elif jaw_to_face > jband.high:
                jaw_label = "relatively_broad"
                jaw_desc = f"Jawline appears relatively broad (jaw-to-face width ratio {jaw_to_face:.2f})."
            else:
                jaw_label = "moderate_jaw_width"
                jaw_desc = f"Jawline appears moderate in width relative to facial width (ratio {jaw_to_face:.2f})."

            jawline_ev = FacialAttributeEvidence(
                value={
                    "interpretation": jaw_label,
                    "jaw_to_face_width_ratio": jaw_to_face,
                    "lower_face_ratio": thirds_val["lower"] if thirds_val else None,
                },
                status="estimated",
                source=raw.adapter_id,
                source_run_id=raw.source_run_id,
                capture_timestamp=cap_ts,
                analysis_timestamp=ts,
                confidence=jaw_conf,
                evidence_quality=eq,
                model_version=raw.model_version,
                algorithm_version=self._cfg.algorithm_version,
                summary=jaw_desc,
                evidence=(
                    f"Jaw width {jw:.1f}px vs facial width {fw:.1f}px.",
                    f"Provisional jaw-to-face band [{jband.low:.2f}, {jband.high:.2f}] ({jband.validation_source}).",
                ),
                limitations=(
                    "Image-space jaw width proxy (landmarks 172-397); beard/hair occlusion or pose can affect contour.",
                ),
                raw_measurements={
                    "jaw_width_normalized": jaw_norm_h,
                    "jaw_to_face_width_ratio": jaw_to_face,
                    "lower_face_ratio": thirds_val["lower"] if thirds_val else None,
                },
                experimental=True,
            )
        else:
            jawline_ev = FacialAttributeEvidence(
                value=None,
                status="insufficient_evidence",
                source=raw.adapter_id,
                source_run_id=raw.source_run_id,
                capture_timestamp=cap_ts,
                analysis_timestamp=ts,
                confidence=None,
                evidence_quality=eq,
                model_version=raw.model_version,
                algorithm_version=self._cfg.algorithm_version,
                summary=f"Jawline: insufficient evidence. {unsuitable_reason}",
                evidence=(f"Pose suitability: {pose.suitability}.",),
                limitations=(unsuitable_reason,),
                raw_measurements={
                    "jaw_width_normalized": jaw_norm_h,
                    "jaw_to_face_width_ratio": jaw_to_face,
                },
                experimental=True,
            )

        # ------------------------------------------------------------------
        # Subject 6: Cheekbones
        # ------------------------------------------------------------------
        cheek_conf = self._compute_evidence_confidence(
            pose=pose, image_quality=image_quality, raw=raw, base_ceiling=0.65
        )
        if frontal_usable and raw.midface_in_frame and cheek_to_face is not None:
            cband = self._cfg.cheek_to_face_width_band
            if cheek_to_face < cband.low:
                cheek_label = "narrow_midface_contour"
            elif cheek_to_face > cband.high:
                cheek_label = "prominent_midface_width"
            else:
                cheek_label = "moderate_midface_contour"
            cheek_ev = FacialAttributeEvidence(
                value={
                    "interpretation": cheek_label,
                    "cheek_to_face_width_ratio": cheek_to_face,
                },
                status="estimated",
                source=raw.adapter_id,
                source_run_id=raw.source_run_id,
                capture_timestamp=cap_ts,
                analysis_timestamp=ts,
                confidence=cheek_conf,
                evidence_quality=eq,
                model_version=raw.model_version,
                algorithm_version=self._cfg.algorithm_version,
                summary=f"Midface / cheek region shows {cheek_label.replace('_', ' ')} (ratio {cheek_to_face:.2f}).",
                evidence=(
                    f"Cheek-region width {cw:.1f}px vs facial width {fw:.1f}px.",
                    f"Provisional band [{cband.low:.2f}, {cband.high:.2f}] ({cband.validation_source}).",
                    "Experimental image-space landmark proxy (landmarks 93-323); anatomical bizygomatic width uncalibrated.",
                ),
                limitations=(
                    "Cheek-region landmark distance proxy (landmarks 93-323), not validated anatomical bizygomatic cheekbone width.",
                ),
                raw_measurements={
                    "cheek_region_width_normalized": cheek_norm_h,
                    "cheek_to_face_width_ratio": cheek_to_face,
                    "proxy_classification": "experimental_image_space_proxy",
                    "anatomical_bizygomatic_validated": False,
                },
                experimental=True,
            )
        else:
            cheek_ev = FacialAttributeEvidence(
                value=None,
                status="insufficient_evidence",
                source=raw.adapter_id,
                source_run_id=raw.source_run_id,
                capture_timestamp=cap_ts,
                analysis_timestamp=ts,
                confidence=None,
                evidence_quality=eq,
                model_version=raw.model_version,
                algorithm_version=self._cfg.algorithm_version,
                summary=f"Cheekbones: insufficient evidence. {unsuitable_reason}",
                evidence=(f"Pose suitability: {pose.suitability}.",),
                limitations=(unsuitable_reason,),
                raw_measurements={
                    "cheek_region_width_normalized": cheek_norm_h,
                    "cheek_to_face_width_ratio": cheek_to_face,
                },
                experimental=True,
            )

        # ------------------------------------------------------------------
        # Subject 7: Facial Landmarks & Head Pose Interpretation
        # ------------------------------------------------------------------
        lm_conf = (
            round(max(0.50, min(0.90, 0.85 - raw.orthogonality_error * 3.0)), 3)
            if image_quality != "too_low"
            else None
        )
        landmarks_ev = FacialAttributeEvidence(
            value={
                "landmark_count": raw.landmark_count,
                "expected_count": raw.expected_landmark_count,
                "head_pose": {
                    "direction": pose.direction,
                    "suitability": pose.suitability,
                    "yaw_deg": pose.yaw_deg,
                    "pitch_deg": pose.pitch_deg,
                    "roll_deg": pose.roll_deg,
                    "yaw_sign_calibrated": pose.yaw_sign_calibrated,
                    "recommended_action": pose.recommended_action,
                },
                "image_quality": image_quality,
                "transformation_matrix_valid": raw.orthogonality_error
                <= self._cfg.max_orthogonality_error,
            },
            status="estimated" if lm_conf is not None else "insufficient_evidence",
            source=raw.adapter_id,
            source_run_id=raw.source_run_id,
            capture_timestamp=cap_ts,
            analysis_timestamp=ts,
            confidence=lm_conf,
            evidence_quality=eq,
            model_version=raw.model_version,
            algorithm_version=self._cfg.algorithm_version,
            summary=pose.summary,
            evidence=(
                f"Detected {raw.landmark_count}/{raw.expected_landmark_count} landmarks on {raw.image_width}x{raw.image_height} image.",
                f"Coordinate convention: {raw.coordinate_convention} (yaw_sign_calibrated={raw.yaw_sign_calibrated}).",
            ),
            limitations=(
                "Pose thresholds (yaw/pitch/roll) are provisional and require device/population calibration.",
            ),
            raw_measurements={
                "yaw_deg": pose.yaw_deg,
                "pitch_deg": pose.pitch_deg,
                "roll_deg": pose.roll_deg,
                "orthogonality_error": raw.orthogonality_error,
                "determinant": raw.determinant,
            },
            experimental=True,
        )

        # ------------------------------------------------------------------
        # Subject 8: Facial Symmetry (approximate, never clinical)
        # ------------------------------------------------------------------
        valid_sym_devs = [
            float(d) for d in raw.symmetry_pair_deviations
            if isinstance(d, (int, float)) and not isinstance(d, bool) and math.isfinite(d) and d >= 0.0
        ]
        symmetry_eligible = (
            frontal_usable
            and raw.midface_in_frame
            and pose.max_abs_deg is not None
            and pose.max_abs_deg <= self._cfg.max_symmetry_rotation_deg
            and len(valid_sym_devs) > 0
        )
        sym_proxy = (
            round(
                sum(valid_sym_devs) / len(valid_sym_devs),
                4,
            )
            if symmetry_eligible
            else None
        )
        if symmetry_eligible and sym_proxy is not None:
            sband = self._cfg.symmetry_deviation_band
            if sym_proxy < sband.low:
                sym_label = "approximate_high_symmetry"
            elif sym_proxy <= sband.high:
                sym_label = "approximate_moderate_symmetry"
            else:
                sym_label = "approximate_asymmetry_detected"
            sym_conf = self._compute_evidence_confidence(
                pose=pose, image_quality=image_quality, raw=raw, base_ceiling=0.50
            )
            symmetry_ev = FacialAttributeEvidence(
                value={
                    "interpretation": sym_label,
                    "approximate": True,
                    "midline_deviation_proxy": sym_proxy,
                    "pose_normalized": False,
                },
                status="estimated",
                source=raw.adapter_id,
                source_run_id=raw.source_run_id,
                capture_timestamp=cap_ts,
                analysis_timestamp=ts,
                confidence=sym_conf,
                evidence_quality="limited",
                model_version=raw.model_version,
                algorithm_version=self._cfg.algorithm_version,
                summary=f"Facial symmetry: approximate ({sym_label.replace('_', ' ')}, midline deviation proxy {sym_proxy:.3f}); limited by 2D image-space projection.",
                evidence=(
                    f"Averaged across {len(raw.symmetry_pair_deviations)} bilateral landmark pairs.",
                    f"Provisional band [{sband.low:.2f}, {sband.high:.2f}] ({sband.validation_source}).",
                ),
                limitations=(
                    "Experimental image-space midline deviation proxy only; sensitive to micro-pose, lighting, and expression; never a clinical or anatomical symmetry measurement.",
                ),
                raw_measurements={"midline_deviation_proxy": sym_proxy},
                experimental=True,
            )
        else:
            if not frontal_usable:
                symmetry_limitation = unsuitable_reason
            elif not raw.midface_in_frame or not valid_sym_devs:
                symmetry_limitation = "Visible, valid bilateral landmark pairs were insufficient."
            else:
                symmetry_limitation = "The uncalibrated image-space symmetry proxy has insufficient pose support."
            symmetry_ev = FacialAttributeEvidence(
                value=None,
                status="insufficient_evidence",
                source=raw.adapter_id,
                source_run_id=raw.source_run_id,
                capture_timestamp=cap_ts,
                analysis_timestamp=ts,
                confidence=None,
                evidence_quality=eq,
                model_version=raw.model_version,
                algorithm_version=self._cfg.algorithm_version,
                summary=f"Facial symmetry: insufficient evidence. {symmetry_limitation}",
                evidence=(f"Pose suitability: {pose.suitability}.",),
                limitations=(
                    symmetry_limitation,
                    "The image-space symmetry proxy is experimental.",
                ),
                raw_measurements={"midline_deviation_proxy": None},
                experimental=True,
            )

        profile = SharedFacialProfile(
            face_shape=face_shape_ev,
            face_proportions=proportions_ev,
            face_width_length=width_length_ev,
            forehead=forehead_ev,
            jawline_chin=jawline_ev,
            cheekbones=cheek_ev,
            facial_landmarks=landmarks_ev,
            facial_symmetry=symmetry_ev,
            updated_at=ts,
            raw_measurements_snapshot=snapshot,
        )

        return FacialInterpretationResult(
            profile=profile,
            pose_evaluation=pose,
            image_quality=image_quality,
            algorithm_version=self._cfg.algorithm_version,
            raw_snapshot=snapshot,
        )

    def reprocess(
        self,
        raw_snapshot: Mapping[str, Any],
        *,
        reprocess_timestamp: Optional[str] = None,
    ) -> FacialInterpretationResult:
        """Re-interpret previously preserved numerical measurements using the
        current engine rules and thresholds without needing the original image.
        """
        raw = RawMediaPipeOutput.from_snapshot(raw_snapshot)
        return self.interpret(raw, reprocess_timestamp=reprocess_timestamp or _now_iso())

