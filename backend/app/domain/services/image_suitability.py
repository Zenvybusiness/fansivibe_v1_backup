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
AssessabilityStatus = Literal[
    "assessable",
    "partially_assessable",
    "unassessable",
    "unknown",
    "not_evaluated",
    "unsupported",
    "conflicting",
    "dependency_unavailable",
]
ObservationDisposition = Literal[
    "structurally_valid",
    "estimated",
    "eligible_for_user_review",
    "insufficient_evidence",
    "unknown",
    "unsupported",
    "conflicting",
    "rejected",
    "runtime_unavailable",
    "missing_reference",
    "subject_ambiguity",
]
ConfidenceStatus = Literal["unknown", "uncalibrated_model_reported", "calibrated"]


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
    upper_face_visible: bool | None = None,
    lower_face_visible: bool | None = None,
    hairline_visible: bool | None = None,
    blur_detected: bool | None = None,
    unusable_lighting: bool | None = None,
    enforce_experimental_thresholds: bool = False,
    facial_subject_statuses: Mapping[str, str] | None = None,
) -> SuitabilityCheckResult:
    """Assess face-domain suitability and per-subject facial assessability."""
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

    pose_quality = {
        "frontal_suitable": "geometry_eligible",
        "pose_limited": "geometry_limited",
        "unsuitable_for_frontal": "geometry_rejected",
    }.get(pose_quality, pose_quality)
    if pose_quality == "geometry_rejected":
        reasons.append("pose_out_of_bounds")

    if facial_occlusion is True:
        reasons.append("facial_occlusion")
    if blur_detected is True:
        reasons.append("motion_blur")
    if unusable_lighting is True:
        reasons.append("unusable_lighting")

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

    # Per-subject assessability distinguishes basic face_shape classification
    # from detailed geometric analysis and preserves partial facial profiles.
    subject_assessability: dict[str, str] = {}
    if face_count != 1 or facial_occlusion is True:
        for subj in (
            "face_shape",
            "face_proportions",
            "face_width_length",
            "forehead",
            "jawline_chin",
            "cheekbones",
            "facial_landmarks",
            "facial_symmetry",
        ):
            subject_assessability[subj] = "unassessable"
    else:
        subject_assessability["face_shape"] = (
            "unassessable" if (blur_detected is True or unusable_lighting is True) else "assessable"
        )
        subject_assessability["forehead"] = (
            "assessable_visual_only"
            if hairline_visible is True and upper_face_visible is not False
            else "unassessable_hairline_not_observed"
        )
        geom_blocked = pose_quality in {"geometry_limited", "geometry_rejected"}
        subject_assessability["facial_landmarks"] = (
            "limited_pose" if geom_blocked else "assessable"
        )
        subject_assessability["cheekbones"] = (
            "unassessable_pose" if geom_blocked else "assessable_experimental_proxy"
        )
        subject_assessability["jawline_chin"] = (
            "unassessable_lower_face_not_visible"
            if lower_face_visible is False
            else ("unassessable_pose" if geom_blocked else "assessable_experimental_proxy")
        )
        full_face_visible = upper_face_visible is not False and lower_face_visible is not False
        for subj in ("face_proportions", "face_width_length", "facial_symmetry"):
            if not full_face_visible:
                subject_assessability[subj] = "unassessable_partial_crop"
            elif geom_blocked:
                subject_assessability[subj] = "unassessable_pose"
            else:
                subject_assessability[subj] = "assessable_experimental_proxy"

        # Geometry prerequisites alone cannot establish an observation.
        for subj in (
            "face_proportions", "face_width_length", "cheekbones",
            "jawline_chin", "facial_landmarks", "facial_symmetry",
        ):
            gate = subject_assessability[subj]
            if gate.startswith("unassessable") or gate == "limited_pose":
                continue
            if pose_quality != "geometry_eligible":
                subject_assessability[subj] = "unknown_pose"
            elif facial_subject_statuses is not None:
                observed = facial_subject_statuses.get(subj)
                if observed == "insufficient_evidence":
                    subject_assessability[subj] = "unassessable_observation_evidence"
                elif observed not in {"estimated", "inferred", "confirmed"}:
                    subject_assessability[subj] = "unknown_observation_evidence"

    metadata: dict[str, Any] = {
        "face_count": face_count,
        "pose_quality": pose_quality,
        "face_width_px": face_width_px,
        "subject_assessability": subject_assessability,
    }

    if reasons:
        return SuitabilityCheckResult(
            domain="face",
            status="unsuitable",
            assessable=False,
            reasons=tuple(reasons),
            is_experimental=experimental_flag,
            production_enforcement_enabled=enforce_experimental_thresholds,
            metadata=metadata,
        )
    return SuitabilityCheckResult(
        domain="face",
        status="suitable",
        assessable=True,
        reasons=(),
        is_experimental=experimental_flag,
        production_enforcement_enabled=False,
        metadata=metadata,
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
    body_subject_count: int | None = None,
    vlm_body_subject: str | None = None,
    background_person_suspected: bool | None = None,
    workflow_scope: SuitabilityDomain = "face",
) -> dict[str, Any]:
    """Diagnose subject ownership across MediaPipe, body-count, and VLM signals.

    Prevents silently attributing another person's hair, beard, skin, or body
    in multi-subject images even if a VLM emits a single prediction. Never
    assumes zero detected faces means zero people or one face proves one person.
    """
    body_count_status = (
        "available"
        if body_subject_count is not None
        else "dependency_unavailable"
    )
    body_count_dependency = (
        None if body_subject_count is not None else "independent_body_person_detector"
    )

    # Conflicting or multi-subject evidence fails closed.
    if (
        (mediapipe_face_count is not None and mediapipe_face_count > 1)
        or (body_subject_count is not None and body_subject_count > 1)
        or background_person_suspected is True
    ):
        reason = (
            "multiple_faces_detected_by_mediapipe"
            if (mediapipe_face_count is not None and mediapipe_face_count > 1)
            else (
                "multiple_body_subjects_detected"
                if (body_subject_count is not None and body_subject_count > 1)
                else "background_person_suspected"
            )
        )
        return {
            "status": "ambiguous_subject",
            "single_subject_associated": False,
            "reject_face_anchored_observations": True,
            "reject_body_observations": True,
            "reason": reason,
            "body_subject_count": body_subject_count,
            "body_subject_count_status": body_count_status,
            "body_count_dependency": body_count_dependency,
            "vlm_emitted_despite_ambiguity": bool(
                vlm_face_shape and vlm_face_shape not in {"no_face", "ambiguous"}
            ),
        }

    if (
        mediapipe_face_count == 1
        and vlm_body_subject == "unusable"
    ):
        return {
            "status": "ambiguous_subject",
            "single_subject_associated": False,
            "reject_face_anchored_observations": True,
            "reject_body_observations": True,
            "reason": "conflicting_subject_count_evidence",
            "body_subject_count": body_subject_count,
            "body_subject_count_status": body_count_status,
            "body_count_dependency": body_count_dependency,
            "vlm_emitted_despite_ambiguity": False,
        }

    if vlm_face_shape == "ambiguous":
        return {
            "status": "ambiguous_subject",
            "single_subject_associated": False,
            "reject_face_anchored_observations": True,
            "reject_body_observations": True,
            "reason": "ambiguous_subject_reported_by_vlm",
            "body_subject_count": body_subject_count,
            "body_subject_count_status": body_count_status,
            "body_count_dependency": body_count_dependency,
            "vlm_emitted_despite_ambiguity": False,
        }

    if body_subject_count == 0 or (
        workflow_scope == "body" and vlm_body_subject == "unusable"
    ):
        return {
            "status": "no_subject_detected",
            "single_subject_associated": False,
            "reject_face_anchored_observations": True,
            "reject_body_observations": True,
            "reason": "no_usable_body_subject",
            "body_subject_count": body_subject_count,
            "body_subject_count_status": body_count_status,
            "body_count_dependency": body_count_dependency,
            "vlm_emitted_despite_ambiguity": False,
        }

    if mediapipe_face_count == 0 and vlm_face_shape == "no_face":
        return {
            "status": "no_face_detected",
            "single_subject_associated": False,
            "reject_face_anchored_observations": True,
            "reject_body_observations": False,
            "reason": "no_face_detected",
            "body_subject_count": body_subject_count,
            "body_subject_count_status": body_count_status,
            "body_count_dependency": body_count_dependency,
            "vlm_emitted_despite_ambiguity": False,
        }

    if mediapipe_face_count == 0:
        return {
            "status": "mediapipe_no_face_vlm_present",
            "single_subject_associated": body_subject_count == 1,
            "reject_face_anchored_observations": False,
            "reject_body_observations": False,
            "reason": "mediapipe_no_face_does_not_prove_hair_or_body_unassessable",
            "body_subject_count": body_subject_count,
            "body_subject_count_status": body_count_status,
            "body_count_dependency": body_count_dependency,
            "vlm_emitted_despite_ambiguity": False,
        }

    if mediapipe_face_count == 1:
        return {
            "status": "single_subject_associated",
            "single_subject_associated": True,
            "reject_face_anchored_observations": False,
            "reject_body_observations": False,
            "reason": None,
            "body_subject_count": body_subject_count,
            "body_subject_count_status": body_count_status,
            "body_count_dependency": body_count_dependency,
            "vlm_emitted_despite_ambiguity": False,
        }

    return {
        "status": "unknown",
        "single_subject_associated": False,
        "reject_face_anchored_observations": False,
        "reject_body_observations": False,
        "reason": "mediapipe_unavailable",
        "body_subject_count": body_subject_count,
        "body_subject_count_status": body_count_status,
        "body_count_dependency": body_count_dependency,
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


@dataclass(frozen=True)
class AttributeAssessability:
    """Explicit per-attribute assessability state across all appearance domains."""

    attribute: str
    domain: SuitabilityDomain
    status: AssessabilityStatus
    reason: str | None = None
    is_experimental_proxy: bool = False
    manual_only: bool = False
    dependency_unavailable: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "attribute": self.attribute,
            "domain": self.domain,
            "status": self.status,
            "reason": self.reason,
            "is_experimental_proxy": self.is_experimental_proxy,
            "manual_only": self.manual_only,
            "dependency_unavailable": self.dependency_unavailable,
        }


