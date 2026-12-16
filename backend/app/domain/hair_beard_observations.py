"""Run-scoped visual observations of current hair and beard."""

from dataclasses import dataclass
from datetime import datetime

from app.domain.current_hair_beard import CHOICES, FIELDS
from app.domain.style_scalars import _STYLE_SCALARS

CONTRACT_VERSION = "hair-beard-vision-v1"
PROMPT_VERSION = "hair-beard-prompt-v2-clarified"
LEGACY_PROMPT_VERSION = "hair-beard-prompt-v1"
FOCUSED_PROMPT_VERSION = "hair-beard-focused-v1"
ASSESSABILITY_PROMPT_VERSION = "hair-beard-assessability-v1"
SOURCE = "ollama-vision-v1"
_REGISTRY = {
    **{
        key: (_STYLE_SCALARS[key].wire, tuple(sorted(_STYLE_SCALARS[key].choices or ())))
        for key in ("hair_type", "hair_density")
    },
    **{FIELDS[wire]: (wire, CHOICES[wire]) for wire in (
        "hairLengthCategory", "hairColor", "hairlineBoundaryShape",
        "beardDensity", "beardColor", "beardLengthCategory",
    )},
    "beard_present": ("beardPresent", ()),
}
REVIEW_FIELDS = {wire: (key, choices) for key, (wire, choices) in _REGISTRY.items()}


def prompt_rules() -> str:
    fields = "\n".join(
        f"- {key}: {', '.join(choices) if choices else 'JSON true or false'}"
        for key, (_, choices) in _REGISTRY.items()
    )
    return (
        '\nFor one clearly identified subject, optionally include a "hair_beard" object. '
        'Every included field inside "hair_beard" MUST be an object '
        '{"value": <allowed value>, "visibility": "clear"} or null (never a bare string or boolean). '
        'Example: "hair_beard": {"hair_type": {"value": "wavy", "visibility": "clear"}, '
        '"beard_present": {"value": false, "visibility": "clear"}}. '
        "Omit or use null for cropped, covered, shadowed, blurry or ambiguous features. "
        "Only report beard_present=false when the beard area is clearly visible and bare. "
        "If the lower face, jaw, or chin is cropped or occluded, omit beard_present or set it to null (never false). "
        "Omit beard details if no beard is visible. Judge hair type by curl pattern, "
        "density independently of length (do not infer density from volume alone), "
        "color by visible color under adequate light, "
        "length descriptively and hairline only when the actual contour is visible. "
        "Do not infer natural color, strand thickness, measurements or catalog styles. "
        "Use these exact field names and values:\n" + fields
    )


def legacy_prompt_rules() -> str:
    fields = "\n".join(
        f"- {key}: {', '.join(choices) if choices else 'JSON true or false'}"
        for key, (_, choices) in _REGISTRY.items()
    )
    return (
        '\nFor one clearly identified subject, optionally include a "hair_beard" object. '
        'Each field must be {"value": <allowed value>, "visibility": "clear"} or null. '
        "Omit or use null for cropped, covered, shadowed, blurry or ambiguous features. "
        "Only report beard_present=false when the beard area is clearly visible and bare. "
        "Omit beard details if no beard is visible. Judge hair type by curl pattern, "
        "density independently of length, color by visible color under adequate light, "
        "length descriptively and hairline only when the actual contour is visible. "
        "Do not infer natural color, strand thickness, measurements or catalog styles. "
        "Use these exact field names and values:\n" + fields
    )


def focused_prompt_rules() -> str:
    """Isolated development prompt focused solely on hair and beard extraction."""
    fields = "\n".join(
        f"- {key}: {', '.join(choices) if choices else 'JSON true or false'}"
        for key, (_, choices) in _REGISTRY.items()
    )
    return (
        "Analyze ONLY the hair and beard of the single primary subject in this image. "
        "Reply with STRICT JSON only, no other text:\n"
        '{"subject": "single" | "none" | "multiple", "hair_beard": { ... }}\n'
        'If subject is "none" or "multiple", omit "hair_beard" or set it to null.\n'
        'Every included field inside "hair_beard" MUST be {"value": <allowed>, "visibility": "clear"} or null '
        "(never a bare string or boolean).\n"
        "Omit or use null for any cropped, occluded, blurry, shadowed, or ambiguous feature. "
        "Only report beard_present=false when the lower face, jaw, and chin are clearly visible and bare. "
        "If the lower face is cropped or covered, omit beard_present (never report false). "
        "Omit beard details when no beard is visible or beard_present is false/unknown.\n"
        "Allowed fields and values:\n" + fields
    )


