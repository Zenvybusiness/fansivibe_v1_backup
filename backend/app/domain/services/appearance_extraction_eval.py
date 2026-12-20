"""EXT-07 Appearance Extraction Evaluation Harness (Module 3 — WP-M3-1).

Pure Python (BA-3: no FastAPI, no SQLAlchemy, no HTTP, no DB/file I/O,
no environment reads, and no imports from ``app.application`` or
``app.infrastructure``).

Provides deterministic, reproducible evaluation of appearance extraction
pipelines across Face, Hair, Beard, Skin, and Body domains:
- Versioned fixture manifests with consent/rights/split governance and
  anti-leakage validation (no subject overlap across calibration & held-out).
- Explicit model & runtime configuration tracking.
- Fine-grained outcome classification distinguishing correct predictions,
  incorrect predictions, missing predictions, correct abstentions,
  unsupported attributes, model unavailability, invalid images, missing
  references, validation rejections, and runtime failures.
- Per-domain categorical, continuous, reliability, confidence-calibration,
  and runtime metrics with explicit denominators (never collapsed into a
  single cross-domain score).
- Privacy-safe report serialization (never emits local file paths or
  credentials).
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
import math
from statistics import median
from typing import Any, Literal, Mapping, Sequence

HARNESS_VERSION = "ext07-eval-harness-v1.2.0"

AppearanceDomain = Literal["face", "hair", "beard", "skin", "body", "quality"]
FixtureCategory = Literal[
    "synthetic_contract",
    "synthetic_robustness",
    "representative_human",
    "calibrated_reference",
]
EvaluationSplit = Literal["contract_only", "calibration", "held_out"]
ConsentStatus = Literal[
    "synthetic_generated",
    "consented_authorized",
    "calibrated_public_licensed",
    "pending_authorization",
]
GroundTruthStatus = Literal[
    "known",
    "ambiguous",
    "unknown",
    "disputed",
    "derived_geometric",
    "direct_measurement",
]
OutcomeKind = Literal[
    "correct_prediction",
    "incorrect_prediction",
    "missing_prediction",
    "correct_abstention",
    "incorrect_confident_prediction",
    "unsupported_attribute",
    "model_unavailable",
    "invalid_image",
    "missing_reference",
    "validation_rejection",
    "suitability_rejection",
    "subject_ambiguity",
    "runtime_failure",
]

VALID_DOMAINS: frozenset[str] = frozenset(
    {"face", "hair", "beard", "skin", "body", "quality"}
)
VALID_FIXTURE_CATEGORIES: frozenset[str] = frozenset(
    {
        "synthetic_contract",
        "synthetic_robustness",
        "representative_human",
        "calibrated_reference",
    }
)
VALID_SPLITS: frozenset[str] = frozenset({"contract_only", "calibration", "held_out"})


class ManifestValidationError(ValueError):
    """Raised when an appearance evaluation fixture manifest violates governance rules."""


@dataclass(frozen=True)
class ModelRuntimeConfig:
    """Explicit inference runtime & model configuration for reproducible runs."""

    adapter_id: str
    model_name: str
    model_digest: str | None = None
    quantization: str | None = None
    prompt_version: str | None = None
    mediapipe_model_version: str | None = None
    algorithm_version: str | None = None
    preprocessing_version: str | None = None
    skin_reference_configured: bool = False
    skin_reference_calibrated: bool = False
    confidence_calibrated: bool = False
    is_live_model: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "adapter_id": self.adapter_id,
            "model_name": self.model_name,
            "model_digest": self.model_digest,
            "quantization": self.quantization,
            "prompt_version": self.prompt_version,
            "mediapipe_model_version": self.mediapipe_model_version,
            "algorithm_version": self.algorithm_version,
            "preprocessing_version": self.preprocessing_version,
            "skin_reference_configured": self.skin_reference_configured,
            "skin_reference_calibrated": self.skin_reference_calibrated,
            "confidence_calibrated": self.confidence_calibrated,
            "is_live_model": self.is_live_model,
        }


@dataclass(frozen=True)
class ExpectedAttribute:
    """Expected reference or abstention rule for a single attribute on a fixture."""

    attribute: str
    domain: AppearanceDomain
    assessable: bool
    expected_value: str | bool | None = None
    expected_numeric: float | None = None
    unit: str | None = None
    tolerance: float | None = None
    ground_truth_status: GroundTruthStatus = "known"
    provenance: str = "synthetic_construction"
    abstention_reason: str | None = None
    reviewer_agreement: float | None = None

    def __post_init__(self) -> None:
        if self.domain not in VALID_DOMAINS:
            raise ManifestValidationError(f"Unsupported domain: {self.domain}")
        if self.expected_numeric is not None and (
            not math.isfinite(self.expected_numeric)
            or (self.tolerance is not None and self.tolerance < 0)
        ):
            raise ManifestValidationError(
                f"Invalid numeric expectation/tolerance for {self.attribute}"
            )
        if self.reviewer_agreement is not None and not (
            0.0 <= self.reviewer_agreement <= 1.0
        ):
            raise ManifestValidationError(
                f"reviewer_agreement must be in [0, 1] for {self.attribute}"
            )


@dataclass(frozen=True)
class AppearanceFixtureEntry:
    """Versioned governance metadata for one evaluation fixture (no local paths)."""

    fixture_id: str
    asset_sha256: str
    fixture_category: FixtureCategory
    evaluation_split: EvaluationSplit
    consent_status: ConsentStatus
    source_rights: str
    capture_type: str
    supported_domains: tuple[AppearanceDomain, ...]
    expected_attributes: tuple[ExpectedAttribute, ...]
    subject_pseudonym: str | None = None
    image_conditions: Mapping[str, str] = field(default_factory=dict)
    transformation_provenance: Mapping[str, Any] = field(default_factory=dict)
    known_ambiguities: tuple[str, ...] = ()
    retention_policy: str = "ephemeral_no_raw_retention"

    def __post_init__(self) -> None:
        if not self.fixture_id.strip():
            raise ManifestValidationError("fixture_id must be non-empty")
        if not self.asset_sha256.strip():
            raise ManifestValidationError(
                f"fixture {self.fixture_id}: asset_sha256 must be non-empty"
            )
        if self.fixture_category not in VALID_FIXTURE_CATEGORIES:
            raise ManifestValidationError(
                f"fixture {self.fixture_id}: invalid category {self.fixture_category}"
            )
        if self.evaluation_split not in VALID_SPLITS:
            raise ManifestValidationError(
                f"fixture {self.fixture_id}: invalid split {self.evaluation_split}"
            )
        if (
            self.fixture_category == "representative_human"
            and self.consent_status != "consented_authorized"
        ):
            raise ManifestValidationError(
                f"fixture {self.fixture_id}: representative_human requires consented_authorized"
            )
        if not self.supported_domains:
            raise ManifestValidationError(
                f"fixture {self.fixture_id}: supported_domains must be non-empty"
            )


@dataclass(frozen=True)
class AppearanceFixtureManifest:
    """Versioned collection of governed evaluation fixtures."""

    manifest_version: str
    created_at: str
    fixtures: tuple[AppearanceFixtureEntry, ...]

    def __post_init__(self) -> None:
        if not self.manifest_version.strip():
            raise ManifestValidationError("manifest_version must be non-empty")
        seen_ids: set[str] = set()
        calibration_subjects: set[str] = set()
        held_out_subjects: set[str] = set()
        for entry in self.fixtures:
            if entry.fixture_id in seen_ids:
                raise ManifestValidationError(
                    f"Duplicate fixture_id in manifest: {entry.fixture_id}"
                )
            seen_ids.add(entry.fixture_id)
            if entry.subject_pseudonym:
                if entry.evaluation_split == "calibration":
                    calibration_subjects.add(entry.subject_pseudonym)
                elif entry.evaluation_split == "held_out":
                    held_out_subjects.add(entry.subject_pseudonym)
        overlap = calibration_subjects & held_out_subjects
        if overlap:
            raise ManifestValidationError(
                "Subject leakage detected between calibration and held_out splits: "
                + ", ".join(sorted(overlap))
            )

    def by_id(self) -> dict[str, AppearanceFixtureEntry]:
        return {entry.fixture_id: entry for entry in self.fixtures}


@dataclass(frozen=True)
class ObservedAttribute:
    """Observed output for a single attribute on one evaluation run."""

    attribute: str
    domain: AppearanceDomain
    emitted: bool
    predicted_value: str | bool | None = None
    predicted_numeric: float | None = None
    unit: str | None = None
    confidence: float | None = None
    source: str | None = None
    model_version: str | None = None
    algorithm_version: str | None = None
    abstention_reason: str | None = None
    failure_kind: Literal[
        "unsupported_attribute",
        "model_unavailable",
        "invalid_image",
        "missing_reference",
        "validation_rejection",
        "suitability_rejection",
        "subject_ambiguity",
        "runtime_failure",
    ] | None = None
    evidence_complete: bool = True


@dataclass(frozen=True)
class AppearanceRunResult:
    """Single evaluation submission result for one fixture."""

    fixture_id: str
    run_index: int
    observations: tuple[ObservedAttribute, ...]
    latency_ms: float | None = None
    runtime_status: Literal[
        "completed",
        "model_unavailable",
        "invalid_image",
        "validation_rejection",
        "runtime_failure",
        "timeout",
    ] = "completed"
    raw_coordinates_redacted: bool = True
    suitability_diagnostics: Mapping[str, Any] | None = None
    image_quality_diagnostics: Mapping[str, Any] | None = None
    disposition_counts: Mapping[str, int] | None = None


@dataclass(frozen=True)
class AcceptanceThresholdProposal:
    """Proposed (unapproved) domain acceptance thresholds for owner review."""

    domain: AppearanceDomain
    min_assessable_coverage: float
    min_supported_accuracy: float | None
    min_appropriate_abstention_rate: float
    max_incorrect_confident_rate: float
    min_repeatability_rate: float
    is_approved: bool = False


PROPOSED_THRESHOLDS: dict[AppearanceDomain, AcceptanceThresholdProposal] = {
    "face": AcceptanceThresholdProposal(
        domain="face",
        min_assessable_coverage=0.80,
        min_supported_accuracy=0.90,
        min_appropriate_abstention_rate=0.90,
        max_incorrect_confident_rate=0.05,
        min_repeatability_rate=0.90,
        is_approved=False,
    ),
    "hair": AcceptanceThresholdProposal(
        domain="hair",
        min_assessable_coverage=0.80,
        min_supported_accuracy=0.85,
        min_appropriate_abstention_rate=0.90,
        max_incorrect_confident_rate=0.08,
        min_repeatability_rate=0.90,
        is_approved=False,
    ),
    "beard": AcceptanceThresholdProposal(
        domain="beard",
        min_assessable_coverage=0.80,
        min_supported_accuracy=0.85,
        min_appropriate_abstention_rate=0.90,
        max_incorrect_confident_rate=0.05,
        min_repeatability_rate=0.90,
        is_approved=False,
    ),
    "skin": AcceptanceThresholdProposal(
        domain="skin",
        min_assessable_coverage=0.80,
        min_supported_accuracy=None,  # No threshold until calibrated reference approved
        min_appropriate_abstention_rate=0.95,
        max_incorrect_confident_rate=0.03,
        min_repeatability_rate=0.90,
        is_approved=False,
    ),
    "body": AcceptanceThresholdProposal(
        domain="body",
        min_assessable_coverage=0.80,
        min_supported_accuracy=0.85,
        min_appropriate_abstention_rate=0.90,
        max_incorrect_confident_rate=0.08,
        min_repeatability_rate=0.90,
        is_approved=False,
    ),
}


def classify_observation(
    expected: ExpectedAttribute,
    observed: ObservedAttribute | None,
    *,
    confident_floor: float = 0.70,
) -> OutcomeKind:
    """Classify one expected-vs-observed pair without conflating omissions & errors."""
    if observed is not None and observed.failure_kind is not None:
        return observed.failure_kind

    emitted = observed is not None and observed.emitted
    if not expected.assessable:
        if not emitted:
            return "correct_abstention"
        if observed is not None and (
            observed.confidence is None or observed.confidence >= confident_floor
        ):
            return "incorrect_confident_prediction"
        return "incorrect_prediction"

    if expected.ground_truth_status in {"unknown", "ambiguous", "disputed"}:
        if not emitted:
            return "missing_prediction"
        return "missing_reference"

    if not emitted:
        return "missing_prediction"

    if expected.expected_numeric is not None:
        if observed.predicted_numeric is None or (
            expected.unit is not None
            and observed.unit is not None
            and observed.unit != expected.unit
        ):
            return "incorrect_prediction"
        tol = expected.tolerance if expected.tolerance is not None else 0.0
        if abs(observed.predicted_numeric - expected.expected_numeric) <= tol:
            return "correct_prediction"
        if observed.confidence is not None and observed.confidence >= confident_floor:
            return "incorrect_confident_prediction"
        return "incorrect_prediction"

    if observed.predicted_value == expected.expected_value:
        return "correct_prediction"
    if observed.confidence is not None and observed.confidence >= confident_floor:
        return "incorrect_confident_prediction"
    return "incorrect_prediction"


def _safe_rate(num: int, den: int) -> float | None:
    return round(num / den, 4) if den > 0 else None


def _compute_ece(
    pairs: Sequence[tuple[float, bool]], *, num_bins: int = 5
) -> float | None:
    if not pairs:
        return None
    total = len(pairs)
    ece = 0.0
    for b in range(num_bins):
        lo = b / num_bins
        hi = (b + 1) / num_bins
        in_bin = [
            (conf, correct)
            for conf, correct in pairs
            if (lo <= conf < hi) or (b == num_bins - 1 and conf == 1.0)
        ]
        if not in_bin:
            continue
        avg_conf = sum(c for c, _ in in_bin) / len(in_bin)
        acc = sum(1 for _, ok in in_bin if ok) / len(in_bin)
        ece += (len(in_bin) / total) * abs(acc - avg_conf)
    return round(ece, 4)


def evaluate_appearance_runs(
    manifest: AppearanceFixtureManifest,
    runs: Sequence[AppearanceRunResult],
    runtime_config: ModelRuntimeConfig,
    *,
    confident_floor: float = 0.70,
) -> dict[str, Any]:
    """Evaluate appearance extraction runs against a governed manifest."""
    fixtures_by_id = manifest.by_id()
    domain_outcomes: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    domain_confusion: dict[str, dict[str, dict[str, int]]] = defaultdict(
        lambda: defaultdict(lambda: defaultdict(int))
    )
    domain_abs_errors: dict[str, list[float]] = defaultdict(list)
    domain_ratio_errors: dict[str, list[float]] = defaultdict(list)
    domain_rel_errors: dict[str, list[float]] = defaultdict(list)
    domain_has_tolerance: dict[str, bool] = defaultdict(bool)
    domain_conf_pairs: dict[str, list[tuple[float, bool]]] = defaultdict(list)
    domain_evidence_ok: dict[str, list[bool]] = defaultdict(list)
    # Repeatability: (domain, fixture_id, attribute) -> list of emitted values (or None)
    repeat_series: dict[tuple[str, str, str], list[Any]] = defaultdict(list)

    latencies: list[float] = []
    runtime_counts: dict[str, int] = defaultdict(int)
    redaction_failures = 0
    suitability_status_counts: dict[str, dict[str, int]] = defaultdict(
        lambda: defaultdict(int)
    )
    suitability_reason_counts: dict[str, dict[str, int]] = defaultdict(
        lambda: defaultdict(int)
    )
    subject_association_counts: dict[str, int] = defaultdict(int)
    disposition_summary: dict[str, int] = defaultdict(int)
    diagnostics_present_count = 0
    per_attr_emission: dict[str, dict[str, dict[str, int]]] = defaultdict(
        lambda: defaultdict(lambda: {"emitted": 0, "total": 0})
    )

    for run in runs:
        if run.fixture_id not in fixtures_by_id:
            raise ManifestValidationError(
                f"Run references unknown fixture_id: {run.fixture_id}"
            )
        fixture = fixtures_by_id[run.fixture_id]
        runtime_counts[run.runtime_status] += 1
        if run.latency_ms is not None and math.isfinite(run.latency_ms):
            latencies.append(run.latency_ms)
        if not run.raw_coordinates_redacted:
            redaction_failures += 1
        if isinstance(run.image_quality_diagnostics, Mapping):
            diagnostics_present_count += 1
        if isinstance(run.disposition_counts, Mapping):
            for disp, cnt in run.disposition_counts.items():
                if isinstance(disp, str) and isinstance(cnt, int):
                    disposition_summary[disp] += cnt
        if isinstance(run.suitability_diagnostics, Mapping):
            for dom, diag in run.suitability_diagnostics.items():
                if isinstance(diag, Mapping):
                    if dom == "subject_association":
                        st = diag.get("status")
                        if isinstance(st, str) and st:
                            subject_association_counts[st] += 1
                        continue
                    st = diag.get("status")
                    if isinstance(st, str) and st:
                        suitability_status_counts[str(dom)][st] += 1
                    reasons = diag.get("reasons")
                    if isinstance(reasons, (list, tuple)):
                        for r in reasons:
                            if isinstance(r, str) and r:
                                suitability_reason_counts[str(dom)][r] += 1

        obs_map = {obs.attribute: obs for obs in run.observations}
        for exp in fixture.expected_attributes:
            obs = obs_map.get(exp.attribute)
            per_attr_emission[exp.domain][exp.attribute]["total"] += 1
            if obs is not None and obs.emitted:
                per_attr_emission[exp.domain][exp.attribute]["emitted"] += 1
            outcome = classify_observation(
                exp, obs, confident_floor=confident_floor
            )
            domain_outcomes[exp.domain][outcome] += 1

            emitted_val = (
                obs.predicted_value
                if (obs is not None and obs.emitted)
                else ("__NUMERIC__" if obs is not None and obs.emitted and obs.predicted_numeric is not None else "__OMITTED__")
            )
            repeat_series[(exp.domain, fixture.fixture_id, exp.attribute)].append(
                emitted_val
            )

            if obs is not None and obs.emitted:
                domain_evidence_ok[exp.domain].append(obs.evidence_complete)

            if (
                exp.assessable
                and exp.ground_truth_status == "known"
                and exp.expected_value is not None
                and obs is not None
                and obs.emitted
                and obs.predicted_value is not None
            ):
                exp_label = str(exp.expected_value)
                pred_label = str(obs.predicted_value)
                domain_confusion[exp.domain][exp_label][pred_label] += 1
                if obs.confidence is not None:
                    domain_conf_pairs[exp.domain].append(
                        (obs.confidence, outcome == "correct_prediction")
                    )

            if (
                exp.assessable
                and exp.expected_numeric is not None
                and obs is not None
                and obs.emitted
                and obs.predicted_numeric is not None
            ):
                err = abs(obs.predicted_numeric - exp.expected_numeric)
                if exp.tolerance is not None:
                    domain_has_tolerance[exp.domain] = True
                if exp.ground_truth_status == "direct_measurement":
                    domain_abs_errors[exp.domain].append(err)
                else:
                    domain_ratio_errors[exp.domain].append(err)
                if abs(exp.expected_numeric) > 1e-9:
                    domain_rel_errors[exp.domain].append(err / abs(exp.expected_numeric))

    per_domain_report: dict[str, Any] = {}
    for domain in sorted(domain_outcomes.keys()):
        counts = dict(domain_outcomes[domain])
        correct = counts.get("correct_prediction", 0)
        incorrect = counts.get("incorrect_prediction", 0)
        incorrect_plain = counts.get("incorrect_prediction", 0)
        incorrect_conf = counts.get("incorrect_confident_prediction", 0)
        incorrect_total = incorrect_plain + incorrect_conf
        cal_available = runtime_config.confidence_calibrated
        raw_ece = _compute_ece(domain_conf_pairs.get(domain, []))
        missing = counts.get("missing_prediction", 0)
        correct_abs = counts.get("correct_abstention", 0)
        missing_ref = counts.get("missing_reference", 0)

        labeled_assessable = correct + incorrect + incorrect_conf + missing
        emitted_labeled = correct + incorrect + incorrect_conf
        unassessable = correct_abs + sum(
            v
            for k, v in counts.items()
            if k in {"incorrect_prediction", "incorrect_confident_prediction"}
        )
        # Recompute unassessable denominator directly from manifest/runs
        total_unassessable = 0
        for run in runs:
            fix = fixtures_by_id[run.fixture_id]
            for exp in fix.expected_attributes:
                if exp.domain == domain and not exp.assessable:
                    total_unassessable += 1

        # Macro F1 over confusion matrix
        conf = domain_confusion.get(domain, {})
        classes = sorted(
            set(conf.keys())
            | {pred for row in conf.values() for pred in row.keys()}
        )
        per_class: dict[str, dict[str, Any]] = {}
        f1_scores: list[float] = []
        for cls in classes:
            tp = conf.get(cls, {}).get(cls, 0)
            fp = sum(
                conf.get(other, {}).get(cls, 0)
                for other in classes
                if other != cls
            )
            fn = sum(
                conf.get(cls, {}).get(other, 0)
                for other in classes
                if other != cls
            )
            prec = _safe_rate(tp, tp + fp)
            rec = _safe_rate(tp, tp + fn)
            f1 = (
                round(2 * prec * rec / (prec + rec), 4)
                if (prec is not None and rec is not None and (prec + rec) > 0)
                else (0.0 if (tp + fp + fn) > 0 else None)
            )
            if f1 is not None:
                f1_scores.append(f1)
            per_class[cls] = {"precision": prec, "recall": rec, "f1": f1}

        domain_repeats = [
            vals
            for (d, _, _), vals in repeat_series.items()
            if d == domain and len(vals) >= 2
        ]
        stable_series = sum(1 for vals in domain_repeats if len(set(vals)) == 1)

        abs_errs = domain_abs_errors.get(domain, [])
        ratio_errs = domain_ratio_errors.get(domain, [])
        rel_errs = domain_rel_errors.get(domain, [])
        ev_checks = domain_evidence_ok.get(domain, [])
        per_domain_report[domain] = {
            "outcomes": counts,
            "denominators": {
                "labeled_assessable_opportunities": labeled_assessable,
                "emitted_labeled_predictions": emitted_labeled,
                "unassessable_opportunities": total_unassessable,
                "unknown_or_ambiguous_reference_emissions": missing_ref,
                "repeatability_series_count": len(domain_repeats),
            },
            "metrics": {
                "supported_label_accuracy_over_emitted": _safe_rate(
                    correct, emitted_labeled
                ),
                "accuracy_over_all_assessable": _safe_rate(
                    correct, labeled_assessable
                ),
                "assessable_coverage": _safe_rate(emitted_labeled, labeled_assessable),
                "failure_to_observe_rate": _safe_rate(missing, labeled_assessable),
                "correct_abstention_rate": _safe_rate(correct_abs, total_unassessable),
                "incorrect_prediction_rate": _safe_rate(
                    incorrect_total, labeled_assessable + total_unassessable
                ),
                "incorrect_high_model_reported_confidence_rate": _safe_rate(
                    incorrect_conf, labeled_assessable + total_unassessable
                ),
                "incorrect_confident_prediction_rate": _safe_rate(
                    incorrect_conf, labeled_assessable + total_unassessable
                ),
                "incorrect_calibrated_confident_prediction_rate": (
                    _safe_rate(incorrect_conf, labeled_assessable + total_unassessable)
                    if cal_available
                    else None
                ),
                "macro_f1": round(sum(f1_scores) / len(f1_scores), 4)
                if f1_scores
                else None,
                "repeatability_rate": _safe_rate(stable_series, len(domain_repeats)),
                "evidence_completeness_rate": _safe_rate(
                    sum(1 for ok in ev_checks if ok), len(ev_checks)
                ),
                "unsupported_attribute_count": counts.get("unsupported_attribute", 0),
                "expected_calibration_error": raw_ece,
                "calibrated_expected_calibration_error": raw_ece if cal_available else None,
                "confidence_calibration_available": cal_available,
                "confidence_calibrated": cal_available,
                "confidence_calibration_status": (
                    "calibrated"
                    if cal_available
                    else "uncalibrated_model_reported"
                ),
                "mae": round(sum(abs_errs) / len(abs_errs), 4) if abs_errs else None,
                "normalized_ratio_mae": (
                    round(sum(ratio_errs) / len(ratio_errs), 4) if ratio_errs else None
                ),
                "mean_relative_error": (
                    round(sum(rel_errs) / len(rel_errs), 4) if rel_errs else None
                ),
            },
            "confusion_matrix": {
                exp_lbl: dict(preds) for exp_lbl, preds in sorted(conf.items())
            },
            "geometry_diagnostics": {
                "anatomical_mae_available": bool(abs_errs),
                "normalized_ratio_sample_count": len(ratio_errs),
                "reference_uncertainty_present": domain_has_tolerance.get(domain, False),
            },
            "per_attribute_emission": {
                attr: dict(stats)
                for attr, stats in sorted(per_attr_emission.get(domain, {}).items())
            },
            "per_class": per_class,
        }

    total_runs = len(runs)
    category_counts: dict[str, int] = defaultdict(int)
    transform_counts: dict[str, int] = defaultdict(int)
    for fixture in manifest.fixtures:
        category_counts[fixture.fixture_category] += 1
        t_name = fixture.transformation_provenance.get("transform")
        if isinstance(t_name, str) and t_name.strip():
            transform_counts[t_name.strip()] += 1

    synthetic_count = (
        category_counts.get("synthetic_contract", 0)
        + category_counts.get("synthetic_robustness", 0)
    )
    human_count = category_counts.get("representative_human", 0)

    return {
        "harness_version": HARNESS_VERSION,
        "manifest_version": manifest.manifest_version,
        "runtime_config": runtime_config.to_dict(),
        "fixture_count": len(manifest.fixtures),
        "run_count": total_runs,
        "evidence_separation": {
            "category_counts": dict(category_counts),
            "synthetic_fixture_count": synthetic_count,
            "representative_human_fixture_count": human_count,
            "contains_representative_human_evidence": human_count > 0,
            "transformation_counts": dict(transform_counts),
        },
        "proposed_thresholds_approved": {
            domain: proposal.is_approved
            for domain, proposal in PROPOSED_THRESHOLDS.items()
        },
        "runtime_summary": {
            "status_counts": dict(runtime_counts),
            "availability_rate": _safe_rate(
                runtime_counts.get("completed", 0), total_runs
            ),
            "timeout_count": runtime_counts.get("timeout", 0),
            "runtime_failure_count": runtime_counts.get("runtime_failure", 0),
            "raw_coordinate_redaction_failures": redaction_failures,
            "latency_ms": {
                "min": round(min(latencies), 2) if latencies else None,
                "median": round(median(latencies), 2) if latencies else None,
                "max": round(max(latencies), 2) if latencies else None,
            },
        },
        "suitability_diagnostics_summary": {
            "status_counts": {
                dom: dict(counts)
                for dom, counts in sorted(suitability_status_counts.items())
            },
            "reason_counts": {
                dom: dict(counts)
                for dom, counts in sorted(suitability_reason_counts.items())
            },
            "subject_association_counts": dict(subject_association_counts),
            "disposition_counts": dict(disposition_summary),
            "runs_with_image_quality_diagnostics": diagnostics_present_count,
        },
        "domains": per_domain_report,
    }