@dataclass(frozen=True)
class ObservationUncertainty:
    """Cross-domain uncertainty semantics preserving calibrated vs uncalibrated separation."""

    model_reported_confidence: float | None
    calibrated_probability: float | None
    confidence_status: ConfidenceStatus
    evidence_quality: str
    domain_suitability: SuitabilityStatus
    attribute_assessability: AssessabilityStatus
    observation_disposition: ObservationDisposition
    confirmed_by_user: bool = False
    manual_authority: bool = False
    conflicting_evidence: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "model_reported_confidence": self.model_reported_confidence,
            "calibrated_probability": self.calibrated_probability,
            "confidence_status": self.confidence_status,
            "evidence_quality": self.evidence_quality,
            "domain_suitability": self.domain_suitability,
            "attribute_assessability": self.attribute_assessability,
            "observation_disposition": self.observation_disposition,
            "confirmed_by_user": self.confirmed_by_user,
            "manual_authority": self.manual_authority,
            "conflicting_evidence": self.conflicting_evidence,
        }


def resolve_observation_disposition(
    *,
    runtime_unavailable: bool = False,
    subject_ambiguous: bool = False,
    missing_reference: bool = False,
    unsupported: bool = False,
    conflicting: bool = False,
    rejected: bool = False,
    insufficient_evidence: bool = False,
    eligible_for_user_review: bool = False,
    estimated: bool = False,
    structurally_valid: bool = False,
) -> ObservationDisposition:
    """Resolve deterministic observation disposition without conflating states."""
    if runtime_unavailable:
        return "runtime_unavailable"
    if subject_ambiguous:
        return "subject_ambiguity"
    if missing_reference:
        return "missing_reference"
    if unsupported:
        return "unsupported"
    if conflicting:
        return "conflicting"
    if rejected:
        return "rejected"
    if insufficient_evidence:
        return "insufficient_evidence"
    if eligible_for_user_review:
        return "eligible_for_user_review"
    if estimated:
        return "estimated"
    if structurally_valid:
        return "structurally_valid"
    return "unknown"


