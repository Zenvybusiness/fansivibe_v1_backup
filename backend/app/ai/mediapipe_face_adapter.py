"""MediaPipe Face Landmarker adapter for shared facial geometry extraction.

Uses the official MediaPipe Face Landmarker Tasks API (`0.10.21` compatible)
on CPU to extract 478 facial landmarks and the 4x4 facial transformation matrix,
validate image and matrix quality, classify provisional head pose, and produce
a 8-subject ``SharedFacialProfile`` with explicit limitations and experimental
flags.

Design and safety rules enforced here:
- Does NOT replace ``OllamaVisionAppearanceAdapter``.
- Lazy-imports ``mediapipe`` so environments without the optional runtime package
  degrade cleanly with ``AppearanceAnalysisError("analyzer_unavailable")``.
- Never downloads model assets at startup or runtime; missing/unconfigured
  model assets raise ``AppearanceAnalysisError("model_asset_missing")``.
- Never logs raw facial images, base64 payloads, or unnecessary biometric data.
- Never persists original image bytes.
- Never treats landmark detection confidence as anatomical ground truth.
"""

from __future__ import annotations

from datetime import datetime, timezone
from io import BytesIO
import logging
import math
from pathlib import Path
from typing import Any, Callable, Optional
from uuid import UUID
import warnings

from PIL import Image, ImageFile, ImageOps, UnidentifiedImageError

from app.ai.vision_appearance_adapter import AppearanceAnalysisError
from app.domain.facial_interpretation import (
    FacialInterpretationEngine,
    RawMediaPipeOutput,
)
from app.domain.facial_profile import SharedFacialProfile

logger = logging.getLogger(__name__)

ADAPTER_ID = "mediapipe-face-landmarker-v1"
EXPECTED_LANDMARK_COUNT = 478
MAX_POSE_ELIGIBLE_YAW_DEG = 10.0
MAX_POSE_ELIGIBLE_PITCH_DEG = 15.0
MAX_POSE_ELIGIBLE_ROLL_DEG = 15.0
MAX_POSE_LIMITED_YAW_DEG = 30.0
MAX_POSE_LIMITED_PITCH_DEG = 25.0
MAX_POSE_LIMITED_ROLL_DEG = 30.0
MAX_SYMMETRY_ROTATION_DEG = 15.0


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _distance_px(a: Any, b: Any, width: int, height: int) -> float:
    ax = float(getattr(a, "x"))
    ay = float(getattr(a, "y"))
    bx = float(getattr(b, "x"))
    by = float(getattr(b, "y"))
    return math.hypot((ax - bx) * width, (ay - by) * height)


def _normalized(value: float, reference: float) -> Optional[float]:
    if reference <= 0 or not math.isfinite(value) or not math.isfinite(reference):
        return None
    return round(value / reference, 4)


def _mat3_det(m: list[list[float]]) -> float:
    return (
        m[0][0] * (m[1][1] * m[2][2] - m[1][2] * m[2][1])
        - m[0][1] * (m[1][0] * m[2][2] - m[1][2] * m[2][0])
        + m[0][2] * (m[1][0] * m[2][1] - m[1][1] * m[2][0])
    )


def _mat3_orthogonality_error(r: list[list[float]]) -> float:
    """Max absolute deviation of R^T * R from the 3x3 identity matrix."""
    max_err = 0.0
    for i in range(3):
        for j in range(3):
            dot = r[0][i] * r[0][j] + r[1][i] * r[1][j] + r[2][i] * r[2][j]
            target = 1.0 if i == j else 0.0
            err = abs(dot - target)
            if err > max_err:
                max_err = err
    return max_err


