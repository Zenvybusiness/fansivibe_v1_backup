"""Versioned garment attribute envelope (WD-CLOSE-02A-R1, DB-W02).

Pure domain rules shared by the API schemas and the application use cases.
The envelope is stored as JSONB on ``wardrobe_items.attributes``::

    {
      "version": 1,
      "pattern": {"value": "striped", "source": "ai_estimated", "confidence": 0.7},
      "sleeve": {"value": "long", "source": "customer_confirmed", "confidence": null},
      "neckline": {"value": null, "source": "unknown", "confidence": null}
    }

Rules:
- ``None`` means no information at all; it is never "confirmed absent".
- ``unknown`` with a null value is an explicit clear for that attribute.
- Confidence is only accepted for ``ai_estimated`` values. It is never
  synthesized: callers pass only a confidence the producer actually emitted.
- Customer-provided/confirmed values cannot be silently replaced by a later
  AI estimate (see :func:`merge_attribute_envelopes`).
"""

from __future__ import annotations

from typing import Any

ENVELOPE_VERSION = 1
ATTRIBUTE_KEYS = (
    "pattern",
    "sleeve",
    "neckline",
    "length",
    "condition",
    "secondaryColors",
    "measurements",
    "construction",
    "stretch",
    "easeRequirements",
)
SOURCES = ("ai_estimated", "customer_provided", "customer_confirmed", "unknown")
SOURCE_RANK = {
    "unknown": 0,
    "ai_estimated": 1,
    "customer_provided": 2,
    "customer_confirmed": 3,
}
_LIST_VALUED = frozenset({"secondaryColors"})


class AttributeEnvelopeError(ValueError):
    """Raised when an attribute envelope is malformed or unsupported."""


def _clean_value(key: str, value: Any) -> Any:
    if value is None:
        return None
    if key in _LIST_VALUED:
        if not isinstance(value, list):
            raise AttributeEnvelopeError(f"{key} must be a list of strings")
        cleaned = []
        for entry in value:
            if not isinstance(entry, str) or not entry.strip():
                raise AttributeEnvelopeError(f"{key} entries must be non-empty strings")
            normalized = entry.strip().lower()
            if normalized in cleaned:
                raise AttributeEnvelopeError(f"{key} contains duplicate entries")
            cleaned.append(normalized)
        return cleaned
    if key == "construction":
        values = value if isinstance(value, list) else [value]
        if not values or any(not isinstance(entry, str) or not entry.strip() for entry in values):
            raise AttributeEnvelopeError("construction must contain non-empty strings")
        return [entry.strip() for entry in values]
    if key == "stretch":
        if type(value) is not bool:
            raise AttributeEnvelopeError("stretch must be a boolean")
        return value
    if not isinstance(value, str) or not value.strip():
        raise AttributeEnvelopeError(f"{key} must be a non-empty string or null")
    return value.strip()