def can_overwrite_confirmed_or_clear(disposition: ObservationDisposition) -> bool:
    """Automated observations never overwrite confirmed manual values or clear attributes."""
    return False


def resolve_observation_uncertainty(
    *,
    model_reported_confidence: float | None,
    confidence_calibrated: bool = False,
    evidence_quality: str = "unknown",
    domain_suitability: SuitabilityStatus = "unknown",
    attribute_assessability: AssessabilityStatus = "unknown",
    observation_disposition: ObservationDisposition = "unknown",
    confirmed_by_user: bool = False,
    manual_authority: bool = False,
    conflicting_evidence: bool = False,
) -> ObservationUncertainty:
    """Build ObservationUncertainty without manufacturing or averaging confidence."""
    if model_reported_confidence is None:
        conf_status: ConfidenceStatus = "unknown"
        cal_prob: float | None = None
    elif confidence_calibrated:
        conf_status = "calibrated"
        cal_prob = model_reported_confidence
    else:
        conf_status = "uncalibrated_model_reported"
        cal_prob = None

    return ObservationUncertainty(
        model_reported_confidence=model_reported_confidence,
        calibrated_probability=cal_prob,
        confidence_status=conf_status,
        evidence_quality=evidence_quality,
        domain_suitability=domain_suitability,
        attribute_assessability=attribute_assessability,
        observation_disposition=observation_disposition,
        confirmed_by_user=confirmed_by_user,
        manual_authority=manual_authority,
        conflicting_evidence=conflicting_evidence,
    )


