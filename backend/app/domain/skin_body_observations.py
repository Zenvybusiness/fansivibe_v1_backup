"""Run-scoped estimates for supported skin and body capture modes."""

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from typing import Literal

from app.domain.hair_beard_observations import project_observations
from app.domain.skin_body_profile import CHOICES
from app.domain.style_scalars import _STYLE_SCALARS

CONTRACT_VERSION = "skin-body-vision-v1"
CaptureScope = Literal["face", "full_body"]
_SKIN_CODES = _STYLE_SCALARS["skin_tone"].choices
_BODY_TYPES = _STYLE_SCALARS["body_type"].choices

REVIEW_FIELDS: dict[str, tuple[str, tuple[str, ...]]] = {
    "skinTone": ("skin_tone", tuple(sorted(_SKIN_CODES))),
    "bodyType": ("body_type", tuple(sorted(_BODY_TYPES))),
    "bodyShape": ("body_shape", tuple(CHOICES["bodyShape"])),
}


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


@dataclass(frozen=True)
class SkinBodyObservations:
    values: tuple[tuple[str, str], ...]
    source: str
    model_version: str
    analysis_timestamp: datetime

    @classmethod
    def parse(
        cls, raw: object, *, scope: CaptureScope, skin_reference: Mapping[str, str] | None,
        source: str, model_version: str, analysis_timestamp: datetime,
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
        return cls(tuple(values.items()), source, model_version, analysis_timestamp) if values else None

    def to_wire(self, source_run_id: str) -> dict:
        return project_observations(
            self.values, source=self.source, model_version=self.model_version,
            analysis_timestamp=self.analysis_timestamp, source_run_id=source_run_id,
            contract_version=CONTRACT_VERSION,
        )