def validate_and_extract_pose(
    matrix: Any,
    *,
    enforce_experimental_roll_thresholds: bool = False,
) -> dict[str, Any]:
    """Validate a 4x4 transformation matrix and extract provisional Euler angles.

    Checks:
    - 4x4 finite numeric structure
    - Non-degenerate positive determinant of the 3x3 rotation block
    - Near-orthonormal rotation after uniform scale normalization
    """
    if matrix is None:
        raise AppearanceAnalysisError("invalid_transformation_matrix")
    try:
        rows = [[float(matrix[i][j]) for j in range(4)] for i in range(4)]
    except Exception as exc:
        raise AppearanceAnalysisError("invalid_transformation_matrix") from exc

    for row in rows:
        if any(not math.isfinite(v) for v in row):
            raise AppearanceAnalysisError("invalid_transformation_matrix")

    rot = [[rows[i][j] for j in range(3)] for i in range(3)]
    det = _mat3_det(rot)
    if not math.isfinite(det) or det <= 1e-12:
        raise AppearanceAnalysisError("invalid_transformation_matrix")

    scale = det ** (1.0 / 3.0)
    if scale <= 1e-12 or not math.isfinite(scale):
        raise AppearanceAnalysisError("invalid_transformation_matrix")

    norm_rot = [[rot[i][j] / scale for j in range(3)] for i in range(3)]
    ortho_err = _mat3_orthogonality_error(norm_rot)
    if ortho_err > 0.05:
        raise AppearanceAnalysisError("invalid_transformation_matrix")

    yaw = math.degrees(math.atan2(norm_rot[0][2], norm_rot[2][2]))
    pitch = math.degrees(math.asin(max(-1.0, min(1.0, -norm_rot[1][2]))))
    roll = math.degrees(math.atan2(norm_rot[1][0], norm_rot[1][1]))

    yaw_abs = abs(yaw)
    pitch_abs = abs(pitch)
    roll_abs = abs(roll)
    roll_eligible = (
        roll_abs <= MAX_POSE_ELIGIBLE_ROLL_DEG
        if enforce_experimental_roll_thresholds
        else True
    )
    roll_limited = (
        roll_abs <= MAX_POSE_LIMITED_ROLL_DEG
        if enforce_experimental_roll_thresholds
        else True
    )
    if (
        yaw_abs <= MAX_POSE_ELIGIBLE_YAW_DEG
        and pitch_abs <= MAX_POSE_ELIGIBLE_PITCH_DEG
        and roll_eligible
    ):
        pose_quality = "geometry_eligible"
    elif (
        yaw_abs <= MAX_POSE_LIMITED_YAW_DEG
        and pitch_abs <= MAX_POSE_LIMITED_PITCH_DEG
        and roll_limited
    ):
        pose_quality = "geometry_limited"
    else:
        pose_quality = "geometry_rejected"

    return {
        "yaw_deg": round(yaw, 2),
        "pitch_deg": round(pitch, 2),
        "roll_deg": round(roll, 2),
        "max_abs_deg": round(max(yaw_abs, pitch_abs, abs(roll)), 2),
        "pose_quality": pose_quality,
        "experimental_roll_flagged": roll_abs > MAX_POSE_ELIGIBLE_ROLL_DEG,
        "experimental_roll_thresholds_enforced": enforce_experimental_roll_thresholds,
        "orthogonality_error": round(ortho_err, 6),
        "determinant": round(det, 6),
    }


def validate_landmarks(landmarks: Any) -> list[Any]:
    """Validate that landmarks are non-empty and all coordinates are finite."""
    if not landmarks or not isinstance(landmarks, (list, tuple)):
        raise AppearanceAnalysisError("invalid_landmark_data")
    if len(landmarks) < 468:
        raise AppearanceAnalysisError("invalid_landmark_data")
    for lm in landmarks:
        try:
            x = float(getattr(lm, "x"))
            y = float(getattr(lm, "y"))
            z = float(getattr(lm, "z", 0.0))
        except Exception as exc:
            raise AppearanceAnalysisError("invalid_landmark_data") from exc
        if not (math.isfinite(x) and math.isfinite(y) and math.isfinite(z)):
            raise AppearanceAnalysisError("invalid_landmark_data")
    return list(landmarks)