_RECAPTURE_GUIDANCE_MAP: dict[str, dict[str, str]] = {
    "invalid_image": {
        "category": "invalid_image",
        "message": "The uploaded file could not be read as a supported image. Try another JPEG, PNG, or WebP photo, or enter your details manually.",
    },
    "unsuitable_body_framing": {
        "category": "unsuitable_framing",
        "message": "Include the relevant body regions in frame when requesting body appearance analysis, or enter details manually.",
    },
    "incomplete_silhouette": {
        "category": "unsuitable_framing",
        "message": "Include the relevant body regions in frame when requesting body appearance analysis, or enter details manually.",
    },
    "hair_framing_incomplete": {
        "category": "unsuitable_framing",
        "message": "Include the full head when requesting hair analysis, or enter your hair details manually.",
    },
    "hair_region_not_visible": {
        "category": "missing_relevant_regions",
        "message": "Include the full head when requesting hair analysis, or enter your hair details manually.",
    },
    "lower_face_not_visible": {
        "category": "missing_relevant_regions",
        "message": "Make the lower face visible when beard assessment is desired, or enter your beard details manually.",
    },
    "lower_face_cropped": {
        "category": "missing_relevant_regions",
        "message": "Make the lower face visible when beard assessment is desired, or enter your beard details manually.",
    },
    "motion_blur": {
        "category": "image_blur",
        "message": "The photo appears blurry. Hold the camera steady for a clearer shot, or enter your details manually.",
    },
    "unusable_lighting": {
        "category": "poor_lighting",
        "message": "Use even lighting when appearance is being assessed, or enter your details manually.",
    },
    "underexposure": {
        "category": "poor_lighting",
        "message": "Use even lighting when skin appearance is being assessed, or enter your details manually.",
    },
    "overexposure": {
        "category": "poor_lighting",
        "message": "Avoid harsh direct light or glare when skin appearance is being assessed, or enter your details manually.",
    },
    "ambiguous_subject": {
        "category": "multiple_subjects",
        "message": "Multiple people were detected in this photo. Use a photo with one person, or enter your details manually.",
    },
    "no_face_detected": {
        "category": "missing_relevant_regions",
        "message": "No clear face was detected. Use a clear front-facing photo, or enter your details manually.",
    },
    "missing_skin_reference": {
        "category": "missing_calibrated_reference",
        "message": "Automatic skin-tone matching is unavailable without a calibrated reference. You can select your skin tone manually.",
    },
    "analyzer_unavailable": {
        "category": "model_unavailable",
        "message": "Automated analysis is temporarily unavailable. You can enter or update your details manually.",
    },
    "low_confidence": {
        "category": "unknown_observation",
        "message": "The photo did not provide enough clear detail. Try a clearer photo or enter your details manually.",
    },
}


