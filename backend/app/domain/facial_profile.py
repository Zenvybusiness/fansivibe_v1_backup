"""Shared Facial Intelligence domain model (8 subjects + provenance + states).

Pure Python (no FastAPI, no SQLAlchemy, no HTTP — BA-3).
Represents the canonical shared understanding of a user's face across
Initial Scan, Hairstyle Scan, Beard Scan, and Grooming Scan.

Every subject carries explicit state (`confirmed`, `estimated`, `inferred`,
`unknown`, `insufficient_evidence`, `outdated`), provenance, evidence quality,
and honest limitations. Experimental image-space proxies are explicitly marked
so they are never presented as validated anatomical or clinical measurements.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from math import isfinite
from typing import Any, Optional

from app.domain.style_scalars import _STYLE_SCALARS

FACIAL_SUBJECT_KEYS: tuple[str, ...] = (
    "face_shape",
    "face_proportions",
    "face_width_length",
    "forehead",
    "jawline_chin",
    "cheekbones",
    "facial_landmarks",
    "facial_symmetry",
)

ATTRIBUTE_STATUSES: frozenset[str] = frozenset(
    {
        "confirmed",
        "estimated",
        "inferred",
        "unknown",
        "insufficient_evidence",
        "outdated",
    }
)

_FACE_SHAPE = _STYLE_SCALARS["face_shape"]
CANONICAL_FACE_SHAPES = _FACE_SHAPE.choices or frozenset()

EVIDENCE_QUALITIES: frozenset[str] = frozenset(
    {"high", "moderate", "limited", "poor", "unknown"}
)


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _clean_status(raw: Any, default: str = "unknown") -> str:
    if isinstance(raw, str):
        norm = raw.strip().lower()
        if norm in ATTRIBUTE_STATUSES:
            return norm
    return default


def normalize_facial_shape(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    label = value.strip().lower()
    label = _FACE_SHAPE.aliases.get(label, label)
    return label if label in CANONICAL_FACE_SHAPES else None


def _confidence(value: Any) -> float | None:
    if isinstance(value, (int, float)) and not isinstance(value, bool) and 0 <= value <= 1:
        return float(value)
    return None


_PUBLIC_VALUE_FIELDS = {
    "face_proportions": ("classification", "upper_to_face_width_ratio", "jaw_to_cheek_ratio"),
    "face_width_length": ("interpretation", "width_to_height_ratio", "capture_suitability"),
    "jawline_chin": ("interpretation", "jaw_to_face_width_ratio", "lower_face_ratio"),
    "cheekbones": ("interpretation", "cheek_to_face_width_ratio"),
    "facial_landmarks": ("image_quality",),
    "facial_symmetry": ("interpretation", "approximate", "midline_deviation_proxy", "pose_normalized"),
}


def _public_fields(value: Any, keys: tuple[str, ...]) -> dict[str, Any]:
    if not isinstance(value, dict):
        return {}
    return {
        key: item
        for key in keys if key in value
        for item in (value[key],)
        if item is None or isinstance(item, (str, bool, int))
        or (isinstance(item, float) and isfinite(item))
    }


def _public_subject_value(key: str, value: Any) -> Any:
    if key == "face_shape":
        return normalize_facial_shape(value)
    if not isinstance(value, dict):
        # Historical subject records can contain a label instead of an object.
        return value if isinstance(value, str) else None
    projected = _public_fields(value, _PUBLIC_VALUE_FIELDS.get(key, ()))
    if key == "face_proportions":
        thirds = _public_fields(value.get("thirds"), ("upper", "middle", "lower"))
        if thirds:
            projected["thirds"] = thirds
    elif key == "facial_landmarks":
        pose = _public_fields(value.get("head_pose"), ("direction", "suitability", "recommended_action"))
        if pose:
            projected["head_pose"] = pose
    return projected or None


@dataclass(frozen=True)
class FacialAttributeEvidence:
    """Typed provenance, evidence quality, and state for one facial subject."""

    value: Any = None
    status: str = "unknown"
    source: str = "unknown"
    source_run_id: Optional[str] = None
    capture_timestamp: Optional[str] = None
    analysis_timestamp: Optional[str] = None
    confidence: Optional[float] = None
    evidence_quality: str = "unknown"
    model_version: Optional[str] = None
    algorithm_version: Optional[str] = None
    confirmed_by_user: bool = False
    summary: Optional[str] = None
    evidence: tuple[str, ...] = ()
    limitations: tuple[str, ...] = ()
    raw_measurements: Optional[dict[str, Any]] = None
    experimental: bool = False

    def to_dict(self) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "value": self.value,
            "status": self.status,
            "source": self.source,
            "source_run_id": self.source_run_id,
            "capture_timestamp": self.capture_timestamp,
            "analysis_timestamp": self.analysis_timestamp,
            "confidence": self.confidence,
            "evidence_quality": self.evidence_quality,
            "model_version": self.model_version,
            "confirmed_by_user": self.confirmed_by_user,
            "limitations": list(self.limitations),
            "experimental": self.experimental,
        }
        if self.algorithm_version is not None:
            payload["algorithm_version"] = self.algorithm_version
        if self.summary is not None:
            payload["summary"] = self.summary
        if self.evidence:
            payload["evidence"] = list(self.evidence)
        if self.raw_measurements is not None:
            payload["raw_measurements"] = dict(self.raw_measurements)
        return payload

    @classmethod
    def from_dict(cls, data: Any) -> "FacialAttributeEvidence":
        if not isinstance(data, dict):
            return cls()
        raw_lims = data.get("limitations")
        lims: tuple[str, ...] = ()
        if isinstance(raw_lims, (list, tuple)):
            lims = tuple(str(item) for item in raw_lims if item is not None)
        raw_ev = data.get("evidence")
        ev_tuple: tuple[str, ...] = ()
        if isinstance(raw_ev, (list, tuple)):
            ev_tuple = tuple(str(item) for item in raw_ev if item is not None)
        raw_meas = data.get("raw_measurements")
        meas_dict = dict(raw_meas) if isinstance(raw_meas, dict) else None
        eq = str(data.get("evidence_quality") or "unknown").strip().lower()
        if eq not in EVIDENCE_QUALITIES:
            eq = "unknown"
        return cls(
            value=data.get("value"),
            status=_clean_status(data.get("status")),
            source=str(data.get("source") or "unknown"),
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
            confidence=_confidence(data.get("confidence")),
            evidence_quality=eq,
            model_version=(
                str(data["model_version"])
                if data.get("model_version") is not None
                else None
            ),
            algorithm_version=(
                str(data["algorithm_version"])
                if data.get("algorithm_version") is not None
                else None
            ),
            confirmed_by_user=data.get("confirmed_by_user") is True,
            summary=(
                str(data["summary"])
                if data.get("summary") is not None
                else None
            ),
            evidence=ev_tuple,
            limitations=lims,
            raw_measurements=meas_dict,
            experimental=bool(data.get("experimental", False)),
        )

    def is_usable(self) -> bool:
        """True when this subject holds usable non-outdated evidence."""
        return (
            self.status in {"confirmed", "estimated", "inferred"}
            and self.value is not None
            and self.value != ""
        )


@dataclass(frozen=True)
class SharedFacialProfile:
    """Canonical 8-subject shared facial intelligence profile."""

    face_shape: FacialAttributeEvidence = field(default_factory=FacialAttributeEvidence)
    face_proportions: FacialAttributeEvidence = field(
        default_factory=FacialAttributeEvidence
    )
    face_width_length: FacialAttributeEvidence = field(
        default_factory=FacialAttributeEvidence
    )
    forehead: FacialAttributeEvidence = field(default_factory=FacialAttributeEvidence)
    jawline_chin: FacialAttributeEvidence = field(
        default_factory=FacialAttributeEvidence
    )
    cheekbones: FacialAttributeEvidence = field(default_factory=FacialAttributeEvidence)
    facial_landmarks: FacialAttributeEvidence = field(
        default_factory=FacialAttributeEvidence
    )
    facial_symmetry: FacialAttributeEvidence = field(
        default_factory=FacialAttributeEvidence
    )
    schema_version: str = "facial-profile-v1"
    updated_at: Optional[str] = None
    journey_completions: dict[str, str] = field(default_factory=dict)
    raw_measurements_snapshot: Optional[dict[str, Any]] = None

    def subject(self, key: str) -> FacialAttributeEvidence:
        if key not in FACIAL_SUBJECT_KEYS:
            raise KeyError(f"Unknown facial subject: {key}")
        return getattr(self, key)

    def subjects_dict(self) -> dict[str, FacialAttributeEvidence]:
        return {key: getattr(self, key) for key in FACIAL_SUBJECT_KEYS}

    def canonical_face_shape(self) -> Optional[str]:
        return normalize_facial_shape(self.face_shape.value) if self.face_shape.is_usable() else None

    def to_dict(self) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "schema_version": self.schema_version,
            "updated_at": self.updated_at or _now_iso(),
            "journey_completions": dict(self.journey_completions),
            "subjects": {
                key: getattr(self, key).to_dict() for key in FACIAL_SUBJECT_KEYS
            },
        }
        if self.raw_measurements_snapshot is not None:
            payload["raw_measurements_snapshot"] = dict(self.raw_measurements_snapshot)
        return payload

    def to_wire_dict(self) -> dict[str, Any]:
        """Project interpreted subjects without internal capture diagnostics."""
        subjects = {}
        for key, evidence in self.subjects_dict().items():
            subject = evidence.to_dict()
            for field_name in ("raw_measurements", "evidence", "summary"):
                subject.pop(field_name, None)
            subject["value"] = _public_subject_value(key, evidence.value)
            if (
                key == "face_proportions"
                and evidence.algorithm_version == "facial-interpretation-v1.0.0"
                and isinstance(subject["value"], dict)
            ):
                # The original interpreter divided this field by face height.
                subject["value"].pop("upper_to_face_width_ratio", None)
            subject["confidence"] = _confidence(evidence.confidence)
            subjects[key] = subject
        return {
            "schemaVersion": self.schema_version,
            "updatedAt": self.updated_at,
            "journeyCompletions": dict(self.journey_completions),
            "subjects": subjects,
        }

    @classmethod
    def from_dict(cls, data: Any) -> "SharedFacialProfile":
        if not isinstance(data, dict):
            return cls()
        raw_subjects = data.get("subjects")
        if not isinstance(raw_subjects, dict):
            raw_subjects = data
        kwargs: dict[str, Any] = {}
        for key in FACIAL_SUBJECT_KEYS:
            kwargs[key] = FacialAttributeEvidence.from_dict(raw_subjects.get(key))
        raw_completions = data.get("journey_completions") or data.get(
            "journeyCompletions"
        )
        completions: dict[str, str] = {}
        if isinstance(raw_completions, dict):
            completions = {
                str(k): str(v) for k, v in raw_completions.items() if v is not None
            }
        raw_snap = data.get("raw_measurements_snapshot") or data.get(
            "rawMeasurementsSnapshot"
        )
        snapshot = dict(raw_snap) if isinstance(raw_snap, dict) else None
        return cls(
            **kwargs,
            schema_version=str(
                data.get("schema_version")
                or data.get("schemaVersion")
                or "facial-profile-v1"
            ),
            updated_at=(
                str(data.get("updated_at") or data.get("updatedAt"))
                if (data.get("updated_at") or data.get("updatedAt")) is not None
                else None
            ),
            journey_completions=completions,
            raw_measurements_snapshot=snapshot,
        )


def project_facial_result(snapshot: dict[str, Any] | None) -> dict[str, Any] | None:
    """Redact facial diagnostics on reads of previously stored result snapshots."""
    facial = snapshot.get("facialProfile") if isinstance(snapshot, dict) else None
    if isinstance(facial, dict):
        return {**snapshot, "facialProfile": SharedFacialProfile.from_dict(facial).to_wire_dict()}
    return snapshot