def assessability_prompt_rules() -> str:
    """Isolated development prompt requesting explicit per-attribute assessability."""
    fields = "\n".join(
        f"- {key}: {', '.join(choices) if choices else 'JSON true or false'}"
        for key, (_, choices) in _REGISTRY.items()
    )
    return (
        "Evaluate hair and beard assessability and attributes for a single subject. "
        "Reply with STRICT JSON only, no other text:\n"
        '{"subject": "single" | "none" | "multiple", "hair_beard": {\n'
        '  "<field>": {"assessable": true | false, "value": <allowed or null>, "reason": "<short reason if false>"}\n'
        "}}\n"
        "Rules:\n"
        '- If subject is "none" or "multiple", set assessable=false for all fields.\n'
        "- If assessable is true, provide a valid allowed value.\n"
        "- If assessable is false, value MUST be null and reason must explain why (e.g. cropped, occluded, blurry, dark, headwear).\n"
        "- Never report beard_present=false unless the lower face, jaw, and chin are clearly visible and bare.\n"
        "Allowed fields and values:\n" + fields
    )


@dataclass(frozen=True)
class HairBeardObservations:
    values: tuple[tuple[str, str | bool], ...]
    source: str
    model_version: str
    analysis_timestamp: datetime
    prompt_version: str | None = None

    @classmethod
    def parse(
        cls,
        raw: object,
        *,
        source: str,
        model_version: str,
        analysis_timestamp: datetime,
        prompt_version: str | None = None,
    ) -> "HairBeardObservations | None":
        if not isinstance(raw, dict):
            return None
        values = {}
        for key, (wire, choices) in _REGISTRY.items():
            item = raw.get(key)
            if not isinstance(item, dict) or item.get("visibility") != "clear":
                continue
            value = item.get("value")
            if key == "beard_present":
                if type(value) is bool:
                    values[wire] = value
            elif isinstance(value, str) and value in choices:
                values[wire] = value
        if values.get("beardPresent") is False and any(
            key.startswith("beard") and key != "beardPresent" for key in values
        ):
            values = {key: value for key, value in values.items() if not key.startswith("beard")}
        if not values:
            return None
        return cls(
            tuple(values.items()),
            source,
            model_version,
            analysis_timestamp,
            prompt_version=prompt_version,
        )

    @classmethod
    def parse_assessability(
        cls,
        raw: object,
        *,
        source: str,
        model_version: str,
        analysis_timestamp: datetime,
        prompt_version: str | None = ASSESSABILITY_PROMPT_VERSION,
    ) -> tuple["HairBeardObservations | None", dict[str, dict[str, object]]]:
        """Parse explicit per-attribute assessability responses for evaluation."""
        if not isinstance(raw, dict):
            return None, {}
        values: dict[str, str | bool] = {}
        assessability: dict[str, dict[str, object]] = {}
        for key, (wire, choices) in _REGISTRY.items():
            item = raw.get(key)
            if not isinstance(item, dict):
                continue
            is_assessable = item.get("assessable")
            reason = item.get("reason")
            value = item.get("value")
            if type(is_assessable) is not bool:
                continue
            assessability[wire] = {
                "assessable": is_assessable,
                "reason": str(reason).strip() if isinstance(reason, str) and reason.strip() else None,
            }
            if not is_assessable:
                continue
            if key == "beard_present":
                if type(value) is bool:
                    values[wire] = value
            elif isinstance(value, str) and value in choices:
                values[wire] = value
        if values.get("beardPresent") is False and any(
            key.startswith("beard") and key != "beardPresent" for key in values
        ):
            values = {key: value for key, value in values.items() if not key.startswith("beard")}
        obs = (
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
        return obs, assessability

    def to_wire(self, source_run_id: str) -> dict:
        return project_observations(
            self.values, source=self.source, model_version=self.model_version,
            analysis_timestamp=self.analysis_timestamp, source_run_id=source_run_id,
            contract_version=CONTRACT_VERSION,
            prompt_version=self.prompt_version,
        )


def project_observations(
    values: tuple[tuple[str, str | bool], ...], *, source: str, model_version: str,
    analysis_timestamp: datetime, source_run_id: str, contract_version: str,
    prompt_version: str | None = None,
) -> dict:
    def _entry(value: str | bool) -> dict:
        item = {
            "value": value,
            "status": "estimated",
            "source": source,
            "capture_timestamp": None,
            "analysis_timestamp": analysis_timestamp.isoformat(),
            "model_version": model_version,
            "algorithm_version": contract_version,
            "source_run_id": source_run_id,
            "evidence_quality": "unknown",
            "confidence": None,
            "confirmed_by_user": False,
            "limitations": ["Image estimate. Visibility and classification accuracy are unverified."],
        }
        if prompt_version is not None:
            item["prompt_version"] = prompt_version
        return item

    return {field: _entry(value) for field, value in values}