def decode_rgb_image(image_bytes: bytes) -> tuple[Any, int, int]:
    """Decode and validate image bytes into an EXIF-oriented RGB PIL Image."""
    if not isinstance(image_bytes, (bytes, bytearray)) or len(image_bytes) == 0:
        raise AppearanceAnalysisError("invalid_image")
    prev_max = Image.MAX_IMAGE_PIXELS
    prev_trunc = ImageFile.LOAD_TRUNCATED_IMAGES
    try:
        Image.MAX_IMAGE_PIXELS = 12_000_000
        ImageFile.LOAD_TRUNCATED_IMAGES = False
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(BytesIO(bytes(image_bytes))) as img:
                w, h = img.size
                if w <= 0 or h <= 0 or w * h > 12_000_000 or w > 4096 or h > 4096:
                    raise AppearanceAnalysisError("invalid_image")
                img.load()
                try:
                    transposed = ImageOps.exif_transpose(img)
                except Exception:
                    transposed = img.copy()
                if transposed.mode == "RGBA":
                    bg = Image.new("RGB", transposed.size, (245, 245, 245))
                    bg.paste(transposed, mask=transposed.split()[3])
                    rgb = bg
                elif transposed.mode != "RGB":
                    rgb = transposed.convert("RGB")
                else:
                    rgb = transposed.copy()
                rgb.info = {}
                width, height = rgb.size
    except AppearanceAnalysisError:
        raise
    except (
        UnidentifiedImageError,
        OSError,
        ValueError,
        Image.DecompressionBombError,
        Image.DecompressionBombWarning,
    ) as exc:
        raise AppearanceAnalysisError("invalid_image") from exc
    finally:
        Image.MAX_IMAGE_PIXELS = prev_max
        ImageFile.LOAD_TRUNCATED_IMAGES = prev_trunc
    if width <= 0 or height <= 0:
        raise AppearanceAnalysisError("invalid_image")
    return rgb, width, height


def _in_frame(lm: Any) -> bool:
    x = float(getattr(lm, "x"))
    y = float(getattr(lm, "y"))
    return math.isfinite(x) and math.isfinite(y) and 0.0 <= x <= 1.0 and 0.0 <= y <= 1.0


