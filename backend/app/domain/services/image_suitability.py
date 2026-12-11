"""Domain-specific appearance image suitability readiness (WP-M3-1b).

Pure Python (BA-3: no FastAPI, no SQLAlchemy, no HTTP, no DB/file I/O).

Separates generic image validity (format, magic bytes, size, decode safety)
from appearance-domain suitability across Face, Hair, Beard, Skin, and Body.

Safety rules enforced here:
- Do NOT enable unvalidated rejection thresholds in customer-facing production.
- Experimental/proposed quality thresholds are explicitly flagged
  (`is_experimental=True`, `approved=False`, `production_enforcement_enabled=False`).
- A missing or occluded region MUST yield `unsuitable` / `insufficient_evidence`
  (abstention), NEVER a negative attribute (e.g., never `beardPresent=False`
  merely because the lower face is hidden).
- Do NOT manufacture confidence scores.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal, Mapping

SuitabilityDomain = Literal["face", "hair", "beard", "skin", "body"]
SuitabilityStatus = Literal["suitable", "unsuitable", "unknown", "insufficient_evidence"]


@dataclass(frozen=True)
class ExperimentalQualityThreshold:
    """Proposed/experimental quality threshold requiring representative calibration."""

    name: str
    domain: SuitabilityDomain
    proposed_value: float | int | None
    unit: str
    is_experimental: bool = True
    approved: bool = False
    production_enforcement_enabled: bool = False
    calibration_note: str = "Requires representative consented human calibration."


EXPERIMENTAL_QUALITY_THRESHOLDS: dict[str, ExperimentalQualityThreshold] = {
    "face_min_width_px": ExperimentalQualityThreshold(
        name="face_min_width_px",
        domain="face",
        proposed_value=48,
        unit="px",
        calibration_note="Proposed minimum face bounding-box width from EXT-07 readiness.",
    ),
    "blur_variance_min": ExperimentalQualityThreshold(
        name="blur_variance_min",
        domain="face",
        proposed_value=None,
        unit="laplacian_var",
        calibration_note="Unspecified until calibrated on representative blur/sharpness fixtures.",
    ),
    "luma_range": ExperimentalQualityThreshold(
        name="luma_range",
        domain="skin",
        proposed_value=None,
        unit="mean_luma_0_255",
        calibration_note="Unspecified until calibrated on representative exposure fixtures.",
    ),
}


@dataclass(frozen=True)
class SuitabilityCheckResult:
    """Structured suitability assessment for one appearance domain."""

    domain: SuitabilityDomain
    status: SuitabilityStatus
    assessable: bool
    reasons: tuple[str, ...] = ()
    is_experimental: bool = False
    production_enforcement_enabled: bool = False
    metadata: Mapping[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "domain": self.domain,
            "status": self.status,
            "assessable": self.assessable,
            "reasons": list(self.reasons),
            "is_experimental": self.is_experimental,
            "production_enforcement_enabled": self.production_enforcement_enabled,
            "metadata": dict(self.metadata),
        }


def assess_face_suitability(
    *,
    face_count: int | None,
    pose_quality: str | None = None,
    facial_occlusion: bool | None = None,
    face_width_px: float | None = None,
    enforce_experimental_thresholds: bool = False,
) -> SuitabilityCheckResult:
    """Assess face-domain suitability from approved detection/pose signals."""
    reasons: list[str] = []
    if face_count is None:
        return SuitabilityCheckResult(
            domain="face",
            status="unknown",
            assessable=False,
            reasons=("face_detection_unavailable",),
        )
    if face_count == 0:
        reasons.append("no_face_detected")
    elif face_count > 1:
        reasons.append("ambiguous_subject")

    if pose_quality == "geometry_rejected":
        reasons.append("pose_out_of_bounds")

    if facial_occlusion is True:
        reasons.append("facial_occlusion")

    experimental_flag = False
    min_width = EXPERIMENTAL_QUALITY_THRESHOLDS["face_min_width_px"].proposed_value
    if (
        face_width_px is not None
        and min_width is not None
        and face_width_px < float(min_width)
    ):
        experimental_flag = True
        if enforce_experimental_thresholds:
            reasons.append("low_resolution_experimental")

    if reasons:
        return SuitabilityCheckResult(
            domain="face",
            status="unsuitable",
            assessable=False,
            reasons=tuple(reasons),
            is_experimental=experimental_flag,
            production_enforcement_enabled=enforce_experimental_thresholds,
            metadata={"face_count": face_count, "pose_quality": pose_quality},
        )
    return SuitabilityCheckResult(
        domain="face",
        status="suitable",
        assessable=True,
        reasons=(),
        is_experimental=experimental_flag,
        production_enforcement_enabled=False,
        metadata={
            "face_count": face_count,
            "pose_quality": pose_quality,
            "face_width_px": face_width_px,
        },
    )


def assess_hair_suitability(
    *,
    subject_present: bool | None,
    hair_region_visible: bool | None,
    headwear_or_occlusion: bool | None = None,
    sufficient_texture_visible: bool | None = None,
    framing_complete: bool | None = None,
    subject_count: int | None = None,
    lighting_usable: bool | None = None,
    low_resolution: bool | None = None,
    motion_blur: bool | None = None,
    hair_partially_outside: bool | None = None,
    styling_or_extension_ambiguity: bool | None = None,
    enforce_experimental_thresholds: bool = False,
) -> SuitabilityCheckResult:
    """Assess hair-domain suitability without inventing hair attributes.

    Never infers hair density from apparent volume alone, never infers strand
    thickness, never treats hidden hair as absent hair, and distinguishes
    partial-framing limitations (e.g. length/coverage unassessable) from
    complete hair-region occlusion.
    """
    reasons: list[str] = []
    if subject_present is False or subject_count == 0:
        reasons.append("no_subject_detected")
    if subject_count is not None and subject_count > 1:
        reasons.append("ambiguous_subject")
    if hair_region_visible is False:
        reasons.append("hair_region_not_visible")
    if headwear_or_occlusion is True:
        reasons.append("hair_occluded")
    if sufficient_texture_visible is False:
        reasons.append("insufficient_hair_texture")
    if framing_complete is False:
        reasons.append("hair_framing_incomplete")
    if lighting_usable is False:
        reasons.append("unusable_lighting")
    if motion_blur is True:
        reasons.append("motion_blur")

    experimental_flag = False
    if low_resolution is True:
        experimental_flag = True
        if enforce_experimental_thresholds:
            reasons.append("low_resolution_experimental")

    attribute_assessability: dict[str, str] = {}
    if hair_partially_outside is True:
        attribute_assessability["hairLengthCategory"] = "unassessable_partially_outside_frame"
        attribute_assessability["hairCoveragePattern"] = "unassessable_partially_outside_frame"
    if styling_or_extension_ambiguity is True:
        attribute_assessability["hairDensity"] = "ambiguous_styling_or_extensions"
        attribute_assessability["hairType"] = "ambiguous_styling_or_extensions"
        attribute_assessability["hairLengthCategory"] = "ambiguous_styling_or_extensions"

    metadata: dict[str, Any] = {}
    if subject_count is not None:
        metadata["subject_count"] = subject_count
    if hair_partially_outside is not None:
        metadata["hair_partially_outside"] = hair_partially_outside
    if styling_or_extension_ambiguity is not None:
        metadata["styling_or_extension_ambiguity"] = styling_or_extension_ambiguity
    if attribute_assessability:
        metadata["attribute_assessability"] = attribute_assessability

    if reasons:
        return SuitabilityCheckResult(
            domain="hair",
            status="unsuitable",
            assessable=False,
            reasons=tuple(reasons),
            is_experimental=experimental_flag,
            production_enforcement_enabled=enforce_experimental_thresholds,
            metadata=metadata,
        )
    if (
        subject_present is None
        or hair_region_visible is None
    ):
        return SuitabilityCheckResult(
            domain="hair",
            status="unknown",
            assessable=False,
            reasons=("hair_suitability_unknown",),
            is_experimental=experimental_flag,
            metadata=metadata,
        )
    return SuitabilityCheckResult(
        domain="hair",
        status="suitable",
        assessable=True,
        reasons=(),
        is_experimental=experimental_flag,
        production_enforcement_enabled=False,
        metadata=metadata,
    )


def assess_beard_suitability(
    *,
    lower_face_visible: bool | None,
    chin_and_jaw_visible: bool | None,
    beard_region_occluded: bool | None = None,
    subject_count: int | None = None,
    lower_face_cropped: bool | None = None,
    face_covering_present: bool | None = None,
    hand_or_object_occluding: bool | None = None,
    lighting_usable: bool | None = None,
    beard_present_observed: bool | None = None,
    conflicting_observations: bool | None = None,
) -> SuitabilityCheckResult:
    """Assess beard-domain suitability.

    Distinguishes clearly bare lower face (assessable -> beardPresent may be
    False) from occluded/cropped/dark lower face (unassessable -> omit
    beardPresent, never infer False), and flags conflicting observations.
    """
    reasons: list[str] = []
    if subject_count == 0:
        reasons.append("no_subject_detected")
    elif subject_count is not None and subject_count > 1:
        reasons.append("ambiguous_subject")
    if lower_face_visible is False:
        reasons.append("lower_face_not_visible")
    if lower_face_cropped is True:
        reasons.append("lower_face_cropped")
    if chin_and_jaw_visible is False:
        reasons.append("chin_jaw_not_visible")
    if beard_region_occluded is True:
        reasons.append("beard_region_occluded")
    if face_covering_present is True:
        reasons.append("face_covering_present")
    if hand_or_object_occluding is True:
        reasons.append("hand_or_object_occluding")
    if lighting_usable is False:
        reasons.append("unusable_lighting")
    if conflicting_observations is True:
        reasons.append("conflicting_beard_observations")

    if conflicting_observations is True:
        presence_state = "conflicting_observations"
    elif lower_face_visible is False or lower_face_cropped is True or chin_and_jaw_visible is False:
        presence_state = "beard_region_not_visible"
    elif beard_region_occluded is True or face_covering_present is True or hand_or_object_occluding is True or lighting_usable is False:
        presence_state = "insufficient_evidence"
    elif beard_present_observed is True:
        presence_state = "beard_present_true"
    elif beard_present_observed is False:
        presence_state = "beard_present_false"
    else:
        presence_state = "beard_present_unknown"

    metadata: dict[str, Any] = {"beard_presence_state": presence_state}
    if subject_count is not None:
        metadata["subject_count"] = subject_count

    if reasons:
        return SuitabilityCheckResult(
            domain="beard",
            status="unsuitable",
            assessable=False,
            reasons=tuple(reasons),
            metadata=metadata,
        )
    if lower_face_visible is None or chin_and_jaw_visible is None:
        return SuitabilityCheckResult(
            domain="beard",
            status="unknown",
            assessable=False,
            reasons=("beard_suitability_unknown",),
            metadata=metadata,
        )
    return SuitabilityCheckResult(
        domain="beard",
        status="suitable",
        assessable=True,
        reasons=(),
        metadata=metadata,
    )


def assess_subject_association(
    *,
    mediapipe_face_count: int | None,
    vlm_face_shape: str | None = None,
) -> dict[str, Any]:
    """Diagnose subject ownership across MediaPipe and VLM signals.

    Prevents silently attributing another person's hair or beard in
    multi-subject images even if a VLM emits a face shape or hair_beard.
    """
    if mediapipe_face_count is not None and mediapipe_face_count > 1:
        return {
            "status": "ambiguous_subject",
            "single_subject_associated": False,
            "reject_face_anchored_observations": True,
            "reason": "multiple_faces_detected_by_mediapipe",
            "vlm_emitted_despite_ambiguity": bool(
                vlm_face_shape and vlm_face_shape not in {"no_face", "ambiguous"}
            ),
        }
    if vlm_face_shape == "ambiguous":
        return {
            "status": "ambiguous_subject",
            "single_subject_associated": False,
            "reject_face_anchored_observations": True,
            "reason": "ambiguous_subject_reported_by_vlm",
            "vlm_emitted_despite_ambiguity": False,
        }
    if mediapipe_face_count == 0 and vlm_face_shape == "no_face":
        return {
            "status": "no_face_detected",
            "single_subject_associated": False,
            "reject_face_anchored_observations": True,
            "reason": "no_face_detected",
            "vlm_emitted_despite_ambiguity": False,
        }
    if mediapipe_face_count == 0:
        return {
            "status": "mediapipe_no_face_vlm_present",
            "single_subject_associated": False,
            "reject_face_anchored_observations": False,
            "reason": "mediapipe_no_face_does_not_prove_hair_or_body_unassessable",
            "vlm_emitted_despite_ambiguity": False,
        }
    if mediapipe_face_count == 1:
        return {
            "status": "single_subject_associated",
            "single_subject_associated": True,
            "reject_face_anchored_observations": False,
            "reason": None,
            "vlm_emitted_despite_ambiguity": False,
        }
    return {
        "status": "unknown",
        "single_subject_associated": False,
        "reject_face_anchored_observations": False,
        "reason": "mediapipe_unavailable",
        "vlm_emitted_despite_ambiguity": False,
    }


def assess_skin_suitability(
    *,
    skin_reference_available: bool,
    bare_skin_visible: bool | None,
    lighting_usable: bool | None,
    exposure_usable: bool | None = None,
    makeup_or_filter_detected: bool | None = None,
    skin_reference_calibrated: bool | None = None,
    subject_count: int | None = None,
    mixed_or_colored_lighting: bool | None = None,
    strong_shadow: bool | None = None,
    overexposure: bool | None = None,
    underexposure: bool | None = None,
    compression_or_color_limitation: bool | None = None,
    skin_region_occluded: bool | None = None,
) -> SuitabilityCheckResult:
    """Assess skin-tone suitability; fails closed when approved reference is missing."""
    reasons: list[str] = []
    if subject_count == 0:
        reasons.append("no_subject_detected")
    elif subject_count is not None and subject_count > 1:
        reasons.append("ambiguous_subject")
    if not skin_reference_available:
        reasons.append("missing_skin_reference")
    elif skin_reference_calibrated is False:
        reasons.append("uncalibrated_skin_reference")
    if bare_skin_visible is False:
        reasons.append("bare_skin_not_visible")
    if skin_region_occluded is True:
        reasons.append("skin_region_occluded")
    if lighting_usable is False:
        reasons.append("unusable_lighting")
    if mixed_or_colored_lighting is True:
        reasons.append("mixed_or_colored_lighting")
    if strong_shadow is True:
        reasons.append("strong_shadow")
    if exposure_usable is False:
        reasons.append("unsuitable_exposure")
    if overexposure is True:
        reasons.append("overexposure")
    if underexposure is True:
        reasons.append("underexposure")
    if makeup_or_filter_detected is True:
        reasons.append("makeup_or_filter_detected")
    if compression_or_color_limitation is True:
        reasons.append("compression_or_color_limitation")

    metadata: dict[str, Any] = {
        "skin_reference_available": skin_reference_available,
        "skin_reference_calibrated": skin_reference_calibrated,
    }
    if subject_count is not None:
        metadata["subject_count"] = subject_count

    if reasons:
        return SuitabilityCheckResult(
            domain="skin",
            status="unsuitable",
            assessable=False,
            reasons=tuple(reasons),
            metadata=metadata,
        )
    if bare_skin_visible is None or lighting_usable is None:
        return SuitabilityCheckResult(
            domain="skin",
            status="unknown",
            assessable=False,
            reasons=("skin_suitability_unknown",),
            metadata=metadata,
        )
    return SuitabilityCheckResult(
        domain="skin",
        status="suitable",
        assessable=True,
        reasons=(),
        metadata=metadata,
    )


def assess_body_suitability(
    *,
    subject_count: int | None,
    full_body_framed: bool | None,
    clothing_occlusion: bool | None = None,
    perspective_undistorted: bool | None = None,
    required_proportions_visible: bool | None = None,
    pose_neutral: bool | None = None,
    posture_ambiguous: bool | None = None,
    partial_occlusion: bool | None = None,
    incomplete_silhouette: bool | None = None,
    camera_angle_distorted: bool | None = None,
    loose_or_bulky_clothing: bool | None = None,
    waist_hip_shoulder_proportions_visible: bool | None = None,
) -> SuitabilityCheckResult:
    """Assess body-domain suitability for silhouette/body-type extraction.

    Distinguishes ``bodyType`` and ``bodyShape`` assessability: an image
    with loose/bulky clothing or hidden waist/hip/shoulder proportions
    must abstain on ``bodyShape`` rather than forcing a classification.
    """
    reasons: list[str] = []
    if subject_count == 0:
        reasons.append("no_subject_detected")
    elif subject_count is not None and subject_count > 1:
        reasons.append("ambiguous_subject")
    if full_body_framed is False:
        reasons.append("unsuitable_body_framing")
    if incomplete_silhouette is True:
        reasons.append("incomplete_silhouette")
    if clothing_occlusion is True:
        reasons.append("clothing_occlusion")
    if loose_or_bulky_clothing is True:
        reasons.append("loose_or_bulky_clothing")
    if partial_occlusion is True:
        reasons.append("partial_occlusion")
    if perspective_undistorted is False:
        reasons.append("distorted_perspective")
    if camera_angle_distorted is True:
        reasons.append("camera_angle_distorted")
    if pose_neutral is False:
        reasons.append("non_neutral_pose")
    if posture_ambiguous is True:
        reasons.append("posture_ambiguous")
    if required_proportions_visible is False:
        reasons.append("required_proportions_hidden")

    attribute_assessability: dict[str, str] = {}
    if loose_or_bulky_clothing is True or waist_hip_shoulder_proportions_visible is False:
        attribute_assessability["bodyShape"] = "unassessable_proportions_or_clothing_obscured"
    if posture_ambiguous is True or pose_neutral is False:
        attribute_assessability.setdefault("bodyShape", "unassessable_pose_or_posture")
    if full_body_framed is False or incomplete_silhouette is True:
        attribute_assessability["bodyType"] = "unassessable_incomplete_framing"
        attribute_assessability["bodyShape"] = "unassessable_incomplete_framing"

    metadata: dict[str, Any] = {}
    if subject_count is not None:
        metadata["subject_count"] = subject_count
    if attribute_assessability:
        metadata["attribute_assessability"] = attribute_assessability

    if reasons:
        return SuitabilityCheckResult(
            domain="body",
            status="unsuitable",
            assessable=False,
            reasons=tuple(reasons),
            metadata=metadata,
        )
    if subject_count is None or full_body_framed is None:
        return SuitabilityCheckResult(
            domain="body",
            status="unknown",
            assessable=False,
            reasons=("body_suitability_unknown",),
            metadata=metadata,
        )
    return SuitabilityCheckResult(
        domain="body",
        status="suitable",
        assessable=True,
        reasons=(),
        metadata=metadata,
    )
