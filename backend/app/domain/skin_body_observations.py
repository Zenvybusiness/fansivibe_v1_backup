"""Run-scoped estimates for supported skin and body capture modes."""

from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Literal

from app.domain.hair_beard_observations import project_observations
from app.domain.skin_body_profile import CHOICES
from app.domain.style_scalars import _STYLE_SCALARS

CONTRACT_VERSION = "skin-body-vision-v1"
LEGACY_PROMPT_VERSION = "skin-body-prompt-v1"
CLARIFIED_PROMPT_VERSION = "skin-body-prompt-v2-clarified"
BODY_LEGACY_PROMPT_VERSION = "body-prompt-v1"
BODY_CLARIFIED_PROMPT_VERSION = "body-prompt-v2-clarified"
CaptureScope = Literal["face", "full_body"]
_SKIN_CODES = _STYLE_SCALARS["skin_tone"].choices
_BODY_TYPES = _STYLE_SCALARS["body_type"].choices

REVIEW_FIELDS: dict[str, tuple[str, tuple[str, ...]]] = {
    "skinTone": ("skin_tone", tuple(sorted(_SKIN_CODES))),
    "bodyType": ("body_type", tuple(sorted(_BODY_TYPES))),
    "bodyShape": ("body_shape", tuple(CHOICES["bodyShape"])),
}


SUPPORTED_SKIN_CODES: tuple[str, ...] = tuple(sorted(_SKIN_CODES))


@dataclass(frozen=True)
class SkinReferenceValidationResult:
    """Validation result for FANSIVIBE_VISION_SKIN_REFERENCE and calibration metadata."""

    is_valid_structure: bool
    is_complete: bool
    is_calibrated: bool
    is_runtime_ready: bool
    is_owner_approved: bool = False
    is_production_authorized: bool = False
    approved_codes: tuple[str, ...] = ()
    missing_codes: tuple[str, ...] = ()
    unsupported_codes: tuple[str, ...] = ()
    empty_descriptions: tuple[str, ...] = ()
    duplicate_labels: tuple[tuple[str, ...], ...] = ()
    errors: tuple[str, ...] = ()
    metadata_warnings: tuple[str, ...] = ()
    reference_source: str | None = None
    version: str | None = None
    calibration_provenance: str | None = None
    lighting_metadata: Mapping[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "is_valid_structure": self.is_valid_structure,
            "is_complete": self.is_complete,
            "is_calibrated": self.is_calibrated,
            "is_runtime_ready": self.is_runtime_ready,
            "is_owner_approved": self.is_owner_approved,
            "is_production_authorized": self.is_production_authorized,
            "approved_codes": list(self.approved_codes),
            "missing_codes": list(self.missing_codes),
            "unsupported_codes": list(self.unsupported_codes),
            "empty_descriptions": list(self.empty_descriptions),
            "duplicate_labels": [list(g) for g in self.duplicate_labels],
            "errors": list(self.errors),
            "metadata_warnings": list(self.metadata_warnings),
            "reference_source": self.reference_source,
            "version": self.version,
            "calibration_provenance": self.calibration_provenance,
            "lighting_metadata": dict(self.lighting_metadata),
        }