_SYSTEM_DEPENDENCY_REASONS: frozenset[str] = frozenset({
    "missing_skin_reference",
    "analyzer_unavailable",
    "independent_body_person_detector_unavailable",
})

# Exact manual-fallback availability per appearance attribute/subject (WP-M3-6 §13).
# Geometric/landmark subjects (`face_proportions`, `face_width_length`,
# `facial_landmarks`, `facial_symmetry`) have NO manual editor; descriptive
# facial attributes (`foreheadHeightCategory`, `jawlineShape`, `chinShape`,
# `cheekboneProminence`) and `faceShape` DO have manual editors.
MANUAL_FALLBACK_SUPPORT: dict[str, dict[str, Any]] = {
    "faceShape": {"supported": True, "requires_auth": True, "surface": "profile_style_dna"},
    "face_shape": {"supported": True, "requires_auth": True, "surface": "profile_style_dna"},
    "forehead": {"supported": True, "requires_auth": True, "surface": "current_appearance_editor", "field": "foreheadHeightCategory"},
    "jawline_chin": {"supported": True, "requires_auth": True, "surface": "current_appearance_editor", "field": "jawlineShape"},
    "cheekbones": {"supported": True, "requires_auth": True, "surface": "current_appearance_editor", "field": "cheekboneProminence"},
    "face_proportions": {"supported": False, "requires_auth": False, "surface": None},
    "face_width_length": {"supported": False, "requires_auth": False, "surface": None},
    "facial_landmarks": {"supported": False, "requires_auth": False, "surface": None},
    "facial_symmetry": {"supported": False, "requires_auth": False, "surface": None},
    "hairType": {"supported": True, "requires_auth": True, "surface": "profile_style_dna"},
    "hairDensity": {"supported": True, "requires_auth": True, "surface": "profile_style_dna"},
    "hairLengthCategory": {"supported": True, "requires_auth": True, "surface": "current_appearance_editor"},
    "hairColor": {"supported": True, "requires_auth": True, "surface": "current_appearance_editor"},
    "hairlineBoundaryShape": {"supported": True, "requires_auth": True, "surface": "current_appearance_editor"},
    "beardPresent": {"supported": True, "requires_auth": True, "surface": "current_appearance_editor"},
    "beardDensity": {"supported": True, "requires_auth": True, "surface": "current_appearance_editor"},
    "beardLengthCategory": {"supported": True, "requires_auth": True, "surface": "current_appearance_editor"},
    "beardColor": {"supported": True, "requires_auth": True, "surface": "current_appearance_editor"},
    "skinTone": {"supported": True, "requires_auth": True, "surface": "profile_style_dna"},
    "bodyType": {"supported": True, "requires_auth": True, "surface": "profile_style_dna"},
    "bodyShape": {"supported": True, "requires_auth": True, "surface": "skin_body_editor"},
}


