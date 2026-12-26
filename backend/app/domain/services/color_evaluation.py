"""Color and Palette Intelligence (Module 4 — D3.2).

Pure Python (BA-3: no FastAPI, no SQLAlchemy, no HTTP, no DB/file I/O,
no environment reads, no hidden wall-clock calls, and no imports from
`app.application` or `app.infrastructure`).

Design boundaries (D3.2):
- Reuses D1 `DecisionContext`, `KnowledgeResolver`, `CombinedDecisionInput`,
  D2 `DimensionEvaluation` / `VALID_DIMENSION_STATUSES`, D2.5
  `SkinAppearanceResult`, and existing operational palette/neutral-pairing
  primitives (`analysis_rules._PALETTE_COLOR_SETS`, `_is_neutral_color`).
- Resolves canonical color identities, aliases, semantic families, and
  published FFO color characteristics (`temperature`, `relationships`,
  `operational_database_code`, `finish`) without fabricating missing
  saturation/lightness/harmony rules.
- Preserves the distinction between exact/alias color preferences and broad
  semantic color-family preferences, and never lets a broad family match
  override an explicit dislike of the candidate color.
- Preserves D2.5 `SkinAppearanceResult` evidence and `APP-08` non-medical
  restrictions without inventing seasonal color analysis or skin-tone tables.
- Keeps `customer_eligible=False` while K9 production gates remain dormant,
  fails closed on `draft`/`reviewed`/`deprecated` FFO documents, and isolates
  `test_only` receipts.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from app.domain.services.analysis_rules import (
    _PALETTE_COLOR_SETS,
    _is_neutral_color,
)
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
    DimensionEvaluation,
)
from app.domain.services.knowledge_resolver import (
    KnowledgeResolutionResult,
    ResolvedKnowledgeItem,
)
from app.domain.services.skin_evaluation import SkinAppearanceResult

# ---------------------------------------------------------------------------
# Constants & Vocabularies
# ---------------------------------------------------------------------------

PALETTE_VOCABULARY_RULE_ID = "rule-color-palette-vocabulary"
COLOR_RELATIONSHIPS_RULE_ID = "rule-color-relationships-and-combinations"
COLOR_PERSONAL_HARMONY_RULE_ID = "rule-color-personal-harmony"
COLOR_APPEARANCE_COORDINATION_RULE_ID = "rule-color-appearance-coordination"
COLOR_MATERIAL_FINISH_LIGHTING_RULE_ID = "rule-color-material-finish-lighting"

COLOR_EVALUATION_DIMENSIONS: tuple[str, ...] = (
    "color_identity_resolution",
    "palette_membership",
    "outfit_color_compatibility",
    "personal_color_preference_alignment",
    "skin_color_relationship",
    "knowledge_eligibility",
)


def _norm(value: object) -> str | None:
    if not isinstance(value, str):
        return None
    cleaned = value.strip().lower()
    return cleaned or None


def _norm_code(value: object) -> str | None:
    norm = _norm(value)
    if norm is None:
        return None
    return norm.replace("-", "_").replace(" ", "_")


# ---------------------------------------------------------------------------
# Contracts
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class ColorIdentityEvaluation:
    """Resolved FFO and operational identity for a single color input."""

    raw_color: str
    canonical_id: str | None
    resolution_kind: str
    alias_used: str | None
    semantic_family: str | None
    temperature: str | None
    relationships: tuple[str, ...]
    saturation: str | None
    lightness_value: str | None
    finish: str | None
    operational_database_code: str | None
    doc_id: str | None
    lifecycle_status: str | None
    eligible: bool
    customer_eligible: bool
    internal_inspection_allowed: bool
    eligibility_reason: str | None
    is_test_only: bool


@dataclass(frozen=True)
class ColorPreferenceEvaluationResult:
    """Preference alignment result separating exact/alias vs broad family matches."""

    dimension: DimensionEvaluation
    match_kind: str
    consumed_rules: tuple[str, ...]
    consumed_knowledge_fields: tuple[str, ...]


@dataclass(frozen=True)
class ColorEvaluationResult:
    """Non-scored, dimension-separated color & palette evaluation."""

    candidate_id: str
    classification: str
    internal_eligible: bool
    customer_eligible: bool
    color_identities: tuple[ColorIdentityEvaluation, ...]
    color_identity_resolution: DimensionEvaluation
    palette_membership: DimensionEvaluation
    outfit_color_compatibility: DimensionEvaluation
    personal_color_preference_alignment: DimensionEvaluation
    skin_color_relationship: DimensionEvaluation
    knowledge_eligibility: DimensionEvaluation
    preference_match_kind: str
    consumed_rules: tuple[str, ...]
    d2_connections_used: tuple[str, ...]
    unknown_or_missing_inputs: tuple[str, ...]
    policy_or_knowledge_blockers: tuple[str, ...]


# ---------------------------------------------------------------------------
# Identity Resolution
# ---------------------------------------------------------------------------


def _find_color_item(
    raw_color: str,
    knowledge_result: KnowledgeResolutionResult | None,
) -> ResolvedKnowledgeItem | None:
    if knowledge_result is None:
        return None
    raw_norm = _norm(raw_color)
    if not raw_norm:
        return None
    for item in knowledge_result.items:
        if item.domain != "color":
            continue
        req_norm = _norm(item.requested_concept)
        canon_norm = _norm(item.identity.canonical_id)
        if req_norm == raw_norm or canon_norm == raw_norm:
            return item
    return None


def resolve_color_identities(
    colors: Sequence[str],
    knowledge_result: KnowledgeResolutionResult | None,
) -> tuple[ColorIdentityEvaluation, ...]:
    """Resolve each color against KnowledgeResolver output without fabrication."""
    resolved: list[ColorIdentityEvaluation] = []
    seen_raw: set[str] = set()
    for raw in colors:
        raw_norm = _norm(raw)
        if not raw_norm or raw_norm in seen_raw:
            continue
        seen_raw.add(raw_norm)
        item = _find_color_item(raw_norm, knowledge_result)
        if item is None:
            resolved.append(
                ColorIdentityEvaluation(
                    raw_color=raw_norm,
                    canonical_id=None,
                    resolution_kind="unknown",
                    alias_used=None,
                    semantic_family=None,
                    temperature=None,
                    relationships=(),
                    saturation=None,
                    lightness_value=None,
                    finish=None,
                    operational_database_code=None,
                    doc_id=None,
                    lifecycle_status=None,
                    eligible=False,
                    customer_eligible=False,
                    internal_inspection_allowed=False,
                    eligibility_reason="knowledge_not_queried",
                    is_test_only=False,
                )
            )
            continue

        elig = item.eligibility
        is_usable = bool(elig.eligible and elig.internal_inspection_allowed)
        attrs = item.attributes if is_usable else {}
        raw_rels = attrs.get("relationships") or ()
        rels = tuple(str(r).strip() for r in raw_rels if isinstance(r, str) and str(r).strip())
        resolved.append(
            ColorIdentityEvaluation(
                raw_color=raw_norm,
                canonical_id=_norm(item.identity.canonical_id),
                resolution_kind=item.identity.resolution_kind,
                alias_used=(
                    _norm(item.identity.alias_used)
                    or (
                        raw_norm
                        if item.identity.resolution_kind == "equivalent"
                        and _norm(item.identity.canonical_id) != raw_norm
                        else None
                    )
                ),
                semantic_family=_norm(attrs.get("semantic_family")),
                temperature=_norm(attrs.get("temperature")),
                relationships=rels,
                saturation=_norm(attrs.get("saturation")),
                lightness_value=_norm(attrs.get("lightness") or attrs.get("value")),
                finish=_norm(attrs.get("finish")),
                operational_database_code=_norm(attrs.get("operational_database_code")),
                doc_id=item.doc_id,
                lifecycle_status=item.lifecycle_status,
                eligible=elig.eligible,
                customer_eligible=elig.customer_eligible,
                internal_inspection_allowed=elig.internal_inspection_allowed,
                eligibility_reason=elig.reason,
                is_test_only=("test_only_isolated_trust" in elig.restrictions),
            )
        )
    return tuple(resolved)


def _evaluate_color_identity_dimension(
    identities: Sequence[ColorIdentityEvaluation],
) -> DimensionEvaluation:
    if not identities:
        return DimensionEvaluation(
            dimension="color_identity_resolution",
            status=UNKNOWN,
            missing_candidate_fields=("color",),
            reasons=(GAP_MISSING_CANDIDATE_CONSTRUCTION,),
        )

    doc_refs = tuple(i.doc_id for i in identities if i.doc_id)
    if any(i.is_test_only for i in identities):
        return DimensionEvaluation(
            dimension="color_identity_resolution",
            status=POLICY_BLOCKED,
            consumed_knowledge_fields=doc_refs,
            policy_blockers=("test_only_receipt_isolated_from_customer",),
            reasons=("test_only_color_identity_isolated",),
        )

    if any(i.resolution_kind in ("unknown", "cross_domain_mismatch") for i in identities):
        unknown_raw = tuple(
            i.raw_color for i in identities if i.resolution_kind in ("unknown", "cross_domain_mismatch")
        )
        return DimensionEvaluation(
            dimension="color_identity_resolution",
            status=UNKNOWN,
            missing_candidate_fields=unknown_raw,
            reasons=("unknown_or_unmapped_color",),
        )

    if any(i.resolution_kind == "ambiguous" for i in identities):
        return DimensionEvaluation(
            dimension="color_identity_resolution",
            status=CONFLICTING_INFORMATION,
            reasons=("ambiguous_color_identity",),
        )

    if any(not i.eligible or not i.internal_inspection_allowed for i in identities):
        blockers = tuple(
            sorted({i.eligibility_reason for i in identities if not i.eligible and i.eligibility_reason})
        )
        return DimensionEvaluation(
            dimension="color_identity_resolution",
            status=INELIGIBLE_KNOWLEDGE,
            consumed_knowledge_fields=doc_refs,
            policy_blockers=blockers or ("ineligible_color_knowledge",),
            reasons=(GAP_INELIGIBLE_EVIDENCE,),
        )

    return DimensionEvaluation(
        dimension="color_identity_resolution",
        status=INFORMATION_AVAILABLE,
        consumed_knowledge_fields=doc_refs,
        reasons=("eligible_color_identity_resolved",),
        evidence_notes=("internal_eligible_published_ffo_color_term",),
    )


# ---------------------------------------------------------------------------
# Personal Color Preference Alignment
# ---------------------------------------------------------------------------


def _resolve_preference_terms(
    terms: Sequence[str],
    knowledge_result: KnowledgeResolutionResult | None,
) -> dict[str, set[str]]:
    """Map raw preference strings to their normalized and canonical FFO forms."""
    direct: set[str] = set()
    canonical: set[str] = set()
    for raw in terms:
        norm = _norm(raw)
        if not norm:
            continue
        direct.add(norm)
        item = _find_color_item(norm, knowledge_result)
        if item is not None and item.eligibility.eligible and item.eligibility.internal_inspection_allowed:
            canon = _norm(item.identity.canonical_id)
            if canon:
                canonical.add(canon)
    return {"direct": direct, "canonical": canonical}


def evaluate_color_preference_alignment(
    identities: Sequence[ColorIdentityEvaluation],
    *,
    preferred_colors: Sequence[str],
    disliked_colors: Sequence[str],
    knowledge_result: KnowledgeResolutionResult | None = None,
    temporary_preferred_colors: Sequence[str] | None = None,
    temporary_disliked_colors: Sequence[str] | None = None,
    cleared_color_preferences: bool = False,
) -> ColorPreferenceEvaluationResult:
    """Evaluate personal color preferences while separating exact vs broad family matches.

    Invariants:
    - Explicit dislike of the exact/alias candidate color is NEVER overridden
      by a broad semantic_family preference (e.g. liking "blue" does not
      override disliking "navy").
    - Broad family preference ("blue" -> "navy") is explicitly distinguished
      from exact/alias preference ("navy" / "wine" -> "burgundy").
    - Exact preference conflicting with a broad family dislike is reported as
      CONFLICTING_INFORMATION rather than silently overridden.
    """
    eff_preferred = list(preferred_colors)
    if temporary_preferred_colors:
        for c in temporary_preferred_colors:
            nc = _norm(c)
            if nc and nc not in eff_preferred:
                eff_preferred.append(nc)

    eff_disliked = list(disliked_colors)
    if temporary_disliked_colors:
        for c in temporary_disliked_colors:
            nc = _norm(c)
            if nc and nc not in eff_disliked:
                eff_disliked.append(nc)

    if not eff_preferred and not eff_disliked:
        return ColorPreferenceEvaluationResult(
            dimension=DimensionEvaluation(
                dimension="personal_color_preference_alignment",
                status=UNKNOWN,
                missing_personal_fields=("preferences.explicit_style_preferences.colors",),
                reasons=(
                    ("explicit_color_preferences_cleared",)
                    if cleared_color_preferences
                    else (GAP_MISSING_PERSONAL_INFO,)
                ),
            ),
            match_kind="none",
            consumed_rules=(),
            consumed_knowledge_fields=(),
        )

    if not identities:
        return ColorPreferenceEvaluationResult(
            dimension=DimensionEvaluation(
                dimension="personal_color_preference_alignment",
                status=UNKNOWN,
                missing_candidate_fields=("color",),
                reasons=(GAP_MISSING_CANDIDATE_CONSTRUCTION,),
            ),
            match_kind="none",
            consumed_rules=(),
            consumed_knowledge_fields=(),
        )

    pref_resolved = _resolve_preference_terms(eff_preferred, knowledge_result)
    dis_resolved = _resolve_preference_terms(eff_disliked, knowledge_result)
    pref_all = pref_resolved["direct"] | pref_resolved["canonical"]
    dis_all = dis_resolved["direct"] | dis_resolved["canonical"]

    consumed_rules: list[str] = []
    consumed_k_fields: list[str] = []
    has_exact_pref = False
    has_alias_pref = False
    has_family_pref = False
    has_family_dislike = False

    for ident in identities:
        exact_tokens = {ident.raw_color}
        if ident.eligible and ident.internal_inspection_allowed:
            if ident.canonical_id:
                exact_tokens.add(ident.canonical_id)
            if ident.operational_database_code:
                exact_tokens.add(ident.operational_database_code)
            if ident.doc_id and ident.doc_id not in consumed_rules:
                consumed_rules.append(ident.doc_id)
            if ident.doc_id:
                consumed_k_fields.append(f"{ident.doc_id}.name")

        # 1. Exact/alias dislike ALWAYS wins (cannot be overridden by family preference)
        if exact_tokens & dis_all:
            is_alias = ident.raw_color not in dis_resolved["direct"]
            return ColorPreferenceEvaluationResult(
                dimension=DimensionEvaluation(
                    dimension="personal_color_preference_alignment",
                    status=SUPPORTED_INCOMPATIBLE,
                    rule_id=consumed_rules[0] if consumed_rules else None,
                    consumed_personal_fields=("preferences.explicit_style_preferences.disliked_colors",),
                    consumed_knowledge_fields=tuple(consumed_k_fields),
                    reasons=("matches_disliked_color",),
                ),
                match_kind="disliked_alias" if is_alias else "disliked_exact",
                consumed_rules=tuple(consumed_rules),
                consumed_knowledge_fields=tuple(consumed_k_fields),
            )

        # 2. Check exact/alias preference
        if exact_tokens & pref_all:
            if ident.raw_color in pref_resolved["direct"]:
                has_exact_pref = True
            else:
                has_alias_pref = True

        # 3. Check broad semantic_family (ONLY from eligible FFO term)
        if ident.eligible and ident.internal_inspection_allowed and ident.semantic_family:
            if ident.semantic_family in dis_all:
                has_family_dislike = True
                if ident.doc_id:
                    consumed_k_fields.append(f"{ident.doc_id}.semantic_family")
            if ident.semantic_family in pref_all:
                has_family_pref = True
                if ident.doc_id:
                    consumed_k_fields.append(f"{ident.doc_id}.semantic_family")

    # Exact preference + family dislike -> explicit conflict
    if (has_exact_pref or has_alias_pref) and has_family_dislike:
        return ColorPreferenceEvaluationResult(
            dimension=DimensionEvaluation(
                dimension="personal_color_preference_alignment",
                status=CONFLICTING_INFORMATION,
                rule_id=consumed_rules[0] if consumed_rules else None,
                consumed_personal_fields=(
                    "preferences.explicit_style_preferences.preferred_colors",
                    "preferences.explicit_style_preferences.disliked_colors",
                ),
                consumed_knowledge_fields=tuple(dict.fromkeys(consumed_k_fields)),
                reasons=("exact_preferred_color_conflicts_with_disliked_family",),
            ),
            match_kind="conflict",
            consumed_rules=tuple(consumed_rules),
            consumed_knowledge_fields=tuple(dict.fromkeys(consumed_k_fields)),
        )

    if has_family_dislike:
        return ColorPreferenceEvaluationResult(
            dimension=DimensionEvaluation(
                dimension="personal_color_preference_alignment",
                status=SUPPORTED_INCOMPATIBLE,
                rule_id=consumed_rules[0] if consumed_rules else None,
                consumed_personal_fields=("preferences.explicit_style_preferences.disliked_colors",),
                consumed_knowledge_fields=tuple(dict.fromkeys(consumed_k_fields)),
                reasons=("matches_disliked_color_family",),
            ),
            match_kind="disliked_family",
            consumed_rules=tuple(consumed_rules),
            consumed_knowledge_fields=tuple(dict.fromkeys(consumed_k_fields)),
        )

    if has_exact_pref or has_alias_pref:
        return ColorPreferenceEvaluationResult(
            dimension=DimensionEvaluation(
                dimension="personal_color_preference_alignment",
                status=SUPPORTED_COMPATIBLE,
                rule_id=consumed_rules[0] if consumed_rules else None,
                consumed_personal_fields=("preferences.explicit_style_preferences.preferred_colors",),
                consumed_knowledge_fields=tuple(dict.fromkeys(consumed_k_fields)),
                reasons=(
                    "matches_preferred_color"
                    if has_exact_pref
                    else "matches_preferred_color_alias",
                ),
            ),
            match_kind="exact" if has_exact_pref else "alias",
            consumed_rules=tuple(consumed_rules),
            consumed_knowledge_fields=tuple(dict.fromkeys(consumed_k_fields)),
        )

    if has_family_pref:
        return ColorPreferenceEvaluationResult(
            dimension=DimensionEvaluation(
                dimension="personal_color_preference_alignment",
                status=SUPPORTED_COMPATIBLE,
                rule_id=consumed_rules[0] if consumed_rules else None,
                consumed_personal_fields=("preferences.explicit_style_preferences.preferred_colors",),
                consumed_knowledge_fields=tuple(dict.fromkeys(consumed_k_fields)),
                reasons=("matches_preferred_color_family",),
                evidence_notes=("broad_color_family_match_does_not_imply_all_shades",),
            ),
            match_kind="family",
            consumed_rules=tuple(consumed_rules),
            consumed_knowledge_fields=tuple(dict.fromkeys(consumed_k_fields)),
        )

    return ColorPreferenceEvaluationResult(
        dimension=DimensionEvaluation(
            dimension="personal_color_preference_alignment",
            status=UNKNOWN,
            consumed_personal_fields=("preferences.explicit_style_preferences.colors",),
            reasons=("no_matching_explicit_color_preference",),
        ),
        match_kind="none",
        consumed_rules=(),
        consumed_knowledge_fields=(),
    )


# ---------------------------------------------------------------------------
# Palette Membership & Multi-Color Outfit Compatibility
# ---------------------------------------------------------------------------


def _find_rule_item(
    rule_id: str,
    knowledge_result: KnowledgeResolutionResult | None,
) -> ResolvedKnowledgeItem | None:
    if knowledge_result is None:
        return None
    for item in knowledge_result.items:
        if item.doc_id == rule_id:
            return item
    return None


def evaluate_palette_membership(
    identities: Sequence[ColorIdentityEvaluation],
    *,
    requested_palette: str | None,
    knowledge_result: KnowledgeResolutionResult | None = None,
) -> tuple[DimensionEvaluation, tuple[str, ...]]:
    """Evaluate palette membership using FFO eligibility + existing operational palette sets."""
    pal_norm = _norm(requested_palette)
    if not pal_norm:
        return (
            DimensionEvaluation(
                dimension="palette_membership",
                status=NOT_EVALUATED,
                reasons=("no_palette_requested",),
            ),
            (),
        )

    if not identities:
        return (
            DimensionEvaluation(
                dimension="palette_membership",
                status=UNKNOWN,
                missing_candidate_fields=("color",),
                reasons=(GAP_MISSING_CANDIDATE_CONSTRUCTION,),
            ),
            (),
        )

    palette_rule = _find_rule_item(PALETTE_VOCABULARY_RULE_ID, knowledge_result)
    if palette_rule is not None and "test_only_isolated_trust" in palette_rule.eligibility.restrictions:
        return (
            DimensionEvaluation(
                dimension="palette_membership",
                status=POLICY_BLOCKED,
                rule_id=PALETTE_VOCABULARY_RULE_ID,
                policy_blockers=("test_only_receipt_isolated_from_customer",),
                reasons=("test_only_palette_rule_isolated",),
            ),
            (PALETTE_VOCABULARY_RULE_ID,),
        )

    if palette_rule is not None and not palette_rule.eligibility.eligible:
        return (
            DimensionEvaluation(
                dimension="palette_membership",
                status=INELIGIBLE_KNOWLEDGE,
                rule_id=PALETTE_VOCABULARY_RULE_ID,
                policy_blockers=(palette_rule.eligibility.reason,),
                reasons=(GAP_INELIGIBLE_EVIDENCE,),
            ),
            (),
        )

    # Reuse existing operational _PALETTE_COLOR_SETS (c02-p/1) when supported
    op_set = _PALETTE_COLOR_SETS.get(pal_norm)
    if op_set is None:
        return (
            DimensionEvaluation(
                dimension="palette_membership",
                status=UNSUPPORTED_KNOWLEDGE,
                reasons=("unsupported_palette_name",),
                evidence_notes=(f"palette_not_in_operational_sets:{pal_norm}",),
            ),
            (),
        )

    codes: list[str] = []
    for ident in identities:
        if ident.resolution_kind in ("unknown", "cross_domain_mismatch"):
            return (
                DimensionEvaluation(
                    dimension="palette_membership",
                    status=UNKNOWN,
                    missing_candidate_fields=(ident.raw_color,),
                    reasons=("unknown_color_for_palette_membership",),
                ),
                (),
            )
        code = _norm_code(ident.operational_database_code or ident.canonical_id or ident.raw_color)
        if code:
            codes.append(code)

    all_in_palette = all(code in op_set for code in codes)
    return (
        DimensionEvaluation(
            dimension="palette_membership",
            status=SUPPORTED_COMPATIBLE if all_in_palette else SUPPORTED_INCOMPATIBLE,
            reasons=(
                f"operational_palette_matched:{pal_norm}"
                if all_in_palette
                else f"operational_palette_mismatch:{pal_norm}",
            ),
            evidence_notes=("operational_palette_set_c02_p1_non_ffo",),
        ),
        (),
    )


def evaluate_outfit_color_compatibility(
    identities: Sequence[ColorIdentityEvaluation],
    *,
    knowledge_result: KnowledgeResolutionResult | None = None,
) -> tuple[DimensionEvaluation, tuple[str, ...]]:
    """Evaluate multi-color compatibility using published NEUTRAL/temp + operational parity."""
    if len(identities) < 2:
        return (
            DimensionEvaluation(
                dimension="outfit_color_compatibility",
                status=NOT_EVALUATED,
                reasons=("single_or_no_color_supplied",),
            ),
            (),
        )

    rel_rule = _find_rule_item(COLOR_RELATIONSHIPS_RULE_ID, knowledge_result)
    if rel_rule is not None and "test_only_isolated_trust" in rel_rule.eligibility.restrictions:
        return (
            DimensionEvaluation(
                dimension="outfit_color_compatibility",
                status=POLICY_BLOCKED,
                rule_id=COLOR_RELATIONSHIPS_RULE_ID,
                policy_blockers=("test_only_receipt_isolated_from_customer",),
                reasons=("test_only_color_relationship_rule_isolated",),
            ),
            (COLOR_RELATIONSHIPS_RULE_ID,),
        )
    if rel_rule is not None and not rel_rule.eligibility.eligible:
        return (
            DimensionEvaluation(
                dimension="outfit_color_compatibility",
                status=INELIGIBLE_KNOWLEDGE,
                rule_id=COLOR_RELATIONSHIPS_RULE_ID,
                policy_blockers=(rel_rule.eligibility.reason,),
                reasons=(GAP_INELIGIBLE_EVIDENCE,),
            ),
            (),
        )

    conditional_claim_fields = tuple(
        f"{rel_rule.doc_id}.claims.{claim.claim_id}"
        for claim in (rel_rule.claims if rel_rule and rel_rule.eligibility.internal_inspection_allowed else ())
    )

    if any(i.resolution_kind in ("unknown", "cross_domain_mismatch") for i in identities):
        return (
            DimensionEvaluation(
                dimension="outfit_color_compatibility",
                status=UNKNOWN,
                missing_candidate_fields=tuple(
                    i.raw_color for i in identities if i.resolution_kind in ("unknown", "cross_domain_mismatch")
                ),
                reasons=("unknown_color_in_outfit_combination",),
            ),
            (),
        )

    # Check neutral status via BOTH published FFO NEUTRAL relationship and operational _is_neutral_color
    consumed_rules: list[str] = []
    consumed_k_fields: list[str] = list(conditional_claim_fields)
    neutral_flags: list[bool] = []
    for ident in identities:
        ffo_neutral = (
            ident.eligible
            and ident.internal_inspection_allowed
            and "NEUTRAL" in ident.relationships
        )
        if ffo_neutral and ident.doc_id:
            if ident.doc_id not in consumed_rules:
                consumed_rules.append(ident.doc_id)
            consumed_k_fields.append(f"{ident.doc_id}.relationships")
        op_code = _norm_code(ident.operational_database_code or ident.canonical_id or ident.raw_color) or ""
        neutral_flags.append(ffo_neutral or _is_neutral_color(op_code))

    has_clash = False
    for idx, is_n1 in enumerate(neutral_flags):
        for is_n2 in neutral_flags[idx + 1 :]:
            if not is_n1 and not is_n2:
                has_clash = True
                break
        if has_clash:
            break

    if not has_clash:
        return (
            DimensionEvaluation(
                dimension="outfit_color_compatibility",
                status=SUPPORTED_COMPATIBLE,
                rule_id=consumed_rules[0] if consumed_rules else None,
                consumed_knowledge_fields=tuple(consumed_k_fields),
                reasons=("neutral_anchored_color_coordination",),
                evidence_notes=(
                    "ffo_neutral_relationship_plus_operational_c02_parity",
                    "conditional_ffo_color_relationship_claims_consumed",
                ),
            ),
            tuple(consumed_rules),
        )

    return (
        DimensionEvaluation(
            dimension="outfit_color_compatibility",
            status=SUPPORTED_INCOMPATIBLE,
            reasons=("non_neutral_color_pair_without_neutral_anchor",),
            evidence_notes=(
                "operational_bright_pair_conflict_c02_parity",
                "conditional_ffo_color_relationship_claims_consumed",
            ),
        ),
        tuple(consumed_rules),
    )


# ---------------------------------------------------------------------------
# Skin Appearance Integration (D2.5)
# ---------------------------------------------------------------------------


def evaluate_skin_color_relationship(
    skin_evaluation: SkinAppearanceResult | None,
    *,
    knowledge_result: KnowledgeResolutionResult | None = None,
) -> tuple[DimensionEvaluation, tuple[str, ...]]:
    """Connect D2.5 SkinAppearanceResult without inventing seasonal or skin-tone tables."""
    if skin_evaluation is None:
        return (
            DimensionEvaluation(
                dimension="skin_color_relationship",
                status=NOT_EVALUATED,
                reasons=("no_skin_evaluation_supplied",),
            ),
            (),
        )

    d2_used = ("d2_5_skin_evaluation.skin_color_relationship",)
    personal_rule = _find_rule_item(COLOR_PERSONAL_HARMONY_RULE_ID, knowledge_result)
    claim_fields = tuple(
        f"{personal_rule.doc_id}.claims.{claim.claim_id}"
        for claim in (personal_rule.claims if personal_rule and personal_rule.eligibility.internal_inspection_allowed else ())
    )
    # Preserve APP-08 non-medical policy blocks and conflict/uncertainty from D2.5
    if skin_evaluation.candidate_evaluations:
        skin_rel = skin_evaluation.candidate_evaluations[0].skin_color_relationship
        return (
            DimensionEvaluation(
                dimension="skin_color_relationship",
                status=skin_rel.status,
                consumed_personal_fields=skin_rel.consumed_personal_fields,
                policy_blockers=skin_rel.policy_blockers,
                reasons=skin_rel.reasons,
                consumed_knowledge_fields=claim_fields,
                evidence_notes=(
                    "connected_d2_5_skin_color_boundary",
                    *(("development_personal_harmony_claims_inform_abstention",) if claim_fields else ()),
                ),
            ),
            d2_used,
        )

    app_rule = _find_rule_item(COLOR_APPEARANCE_COORDINATION_RULE_ID, knowledge_result)
    if app_rule is not None and not app_rule.eligibility.eligible:
        return (
            DimensionEvaluation(
                dimension="skin_color_relationship",
                status=INELIGIBLE_KNOWLEDGE,
                rule_id=COLOR_APPEARANCE_COORDINATION_RULE_ID,
                policy_blockers=(app_rule.eligibility.reason, "APP-08"),
                reasons=(GAP_INELIGIBLE_EVIDENCE,),
            ),
            d2_used,
        )

    return (
        DimensionEvaluation(
            dimension="skin_color_relationship",
            status=POLICY_BLOCKED,
            policy_blockers=("KE8_skin_to_color_draft_only", "APP-08"),
            reasons=(GAP_UNRESOLVED_POLICY,),
            consumed_knowledge_fields=claim_fields,
            evidence_notes=("connected_d2_5_skin_evaluation_no_candidate_queries",),
        ),
        d2_used,
    )


# ---------------------------------------------------------------------------
# Unified Color Candidate Evaluator
# ---------------------------------------------------------------------------


def evaluate_color_candidate(
    *,
    candidate_id: str,
    colors: Sequence[str],
    preferred_colors: Sequence[str],
    disliked_colors: Sequence[str],
    knowledge_result: KnowledgeResolutionResult | None,
    requested_palette: str | None = None,
    skin_evaluation: SkinAppearanceResult | None = None,
    temporary_preferred_colors: Sequence[str] | None = None,
    temporary_disliked_colors: Sequence[str] | None = None,
    cleared_color_preferences: bool = False,
    is_synthetic: bool = False,
) -> ColorEvaluationResult:
    """Evaluate a single color, wardrobe item, or multi-color outfit combination."""
    identities = resolve_color_identities(colors, knowledge_result)
    id_dim = _evaluate_color_identity_dimension(identities)
    pal_dim, pal_rules = evaluate_palette_membership(
        identities,
        requested_palette=requested_palette,
        knowledge_result=knowledge_result,
    )
    outfit_dim, outfit_rules = evaluate_outfit_color_compatibility(
        identities,
        knowledge_result=knowledge_result,
    )
    pref_res = evaluate_color_preference_alignment(
        identities,
        preferred_colors=preferred_colors,
        disliked_colors=disliked_colors,
        knowledge_result=knowledge_result,
        temporary_preferred_colors=temporary_preferred_colors,
        temporary_disliked_colors=temporary_disliked_colors,
        cleared_color_preferences=cleared_color_preferences,
    )
    skin_dim, d2_used = evaluate_skin_color_relationship(
        skin_evaluation,
        knowledge_result=knowledge_result,
    )

    has_test_only = any(i.is_test_only for i in identities)
    all_internal = bool(identities) and all(
        i.eligible and i.internal_inspection_allowed for i in identities
    )
    all_customer = bool(identities) and all(i.customer_eligible for i in identities)
    classification = (
        "synthetic"
        if is_synthetic
        else ("isolated_test_only" if has_test_only else "real")
    )

    if is_synthetic:
        elig_dim = DimensionEvaluation(
            dimension="knowledge_eligibility",
            status=SUPPORTED_CONSTRAINT,
            is_synthetic=True,
            reasons=("isolated_synthetic_color_fixture_not_real_ffo",),
        )
    elif has_test_only:
        elig_dim = DimensionEvaluation(
            dimension="knowledge_eligibility",
            status=POLICY_BLOCKED,
            policy_blockers=("test_only_receipt_isolated_from_customer",),
            reasons=("test_only_color_knowledge_isolated",),
        )
    elif all_customer:
        elig_dim = DimensionEvaluation(
            dimension="knowledge_eligibility",
            status=SUPPORTED_FEASIBLE,
            reasons=("customer_eligible_color_knowledge",),
        )
    elif all_internal:
        elig_dim = DimensionEvaluation(
            dimension="knowledge_eligibility",
            status=SUPPORTED_CONSTRAINT,
            policy_blockers=("dormant_production_guidance_gate",),
            reasons=("missing_trusted_gate",),
            evidence_notes=("internal_eligible_published_ffo_customer_gate_dormant",),
        )
    elif id_dim.status == UNKNOWN:
        elig_dim = DimensionEvaluation(
            dimension="knowledge_eligibility",
            status=UNKNOWN,
            missing_candidate_fields=id_dim.missing_candidate_fields,
            reasons=(GAP_MISSING_APPLICABLE_PRINCIPLE,),
        )
    else:
        elig_dim = DimensionEvaluation(
            dimension="knowledge_eligibility",
            status=INELIGIBLE_KNOWLEDGE,
            policy_blockers=id_dim.policy_blockers,
            reasons=(GAP_INELIGIBLE_EVIDENCE,),
        )

    dims = (
        id_dim,
        pal_dim,
        outfit_dim,
        pref_res.dimension,
        skin_dim,
        elig_dim,
    )
    all_rules = tuple(
        dict.fromkeys([*pal_rules, *outfit_rules, *pref_res.consumed_rules])
    )
    unknown_missing = tuple(
        dict.fromkeys(
            [
                *[f"personal:{f}" for d in dims for f in d.missing_personal_fields],
                *[f"candidate:{f}" for d in dims for f in d.missing_candidate_fields],
            ]
        )
    )
    blockers = tuple(dict.fromkeys([b for d in dims for b in d.policy_blockers]))

    return ColorEvaluationResult(
        candidate_id=candidate_id,
        classification=classification,
        internal_eligible=(not is_synthetic) and all_internal,
        customer_eligible=(not is_synthetic) and all_customer,
        color_identities=identities,
        color_identity_resolution=id_dim,
        palette_membership=pal_dim,
        outfit_color_compatibility=outfit_dim,
        personal_color_preference_alignment=pref_res.dimension,
        skin_color_relationship=skin_dim,
        knowledge_eligibility=elig_dim,
        preference_match_kind=pref_res.match_kind,
        consumed_rules=all_rules,
        d2_connections_used=d2_used,
        unknown_or_missing_inputs=unknown_missing,
        policy_or_knowledge_blockers=blockers,
    )