def validate_skin_reference(
    raw: object,
    *,
    reference_source: str | None = None,
    version: str | None = None,
    calibration_provenance: str | None = None,
    lighting_metadata: Mapping[str, Any] | None = None,
    owner_approved: bool = False,
    production_authorized: bool = False,
) -> SkinReferenceValidationResult:
    """Validate FANSIVIBE_VISION_SKIN_REFERENCE structure, coverage, and calibration readiness.

    Preserves fail-closed behavior: descriptive text alone does NOT establish
    color calibration (``is_calibrated`` remains ``False`` without explicit
    ``calibration_provenance``).
    """
    if not isinstance(raw, Mapping):
        return SkinReferenceValidationResult(
            is_valid_structure=False,
            is_complete=False,
            is_calibrated=False,
            is_runtime_ready=False,
            missing_codes=SUPPORTED_SKIN_CODES,
            errors=("invalid_reference_structure",),
            reference_source=reference_source,
            version=version,
            calibration_provenance=calibration_provenance,
            lighting_metadata=dict(lighting_metadata or {}),
        )

    errors: list[str] = []
    warnings_list: list[str] = []
    unsupported: list[str] = []
    empty_desc: list[str] = []
    valid_map: dict[str, str] = {}
    label_to_codes: dict[str, list[str]] = {}

    for code, desc in raw.items():
        if not isinstance(code, str) or code not in _SKIN_CODES:
            unsupported.append(str(code))
            continue
        if not isinstance(desc, str) or not desc.strip():
            empty_desc.append(code)
            continue
        cleaned = desc.strip()
        valid_map[code] = cleaned
        norm_label = " ".join(cleaned.lower().split())
        label_to_codes.setdefault(norm_label, []).append(code)

    missing = tuple(c for c in SUPPORTED_SKIN_CODES if c not in valid_map)
    dup_groups = tuple(
        tuple(sorted(codes)) for codes in label_to_codes.values() if len(codes) > 1
    )

    if unsupported:
        errors.append("unsupported_skin_codes")
    if empty_desc:
        errors.append("empty_reference_descriptions")
    if dup_groups:
        errors.append("duplicate_or_conflicting_labels")
    if not raw:
        errors.append("empty_reference_map")
    elif missing:
        errors.append("incomplete_skin_code_coverage")

    if not reference_source or not str(reference_source).strip():
        warnings_list.append("missing_reference_source")
    if not version or not str(version).strip():
        warnings_list.append("missing_reference_version")
    if not calibration_provenance or not str(calibration_provenance).strip():
        warnings_list.append("missing_calibration_provenance")
    if not lighting_metadata:
        warnings_list.append("missing_lighting_capture_metadata")

    is_valid_structure = not unsupported and not empty_desc and not dup_groups
    is_complete = len(missing) == 0
    is_calibrated = bool(
        calibration_provenance and str(calibration_provenance).strip()
    )
    is_runtime_ready = is_valid_structure and is_complete and len(valid_map) == len(SUPPORTED_SKIN_CODES)
    is_owner_approved = bool(owner_approved)
    is_production_authorized = bool(
        production_authorized and is_runtime_ready and is_calibrated and is_owner_approved
    )

    return SkinReferenceValidationResult(
        is_valid_structure=is_valid_structure,
        is_complete=is_complete,
        is_calibrated=is_calibrated,
        is_runtime_ready=is_runtime_ready,
        is_owner_approved=is_owner_approved,
        is_production_authorized=is_production_authorized,
        approved_codes=tuple(sorted(valid_map.keys())),
        missing_codes=missing,
        unsupported_codes=tuple(sorted(unsupported)),
        empty_descriptions=tuple(sorted(empty_desc)),
        duplicate_labels=dup_groups,
        errors=tuple(errors),
        metadata_warnings=tuple(warnings_list),
        reference_source=reference_source,
        version=version,
        calibration_provenance=calibration_provenance,
        lighting_metadata=dict(lighting_metadata or {}),
    )


def approved_reference(raw: Mapping[str, str] | None) -> dict[str, str]:
    return {
        code: description.strip()
        for code, description in (raw or {}).items()
        if code in _SKIN_CODES and isinstance(description, str) and description.strip()
    }


def prompt_rules(scope: CaptureScope, skin_reference: Mapping[str, str] | None) -> str:
    prompt = (
        '\nAn optional "skin_body" object may contain estimates. Use null or omit '
        "any unsupported or ambiguous feature. Each estimate needs its canonical value "
        'and "visibility": "clear". Do not estimate independent undertone, health, '
        "identity, attractiveness, measurements, proportions, size or fit."
    )
    if skin_reference:
        prompt += (
            '\nFor "skin_tone", require sufficiently visible bare skin in usable, '
            'neutral lighting and include "lighting": "usable" and "surface": "unobstructed". Abstain for makeup, '
            "filters, shadows, color casts, poor resolution or uncertain reference match. "
            "Match only these reference codes:\n"
            + "\n".join(f"- {key}: {value}" for key, value in sorted(skin_reference.items()))
        )
    else:
        prompt += '\nOmit "skin_tone": no approved visual shade reference is available.'
    if scope == "full_body":
        prompt += (
            '\nFor "body_type" and "body_shape", require an uncropped, unobstructed '
            'full body, a natural pose and undistorted perspective. Include '
            '"framing": "full_body", "silhouette": "clear", "pose": "neutral" '
            'and "perspective": "undistorted" on each estimate. '
            "Abstain if clothing, pose, camera angle, cropping or occlusion hides or "
            "distorts the silhouette. Assess type and shape independently. "
            f'Body type codes: {", ".join(sorted(_BODY_TYPES))}. '
            f'Body shape codes: {", ".join(CHOICES["bodyShape"])}.'
        )
    else:
        prompt += '\nOmit "body_type" and "body_shape": this is a face capture workflow.'
    return prompt


