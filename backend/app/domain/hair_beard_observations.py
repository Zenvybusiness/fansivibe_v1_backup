"""Run-scoped visual observations of current hair and beard."""

from dataclasses import dataclass
from datetime import datetime

from app.domain.current_hair_beard import CHOICES, FIELDS
from app.domain.style_scalars import _STYLE_SCALARS

CONTRACT_VERSION = "hair-beard-vision-v1"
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
        'Each field must be {"value": <allowed value>, "visibility": "clear"} or null. '
        "Omit or use null for cropped, covered, shadowed, blurry or ambiguous features. "
        "Only report beard_present=false when the beard area is clearly visible and bare. "
        "Omit beard details if no beard is visible. Judge hair type by curl pattern, "
        "density independently of length, color by visible color under adequate light, "
        "length descriptively and hairline only when the actual contour is visible. "
        "Do not infer natural color, strand thickness, measurements or catalog styles. "
        "Use these exact field names and values:\n" + fields
    )


@dataclass(frozen=True)
class HairBeardObservations:
    values: tuple[tuple[str, str | bool], ...]
    source: str
    model_version: str
    analysis_timestamp: datetime

    @classmethod
    def parse(
        cls, raw: object, *, source: str, model_version: str, analysis_timestamp: datetime,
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
        return cls(tuple(values.items()), source, model_version, analysis_timestamp)

    def to_wire(self, source_run_id: str) -> dict:
        return project_observations(
            self.values, source=self.source, model_version=self.model_version,
            analysis_timestamp=self.analysis_timestamp, source_run_id=source_run_id,
            contract_version=CONTRACT_VERSION,
        )


def project_observations(
    values: tuple[tuple[str, str | bool], ...], *, source: str, model_version: str,
    analysis_timestamp: datetime, source_run_id: str, contract_version: str,
) -> dict:
    return {
        field: {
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
        for field, value in values
    }
