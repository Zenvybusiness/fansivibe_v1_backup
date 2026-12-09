"""Skin Appearance Intelligence and Non-Medical Evaluation Boundary (Module 4 — D2.5).

Pure Python (BA-3: no FastAPI, no SQLAlchemy, no HTTP, no DB/file I/O,
no environment reads, no hidden wall-clock calls, and no imports from
`app.application` or `app.infrastructure`).

Design boundaries (D2.5):
- Reuses D1 `DecisionContext`, `ContextBuildResult`, `KnowledgeResolver`,
  `CombinedDecisionInput`, and D2.1 `AppearanceResolvedInputBoundary`,
  `DimensionEvaluation`.
- Projects the 5 existing skin attributes (`skin_tone`, `skin_undertone`,
  `skin_surface_appearance`, `skin_visible_texture`, `skin_tone_evenness`)
  without creating a new persistent SkinProfile or resolution mechanism.
- Preserves strict non-medical appearance boundaries (`APP-08`): never
  diagnoses medical/dermatological conditions, infers skin sensitivity or
  allergies, recommends treatments/medications, or treats visible texture or
  uneven tone as a defect.
- Keeps `skin_tone` (`w00`–`w05`, `c00`–`c05`) strictly separate from
  `skin_undertone` (`warm`, `cool`, `neutral`): never infers undertone from
  `skin_tone` prefixes, vein color, jewelry, or uncalibrated images.
- Keeps explicit color preferences (`preferred_colors`, `disliked_colors`)
  separate from objective skin-to-color compatibility.
- Preserves D2.3 / D2.4 authorization separation (`real`,
  `isolated_test_only`, `synthetic`) and fail-closed mixed-FFO gating.
- Never introduces an aggregate skin suitability score, attractiveness
  ranking, or customer-facing recommendation mutation.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Literal

from app.domain.services.appearance_evaluation import (
    CONFLICTING_INFORMATION,
    GAP_INELIGIBLE_EVIDENCE,
    GAP_MISSING_APPLICABLE_PRINCIPLE,
    GAP_MISSING_CANDIDATE_CONSTRUCTION,
    GAP_MISSING_PERSONAL_INFO,
    GAP_UNRESOLVED_POLICY,
    INELIGIBLE_KNOWLEDGE,
    INFORMATION_AVAILABLE,
    NOT_EVALUATED,
    POLICY_BLOCKED,
    SUPPORTED_COMPATIBLE,
    SUPPORTED_CONSTRAINT,
    SUPPORTED_FEASIBLE,
    SUPPORTED_INCOMPATIBLE,
    UNKNOWN,
    UNSUPPORTED_KNOWLEDGE,
    AppearanceResolvedInputBoundary,
    DimensionEvaluation,
    build_appearance_input_boundary,
)
from app.domain.services.context_builder import ResolutionTrace
from app.domain.services.decision_context import (
    AttributeEvidenceSnapshot,
    DecisionContext,
    _freeze_value,
)
from app.domain.services.knowledge_resolver import (
    CombinedDecisionInput,
    ResolvedKnowledgeItem,
)
from app.domain.skin_body_profile import CHOICES as SKIN_BODY_CHOICES
from app.domain.style_scalars import _STYLE_SCALARS

# ---------------------------------------------------------------------------
# Supported Vocabularies & Non-Medical Guard Constants (Tasks C, D, E, F, G)
# ---------------------------------------------------------------------------

SKIN_ATTRIBUTE_FIELDS: tuple[str, ...] = (
    "skin_tone",
    "skin_undertone",
    "skin_surface_appearance",
    "skin_visible_texture",
    "skin_tone_evenness",
)

SUPPORTED_SKIN_TONES: frozenset[str] = _STYLE_SCALARS["skin_tone"].choices or frozenset()
SUPPORTED_UNDERTONES: frozenset[str] = frozenset(SKIN_BODY_CHOICES["skinUndertone"])
SUPPORTED_SURFACE_APPEARANCES: frozenset[str] = frozenset(
    SKIN_BODY_CHOICES["skinSurfaceAppearance"]
)
SUPPORTED_VISIBLE_TEXTURES: frozenset[str] = frozenset(
    SKIN_BODY_CHOICES["skinVisibleTexture"]
)
SUPPORTED_TONE_EVENNESS: frozenset[str] = frozenset(SKIN_BODY_CHOICES["skinToneEvenness"])

_SUPPORTED_BY_FIELD: Mapping[str, frozenset[str]] = {
    "skin_tone": SUPPORTED_SKIN_TONES,
    "skin_undertone": SUPPORTED_UNDERTONES,
    "skin_surface_appearance": SUPPORTED_SURFACE_APPEARANCES,
    "skin_visible_texture": SUPPORTED_VISIBLE_TEXTURES,
    "skin_tone_evenness": SUPPORTED_TONE_EVENNESS,
}

ALLOWED_NON_MEDICAL_SCOPES: frozenset[str] = frozenset(
    {
        "fashion_color_coordination",
        "skin_color_coordination",
        "personal_color_harmony",
        "visual_appearance_only",
        "non_medical_appearance_observation",
    }
)

PROHIBITED_MEDICAL_TERMS: frozenset[str] = frozenset(
    {
        "acne",
        "eczema",
        "rosacea",
        "dermatitis",
        "psoriasis",
        "skin_disease",
        "infection",
        "pigmentation_disorder",
        "melasma",
        "vitiligo",
        "hormonal",
        "dehydration",
        "allergy",
        "allergic",
        "skin_sensitivity",
        "medication",
        "prescription",
        "chemical_peel",
        "chemical_treatment",
        "skincare_procedure",
        "diagnosis",
        "dermatology",
        "medical_treatment",
    }
)

# ---------------------------------------------------------------------------
# Pure-Domain Input, Query, Fixture, Trace & Result Contracts (Tasks C, I, M, Q)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class SkinFieldState:
    """Resolved state and evidence for one personal skin attribute."""

    field_name: str
    raw_value: Any
    normalized_value: str | None
    status: Literal[
        "available",
        "missing",
        "cleared",
        "conflicting",
        "unsupported_legacy",
    ]
    is_unsupported_legacy: bool
    source: str | None
    confirmed_by_user: bool
    explicit_correction: bool
    explicit_clear: bool
    confidence: str | None
    observation_timestamp: str | None
    is_stale: bool
    has_conflict: bool
    limitations: tuple[str, ...] = ()


@dataclass(frozen=True)
class SkinAppearanceInputBoundary:
    """Immutable pure-domain skin appearance boundary projected from DecisionContext."""

    appearance_boundary: AppearanceResolvedInputBoundary
    fields: Mapping[str, SkinFieldState]
    preferred_colors: tuple[str, ...]
    disliked_colors: tuple[str, ...]
    appearance_goals: str | None
    structured_goals: tuple[Mapping[str, Any], ...]
    desired_changes: tuple[str, ...]
    preserve_characteristics: tuple[str, ...]
    appearance_boundaries: str | None
    attribute_evidence: Mapping[str, AttributeEvidenceSnapshot]
    explicit_corrections: Mapping[str, Any]
    limitations: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        object.__setattr__(self, "fields", _freeze_value(self.fields))
        object.__setattr__(
            self,
            "structured_goals",
            tuple(_freeze_value(g) for g in self.structured_goals),
        )
        object.__setattr__(
            self, "attribute_evidence", _freeze_value(self.attribute_evidence)
        )
        object.__setattr__(
            self, "explicit_corrections", _freeze_value(self.explicit_corrections)
        )


@dataclass(frozen=True)
class ColorCandidateQuery:
    """Candidate color identity & attributes for future KE8/D3 skin-to-color boundary."""

    candidate_id: str
    color_label: str | None = None
    canonical_color_id: str | None = None
    semantic_family: str | None = None
    temperature: str | None = None
    saturation: float | None = None
    brightness: float | None = None
    finish: str | None = None
    palette_id: str | None = None
    applicable_principle: str | None = None
    requested_scope: str = "fashion_color_coordination"
    requested_medical_or_treatment: bool = False


@dataclass(frozen=True)
class SyntheticSkinColorConstraintSpec:
    """Isolated synthetic test fixture for verifying skin-to-color mechanics only.

    Never represents real fashion guidance or authoritative skin/color rules.
    """

    fixture_id: str
    candidate_id: str
    required_undertones: frozenset[str] = field(default_factory=frozenset)
    required_skin_tones: frozenset[str] = field(default_factory=frozenset)
    require_confirmed_undertone: bool = False
    require_confirmed_skin_tone: bool = False
    principle_label: str = "synthetic_neutral_color_mechanic"


@dataclass(frozen=True)
class SkinEvaluationTrace:
    """Structured pure-domain trace for a single skin evaluation candidate/query."""

    decision_task: str
    candidate_id: str
    personal_field_refs: tuple[str, ...]
    resolved_values_used: Mapping[str, Any]
    relevant_evidence: Mapping[str, Mapping[str, Any]]
    selected_sources: Mapping[str, str | None]
    confirmation_states: Mapping[str, bool]
    explicit_correction_states: Mapping[str, bool]
    conflict_and_freshness: Mapping[str, Mapping[str, Any]]
    applicable_knowledge_docs: tuple[str, ...]
    applicable_claims_or_rules: tuple[str, ...]
    knowledge_origin: str
    evaluation_mode: str
    authorization_scope: str
    test_only: bool
    usage_eligible: bool
    customer_eligible: bool
    explanation_eligible: bool
    classification: Literal["real", "isolated_test_only", "synthetic"]
    synthetic_classification: Literal[
        "real_evaluation",
        "isolated_test_only_receipt",
        "isolated_synthetic_fixture",
    ]
    dimensions_evaluated: tuple[str, ...]
    missing_or_unknown_info: Mapping[str, tuple[str, ...]]
    policy_restrictions: tuple[str, ...]
    consumed_personal_fields: tuple[str, ...]
    consumed_knowledge_fields: tuple[str, ...]
    score_influence: bool = False
    ranking_influence: bool = False
    explanation_influence: bool = False

    def __post_init__(self) -> None:
        object.__setattr__(
            self, "resolved_values_used", _freeze_value(self.resolved_values_used)
        )
        object.__setattr__(
            self, "relevant_evidence", _freeze_value(self.relevant_evidence)
        )
        object.__setattr__(
            self, "selected_sources", _freeze_value(self.selected_sources)
        )
        object.__setattr__(
            self, "confirmation_states", _freeze_value(self.confirmation_states)
        )
        object.__setattr__(
            self,
            "explicit_correction_states",
            _freeze_value(self.explicit_correction_states),
        )
        object.__setattr__(
            self, "conflict_and_freshness", _freeze_value(self.conflict_and_freshness)
        )
        object.__setattr__(
            self, "missing_or_unknown_info", _freeze_value(self.missing_or_unknown_info)
        )


@dataclass(frozen=True)
class SkinCandidateEvaluation:
    """Non-scored multi-dimensional skin appearance evaluation for one candidate/query."""

    candidate_id: str
    overall_status: str
    skin_tone_information: DimensionEvaluation
    undertone_information: DimensionEvaluation
    surface_appearance_information: DimensionEvaluation
    visible_texture_information: DimensionEvaluation
    tone_evenness_information: DimensionEvaluation
    non_medical_boundary: DimensionEvaluation
    skin_color_relationship: DimensionEvaluation
    explicit_preference_alignment: DimensionEvaluation
    evidence_and_uncertainty: DimensionEvaluation
    knowledge_origin: str
    evaluation_mode: str
    authorization_scope: str
    test_only: bool
    usage_eligible: bool
    customer_eligible: bool
    explanation_eligible: bool
    policy_blockers: tuple[str, ...]
    limitations: tuple[str, ...]
    trace: SkinEvaluationTrace

    @property
    def dimensions(self) -> tuple[DimensionEvaluation, ...]:
        return (
            self.skin_tone_information,
            self.undertone_information,
            self.surface_appearance_information,
            self.visible_texture_information,
            self.tone_evenness_information,
            self.non_medical_boundary,
            self.skin_color_relationship,
            self.explicit_preference_alignment,
            self.evidence_and_uncertainty,
        )


@dataclass(frozen=True)
class SkinAppearanceResult:
    """Top-level D2.5 pure-domain Skin Appearance Intelligence output."""

    decision_task: str
    skin_input: SkinAppearanceInputBoundary
    candidate_evaluations: tuple[SkinCandidateEvaluation, ...]
    synthetic_fixtures_used: tuple[str, ...]
    limitations: tuple[str, ...]
    policy_blockers: tuple[str, ...]
    is_synthetic_evaluation: bool
    score_influence: bool = False
    ranking_influence: bool = False
    explanation_influence: bool = False


# ---------------------------------------------------------------------------
# Evidence & Boundary Projection Helpers (Tasks C, D, E, F, K, L)
# ---------------------------------------------------------------------------


def _lookup_skin_evidence(
    evidence_map: Mapping[str, AttributeEvidenceSnapshot],
    key: str,
) -> AttributeEvidenceSnapshot | None:
    if key in evidence_map:
        return evidence_map[key]
    prefixed = f"appearance.skin.{key}"
    if prefixed in evidence_map:
        return evidence_map[prefixed]
    return None


def _lookup_skin_trace(resolution_trace: ResolutionTrace | None, key: str) -> Any:
    if resolution_trace is None:
        return None
    for candidate_key in (
        key,
        f"skin.{key}",
        f"appearance.skin.{key}",
        f"appearance.{key}",
    ):
        entry = resolution_trace.fields.get(candidate_key)
        if entry is not None:
            return entry
    return None


def _normalize_skin_value(
    key: str,
    val: Any,
) -> tuple[str | None, bool]:
    """Return (normalized_value, is_unsupported_legacy)."""
    if val is None or not isinstance(val, str):
        return None, False
    cleaned = val.strip().lower()
    if not cleaned:
        return None, False
    choices = _SUPPORTED_BY_FIELD[key]
    if cleaned in choices:
        return cleaned, False
    return None, True


def build_skin_appearance_input(
    combined_input: CombinedDecisionInput,
) -> SkinAppearanceInputBoundary:
    """Project D1 DecisionContext into an immutable SkinAppearanceInputBoundary."""
    ctx: DecisionContext = combined_input.context_result.context
    app_boundary = build_appearance_input_boundary(ctx)
    trace = combined_input.context_result.trace
    evidence_map = ctx.evidence.attribute_evidence
    corrections = ctx.evidence.explicit_corrections
    cleared_set = frozenset(getattr(ctx.evidence, "explicit_clears", ()) or ())

    raw_values: Mapping[str, Any] = {
        "skin_tone": app_boundary.skin_tone,
        "skin_undertone": app_boundary.skin_undertone,
        "skin_surface_appearance": app_boundary.skin_surface_appearance,
        "skin_visible_texture": app_boundary.skin_visible_texture,
        "skin_tone_evenness": app_boundary.skin_tone_evenness,
    }

    fields: dict[str, SkinFieldState] = {}
    boundary_limitations: list[str] = list(combined_input.limitations)

    for key in SKIN_ATTRIBUTE_FIELDS:
        ev = _lookup_skin_evidence(evidence_map, key)
        tr = _lookup_skin_trace(trace, key)
        explicit_corr = bool(
            key in corrections
            or f"appearance.skin.{key}" in corrections
            or (tr is not None and getattr(tr, "status", None) == "corrected")
        )
        explicit_clr = bool(
            key in cleared_set
            or f"appearance.skin.{key}" in cleared_set
            or (
                tr is not None
                and (
                    getattr(tr, "is_explicitly_cleared", False)
                    or getattr(tr, "status", None) == "cleared"
                )
            )
        )
        raw_val = raw_values[key]
        # Only pull diagnostic raw_value from trace when the field was not explicitly cleared/corrected.
        if (
            raw_val is None
            and not explicit_clr
            and not explicit_corr
            and tr is not None
            and getattr(tr, "raw_value", None) is not None
        ):
            raw_val = tr.raw_value
        norm_val, is_unsupported = _normalize_skin_value(key, raw_val)

        has_conflict = bool(
            (ev is not None and ev.has_conflict)
            or (tr is not None and getattr(tr, "has_conflict", False))
        )
        is_stale = bool(ev is not None and ev.is_stale)
        source = ev.source if ev is not None else (getattr(tr, "source", None) if tr else None)
        confirmed = bool(ev.confirmed_by_user) if ev is not None else False
        confidence = ev.confidence if ev is not None else None
        raw_obs_ts = ev.observed_at if ev is not None else None
        obs_ts = (
            raw_obs_ts.isoformat()
            if hasattr(raw_obs_ts, "isoformat")
            else (str(raw_obs_ts) if raw_obs_ts is not None else None)
        )

        field_lims: list[str] = []
        if ev is not None and ev.limitations:
            field_lims.extend(ev.limitations)
        if has_conflict:
            field_lims.append("conflicting_observation")
        if is_stale:
            field_lims.append("stale_observation")
        if is_unsupported:
            field_lims.append(f"unsupported_legacy_{key}")
            if f"unsupported_legacy_{key}" not in boundary_limitations:
                boundary_limitations.append(f"unsupported_legacy_{key}")
        if key == "skin_undertone" and norm_val is not None and not confirmed:
            field_lims.append("unconfirmed_undertone_observation")
        if source and "image" in source.lower():
            field_lims.append("uncalibrated_image_lighting_limitation")

        if has_conflict:
            status: Literal[
                "available", "missing", "cleared", "conflicting", "unsupported_legacy"
            ] = "conflicting"
        elif explicit_clr and norm_val is None:
            status = "cleared"
        elif is_unsupported:
            status = "unsupported_legacy"
        elif norm_val is not None:
            status = "available"
        else:
            status = "missing"

        fields[key] = SkinFieldState(
            field_name=key,
            raw_value=raw_val,
            normalized_value=norm_val,
            status=status,
            is_unsupported_legacy=is_unsupported,
            source=source,
            confirmed_by_user=confirmed,
            explicit_correction=explicit_corr,
            explicit_clear=explicit_clr,
            confidence=confidence,
            observation_timestamp=obs_ts,
            is_stale=is_stale,
            has_conflict=has_conflict,
            limitations=tuple(dict.fromkeys(field_lims)),
        )

    explicit_prefs = ctx.preferences.explicit_style_preferences
    preferred_colors = tuple(
        str(c).strip().lower()
        for c in ((explicit_prefs.preferred_colors or ()) if explicit_prefs else ())
        if str(c).strip()
    )
    disliked_colors = tuple(
        str(c).strip().lower()
        for c in ((explicit_prefs.disliked_colors or ()) if explicit_prefs else ())
        if str(c).strip()
    )

    raw_goals = ctx.goals.structured_goals or ()
    desired_changes = tuple(
        c
        for g in raw_goals
        for c in (getattr(g, "desired_changes", None) or ())
        if str(c).strip()
    )
    preserve_characteristics = tuple(
        c
        for g in raw_goals
        for c in (getattr(g, "preserve_characteristics", None) or ())
        if str(c).strip()
    )

    return SkinAppearanceInputBoundary(
        appearance_boundary=app_boundary,
        fields=fields,
        preferred_colors=preferred_colors,
        disliked_colors=disliked_colors,
        appearance_goals=ctx.goals.appearance_goals,
        structured_goals=raw_goals,
        desired_changes=desired_changes,
        preserve_characteristics=preserve_characteristics,
        appearance_boundaries=ctx.preferences.appearance_boundaries,
        attribute_evidence=evidence_map,
        explicit_corrections=corrections,
        limitations=tuple(dict.fromkeys(boundary_limitations)),
    )


# ---------------------------------------------------------------------------
# Pure-Domain Dimension Evaluators (Tasks D..N)
# ---------------------------------------------------------------------------


def _evaluate_skin_info_dimension(
    dimension: str,
    field_state: SkinFieldState,
    *,
    extra_notes: tuple[str, ...] = (),
) -> DimensionEvaluation:
    personal_ref = f"appearance.skin.{field_state.field_name}"
    if field_state.status == "conflicting":
        return DimensionEvaluation(
            dimension=dimension,
            status=CONFLICTING_INFORMATION,
            rule_id=f"personal:{field_state.field_name}_conflict",
            consumed_personal_fields=(personal_ref,),
            evidence_notes=field_state.limitations + extra_notes,
            reasons=(
                f"Conflicting observations recorded for '{field_state.field_name}'; "
                "value is not resolved without explicit user confirmation.",
            ),
        )
    if field_state.status == "unsupported_legacy":
        return DimensionEvaluation(
            dimension=dimension,
            status=UNKNOWN,
            rule_id=f"personal:{field_state.field_name}_unsupported_legacy",
            consumed_personal_fields=(personal_ref,),
            missing_personal_fields=(personal_ref,),
            evidence_notes=field_state.limitations + extra_notes,
            reasons=(
                f"Value '{field_state.raw_value}' for '{field_state.field_name}' "
                "is an unsupported legacy string and is not normalized.",
            ),
        )
    if field_state.status in ("missing", "cleared"):
        return DimensionEvaluation(
            dimension=dimension,
            status=UNKNOWN,
            rule_id=f"personal:{field_state.field_name}_{field_state.status}",
            missing_personal_fields=(personal_ref,),
            evidence_notes=field_state.limitations + extra_notes,
            reasons=(
                f"Personal attribute '{field_state.field_name}' is {field_state.status}.",
            ),
        )
    return DimensionEvaluation(
        dimension=dimension,
        status=INFORMATION_AVAILABLE,
        rule_id=f"personal:{field_state.field_name}_available",
        consumed_personal_fields=(personal_ref,),
        evidence_notes=field_state.limitations + extra_notes,
        reasons=(
            f"Non-medical self-report/resolved attribute '{field_state.field_name}' "
            f"= '{field_state.normalized_value}' is available (information availability only; "
            "not physical feasibility or fashion compatibility).",
        ),
    )


def _is_medical_scope_request(query: ColorCandidateQuery) -> bool:
    if query.requested_medical_or_treatment:
        return True
    scope_norm = (query.requested_scope or "").strip().lower()
    if scope_norm and scope_norm not in ALLOWED_NON_MEDICAL_SCOPES:
        return True
    text = " ".join(
        part
        for part in (
            query.candidate_id,
            query.requested_scope,
            query.applicable_principle or "",
        )
        if part
    ).lower()
    return any(term in text for term in PROHIBITED_MEDICAL_TERMS)


def _evaluate_non_medical_boundary(
    query: ColorCandidateQuery,
    *,
    is_synthetic: bool,
) -> DimensionEvaluation:
    if _is_medical_scope_request(query):
        return DimensionEvaluation(
            dimension="non_medical_boundary",
            status=POLICY_BLOCKED,
            rule_id="policy:APP-08_medical_outside_scope",
            policy_blockers=("APP-08", "non_medical_boundary"),
            reasons=(
                "Medical, dermatological, allergy, sensitivity, or treatment "
                "interpretation is strictly outside non-medical appearance scope (APP-08).",
            ),
        )
    if is_synthetic:
        return DimensionEvaluation(
            dimension="non_medical_boundary",
            status=SUPPORTED_CONSTRAINT,
            rule_id="synthetic:non_medical_guard_active",
            is_synthetic=True,
            reasons=(
                "Non-medical appearance boundary preserved in isolated synthetic fixture.",
            ),
        )
    return DimensionEvaluation(
        dimension="non_medical_boundary",
        status=POLICY_BLOCKED,
        rule_id="policy:APP-08_unresolved",
        policy_blockers=("APP-08",),
        reasons=(
            "APP-08 non-medical skin evaluation scope remains open/blocked for "
            "customer-facing suitability decisions.",
        ),
    )


def _evaluate_skin_color_relationship(
    skin_input: SkinAppearanceInputBoundary,
    query: ColorCandidateQuery,
    ffo_items: tuple[ResolvedKnowledgeItem, ...],
    *,
    spec: SyntheticSkinColorConstraintSpec | None,
    allow_authorized_k9_test_eval: bool,
) -> DimensionEvaluation:
    if _is_medical_scope_request(query):
        return DimensionEvaluation(
            dimension="skin_color_relationship",
            status=POLICY_BLOCKED,
            rule_id="policy:APP-08_medical_outside_scope",
            policy_blockers=("APP-08", "non_medical_boundary"),
            missing_candidate_fields=("skin_color_compatibility_rule",),
            reasons=("Medical interpretation blocked under APP-08.",),
        )

    if spec is not None:
        consumed_personal: list[str] = []
        missing_personal: list[str] = []
        tone_state = skin_input.fields["skin_tone"]
        under_state = skin_input.fields["skin_undertone"]

        if spec.required_skin_tones:
            if tone_state.has_conflict:
                return DimensionEvaluation(
                    dimension="skin_color_relationship",
                    status=CONFLICTING_INFORMATION,
                    rule_id=f"synthetic:{spec.fixture_id}",
                    consumed_personal_fields=("appearance.skin.skin_tone",),
                    is_synthetic=True,
                    reasons=("Skin tone has conflicting observations.",),
                )
            if tone_state.normalized_value is None:
                missing_personal.append("appearance.skin.skin_tone")
            elif spec.require_confirmed_skin_tone and not tone_state.confirmed_by_user:
                return DimensionEvaluation(
                    dimension="skin_color_relationship",
                    status=UNKNOWN,
                    rule_id=f"synthetic:{spec.fixture_id}",
                    consumed_personal_fields=("appearance.skin.skin_tone",),
                    is_synthetic=True,
                    reasons=("Synthetic rule requires user-confirmed skin_tone.",),
                )
            else:
                consumed_personal.append("appearance.skin.skin_tone")

        if spec.required_undertones:
            if under_state.has_conflict:
                return DimensionEvaluation(
                    dimension="skin_color_relationship",
                    status=CONFLICTING_INFORMATION,
                    rule_id=f"synthetic:{spec.fixture_id}",
                    consumed_personal_fields=("appearance.skin.skin_undertone",),
                    is_synthetic=True,
                    reasons=("Skin undertone has conflicting observations.",),
                )
            if under_state.normalized_value is None:
                missing_personal.append("appearance.skin.skin_undertone")
            elif spec.require_confirmed_undertone and not under_state.confirmed_by_user:
                return DimensionEvaluation(
                    dimension="skin_color_relationship",
                    status=UNKNOWN,
                    rule_id=f"synthetic:{spec.fixture_id}",
                    consumed_personal_fields=("appearance.skin.skin_undertone",),
                    is_synthetic=True,
                    reasons=("Synthetic rule requires user-confirmed skin_undertone.",),
                )
            else:
                consumed_personal.append("appearance.skin.skin_undertone")

        if missing_personal:
            return DimensionEvaluation(
                dimension="skin_color_relationship",
                status=UNKNOWN,
                rule_id=f"synthetic:{spec.fixture_id}",
                missing_personal_fields=tuple(missing_personal),
                is_synthetic=True,
                reasons=("Required synthetic personal skin attribute is missing.",),
            )

        tone_ok = (
            not spec.required_skin_tones
            or tone_state.normalized_value in spec.required_skin_tones
        )
        under_ok = (
            not spec.required_undertones
            or under_state.normalized_value in spec.required_undertones
        )
        matched = tone_ok and under_ok
        return DimensionEvaluation(
            dimension="skin_color_relationship",
            status=SUPPORTED_COMPATIBLE if matched else SUPPORTED_INCOMPATIBLE,
            rule_id=f"synthetic:{spec.fixture_id}",
            consumed_personal_fields=tuple(consumed_personal),
            consumed_knowledge_fields=(f"synthetic:{spec.fixture_id}",),
            is_synthetic=True,
            reasons=(
                f"Isolated synthetic fixture '{spec.fixture_id}' "
                f"({'matched' if matched else 'did not match'}) neutral condition.",
            ),
        )

    # Real / Isolated Receipt-Backed Path (Fail-Closed)
    if ffo_items:
        ineligible = [
            item
            for item in ffo_items
            if not item.eligibility.eligible
            or (not allow_authorized_k9_test_eval and not item.eligibility.customer_eligible)
        ]
        if ineligible:
            return DimensionEvaluation(
                dimension="skin_color_relationship",
                status=INELIGIBLE_KNOWLEDGE,
                rule_id="ffo:color_eligibility_gate",
                missing_candidate_fields=("eligible_skin_color_relationship",),
                evidence_notes=tuple(
                    f"{i.doc_id or i.requested_concept}:{i.eligibility.reason}"
                    for i in ineligible
                ),
                reasons=(
                    f"Resolved FFO color knowledge for '{query.candidate_id}' is "
                    f"ineligible ({ineligible[0].eligibility.reason}).",
                ),
            )
        if allow_authorized_k9_test_eval and all(
            item.eligibility.eligible for item in ffo_items
        ):
            # Isolated test-only receipt-backed qualitative rule inspection
            return DimensionEvaluation(
                dimension="skin_color_relationship",
                status=POLICY_BLOCKED,
                rule_id="policy:APP-08_real_skin_color_blocked",
                policy_blockers=("APP-08",),
                consumed_knowledge_fields=tuple(
                    i.doc_id or i.requested_concept for i in ffo_items
                ),
                reasons=(
                    "FFO color rule has isolated test-only receipt, but real "
                    "skin-to-color compatibility remains blocked under APP-08 and "
                    "missing structured skin-to-color claim contract.",
                ),
            )

    return DimensionEvaluation(
        dimension="skin_color_relationship",
        status=UNSUPPORTED_KNOWLEDGE,
        rule_id="ke8:no_supported_skin_color_rule",
        missing_candidate_fields=("skin_color_compatibility_rule",),
        reasons=(
            f"No eligible KE8/K9 skin-to-color compatibility rule exists for "
            f"candidate '{query.candidate_id}'.",
        ),
    )


def _evaluate_explicit_color_preference(
    skin_input: SkinAppearanceInputBoundary,
    query: ColorCandidateQuery,
) -> DimensionEvaluation:
    """Evaluate explicit color preferences strictly independent of skin compatibility."""
    candidate_color = (
        (query.canonical_color_id or query.color_label or query.candidate_id)
        .strip()
        .lower()
    )
    if candidate_color and candidate_color in skin_input.disliked_colors:
        return DimensionEvaluation(
            dimension="explicit_preference_alignment",
            status=SUPPORTED_INCOMPATIBLE,
            rule_id="preference:explicit_disliked_color",
            consumed_personal_fields=("preferences.explicit_style_preferences.disliked_colors",),
            reasons=(
                f"Candidate color '{candidate_color}' matches explicit disliked_colors "
                "(independent of skin compatibility).",
            ),
        )
    if candidate_color and candidate_color in skin_input.preferred_colors:
        return DimensionEvaluation(
            dimension="explicit_preference_alignment",
            status=SUPPORTED_COMPATIBLE,
            rule_id="preference:explicit_preferred_color",
            consumed_personal_fields=("preferences.explicit_style_preferences.preferred_colors",),
            reasons=(
                f"Candidate color '{candidate_color}' matches explicit preferred_colors "
                "(independent of skin compatibility).",
            ),
        )
    if skin_input.structured_goals or skin_input.desired_changes:
        return DimensionEvaluation(
            dimension="explicit_preference_alignment",
            status=POLICY_BLOCKED,
            rule_id="policy:POL-15_structured_goals",
            policy_blockers=("POL-15",),
            reasons=("Structured appearance goals enforcement is blocked under POL-15.",),
        )
    if skin_input.appearance_boundaries:
        return DimensionEvaluation(
            dimension="explicit_preference_alignment",
            status=POLICY_BLOCKED,
            rule_id="policy:POL-19_appearance_boundaries",
            policy_blockers=("POL-19",),
            reasons=("Appearance boundaries enforcement is blocked under POL-19.",),
        )
    return DimensionEvaluation(
        dimension="explicit_preference_alignment",
        status=NOT_EVALUATED,
        rule_id="preference:no_matching_explicit_color_preference",
        reasons=("No explicit color preference or goal applies to this candidate.",),
    )


def _evaluate_evidence_and_uncertainty(
    skin_input: SkinAppearanceInputBoundary,
) -> DimensionEvaluation:
    notes: list[str] = []
    consumed: list[str] = []
    missing: list[str] = []
    has_conflict = False

    for key in SKIN_ATTRIBUTE_FIELDS:
        st = skin_input.fields[key]
        ref = f"appearance.skin.{key}"
        if st.has_conflict:
            has_conflict = True
            notes.append(f"{key}:conflict")
            consumed.append(ref)
        elif st.status == "unsupported_legacy":
            notes.append(f"{key}:unsupported_legacy")
            missing.append(ref)
        elif st.status in ("missing", "cleared"):
            notes.append(f"{key}:{st.status}")
            missing.append(ref)
        else:
            consumed.append(ref)
            conf_tag = st.confidence or "unknown_confidence"
            conf_state = "confirmed" if st.confirmed_by_user else "unconfirmed"
            notes.append(f"{key}:{conf_state}:{conf_tag}")
            if st.is_stale:
                notes.append(f"{key}:stale")
            if st.explicit_correction:
                notes.append(f"{key}:explicit_correction")

    if has_conflict:
        status = CONFLICTING_INFORMATION
    elif all(
        skin_input.fields[k].status in ("missing", "cleared", "unsupported_legacy")
        for k in SKIN_ATTRIBUTE_FIELDS
    ):
        status = UNKNOWN
    else:
        status = INFORMATION_AVAILABLE

    return DimensionEvaluation(
        dimension="evidence_and_uncertainty",
        status=status,
        rule_id="evidence:skin_attribute_summary",
        consumed_personal_fields=tuple(consumed),
        missing_personal_fields=tuple(missing),
        evidence_notes=tuple(notes),
        reasons=("Preserved source, confirmation, confidence, staleness, and conflict metadata.",),
    )


def _classify_environment(
    *,
    is_synthetic: bool,
    combined_input: CombinedDecisionInput,
    ffo_items: tuple[ResolvedKnowledgeItem, ...],
    policy_blockers: tuple[str, ...],
) -> tuple[
    str,
    str,
    str,
    bool,
    bool,
    bool,
    Literal["real", "isolated_test_only", "synthetic"],
    Literal["real_evaluation", "isolated_test_only_receipt", "isolated_synthetic_fixture"],
]:
    """Preserve D2.3 / D2.4 origin / authorization / customer_eligible separation."""
    is_test_only = bool(
        not is_synthetic
        and (
            combined_input.knowledge_result.test_only_authorization
            or any(
                "test_only_isolated_trust" in item.eligibility.restrictions
                for item in ffo_items
            )
        )
    )
    if is_synthetic:
        return (
            "synthetic_fixture",
            "synthetic",
            "synthetic_only",
            False,
            False,
            False,
            "synthetic",
            "isolated_synthetic_fixture",
        )
    if is_test_only:
        usage_elig = bool(
            ffo_items
            and all(item.eligibility.eligible for item in ffo_items)
            and not policy_blockers
        )
        return (
            "ffo_corpus" if ffo_items else "operational_catalog",
            "isolated_test_only",
            "isolated_test_only_receipt",
            True,
            usage_elig,
            False,
            "isolated_test_only",
            "isolated_test_only_receipt",
        )
    usage_elig = bool(
        ffo_items
        and all(item.eligibility.eligible for item in ffo_items)
        and not policy_blockers
    )
    cust_elig = bool(
        ffo_items
        and all(item.eligibility.customer_eligible for item in ffo_items)
        and not policy_blockers
    )
    eval_mode = "authoritative" if (usage_elig and cust_elig) else "blocked_or_unavailable"
    auth_scope = (
        "authoritative_non_test"
        if any(
            item.eligibility.receipt_verified
            and "test_only_isolated_trust" not in item.eligibility.restrictions
            for item in ffo_items
        )
        else "none"
    )
    return (
        "ffo_corpus" if ffo_items else "operational_catalog",
        eval_mode,
        auth_scope,
        False,
        usage_elig,
        cust_elig,
        "real",
        "real_evaluation",
    )


def _overall_skin_outcome(dims: Sequence[DimensionEvaluation], is_synthetic: bool) -> str:
    statuses = {d.status for d in dims}
    if CONFLICTING_INFORMATION in statuses:
        return CONFLICTING_INFORMATION
    if not is_synthetic:
        if POLICY_BLOCKED in statuses:
            return POLICY_BLOCKED
        if INELIGIBLE_KNOWLEDGE in statuses:
            return INELIGIBLE_KNOWLEDGE
        if UNSUPPORTED_KNOWLEDGE in statuses:
            return UNSUPPORTED_KNOWLEDGE
    if SUPPORTED_CONSTRAINT in statuses:
        return SUPPORTED_CONSTRAINT
    if UNKNOWN in statuses:
        return UNKNOWN
    if SUPPORTED_FEASIBLE in statuses or SUPPORTED_COMPATIBLE in statuses:
        return SUPPORTED_FEASIBLE
    if INFORMATION_AVAILABLE in statuses:
        return INFORMATION_AVAILABLE
    return NOT_EVALUATED


# ---------------------------------------------------------------------------
# Public Pure-Domain Entry Point (Tasks M, N, O, Q)
# ---------------------------------------------------------------------------


def evaluate_skin_appearance_intelligence(
    combined_input: CombinedDecisionInput,
    *,
    color_queries: Sequence[ColorCandidateQuery] | None = None,
    synthetic_constraints: Mapping[str, SyntheticSkinColorConstraintSpec] | None = None,
    allow_authorized_k9_test_eval: bool = False,
) -> SkinAppearanceResult:
    """Evaluate D2.5 Skin Appearance Intelligence without modifying legacy scoring."""
    skin_input = build_skin_appearance_input(combined_input)
    ffo_items = tuple(
        item
        for item in combined_input.knowledge_result.items
        if item.doc_id is not None or item.doc_type in ("term", "rule", "relationship", "alias")
    )

    effective_queries = (
        tuple(color_queries)
        if color_queries is not None
        else (ColorCandidateQuery(candidate_id="skin_baseline_assessment"),)
    )

    tone_dim = _evaluate_skin_info_dimension(
        "skin_tone_information",
        skin_input.fields["skin_tone"],
        extra_notes=("skin_tone_prefixes_do_not_establish_undertone",),
    )
    undertone_dim = _evaluate_skin_info_dimension(
        "undertone_information",
        skin_input.fields["skin_undertone"],
        extra_notes=("never_inferred_from_skin_tone_or_uncalibrated_image",),
    )
    surface_dim = _evaluate_skin_info_dimension(
        "surface_appearance_information",
        skin_input.fields["skin_surface_appearance"],
        extra_notes=("non_medical_descriptive_only",),
    )
    texture_dim = _evaluate_skin_info_dimension(
        "visible_texture_information",
        skin_input.fields["skin_visible_texture"],
        extra_notes=("non_medical_descriptive_only",),
    )
    evenness_dim = _evaluate_skin_info_dimension(
        "tone_evenness_information",
        skin_input.fields["skin_tone_evenness"],
        extra_notes=("non_medical_descriptive_only",),
    )
    ev_dim = _evaluate_evidence_and_uncertainty(skin_input)

    candidate_evals: list[SkinCandidateEvaluation] = []
    synthetic_used: list[str] = []
    all_blockers: list[str] = []

    for query in effective_queries:
        spec = (
            synthetic_constraints.get(query.candidate_id)
            if synthetic_constraints is not None
            else None
        )
        if spec is not None and spec.fixture_id not in synthetic_used:
            synthetic_used.append(spec.fixture_id)

        is_synthetic = spec is not None
        non_med_dim = _evaluate_non_medical_boundary(query, is_synthetic=is_synthetic)
        color_dim = _evaluate_skin_color_relationship(
            skin_input,
            query,
            ffo_items,
            spec=spec,
            allow_authorized_k9_test_eval=allow_authorized_k9_test_eval,
        )
        pref_dim = _evaluate_explicit_color_preference(skin_input, query)

        dims = (
            tone_dim,
            undertone_dim,
            surface_dim,
            texture_dim,
            evenness_dim,
            non_med_dim,
            color_dim,
            pref_dim,
            ev_dim,
        )

        missing_personal = tuple(
            dict.fromkeys(f for d in dims for f in d.missing_personal_fields)
        )
        missing_candidate = tuple(
            dict.fromkeys(f for d in dims for f in d.missing_candidate_fields)
        )
        policy_blockers = tuple(
            dict.fromkeys(p for d in dims for p in d.policy_blockers)
        )
        for p in policy_blockers:
            if p not in all_blockers:
                all_blockers.append(p)

        missing_map = {
            GAP_MISSING_PERSONAL_INFO: missing_personal,
            GAP_MISSING_CANDIDATE_CONSTRUCTION: missing_candidate,
            GAP_MISSING_APPLICABLE_PRINCIPLE: tuple(
                d.dimension for d in dims if d.status == UNSUPPORTED_KNOWLEDGE
            ),
            GAP_INELIGIBLE_EVIDENCE: tuple(
                d.dimension for d in dims if d.status == INELIGIBLE_KNOWLEDGE
            ),
            GAP_UNRESOLVED_POLICY: policy_blockers,
        }

        (
            knowledge_origin,
            evaluation_mode,
            authorization_scope,
            is_test_only,
            usage_elig,
            cust_elig,
            classification,
            synth_class,
        ) = _classify_environment(
            is_synthetic=is_synthetic,
            combined_input=combined_input,
            ffo_items=ffo_items,
            policy_blockers=policy_blockers,
        )

        consumed_personal = tuple(
            dict.fromkeys(f for d in dims for f in d.consumed_personal_fields)
        )
        consumed_knowledge = tuple(
            dict.fromkeys(f for d in dims for f in d.consumed_knowledge_fields)
        )
        resolved_used = {
            key: skin_input.fields[key].normalized_value
            for key in SKIN_ATTRIBUTE_FIELDS
            if f"appearance.skin.{key}" in consumed_personal
        }
        relevant_evidence = {
            key: {
                "status": skin_input.fields[key].status,
                "source": skin_input.fields[key].source,
                "confirmed_by_user": skin_input.fields[key].confirmed_by_user,
                "explicit_correction": skin_input.fields[key].explicit_correction,
                "confidence": skin_input.fields[key].confidence,
                "observation_timestamp": skin_input.fields[key].observation_timestamp,
            }
            for key in SKIN_ATTRIBUTE_FIELDS
        }
        conflict_freshness = {
            key: {
                "has_conflict": skin_input.fields[key].has_conflict,
                "is_stale": skin_input.fields[key].is_stale,
                "limitations": skin_input.fields[key].limitations,
            }
            for key in SKIN_ATTRIBUTE_FIELDS
        }

        trace = SkinEvaluationTrace(
            decision_task=combined_input.decision_task,
            candidate_id=query.candidate_id,
            personal_field_refs=tuple(f"appearance.skin.{k}" for k in SKIN_ATTRIBUTE_FIELDS),
            resolved_values_used=resolved_used,
            relevant_evidence=relevant_evidence,
            selected_sources={
                key: skin_input.fields[key].source for key in SKIN_ATTRIBUTE_FIELDS
            },
            confirmation_states={
                key: skin_input.fields[key].confirmed_by_user
                for key in SKIN_ATTRIBUTE_FIELDS
            },
            explicit_correction_states={
                key: skin_input.fields[key].explicit_correction
                for key in SKIN_ATTRIBUTE_FIELDS
            },
            conflict_and_freshness=conflict_freshness,
            applicable_knowledge_docs=tuple(
                i.doc_id for i in ffo_items if i.doc_id is not None
            ),
            applicable_claims_or_rules=tuple(
                d.rule_id for d in dims if d.rule_id is not None
            ),
            knowledge_origin=knowledge_origin,
            evaluation_mode=evaluation_mode,
            authorization_scope=authorization_scope,
            test_only=is_test_only,
            usage_eligible=usage_elig,
            customer_eligible=cust_elig,
            explanation_eligible=bool(cust_elig and not is_test_only and not is_synthetic),
            classification=classification,
            synthetic_classification=synth_class,
            dimensions_evaluated=tuple(d.dimension for d in dims),
            missing_or_unknown_info=missing_map,
            policy_restrictions=policy_blockers,
            consumed_personal_fields=consumed_personal,
            consumed_knowledge_fields=consumed_knowledge,
            score_influence=False,
            ranking_influence=False,
            explanation_influence=False,
        )

        candidate_evals.append(
            SkinCandidateEvaluation(
                candidate_id=query.candidate_id,
                overall_status=_overall_skin_outcome(dims, is_synthetic),
                skin_tone_information=tone_dim,
                undertone_information=undertone_dim,
                surface_appearance_information=surface_dim,
                visible_texture_information=texture_dim,
                tone_evenness_information=evenness_dim,
                non_medical_boundary=non_med_dim,
                skin_color_relationship=color_dim,
                explicit_preference_alignment=pref_dim,
                evidence_and_uncertainty=ev_dim,
                knowledge_origin=knowledge_origin,
                evaluation_mode=evaluation_mode,
                authorization_scope=authorization_scope,
                test_only=is_test_only,
                usage_eligible=usage_elig,
                customer_eligible=cust_elig,
                explanation_eligible=bool(
                    cust_elig and not is_test_only and not is_synthetic
                ),
                policy_blockers=policy_blockers,
                limitations=skin_input.limitations,
                trace=trace,
            )
        )

    return SkinAppearanceResult(
        decision_task=combined_input.decision_task,
        skin_input=skin_input,
        candidate_evaluations=tuple(candidate_evals),
        synthetic_fixtures_used=tuple(synthetic_used),
        limitations=skin_input.limitations,
        policy_blockers=tuple(all_blockers),
        is_synthetic_evaluation=bool(synthetic_used),
        score_influence=False,
        ranking_influence=False,
        explanation_influence=False,
    )