def clarified_prompt_rules(
    scope: CaptureScope,
    skin_reference: Mapping[str, str] | None,
) -> str:
    """Clarified candidate prompt rules with explicit nested JSON structure."""
    prompt = (
        '\nFor one clearly identified subject, optionally include a "skin_body" JSON object '
        '(NOT a list). Every included field inside "skin_body" MUST be a nested JSON object '
        '(never a bare string or list). Use null or omit any unassessable, occluded, or ambiguous feature. '
        "Do not estimate independent undertone, surface appearance, texture, evenness, health, "
        "ethnicity, identity, attractiveness, centimetre measurements, proportions, size, or garment fit."
    )
    if skin_reference:
        prompt += (
            '\nFor "skin_tone", require sufficiently visible bare skin in usable, neutral lighting. '
            'Format: "skin_tone": {"value": "<code_from_reference>", "visibility": "clear", '
            '"lighting": "usable", "surface": "unobstructed"}. '
            "Abstain (omit or null) for makeup, filters, strong shadows, colored lighting, "
            "overexposure, underexposure, poor resolution, or uncertain reference match. "
            "Do NOT invent skin-tone codes; match ONLY these approved reference codes:\n"
            + "\n".join(f"- {key}: {value}" for key, value in sorted(skin_reference.items()))
        )
    else:
        prompt += '\nOmit "skin_tone": no approved calibrated visual shade reference is available.'
    if scope == "full_body":
        body_types = ", ".join(sorted(_BODY_TYPES))
        body_shapes = ", ".join(CHOICES["bodyShape"])
        prompt += (
            '\nFor "body_type" and "body_shape", require a single identifiable subject with an '
            "uncropped, unobstructed full-body silhouette, neutral pose, and undistorted perspective. "
            'Example:\n"skin_body": {\n'
            '  "body_type": {"value": "average", "visibility": "clear", "framing": "full_body", '
            '"silhouette": "clear", "pose": "neutral", "perspective": "undistorted"},\n'
            '  "body_shape": {"value": "rectangle", "visibility": "clear", "framing": "full_body", '
            '"silhouette": "clear", "pose": "neutral", "perspective": "undistorted"}\n'
            "}\n"
            "Abstain (omit or null) if loose/bulky clothing, pose, camera angle, cropping, or "
            "occlusion hides or distorts the silhouette. Assess body_type and body_shape independently: "
            "do not force body_shape when waist/hip/shoulder proportions are unclear. "
            f"Allowed body_type values: {body_types}. "
            f"Allowed body_shape values: {body_shapes}."
        )
    else:
        prompt += '\nOmit "body_type" and "body_shape": this is a face capture workflow.'
    return prompt


def body_prompt_rules(variant: str = "legacy") -> str:
    """Prompt for dedicated full-body capture without requiring a face estimate."""
    if variant == "legacy":
        return (
            'Return only JSON with "subject": "single" for exactly one unambiguous '
            'person, otherwise "unusable"; "lighting": "usable" or "unusable"; '
            'and optional "skin_body". Assess only the clothed silhouette. '
            "A readable face or exposed skin is unnecessary. Omit estimates for "
            "multiple people, obscured or face-only captures, or poor lighting."
            + prompt_rules("full_body", None)
        )
    if variant == "clarified":
        return (
            "Analyze the full-body silhouette of a single person. Reply with STRICT JSON only:\n"
            '{"subject": "single" | "unusable", "lighting": "usable" | "unusable", "skin_body": { ... }}\n'
            'Set "subject": "unusable" and omit "skin_body" if multiple people are present, '
            "no person is visible, or the capture is face-only/cropped. "
            'Set "lighting": "unusable" and omit "skin_body" if lighting is too dark or uneven. '
            "Assess only the visible silhouette; a readable face or bare skin is not required."
            + clarified_prompt_rules("full_body", None)
        )
    raise ValueError(f"Unsupported body prompt variant: {variant}")


@dataclass(frozen=True)
class SkinBodyObservations:
    values: tuple[tuple[str, str], ...]
    source: str
    model_version: str
    analysis_timestamp: datetime
    prompt_version: str | None = None

    @classmethod
    def parse(
        cls, raw: object, *, scope: CaptureScope, skin_reference: Mapping[str, str] | None,
        source: str, model_version: str, analysis_timestamp: datetime,
        prompt_version: str | None = None,
    ) -> "SkinBodyObservations | None":
        if not isinstance(raw, dict):
            return None
        values = {}
        skin = raw.get("skin_tone")
        if isinstance(skin, dict) and skin_reference:
            value = skin.get("value")
            if (
                skin.get("visibility") == "clear" and skin.get("lighting") == "usable"
                and skin.get("surface") == "unobstructed"
                and isinstance(value, str) and value in _SKIN_CODES and value in skin_reference
            ):
                values["skinTone"] = value
        if scope == "full_body":
            for key, wire, choices in (
                ("body_type", "bodyType", _BODY_TYPES),
                ("body_shape", "bodyShape", CHOICES["bodyShape"]),
            ):
                item = raw.get(key)
                if not isinstance(item, dict):
                    continue
                value = item.get("value")
                if (
                    item.get("visibility") == "clear" and item.get("framing") == "full_body"
                    and item.get("silhouette") == "clear" and item.get("pose") == "neutral"
                    and item.get("perspective") == "undistorted"
                    and isinstance(value, str) and value in choices
                ):
                    values[wire] = value
        return (
            cls(
                tuple(values.items()),
                source,
                model_version,
                analysis_timestamp,
                prompt_version=prompt_version,
            )
            if values
            else None
        )

    def to_wire(self, source_run_id: str) -> dict:
        return project_observations(
            self.values, source=self.source, model_version=self.model_version,
            analysis_timestamp=self.analysis_timestamp, source_run_id=source_run_id,
            contract_version=CONTRACT_VERSION,
            prompt_version=self.prompt_version,
        )