def build_raw_mediapipe_output_from_landmarks(
    *,
    landmarks: list[Any],
    width: int,
    height: int,
    pose: dict[str, Any],
    model_version: str,
    source_run_id: Optional[str] = None,
    capture_timestamp: Optional[str] = None,
    analysis_timestamp: Optional[str] = None,
    yaw_sign_calibrated: bool = True,
    yaw_left_is_negative: bool = True,
) -> RawMediaPipeOutput:
    """Extract validated raw numerical measurements from MediaPipe landmarks & matrix."""
    if width <= 0 or height <= 0:
        raise AppearanceAnalysisError("invalid_image")
    ts = analysis_timestamp or _now_iso()
    cap_ts = capture_timestamp or ts
    p = landmarks
    if len(p) < 468:
        raise AppearanceAnalysisError("invalid_landmark_data")
    required_indices = (1, 2, 9, 10, 93, 103, 127, 132, 136, 152, 172, 234, 323, 332, 356, 361, 365, 397, 454)
    for idx in required_indices:
        try:
            lx = float(getattr(p[idx], "x"))
            ly = float(getattr(p[idx], "y"))
        except Exception as exc:
            raise AppearanceAnalysisError("invalid_landmark_data") from exc
        if not (math.isfinite(lx) and math.isfinite(ly)):
            raise AppearanceAnalysisError("invalid_landmark_data")

    upper_face_in_frame = all(_in_frame(p[i]) for i in (10, 9, 103, 332))
    midface_in_frame = all(_in_frame(p[i]) for i in (1, 2, 93, 323, 234, 454))
    lower_face_in_frame = all(_in_frame(p[i]) for i in (2, 152, 172, 397))

    face_width = _distance_px(p[234], p[454], width, height)
    face_height = _distance_px(p[10], p[152], width, height)
    if (
        not math.isfinite(face_width)
        or not math.isfinite(face_height)
        or face_width <= 0
        or face_height <= 0
    ):
        raise AppearanceAnalysisError("invalid_landmark_data")

    cheek_region_width = _distance_px(p[93], p[323], width, height)
    jaw_width = _distance_px(p[172], p[397], width, height)
    upper_face_width = _distance_px(p[103], p[332], width, height)

    upper = _distance_px(p[10], p[9], width, height)
    middle = _distance_px(p[9], p[2], width, height)
    lower = _distance_px(p[2], p[152], width, height)

    # Bilateral symmetry measured perpendicular to the face midline (10 -> 152)
    # so small in-plane head roll does not create artificial left/right offset error.
    mx = (float(p[152].x) - float(p[10].x)) * width
    my = (float(p[152].y) - float(p[10].y)) * height
    mlen = math.hypot(mx, my)
    nx, ny = (my / mlen, -mx / mlen) if mlen > 0 else (1.0, 0.0)
    cx_px = float(p[1].x) * width
    cy_px = float(p[1].y) * height
    symmetry_pairs = (
        (127, 356),
        (234, 454),
        (93, 323),
        (132, 361),
        (172, 397),
        (136, 365),
    )
    deviations: list[float] = []
    for left_idx, right_idx in symmetry_pairs:
        if not (_in_frame(p[left_idx]) and _in_frame(p[right_idx])):
            continue
        lx_px = float(p[left_idx].x) * width
        ly_px = float(p[left_idx].y) * height
        rx_px = float(p[right_idx].x) * width
        ry_px = float(p[right_idx].y) * height
        left_offset = -((lx_px - cx_px) * nx + (ly_px - cy_px) * ny)
        right_offset = (rx_px - cx_px) * nx + (ry_px - cy_px) * ny
        if left_offset > 0 and right_offset > 0:
            deviations.append(
                abs(left_offset - right_offset) / max(left_offset, right_offset)
            )

    return RawMediaPipeOutput(
        landmark_count=len(p),
        expected_landmark_count=EXPECTED_LANDMARK_COUNT,
        image_width=width,
        image_height=height,
        face_width_px=face_width,
        face_height_px=face_height,
        cheek_region_width_px=cheek_region_width,
        jaw_width_px=jaw_width,
        upper_face_width_px=upper_face_width,
        upper_third_px=upper,
        middle_third_px=middle,
        lower_third_px=lower,
        symmetry_pair_deviations=tuple(deviations),
        yaw_deg=float(pose["yaw_deg"]),
        pitch_deg=float(pose["pitch_deg"]),
        roll_deg=float(pose["roll_deg"]),
        orthogonality_error=float(pose["orthogonality_error"]),
        determinant=float(pose["determinant"]),
        upper_face_in_frame=upper_face_in_frame,
        midface_in_frame=midface_in_frame,
        lower_face_in_frame=lower_face_in_frame,
        yaw_sign_calibrated=yaw_sign_calibrated,
        yaw_left_is_negative=yaw_left_is_negative,
        adapter_id=ADAPTER_ID,
        model_version=model_version,
        source_run_id=source_run_id,
        capture_timestamp=cap_ts,
        analysis_timestamp=ts,
    )


def build_shared_facial_profile_from_landmarks(
    *,
    landmarks: list[Any],
    width: int,
    height: int,
    pose: dict[str, Any],
    model_version: str,
    source_run_id: Optional[str] = None,
    capture_timestamp: Optional[str] = None,
    analysis_timestamp: Optional[str] = None,
    engine: Optional[FacialInterpretationEngine] = None,
) -> SharedFacialProfile:
    """Extract raw MediaPipe measurements and interpret them via FacialInterpretationEngine."""
    raw = build_raw_mediapipe_output_from_landmarks(
        landmarks=landmarks,
        width=width,
        height=height,
        pose=pose,
        model_version=model_version,
        source_run_id=source_run_id,
        capture_timestamp=capture_timestamp,
        analysis_timestamp=analysis_timestamp,
    )
    interpreter = engine or FacialInterpretationEngine()
    return interpreter.interpret(raw).profile