def is_manual_fallback_supported(
    *,
    domain: SuitabilityDomain | None = None,
    attributes: tuple[str, ...] | list[str] | None = None,
) -> bool:
    """Return True only when an implemented manual fallback exists for the target."""
    if attributes:
        return any(
            MANUAL_FALLBACK_SUPPORT.get(attr, {}).get("supported", False)
            for attr in attributes
        )
    if domain in {"face", "hair", "beard", "skin", "body"}:
        return True
    return False


def build_recapture_guidance(
    reasons: tuple[str, ...] | list[str],
    *,
    domain: SuitabilityDomain | None = None,
    attributes: tuple[str, ...] | list[str] | None = None,
) -> dict[str, Any]:
    """Build non-coercive recapture and manual-fallback guidance for insufficient evidence."""
    manual_available = is_manual_fallback_supported(domain=domain, attributes=attributes)
    items: list[dict[str, Any]] = []
    seen_cats: set[str] = set()
    for reason in reasons:
        mapped = _RECAPTURE_GUIDANCE_MAP.get(reason)
        if mapped and mapped["category"] not in seen_cats:
            seen_cats.add(mapped["category"])
            item = dict(mapped)
            item["customer_actionable"] = reason not in _SYSTEM_DEPENDENCY_REASONS
            items.append(item)
    if not items:
        if not manual_available:
            fallback_msg = (
                "Automated geometric measurement is unavailable for this photo. "
                "You can skip this detail or optionally try another front-facing photo."
            )
        else:
            fallback_msg = {
                "hair": "Include the full head when requesting hair analysis, or enter your hair details manually.",
                "beard": "Make the lower face visible when beard assessment is desired, or enter your beard details manually.",
                "skin": "Use even lighting when skin appearance is being assessed, or enter your skin details manually.",
                "body": "Include the relevant body regions when requesting body appearance analysis, or enter your details manually.",
            }.get(
                domain or "",
                "Provide a clearer photo with the relevant region visible, or enter your details manually.",
            )
        items.append({
            "category": "unknown_observation",
            "message": fallback_msg,
            "customer_actionable": True,
        })
    return {
        "manual_fallback_available": manual_available,
        "requires_clothing_removal": False,
        "guidance": items,
    }


def _map_face_subject_status(raw_status: str) -> tuple[AssessabilityStatus, str | None, bool]:
    if raw_status == "assessable":
        return "assessable", None, False
    if raw_status == "assessable_visual_only":
        return "partially_assessable", "visual_only_uncalibrated_forehead", False
    if raw_status == "assessable_experimental_proxy":
        return "partially_assessable", "experimental_image_space_proxy", True
    if raw_status == "limited_pose":
        return "partially_assessable", "limited_pose", False
    if raw_status.startswith("unassessable"):
        return "unassessable", raw_status, False
    return "unknown", raw_status, False


