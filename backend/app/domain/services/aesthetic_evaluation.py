"""Pure-domain Aesthetic Intelligence for Module 4 (D3.7).

Evaluates aesthetic identity, observable characteristics, outfit aesthetic
compatibility, and personal aesthetic preference alignment using resolved D1/D3
personal context, eligible FFO K12 knowledge, and operational vibe mappings.

Pure-domain guarantees (BA-3):
- No FastAPI, SQLAlchemy, HTTP, DB/file I/O, environment reads, hidden clocks,
  or imports from `app.application` or `app.infrastructure`.
- Non-scored DimensionEvaluation outputs only (no arbitrary aesthetic scores).
- Never classifies an outfit as a particular aesthetic merely because one
  component carries that label.
- Never treats a preferred aesthetic as proof of outfit compatibility.
- Preserves non-exact identity mapping restrictions and draft fail-closed rules.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

from app.domain.learning_controls import LearningControls
from app.domain.services.appearance_evaluation import (
    GAP_INELIGIBLE_EVIDENCE,
    GAP_MISSING_APPLICABLE_PRINCIPLE,
    GAP_MISSING_CANDIDATE_CONSTRUCTION,
    INELIGIBLE_KNOWLEDGE,
    NOT_EVALUATED,
    POLICY_BLOCKED,
    SUPPORTED_COMPATIBLE,
    SUPPORTED_FEASIBLE,
    SUPPORTED_INCOMPATIBLE,
    UNKNOWN,
    DimensionEvaluation,
)
from app.domain.services.decision_context import _freeze_value
from app.domain.services.knowledge_resolver import (
    KnowledgeResolutionResult,
    ResolvedKnowledgeItem,
)
from app.domain.services.vibe_mapping import resolve_vibe_attributes

K12_VISUAL_CHARACTERISTICS_RULE_ID = "rule-k12-visual-aesthetic-characteristics"
K12_OUTFIT_AESTHETIC_RULE_ID = "rule-k12-outfit-aesthetic"
K12_GARMENT_AESTHETIC_RULE_ID = "rule-k12-garment-aesthetic"
K12_FOOTWEAR_ACCESSORY_RULE_ID = "rule-k12-footwear-accessory-aesthetic"
K12_BLENDING_RULE_ID = "rule-k12-aesthetic-blending-contrast"
K12_CONSISTENCY_RULE_ID = "rule-k12-style-consistency-coherence"

_PUBLISHED_AESTHETIC_IDS = frozenset(
    {"classic", "minimalist", "punk", "quiet-luxury", "streetwear", "y2k"}
)


def _norm(value: object) -> str | None:
    if not isinstance(value, str):
        return None
    cleaned = " ".join(value.strip().lower().split())
    return cleaned or None


def _norm_key(value: object) -> str | None:
    n = _norm(value)
    if n is None:
        return None
    return n.replace("_", "-").replace(" ", "-")


@dataclass(frozen=True)
class AestheticIdentityEvaluation:
    """Resolved aesthetic identity with non-exact mapping and eligibility state."""

    raw_label: str
    canonical_id: str | None
    resolution_kind: str
    entity_kind: str | None
    doc_id: str | None
    lifecycle_status: str | None
    eligible: bool
    customer_eligible: bool
    non_exact_restricted: bool
    eligibility_reason: str | None = None


@dataclass(frozen=True)
class AestheticCharacteristicsSummary:
    """Distinguishes explicit labels, observable traits, inference, and vibe mapping."""

    explicit_labels: tuple[str, ...] = ()
    component_labels: Mapping[str, str] = field(default_factory=dict)
    observable_characteristics: Mapping[str, Any] = field(default_factory=dict)
    inferred_aesthetic_id: str | None = None
    operational_vibe_attributes: Mapping[str, Any] | None = None
    single_component_label_only: bool = False

    def __post_init__(self) -> None:
        object.__setattr__(self, "component_labels", _freeze_value(self.component_labels))
        object.__setattr__(
            self,
            "observable_characteristics",
            _freeze_value(self.observable_characteristics),
        )
        if self.operational_vibe_attributes is not None:
            object.__setattr__(
                self,
                "operational_vibe_attributes",
                _freeze_value(self.operational_vibe_attributes),
            )


@dataclass(frozen=True)
class AestheticEvaluationResult:
    """Pure-domain K12 Aesthetic Intelligence evaluation output."""

    candidate_id: str
    is_synthetic: bool
    identity_evaluations: tuple[AestheticIdentityEvaluation, ...]
    characteristics_summary: AestheticCharacteristicsSummary
    aesthetic_identity_resolution: DimensionEvaluation
    aesthetic_characteristics_coverage: DimensionEvaluation
    outfit_aesthetic_compatibility: DimensionEvaluation
    personal_aesthetic_preference_alignment: DimensionEvaluation
    knowledge_eligibility: DimensionEvaluation
    consumed_rules: tuple[str, ...] = ()
    limitations: tuple[str, ...] = ()


def _find_aesthetic_item(
    raw_label: str,
    items: Sequence[ResolvedKnowledgeItem],
) -> ResolvedKnowledgeItem | None:
    target = _norm_key(raw_label)
    if not target:
        return None
    for item in items:
        if item.doc_type == "rule":
            continue
        if item.domain not in ("aesthetic", "fashion_multi_domain") and item.identity.entity_kind != "aesthetic":
            continue
        req = _norm_key(item.requested_concept)
        can = _norm_key(item.identity.canonical_id)
        name = _norm_key(item.attributes.get("name"))
        if target in (req, can, name):
            return item
    return None


def _find_rule_item(
    rule_id: str,
    items: Sequence[ResolvedKnowledgeItem],
) -> ResolvedKnowledgeItem | None:
    for item in items:
        if item.doc_id == rule_id:
            return item
    return None


def resolve_aesthetic_identities(
    labels: Sequence[str],
    knowledge_result: KnowledgeResolutionResult | None,
) -> tuple[AestheticIdentityEvaluation, ...]:
    """Resolve explicit aesthetic labels against FFO knowledge without over-claiming."""
    items = knowledge_result.items if knowledge_result is not None else ()
    results: list[AestheticIdentityEvaluation] = []
    seen: set[str] = set()
    for raw in labels:
        normed = _norm(raw)
        if not normed or normed in seen:
            continue
        seen.add(normed)
        item = _find_aesthetic_item(normed, items)
        if item is None or item.resolution_status == "unresolved":
            results.append(
                AestheticIdentityEvaluation(
                    raw_label=normed,
                    canonical_id=None,
                    resolution_kind="unknown",
                    entity_kind=None,
                    doc_id=None,
                    lifecycle_status=None,
                    eligible=False,
                    customer_eligible=False,
                    non_exact_restricted=True,
                    eligibility_reason="aesthetic_concept_unresolved",
                )
            )
            continue
        res_kind = item.identity.resolution_kind
        non_exact = res_kind in ("related", "ambiguous", "unknown")
        results.append(
            AestheticIdentityEvaluation(
                raw_label=normed,
                canonical_id=item.identity.canonical_id,
                resolution_kind=res_kind,
                entity_kind=item.identity.entity_kind,
                doc_id=item.doc_id,
                lifecycle_status=item.lifecycle_status,
                eligible=item.eligibility.eligible,
                customer_eligible=item.eligibility.customer_eligible,
                non_exact_restricted=non_exact,
                eligibility_reason=item.eligibility.reason,
            )
        )
    return tuple(results)


def evaluate_aesthetic_characteristics(
    *,
    explicit_aesthetic: str | None,
    component_aesthetics: Mapping[str, str],
    component_count: int,
    observable_characteristics: Mapping[str, Any],
    style_type: str | None,
    identity_evaluations: Sequence[AestheticIdentityEvaluation],
    knowledge_result: KnowledgeResolutionResult | None,
    is_synthetic: bool = False,
) -> tuple[AestheticCharacteristicsSummary, DimensionEvaluation, tuple[str, ...]]:
    """Evaluate observable aesthetic characteristics without inventing K12 profiles."""
    explicit_labels: list[str] = []
    if _norm(explicit_aesthetic):
        explicit_labels.append(_norm(explicit_aesthetic) or "")
    for lbl in component_aesthetics.values():
        n_lbl = _norm(lbl)
        if n_lbl and n_lbl not in explicit_labels:
            explicit_labels.append(n_lbl)

    single_component_only = (
        _norm(explicit_aesthetic) is None
        and component_count >= 2
        and len(component_aesthetics) == 1
    )

    vibe_source = _norm(explicit_aesthetic) or _norm(style_type)
    vibe_attrs = resolve_vibe_attributes(vibe_source) if vibe_source else None
    vibe_dict = (
        {
            "source": "operational_vibe_mapping_non_authoritative",
            "canonical_id": vibe_attrs.canonical_id,
            "preferred_palette": vibe_attrs.preferred_palette,
            "preferred_fit": vibe_attrs.preferred_fit,
            "default_occasion": vibe_attrs.default_occasion,
            "aesthetics": vibe_attrs.aesthetics,
        }
        if vibe_attrs is not None
        else None
    )

    items = knowledge_result.items if knowledge_result is not None else ()
    profiles_rule = _find_rule_item(K12_VISUAL_CHARACTERISTICS_RULE_ID, items)

    if profiles_rule is not None:
        if not profiles_rule.eligibility.eligible:
            summary = AestheticCharacteristicsSummary(
                explicit_labels=tuple(explicit_labels),
                component_labels=component_aesthetics,
                observable_characteristics=observable_characteristics,
                inferred_aesthetic_id=None,
                operational_vibe_attributes=vibe_dict,
                single_component_label_only=single_component_only,
            )
            return (
                summary,
                DimensionEvaluation(
                    dimension="aesthetic_characteristics_coverage",
                    status=INELIGIBLE_KNOWLEDGE,
                    is_synthetic=is_synthetic,
                    rule_id=profiles_rule.doc_id,
                    consumed_knowledge_fields=(profiles_rule.doc_id or K12_VISUAL_CHARACTERISTICS_RULE_ID,),
                    policy_blockers=(profiles_rule.eligibility.reason,),
                    reasons=(GAP_INELIGIBLE_EVIDENCE,),
                    evidence_notes=("k12_aesthetic_visual_characteristics_draft_only",),
                ),
                (),
            )

        # Eligible K12 profile rule (e.g. authorized test_only receipt)
        profiles = profiles_rule.attributes.get("profiles") or {}
        matched_ids = [
            ident.canonical_id
            for ident in identity_evaluations
            if ident.eligible and not ident.non_exact_restricted and ident.canonical_id in profiles
        ]
        if matched_ids:
            target_id = matched_ids[0]
            summary = AestheticCharacteristicsSummary(
                explicit_labels=tuple(explicit_labels),
                component_labels=component_aesthetics,
                observable_characteristics=observable_characteristics,
                inferred_aesthetic_id=None if single_component_only else target_id,
                operational_vibe_attributes=vibe_dict,
                single_component_label_only=single_component_only,
            )
            return (
                summary,
                DimensionEvaluation(
                    dimension="aesthetic_characteristics_coverage",
                    status=SUPPORTED_FEASIBLE,
                    is_synthetic=is_synthetic,
                    rule_id=profiles_rule.doc_id,
                    consumed_knowledge_fields=(f"{K12_VISUAL_CHARACTERISTICS_RULE_ID}.profiles.{target_id}",),
                    reasons=("k12_aesthetic_profile_matched",),
                    evidence_notes=(
                        "single_component_label_does_not_classify_outfit"
                        if single_component_only
                        else "authorized_k12_profile_consumed",
                    ),
                ),
                (K12_VISUAL_CHARACTERISTICS_RULE_ID,),
            )

    summary = AestheticCharacteristicsSummary(
        explicit_labels=tuple(explicit_labels),
        component_labels=component_aesthetics,
        observable_characteristics=observable_characteristics,
        inferred_aesthetic_id=None,
        operational_vibe_attributes=vibe_dict,
        single_component_label_only=single_component_only,
    )
    has_traits = any(bool(v) for v in observable_characteristics.values())
    if not explicit_labels and not has_traits:
        return (
            summary,
            DimensionEvaluation(
                dimension="aesthetic_characteristics_coverage",
                status=UNKNOWN,
                is_synthetic=is_synthetic,
                missing_candidate_fields=("aesthetic", "observable_characteristics"),
                reasons=(GAP_MISSING_CANDIDATE_CONSTRUCTION,),
            ),
            (),
        )
    return (
        summary,
        DimensionEvaluation(
            dimension="aesthetic_characteristics_coverage",
            status=UNKNOWN,
            is_synthetic=is_synthetic,
            reasons=(GAP_MISSING_APPLICABLE_PRINCIPLE,),
            evidence_notes=(
                "k12_visual_characteristics_not_published_no_characteristic_inference",
            ),
        ),
        (),
    )


def evaluate_outfit_aesthetic_compatibility(
    *,
    summary: AestheticCharacteristicsSummary,
    identity_evaluations: Sequence[AestheticIdentityEvaluation],
    knowledge_result: KnowledgeResolutionResult | None,
    is_synthetic: bool = False,
) -> tuple[DimensionEvaluation, tuple[str, ...]]:
    """Evaluate outfit-level aesthetic compatibility from eligible K12 rules only."""
    items = knowledge_result.items if knowledge_result is not None else ()

    # Fail closed if any K12 outfit/blending/consistency rule was queried and is ineligible
    for rule_id in (
        K12_OUTFIT_AESTHETIC_RULE_ID,
        K12_CONSISTENCY_RULE_ID,
        K12_BLENDING_RULE_ID,
        K12_GARMENT_AESTHETIC_RULE_ID,
        K12_FOOTWEAR_ACCESSORY_RULE_ID,
    ):
        r_item = _find_rule_item(rule_id, items)
        if r_item is not None and not r_item.eligibility.eligible:
            return (
                DimensionEvaluation(
                    dimension="outfit_aesthetic_compatibility",
                    status=INELIGIBLE_KNOWLEDGE,
                    is_synthetic=is_synthetic,
                    rule_id=r_item.doc_id,
                    consumed_knowledge_fields=(r_item.doc_id or rule_id,),
                    policy_blockers=(r_item.eligibility.reason,),
                    reasons=(GAP_INELIGIBLE_EVIDENCE,),
                ),
                (),
            )

    # Guard: a single component label never proves combined outfit aesthetic compatibility
    if summary.single_component_label_only:
        return (
            DimensionEvaluation(
                dimension="outfit_aesthetic_compatibility",
                status=UNKNOWN,
                is_synthetic=is_synthetic,
                missing_candidate_fields=("remaining_component_aesthetics",),
                reasons=("single_component_aesthetic_label_insufficient",),
            ),
            (),
        )

    # Check if an eligible K12 profile rule validates observable characteristics
    profiles_rule = _find_rule_item(K12_VISUAL_CHARACTERISTICS_RULE_ID, items)
    if profiles_rule is not None and profiles_rule.eligibility.eligible:
        profiles = profiles_rule.attributes.get("profiles") or {}
        eligible_ids = [
            ident.canonical_id
            for ident in identity_evaluations
            if ident.eligible and not ident.non_exact_restricted and ident.canonical_id in profiles
        ]
        if eligible_ids:
            target_id = eligible_ids[0]
            profile = profiles[target_id]
            obs_colors = {_norm(c) for c in (summary.observable_characteristics.get("colors") or ())}
            obs_sils = {_norm(s) for s in (summary.observable_characteristics.get("silhouettes") or ())}
            prof_colors = {_norm(c) for c in ((profile.get("color") or {}).get("palette_direction") or ())}
            prof_sils = {_norm(s) for s in ((profile.get("fit_and_silhouette") or {}).get("silhouettes") or ())}

            if obs_colors and prof_colors and not (obs_colors & prof_colors):
                return (
                    DimensionEvaluation(
                        dimension="outfit_aesthetic_compatibility",
                        status=SUPPORTED_INCOMPATIBLE,
                        is_synthetic=is_synthetic,
                        rule_id=profiles_rule.doc_id,
                        consumed_knowledge_fields=(
                            f"{K12_VISUAL_CHARACTERISTICS_RULE_ID}.profiles.{target_id}.color",
                        ),
                        reasons=("observable_color_outside_aesthetic_direction",),
                    ),
                    (K12_VISUAL_CHARACTERISTICS_RULE_ID,),
                )
            if (obs_colors and (obs_colors & prof_colors)) or (obs_sils and (obs_sils & prof_sils)):
                return (
                    DimensionEvaluation(
                        dimension="outfit_aesthetic_compatibility",
                        status=SUPPORTED_COMPATIBLE,
                        is_synthetic=is_synthetic,
                        rule_id=profiles_rule.doc_id,
                        consumed_knowledge_fields=(
                            f"{K12_VISUAL_CHARACTERISTICS_RULE_ID}.profiles.{target_id}",
                        ),
                        reasons=("observable_characteristics_align_with_k12_profile",),
                    ),
                    (K12_VISUAL_CHARACTERISTICS_RULE_ID,),
                )

    return (
        DimensionEvaluation(
            dimension="outfit_aesthetic_compatibility",
            status=UNKNOWN,
            is_synthetic=is_synthetic,
            reasons=(GAP_MISSING_APPLICABLE_PRINCIPLE,),
            evidence_notes=("no_published_k12_outfit_aesthetic_compatibility_rule",),
        ),
        (),
    )


def evaluate_aesthetic_preference_alignment(
    *,
    explicit_aesthetic: str | None,
    identity_evaluations: Sequence[AestheticIdentityEvaluation],
    preferred_aesthetics: Sequence[str] = (),
    disliked_aesthetics: Sequence[str] = (),
    style_type: str | None = None,
    cleared_aesthetic_preferences: bool = False,
    learning_controls: LearningControls | None = None,
    knowledge_result: KnowledgeResolutionResult | None = None,
    is_synthetic: bool = False,
) -> DimensionEvaluation:
    """Evaluate personal aesthetic preference alignment without implying compatibility."""
    if cleared_aesthetic_preferences:
        return DimensionEvaluation(
            dimension="personal_aesthetic_preference_alignment",
            status=UNKNOWN,
            is_synthetic=is_synthetic,
            missing_personal_fields=("preferences.explicit_style_preferences.aesthetics",),
            reasons=("explicit_aesthetic_preferences_cleared",),
        )

    if learning_controls is not None and not learning_controls.enabled:
        if not preferred_aesthetics and not disliked_aesthetics and not _norm_key(style_type):
            return DimensionEvaluation(
                dimension="personal_aesthetic_preference_alignment",
                status=UNKNOWN,
                is_synthetic=is_synthetic,
                reasons=("learning_paused_no_explicit_aesthetic_preferences",),
            )

    pref_keys = {_norm_key(p) for p in preferred_aesthetics if _norm_key(p)}
    dis_keys = {_norm_key(d) for d in disliked_aesthetics if _norm_key(d)}

    # Expand explicit preference/dislike aliases via eligible published knowledge only
    if knowledge_result is not None:
        if preferred_aesthetics:
            for pident in resolve_aesthetic_identities(preferred_aesthetics, knowledge_result):
                if pident.eligible and not pident.non_exact_restricted and pident.canonical_id:
                    ck = _norm_key(pident.canonical_id)
                    if ck:
                        pref_keys.add(ck)
        if disliked_aesthetics:
            for dident in resolve_aesthetic_identities(disliked_aesthetics, knowledge_result):
                if dident.eligible and not dident.non_exact_restricted and dident.canonical_id:
                    ck = _norm_key(dident.canonical_id)
                    if ck:
                        dis_keys.add(ck)

    # Check exact/alias canonical IDs & raw labels (non-exact related/ambiguous cannot prove match)
    cand_keys: set[str] = set()
    if _norm_key(explicit_aesthetic):
        cand_keys.add(_norm_key(explicit_aesthetic) or "")
    for ident in identity_evaluations:
        if ident.non_exact_restricted:
            continue
        k_raw = _norm_key(ident.raw_label)
        k_can = _norm_key(ident.canonical_id)
        if k_raw:
            cand_keys.add(k_raw)
        if k_can and ident.eligible:
            cand_keys.add(k_can)

    if not cand_keys:
        return DimensionEvaluation(
            dimension="personal_aesthetic_preference_alignment",
            status=UNKNOWN,
            is_synthetic=is_synthetic,
            missing_candidate_fields=("aesthetic",),
            reasons=(GAP_MISSING_CANDIDATE_CONSTRUCTION,),
        )

    if not pref_keys and not dis_keys and not _norm_key(style_type):
        return DimensionEvaluation(
            dimension="personal_aesthetic_preference_alignment",
            status=UNKNOWN,
            is_synthetic=is_synthetic,
            missing_personal_fields=("preferences.explicit_style_preferences.aesthetics",),
            reasons=("no_personal_aesthetic_preferences",),
        )

    if cand_keys & dis_keys:
        return DimensionEvaluation(
            dimension="personal_aesthetic_preference_alignment",
            status=SUPPORTED_INCOMPATIBLE,
            is_synthetic=is_synthetic,
            consumed_personal_fields=("preferences.explicit_style_preferences.disliked_aesthetics",),
            reasons=("candidate_aesthetic_explicitly_disliked",),
        )

    if cand_keys & pref_keys:
        return DimensionEvaluation(
            dimension="personal_aesthetic_preference_alignment",
            status=SUPPORTED_COMPATIBLE,
            is_synthetic=is_synthetic,
            consumed_personal_fields=("preferences.explicit_style_preferences.preferred_aesthetics",),
            reasons=("candidate_aesthetic_matches_preferred",),
            evidence_notes=("preference_alignment_does_not_prove_outfit_compatibility",),
        )

    norm_style = _norm_key(style_type)
    if norm_style and norm_style in cand_keys:
        return DimensionEvaluation(
            dimension="personal_aesthetic_preference_alignment",
            status=SUPPORTED_COMPATIBLE,
            is_synthetic=is_synthetic,
            consumed_personal_fields=("preferences.style_type",),
            reasons=("candidate_aesthetic_matches_style_type",),
            evidence_notes=("preference_alignment_does_not_prove_outfit_compatibility",),
        )

    return DimensionEvaluation(
        dimension="personal_aesthetic_preference_alignment",
        status=UNKNOWN,
        is_synthetic=is_synthetic,
        consumed_personal_fields=(
            ("preferences.explicit_style_preferences.aesthetics",)
            if (pref_keys or dis_keys)
            else ("preferences.style_type",)
        ),
        reasons=("candidate_aesthetic_not_in_preferences",),
    )


def evaluate_aesthetic_candidate(
    *,
    candidate_id: str,
    explicit_aesthetic: str | None = None,
    component_aesthetics: Mapping[str, str] | None = None,
    component_count: int = 1,
    observable_characteristics: Mapping[str, Any] | None = None,
    preferred_aesthetics: Sequence[str] = (),
    disliked_aesthetics: Sequence[str] = (),
    style_type: str | None = None,
    cleared_aesthetic_preferences: bool = False,
    learning_controls: LearningControls | None = None,
    knowledge_result: KnowledgeResolutionResult | None = None,
    is_synthetic: bool = False,
) -> AestheticEvaluationResult:
    """Evaluate aesthetic identity, characteristics, compatibility, and preference alignment."""
    comp_map = dict(component_aesthetics or {})
    obs_map = dict(observable_characteristics or {})

    labels: list[str] = []
    if _norm(explicit_aesthetic):
        labels.append(_norm(explicit_aesthetic) or "")
    for v in comp_map.values():
        nv = _norm(v)
        if nv and nv not in labels:
            labels.append(nv)

    identities = resolve_aesthetic_identities(labels, knowledge_result)

    # Identity resolution dimension
    if not identities:
        id_dim = DimensionEvaluation(
            dimension="aesthetic_identity_resolution",
            status=UNKNOWN,
            is_synthetic=is_synthetic,
            missing_candidate_fields=("aesthetic",),
            reasons=(GAP_MISSING_CANDIDATE_CONSTRUCTION,),
        )
    elif any(i.doc_id is not None and not i.eligible for i in identities):
        blocked = next(i for i in identities if i.doc_id is not None and not i.eligible)
        id_dim = DimensionEvaluation(
            dimension="aesthetic_identity_resolution",
            status=INELIGIBLE_KNOWLEDGE,
            is_synthetic=is_synthetic,
            consumed_knowledge_fields=(blocked.doc_id,) if blocked.doc_id else (),
            policy_blockers=(blocked.eligibility_reason or "ineligible_aesthetic_concept",),
            reasons=(GAP_INELIGIBLE_EVIDENCE,),
        )
    elif all(not i.non_exact_restricted and i.eligible for i in identities):
        id_dim = DimensionEvaluation(
            dimension="aesthetic_identity_resolution",
            status=SUPPORTED_FEASIBLE,
            is_synthetic=is_synthetic,
            consumed_knowledge_fields=tuple(i.doc_id for i in identities if i.doc_id),
            reasons=("canonical_aesthetic_identity_resolved",),
        )
    else:
        id_dim = DimensionEvaluation(
            dimension="aesthetic_identity_resolution",
            status=UNKNOWN,
            is_synthetic=is_synthetic,
            reasons=("aesthetic_identity_non_exact_or_unresolved",),
        )

    summary, char_dim, char_rules = evaluate_aesthetic_characteristics(
        explicit_aesthetic=explicit_aesthetic,
        component_aesthetics=comp_map,
        component_count=component_count,
        observable_characteristics=obs_map,
        style_type=style_type,
        identity_evaluations=identities,
        knowledge_result=knowledge_result,
        is_synthetic=is_synthetic,
    )

    compat_dim, compat_rules = evaluate_outfit_aesthetic_compatibility(
        summary=summary,
        identity_evaluations=identities,
        knowledge_result=knowledge_result,
        is_synthetic=is_synthetic,
    )

    pref_dim = evaluate_aesthetic_preference_alignment(
        explicit_aesthetic=explicit_aesthetic,
        identity_evaluations=identities,
        preferred_aesthetics=preferred_aesthetics,
        disliked_aesthetics=disliked_aesthetics,
        style_type=style_type,
        cleared_aesthetic_preferences=cleared_aesthetic_preferences,
        learning_controls=learning_controls,
        knowledge_result=knowledge_result,
        is_synthetic=is_synthetic,
    )

    # Knowledge eligibility summary
    items = knowledge_result.items if knowledge_result is not None else ()
    aesthetic_items = [
        it for it in items
        if it.domain == "aesthetic" or it.identity.entity_kind == "aesthetic" or (it.doc_id or "").startswith("rule-k12-")
    ]
    if is_synthetic:
        elig_dim = DimensionEvaluation(
            dimension="knowledge_eligibility",
            status=NOT_EVALUATED,
            is_synthetic=True,
            reasons=("synthetic_aesthetic_evaluation",),
        )
    elif any(it.doc_id is not None and not it.eligibility.eligible for it in aesthetic_items):
        inel = next(it for it in aesthetic_items if it.doc_id is not None and not it.eligibility.eligible)
        elig_dim = DimensionEvaluation(
            dimension="knowledge_eligibility",
            status=INELIGIBLE_KNOWLEDGE,
            consumed_knowledge_fields=(inel.doc_id,) if inel.doc_id else (),
            policy_blockers=(inel.eligibility.reason,),
            reasons=(GAP_INELIGIBLE_EVIDENCE,),
        )
    elif any(it.eligibility.eligible for it in aesthetic_items):
        elig_dim = DimensionEvaluation(
            dimension="knowledge_eligibility",
            status=SUPPORTED_FEASIBLE,
            consumed_knowledge_fields=tuple(it.doc_id for it in aesthetic_items if it.eligibility.eligible and it.doc_id),
            reasons=("internal_published_ffo_aesthetic_identity_eligible",),
        )
    else:
        elig_dim = DimensionEvaluation(
            dimension="knowledge_eligibility",
            status=UNKNOWN,
            reasons=(GAP_MISSING_APPLICABLE_PRINCIPLE,),
        )

    consumed = tuple(dict.fromkeys([*char_rules, *compat_rules]))
    limitations: list[str] = []
    if summary.single_component_label_only:
        limitations.append("single_component_aesthetic_label_does_not_classify_outfit")
    if char_dim.status == INELIGIBLE_KNOWLEDGE:
        limitations.append("k12_aesthetic_visual_characteristics_draft_only")

    return AestheticEvaluationResult(
        candidate_id=candidate_id,
        is_synthetic=is_synthetic,
        identity_evaluations=identities,
        characteristics_summary=summary,
        aesthetic_identity_resolution=id_dim,
        aesthetic_characteristics_coverage=char_dim,
        outfit_aesthetic_compatibility=compat_dim,
        personal_aesthetic_preference_alignment=pref_dim,
        knowledge_eligibility=elig_dim,
        consumed_rules=consumed,
        limitations=tuple(dict.fromkeys(limitations)),
    )