class MediaPipeFaceLandmarkerAdapter:
    """CPU-compatible MediaPipe Face Landmarker Tasks API adapter."""

    adapter_id = ADAPTER_ID

    def __init__(
        self,
        *,
        model_asset_path: Optional[str] = None,
        model_version: Optional[str] = None,
        enabled: Optional[bool] = None,
        detect_fn: Optional[Callable[[Any], Any]] = None,
    ) -> None:
        from app.config.settings import get_settings

        settings = get_settings()
        self._enabled = (
            settings.mediapipe_enabled if enabled is None else bool(enabled)
        )
        self._model_asset_path = (
            model_asset_path
            if model_asset_path is not None
            else settings.mediapipe_model_asset_path
        )
        self._model_version = model_version or settings.mediapipe_model_version
        self._detect_fn = detect_fn

    @property
    def model_version(self) -> str:
        return self._model_version

    def _ensure_ready(self) -> None:
        if not self._enabled:
            raise AppearanceAnalysisError("analyzer_unavailable")
        if self._detect_fn is not None:
            return
        if not self._model_asset_path or not Path(self._model_asset_path).is_file():
            raise AppearanceAnalysisError("model_asset_missing")

    def _run_mediapipe_detection(self, rgb_image: Any) -> Any:
        if self._detect_fn is not None:
            return self._detect_fn(rgb_image)
        try:
            import mediapipe as mp
            import numpy as np
            from mediapipe.tasks import python as mp_python
            from mediapipe.tasks.python import vision as mp_vision
        except ImportError as exc:
            raise AppearanceAnalysisError("analyzer_unavailable") from exc

        try:
            base_options = mp_python.BaseOptions(
                model_asset_path=str(self._model_asset_path),
                delegate=mp_python.BaseOptions.Delegate.CPU,
            )
            options = mp_vision.FaceLandmarkerOptions(
                base_options=base_options,
                running_mode=mp_vision.RunningMode.IMAGE,
                num_faces=2,
                output_facial_transformation_matrixes=True,
            )
            mp_image = mp.Image(
                image_format=mp.ImageFormat.SRGB,
                data=np.asarray(rgb_image, dtype=np.uint8),
            )
            with mp_vision.FaceLandmarker.create_from_options(options) as detector:
                return detector.detect(mp_image)
        except AppearanceAnalysisError:
            raise
        except Exception as exc:
            logger.warning(
                "mediapipe_inference_failed error_type=%s",
                type(exc).__name__,
            )
            raise AppearanceAnalysisError("analyzer_unavailable") from exc

    def extract_raw_measurements(
        self,
        *,
        image_bytes: bytes,
        user_id: Optional[UUID] = None,
        source_run_id: Optional[str] = None,
        capture_timestamp: Optional[str] = None,
        yaw_sign_calibrated: bool = True,
        yaw_left_is_negative: bool = True,
    ) -> RawMediaPipeOutput:
        """Run MediaPipe Face Landmarker and return validated raw numerical measurements."""
        del user_id  # Owner scoping is handled by the service/repository layer.
        self._ensure_ready()
        rgb, width, height = decode_rgb_image(image_bytes)
        result = self._run_mediapipe_detection(rgb)

        face_landmarks = getattr(result, "face_landmarks", None)
        if not face_landmarks:
            raise AppearanceAnalysisError("no_face_detected")
        if len(face_landmarks) > 1:
            raise AppearanceAnalysisError("ambiguous_subject")

        validated_landmarks = validate_landmarks(face_landmarks[0])
        matrices = getattr(result, "facial_transformation_matrixes", None)
        if not matrices:
            raise AppearanceAnalysisError("invalid_transformation_matrix")
        pose = validate_and_extract_pose(matrices[0])

        return build_raw_mediapipe_output_from_landmarks(
            landmarks=validated_landmarks,
            width=width,
            height=height,
            pose=pose,
            model_version=self._model_version,
            source_run_id=source_run_id,
            capture_timestamp=capture_timestamp,
            yaw_sign_calibrated=yaw_sign_calibrated,
            yaw_left_is_negative=yaw_left_is_negative,
        )

    def analyze_image(
        self,
        *,
        image_bytes: bytes,
        user_id: Optional[UUID] = None,
        source_run_id: Optional[str] = None,
        capture_timestamp: Optional[str] = None,
        engine: Optional[FacialInterpretationEngine] = None,
    ) -> SharedFacialProfile:
        """Extract raw MediaPipe measurements and interpret into a SharedFacialProfile."""
        raw = self.extract_raw_measurements(
            image_bytes=image_bytes,
            user_id=user_id,
            source_run_id=source_run_id,
            capture_timestamp=capture_timestamp,
        )
        interpreter = engine or FacialInterpretationEngine()
        return interpreter.interpret(raw).profile

