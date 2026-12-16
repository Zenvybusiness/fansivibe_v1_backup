"""Goals and Desired Appearance Intelligence (Module 4 — D4.2).

Pure Python (BA-3: no FastAPI, no SQLAlchemy, no HTTP, no DB/file I/O,
no environment reads, no hidden wall-clock calls, and no imports from
`app.application` or `app.infrastructure`).

Design boundaries (D4.2):
- Reuses D1 `DecisionContext`, `ContextBuildResult`, `GoalsSnapshot`,
  `StructuredGoalSnapshot`, `RequestContext`, `OwnerScope`, `ResolutionTrace`,
  and `OwnerIsolationError`.
- Reuses `DimensionEvaluation` and status contracts from `appearance_evaluation.py`.
- Preserves strict separation between:
  - current appearance (`ctx.appearance`)
  - current preferences (`ctx.preferences`)
  - explicit desired outcomes (`appearance_goals`, `goal.desired_outcome`)
  - explicitly requested changes (`goal.desired_changes`)
  - explicit preservation requirements (`goal.preserve_characteristics`)
  - acceptable trade-offs (`goal.acceptable_tradeoffs`)
  - inferred or unknown intentions (never inferred from appearance, saved looks,
    browsing behavior, or favorites).
- Preserves POL-15 restrictions: real `appearance_goals` and `structured_goals`
  remain `POLICY_BLOCKED` under `POL-15` unless an explicit isolated
  `SyntheticGoalEvaluationSpec` is provided for mechanism verification (which
  is always tagged `is_synthetic=True`, `internal_eligible=False`,
  `customer_eligible=False`).
- Never invents goal precedence rules, natural-language-to-fashion mappings,
  attractiveness scores, medical assessments, or ideal-body goals.
- Never allows an explicit goal to override verified physical constraints,
  explicit material exclusions, or unresolved policies.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

from app.domain.services.appearance_evaluation import (
    CONFLICTING_INFORMATION,
    DimensionEvaluation,
    INELIGIBLE_KNOWLEDGE,
    NOT_EVALUATED,
    POLICY_BLOCKED,
    SUPPORTED_COMPATIBLE,
    SUPPORTED_CONSTRAINT,
    SUPPORTED_INCOMPATIBLE,
    UNKNOWN,
)
from app.domain.services.context_builder import (
    ContextBuildResult,
    ResolutionTrace,
)
from app.domain.services.decision_context import (
    DecisionContext,
    OwnerScope,
    RequestContext,
    StructuredGoalSnapshot,
    _freeze_value,
)

_APPEARANCE_GOAL_CATEGORIES = frozenset({"hair", "beard", "skin_appearance"})
_FASHION_GOAL_CATEGORIES = frozenset({"personal_style", "clothing_fit", "wardrobe", "occasion"})
_INACTIVE_GOAL_STATUSES = frozenset(
    {"completed", "cancelled", "canceled", "archived", "paused", "inactive"}
)

_CANDIDATE_KIND_TO_CATEGORIES: dict[str, tuple[str, ...]] = {
    "hairstyle": ("hair", "other"),
    "hair": ("hair", "other"),
    "beard": ("beard", "other"),
    "grooming": ("beard", "hair", "other"),
    "skin": ("skin_appearance", "other"),
    "skin_appearance": ("skin_appearance", "other"),
    "body": ("clothing_fit", "other"),
    "color_palette": ("personal_style", "wardrobe", "occasion", "other"),
    "garment": ("personal_style", "clothing_fit", "wardrobe", "occasion", "other"),
    "footwear": ("personal_style", "wardrobe", "occasion", "other"),
    "accessory": ("personal_style", "wardrobe", "occasion", "other"),
    "material": ("personal_style", "clothing_fit", "wardrobe", "other"),
    "outfit": ("personal_style", "clothing_fit", "wardrobe", "occasion", "other"),
    "aesthetic": ("personal_style", "wardrobe", "occasion", "other"),
    "product": ("personal_style", "clothing_fit", "wardrobe", "occasion", "other"),
    "wardrobe_item": ("personal_style", "clothing_fit", "wardrobe", "occasion", "other"),
    "look": ("hair", "beard", "personal_style", "clothing_fit", "wardrobe", "occasion", "other"),
}

_OPPOSING_TOKEN_PAIRS: tuple[tuple[str, str], ...] = (
    ("grow", "cut"),
    ("grow", "shorter"),
    ("long", "short"),
    ("longer", "shorter"),
    ("formal", "casual"),
    ("minimalist", "maximalist"),
    ("structured", "relaxed"),
    ("fitted", "oversized"),
    ("fitted", "wide"),
    ("warm", "cool"),
    ("matte", "glossy"),
    ("natural", "straighten"),
    ("natural", "straightened"),
    ("natural", "bleached"),
    ("natural", "dyed"),
    ("full", "shave"),
    ("full", "clean"),
)

_CHANGE_ACTION_TOKENS = frozenset(
    {
        "change",
        "alter",
        "remove",
        "cut",
        "shorter",
        "shorten",
        "straighten",
        "straightened",
        "bleach",
        "bleached",
        "dye",
        "dyed",
        "shave",
        "trim",
        "eliminate",
    }
)


def _norm_text(value: object) -> str | None:
    if not isinstance(value, str):
        return None
    cleaned = " ".join(value.strip().lower().replace("-", " ").replace("_", " ").split())
    return cleaned or None


def _norm_tuple(values: Sequence[str] | None) -> tuple[str, ...]:
    if not values:
        return ()
    seen: set[str] = set()
    out: list[str] = []
    for v in values:
        if isinstance(v, str):
            cleaned = v.strip().lower()
            if cleaned and cleaned not in seen:
                seen.add(cleaned)
                out.append(cleaned)
    return tuple(out)


def _words(text: str | None) -> set[str]:
    if not text:
        return set()
    norm = _norm_text(text)
    if not norm:
        return set()
    return {w.strip(".,;:!?()[]{}\"'") for w in norm.split() if w.strip(".,;:!?()[]{}\"'")}


def _texts_conflict(text_a: str | None, text_b: str | None) -> bool:
    words_a = _words(text_a)
    words_b = _words(text_b)
    if not words_a or not words_b:
        return False
    for left, right in _OPPOSING_TOKEN_PAIRS:
        if (left in words_a and right in words_b) or (right in words_a and left in words_b):
            return True
    # Direct change action vs preservation on shared subject word
    shared = (words_a & words_b) - {"and", "the", "a", "an", "with", "for", "to", "of", "in", "on", "my", "keep", "preserve"}
    if shared and ((words_a & _CHANGE_ACTION_TOKENS) or (words_b & _CHANGE_ACTION_TOKENS)):
        return True
    return False


def _goal_scope(category: str) -> str:
    cat = (category or "other").strip().lower()
    if cat in _APPEARANCE_GOAL_CATEGORIES:
        return "appearance"
    if cat in _FASHION_GOAL_CATEGORIES:
        return "fashion"
    return "general"


# ---------------------------------------------------------------------------
# Goal Information Boundary (Section 2)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class StructuredGoalEntry:
    """Normalized, provenance-preserving view of one `StructuredGoalSnapshot`."""

    goal_id: str | None
    category: str
    scope: str
    target_subject: str | None = None
    desired_outcome: str | None = None
    desired_changes: str | None = None
    preserve_characteristics: str | None = None
    acceptable_tradeoffs: str | None = None
    priority: str | int | None = None
    status: str | None = None
    is_active: bool = True
    target_date: str | None = None
    success_criteria: str | None = None
    source: str | None = None
    created_at: str | None = None
    updated_at: str | None = None
    has_explicit_correction: bool = False


@dataclass(frozen=True)
class GoalConflict:
    """Explicitly detected conflict involving goals, preservation, exclusions, or policy."""

    conflict_kind: str
    goal_ids: tuple[str, ...]
    description: str
    policy_blocker: str | None = None


@dataclass(frozen=True)
class GoalEvaluationBoundary:
    """Reusable goal evaluation boundary projected from D1 `ContextBuildResult`."""

    owner: OwnerScope
    request: RequestContext
    appearance_goals: str | None
    structured_goals: tuple[StructuredGoalEntry, ...]
    active_goals: tuple[StructuredGoalEntry, ...]
    inactive_goals: tuple[StructuredGoalEntry, ...]
    structured_goals_is_cleared: bool
    structured_goals_is_unknown: bool
    desired_outcomes: tuple[str, ...]
    desired_changes: tuple[str, ...]
    characteristics_to_preserve: tuple[str, ...]
    acceptable_tradeoffs: tuple[str, ...]
    request_specific_goals: tuple[str, ...]
    requested_beard_style: str | None = None
    requested_palette: str | None = None
    explicit_corrections: Mapping[str, Any] = field(default_factory=dict)
    unknown_goal_fields: tuple[str, ...] = ()
    conflicting_goal_fields: tuple[str, ...] = ()
    policy_blockers: tuple[str, ...] = ()
    source_trace: ResolutionTrace | None = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "explicit_corrections", _freeze_value(self.explicit_corrections))


def build_goal_evaluation_boundary(
    context_result: ContextBuildResult,
    *,
    requested_beard_style: str | None = None,
    requested_palette: str | None = None,
) -> GoalEvaluationBoundary:
    """Build a read-only `GoalEvaluationBoundary` from D1 `ContextBuildResult`.

    Preserves `None` (unknown/unset) vs `()` (explicitly cleared), provenance,
    explicit corrections, goal scope/status, and POL-15 restrictions without
    inventing missing goal fields or inferring goals from appearance/behavior.
    """
    ctx: DecisionContext = context_result.context
    trace: ResolutionTrace = context_result.trace
    goals_snap = ctx.goals
    raw_structured = goals_snap.structured_goals

    goal_ids = {g.goal_id for g in (raw_structured or ()) if g.goal_id}
    corrections = dict(ctx.evidence.explicit_corrections)
    goal_corrections: dict[str, Any] = {
        k: v
        for k, v in corrections.items()
        if "goal" in str(k).lower()
        or str(k) in {"appearance_goals", "structured_goals", "desired_changes", "preserve_characteristics"}
        or str(k) in goal_ids
    }

    entries: list[StructuredGoalEntry] = []
    active_entries: list[StructuredGoalEntry] = []
    inactive_entries: list[StructuredGoalEntry] = []

    if raw_structured:
        for g in raw_structured:
            status_norm = g.status.strip().lower() if isinstance(g.status, str) and g.status.strip() else None
            is_active = status_norm not in _INACTIVE_GOAL_STATUSES if status_norm else True
            has_corr = bool(
                goal_corrections
                and (
                    (g.goal_id and g.goal_id in goal_corrections)
                    or "structured_goals" in goal_corrections
                    or "goals" in goal_corrections
                )
            )
            entry = StructuredGoalEntry(
                goal_id=g.goal_id,
                category=g.category,
                scope=_goal_scope(g.category),
                target_subject=g.target_subject,
                desired_outcome=g.desired_outcome,
                desired_changes=g.desired_changes,
                preserve_characteristics=g.preserve_characteristics,
                acceptable_tradeoffs=g.acceptable_tradeoffs,
                priority=g.priority,
                status=g.status,
                is_active=is_active,
                target_date=g.target_date,
                success_criteria=g.success_criteria,
                source=g.source,
                created_at=g.created_at,
                updated_at=g.updated_at,
                has_explicit_correction=has_corr,
            )
            entries.append(entry)
            if is_active:
                active_entries.append(entry)
            else:
                inactive_entries.append(entry)

    desired_outcomes = tuple(
        e.desired_outcome.strip()
        for e in active_entries
        if isinstance(e.desired_outcome, str) and e.desired_outcome.strip()
    )
    desired_changes = tuple(
        e.desired_changes.strip()
        for e in active_entries
        if isinstance(e.desired_changes, str) and e.desired_changes.strip()
    )
    preserve_chars = tuple(
        e.preserve_characteristics.strip()
        for e in active_entries
        if isinstance(e.preserve_characteristics, str) and e.preserve_characteristics.strip()
    )
    tradeoffs = tuple(
        e.acceptable_tradeoffs.strip()
        for e in active_entries
        if isinstance(e.acceptable_tradeoffs, str) and e.acceptable_tradeoffs.strip()
    )

    goals_trace = trace.fields.get("goals")
    is_cleared = bool(
        (goals_trace is not None and goals_trace.is_explicitly_cleared)
        or raw_structured == ()
    )
    is_unknown = bool(
        goals_snap.appearance_goals is None
        and raw_structured is None
        and not is_cleared
    )

    request_goals: list[str] = []
    if ctx.request.dress_requirement_override:
        for req_item in ctx.request.dress_requirement_override:
            if isinstance(req_item, str) and req_item.strip():
                request_goals.append(f"dress_requirement_override:{req_item.strip()}")
    if ctx.request.occasion:
        request_goals.append(f"occasion:{ctx.request.occasion.strip()}")
    if ctx.request.activity:
        request_goals.append(f"activity:{ctx.request.activity.strip()}")
    if ctx.request.dated_event_type:
        request_goals.append(f"dated_event:{ctx.request.dated_event_type.strip()}")
    if isinstance(requested_beard_style, str) and requested_beard_style.strip():
        request_goals.append(f"requested_beard_style:{requested_beard_style.strip()}")
    if isinstance(requested_palette, str) and requested_palette.strip():
        request_goals.append(f"requested_palette:{requested_palette.strip()}")

    unknown_fields: list[str] = []
    if is_unknown:
        unknown_fields.append("goals")
    for e in active_entries:
        if not e.target_subject and not e.desired_outcome and not e.desired_changes:
            unknown_fields.append(f"goals.structured_goals[{e.goal_id or e.category}]")

    conflicting_fields: list[str] = [
        k for k, f in trace.fields.items() if f.has_conflict and "goal" in k.lower()
    ]

    policy_blockers: tuple[str, ...] = (
        ("POL-15",)
        if (goals_snap.appearance_goals is not None or bool(entries))
        else ()
    )

    return GoalEvaluationBoundary(
        owner=ctx.owner,
        request=ctx.request,
        appearance_goals=goals_snap.appearance_goals,
        structured_goals=tuple(entries),
        active_goals=tuple(active_entries),
        inactive_goals=tuple(inactive_entries),
        structured_goals_is_cleared=is_cleared,
        structured_goals_is_unknown=is_unknown,
        desired_outcomes=desired_outcomes,
        desired_changes=desired_changes,
        characteristics_to_preserve=preserve_chars,
        acceptable_tradeoffs=tradeoffs,
        request_specific_goals=tuple(request_goals),
        requested_beard_style=(
            requested_beard_style.strip()
            if isinstance(requested_beard_style, str) and requested_beard_style.strip()
            else None
        ),
        requested_palette=(
            requested_palette.strip()
            if isinstance(requested_palette, str) and requested_palette.strip()
            else None
        ),
        explicit_corrections=goal_corrections,
        unknown_goal_fields=tuple(unknown_fields),
        conflicting_goal_fields=tuple(conflicting_fields),
        policy_blockers=policy_blockers,
        source_trace=trace,
    )


# ---------------------------------------------------------------------------
# Candidate & Synthetic Specification Contracts (Sections 3-6)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class GoalCandidateContext:
    """Domain-agnostic candidate + D2/D3 evaluation outcomes for goal evaluation."""

    candidate_id: str | None = None
    candidate_kind: str | None = None
    look_id: str | None = None
    garment_category: str | None = None
    colors: tuple[str, ...] = ()
    color_families: tuple[str, ...] = ()
    materials: tuple[str, ...] = ()
    patterns: tuple[str, ...] = ()
    fits: tuple[str, ...] = ()
    silhouettes: tuple[str, ...] = ()
    aesthetics: tuple[str, ...] = ()
    occasions: tuple[str, ...] = ()
    maintenance_level: str | None = None
    preserved_characteristics: tuple[str, ...] = ()
    changed_characteristics: tuple[str, ...] = ()
    target_attributes: tuple[str, ...] = ()
    physical_feasibility_status: str | None = None
    physical_feasibility_blockers: tuple[str, ...] = ()
    aesthetic_compatibility_status: str | None = None
    practical_suitability_status: str | None = None
    practical_suitability_blockers: tuple[str, ...] = ()
    knowledge_eligibility_status: str | None = None
    knowledge_doc_refs: tuple[str, ...] = ()
    excluded_material_matches: tuple[str, ...] = ()
    requires_medical_or_optical: bool = False
    d2_domains_evaluated: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        object.__setattr__(self, "colors", _norm_tuple(self.colors))
        object.__setattr__(self, "color_families", _norm_tuple(self.color_families))
        object.__setattr__(self, "materials", _norm_tuple(self.materials))
        object.__setattr__(self, "patterns", _norm_tuple(self.patterns))
        object.__setattr__(self, "fits", _norm_tuple(self.fits))
        object.__setattr__(self, "silhouettes", _norm_tuple(self.silhouettes))
        object.__setattr__(self, "aesthetics", _norm_tuple(self.aesthetics))
        object.__setattr__(self, "occasions", _norm_tuple(self.occasions))
        object.__setattr__(
            self, "preserved_characteristics", _norm_tuple(self.preserved_characteristics)
        )
        object.__setattr__(
            self, "changed_characteristics", _norm_tuple(self.changed_characteristics)
        )
        object.__setattr__(self, "target_attributes", _norm_tuple(self.target_attributes))
        object.__setattr__(
            self, "excluded_material_matches", _norm_tuple(self.excluded_material_matches)
        )


@dataclass(frozen=True)
class SyntheticGoalEvaluationSpec:
    """Isolated synthetic fixture for verifying goal-to-candidate evaluation mechanics.

    Never classified as real authorized decision intelligence (`is_synthetic=True`,
    `internal_eligible=False`, `customer_eligible=False`).
    """

    spec_id: str
    goal_id: str | None = None
    aligned_candidate_ids: tuple[str, ...] = ()
    misaligned_candidate_ids: tuple[str, ...] = ()
    desired_change_attributes: tuple[str, ...] = ()
    incompatible_change_attributes: tuple[str, ...] = ()
    required_preserved_characteristics: tuple[str, ...] = ()
    violated_preserved_characteristics: tuple[str, ...] = ()
    acceptable_tradeoff_attributes: tuple[str, ...] = ()
    is_synthetic: bool = True

    def __post_init__(self) -> None:
        object.__setattr__(self, "is_synthetic", True)
        object.__setattr__(
            self, "desired_change_attributes", _norm_tuple(self.desired_change_attributes)
        )
        object.__setattr__(
            self,
            "incompatible_change_attributes",
            _norm_tuple(self.incompatible_change_attributes),
        )
        object.__setattr__(
            self,
            "required_preserved_characteristics",
            _norm_tuple(self.required_preserved_characteristics),
        )
        object.__setattr__(
            self,
            "violated_preserved_characteristics",
            _norm_tuple(self.violated_preserved_characteristics),
        )
        object.__setattr__(
            self,
            "acceptable_tradeoff_attributes",
            _norm_tuple(self.acceptable_tradeoff_attributes),
        )


@dataclass(frozen=True)
class GoalEvaluationResult:
    """Structured D4.2 Goal Intelligence evaluation output."""

    decision_task: str
    boundary: GoalEvaluationBoundary
    candidate: GoalCandidateContext | None
    is_synthetic: bool
    internal_eligible: bool
    customer_eligible: bool
    goal_alignment: DimensionEvaluation
    desired_change_alignment: DimensionEvaluation
    characteristics_to_preserve: DimensionEvaluation
    goal_conflicts: tuple[GoalConflict, ...]
    applicable_goal_ids: tuple[str, ...]
    consumed_personal_fields: tuple[str, ...]
    knowledge_doc_refs: tuple[str, ...]
    policy_blockers: tuple[str, ...]
    limitations: tuple[str, ...]


# ---------------------------------------------------------------------------
# Conflict Detection & Evaluation Helpers
# ---------------------------------------------------------------------------


def _applicable_goals(
    boundary: GoalEvaluationBoundary,
    candidate: GoalCandidateContext | None,
) -> tuple[StructuredGoalEntry, ...]:
    if not boundary.active_goals:
        return ()
    if candidate is None or not candidate.candidate_kind:
        return boundary.active_goals
    allowed = _CANDIDATE_KIND_TO_CATEGORIES.get(candidate.candidate_kind.lower())
    if not allowed:
        return boundary.active_goals
    return tuple(g for g in boundary.active_goals if g.category.lower() in allowed)


def _detect_goal_conflicts(
    boundary: GoalEvaluationBoundary,
    applicable_goals: Sequence[StructuredGoalEntry],
    candidate: GoalCandidateContext | None,
    excluded_materials: Sequence[str],
    synthetic_spec: SyntheticGoalEvaluationSpec | None,
) -> tuple[GoalConflict, ...]:
    conflicts: list[GoalConflict] = []

    # 1. Intra-goal and cross-goal desired_changes vs preserve_characteristics
    for g in applicable_goals:
        if g.desired_changes and g.preserve_characteristics:
            if _texts_conflict(g.desired_changes, g.preserve_characteristics):
                conflicts.append(
                    GoalConflict(
                        conflict_kind="change_vs_preservation",
                        goal_ids=(g.goal_id or g.category,),
                        description=(
                            f"Desired change ({g.desired_changes!r}) conflicts with "
                            f"preservation requirement ({g.preserve_characteristics!r})."
                        ),
                        policy_blocker="POL-15",
                    )
                )

    # 2. Multiple active goals competing on same category/target_subject
    for idx, g1 in enumerate(applicable_goals):
        for g2 in applicable_goals[idx + 1 :]:
            same_cat = g1.category == g2.category
            same_subj = (
                g1.target_subject is not None
                and g2.target_subject is not None
                and g1.target_subject == g2.target_subject
            )
            if same_cat and (same_subj or (g1.target_subject is None and g2.target_subject is None)):
                text_1 = " ".join(filter(None, (g1.desired_outcome, g1.desired_changes)))
                text_2 = " ".join(filter(None, (g2.desired_outcome, g2.desired_changes)))
                if _texts_conflict(text_1, text_2) or (
                    same_subj and text_1 and text_2 and _norm_text(text_1) != _norm_text(text_2)
                ):
                    conflicts.append(
                        GoalConflict(
                            conflict_kind="goal_vs_goal",
                            goal_ids=(g1.goal_id or g1.category, g2.goal_id or g2.category),
                            description=(
                                f"Competing active goals on {g1.category}"
                                f"/{g1.target_subject or 'general'} without precedence rule."
                            ),
                            policy_blocker="POL-15",
                        )
                    )
            if same_cat and g1.desired_changes and g2.preserve_characteristics:
                if _texts_conflict(g1.desired_changes, g2.preserve_characteristics):
                    conflicts.append(
                        GoalConflict(
                            conflict_kind="change_vs_preservation",
                            goal_ids=(g1.goal_id or g1.category, g2.goal_id or g2.category),
                            description=(
                                f"Goal {g1.goal_id or g1.category} desired change conflicts "
                                f"with goal {g2.goal_id or g2.category} preservation requirement."
                            ),
                            policy_blocker="POL-15",
                        )
                    )

    # 3. Goal vs explicit material exclusions
    excl_set = set(_norm_tuple(excluded_materials))
    if candidate is not None and candidate.excluded_material_matches:
        excl_set.update(candidate.excluded_material_matches)
    if excl_set and applicable_goals:
        for g in applicable_goals:
            goal_words = _words(
                " ".join(filter(None, (g.desired_outcome, g.desired_changes, boundary.appearance_goals)))
            )
            matched_excl = sorted(excl_set & goal_words)
            if matched_excl or (
                candidate is not None
                and candidate.excluded_material_matches
                and (
                    synthetic_spec is not None
                    and candidate.candidate_id in synthetic_spec.aligned_candidate_ids
                )
            ):
                conflicts.append(
                    GoalConflict(
                        conflict_kind="goal_vs_exclusion",
                        goal_ids=(g.goal_id or g.category,),
                        description=(
                            f"Goal conflicts with explicit material exclusion "
                            f"({', '.join(matched_excl or sorted(candidate.excluded_material_matches))})."
                        ),
                    )
                )

    # 4. Goal vs verified physical feasibility or policy blocker
    if candidate is not None and (applicable_goals or boundary.appearance_goals or synthetic_spec is not None):
        if candidate.physical_feasibility_status == SUPPORTED_INCOMPATIBLE:
            conflicts.append(
                GoalConflict(
                    conflict_kind="goal_vs_physical_feasibility",
                    goal_ids=tuple(g.goal_id or g.category for g in applicable_goals) or ("goal",),
                    description="Desired appearance or goal exceeds verified candidate physical feasibility.",
                )
            )
        elif candidate.requires_medical_or_optical or candidate.physical_feasibility_status == POLICY_BLOCKED:
            conflicts.append(
                GoalConflict(
                    conflict_kind="goal_vs_policy",
                    goal_ids=tuple(g.goal_id or g.category for g in applicable_goals) or ("goal",),
                    description="Goal cannot override medical/optical or unresolved policy restrictions.",
                    policy_blocker=(
                        candidate.physical_feasibility_blockers[0]
                        if candidate.physical_feasibility_blockers
                        else "POL-15"
                    ),
                )
            )

    return tuple(conflicts)


def _evaluate_goal_dimensions_synthetic(
    boundary: GoalEvaluationBoundary,
    applicable_goals: Sequence[StructuredGoalEntry],
    candidate: GoalCandidateContext | None,
    conflicts: Sequence[GoalConflict],
    spec: SyntheticGoalEvaluationSpec,
) -> tuple[DimensionEvaluation, DimensionEvaluation, DimensionEvaluation]:
    """Isolated synthetic goal-to-candidate evaluation (never real authorized intelligence)."""
    consumed: list[str] = []
    if boundary.appearance_goals is not None:
        consumed.append("goals.appearance_goals")
    if boundary.structured_goals:
        consumed.append("goals.structured_goals")

    has_unresolved_policy_conflict = any(
        c.conflict_kind in ("goal_vs_goal", "change_vs_preservation", "goal_vs_policy")
        for c in conflicts
    )
    if has_unresolved_policy_conflict:
        blockers = tuple(
            dict.fromkeys(c.policy_blocker for c in conflicts if c.policy_blocker)
        ) or ("POL-15",)
        reasons = tuple(c.description for c in conflicts)
        return (
            DimensionEvaluation(
                dimension="goal_alignment",
                status=POLICY_BLOCKED,
                rule_id=f"synthetic:{spec.spec_id}:conflict_policy_blocked",
                consumed_personal_fields=tuple(consumed),
                policy_blockers=blockers,
                evidence_notes=("synthetic_goal_evaluation_unresolvable_conflict",),
                reasons=reasons,
            ),
            DimensionEvaluation(
                dimension="desired_change_alignment",
                status=CONFLICTING_INFORMATION,
                rule_id=f"synthetic:{spec.spec_id}:change_conflict",
                consumed_personal_fields=("goals.structured_goals.desired_changes",),
                policy_blockers=blockers,
                reasons=reasons,
            ),
            DimensionEvaluation(
                dimension="characteristics_to_preserve",
                status=CONFLICTING_INFORMATION,
                rule_id=f"synthetic:{spec.spec_id}:preserve_conflict",
                consumed_personal_fields=("goals.structured_goals.preserve_characteristics",),
                policy_blockers=blockers,
                reasons=reasons,
            ),
        )

    if candidate is None:
        return (
            DimensionEvaluation(
                dimension="goal_alignment",
                status=UNKNOWN,
                rule_id=f"synthetic:{spec.spec_id}:missing_candidate",
                consumed_personal_fields=tuple(consumed),
                reasons=("no_candidate_provided_for_synthetic_goal_evaluation",),
            ),
            DimensionEvaluation(
                dimension="desired_change_alignment",
                status=NOT_EVALUATED,
                reasons=("no_candidate_provided",),
            ),
            DimensionEvaluation(
                dimension="characteristics_to_preserve",
                status=NOT_EVALUATED,
                reasons=("no_candidate_provided",),
            ),
        )

    # Physical feasibility & exclusion guardrails cannot be overridden by a goal
    if candidate.physical_feasibility_status == SUPPORTED_INCOMPATIBLE:
        goal_dim = DimensionEvaluation(
            dimension="goal_alignment",
            status=SUPPORTED_INCOMPATIBLE,
            rule_id=f"synthetic:{spec.spec_id}:exceeds_physical_feasibility",
            consumed_personal_fields=tuple(consumed),
            evidence_notes=("desired_appearance_exceeds_verified_feasibility",),
            reasons=("Candidate fails independent physical feasibility; goal cannot override.",),
        )
    elif candidate.knowledge_eligibility_status == INELIGIBLE_KNOWLEDGE:
        goal_dim = DimensionEvaluation(
            dimension="goal_alignment",
            status=INELIGIBLE_KNOWLEDGE,
            rule_id=f"synthetic:{spec.spec_id}:ineligible_knowledge",
            consumed_personal_fields=tuple(consumed),
            reasons=("Supporting knowledge is ineligible; goal alignment cannot be promoted.",),
        )
    elif candidate.candidate_id in spec.misaligned_candidate_ids:
        goal_dim = DimensionEvaluation(
            dimension="goal_alignment",
            status=SUPPORTED_INCOMPATIBLE,
            rule_id=f"synthetic:{spec.spec_id}:misaligned",
            consumed_personal_fields=tuple(consumed),
            reasons=(f"Candidate '{candidate.candidate_id}' does not align with synthetic goal.",),
        )
    elif candidate.candidate_id in spec.aligned_candidate_ids:
        if any(c.conflict_kind == "goal_vs_exclusion" for c in conflicts):
            goal_dim = DimensionEvaluation(
                dimension="goal_alignment",
                status=CONFLICTING_INFORMATION,
                rule_id=f"synthetic:{spec.spec_id}:exclusion_conflict",
                consumed_personal_fields=tuple(consumed),
                reasons=("Candidate aligns with synthetic goal but violates explicit material exclusion.",),
            )
        else:
            goal_dim = DimensionEvaluation(
                dimension="goal_alignment",
                status=SUPPORTED_COMPATIBLE,
                rule_id=f"synthetic:{spec.spec_id}:aligned",
                consumed_personal_fields=tuple(consumed),
                evidence_notes=tuple(candidate.knowledge_doc_refs),
                reasons=(f"Candidate '{candidate.candidate_id}' aligns with synthetic goal.",),
            )
    else:
        goal_dim = DimensionEvaluation(
            dimension="goal_alignment",
            status=UNKNOWN,
            rule_id=f"synthetic:{spec.spec_id}:unknown",
            consumed_personal_fields=tuple(consumed),
            reasons=("Insufficient candidate evidence to verify synthetic goal alignment.",),
        )

    # Desired change alignment
    cand_changes = set(candidate.changed_characteristics) | set(candidate.target_attributes)
    if spec.desired_change_attributes or spec.incompatible_change_attributes:
        if set(spec.incompatible_change_attributes) & cand_changes:
            desired_dim = DimensionEvaluation(
                dimension="desired_change_alignment",
                status=SUPPORTED_INCOMPATIBLE,
                rule_id=f"synthetic:{spec.spec_id}:desired_change_incompatible",
                consumed_personal_fields=("goals.structured_goals.desired_changes",),
                reasons=("Candidate contradicts requested desired changes.",),
            )
        elif spec.desired_change_attributes and set(spec.desired_change_attributes).issubset(cand_changes):
            desired_dim = DimensionEvaluation(
                dimension="desired_change_alignment",
                status=SUPPORTED_COMPATIBLE,
                rule_id=f"synthetic:{spec.spec_id}:desired_change_aligned",
                consumed_personal_fields=("goals.structured_goals.desired_changes",),
                reasons=("Candidate satisfies requested desired changes.",),
            )
        elif not cand_changes:
            desired_dim = DimensionEvaluation(
                dimension="desired_change_alignment",
                status=UNKNOWN,
                rule_id=f"synthetic:{spec.spec_id}:desired_change_unknown",
                consumed_personal_fields=("goals.structured_goals.desired_changes",),
                reasons=("Candidate lacks verified change characteristics.",),
            )
        else:
            desired_dim = DimensionEvaluation(
                dimension="desired_change_alignment",
                status=SUPPORTED_INCOMPATIBLE,
                rule_id=f"synthetic:{spec.spec_id}:desired_change_mismatch",
                consumed_personal_fields=("goals.structured_goals.desired_changes",),
                reasons=("Candidate does not provide all requested desired changes.",),
            )
    else:
        desired_dim = DimensionEvaluation(
            dimension="desired_change_alignment",
            status=NOT_EVALUATED,
            evidence_notes=("appearance_attribute_presence_never_interpreted_as_desired_change",),
            reasons=("no_desired_changes_declared",),
        )

    # Characteristics to preserve & acceptable trade-offs
    cand_preserved = set(candidate.preserved_characteristics)
    if spec.required_preserved_characteristics or spec.violated_preserved_characteristics:
        violated = set(spec.violated_preserved_characteristics)
        tradeoffs = set(spec.acceptable_tradeoff_attributes)
        if violated and not violated.issubset(tradeoffs):
            preserve_dim = DimensionEvaluation(
                dimension="characteristics_to_preserve",
                status=SUPPORTED_INCOMPATIBLE,
                rule_id=f"synthetic:{spec.spec_id}:preservation_violated",
                consumed_personal_fields=("goals.structured_goals.preserve_characteristics",),
                reasons=("Candidate violates required preservation characteristics.",),
            )
        elif violated and violated.issubset(tradeoffs) and set(spec.required_preserved_characteristics).issubset(cand_preserved):
            preserve_dim = DimensionEvaluation(
                dimension="characteristics_to_preserve",
                status=SUPPORTED_CONSTRAINT,
                rule_id=f"synthetic:{spec.spec_id}:acceptable_tradeoff_applied",
                consumed_personal_fields=(
                    "goals.structured_goals.preserve_characteristics",
                    "goals.structured_goals.acceptable_tradeoffs",
                ),
                reasons=("Core characteristics preserved; secondary difference covered by acceptable trade-off.",),
            )
        elif set(spec.required_preserved_characteristics).issubset(cand_preserved):
            preserve_dim = DimensionEvaluation(
                dimension="characteristics_to_preserve",
                status=SUPPORTED_COMPATIBLE,
                rule_id=f"synthetic:{spec.spec_id}:preserved",
                consumed_personal_fields=("goals.structured_goals.preserve_characteristics",),
                reasons=("Candidate preserves all requested characteristics.",),
            )
        else:
            preserve_dim = DimensionEvaluation(
                dimension="characteristics_to_preserve",
                status=UNKNOWN,
                rule_id=f"synthetic:{spec.spec_id}:preservation_unknown",
                consumed_personal_fields=("goals.structured_goals.preserve_characteristics",),
                reasons=("Candidate lacks verified preservation evidence.",),
            )
    else:
        preserve_dim = DimensionEvaluation(
            dimension="characteristics_to_preserve",
            status=NOT_EVALUATED,
            reasons=("no_characteristics_to_preserve_declared",),
        )

    return goal_dim, desired_dim, preserve_dim


def evaluate_goals(
    context_result: ContextBuildResult,
    candidate: GoalCandidateContext | None = None,
    *,
    boundary: GoalEvaluationBoundary | None = None,
    excluded_materials: Sequence[str] = (),
    requested_beard_style: str | None = None,
    requested_palette: str | None = None,
    synthetic_spec: SyntheticGoalEvaluationSpec | None = None,
    decision_task: str = "goal_evaluation",
) -> GoalEvaluationResult:
    """Evaluate D4.2 Goals and Desired Appearance Intelligence.

    In real mode (`synthetic_spec is None`), preserves POL-15 `POLICY_BLOCKED`
    for `appearance_goals` and `structured_goals` while projecting structured
    goal metadata, scope, corrections, clears, and conflicts cleanly.
    """
    resolved_boundary = (
        boundary
        if boundary is not None
        else build_goal_evaluation_boundary(
            context_result,
            requested_beard_style=requested_beard_style,
            requested_palette=requested_palette,
        )
    )

    applicable = _applicable_goals(resolved_boundary, candidate)
    conflicts = _detect_goal_conflicts(
        resolved_boundary,
        applicable,
        candidate,
        excluded_materials,
        synthetic_spec,
    )
    applicable_ids = tuple(g.goal_id or g.category for g in applicable)
    knowledge_refs = tuple(candidate.knowledge_doc_refs) if candidate is not None else ()

    if synthetic_spec is not None:
        goal_dim, desired_dim, preserve_dim = _evaluate_goal_dimensions_synthetic(
            resolved_boundary,
            applicable,
            candidate,
            conflicts,
            synthetic_spec,
        )
        all_blockers = tuple(
            dict.fromkeys(
                list(goal_dim.policy_blockers)
                + list(desired_dim.policy_blockers)
                + list(preserve_dim.policy_blockers)
            )
        )
        consumed = tuple(
            dict.fromkeys(
                list(goal_dim.consumed_personal_fields)
                + list(desired_dim.consumed_personal_fields)
                + list(preserve_dim.consumed_personal_fields)
            )
        )
        return GoalEvaluationResult(
            decision_task=decision_task,
            boundary=resolved_boundary,
            candidate=candidate,
            is_synthetic=True,
            internal_eligible=False,
            customer_eligible=False,
            goal_alignment=goal_dim,
            desired_change_alignment=desired_dim,
            characteristics_to_preserve=preserve_dim,
            goal_conflicts=conflicts,
            applicable_goal_ids=applicable_ids,
            consumed_personal_fields=consumed,
            knowledge_doc_refs=knowledge_refs,
            policy_blockers=all_blockers,
            limitations=(
                "synthetic_goal_evaluation_only",
                "POL-15_structured_goals_remain_blocked_in_production",
            ),
        )

    # Real mode: POL-15 enforcement
    has_app_goals = resolved_boundary.appearance_goals is not None
    has_struct_goals = bool(resolved_boundary.structured_goals)
    conflict_notes = tuple(c.description for c in conflicts)

    if has_app_goals or has_struct_goals:
        consumed_g: list[str] = []
        if has_app_goals:
            consumed_g.append("goals.appearance_goals")
        if has_struct_goals:
            consumed_g.append("goals.structured_goals")
        evidence_notes = [f"active_goals={len(resolved_boundary.active_goals)}"]
        if resolved_boundary.inactive_goals:
            evidence_notes.append(f"inactive_goals={len(resolved_boundary.inactive_goals)}")
        if resolved_boundary.explicit_corrections:
            evidence_notes.append("explicit_goal_corrections_present")
        if conflict_notes:
            evidence_notes.extend(conflict_notes)
        goal_dim = DimensionEvaluation(
            dimension="goal_alignment",
            status=POLICY_BLOCKED,
            consumed_personal_fields=tuple(consumed_g),
            policy_blockers=("POL-15",),
            evidence_notes=tuple(evidence_notes),
            reasons=("structured_and_appearance_goals_blocked_under_POL-15",) + conflict_notes,
        )
    elif resolved_boundary.structured_goals_is_cleared:
        goal_dim = DimensionEvaluation(
            dimension="goal_alignment",
            status=NOT_EVALUATED,
            evidence_notes=("structured_goals_explicitly_cleared",),
            reasons=("structured_goals_explicitly_cleared",),
        )
    else:
        goal_dim = DimensionEvaluation(
            dimension="goal_alignment",
            status=NOT_EVALUATED,
            reasons=("no_personal_goals_provided",),
        )

    # Desired change alignment
    has_desired_outcomes = bool(resolved_boundary.desired_outcomes)
    if resolved_boundary.desired_changes or has_desired_outcomes:
        desired_dim = DimensionEvaluation(
            dimension="desired_change_alignment",
            status=POLICY_BLOCKED,
            consumed_personal_fields=("goals.structured_goals.desired_changes",),
            policy_blockers=("POL-15",),
            evidence_notes=conflict_notes,
            reasons=("desired_changes_preserved_but_blocked_under_POL-15",) + conflict_notes,
        )
    else:
        desired_dim = DimensionEvaluation(
            dimension="desired_change_alignment",
            status=NOT_EVALUATED,
            evidence_notes=("appearance_attribute_presence_never_interpreted_as_desired_change",),
            reasons=("no_desired_changes_declared",),
        )

    # Characteristics to preserve & acceptable trade-offs
    if resolved_boundary.characteristics_to_preserve or resolved_boundary.acceptable_tradeoffs:
        consumed_p: list[str] = []
        if resolved_boundary.characteristics_to_preserve:
            consumed_p.append("goals.structured_goals.preserve_characteristics")
        if resolved_boundary.acceptable_tradeoffs:
            consumed_p.append("goals.structured_goals.acceptable_tradeoffs")
        preserve_dim = DimensionEvaluation(
            dimension="characteristics_to_preserve",
            status=POLICY_BLOCKED,
            consumed_personal_fields=tuple(consumed_p),
            policy_blockers=("POL-15",),
            evidence_notes=conflict_notes,
            reasons=("characteristics_to_preserve_blocked_under_POL-15",) + conflict_notes,
        )
    else:
        preserve_dim = DimensionEvaluation(
            dimension="characteristics_to_preserve",
            status=NOT_EVALUATED,
            reasons=("no_characteristics_to_preserve_declared",),
        )

    all_blockers = tuple(
        dict.fromkeys(
            list(goal_dim.policy_blockers)
            + list(desired_dim.policy_blockers)
            + list(preserve_dim.policy_blockers)
        )
    )
    consumed = tuple(
        dict.fromkeys(
            list(goal_dim.consumed_personal_fields)
            + list(desired_dim.consumed_personal_fields)
            + list(preserve_dim.consumed_personal_fields)
        )
    )
    return GoalEvaluationResult(
        decision_task=decision_task,
        boundary=resolved_boundary,
        candidate=candidate,
        is_synthetic=False,
        internal_eligible=not bool(all_blockers),
        customer_eligible=False,
        goal_alignment=goal_dim,
        desired_change_alignment=desired_dim,
        characteristics_to_preserve=preserve_dim,
        goal_conflicts=conflicts,
        applicable_goal_ids=applicable_ids,
        consumed_personal_fields=consumed,
        knowledge_doc_refs=knowledge_refs,
        policy_blockers=all_blockers,
        limitations=("POL-15_structured_goals_blocked",) if all_blockers else (),
    )