def assess_cross_domain_quality(
    *,
    generic_image_valid: bool = True,
    image_diagnostics: Mapping[str, Any] | None = None,
    mediapipe_face_count: int | None = None,
    vlm_face_shape: str | None = None,
    body_subject_count: int | None = None,
    vlm_body_subject: str | None = None,
    background_person_suspected: bool | None = None,
    workflow_scope: SuitabilityDomain = "face",
    pose_quality: str | None = None,
    face_width_px: float | None = None,
    upper_face_visible: bool | None = None,
    lower_face_visible: bool | None = None,
    hairline_visible: bool | None = None,
    hair_region_visible: bool | None = None,
    headwear_or_occlusion: bool | None = None,
    hair_partially_outside: bool | None = None,
    beard_region_occluded: bool | None = None,
    beard_present_observed: bool | None = None,
    skin_reference_available: bool = False,
    skin_reference_calibrated: bool | None = None,
    bare_skin_visible: bool | None = None,
    lighting_usable: bool | None = None,
    full_body_framed: bool | None = None,
    loose_or_bulky_clothing: bool | None = None,
    waist_hip_shoulder_proportions_visible: bool | None = None,
    facial_subject_statuses: Mapping[str, str] | None = None,
) -> dict[str, Any]:
    """Orchestrate cross-domain image quality, subject association, suitability, and assessability."""
    subject_assoc = assess_subject_association(
        mediapipe_face_count=mediapipe_face_count,
        vlm_face_shape=vlm_face_shape,
        body_subject_count=body_subject_count,
        vlm_body_subject=vlm_body_subject,
        background_person_suspected=background_person_suspected,
        workflow_scope=workflow_scope,
    )
    eff_subject_count = (
        2
        if subject_assoc["status"] == "ambiguous_subject"
        else (0 if subject_assoc["status"] == "no_subject_detected" else body_subject_count)
    )
    face_suit = assess_face_suitability(
        face_count=mediapipe_face_count,
        pose_quality=pose_quality,
        face_width_px=face_width_px,
        upper_face_visible=upper_face_visible,
        lower_face_visible=lower_face_visible,
        hairline_visible=hairline_visible,
        facial_subject_statuses=facial_subject_statuses,
    )
    hair_suit = assess_hair_suitability(
        subject_present=(False if eff_subject_count == 0 else (True if mediapipe_face_count == 1 or body_subject_count == 1 else None)),
        hair_region_visible=hair_region_visible,
        headwear_or_occlusion=headwear_or_occlusion,
        subject_count=(2 if subject_assoc["status"] == "ambiguous_subject" else mediapipe_face_count),
        lighting_usable=lighting_usable,
        hair_partially_outside=hair_partially_outside,
    )
    beard_suit = assess_beard_suitability(
        lower_face_visible=lower_face_visible,
        chin_and_jaw_visible=lower_face_visible,
        beard_region_occluded=beard_region_occluded,
        subject_count=(2 if subject_assoc["status"] == "ambiguous_subject" else mediapipe_face_count),
        lighting_usable=lighting_usable,
        beard_present_observed=beard_present_observed,
    )
    skin_suit = assess_skin_suitability(
        skin_reference_available=skin_reference_available,
        skin_reference_calibrated=skin_reference_calibrated,
        bare_skin_visible=bare_skin_visible,
        lighting_usable=lighting_usable,
        subject_count=(2 if subject_assoc["status"] == "ambiguous_subject" else mediapipe_face_count),
    )
    body_suit = assess_body_suitability(
        subject_count=eff_subject_count if eff_subject_count is not None else (2 if subject_assoc["status"] == "ambiguous_subject" else None),
        full_body_framed=full_body_framed,
        loose_or_bulky_clothing=loose_or_bulky_clothing,
        waist_hip_shoulder_proportions_visible=waist_hip_shoulder_proportions_visible,
    )

    attributes: dict[str, AttributeAssessability] = {}
    for subj, raw_st in face_suit.metadata.get("subject_assessability", {}).items():
        st, rsn, is_proxy = _map_face_subject_status(str(raw_st))
        attributes[subj] = AttributeAssessability(
            attribute=subj,
            domain="face",
            status=st,
            reason=rsn,
            is_experimental_proxy=is_proxy,
        )

    hair_meta = hair_suit.metadata.get("attribute_assessability", {})
    for attr in ("hairType", "hairDensity", "hairLengthCategory", "hairColor", "hairlineBoundaryShape"):
        if not hair_suit.assessable and hair_suit.status == "unsuitable":
            attributes[attr] = AttributeAssessability(
                attribute=attr, domain="hair", status="unassessable", reason=",".join(hair_suit.reasons)
            )
        elif attr in hair_meta:
            attributes[attr] = AttributeAssessability(
                attribute=attr, domain="hair", status="unassessable", reason=str(hair_meta[attr])
            )
        elif hair_suit.status == "unknown":
            attributes[attr] = AttributeAssessability(
                attribute=attr, domain="hair", status="unknown", reason="hair_suitability_unknown"
            )
        else:
            attributes[attr] = AttributeAssessability(attribute=attr, domain="hair", status="assessable")

    for attr in ("beardPresent", "beardDensity", "beardLengthCategory", "beardColor"):
        if not beard_suit.assessable and beard_suit.status == "unsuitable":
            attributes[attr] = AttributeAssessability(
                attribute=attr, domain="beard", status="unassessable", reason=",".join(beard_suit.reasons)
            )
        elif beard_suit.status == "unknown":
            attributes[attr] = AttributeAssessability(
                attribute=attr, domain="beard", status="unknown", reason="beard_suitability_unknown"
            )
        elif attr != "beardPresent" and beard_present_observed is False:
            attributes[attr] = AttributeAssessability(
                attribute=attr, domain="beard", status="not_evaluated", reason="beard_absent"
            )
        else:
            attributes[attr] = AttributeAssessability(attribute=attr, domain="beard", status="assessable")

    if not skin_reference_available:
        attributes["skinTone"] = AttributeAssessability(
            attribute="skinTone",
            domain="skin",
            status="dependency_unavailable",
            reason="missing_skin_reference",
            dependency_unavailable="approved_calibrated_skin_reference",
        )
    elif not skin_suit.assessable:
        attributes["skinTone"] = AttributeAssessability(
            attribute="skinTone",
            domain="skin",
            status="unassessable" if skin_suit.status == "unsuitable" else "unknown",
            reason=",".join(skin_suit.reasons),
        )
    else:
        attributes["skinTone"] = AttributeAssessability(attribute="skinTone", domain="skin", status="assessable")

    body_meta = body_suit.metadata.get("attribute_assessability", {})
    for attr in ("bodyType", "bodyShape"):
        if subject_assoc.get("body_subject_count_status") == "dependency_unavailable" and body_suit.status == "unknown":
            attributes[attr] = AttributeAssessability(
                attribute=attr,
                domain="body",
                status="dependency_unavailable",
                reason="independent_body_person_detector_unavailable",
                dependency_unavailable="independent_body_person_detector",
            )
        elif attr in body_meta:
            attributes[attr] = AttributeAssessability(
                attribute=attr, domain="body", status="unassessable", reason=str(body_meta[attr])
            )
        elif not body_suit.assessable:
            attributes[attr] = AttributeAssessability(
                attribute=attr,
                domain="body",
                status="unassessable" if body_suit.status == "unsuitable" else "unknown",
                reason=",".join(body_suit.reasons),
            )
        else:
            attributes[attr] = AttributeAssessability(attribute=attr, domain="body", status="assessable")

    domain_map = {
        "face": face_suit,
        "hair": hair_suit,
        "beard": beard_suit,
        "skin": skin_suit,
        "body": body_suit,
    }
    scoped_reasons: list[str] = []
    if subject_assoc.get("status") == "ambiguous_subject":
        scoped_reasons.append("ambiguous_subject")
    primary_suit = domain_map.get(workflow_scope)
    if primary_suit is not None:
        scoped_reasons.extend(primary_suit.reasons)

    return {
        "generic_image_valid": generic_image_valid,
        "image_quality_diagnostics": dict(image_diagnostics) if image_diagnostics else None,
        "subject_association": subject_assoc,
        "domain_suitability": {
            "face": face_suit.to_dict(),
            "hair": hair_suit.to_dict(),
            "beard": beard_suit.to_dict(),
            "skin": skin_suit.to_dict(),
            "body": body_suit.to_dict(),
        },
        "attribute_assessability": {k: v.to_dict() for k, v in attributes.items()},
        "recapture_guidance": (
            {"manual_fallback_available": True, "requires_clothing_removal": False, "guidance": []}
            if workflow_scope == "face" and not scoped_reasons
            else build_recapture_guidance(scoped_reasons, domain=workflow_scope)
        ),
    }