def validate_attribute_envelope(value: Any) -> dict[str, Any] | None:
    """Validate and normalize one envelope. ``None`` stays ``None``."""
    if value is None:
        return None
    if not isinstance(value, dict):
        raise AttributeEnvelopeError("attributes must be an object or null")
    if value.get("version") != ENVELOPE_VERSION or isinstance(
        value.get("version"), bool
    ):
        raise AttributeEnvelopeError("attributes.version must be 1")
    unknown_keys = set(value) - {"version", *ATTRIBUTE_KEYS}
    if unknown_keys:
        raise AttributeEnvelopeError(
            "unsupported attribute keys: " + ", ".join(sorted(unknown_keys))
        )
    normalized: dict[str, Any] = {"version": ENVELOPE_VERSION}
    for key in ATTRIBUTE_KEYS:
        if key not in value:
            continue
        entry = value[key]
        if key in {"measurements", "easeRequirements"}:
            if not isinstance(entry, list) or len(entry) > 20:
                raise AttributeEnvelopeError("measurements must be a list of at most 20 entries")
            normalized_measurements = []
            for measurement in entry:
                if not isinstance(measurement, dict):
                    raise AttributeEnvelopeError("measurement entries must be objects")
                allowed = {
                    "point", "value", "unit", "definition", "source", "verificationStatus",
                    "uncertainty", "measuredAt", "variantId", "minimum", "maximum",
                }
                if set(measurement) - allowed:
                    raise AttributeEnvelopeError("measurement entry contains unsupported fields")
                if key == "easeRequirements":
                    valid = (
                        isinstance(measurement.get("point"), str) and bool(measurement["point"].strip())
                        and isinstance(measurement.get("minimum"), (int, float))
                        and not isinstance(measurement.get("minimum"), bool)
                        and isinstance(measurement.get("maximum"), (int, float))
                        and not isinstance(measurement.get("maximum"), bool)
                        and 0 <= measurement["minimum"] <= measurement["maximum"] <= 1_000_000
                        and measurement.get("unit") in {"cm", "mm", "in"}
                        and measurement.get("source") in SOURCES
                        and measurement.get("verificationStatus") in {"unknown", "customer_reported"}
                    )
                    if not valid:
                        raise AttributeEnvelopeError("ease requirement has invalid range, unit, or provenance")
                    normalized_measurements.append(dict(measurement))
                    continue
                if (
                    not isinstance(measurement.get("point"), str) or not measurement["point"].strip()
                    or isinstance(measurement.get("value"), bool)
                    or not isinstance(measurement.get("value"), (int, float))
                    or not 0 < float(measurement["value"]) <= 1_000_000
                    or measurement.get("unit") not in {"cm", "mm", "in"}
                    or measurement.get("definition") not in {"circumference", "flat_width", "length"}
                    or measurement.get("source") not in SOURCES
                    or measurement.get("verificationStatus") not in {"unknown", "customer_reported"}
                ):
                    raise AttributeEnvelopeError("measurement entry has invalid value, unit, provenance, or definition")
                normalized_measurements.append(dict(measurement))
            normalized[key] = normalized_measurements
            continue
        if not isinstance(entry, dict):
            raise AttributeEnvelopeError(f"attributes.{key} must be an object")
        extra = set(entry) - {"value", "source", "confidence"}
        if extra:
            raise AttributeEnvelopeError(
                f"attributes.{key} has unsupported fields: " + ", ".join(sorted(extra))
            )
        if "source" not in entry or "value" not in entry:
            raise AttributeEnvelopeError(
                f"attributes.{key} requires value and source"
            )
        source = entry["source"]
        if source not in SOURCES:
            raise AttributeEnvelopeError(f"attributes.{key}.source is not supported")
        cleaned = _clean_value(key, entry["value"])
        confidence = entry.get("confidence")
        if confidence is not None:
            if isinstance(confidence, bool) or not isinstance(confidence, (int, float)):
                raise AttributeEnvelopeError(
                    f"attributes.{key}.confidence must be a number or null"
                )
            if not 0.0 <= float(confidence) <= 1.0:
                raise AttributeEnvelopeError(
                    f"attributes.{key}.confidence must be between 0 and 1"
                )
            if source != "ai_estimated":
                raise AttributeEnvelopeError(
                    f"attributes.{key}.confidence is only valid for ai_estimated"
                )
            confidence = float(confidence)
        if source == "unknown" and cleaned is not None:
            raise AttributeEnvelopeError(
                f"attributes.{key}: unknown source requires a null value"
            )
        if cleaned is None and source != "unknown":
            raise AttributeEnvelopeError(
                f"attributes.{key}: null value requires the unknown source"
            )
        normalized[key] = {
            "value": cleaned,
            "source": source,
            "confidence": confidence,
        }
    return normalized


def merge_attribute_envelopes(
    existing: dict[str, Any] | None, incoming: dict[str, Any] | None
) -> dict[str, Any] | None:
    """Merge a partial envelope into the stored one.

    - Attributes absent from ``incoming`` are preserved.
    - ``{"value": null, "source": "unknown"}`` explicitly clears one attribute.
    - A lower-ranked source (AI) never overwrites a higher-ranked one
      (customer-provided/confirmed).
    """
    current = validate_attribute_envelope(existing) or {"version": ENVELOPE_VERSION}
    update = validate_attribute_envelope(incoming)
    if update is None:
        return existing
    merged = {key: entry for key, entry in current.items() if key != "version"}
    for key, entry in update.items():
        if key == "version":
            continue
        previous = merged.get(key)
        if entry["source"] == "unknown" and entry["value"] is None:
            merged.pop(key, None)
            continue
        if previous and SOURCE_RANK[previous["source"]] > SOURCE_RANK[entry["source"]]:
            continue
        merged[key] = entry
    return {"version": ENVELOPE_VERSION, **merged} if merged else None


def extraction_attribute_envelope(values: dict[str, Any]) -> dict[str, Any] | None:
    """Build an AI-estimated envelope from observed extraction values.

    No confidence is attached: the extraction produces one overall confidence,
    not per-attribute confidences, and values are never invented.
    """
    envelope: dict[str, Any] = {"version": ENVELOPE_VERSION}
    for key in ATTRIBUTE_KEYS:
        value = values.get(key)
        if value in (None, "", []):
            continue
        envelope[key] = {"value": value, "source": "ai_estimated", "confidence": None}
    try:
        return validate_attribute_envelope(envelope) if len(envelope) > 1 else None
    except AttributeEnvelopeError:
        return None
