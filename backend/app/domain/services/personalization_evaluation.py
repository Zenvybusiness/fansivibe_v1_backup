"""Shared Personalization Intelligence Foundation (Module 4 — D4.1).

Pure Python (BA-3: no FastAPI, no SQLAlchemy, no HTTP, no DB/file I/O,
no environment reads, no hidden wall-clock calls, and no imports from
`app.application` or `app.infrastructure`).

Design boundaries (D4.1):
- Reuses D1 `DecisionContext`, `ContextBuildResult`, `ResolutionTrace`,
  `LearningControls`, `ExplicitStylePreferences`, `StructuredGoalSnapshot`,
  `OwnerIsolationError`, and `personalization.build_wardrobe_affinity_context`.
- Reuses `DimensionEvaluation` and `VALID_DIMENSION_STATUSES` from
  `appearance_evaluation.py`.
- Preserves independent, non-scored evaluation dimensions:
  1. `explicit_preference_alignment`
  2. `goal_alignment`
  3. `desired_change_alignment`
  4. `characteristics_to_preserve`
  5. `exclusions_and_boundaries`
  6. `preference_conflicts`
  7. `practical_preference_alignment`
  8. `evidence_and_uncertainty`
  9. `behavioral_learning_applicability`
- Keeps separate: explicit wants, explicit dislikes/exclusions, inferred
  preferences, unknown fields, explicitly cleared fields, and policy-blocked
  fields.
- Never introduces an aggregate personalization score or new preference
  precedence/weighting rules.
- Preserves POL-15, POL-19, and POL-20 restrictions; never activates attribute
  history or customer-facing production gates.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime
from types import MappingProxyType
from typing import Any

from app.domain.behavioral_evidence import BehavioralEvidence
from app.domain.learning_controls import LearningControls
from app.domain.ports.repositories import (
    CatalogProductRecord,
    DiscoveryEventRecord,
    FeedbackEventRecord,
    SavedLookRecord,
    WardrobeItemRecord,
    WearEventRecord,
)
from app.domain.preference_suggestions import (
    DISMISSALS_KEY,
    REMOVALS_KEY,
    FavoriteTransition,
)
from app.domain.services.behavioral_evaluation import (
    BehavioralEvaluationResult,
    evaluate_behavioral_signals,
)
from app.domain.services.aesthetic_evaluation import (
    evaluate_aesthetic_preference_alignment,
    resolve_aesthetic_identities,
)
from app.domain.services.appearance_evaluation import (
    CONFLICTING_INFORMATION,
    DimensionEvaluation,
    GAP_MISSING_PERSONAL_INFO,
    INFORMATION_AVAILABLE,
    NOT_EVALUATED,
    POLICY_BLOCKED,
    SUPPORTED_COMPATIBLE,
    SUPPORTED_CONSTRAINT,
    SUPPORTED_FEASIBLE,
    SUPPORTED_INCOMPATIBLE,
    UNKNOWN,
)
from app.domain.services.color_evaluation import (
    evaluate_color_preference_alignment,
    resolve_color_identities,
)
from app.domain.services.context_builder import (
    ContextBuildResult,
    OwnerIsolationError,
    ResolutionTrace,
    SignalResolutionOutcome,
)
from app.domain.services.decision_context import (
    AttributeEvidenceSnapshot,
    DecisionContext,
    OwnerScope,
    RequestContext,
    StructuredGoalSnapshot,
    _freeze_value,
)
from app.domain.services.ffo_bridge import ProductFfoBridgeResult
from app.domain.services.goal_evaluation import (
    GoalCandidateContext,
    GoalConflict,
    GoalEvaluationResult,
    SyntheticGoalEvaluationSpec,
    evaluate_goals,
)
from app.domain.services.grooming_consumer import _BEARD_STYLE_LOOK_MAP
from app.domain.services.knowledge_resolver import KnowledgeResolutionResult
from app.domain.services.material_evaluation import (
    evaluate_material_practical_restrictions,
    evaluate_material_preference_alignment,
    resolve_material_composition,
    resolve_material_identities,
)
from app.domain.services.personalization import (
    WardrobeAffinityContext,
    build_wardrobe_affinity_context,
)
from app.domain.services.vibe_mapping import resolve_vibe_attributes


PERSONALIZATION_DIMENSIONS: tuple[str, ...] = (
    "explicit_preference_alignment",
    "goal_alignment",
    "desired_change_alignment",
    "characteristics_to_preserve",
    "exclusions_and_boundaries",
    "preference_conflicts",
    "practical_preference_alignment",
    "evidence_and_uncertainty",
    "behavioral_learning_applicability",
)


def _norm_token(value: object) -> str | None:
    if not isinstance(value, str):
        return None
    cleaned = " ".join(value.strip().lower().replace("-", " ").replace("_", " ").split())
    return cleaned or None


def _norm_raw(value: object) -> str | None:
    if not isinstance(value, str):
        return None
    cleaned = value.strip().lower()
    return cleaned or None


def _norm_tuple(values: Sequence[str] | None) -> tuple[str, ...]:
    if not values:
        return ()
    seen: set[str] = set()
    out: list[str] = []
    for v in values:
        nv = _norm_raw(v)
        if nv and nv not in seen:
            seen.add(nv)
            out.append(nv)
    return tuple(out)


def _norm_optional_group(values: tuple[str, ...] | None) -> tuple[str, ...] | None:
    """Preserve None (unset/unknown) vs () (explicitly cleared)."""
    if values is None:
        return None
    return _norm_tuple(values)


def _token_set(values: Sequence[str] | None) -> set[str]:
    out: set[str] = set()
    if not values:
        return out
    for v in values:
        raw = _norm_raw(v)
        tok = _norm_token(v)
        if raw:
            out.add(raw)
        if tok:
            out.add(tok)
    return out


def _validate_owner_records(
    owner: OwnerScope,
    *,
    wardrobe_items: Sequence[WardrobeItemRecord] | None = None,
    saved_look_records: Sequence[SavedLookRecord] | None = None,
) -> None:
    if wardrobe_items:
        if not owner.is_authenticated or not owner.owner_id:
            raise OwnerIsolationError(
                "Guest personalization evaluation cannot accept persisted wardrobe_items."
            )
        for item in wardrobe_items:
            uid = getattr(item, "user_id", None)
            if uid is not None and str(uid) != str(owner.owner_id):
                raise OwnerIsolationError(
                    f"WardrobeItemRecord owner {str(uid)!r} does not match OwnerScope {owner.owner_id!r}."
                )

    if saved_look_records:
        if not owner.is_authenticated or not owner.owner_id:
            raise OwnerIsolationError(
                "Guest personalization evaluation cannot accept persisted saved_look_records."
            )
        for rec in saved_look_records:
            uid = getattr(rec, "user_id", None)
            if uid is not None and str(uid) != str(owner.owner_id):
                raise OwnerIsolationError(
                    f"SavedLookRecord owner {str(uid)!r} does not match OwnerScope {owner.owner_id!r}."
                )


# ---------------------------------------------------------------------------
# Shared Personalization Input Boundary (Section 2)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class PersonalizationResolvedInputBoundary:
    """Read-only projection of resolved D1 personal context for personalization.

    Preserves `None` (unknown/unset) vs `()` (explicitly cleared), provenance,
    corrections, learning controls, and unresolved policy boundaries without
    inventing new personal fields.
    """

    owner: OwnerScope
    request: RequestContext
    source_trace: ResolutionTrace

    # Goals (Subject 2 — POL-15)
    appearance_goals: str | None
    structured_goals: tuple[StructuredGoalSnapshot, ...]
    structured_goals_is_cleared: bool
    desired_changes: tuple[str, ...]
    characteristics_to_preserve: tuple[str, ...]
    acceptable_tradeoffs: tuple[str, ...]

    # Explicit Preferences (Subject 3 — E5A + G4 + Legacy)
    # None = unset/unknown; () = explicitly cleared
    preferred_aesthetics: tuple[str, ...] | None
    disliked_aesthetics: tuple[str, ...] | None
    preferred_colors: tuple[str, ...] | None
    disliked_colors: tuple[str, ...] | None
    preferred_materials: tuple[str, ...] | None
    excluded_materials: tuple[str, ...] | None
    preferred_patterns: tuple[str, ...] | None
    disliked_patterns: tuple[str, ...] | None
    preferred_garment_categories: tuple[str, ...] | None
    excluded_garment_categories: tuple[str, ...] | None
    style_type: str | None
    preferred_fits: tuple[str, ...] | None
    preferred_occasions: tuple[str, ...] | None
    preferred_look_ids: frozenset[str]
    excluded_look_ids: frozenset[str]
    dislikes_note: str | None
    appearance_boundaries: str | None

    # Practical & Lifestyle (Subject 4)
    maintenance_preference: str | None
    practical_restrictions: str | None
    wardrobe_item_ids: tuple[str, ...]
    wardrobe_item_count: int | None
    weather_is_stale: bool

    # Evidence & Corrections (Subject 5)
    attribute_evidence: Mapping[str, AttributeEvidenceSnapshot]
    explicit_corrections: Mapping[str, Any]
    cleared_preference_fields: tuple[str, ...]
    unknown_personal_fields: tuple[str, ...]
    conflicting_personal_fields: tuple[str, ...]

    # Behavioral Learning & History (Subjects 6 & 7 — E7C / POL-20)
    learning_controls: LearningControls
    attribute_history_enabled: bool
    saved_look_ids: tuple[str, ...]
    eligible_saved_look_ids: tuple[str, ...]
    excluded_saved_look_ids: tuple[str, ...]
    favorite_product_ids: tuple[str, ...]
    eligible_feedback_signals: tuple[Mapping[str, Any], ...]
    excluded_feedback_signals: tuple[Mapping[str, Any], ...]
    signal_outcomes: tuple[SignalResolutionOutcome, ...]
    wardrobe_affinity: WardrobeAffinityContext
    preferred_fits_by_category: Mapping[str, str] | None = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "attribute_evidence", _freeze_value(self.attribute_evidence))
        object.__setattr__(self, "explicit_corrections", _freeze_value(self.explicit_corrections))
        object.__setattr__(
            self,
            "eligible_feedback_signals",
            tuple(_freeze_value(s) for s in self.eligible_feedback_signals),
        )
        object.__setattr__(
            self,
            "excluded_feedback_signals",
            tuple(_freeze_value(s) for s in self.excluded_feedback_signals),
        )


def build_personalization_input(
    context_result: ContextBuildResult,
    *,
    wardrobe_items: Sequence[WardrobeItemRecord] | None = None,
    saved_look_records: Sequence[SavedLookRecord] | None = None,
) -> PersonalizationResolvedInputBoundary:
    """Project resolved D1 `ContextBuildResult` into the shared personalization boundary."""
    ctx: DecisionContext = context_result.context
    trace: ResolutionTrace = context_result.trace
    owner = ctx.owner
    _validate_owner_records(
        owner,
        wardrobe_items=wardrobe_items,
        saved_look_records=saved_look_records,
    )

    prefs = ctx.preferences
    e5a = prefs.explicit_style_preferences
    learning = ctx.history_learning.learning_controls

    # Goals & desired changes (Subject 2)
    s_goals = ctx.goals.structured_goals or ()
    desired_changes = tuple(
        g.desired_changes.strip()
        for g in s_goals
        if isinstance(g.desired_changes, str) and g.desired_changes.strip()
    )
    preserve_chars = tuple(
        g.preserve_characteristics.strip()
        for g in s_goals
        if isinstance(g.preserve_characteristics, str) and g.preserve_characteristics.strip()
    )
    tradeoffs = tuple(
        g.acceptable_tradeoffs.strip()
        for g in s_goals
        if isinstance(g.acceptable_tradeoffs, str) and g.acceptable_tradeoffs.strip()
    )
    goals_trace = trace.fields.get("goals")
    structured_goals_cleared = bool(
        (goals_trace is not None and goals_trace.is_explicitly_cleared)
        or ctx.goals.structured_goals == ()
    )

    # Cleared, unknown, and conflicting fields from ResolutionTrace + E5A
    cleared: list[str] = []
    unknown: list[str] = []
    conflicting: list[str] = []

    e5a_groups = (
        ("preferred_aesthetics", e5a.preferred_aesthetics),
        ("disliked_aesthetics", e5a.disliked_aesthetics),
        ("preferred_colors", e5a.preferred_colors),
        ("disliked_colors", e5a.disliked_colors),
        ("preferred_materials", e5a.preferred_materials),
        ("excluded_materials", e5a.excluded_materials),
        ("preferred_patterns", prefs.preferred_patterns),
        ("disliked_patterns", prefs.disliked_patterns),
        ("preferred_garment_categories", prefs.preferred_garment_categories),
        ("excluded_garment_categories", prefs.excluded_garment_categories),
        ("preferred_fits", prefs.preferred_fits),
        ("preferred_occasions", prefs.preferred_occasions),
    )
    for field_name, group_val in e5a_groups:
        ft = trace.fields.get(field_name)
        if group_val == () or (ft is not None and ft.is_explicitly_cleared):
            if field_name not in cleared:
                cleared.append(field_name)
        elif group_val is None:
            unknown.append(field_name)

    for k, ft in trace.fields.items():
        if ft.is_explicitly_cleared and k not in cleared:
            cleared.append(k)
        if ft.has_conflict and k not in conflicting:
            conflicting.append(k)

    for k, ev in ctx.evidence.attribute_evidence.items():
        if ev.has_conflict and k not in conflicting:
            conflicting.append(k)

    weather_trace = trace.fields.get("request.weather")
    weather_is_stale = bool(weather_trace.is_stale) if weather_trace is not None else False

    # E7C Saved Looks & Wardrobe Affinity filtering
    raw_saved_ids = _norm_tuple(ctx.history_learning.saved_look_ids)
    eligible_saved: list[str] = []
    excluded_saved: list[str] = []

    if owner.is_authenticated:
        if saved_look_records is not None:
            seen_rec_ids: set[str] = set()
            for rec in saved_look_records:
                lid = _norm_raw(getattr(rec, "look_id", None) or getattr(rec, "id", None))
                if not lid or lid in seen_rec_ids:
                    continue
                seen_rec_ids.add(lid)
                stamp = getattr(rec, "saved_at", None) or getattr(rec, "created_at", None)
                if not learning.enabled:
                    excluded_saved.append(lid)
                elif learning.cutoff is not None:
                    if isinstance(stamp, datetime) and learning.allows(stamp):
                        eligible_saved.append(lid)
                    else:
                        excluded_saved.append(lid)
                else:
                    eligible_saved.append(lid)
        elif raw_saved_ids:
            # Undated saved_look_ids are excluded when cutoff is active or learning disabled
            if learning.allows_undated:
                eligible_saved.extend(raw_saved_ids)
            else:
                excluded_saved.extend(raw_saved_ids)
    else:
        excluded_saved.extend(raw_saved_ids)

    # Wardrobe affinity inferred signals: gated by owner auth + LearningControls.allows_undated
    if owner.is_authenticated and wardrobe_items:
        deduped_wardrobe: list[WardrobeItemRecord] = []
        seen_wids: set[str] = set()
        for witem in wardrobe_items:
            wid = _norm_raw(getattr(witem, "id", None))
            if wid and wid in seen_wids:
                continue
            if wid:
                seen_wids.add(wid)
            deduped_wardrobe.append(witem)
        wardrobe_affinity = build_wardrobe_affinity_context(
            deduped_wardrobe,
            include_inferred=learning.allows_undated,
        )
    else:
        wardrobe_affinity = WardrobeAffinityContext(has_wardrobe=False)

    return PersonalizationResolvedInputBoundary(
        owner=owner,
        request=ctx.request,
        source_trace=trace,
        appearance_goals=ctx.goals.appearance_goals,
        structured_goals=s_goals,
        structured_goals_is_cleared=structured_goals_cleared,
        desired_changes=desired_changes,
        characteristics_to_preserve=preserve_chars,
        acceptable_tradeoffs=tradeoffs,
        preferred_aesthetics=_norm_optional_group(e5a.preferred_aesthetics),
        disliked_aesthetics=_norm_optional_group(e5a.disliked_aesthetics),
        preferred_colors=_norm_optional_group(e5a.preferred_colors),
        disliked_colors=_norm_optional_group(e5a.disliked_colors),
        preferred_materials=_norm_optional_group(e5a.preferred_materials),
        excluded_materials=_norm_optional_group(e5a.excluded_materials),
        preferred_patterns=_norm_optional_group(prefs.preferred_patterns),
        disliked_patterns=_norm_optional_group(prefs.disliked_patterns),
        preferred_garment_categories=_norm_optional_group(prefs.preferred_garment_categories),
        excluded_garment_categories=_norm_optional_group(prefs.excluded_garment_categories),
        style_type=_norm_raw(prefs.style_type),
        preferred_fits=_norm_optional_group(prefs.preferred_fits),
        preferred_fits_by_category=getattr(prefs, "preferred_fits_by_category", None),
        preferred_occasions=_norm_optional_group(prefs.preferred_occasions),
        preferred_look_ids=frozenset(
            k for k in (_norm_raw(x) for x in prefs.preferred_look_ids) if k
        ),
        excluded_look_ids=frozenset(
            k for k in (_norm_raw(x) for x in prefs.excluded_look_ids) if k
        ),
        dislikes_note=prefs.dislikes_note,
        appearance_boundaries=prefs.appearance_boundaries,
        maintenance_preference=_norm_raw(ctx.lifestyle.maintenance_preference),
        practical_restrictions=ctx.lifestyle.practical_restrictions,
        wardrobe_item_ids=ctx.lifestyle.wardrobe_item_ids or (),
        wardrobe_item_count=ctx.lifestyle.wardrobe_item_count,
        weather_is_stale=weather_is_stale,
        attribute_evidence=ctx.evidence.attribute_evidence,
        explicit_corrections=ctx.evidence.explicit_corrections,
        cleared_preference_fields=tuple(cleared),
        unknown_personal_fields=tuple(unknown),
        conflicting_personal_fields=tuple(conflicting),
        learning_controls=learning,
        attribute_history_enabled=ctx.history_learning.attribute_history_enabled,
        saved_look_ids=raw_saved_ids,
        eligible_saved_look_ids=tuple(eligible_saved),
        excluded_saved_look_ids=tuple(excluded_saved),
        favorite_product_ids=(
            _norm_tuple(ctx.history_learning.favorite_product_ids)
            if owner.is_authenticated and learning.allows_undated
            else ()
        ),
        eligible_feedback_signals=trace.eligible_feedback_signals,
        excluded_feedback_signals=trace.excluded_feedback_signals,
        signal_outcomes=trace.signal_outcomes,
        wardrobe_affinity=wardrobe_affinity,
    )


# ---------------------------------------------------------------------------
# Candidate Input & Consumer Adapters
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class PersonalizationCandidateInput:
    """Domain-agnostic candidate representation for shared personalization evaluation."""

    candidate_id: str
    candidate_kind: str
    look_id: str | None = None
    look_ids: tuple[str, ...] = ()
    grooming_journey: str | None = None
    garment_category: str | None = None
    colors: tuple[str, ...] = ()
    color_families: tuple[str, ...] = ()
    materials: tuple[str, ...] = ()
    material_composition_verified: bool = True
    generic_associated_materials: tuple[str, ...] = ()
    patterns: tuple[str, ...] = ()
    fits: tuple[str, ...] = ()
    aesthetics: tuple[str, ...] = ()
    occasions: tuple[str, ...] = ()
    maintenance_level: str | None = None
    price: float | None = None
    currency: str | None = None
    requires_medical_or_optical: bool = False
    target_attributes: tuple[str, ...] = ()
    component_preference_statuses: tuple[str, ...] = ()
    aesthetic_characteristics_supported: bool | None = None
    outfit_aesthetic_compatible: bool | None = None
    composition_percentages: Mapping[str, float | int] | str | None = None
    is_partial_composition: bool = False
    verified_functional_features: Mapping[str, Any] = field(default_factory=dict)
    component_exclusion_statuses: tuple[str, ...] = ()
    component_materials_unverified: bool = False
    source_kind: str = "candidate"
    component_item_ids: tuple[str, ...] = ()
    budget_uncertainty_reason: str | None = None

    def __post_init__(self) -> None:
        all_looks: list[str] = []
        if self.look_id:
            nr = _norm_raw(self.look_id)
            if nr:
                all_looks.append(nr)
        for lid in self.look_ids:
            nr = _norm_raw(lid)
            if nr and nr not in all_looks:
                all_looks.append(nr)
        object.__setattr__(self, "look_ids", tuple(all_looks))
        object.__setattr__(self, "colors", _norm_tuple(self.colors))
        object.__setattr__(self, "color_families", _norm_tuple(self.color_families))
        object.__setattr__(self, "materials", _norm_tuple(self.materials))
        object.__setattr__(
            self, "generic_associated_materials", _norm_tuple(self.generic_associated_materials)
        )
        object.__setattr__(self, "patterns", _norm_tuple(self.patterns))
        object.__setattr__(self, "fits", _norm_tuple(self.fits))
        object.__setattr__(self, "aesthetics", _norm_tuple(self.aesthetics))
        object.__setattr__(self, "occasions", _norm_tuple(self.occasions))
        object.__setattr__(self, "target_attributes", _norm_tuple(self.target_attributes))
        object.__setattr__(
            self, "component_preference_statuses", tuple(self.component_preference_statuses)
        )
        object.__setattr__(
            self, "component_exclusion_statuses", tuple(self.component_exclusion_statuses)
        )
        object.__setattr__(
            self,
            "verified_functional_features",
            _freeze_value(self.verified_functional_features),
        )


@dataclass(frozen=True)
class StyleIdentityIntelligence:
    """Non-scored style identity vs aesthetic preference & compatibility summary (D4.3)."""

    explicit_style_type: str | None
    resolved_style_vibe: str | None
    preferred_aesthetics: tuple[str, ...] | None
    disliked_aesthetics: tuple[str, ...] | None
    inferred_style_signals: tuple[str, ...]
    candidate_aesthetic_labels: tuple[str, ...]
    candidate_resolved_aesthetic_ids: tuple[str, ...]
    candidate_non_exact_restricted: tuple[str, ...]
    candidate_aesthetic_characteristics_supported: bool | None
    candidate_outfit_aesthetic_compatible: bool | None
    style_identity_alignment: str
    limitations: tuple[str, ...] = ()


def build_personalization_candidate_from_fashion(
    candidate: Any,
    *,
    color_families: Sequence[str] = (),
    material_composition_verified: bool = True,
    generic_associated_materials: Sequence[str] = (),
    component_preference_statuses: Sequence[str] = (),
    aesthetic_characteristics_supported: bool | None = None,
    outfit_aesthetic_compatible: bool | None = None,
    composition_percentages: Mapping[str, float | int] | str | None = None,
    is_partial_composition: bool = False,
    verified_functional_features: Mapping[str, Any] | None = None,
    component_exclusion_statuses: Sequence[str] = (),
    component_materials_unverified: bool = False,
    source_kind: str | None = None,
    price: float | None = None,
    currency: str | None = None,
    budget_uncertainty_reason: str | None = None,
) -> PersonalizationCandidateInput:
    """Adapt a D3 `FashionCandidateInput` into `PersonalizationCandidateInput`."""
    colors: list[str] = []
    if getattr(candidate, "color", None):
        colors.append(candidate.color)
    colors.extend(getattr(candidate, "colors", ()) or ())
    if not colors:
        for comp in getattr(candidate, "outfit_components", ()) or ():
            if getattr(comp, "color", None):
                colors.append(comp.color)
            colors.extend(getattr(comp, "colors", ()) or ())

    materials: list[str] = []
    if getattr(candidate, "material", None):
        materials.append(candidate.material)
    if getattr(candidate, "upper_material", None):
        materials.append(candidate.upper_material)
    comp = getattr(candidate, "composition_percentages", None)
    if isinstance(comp, Mapping):
        materials.extend(str(k) for k in comp.keys())
    if not materials:
        for outfit_comp in getattr(candidate, "outfit_components", ()) or ():
            if getattr(outfit_comp, "material", None):
                materials.append(outfit_comp.material)
            if getattr(outfit_comp, "upper_material", None):
                materials.append(outfit_comp.upper_material)
            oc_pct = getattr(outfit_comp, "composition_percentages", None)
            if isinstance(oc_pct, Mapping):
                materials.extend(str(k) for k in oc_pct.keys())

    fits: list[str] = []
    for f_attr in ("fit", "silhouette", "top_fit", "bottom_silhouette"):
        val = getattr(candidate, f_attr, None)
        if val:
            fits.append(val)

    aesthetics: list[str] = []
    if getattr(candidate, "aesthetic", None):
        aesthetics.append(candidate.aesthetic)
    if not aesthetics:
        for outfit_comp in getattr(candidate, "outfit_components", ()) or ():
            oc_aes = getattr(outfit_comp, "aesthetic", None)
            if oc_aes and oc_aes not in aesthetics:
                aesthetics.append(oc_aes)

    occasions: list[str] = []
    for o_attr in ("formality", "use_case"):
        val = getattr(candidate, o_attr, None)
        if val:
            occasions.append(val)

    return PersonalizationCandidateInput(
        candidate_id=str(getattr(candidate, "candidate_id", "")),
        candidate_kind=str(getattr(candidate, "fashion_category", "fashion")),
        look_id=getattr(candidate, "operational_id", None),
        garment_category=getattr(candidate, "category", None) or getattr(candidate, "subcategory", None),
        colors=tuple(colors),
        color_families=tuple(color_families),
        materials=tuple(materials),
        material_composition_verified=material_composition_verified,
        generic_associated_materials=tuple(generic_associated_materials),
        patterns=(candidate.pattern,) if getattr(candidate, "pattern", None) else (),
        fits=tuple(fits),
        aesthetics=tuple(aesthetics),
        occasions=tuple(occasions),
        price=price if price is not None else getattr(candidate, "price", None),
        currency=currency if currency is not None else getattr(candidate, "currency", None),
        budget_uncertainty_reason=budget_uncertainty_reason,
        requires_medical_or_optical=bool(
            getattr(candidate, "requires_medical_support", False)
            or getattr(candidate, "requires_prescription_lens", False)
        ),
        component_preference_statuses=tuple(component_preference_statuses),
        component_item_ids=tuple(
            str(getattr(oc, "component_id"))
            for oc in (getattr(candidate, "outfit_components", ()) or ())
            if getattr(oc, "component_id", None)
        ),
        aesthetic_characteristics_supported=aesthetic_characteristics_supported,
        outfit_aesthetic_compatible=outfit_aesthetic_compatible,
        composition_percentages=(
            composition_percentages
            if composition_percentages is not None
            else getattr(candidate, "composition_percentages", None)
        ),
        is_partial_composition=is_partial_composition,
        verified_functional_features=(
            verified_functional_features
            if verified_functional_features is not None
            else (getattr(candidate, "verified_functional_features", None) or {})
        ),
        component_exclusion_statuses=tuple(component_exclusion_statuses),
        component_materials_unverified=component_materials_unverified,
        source_kind=source_kind or str(getattr(candidate, "source_kind", "candidate")),
    )


def build_personalization_candidate_from_product(
    product: CatalogProductRecord,
    ffo_bridge: ProductFfoBridgeResult | None = None,
) -> PersonalizationCandidateInput:
    """Adapt a `CatalogProductRecord` (and optional FFO bridge) for personalization."""
    colors: list[str] = [product.color] if product.color else []
    materials: list[str] = [product.material] if product.material else []
    aesthetics: list[str] = []
    patterns: list[str] = []
    fits: list[str] = [product.fit] if getattr(product, "fit", None) else []

    if ffo_bridge is not None:
        for c in ffo_bridge.concepts:
            if c.mapping_kind in ("exact", "equivalent"):
                if c.entity_kind == "color":
                    colors.append(c.canonical_id)
                elif c.entity_kind == "material":
                    materials.append(c.canonical_id)
                elif c.entity_kind == "aesthetic":
                    aesthetics.append(c.canonical_id)
                elif c.entity_kind == "pattern":
                    patterns.append(c.canonical_id)

    return PersonalizationCandidateInput(
        candidate_id=str(product.id),
        candidate_kind="product",
        garment_category=product.category,
        colors=tuple(colors),
        materials=tuple(materials),
        patterns=tuple(patterns),
        fits=tuple(fits),
        aesthetics=tuple(aesthetics),
        price=product.price,
        currency=product.currency,
    )


def build_personalization_candidate_from_wardrobe_item(
    item: WardrobeItemRecord,
) -> PersonalizationCandidateInput:
    """Adapt a `WardrobeItemRecord` for personalization."""
    return PersonalizationCandidateInput(
        candidate_id=str(item.id),
        candidate_kind="wardrobe_item",
        garment_category=item.category,
        colors=(item.color,) if item.color else (),
        materials=(item.material,) if item.material else (),
        fits=(item.fit,) if getattr(item, "fit", None) else (),
    )


def build_personalization_candidate_for_look(
    look_id: str,
    *,
    candidate_kind: str = "hairstyle",
    maintenance_level: str | None = None,
    occasions: Sequence[str] = (),
    aesthetics: Sequence[str] = (),
) -> PersonalizationCandidateInput:
    """Adapt a hairstyle, grooming, or feed look ID for personalization."""
    return PersonalizationCandidateInput(
        candidate_id=look_id,
        candidate_kind=candidate_kind,
        look_id=look_id,
        maintenance_level=maintenance_level,
        occasions=tuple(occasions),
        aesthetics=tuple(aesthetics),
    )


# ---------------------------------------------------------------------------
# Trace & Result Contracts (Section 3)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class PersonalizationEvaluationTrace:
    """Structured audit trace for D4.1 shared personalization evaluation."""

    decision_task: str
    owner_id: str | None
    is_authenticated: bool
    candidate_id: str | None
    candidate_kind: str | None
    consumed_personal_fields: tuple[str, ...]
    cleared_fields: tuple[str, ...]
    corrected_fields: tuple[str, ...]
    policy_blockers: tuple[str, ...]
    learning_enabled: bool
    learning_cutoff_active: bool
    attribute_history_enabled: bool
    limitations: tuple[str, ...]
    original_resolution_trace: ResolutionTrace


@dataclass(frozen=True)
class PreferenceConflictEntry:
    """Structured preference, boundary, goal, or practical conflict record (D4.4)."""

    conflict_kind: str
    source_a: str
    source_b: str
    evidence: tuple[str, ...] = ()
    policy_blocker: str | None = None


@dataclass(frozen=True)
class PersonalizationEvaluationResult:
    """Non-scored, dimension-separated shared personalization evaluation result."""

    decision_task: str
    personal_input: PersonalizationResolvedInputBoundary
    candidate: PersonalizationCandidateInput | None
    internal_eligible: bool
    customer_eligible: bool

    # 9 independent evaluation dimensions
    explicit_preference_alignment: DimensionEvaluation
    goal_alignment: DimensionEvaluation
    desired_change_alignment: DimensionEvaluation
    characteristics_to_preserve: DimensionEvaluation
    exclusions_and_boundaries: DimensionEvaluation
    preference_conflicts: DimensionEvaluation
    practical_preference_alignment: DimensionEvaluation
    evidence_and_uncertainty: DimensionEvaluation
    behavioral_learning_applicability: DimensionEvaluation

    # Separated views (explicit wants vs dislikes vs inferred vs unknown vs cleared vs blocked)
    explicit_wants: Mapping[str, Any]
    explicit_dislikes_and_exclusions: Mapping[str, Any]
    inferred_preferences: Mapping[str, Any]
    unknown_fields: tuple[str, ...]
    cleared_fields: tuple[str, ...]
    policy_blocked_fields: Mapping[str, tuple[str, ...]]
    trace: PersonalizationEvaluationTrace
    goal_evaluation: GoalEvaluationResult | None = None
    style_identity: StyleIdentityIntelligence | None = None
    preference_conflict_details: tuple[PreferenceConflictEntry, ...] = ()
    behavioral_evaluation: BehavioralEvaluationResult | None = None
    is_synthetic: bool = False

    def __post_init__(self) -> None:
        object.__setattr__(self, "explicit_wants", _freeze_value(self.explicit_wants))
        object.__setattr__(
            self,
            "explicit_dislikes_and_exclusions",
            _freeze_value(self.explicit_dislikes_and_exclusions),
        )
        object.__setattr__(
            self, "inferred_preferences", _freeze_value(self.inferred_preferences)
        )
        object.__setattr__(
            self, "policy_blocked_fields", _freeze_value(self.policy_blocked_fields)
        )

    def as_dimension_map(self) -> Mapping[str, DimensionEvaluation]:
        return MappingProxyType(
            {
                "explicit_preference_alignment": self.explicit_preference_alignment,
                "goal_alignment": self.goal_alignment,
                "desired_change_alignment": self.desired_change_alignment,
                "characteristics_to_preserve": self.characteristics_to_preserve,
                "exclusions_and_boundaries": self.exclusions_and_boundaries,
                "preference_conflicts": self.preference_conflicts,
                "practical_preference_alignment": self.practical_preference_alignment,
                "evidence_and_uncertainty": self.evidence_and_uncertainty,
                "behavioral_learning_applicability": self.behavioral_learning_applicability,
            }
        )


# ---------------------------------------------------------------------------
# Pure-Domain Personalization Evaluator (Sections 3, 4, 5, 6, 7)
# ---------------------------------------------------------------------------


def _add_unique(target: list[str], value: str) -> None:
    if value and value not in target:
        target.append(value)


def _resolve_exact_or_alias_tokens(
    raw_values: Sequence[str] | None,
    knowledge_result: KnowledgeResolutionResult | None,
    *,
    allowed_entity_kinds: frozenset[str],
) -> tuple[set[str], list[str], bool]:
    """Resolve exact/equivalent canonical IDs from eligible FFO knowledge.

    Never extends exclusions/dislikes to broader, narrower, or related concepts.
    Returns `(tokens, consumed_knowledge_fields, saw_non_exact_restricted)`.
    """
    tokens = _token_set(raw_values)
    consumed_kf: list[str] = []
    saw_non_exact = False
    if not raw_values or knowledge_result is None:
        return tokens, consumed_kf, saw_non_exact

    raw_norms = {_norm_token(v) for v in raw_values if _norm_token(v)} | {
        _norm_raw(v) for v in raw_values if _norm_raw(v)
    }
    for item in knowledge_result.items:
        if item.identity.entity_kind not in allowed_entity_kinds:
            continue
        req = _norm_token(item.requested_concept)
        req_raw = _norm_raw(item.requested_concept)
        cid_tok = _norm_token(item.identity.canonical_id)
        cid_raw = _norm_raw(item.identity.canonical_id)
        if not ({req, req_raw, cid_tok, cid_raw} & raw_norms):
            continue
        if not (item.eligibility.eligible and item.eligibility.internal_inspection_allowed):
            continue
        if item.identity.resolution_kind in ("exact", "equivalent"):
            if cid_tok:
                tokens.add(cid_tok)
            if cid_raw:
                tokens.add(cid_raw)
            if req:
                tokens.add(req)
            if req_raw:
                tokens.add(req_raw)
            if item.doc_id:
                _add_unique(consumed_kf, f"{item.doc_id}.name")
        elif item.identity.resolution_kind in ("broader", "narrower", "related"):
            saw_non_exact = True
    return tokens, consumed_kf, saw_non_exact


def _candidate_material_composition_state(
    candidate: PersonalizationCandidateInput,
    knowledge_result: KnowledgeResolutionResult | None,
):
    """Build D3.6 `MaterialCompositionState` for a `PersonalizationCandidateInput`."""
    cand_mats = candidate.materials if candidate.material_composition_verified else ()
    mat_idents = (
        resolve_material_identities(cand_mats, knowledge_result)
        if cand_mats
        else ()
    )
    generic_ffo = tuple((m, None) for m in candidate.generic_associated_materials)
    matched_items = tuple(knowledge_result.items) if knowledge_result is not None else ()
    return (
        mat_idents,
        resolve_material_composition(
            source_kind=candidate.source_kind,
            candidate_materials=cand_mats,
            composition_percentages=candidate.composition_percentages if candidate.material_composition_verified else None,
            inferred_materials=() if candidate.material_composition_verified else candidate.materials,
            generic_ffo_materials=generic_ffo,
            identities=mat_idents,
            matched_items=matched_items,
        ),
    )


def _evaluate_style_identity_and_aesthetics(
    personal: PersonalizationResolvedInputBoundary,
    candidate: PersonalizationCandidateInput | None,
    knowledge_result: KnowledgeResolutionResult | None,
    *,
    consumed: list[str],
    consumed_knowledge: list[str],
    pos_matches: list[str],
    dislike_matches: list[str],
    notes: list[str],
) -> StyleIdentityIntelligence:
    """Evaluate style identity vs aesthetic preferences and candidate compatibility (D4.3)."""
    vibe_attrs = resolve_vibe_attributes(personal.style_type)
    resolved_vibe = vibe_attrs.canonical_id if vibe_attrs is not None else None

    # Inferred style signals: only when authenticated and learning enabled;
    # never infer complete style identity from a single saved look, color, or garment.
    inferred_signals: list[str] = []
    if personal.owner.is_authenticated and personal.learning_controls.enabled:
        if len(personal.eligible_saved_look_ids) >= 2:
            inferred_signals.extend(
                f"saved_look:{lid}" for lid in personal.eligible_saved_look_ids
            )
        elif len(personal.eligible_saved_look_ids) == 1:
            _add_unique(notes, "single_saved_look_does_not_establish_style_identity")
        if personal.learning_controls.allows_undated and personal.wardrobe_affinity.has_wardrobe:
            for col in personal.wardrobe_affinity.frequent_colors:
                inferred_signals.append(f"wardrobe_color:{col}")

    limitations: list[str] = ["style_identity_not_inferred_from_single_signal"]
    if vibe_attrs is not None:
        limitations.append("operational_vibe_mapping_non_authoritative")

    if candidate is None:
        return StyleIdentityIntelligence(
            explicit_style_type=personal.style_type,
            resolved_style_vibe=resolved_vibe,
            preferred_aesthetics=personal.preferred_aesthetics,
            disliked_aesthetics=personal.disliked_aesthetics,
            inferred_style_signals=tuple(inferred_signals),
            candidate_aesthetic_labels=(),
            candidate_resolved_aesthetic_ids=(),
            candidate_non_exact_restricted=(),
            candidate_aesthetic_characteristics_supported=None,
            candidate_outfit_aesthetic_compatible=None,
            style_identity_alignment="unknown",
            limitations=tuple(limitations),
        )

    cand_labels = candidate.aesthetics
    identities = (
        resolve_aesthetic_identities(cand_labels, knowledge_result)
        if cand_labels
        else ()
    )
    resolved_ids = tuple(
        ident.canonical_id
        for ident in identities
        if ident.eligible and not ident.non_exact_restricted and ident.canonical_id
    )
    non_exact_restricted = tuple(
        ident.raw_label for ident in identities if ident.non_exact_restricted
    )
    for ident in identities:
        if ident.eligible and not ident.non_exact_restricted and ident.doc_id:
            _add_unique(consumed_knowledge, f"{ident.doc_id}.name")

    alignment_label = "unknown"
    if cand_labels:
        pref_aes = personal.preferred_aesthetics or ()
        dis_aes = personal.disliked_aesthetics or ()
        if personal.preferred_aesthetics is not None and personal.preferred_aesthetics != ():
            _add_unique(consumed, "preferences.explicit_style_preferences.preferred_aesthetics")
        if personal.disliked_aesthetics is not None and personal.disliked_aesthetics != ():
            _add_unique(consumed, "preferences.explicit_style_preferences.disliked_aesthetics")
        if personal.style_type:
            _add_unique(consumed, "preferences.style_type")

        aes_pref_dim = evaluate_aesthetic_preference_alignment(
            explicit_aesthetic=cand_labels[0] if len(cand_labels) == 1 else None,
            identity_evaluations=identities,
            preferred_aesthetics=pref_aes,
            disliked_aesthetics=dis_aes,
            style_type=personal.style_type,
            cleared_aesthetic_preferences=(
                personal.preferred_aesthetics == () and personal.disliked_aesthetics == ()
            ),
            learning_controls=personal.learning_controls,
            knowledge_result=knowledge_result,
        )

        # Check both disliked and preferred explicitly so conflicts are never masked
        cand_tokens = _token_set(cand_labels) | _token_set(resolved_ids)
        dis_tokens = _token_set(dis_aes)
        pref_tokens = _token_set(pref_aes)
        if knowledge_result is not None:
            for d_ident in resolve_aesthetic_identities(dis_aes, knowledge_result):
                if d_ident.eligible and not d_ident.non_exact_restricted and d_ident.canonical_id:
                    dis_tokens.add(d_ident.canonical_id)
                    tok = _norm_token(d_ident.canonical_id)
                    if tok:
                        dis_tokens.add(tok)
            for p_ident in resolve_aesthetic_identities(pref_aes, knowledge_result):
                if p_ident.eligible and not p_ident.non_exact_restricted and p_ident.canonical_id:
                    pref_tokens.add(p_ident.canonical_id)
                    tok = _norm_token(p_ident.canonical_id)
                    if tok:
                        pref_tokens.add(tok)

        # Filter out non-exact restricted candidate labels unless explicitly raw-matched
        if non_exact_restricted and not (cand_tokens & (pref_tokens | dis_tokens)):
            _add_unique(notes, "non_exact_aesthetic_identity_restricted")

        matched_dis = bool(cand_tokens & dis_tokens) or aes_pref_dim.status == SUPPORTED_INCOMPATIBLE
        matched_pref = bool(cand_tokens & pref_tokens) or (
            aes_pref_dim.status == SUPPORTED_COMPATIBLE
            and "candidate_aesthetic_matches_preferred" in aes_pref_dim.reasons
        )
        matched_style_type = bool(
            personal.style_type
            and (
                (_norm_token(personal.style_type) in cand_tokens)
                or (_norm_raw(personal.style_type) in cand_tokens)
                or (
                    aes_pref_dim.status == SUPPORTED_COMPATIBLE
                    and "candidate_aesthetic_matches_style_type" in aes_pref_dim.reasons
                )
            )
        )
        matched_vibe = bool(
            vibe_attrs is not None
            and not matched_style_type
            and (
                _norm_token(vibe_attrs.canonical_id) in cand_tokens
                or bool(_token_set(vibe_attrs.aesthetics) & cand_tokens)
            )
        )

        if matched_dis:
            _add_unique(dislike_matches, "disliked_aesthetic")
            alignment_label = "disliked"
        if matched_pref:
            _add_unique(pos_matches, "preferred_aesthetic")
            if not matched_dis:
                alignment_label = "exact_or_alias"
        elif matched_style_type:
            _add_unique(pos_matches, "style_type_aesthetic")
            if not matched_dis:
                alignment_label = "style_type_match"
        elif matched_vibe:
            _add_unique(pos_matches, "vibe_mapping_aesthetic")
            _add_unique(notes, "operational_vibe_mapping_non_authoritative")
            if not matched_dis:
                alignment_label = "vibe_mapping_non_authoritative"
        elif not matched_dis and (pref_aes or dis_aes or personal.style_type):
            alignment_label = "not_matched"

    if candidate.aesthetic_characteristics_supported is False:
        _add_unique(notes, "candidate_aesthetic_characteristics_unsupported")
    if candidate.outfit_aesthetic_compatible is False:
        _add_unique(notes, "preferred_aesthetic_does_not_establish_outfit_compatibility")

    return StyleIdentityIntelligence(
        explicit_style_type=personal.style_type,
        resolved_style_vibe=resolved_vibe,
        preferred_aesthetics=personal.preferred_aesthetics,
        disliked_aesthetics=personal.disliked_aesthetics,
        inferred_style_signals=tuple(inferred_signals),
        candidate_aesthetic_labels=cand_labels,
        candidate_resolved_aesthetic_ids=resolved_ids,
        candidate_non_exact_restricted=non_exact_restricted,
        candidate_aesthetic_characteristics_supported=candidate.aesthetic_characteristics_supported,
        candidate_outfit_aesthetic_compatible=candidate.outfit_aesthetic_compatible,
        style_identity_alignment=alignment_label,
        limitations=tuple(dict.fromkeys(limitations)),
    )


_MATERIAL_BEARING_CANDIDATE_KINDS = frozenset(
    {"garment", "footwear", "accessory", "material", "outfit", "product", "wardrobe_item", "fashion"}
)


def _evaluate_explicit_preferences(
    personal: PersonalizationResolvedInputBoundary,
    candidate: PersonalizationCandidateInput | None,
    *,
    knowledge_result: KnowledgeResolutionResult | None = None,
    requested_beard_style: str | None = None,
) -> tuple[
    DimensionEvaluation,
    list[str],
    list[str],
    list[str],
    StyleIdentityIntelligence,
    list[str],
    list[str],
    list[str],
]:
    """Evaluate explicit positive/negative preferences without inventing precedence.

    Returns:
        (dimension, positive_matches, exclusion_matches, dislike_matches,
         style_identity, excl_consumed_fields, excl_consumed_knowledge, excl_uncertain_notes)
    """
    consumed: list[str] = []
    consumed_knowledge: list[str] = []
    excl_consumed: list[str] = []
    excl_knowledge: list[str] = []
    excl_uncertain_notes: list[str] = []
    pos_matches: list[str] = []
    excl_matches: list[str] = []
    dislike_matches: list[str] = []
    notes: list[str] = []

    if candidate is None:
        style_id = _evaluate_style_identity_and_aesthetics(
            personal,
            None,
            knowledge_result,
            consumed=consumed,
            consumed_knowledge=consumed_knowledge,
            pos_matches=pos_matches,
            dislike_matches=dislike_matches,
            notes=notes,
        )
        return (
            DimensionEvaluation(
                dimension="explicit_preference_alignment",
                status=NOT_EVALUATED,
                reasons=("no_candidate_supplied_for_preference_comparison",),
            ),
            [],
            [],
            [],
            style_id,
            [],
            [],
            [],
        )

    # 1. Look IDs (hairstyle, beard, grooming, look_feed) & beard-journey isolation
    cand_looks = set(candidate.look_ids)
    if candidate.look_id:
        lid_raw = _norm_raw(candidate.look_id)
        if lid_raw:
            cand_looks.add(lid_raw)

    is_general_grooming = (
        candidate.candidate_kind == "grooming" or candidate.grooming_journey == "grooming"
    )
    is_beard_journey = (
        candidate.candidate_kind == "beard" or candidate.grooming_journey == "beard"
    )

    for lid in sorted(cand_looks):
        if lid in personal.preferred_look_ids:
            _add_unique(consumed, "preferences.preferred_look_ids")
            _add_unique(pos_matches, f"preferred_look:{lid}")
        if lid in personal.excluded_look_ids:
            _add_unique(consumed, "preferences.excluded_look_ids")
            _add_unique(excl_consumed, "preferences.excluded_look_ids")
            _add_unique(excl_matches, f"excluded_look:{lid}")

    if requested_beard_style:
        if is_general_grooming:
            _add_unique(notes, "general_grooming_isolated_from_beard_preferences")
        elif is_beard_journey and cand_looks:
            _add_unique(consumed, "request.requested_beard_style")
            req_norm = _norm_raw(requested_beard_style) or ""
            mapped_look = _BEARD_STYLE_LOOK_MAP.get(req_norm)
            if (mapped_look and mapped_look in cand_looks) or req_norm in cand_looks:
                _add_unique(pos_matches, "requested_beard_style_match")

    # 2. Colors (reusing D3.2 semantic color knowledge when available; exact vs broad family)
    cand_colors = _token_set(candidate.colors)
    cand_color_families = _token_set(candidate.color_families)
    if candidate.colors and knowledge_result is not None:
        pref_colors_seq = personal.preferred_colors or ()
        dis_colors_seq = personal.disliked_colors or ()
        if pref_colors_seq:
            _add_unique(consumed, "preferences.explicit_style_preferences.preferred_colors")
        if dis_colors_seq:
            _add_unique(consumed, "preferences.explicit_style_preferences.disliked_colors")
        if pref_colors_seq or dis_colors_seq:
            c_idents = resolve_color_identities(candidate.colors, knowledge_result)
            c_pref = evaluate_color_preference_alignment(
                c_idents,
                preferred_colors=pref_colors_seq,
                disliked_colors=dis_colors_seq,
                knowledge_result=knowledge_result,
                cleared_color_preferences=(
                    personal.preferred_colors == () and personal.disliked_colors == ()
                ),
            )
            for kf in c_pref.consumed_knowledge_fields:
                _add_unique(consumed_knowledge, kf)
            mk = c_pref.match_kind
            if mk in ("disliked_exact", "disliked_alias"):
                _add_unique(dislike_matches, f"{mk}_color")
                _add_unique(excl_consumed, "preferences.explicit_style_preferences.disliked_colors")
                for kf in c_pref.consumed_knowledge_fields:
                    _add_unique(excl_knowledge, kf)
            elif mk == "disliked_family":
                _add_unique(dislike_matches, "broad_family_disliked_color")
                _add_unique(excl_consumed, "preferences.explicit_style_preferences.disliked_colors")
                for kf in c_pref.consumed_knowledge_fields:
                    _add_unique(excl_knowledge, kf)
                _add_unique(notes, "broad_color_family_dislike")
            elif mk in ("exact", "alias"):
                _add_unique(pos_matches, f"{mk}_preferred_color")
            elif mk == "family":
                _add_unique(pos_matches, "broad_family_preferred_color")
                _add_unique(notes, "broad_color_family_match")
            elif mk == "conflict":
                _add_unique(pos_matches, "exact_preferred_color")
                _add_unique(dislike_matches, "broad_family_disliked_color")
                _add_unique(excl_consumed, "preferences.explicit_style_preferences.disliked_colors")
                for kf in c_pref.consumed_knowledge_fields:
                    _add_unique(excl_knowledge, kf)
                _add_unique(notes, "broad_color_family_dislike")
    elif cand_colors or cand_color_families:
        pref_colors = _token_set(personal.preferred_colors)
        dis_colors = _token_set(personal.disliked_colors)
        if pref_colors:
            _add_unique(consumed, "preferences.explicit_style_preferences.preferred_colors")
            if cand_colors & pref_colors:
                _add_unique(pos_matches, "exact_preferred_color")
            elif cand_color_families & pref_colors:
                _add_unique(pos_matches, "broad_family_preferred_color")
                _add_unique(notes, "broad_color_family_match")
        if dis_colors:
            _add_unique(consumed, "preferences.explicit_style_preferences.disliked_colors")
            if cand_colors & dis_colors:
                _add_unique(dislike_matches, "exact_disliked_color")
                _add_unique(excl_consumed, "preferences.explicit_style_preferences.disliked_colors")
            elif cand_color_families & dis_colors:
                _add_unique(dislike_matches, "broad_family_disliked_color")
                _add_unique(excl_consumed, "preferences.explicit_style_preferences.disliked_colors")
                _add_unique(notes, "broad_color_family_dislike")

    # 3. Materials (reuse D3.6 identity & composition; generic associations never prove composition)
    if candidate.generic_associated_materials or not candidate.material_composition_verified:
        _add_unique(notes, "generic_material_association_not_verified_composition")

    _, mat_comp_state = _candidate_material_composition_state(candidate, knowledge_result)
    for kf in mat_comp_state.consumed_knowledge_fields:
        _add_unique(consumed_knowledge, kf)

    pref_mats, pref_mat_kf, _ = _resolve_exact_or_alias_tokens(
        personal.preferred_materials,
        knowledge_result,
        allowed_entity_kinds=frozenset({"material", "textile"}),
    )
    excl_mats, excl_mat_kf, saw_non_exact_mat = _resolve_exact_or_alias_tokens(
        personal.excluded_materials,
        knowledge_result,
        allowed_entity_kinds=frozenset({"material", "textile"}),
    )
    for kf in (*pref_mat_kf, *excl_mat_kf):
        _add_unique(consumed_knowledge, kf)
    if saw_non_exact_mat:
        _add_unique(notes, "non_exact_material_exclusion_not_extended")

    if pref_mats:
        _add_unique(consumed, "preferences.explicit_style_preferences.preferred_materials")
    if excl_mats:
        _add_unique(consumed, "preferences.explicit_style_preferences.excluded_materials")
        _add_unique(excl_consumed, "preferences.explicit_style_preferences.excluded_materials")

    if pref_mats or excl_mats:
        mat_pref_dim, _ = evaluate_material_preference_alignment(
            dimension="explicit_preference_alignment",
            composition_state=mat_comp_state,
            preferred_materials=tuple(sorted(pref_mats)),
            excluded_materials=tuple(sorted(excl_mats)),
            cleared_material_preferences=(
                personal.preferred_materials == () and personal.excluded_materials == ()
            ),
            learning_controls=personal.learning_controls,
        )
        for kf in mat_pref_dim.consumed_knowledge_fields:
            _add_unique(consumed_knowledge, kf)
            if excl_mats:
                _add_unique(excl_knowledge, kf)
        if mat_pref_dim.status == CONFLICTING_INFORMATION:
            _add_unique(pos_matches, "preferred_material")
            _add_unique(excl_matches, "excluded_material")
            for kf in excl_mat_kf:
                _add_unique(excl_knowledge, kf)
        elif mat_pref_dim.status == SUPPORTED_INCOMPATIBLE:
            _add_unique(excl_matches, "excluded_material")
            for kf in excl_mat_kf:
                _add_unique(excl_knowledge, kf)
        elif mat_pref_dim.status == SUPPORTED_COMPATIBLE:
            _add_unique(pos_matches, "preferred_material")

    if excl_mats and "excluded_material" not in excl_matches:
        is_material_bearing = candidate.candidate_kind in _MATERIAL_BEARING_CANDIDATE_KINDS
        if is_material_bearing and (
            not mat_comp_state.verified_tokens
            or mat_comp_state.is_partial_composition
            or candidate.is_partial_composition
            or not candidate.material_composition_verified
            or candidate.component_materials_unverified
        ):
            if mat_comp_state.is_partial_composition or candidate.is_partial_composition:
                _add_unique(excl_uncertain_notes, "partial_composition_cannot_establish_absence_of_excluded_material")
            elif candidate.generic_associated_materials or mat_comp_state.generic_made_from_materials or mat_comp_state.generic_canonical_materials:
                _add_unique(excl_uncertain_notes, "generic_material_association_cannot_establish_exclusion_compliance")
            else:
                _add_unique(excl_uncertain_notes, "unknown_material_composition_cannot_establish_exclusion_compliance")

    # 4. Garment categories (G4; exact/equivalent alias only)
    cand_cat_seq = (candidate.garment_category,) if candidate.garment_category else ()
    cand_cats, cand_cat_kf, _ = _resolve_exact_or_alias_tokens(
        cand_cat_seq,
        knowledge_result,
        allowed_entity_kinds=frozenset({"garment", "garment_category", "footwear", "accessory"}),
    )
    for kf in cand_cat_kf:
        _add_unique(consumed_knowledge, kf)
    if cand_cats:
        pref_cats, pref_cat_kf, _ = _resolve_exact_or_alias_tokens(
            personal.preferred_garment_categories,
            knowledge_result,
            allowed_entity_kinds=frozenset({"garment", "garment_category", "footwear", "accessory"}),
        )
        excl_cats, excl_cat_kf, saw_non_exact_cat = _resolve_exact_or_alias_tokens(
            personal.excluded_garment_categories,
            knowledge_result,
            allowed_entity_kinds=frozenset({"garment", "garment_category", "footwear", "accessory"}),
        )
        for kf in (*pref_cat_kf, *excl_cat_kf):
            _add_unique(consumed_knowledge, kf)
        if saw_non_exact_cat:
            _add_unique(notes, "non_exact_category_exclusion_not_extended")
        if pref_cats:
            _add_unique(consumed, "preferences.preferred_garment_categories")
            if cand_cats & pref_cats:
                _add_unique(pos_matches, "preferred_garment_category")
        if excl_cats:
            _add_unique(consumed, "preferences.excluded_garment_categories")
            _add_unique(excl_consumed, "preferences.excluded_garment_categories")
            if cand_cats & excl_cats:
                _add_unique(excl_matches, "excluded_garment_category")
                for kf in (*cand_cat_kf, *excl_cat_kf):
                    _add_unique(excl_knowledge, kf)

    # 5. Patterns (G4; exact/equivalent alias only)
    cand_pats, cand_pat_kf, _ = _resolve_exact_or_alias_tokens(
        candidate.patterns,
        knowledge_result,
        allowed_entity_kinds=frozenset({"pattern"}),
    )
    for kf in cand_pat_kf:
        _add_unique(consumed_knowledge, kf)
    if cand_pats:
        pref_pats, pref_pat_kf, _ = _resolve_exact_or_alias_tokens(
            personal.preferred_patterns,
            knowledge_result,
            allowed_entity_kinds=frozenset({"pattern"}),
        )
        dis_pats, dis_pat_kf, saw_non_exact_pat = _resolve_exact_or_alias_tokens(
            personal.disliked_patterns,
            knowledge_result,
            allowed_entity_kinds=frozenset({"pattern"}),
        )
        for kf in (*pref_pat_kf, *dis_pat_kf):
            _add_unique(consumed_knowledge, kf)
        if saw_non_exact_pat:
            _add_unique(notes, "non_exact_pattern_dislike_not_extended")
        if pref_pats:
            _add_unique(consumed, "preferences.preferred_patterns")
            if cand_pats & pref_pats:
                _add_unique(pos_matches, "preferred_pattern")
        if dis_pats:
            _add_unique(consumed, "preferences.disliked_patterns")
            _add_unique(excl_consumed, "preferences.disliked_patterns")
            if cand_pats & dis_pats:
                _add_unique(dislike_matches, "disliked_pattern")
                for kf in (*cand_pat_kf, *dis_pat_kf):
                    _add_unique(excl_knowledge, kf)

    # 6. Fits (preferred fit never establishes physical fit)
    cand_fits = _token_set(candidate.fits)
    if cand_fits and personal.preferred_fits:
        _add_unique(consumed, "preferences.preferred_fits")
        if cand_fits & _token_set(personal.preferred_fits):
            _add_unique(pos_matches, "preferred_fit")
            _add_unique(notes, "preferred_fit_does_not_establish_physical_fit")
    if cand_fits and personal.preferred_fits_by_category and candidate.garment_category:
        cand_cat_key = _norm_raw(candidate.garment_category)
        cat_fit = personal.preferred_fits_by_category.get(cand_cat_key or "")
        if cat_fit:
            _add_unique(consumed, "preferences.preferred_fits_by_category")
            if _norm_token(cat_fit) in cand_fits or _norm_raw(cat_fit) in cand_fits:
                _add_unique(pos_matches, "preferred_fit_by_category")
                _add_unique(notes, "preferred_fit_does_not_establish_physical_fit")

    # 7. Aesthetics & Style Identity (D3.7 + vibe_mapping)
    prev_dis_count = len(dislike_matches)
    style_id = _evaluate_style_identity_and_aesthetics(
        personal,
        candidate,
        knowledge_result,
        consumed=consumed,
        consumed_knowledge=consumed_knowledge,
        pos_matches=pos_matches,
        dislike_matches=dislike_matches,
        notes=notes,
    )
    if len(dislike_matches) > prev_dis_count:
        _add_unique(excl_consumed, "preferences.explicit_style_preferences.disliked_aesthetics")

    # 8. Occasions
    cand_occ = _token_set(candidate.occasions)
    if cand_occ and personal.preferred_occasions:
        _add_unique(consumed, "preferences.preferred_occasions")
        if cand_occ & _token_set(personal.preferred_occasions):
            _add_unique(pos_matches, "preferred_occasion")

    # 9. Outfit multi-component guard: never infer complete outfit alignment from 1 preferred component
    comp_statuses = candidate.component_preference_statuses
    is_partial_outfit = bool(
        len(comp_statuses) > 1
        and any(s == SUPPORTED_COMPATIBLE for s in comp_statuses)
        and any(s == UNKNOWN for s in comp_statuses)
    )
    if SUPPORTED_INCOMPATIBLE in candidate.component_exclusion_statuses:
        _add_unique(excl_matches, "component_exclusion_triggered")
    if SUPPORTED_CONSTRAINT in candidate.component_exclusion_statuses:
        _add_unique(dislike_matches, "component_dislike_triggered")
    if candidate.component_materials_unverified and personal.excluded_materials and "excluded_material" not in excl_matches:
        _add_unique(excl_uncertain_notes, "component_material_composition_unverified_for_exclusion")

    has_negative = bool(excl_matches or dislike_matches)
    if pos_matches and has_negative:
        return (
            DimensionEvaluation(
                dimension="explicit_preference_alignment",
                status=CONFLICTING_INFORMATION,
                consumed_personal_fields=tuple(consumed),
                consumed_knowledge_fields=tuple(consumed_knowledge),
                evidence_notes=tuple(notes),
                reasons=tuple([*pos_matches, *excl_matches, *dislike_matches]),
            ),
            pos_matches,
            excl_matches,
            dislike_matches,
            style_id,
            excl_consumed,
            excl_knowledge,
            excl_uncertain_notes,
        )

    if excl_matches:
        return (
            DimensionEvaluation(
                dimension="explicit_preference_alignment",
                status=SUPPORTED_INCOMPATIBLE,
                consumed_personal_fields=tuple(consumed),
                consumed_knowledge_fields=tuple(consumed_knowledge),
                evidence_notes=tuple(notes),
                reasons=tuple(excl_matches),
            ),
            pos_matches,
            excl_matches,
            dislike_matches,
            style_id,
            excl_consumed,
            excl_knowledge,
            excl_uncertain_notes,
        )

    if dislike_matches:
        # POL-19: Dislikes are surfaced as SUPPORTED_CONSTRAINT, not hard production exclusions.
        return (
            DimensionEvaluation(
                dimension="explicit_preference_alignment",
                status=SUPPORTED_CONSTRAINT,
                consumed_personal_fields=tuple(consumed),
                consumed_knowledge_fields=tuple(consumed_knowledge),
                evidence_notes=("pol_19_dislike_not_hard_production_exclusion", *notes),
                reasons=tuple(dislike_matches),
            ),
            pos_matches,
            excl_matches,
            dislike_matches,
            style_id,
            excl_consumed,
            excl_knowledge,
            excl_uncertain_notes,
        )

    if is_partial_outfit and pos_matches:
        _add_unique(notes, "partial_component_preference_alignment_does_not_establish_complete_outfit_alignment")
        return (
            DimensionEvaluation(
                dimension="explicit_preference_alignment",
                status=INFORMATION_AVAILABLE,
                consumed_personal_fields=tuple(consumed),
                consumed_knowledge_fields=tuple(consumed_knowledge),
                evidence_notes=tuple(notes),
                reasons=("partial_component_preference_alignment_only", *pos_matches),
            ),
            pos_matches,
            excl_matches,
            dislike_matches,
            style_id,
            excl_consumed,
            excl_knowledge,
            excl_uncertain_notes,
        )

    if pos_matches:
        return (
            DimensionEvaluation(
                dimension="explicit_preference_alignment",
                status=SUPPORTED_COMPATIBLE,
                consumed_personal_fields=tuple(consumed),
                consumed_knowledge_fields=tuple(consumed_knowledge),
                evidence_notes=tuple(notes),
                reasons=tuple(pos_matches),
            ),
            pos_matches,
            excl_matches,
            dislike_matches,
            style_id,
            excl_consumed,
            excl_knowledge,
            excl_uncertain_notes,
        )

    if personal.cleared_preference_fields and not consumed:
        return (
            DimensionEvaluation(
                dimension="explicit_preference_alignment",
                status=NOT_EVALUATED,
                evidence_notes=("explicitly_cleared_preferences", *notes),
                reasons=("preferences_explicitly_cleared",),
            ),
            pos_matches,
            excl_matches,
            dislike_matches,
            style_id,
            excl_consumed,
            excl_knowledge,
            excl_uncertain_notes,
        )

    if consumed:
        return (
            DimensionEvaluation(
                dimension="explicit_preference_alignment",
                status=INFORMATION_AVAILABLE,
                consumed_personal_fields=tuple(consumed),
                consumed_knowledge_fields=tuple(consumed_knowledge),
                evidence_notes=tuple(notes),
                reasons=("preferences_present_no_direct_match",),
            ),
            pos_matches,
            excl_matches,
            dislike_matches,
            style_id,
            excl_consumed,
            excl_knowledge,
            excl_uncertain_notes,
        )

    return (
        DimensionEvaluation(
            dimension="explicit_preference_alignment",
            status=UNKNOWN,
            missing_personal_fields=("preferences",),
            evidence_notes=tuple(notes),
            reasons=(GAP_MISSING_PERSONAL_INFO,),
        ),
        pos_matches,
        excl_matches,
        dislike_matches,
        style_id,
        excl_consumed,
        excl_knowledge,
        excl_uncertain_notes,
    )


def _evaluate_goals_and_desired_changes(
    personal: PersonalizationResolvedInputBoundary,
) -> tuple[DimensionEvaluation, DimensionEvaluation, DimensionEvaluation]:
    """Evaluate goals, desired changes, and characteristics to preserve under POL-15."""
    has_app_goals = personal.appearance_goals is not None
    has_struct_goals = bool(personal.structured_goals)

    # 1. Goal alignment (POL-15)
    if has_app_goals or has_struct_goals:
        consumed_g: list[str] = []
        if has_app_goals:
            consumed_g.append("goals.appearance_goals")
        if has_struct_goals:
            consumed_g.append("goals.structured_goals")
        goal_dim = DimensionEvaluation(
            dimension="goal_alignment",
            status=POLICY_BLOCKED,
            consumed_personal_fields=tuple(consumed_g),
            policy_blockers=("POL-15",),
            reasons=("structured_and_appearance_goals_blocked_under_POL-15",),
        )
    elif personal.structured_goals_is_cleared:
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

    # 2. Desired change alignment (POL-15)
    has_desired_outcomes = any(
        bool(g.desired_outcome) for g in personal.structured_goals
    )
    if personal.desired_changes or has_desired_outcomes:
        desired_dim = DimensionEvaluation(
            dimension="desired_change_alignment",
            status=POLICY_BLOCKED,
            consumed_personal_fields=("goals.structured_goals.desired_changes",),
            policy_blockers=("POL-15",),
            reasons=("desired_changes_preserved_but_blocked_under_POL-15",),
        )
    else:
        desired_dim = DimensionEvaluation(
            dimension="desired_change_alignment",
            status=NOT_EVALUATED,
            evidence_notes=("appearance_attribute_presence_never_interpreted_as_desired_change",),
            reasons=("no_desired_changes_declared",),
        )

    # 3. Characteristics to preserve & acceptable trade-offs (POL-15)
    if personal.characteristics_to_preserve or personal.acceptable_tradeoffs:
        consumed_p: list[str] = []
        if personal.characteristics_to_preserve:
            consumed_p.append("goals.structured_goals.preserve_characteristics")
        if personal.acceptable_tradeoffs:
            consumed_p.append("goals.structured_goals.acceptable_tradeoffs")
        preserve_dim = DimensionEvaluation(
            dimension="characteristics_to_preserve",
            status=POLICY_BLOCKED,
            consumed_personal_fields=tuple(consumed_p),
            policy_blockers=("POL-15",),
            reasons=("characteristics_to_preserve_blocked_under_POL-15",),
        )
    else:
        preserve_dim = DimensionEvaluation(
            dimension="characteristics_to_preserve",
            status=NOT_EVALUATED,
            reasons=("no_characteristics_to_preserve_declared",),
        )

    return goal_dim, desired_dim, preserve_dim


def _evaluate_exclusions_and_boundaries(
    personal: PersonalizationResolvedInputBoundary,
    candidate: PersonalizationCandidateInput | None,
    excl_matches: Sequence[str],
    dislike_matches: Sequence[str],
    *,
    excl_consumed_fields: Sequence[str] = (),
    excl_consumed_knowledge: Sequence[str] = (),
    excl_uncertain_notes: Sequence[str] = (),
) -> DimensionEvaluation:
    """Evaluate exclusions, dislikes, and appearance boundaries (POL-19)."""
    consumed: list[str] = list(excl_consumed_fields)
    if personal.excluded_look_ids and "preferences.excluded_look_ids" not in consumed:
        consumed.append("preferences.excluded_look_ids")
    if personal.excluded_materials and "preferences.explicit_style_preferences.excluded_materials" not in consumed:
        consumed.append("preferences.explicit_style_preferences.excluded_materials")
    if personal.excluded_garment_categories and "preferences.excluded_garment_categories" not in consumed:
        consumed.append("preferences.excluded_garment_categories")
    if personal.disliked_colors and "preferences.explicit_style_preferences.disliked_colors" not in consumed:
        consumed.append("preferences.explicit_style_preferences.disliked_colors")
    if personal.disliked_aesthetics and "preferences.explicit_style_preferences.disliked_aesthetics" not in consumed:
        consumed.append("preferences.explicit_style_preferences.disliked_aesthetics")
    if personal.disliked_patterns and "preferences.disliked_patterns" not in consumed:
        consumed.append("preferences.disliked_patterns")
    if personal.dislikes_note and "preferences.dislikes" not in consumed:
        consumed.append("preferences.dislikes")

    if personal.appearance_boundaries is not None:
        boundary_consumed = ["preferences.appearance_boundaries", *consumed]
        boundary_reasons = ["appearance_boundaries_blocked_under_POL-19", *excl_matches, *dislike_matches]
        return DimensionEvaluation(
            dimension="exclusions_and_boundaries",
            status=POLICY_BLOCKED,
            consumed_personal_fields=tuple(dict.fromkeys(boundary_consumed)),
            consumed_knowledge_fields=tuple(excl_consumed_knowledge),
            policy_blockers=("POL-19",),
            evidence_notes=("authoritative_appearance_boundary_enforcement_blocked_under_POL-19",),
            reasons=tuple(dict.fromkeys(boundary_reasons)),
        )

    if excl_matches:
        return DimensionEvaluation(
            dimension="exclusions_and_boundaries",
            status=SUPPORTED_INCOMPATIBLE,
            consumed_personal_fields=tuple(consumed),
            consumed_knowledge_fields=tuple(excl_consumed_knowledge),
            evidence_notes=tuple(excl_uncertain_notes),
            reasons=tuple(excl_matches),
        )

    if excl_uncertain_notes:
        return DimensionEvaluation(
            dimension="exclusions_and_boundaries",
            status=UNKNOWN,
            consumed_personal_fields=tuple(consumed),
            consumed_knowledge_fields=tuple(excl_consumed_knowledge),
            missing_candidate_fields=("material_composition",),
            evidence_notes=tuple(excl_uncertain_notes),
            reasons=("material_exclusion_compliance_unverified",),
        )

    if dislike_matches:
        return DimensionEvaluation(
            dimension="exclusions_and_boundaries",
            status=SUPPORTED_CONSTRAINT,
            consumed_personal_fields=tuple(consumed),
            consumed_knowledge_fields=tuple(excl_consumed_knowledge),
            evidence_notes=("pol_19_dislike_not_hard_production_exclusion",),
            reasons=tuple(dislike_matches),
        )

    if candidate is not None and candidate.component_materials_unverified and personal.excluded_materials:
        return DimensionEvaluation(
            dimension="exclusions_and_boundaries",
            status=UNKNOWN,
            consumed_personal_fields=tuple(consumed),
            missing_candidate_fields=("material_composition",),
            evidence_notes=("component_material_composition_unverified_for_exclusion",),
            reasons=("material_exclusion_compliance_unverified",),
        )

    has_any_boundary = bool(
        personal.excluded_look_ids
        or personal.excluded_materials
        or personal.excluded_garment_categories
        or personal.disliked_colors
        or personal.disliked_aesthetics
        or personal.disliked_patterns
        or personal.dislikes_note
    )
    if has_any_boundary:
        return DimensionEvaluation(
            dimension="exclusions_and_boundaries",
            status=INFORMATION_AVAILABLE,
            consumed_personal_fields=tuple(consumed),
            consumed_knowledge_fields=tuple(excl_consumed_knowledge),
            reasons=("exclusions_or_dislikes_present_none_triggered",),
        )

    return DimensionEvaluation(
        dimension="exclusions_and_boundaries",
        status=NOT_EVALUATED,
        reasons=("no_exclusions_or_boundaries_declared",),
    )


def _evaluate_practical_preferences(
    personal: PersonalizationResolvedInputBoundary,
    candidate: PersonalizationCandidateInput | None,
    *,
    knowledge_result: KnowledgeResolutionResult | None = None,
) -> tuple[DimensionEvaluation, bool]:
    """Evaluate practical restrictions, maintenance, budget, and request context.

    Returns:
        (dimension, has_practical_incompatibility)
    """
    consumed: list[str] = []
    consumed_knowledge: list[str] = []
    reasons: list[str] = []
    notes: list[str] = []
    incompatible = False
    unknown_practical = False
    unknown_currency = False
    mat_prac_dim: DimensionEvaluation | None = None

    if personal.practical_restrictions:
        consumed.append("lifestyle.practical_restrictions")
        if candidate is not None:
            _, mat_comp_state = _candidate_material_composition_state(candidate, knowledge_result)
            mat_prac_dim, _ = evaluate_material_practical_restrictions(
                dimension="practical_preference_alignment",
                composition_state=mat_comp_state,
                practical_restrictions=personal.practical_restrictions,
                verified_functional_features=candidate.verified_functional_features,
            )
            if mat_prac_dim is not None:
                for kf in mat_prac_dim.consumed_knowledge_fields:
                    _add_unique(consumed_knowledge, kf)
                for n in mat_prac_dim.evidence_notes:
                    _add_unique(notes, n)
                for r in mat_prac_dim.reasons:
                    _add_unique(reasons, r)
                if mat_prac_dim.status == POLICY_BLOCKED:
                    return (
                        DimensionEvaluation(
                            dimension="practical_preference_alignment",
                            status=POLICY_BLOCKED,
                            consumed_personal_fields=tuple(dict.fromkeys([*consumed, *mat_prac_dim.consumed_personal_fields])),
                            consumed_knowledge_fields=tuple(consumed_knowledge),
                            policy_blockers=mat_prac_dim.policy_blockers,
                            evidence_notes=tuple(notes),
                            reasons=tuple(reasons),
                        ),
                        True,
                    )
                if mat_prac_dim.status == SUPPORTED_INCOMPATIBLE:
                    incompatible = True
                elif mat_prac_dim.status == UNKNOWN:
                    unknown_practical = True
            else:
                reasons.append("practical_restrictions_present")
        else:
            reasons.append("practical_restrictions_present")

    if personal.maintenance_preference:
        consumed.append("lifestyle.maintenance_preference")
        if (
            candidate is not None
            and candidate.maintenance_level
            and personal.maintenance_preference == "low"
            and candidate.maintenance_level == "high"
        ):
            incompatible = True
            reasons.append("high_maintenance_conflicts_with_low_maintenance_preference")

    if personal.request.request_budget_cap is not None:
        consumed.append("request.request_budget_cap")
        if candidate is not None and candidate.budget_uncertainty_reason:
            unknown_currency = True
            reasons.append(candidate.budget_uncertainty_reason)
        elif candidate is not None and candidate.price is not None:
            req_cur = (personal.request.request_budget_currency or "").strip().upper()
            cand_cur = (candidate.currency or "").strip().upper()
            if req_cur and cand_cur and req_cur != cand_cur:
                unknown_currency = True
                reasons.append("request_budget_currency_mismatch")
            elif candidate.price > personal.request.request_budget_cap:
                incompatible = True
                reasons.append("candidate_price_exceeds_request_budget_cap")
            else:
                reasons.append("candidate_price_within_request_budget_cap")

    if personal.request.occasion or personal.request.dated_event_type:
        consumed.append("request.occasion")

    if candidate is not None and candidate.requires_medical_or_optical:
        return (
            DimensionEvaluation(
                dimension="practical_preference_alignment",
                status=POLICY_BLOCKED,
                consumed_personal_fields=tuple(consumed),
                consumed_knowledge_fields=tuple(consumed_knowledge),
                policy_blockers=("APP-08", "POL-14"),
                reasons=("medical_or_optical_suitability_out_of_scope",),
            ),
            True,
        )

    if incompatible:
        return (
            DimensionEvaluation(
                dimension="practical_preference_alignment",
                status=SUPPORTED_INCOMPATIBLE,
                consumed_personal_fields=tuple(consumed),
                consumed_knowledge_fields=tuple(consumed_knowledge),
                evidence_notes=tuple(notes),
                reasons=tuple(reasons),
            ),
            True,
        )

    if unknown_practical or unknown_currency:
        return (
            DimensionEvaluation(
                dimension="practical_preference_alignment",
                status=UNKNOWN,
                consumed_personal_fields=tuple(consumed),
                consumed_knowledge_fields=tuple(consumed_knowledge),
                missing_candidate_fields=mat_prac_dim.missing_candidate_fields if mat_prac_dim is not None else (),
                evidence_notes=tuple(notes),
                reasons=tuple(reasons),
            ),
            False,
        )

    if personal.request.request_budget_cap is not None and candidate is not None and candidate.price is not None:
        return (
            DimensionEvaluation(
                dimension="practical_preference_alignment",
                status=SUPPORTED_FEASIBLE,
                consumed_personal_fields=tuple(consumed),
                consumed_knowledge_fields=tuple(consumed_knowledge),
                evidence_notes=tuple(notes),
                reasons=tuple(reasons),
            ),
            False,
        )

    if consumed:
        return (
            DimensionEvaluation(
                dimension="practical_preference_alignment",
                status=INFORMATION_AVAILABLE,
                consumed_personal_fields=tuple(consumed),
                consumed_knowledge_fields=tuple(consumed_knowledge),
                evidence_notes=tuple(notes),
                reasons=tuple(reasons) or ("practical_context_available",),
            ),
            False,
        )

    return (
        DimensionEvaluation(
            dimension="practical_preference_alignment",
            status=NOT_EVALUATED,
            reasons=("no_practical_constraints_provided",),
        ),
        False,
    )


def _evaluate_preference_conflicts(
    personal: PersonalizationResolvedInputBoundary,
    candidate: PersonalizationCandidateInput | None,
    pos_matches: Sequence[str],
    excl_matches: Sequence[str],
    dislike_matches: Sequence[str],
    has_practical_incompatibility: bool,
    goal_conflicts: Sequence[GoalConflict] = (),
    *,
    knowledge_result: KnowledgeResolutionResult | None = None,
    behavioral_result: BehavioralEvaluationResult | None = None,
) -> tuple[DimensionEvaluation, tuple[PreferenceConflictEntry, ...]]:
    """Detect conflicts between positive, negative, inferred, goal, and practical constraints."""
    conflicts: list[str] = []
    details: list[PreferenceConflictEntry] = []
    consumed: list[str] = []
    consumed_knowledge: list[str] = []
    blockers: list[str] = []

    def _record_conflict(
        kind: str,
        source_a: str,
        source_b: str,
        evidence: Sequence[str] = (),
        policy_blocker: str | None = None,
    ) -> None:
        _add_unique(conflicts, kind)
        entry = PreferenceConflictEntry(
            conflict_kind=kind,
            source_a=source_a,
            source_b=source_b,
            evidence=tuple(evidence),
            policy_blocker=policy_blocker,
        )
        if entry not in details:
            details.append(entry)
        if policy_blocker:
            _add_unique(blockers, policy_blocker)

    # 1. Intrinsic profile-level positive vs negative conflicts (never invent precedence)
    intrinsic_pairs: tuple[tuple[str, str, str, tuple[str, ...] | None, tuple[str, ...] | None, frozenset[str]], ...] = (
        (
            "preferred_vs_disliked_color",
            "preferences.explicit_style_preferences.preferred_colors",
            "preferences.explicit_style_preferences.disliked_colors",
            personal.preferred_colors,
            personal.disliked_colors,
            frozenset({"color"}),
        ),
        (
            "preferred_vs_excluded_material",
            "preferences.explicit_style_preferences.preferred_materials",
            "preferences.explicit_style_preferences.excluded_materials",
            personal.preferred_materials,
            personal.excluded_materials,
            frozenset({"material", "textile"}),
        ),
        (
            "preferred_vs_excluded_garment_category",
            "preferences.preferred_garment_categories",
            "preferences.excluded_garment_categories",
            personal.preferred_garment_categories,
            personal.excluded_garment_categories,
            frozenset({"garment", "garment_category", "footwear", "accessory"}),
        ),
        (
            "preferred_vs_disliked_pattern",
            "preferences.preferred_patterns",
            "preferences.disliked_patterns",
            personal.preferred_patterns,
            personal.disliked_patterns,
            frozenset({"pattern"}),
        ),
        (
            "preferred_vs_disliked_aesthetic",
            "preferences.explicit_style_preferences.preferred_aesthetics",
            "preferences.explicit_style_preferences.disliked_aesthetics",
            personal.preferred_aesthetics,
            personal.disliked_aesthetics,
            frozenset({"aesthetic"}),
        ),
    )
    for kind, src_a, src_b, pos_vals, neg_vals, entity_kinds in intrinsic_pairs:
        if not (pos_vals and neg_vals):
            continue
        pos_toks, pos_kf, _ = _resolve_exact_or_alias_tokens(
            pos_vals, knowledge_result, allowed_entity_kinds=entity_kinds
        )
        neg_toks, neg_kf, _ = _resolve_exact_or_alias_tokens(
            neg_vals, knowledge_result, allowed_entity_kinds=entity_kinds
        )
        overlap = sorted(pos_toks & neg_toks)
        if overlap:
            _add_unique(consumed, src_a)
            _add_unique(consumed, src_b)
            for kf in (*pos_kf, *neg_kf):
                _add_unique(consumed_knowledge, kf)
            _record_conflict(kind, src_a, src_b, overlap)

    # Exact vs broader semantic family color conflict (e.g. navy preferred vs blue disliked)
    if personal.preferred_colors and personal.disliked_colors and knowledge_result is not None:
        pref_c_idents = resolve_color_identities(personal.preferred_colors, knowledge_result)
        dis_c_idents = resolve_color_identities(personal.disliked_colors, knowledge_result)
        pref_families = {
            _norm_token(ci.semantic_family)
            for ci in pref_c_idents
            if ci.eligible and ci.semantic_family
        }
        dis_families = {
            _norm_token(ci.semantic_family)
            for ci in dis_c_idents
            if ci.eligible and ci.semantic_family
        }
        dis_raw = _token_set(personal.disliked_colors)
        pref_raw = _token_set(personal.preferred_colors)
        fam_overlap = sorted((pref_families & dis_raw) | (dis_families & pref_raw))
        if fam_overlap:
            _add_unique(consumed, "preferences.explicit_style_preferences.preferred_colors")
            _add_unique(consumed, "preferences.explicit_style_preferences.disliked_colors")
            for ci in (*pref_c_idents, *dis_c_idents):
                if ci.eligible and ci.doc_id:
                    _add_unique(consumed_knowledge, f"{ci.doc_id}.semantic_family")
            _record_conflict(
                "exact_vs_broad_family_color_preference_conflict",
                "preferences.explicit_style_preferences.preferred_colors",
                "preferences.explicit_style_preferences.disliked_colors",
                fam_overlap,
            )

    # Preferred vs excluded look IDs
    look_overlap = sorted(personal.preferred_look_ids & personal.excluded_look_ids)
    if look_overlap:
        _add_unique(consumed, "preferences.preferred_look_ids")
        _add_unique(consumed, "preferences.excluded_look_ids")
        _record_conflict(
            "preferred_vs_excluded_look_id",
            "preferences.preferred_look_ids",
            "preferences.excluded_look_ids",
            look_overlap,
        )

    # 2. Candidate-level positive vs negative preference conflict
    if pos_matches and (excl_matches or dislike_matches):
        _record_conflict(
            "positive_and_negative_preference_conflict",
            "explicit_positive_preferences",
            "explicit_exclusions_or_dislikes",
            [*pos_matches, *excl_matches, *dislike_matches],
        )

    # 3. Positive / aesthetic preference vs practical incompatibility
    if pos_matches and has_practical_incompatibility:
        _record_conflict(
            "positive_preference_conflicts_with_practical_restriction",
            "explicit_positive_preferences",
            "lifestyle.practical_restrictions_or_budget",
            pos_matches,
        )

    # 4. Individual component preferences vs complete outfit requirements
    if candidate is not None and pos_matches and (
        candidate.outfit_aesthetic_compatible is False
        or SUPPORTED_INCOMPATIBLE in candidate.component_exclusion_statuses
        or SUPPORTED_CONSTRAINT in candidate.component_exclusion_statuses
    ):
        _record_conflict(
            "component_vs_outfit_requirement_conflict",
            "component_positive_preferences",
            "complete_outfit_requirements",
            pos_matches,
        )

    # 5. Goal conflicts (change vs preservation, goal vs goal, goal vs exclusion, physical, policy)
    for gc in goal_conflicts:
        _record_conflict(
            f"goal_conflict:{gc.conflict_kind}",
            f"goals:{','.join(gc.goal_ids)}",
            gc.conflict_kind,
            (gc.description,),
            policy_blocker=gc.policy_blocker,
        )

    # 6. Explicit vs inferred wardrobe affinity conflict (explicit always protected)
    if personal.owner.is_authenticated and personal.learning_controls.allows_undated and personal.wardrobe_affinity.has_wardrobe:
        inferred_colors = _token_set(personal.wardrobe_affinity.frequent_colors)
        disliked_colors = _token_set(personal.disliked_colors)
        if inferred_colors & disliked_colors:
            _add_unique(consumed, "preferences.explicit_style_preferences.disliked_colors")
            _record_conflict(
                "inferred_wardrobe_color_overridden_by_explicit_dislike",
                "wardrobe_affinity.frequent_colors",
                "preferences.explicit_style_preferences.disliked_colors",
                sorted(inferred_colors & disliked_colors),
            )

        inferred_mats = _token_set(personal.wardrobe_affinity.frequent_materials)
        excluded_mats = _token_set(personal.excluded_materials)
        if inferred_mats & excluded_mats:
            _add_unique(consumed, "preferences.explicit_style_preferences.excluded_materials")
            _record_conflict(
                "inferred_wardrobe_material_overridden_by_explicit_exclusion",
                "wardrobe_affinity.frequent_materials",
                "preferences.explicit_style_preferences.excluded_materials",
                sorted(inferred_mats & excluded_mats),
            )

    # 7. D4.5 Behavioral evidence vs explicit dislikes, exclusions, practical restrictions, and self-conflicts
    if behavioral_result is not None:
        for bc in behavioral_result.behavioral_conflicts:
            _record_conflict(
                bc.conflict_kind,
                bc.source_a,
                bc.source_b,
                bc.evidence,
                policy_blocker=bc.policy_blocker,
            )
        if behavioral_result.candidate_positive_evidence:
            if dislike_matches:
                _record_conflict(
                    "positive_behavioral_vs_explicit_dislike",
                    "behavioral_positive_evidence",
                    "explicit_dislikes",
                    [*behavioral_result.candidate_positive_evidence, *dislike_matches],
                )
            if excl_matches:
                _record_conflict(
                    "positive_behavioral_vs_explicit_exclusion",
                    "behavioral_positive_evidence",
                    "explicit_exclusions",
                    [*behavioral_result.candidate_positive_evidence, *excl_matches],
                )
            if has_practical_incompatibility or personal.appearance_boundaries:
                _record_conflict(
                    "positive_behavioral_vs_practical_or_boundary_restriction",
                    "behavioral_positive_evidence",
                    "practical_or_appearance_boundary",
                    behavioral_result.candidate_positive_evidence,
                    policy_blocker=(
                        "POL-19" if personal.appearance_boundaries else None
                    ),
                )

    if conflicts:
        return (
            DimensionEvaluation(
                dimension="preference_conflicts",
                status=CONFLICTING_INFORMATION,
                consumed_personal_fields=tuple(consumed),
                consumed_knowledge_fields=tuple(consumed_knowledge),
                policy_blockers=tuple(blockers),
                evidence_notes=tuple(f"{d.conflict_kind}:{d.source_a}_vs_{d.source_b}" for d in details),
                reasons=tuple(conflicts),
            ),
            tuple(details),
        )

    if pos_matches or excl_matches or dislike_matches or personal.conflicting_personal_fields:
        if personal.conflicting_personal_fields:
            return (
                DimensionEvaluation(
                    dimension="preference_conflicts",
                    status=CONFLICTING_INFORMATION,
                    consumed_personal_fields=tuple(consumed),
                    reasons=("context_trace_personal_field_conflict",),
                ),
                (),
            )
        return (
            DimensionEvaluation(
                dimension="preference_conflicts",
                status=SUPPORTED_COMPATIBLE,
                consumed_personal_fields=tuple(consumed),
                consumed_knowledge_fields=tuple(consumed_knowledge),
                reasons=("no_preference_conflicts_detected",),
            ),
            (),
        )

    return (
        DimensionEvaluation(
            dimension="preference_conflicts",
            status=NOT_EVALUATED,
            reasons=("insufficient_preference_signals_for_conflict_check",),
        ),
        (),
    )


def _evaluate_evidence_and_uncertainty(
    personal: PersonalizationResolvedInputBoundary,
    behavioral_result: BehavioralEvaluationResult | None = None,
) -> DimensionEvaluation:
    """Preserve source, confirmation, clears, freshness, and uncertainty."""
    notes: list[str] = []
    if personal.cleared_preference_fields:
        notes.append(f"cleared_fields:{','.join(personal.cleared_preference_fields)}")
    if personal.explicit_corrections:
        notes.append(f"explicit_corrections:{','.join(sorted(personal.explicit_corrections.keys()))}")
    if personal.weather_is_stale:
        notes.append("stale_weather_context")
    if personal.attribute_history_enabled:
        notes.append("attribute_history_not_activated_under_POL-20")
    if behavioral_result is not None:
        if behavioral_result.signal_retrieval_count:
            notes.append(
                f"behavioral_signals_retrieved:{behavioral_result.signal_retrieval_count}_eligible:{behavioral_result.signal_eligible_count}"
            )
        if behavioral_result.duplicate_signals_dropped:
            notes.append(
                f"duplicate_behavioral_signals_dropped:{behavioral_result.duplicate_signals_dropped}"
            )
        for blim in behavioral_result.limitations:
            if blim not in notes:
                notes.append(blim)

    if personal.conflicting_personal_fields:
        return DimensionEvaluation(
            dimension="evidence_and_uncertainty",
            status=CONFLICTING_INFORMATION,
            evidence_notes=tuple(notes),
            reasons=("conflicting_personal_evidence",),
        )

    if personal.unknown_personal_fields and not (
        personal.preferred_colors
        or personal.preferred_materials
        or personal.preferred_aesthetics
        or personal.preferred_look_ids
        or personal.excluded_look_ids
    ):
        return DimensionEvaluation(
            dimension="evidence_and_uncertainty",
            status=UNKNOWN,
            missing_personal_fields=personal.unknown_personal_fields,
            evidence_notes=tuple(notes),
            reasons=(GAP_MISSING_PERSONAL_INFO,),
        )

    return DimensionEvaluation(
        dimension="evidence_and_uncertainty",
        status=INFORMATION_AVAILABLE,
        missing_personal_fields=personal.unknown_personal_fields,
        evidence_notes=tuple(notes),
        reasons=("personal_evidence_and_provenance_preserved",),
    )


def _evaluate_behavioral_learning_applicability(
    personal: PersonalizationResolvedInputBoundary,
) -> DimensionEvaluation:
    """Evaluate E7C LearningControls, cutoff behavior, and guest/owner isolation."""
    if not personal.owner.is_authenticated:
        return DimensionEvaluation(
            dimension="behavioral_learning_applicability",
            status=NOT_EVALUATED,
            evidence_notes=("guest_context_isolated_from_persisted_learning",),
            reasons=("guest_behavioral_learning_not_applicable",),
        )

    learning = personal.learning_controls
    if not learning.enabled:
        return DimensionEvaluation(
            dimension="behavioral_learning_applicability",
            status=POLICY_BLOCKED,
            consumed_personal_fields=("history_learning.learning_controls",),
            policy_blockers=("E7C_learning_disabled",),
            evidence_notes=("explicit_preferences_remain_protected",),
            reasons=("behavioral_learning_disabled_by_owner_controls",),
        )

    notes: list[str] = ["explicit_preferences_protected_over_inferred"]
    if learning.cutoff is not None:
        notes.append("learning_cutoff_active_undated_signals_suppressed")
    if personal.attribute_history_enabled:
        notes.append("attribute_history_remains_inactive_POL-20")

    has_eligible = bool(
        personal.eligible_saved_look_ids
        or personal.eligible_feedback_signals
        or personal.favorite_product_ids
        or (
            personal.wardrobe_affinity.has_wardrobe
            and learning.allows_undated
            and (
                personal.wardrobe_affinity.frequent_colors
                or personal.wardrobe_affinity.frequent_materials
            )
        )
    )
    if has_eligible:
        return DimensionEvaluation(
            dimension="behavioral_learning_applicability",
            status=INFORMATION_AVAILABLE,
            consumed_personal_fields=("history_learning.learning_controls",),
            evidence_notes=tuple(notes),
            reasons=("eligible_behavioral_signals_available_under_learning_controls",),
        )

    return DimensionEvaluation(
        dimension="behavioral_learning_applicability",
        status=NOT_EVALUATED,
        consumed_personal_fields=("history_learning.learning_controls",),
        evidence_notes=tuple(notes),
        reasons=("no_eligible_behavioral_signals",),
    )


def _build_goal_candidate_from_personalization(
    candidate: PersonalizationCandidateInput | None,
    excl_matches: Sequence[str],
) -> GoalCandidateContext | None:
    if candidate is None:
        return None
    excl_mat = tuple(
        m for m in excl_matches if "material" in str(m).lower()
    )
    return GoalCandidateContext(
        candidate_id=candidate.candidate_id,
        candidate_kind=candidate.candidate_kind,
        look_id=candidate.look_id,
        garment_category=candidate.garment_category,
        colors=candidate.colors,
        color_families=candidate.color_families,
        materials=candidate.materials,
        patterns=candidate.patterns,
        fits=candidate.fits,
        aesthetics=candidate.aesthetics,
        occasions=candidate.occasions,
        maintenance_level=candidate.maintenance_level,
        target_attributes=candidate.target_attributes,
        excluded_material_matches=excl_mat,
        requires_medical_or_optical=candidate.requires_medical_or_optical,
    )


def evaluate_personalization(
    context_result: ContextBuildResult,
    candidate: PersonalizationCandidateInput | None = None,
    *,
    wardrobe_items: Sequence[WardrobeItemRecord] | None = None,
    saved_look_records: Sequence[SavedLookRecord] | None = None,
    feedback_records: Sequence[FeedbackEventRecord] | None = None,
    wear_records: Sequence[WearEventRecord] | None = None,
    discovery_events: Sequence[DiscoveryEventRecord] | None = None,
    behavioral_evidence: Sequence[BehavioralEvidence] | None = None,
    favorite_transitions: Sequence[FavoriteTransition] | None = None,
    evaluation_time: datetime | None = None,
    personal_input: PersonalizationResolvedInputBoundary | None = None,
    goal_candidate: GoalCandidateContext | None = None,
    synthetic_goal_spec: SyntheticGoalEvaluationSpec | None = None,
    knowledge_result: KnowledgeResolutionResult | None = None,
    requested_beard_style: str | None = None,
    requested_palette: str | None = None,
    dismissed_suggestions: Mapping[str, Sequence[str]] | None = None,
    removed_preferences: Mapping[str, Sequence[str]] | None = None,
    decision_task: str = "personalization_evaluation",
) -> PersonalizationEvaluationResult:
    """Execute pure-domain D4.1/D4.2/D4.3 shared personalization evaluation."""
    personal = (
        personal_input
        if personal_input is not None
        else build_personalization_input(
            context_result,
            wardrobe_items=wardrobe_items,
            saved_look_records=saved_look_records,
        )
    )

    (
        pref_dim,
        pos_matches,
        excl_matches,
        dislike_matches,
        style_id,
        excl_consumed_fields,
        excl_consumed_knowledge,
        excl_uncertain_notes,
    ) = _evaluate_explicit_preferences(
        personal,
        candidate,
        knowledge_result=knowledge_result,
        requested_beard_style=requested_beard_style,
    )
    resolved_goal_candidate = (
        goal_candidate
        if goal_candidate is not None
        else _build_goal_candidate_from_personalization(candidate, excl_matches)
    )
    goal_result = evaluate_goals(
        context_result,
        resolved_goal_candidate,
        excluded_materials=personal.excluded_materials or (),
        requested_beard_style=requested_beard_style,
        requested_palette=requested_palette,
        synthetic_spec=synthetic_goal_spec,
        decision_task=f"{decision_task}:goals",
    )
    goal_dim = goal_result.goal_alignment
    desired_dim = goal_result.desired_change_alignment
    preserve_dim = goal_result.characteristics_to_preserve
    excl_dim = _evaluate_exclusions_and_boundaries(
        personal,
        candidate,
        excl_matches,
        dislike_matches,
        excl_consumed_fields=excl_consumed_fields,
        excl_consumed_knowledge=excl_consumed_knowledge,
        excl_uncertain_notes=excl_uncertain_notes,
    )
    prac_dim, has_prac_incompat = _evaluate_practical_preferences(
        personal,
        candidate,
        knowledge_result=knowledge_result,
    )
    raw_fb_signals = (
        tuple(o.signal for o in context_result.trace.signal_outcomes)
        if context_result.trace.signal_outcomes
        else (context_result.context.history_learning.feedback_signals or ())
    )
    raw_prefs_for_e7b: dict[str, Any] | None = None
    if favorite_transitions or dismissed_suggestions or removed_preferences:
        raw_prefs_for_e7b = {
            "explicit_style_preferences": {
                "preferredAesthetics": list(personal.preferred_aesthetics) if personal.preferred_aesthetics is not None else None,
                "preferredColors": list(personal.preferred_colors) if personal.preferred_colors is not None else None,
                "preferredMaterials": list(personal.preferred_materials) if personal.preferred_materials is not None else None,
                "dislikedAesthetics": list(personal.disliked_aesthetics) if personal.disliked_aesthetics is not None else None,
                "dislikedColors": list(personal.disliked_colors) if personal.disliked_colors is not None else None,
                "excludedMaterials": list(personal.excluded_materials) if personal.excluded_materials is not None else None,
            },
            "behavioral_learning": personal.learning_controls.to_storage(),
        }
        if dismissed_suggestions:
            raw_prefs_for_e7b[DISMISSALS_KEY] = {
                str(k): list(v) for k, v in dismissed_suggestions.items()
            }
        if removed_preferences:
            raw_prefs_for_e7b[REMOVALS_KEY] = {
                str(k): list(v) for k, v in removed_preferences.items()
            }

    behavioral_result = evaluate_behavioral_signals(
        owner=personal.owner,
        learning_controls=personal.learning_controls,
        attribute_history_enabled=personal.attribute_history_enabled,
        saved_look_ids=personal.saved_look_ids,
        saved_look_records=saved_look_records,
        favorite_product_ids=context_result.context.history_learning.favorite_product_ids or (),
        favorite_transitions=favorite_transitions,
        feedback_signals=raw_fb_signals,
        feedback_records=feedback_records,
        wear_records=wear_records,
        discovery_events=discovery_events,
        behavioral_evidence=behavioral_evidence,
        wardrobe_items=wardrobe_items,
        wardrobe_affinity=personal.wardrobe_affinity,
        candidate_id=candidate.candidate_id if candidate else None,
        candidate_kind=candidate.candidate_kind if candidate else None,
        candidate_look_ids=candidate.look_ids if candidate else (),
        candidate_component_ids=candidate.component_item_ids if candidate else (),
        candidate_grooming_journey=candidate.grooming_journey if candidate else None,
        candidate_colors=candidate.colors if candidate else (),
        candidate_materials=candidate.materials if candidate else (),
        raw_preferences=raw_prefs_for_e7b,
        evaluation_time=evaluation_time,
        explicit_dislikes_and_exclusions={
            "disliked_colors": personal.disliked_colors,
            "excluded_materials": personal.excluded_materials,
        },
        cleared_fields=personal.cleared_preference_fields,
        explicit_corrections=personal.explicit_corrections,
    )
    conflict_dim, conflict_details = _evaluate_preference_conflicts(
        personal,
        candidate,
        pos_matches,
        excl_matches,
        dislike_matches,
        has_prac_incompat,
        goal_conflicts=goal_result.goal_conflicts,
        knowledge_result=knowledge_result,
        behavioral_result=behavioral_result,
    )
    ev_dim = _evaluate_evidence_and_uncertainty(personal, behavioral_result)
    learn_dim = behavioral_result.behavioral_learning_applicability

    explicit_wants = {
        "preferred_aesthetics": personal.preferred_aesthetics,
        "preferred_colors": personal.preferred_colors,
        "preferred_materials": personal.preferred_materials,
        "preferred_patterns": personal.preferred_patterns,
        "preferred_garment_categories": personal.preferred_garment_categories,
        "preferred_fits": personal.preferred_fits,
        "preferred_occasions": personal.preferred_occasions,
        "preferred_look_ids": tuple(sorted(personal.preferred_look_ids)),
        "style_type": personal.style_type,
        "appearance_goals": personal.appearance_goals,
        "desired_changes": personal.desired_changes,
        "characteristics_to_preserve": personal.characteristics_to_preserve,
        "acceptable_tradeoffs": personal.acceptable_tradeoffs,
    }
    explicit_dislikes = {
        "disliked_aesthetics": personal.disliked_aesthetics,
        "disliked_colors": personal.disliked_colors,
        "excluded_materials": personal.excluded_materials,
        "disliked_patterns": personal.disliked_patterns,
        "excluded_garment_categories": personal.excluded_garment_categories,
        "excluded_look_ids": tuple(sorted(personal.excluded_look_ids)),
        "dislikes_note": personal.dislikes_note,
        "appearance_boundaries": personal.appearance_boundaries,
    }
    inferred_prefs = {
        "wardrobe_frequent_colors": (
            personal.wardrobe_affinity.frequent_colors
            if personal.learning_controls.allows_undated
            else ()
        ),
        "wardrobe_favorite_colors": (
            personal.wardrobe_affinity.favorite_colors
            if personal.learning_controls.allows_undated
            else ()
        ),
        "wardrobe_frequent_materials": (
            personal.wardrobe_affinity.frequent_materials
            if personal.learning_controls.allows_undated
            else ()
        ),
        "eligible_saved_look_ids": personal.eligible_saved_look_ids,
        "eligible_feedback_signal_count": len(personal.eligible_feedback_signals),
        "eligible_behavioral_signal_count": behavioral_result.signal_eligible_count,
        "candidate_positive_behavioral_evidence": behavioral_result.candidate_positive_evidence,
        "candidate_negative_behavioral_evidence": behavioral_result.candidate_negative_evidence,
        "candidate_repeated_usage_evidence": behavioral_result.candidate_repeated_usage_evidence,
        "e7b_eligible_suggestions": behavioral_result.e7b_eligible_suggestions,
        "e7b_dismissed_suggestions": behavioral_result.e7b_dismissed_suggestions,
        "e7b_removed_preferences": behavioral_result.e7b_removed_preferences,
    }

    policy_blocked: dict[str, tuple[str, ...]] = {}
    all_blockers: list[str] = []
    for dim in (
        pref_dim,
        goal_dim,
        desired_dim,
        preserve_dim,
        excl_dim,
        conflict_dim,
        prac_dim,
        ev_dim,
        learn_dim,
    ):
        if dim.policy_blockers:
            policy_blocked[dim.dimension] = dim.policy_blockers
            for b in dim.policy_blockers:
                if b not in all_blockers:
                    all_blockers.append(b)

    consumed_fields: list[str] = []
    for dim in (
        pref_dim,
        goal_dim,
        desired_dim,
        preserve_dim,
        excl_dim,
        conflict_dim,
        prac_dim,
        learn_dim,
    ):
        for f in dim.consumed_personal_fields:
            if f not in consumed_fields:
                consumed_fields.append(f)

    limitations = list(personal.source_trace.limitations)
    for blim in behavioral_result.limitations:
        if blim not in limitations:
            limitations.append(blim)
    if personal.attribute_history_enabled:
        limitations.append("attribute_history_not_activated_under_POL-20")
    if goal_result.is_synthetic:
        limitations.append("synthetic_goal_evaluation_isolated")

    trace = PersonalizationEvaluationTrace(
        decision_task=decision_task,
        owner_id=personal.owner.owner_id,
        is_authenticated=personal.owner.is_authenticated,
        candidate_id=candidate.candidate_id if candidate else None,
        candidate_kind=candidate.candidate_kind if candidate else None,
        consumed_personal_fields=tuple(consumed_fields),
        cleared_fields=personal.cleared_preference_fields,
        corrected_fields=tuple(sorted(personal.explicit_corrections.keys())),
        policy_blockers=tuple(all_blockers),
        learning_enabled=personal.learning_controls.enabled,
        learning_cutoff_active=personal.learning_controls.cutoff is not None,
        attribute_history_enabled=personal.attribute_history_enabled,
        limitations=tuple(dict.fromkeys(limitations)),
        original_resolution_trace=personal.source_trace,
    )

    return PersonalizationEvaluationResult(
        decision_task=decision_task,
        personal_input=personal,
        candidate=candidate,
        internal_eligible=True,
        customer_eligible=False,
        explicit_preference_alignment=pref_dim,
        goal_alignment=goal_dim,
        desired_change_alignment=desired_dim,
        characteristics_to_preserve=preserve_dim,
        exclusions_and_boundaries=excl_dim,
        preference_conflicts=conflict_dim,
        practical_preference_alignment=prac_dim,
        evidence_and_uncertainty=ev_dim,
        behavioral_learning_applicability=learn_dim,
        explicit_wants=explicit_wants,
        explicit_dislikes_and_exclusions=explicit_dislikes,
        inferred_preferences=inferred_prefs,
        unknown_fields=personal.unknown_personal_fields,
        cleared_fields=personal.cleared_preference_fields,
        policy_blocked_fields=policy_blocked,
        trace=trace,
        goal_evaluation=goal_result,
        style_identity=style_id,
        preference_conflict_details=conflict_details,
        behavioral_evaluation=behavioral_result,
        is_synthetic=goal_result.is_synthetic,
    )
