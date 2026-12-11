"""Shared Materials and Construction Intelligence (Module 4 — D3.6).

Pure Python (BA-3: no FastAPI, no SQLAlchemy, no HTTP, no DB/file I/O,
no environment reads, no hidden wall-clock calls, and no imports from
`app.application` or `app.infrastructure`).

Design boundaries (D3.6):
- Reuses D1 `DecisionContext`, `KnowledgeResolver`, `CombinedDecisionInput`,
  D2 `DimensionEvaluation` / `VALID_DIMENSION_STATUSES`, and existing
  published FFO material/textile terms and relationships
  (`term-cotton`, `term-denim`, `term-leather`, `term-linen`, `term-polyester`,
  `term-silk`, `term-wool`, `term-chiffon`, `term-satin`, `term-tweed`,
  `term-twill`, `term-velvet`, `rel-denim-made-from-cotton`).
- Preserves strict distinctions between fiber/base material (`material`),
  fabric/textile (`textile`), construction (`construction`), and finish (`finish`).
  Never treats `denim`, `cotton`, and `woven` as equivalent concepts.
- Preserves separate material composition states:
  `verified_product_composition`, `wardrobe_item_observation`,
  `explicit_candidate_material`, `generic_canonical_material`,
  `generic_made_from_relationship`, `inferred_material`, and `unknown_composition`.
- Generic `MADE_FROM` relationships (e.g. `rel-denim-made-from-cotton`) or
  generic FFO concept attributes (e.g. `term-chelsea-boots.material="leather"`)
  NEVER establish verified product composition or 100% purity.
- Distinguishes general material tendencies from verified product performance;
  never assumes every cotton garment is breathable, every leather product is
  waterproof, or every knit has the same stretch.
- Keeps medical suitability, allergy safety, and skin sensitivity outside the
  evaluator scope (`POLICY_BLOCKED`), preserving POL-14, POL-15, POL-18, POL-19.
- Keeps `customer_eligible=False` while production gates remain dormant, fails
  closed on `draft`/`reviewed`/`deprecated` FFO documents, and isolates
  `test_only` receipts.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
import re
from typing import Any

from app.domain.learning_controls import LearningControls
from app.domain.services.appearance_evaluation import (
    CONFLICTING_INFORMATION,
    GAP_INELIGIBLE_EVIDENCE,
    GAP_MISSING_CANDIDATE_CONSTRUCTION,
    GAP_UNRESOLVED_POLICY,
    INELIGIBLE_KNOWLEDGE,
    INFORMATION_AVAILABLE,
    NOT_EVALUATED,
    POLICY_BLOCKED,
    SUPPORTED_COMPATIBLE,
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

# ---------------------------------------------------------------------------
# Constants & Vocabularies
# ---------------------------------------------------------------------------

REL_DENIM_MADE_FROM_COTTON_ID = "rel-denim-made-from-cotton"
RULE_FIBER_FABRIC_MATERIAL_ID = "rule-fiber-fabric-and-material"
RULE_COMFORT_MOVEMENT_PRACTICALITY_ID = "rule-comfort-movement-and-practicality"
RULE_K11_MATERIAL_TEXTURE_PATTERN_ID = "rule-k11-material-texture-pattern"

MATERIAL_EVALUATION_DIMENSIONS: tuple[str, ...] = (
    "material_identity_resolution",
    "material_composition_state",
    "material_characteristics_and_construction",
    "material_practical_suitability",
    "personal_material_preference_alignment",
    "knowledge_eligibility",
)

COMPOSITION_STATES: tuple[str, ...] = (
    "verified_product_composition",
    "wardrobe_item_observation",
    "explicit_candidate_material",
    "generic_canonical_material",
    "generic_made_from_relationship",
    "inferred_material",
    "unknown_composition",
)

MATERIAL_CHARACTERISTIC_KEYS: tuple[str, ...] = (
    "family",
    "drape",
    "weight",
    "thickness",
    "stretch",
    "structure",
    "texture",
    "warmth",
    "durability",
    "breathability",
    "water_resistance",
    "care",
    "typical_use",
    "finish",
    "construction",
)

_PRACTICAL_MATERIAL_RESTRICTION_TOKENS: tuple[tuple[str, str], ...] = (
    ("no_leather", "leather"),
    ("no_silk", "silk"),
    ("no_nickel", "nickel"),
    ("no_gold", "gold"),
    ("no_wool", "wool"),
    ("no_polyester", "polyester"),
    ("no_linen", "linen"),
    ("no_cotton", "cotton"),
)

_MEDICAL_RESTRICTION_KEYWORDS: tuple[str, ...] = (
    "medical",
    "allergy",
    "allergic",
    "hypoallergenic",
    "skin_sensitivity",
    "sensitive_skin",
    "dermatitis",
    "eczema",
    "orthopedic",
    "orthopaedic",
    "medical_support",
)

_CAPABILITY_REQUIREMENT_TOKENS: tuple[tuple[str, str, str], ...] = (
    ("waterproof_required", "waterproof", "candidate_waterproof_unverified"),
    ("water_resistant_required", "water_resistance", "candidate_water_resistance_unverified"),
    ("breathable_required", "breathable", "candidate_breathability_unverified"),
    ("slip_resistant_required", "slip_resistant", "candidate_slip_resistance_unverified"),
    ("prolonged_walking_required", "prolonged_walking", "candidate_prolonged_walking_unverified"),
)

_PCT_PATTERN = re.compile(r"(\d+(?:\.\d+)?)\s*%\s*([a-zA-Z][a-zA-Z0-9_\-\s]*?)(?=,|/|;|$|\d+\s*%)")


def _norm(value: object) -> str | None:
    if not isinstance(value, str):
        return None
    cleaned = value.strip().lower()
    return cleaned or None


def _norm_key(value: object) -> str | None:
    cleaned = _norm(value)
    if cleaned is None:
        return None
    return cleaned.replace("-", "_").replace(" ", "_")


def _norm_tuple(values: Sequence[str] | str | None) -> tuple[str, ...]:
    if values is None:
        return ()
    if isinstance(values, str):
        nv = _norm(values)
        return (nv,) if nv else ()
    out: list[str] = []
    for v in values:
        nv = _norm(v)
        if nv and nv not in out:
            out.append(nv)
    return tuple(out)


def _tokenize_material_string(raw: str) -> tuple[str, ...]:
    tokens: list[str] = []
    n = _norm(raw)
    if n:
        tokens.append(n)
        for tok in n.replace("/", " ").replace("-", " ").replace(",", " ").split():
            if tok and not tok.endswith("%") and not tok.replace(".", "", 1).isdigit() and tok not in tokens:
                tokens.append(tok)
    return tuple(tokens)


def _parse_composition_input(
    raw_composition: Mapping[str, float | int] | str | None,
) -> tuple[dict[str, float], tuple[str, ...]]:
    """Parse explicit composition percentages when actually supplied."""
    if isinstance(raw_composition, Mapping):
        parsed: dict[str, float] = {}
        for k, v in raw_composition.items():
            nk = _norm(str(k))
            if nk and isinstance(v, (int, float)) and 0.0 < float(v) <= 100.0:
                parsed[nk] = float(v)
        return parsed, tuple(parsed.keys())
    if isinstance(raw_composition, str):
        parsed = {}
        for match in _PCT_PATTERN.finditer(raw_composition):
            pct = float(match.group(1))
            mat = _norm(match.group(2))
            if mat and 0.0 < pct <= 100.0:
                parsed[mat] = pct
        if parsed:
            return parsed, tuple(parsed.keys())
    return {}, ()


# ---------------------------------------------------------------------------
# Contracts
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class MaterialIdentityEvaluation:
    """Resolved canonical identity & distinctions for one material/textile input."""

    raw_material: str
    canonical_id: str | None
    entity_kind: str | None  # "material" (fiber/base) | "textile" (fabric) | None
    resolution_kind: str
    alias_used: str | None
    family: str | None
    construction: str | None
    finish: str | None
    texture: str | None
    characteristics: Mapping[str, Any] = field(default_factory=dict)
    made_from_targets: tuple[str, ...] = ()
    made_from_doc_ids: tuple[str, ...] = ()
    doc_id: str | None = None
    lifecycle_status: str | None = None
    eligible: bool = False
    customer_eligible: bool = False
    internal_inspection_allowed: bool = False
    eligibility_reason: str | None = None
    is_test_only: bool = False


@dataclass(frozen=True)
class MaterialCompositionState:
    """Strict provenance separation for candidate material composition."""

    composition_state: str
    source_kind: str
    verified_materials: tuple[str, ...] = ()
    verified_tokens: tuple[str, ...] = ()
    composition_percentages: Mapping[str, float] = field(default_factory=dict)
    is_partial_composition: bool = False
    is_100_percent_verified: bool = False
    explicit_candidate_materials: tuple[str, ...] = ()
    generic_canonical_materials: tuple[str, ...] = ()
    generic_made_from_materials: tuple[str, ...] = ()
    inferred_materials: tuple[str, ...] = ()
    consumed_knowledge_fields: tuple[str, ...] = ()
    consumed_rules: tuple[str, ...] = ()
    notes: tuple[str, ...] = ()


@dataclass(frozen=True)
class MaterialEvaluationResult:
    """Complete D3.6 pure-domain Material and Construction Intelligence result."""

    candidate_id: str
    identities: tuple[MaterialIdentityEvaluation, ...]
    composition_state: MaterialCompositionState
    material_identity_resolution: DimensionEvaluation
    material_composition_state: DimensionEvaluation
    material_characteristics_and_construction: DimensionEvaluation
    material_practical_suitability: DimensionEvaluation
    personal_material_preference_alignment: DimensionEvaluation
    knowledge_eligibility: DimensionEvaluation
    consumed_rules: tuple[str, ...] = ()
    is_synthetic: bool = False
    is_test_only: bool = False
    customer_eligible: bool = False

    def as_dimension_map(self) -> Mapping[str, DimensionEvaluation]:
        return {
            "material_identity_resolution": self.material_identity_resolution,
            "material_composition_state": self.material_composition_state,
            "material_characteristics_and_construction": self.material_characteristics_and_construction,
            "material_practical_suitability": self.material_practical_suitability,
            "personal_material_preference_alignment": self.personal_material_preference_alignment,
            "knowledge_eligibility": self.knowledge_eligibility,
        }


# ---------------------------------------------------------------------------
# Identity & Relationship Resolution
# ---------------------------------------------------------------------------


def resolve_material_identities(
    materials: Sequence[str],
    knowledge_result: KnowledgeResolutionResult | None,
    *,
    candidate_construction: Sequence[str] | str | None = None,
    candidate_finish: str | None = None,
    candidate_texture: str | None = None,
) -> tuple[MaterialIdentityEvaluation, ...]:
    """Resolve material/textile identities while preserving fiber vs fabric vs construction."""
    items_by_query: dict[str, list[ResolvedKnowledgeItem]] = {}
    if knowledge_result is not None:
        for item in knowledge_result.items:
            req = _norm(item.requested_concept)
            if req:
                items_by_query.setdefault(req, []).append(item)
            cid = _norm(item.identity.canonical_id)
            if cid and cid != req:
                items_by_query.setdefault(cid, []).append(item)

    constructions = _norm_tuple(candidate_construction)
    norm_finish = _norm(candidate_finish)
    norm_texture = _norm(candidate_texture)

    results: list[MaterialIdentityEvaluation] = []
    for raw_mat in materials:
        nmat = _norm(raw_mat)
        if nmat is None:
            continue

        matched_list = items_by_query.get(nmat, [])
        mat_items = [
            it
            for it in matched_list
            if it.identity.entity_kind in ("material", "textile")
            or it.domain in ("garment", "material", "textile")
        ]
        chosen: ResolvedKnowledgeItem | None = None
        for it in mat_items:
            if it.identity.entity_kind in ("material", "textile"):
                chosen = it
                break
        if chosen is None and mat_items:
            chosen = mat_items[0]

        if chosen is None:
            results.append(
                MaterialIdentityEvaluation(
                    raw_material=nmat,
                    canonical_id=None,
                    entity_kind=None,
                    resolution_kind="unknown",
                    alias_used=None,
                    family=None,
                    construction=constructions[0] if constructions else None,
                    finish=norm_finish,
                    texture=norm_texture,
                    eligibility_reason="unresolved_material_concept",
                )
            )
            continue

        internal_ok = bool(chosen.eligibility.eligible and chosen.eligibility.internal_inspection_allowed)
        attrs = dict(chosen.attributes) if internal_ok else {}
        chars: dict[str, Any] = {}
        for k in MATERIAL_CHARACTERISTIC_KEYS:
            if k in attrs and attrs[k] is not None:
                chars[k] = attrs[k]

        made_from_targets: list[str] = []
        made_from_doc_ids: list[str] = []
        if internal_ok:
            for rel in chosen.relationships:
                if (
                    rel.rel_type == "MADE_FROM"
                    and rel.status == "published"
                    and _norm(rel.subject) in (nmat, _norm(chosen.identity.canonical_id))
                    and _norm(rel.object)
                ):
                    target = _norm(rel.object)
                    if target and target not in made_from_targets:
                        made_from_targets.append(target)
                    if rel.doc_id and rel.doc_id not in made_from_doc_ids:
                        made_from_doc_ids.append(rel.doc_id)

        results.append(
            MaterialIdentityEvaluation(
                raw_material=nmat,
                canonical_id=chosen.identity.canonical_id,
                entity_kind=chosen.identity.entity_kind,
                resolution_kind=chosen.identity.resolution_kind,
                alias_used=chosen.identity.alias_used,
                family=_norm(attrs.get("family")),
                construction=constructions[0] if constructions else _norm(attrs.get("construction")),
                finish=norm_finish or _norm(attrs.get("finish")),
                texture=norm_texture or _norm(attrs.get("texture")),
                characteristics=chars,
                made_from_targets=tuple(made_from_targets),
                made_from_doc_ids=tuple(made_from_doc_ids),
                doc_id=chosen.doc_id,
                lifecycle_status=chosen.lifecycle_status,
                eligible=chosen.eligibility.eligible,
                customer_eligible=chosen.eligibility.customer_eligible,
                internal_inspection_allowed=internal_ok,
                eligibility_reason=chosen.eligibility.reason,
                is_test_only=("test_only_isolated_trust" in chosen.eligibility.restrictions),
            )
        )

    return tuple(results)


# ---------------------------------------------------------------------------
# Composition Resolution (Strict Provenance Separation)
# ---------------------------------------------------------------------------


def resolve_material_composition(
    *,
    source_kind: str,
    candidate_materials: Sequence[str] = (),
    composition_percentages: Mapping[str, float | int] | str | None = None,
    inferred_materials: Sequence[str] = (),
    generic_ffo_materials: Sequence[tuple[str, str | None]] = (),
    identities: Sequence[MaterialIdentityEvaluation] = (),
    matched_items: Sequence[ResolvedKnowledgeItem] = (),
) -> MaterialCompositionState:
    """Resolve material composition while keeping verified, observed, generic, and inferred states separate."""
    pct_map, pct_mats = _parse_composition_input(composition_percentages)
    explicit_mats = list(_norm_tuple(candidate_materials))
    for pm in pct_mats:
        if pm not in explicit_mats:
            explicit_mats.append(pm)

    explicit_tokens: list[str] = []
    for em in explicit_mats:
        for tok in _tokenize_material_string(em):
            if tok not in explicit_tokens:
                explicit_tokens.append(tok)

    consumed_fields: list[str] = []
    consumed_rules: list[str] = []
    notes: list[str] = []

    generic_mats: list[str] = []
    for gm, doc_id in generic_ffo_materials:
        ngm = _norm(gm)
        if ngm and ngm not in generic_mats:
            generic_mats.append(ngm)
        if doc_id and not explicit_mats:
            consumed_fields.append(f"{doc_id}.material")
            if doc_id not in consumed_rules:
                consumed_rules.append(doc_id)

    # Collect published MADE_FROM associations separately from verified composition
    made_from_mats: list[str] = []
    for ident in identities:
        if not ident.internal_inspection_allowed:
            continue
        for target, rel_doc_id in zip(ident.made_from_targets, ident.made_from_doc_ids):
            if target not in explicit_tokens and target not in made_from_mats:
                made_from_mats.append(target)
            if rel_doc_id:
                consumed_fields.append(f"{rel_doc_id}.MADE_FROM")
                if rel_doc_id not in consumed_rules:
                    consumed_rules.append(rel_doc_id)

    for item in matched_items:
        if not (item.eligibility.eligible and item.eligibility.internal_inspection_allowed):
            continue
        for rel in item.relationships:
            if (
                rel.rel_type == "MADE_FROM"
                and rel.status == "published"
                and _norm(rel.subject) in explicit_tokens
                and _norm(rel.object)
            ):
                target = _norm(rel.object)
                if target and target not in explicit_tokens and target not in made_from_mats:
                    made_from_mats.append(target)
                if rel.doc_id:
                    consumed_fields.append(f"{rel.doc_id}.MADE_FROM")
                    if rel.doc_id not in consumed_rules:
                        consumed_rules.append(rel.doc_id)

    inferred_list = list(_norm_tuple(inferred_materials))

    total_pct = sum(pct_map.values()) if pct_map else 0.0
    is_partial = bool(pct_map) and total_pct < 99.9
    is_100_verified = bool(len(pct_map) == 1 and total_pct >= 99.9)

    is_operational = source_kind in ("catalog_product", "wardrobe_item")

    if explicit_mats:
        if source_kind == "catalog_product":
            state = "verified_product_composition"
        elif source_kind == "wardrobe_item":
            state = "wardrobe_item_observation"
        else:
            state = "explicit_candidate_material"
        if made_from_mats:
            notes.append("generic_made_from_kept_separate_from_verified_composition")
        if is_partial:
            notes.append("partial_composition_remaining_constituents_unknown")
        return MaterialCompositionState(
            composition_state=state,
            source_kind=source_kind,
            verified_materials=tuple(explicit_mats),
            verified_tokens=tuple(explicit_tokens),
            composition_percentages=pct_map,
            is_partial_composition=is_partial,
            is_100_percent_verified=is_100_verified,
            explicit_candidate_materials=tuple(explicit_mats),
            generic_canonical_materials=tuple(generic_mats),
            generic_made_from_materials=tuple(made_from_mats),
            inferred_materials=tuple(inferred_list),
            consumed_knowledge_fields=tuple(dict.fromkeys(consumed_fields)),
            consumed_rules=tuple(dict.fromkeys(consumed_rules)),
            notes=tuple(notes),
        )

    if generic_mats and not is_operational:
        # Generic FFO concept (e.g. ffo_concept "chelsea-boots") has generic canonical material,
        # which is NOT verified product composition.
        notes.append("generic_canonical_material_not_verified_product_composition")
        return MaterialCompositionState(
            composition_state="generic_canonical_material",
            source_kind=source_kind,
            verified_materials=(),
            verified_tokens=(),
            generic_canonical_materials=tuple(generic_mats),
            generic_made_from_materials=tuple(made_from_mats),
            inferred_materials=tuple(inferred_list),
            consumed_knowledge_fields=tuple(dict.fromkeys(consumed_fields)),
            consumed_rules=tuple(dict.fromkeys(consumed_rules)),
            notes=tuple(notes),
        )

    if made_from_mats:
        notes.append("generic_made_from_relationship_only")
        return MaterialCompositionState(
            composition_state="generic_made_from_relationship",
            source_kind=source_kind,
            verified_materials=(),
            verified_tokens=(),
            generic_canonical_materials=tuple(generic_mats),
            generic_made_from_materials=tuple(made_from_mats),
            inferred_materials=tuple(inferred_list),
            consumed_knowledge_fields=tuple(dict.fromkeys(consumed_fields)),
            consumed_rules=tuple(dict.fromkeys(consumed_rules)),
            notes=tuple(notes),
        )

    if inferred_list:
        notes.append("inferred_material_not_promoted_to_verified")
        return MaterialCompositionState(
            composition_state="inferred_material",
            source_kind=source_kind,
            verified_materials=(),
            verified_tokens=(),
            generic_canonical_materials=tuple(generic_mats),
            inferred_materials=tuple(inferred_list),
            consumed_knowledge_fields=tuple(dict.fromkeys(consumed_fields)),
            consumed_rules=tuple(dict.fromkeys(consumed_rules)),
            notes=tuple(notes),
        )

    if generic_mats and is_operational:
        notes.append("generic_ffo_material_not_promoted_to_operational_candidate")

    return MaterialCompositionState(
        composition_state="unknown_composition",
        source_kind=source_kind,
        verified_materials=(),
        verified_tokens=(),
        generic_canonical_materials=tuple(generic_mats),
        consumed_knowledge_fields=tuple(dict.fromkeys(consumed_fields)),
        consumed_rules=tuple(dict.fromkeys(consumed_rules)),
        notes=tuple(notes),
    )


# ---------------------------------------------------------------------------
# Shared Practical Restrictions & Preference Alignment (Reused Across D3.3-D3.6)
# ---------------------------------------------------------------------------


def evaluate_material_practical_restrictions(
    *,
    dimension: str,
    composition_state: MaterialCompositionState,
    practical_restrictions: str | None,
    verified_functional_features: Mapping[str, Any] | None = None,
) -> tuple[DimensionEvaluation | None, tuple[str, ...]]:
    """Shared evaluation of material restrictions, medical boundaries, and verified capabilities.

    Returns `(None, ())` when no material/capability/medical restriction applies so callers
    can continue with budget/occasion checks.
    """
    norm_restr = _norm_key(practical_restrictions) or ""
    if not norm_restr:
        return None, ()

    # 1. Medical suitability, allergy safety, and skin sensitivity are strictly out of scope.
    if any(kw in norm_restr for kw in _MEDICAL_RESTRICTION_KEYWORDS):
        return (
            DimensionEvaluation(
                dimension=dimension,
                status=POLICY_BLOCKED,
                consumed_personal_fields=("lifestyle.practical_restrictions",),
                policy_blockers=("medical_suitability_out_of_scope",),
                reasons=(GAP_UNRESOLVED_POLICY, "medical_and_allergy_suitability_outside_approved_scope"),
            ),
            (),
        )

    verified_tokens = set(composition_state.verified_tokens)
    generic_all = set(composition_state.generic_canonical_materials) | set(
        composition_state.generic_made_from_materials
    )
    consumed_knowledge = list(composition_state.consumed_knowledge_fields)
    consumed_rules = list(composition_state.consumed_rules)

    # 2. Explicit material exclusions (no_leather, no_silk, no_nickel, no_gold, etc.)
    for restr_token, forbidden_mat in _PRACTICAL_MATERIAL_RESTRICTION_TOKENS:
        if restr_token in norm_restr:
            if forbidden_mat in verified_tokens:
                return (
                    DimensionEvaluation(
                        dimension=dimension,
                        status=SUPPORTED_INCOMPATIBLE,
                        rule_id=consumed_rules[0] if consumed_rules else None,
                        consumed_personal_fields=("lifestyle.practical_restrictions",),
                        consumed_knowledge_fields=tuple(consumed_knowledge),
                        reasons=(f"violates_practical_restriction_{restr_token}",),
                    ),
                    tuple(consumed_rules),
                )
            if (
                not verified_tokens
                or forbidden_mat in generic_all
                or composition_state.is_partial_composition
                or forbidden_mat in composition_state.inferred_materials
            ):
                notes: list[str] = []
                if forbidden_mat in composition_state.generic_canonical_materials:
                    notes.append("generic_ffo_material_not_treated_as_verified_product_material")
                if forbidden_mat in composition_state.generic_made_from_materials:
                    notes.append("generic_made_from_not_treated_as_verified_product_material")
                if composition_state.is_partial_composition:
                    notes.append("partial_composition_cannot_prove_absence_of_excluded_material")
                if forbidden_mat in composition_state.inferred_materials:
                    notes.append("inferred_material_not_treated_as_verified_product_material")
                return (
                    DimensionEvaluation(
                        dimension=dimension,
                        status=UNKNOWN,
                        consumed_personal_fields=("lifestyle.practical_restrictions",),
                        consumed_knowledge_fields=tuple(consumed_knowledge),
                        missing_candidate_fields=("material",),
                        reasons=(f"candidate_material_unknown_cannot_verify_{restr_token}",),
                        evidence_notes=tuple(notes),
                    ),
                    tuple(consumed_rules),
                )

    # 3. Required pure/single material composition (e.g. cotton_only, pure_cotton)
    if "cotton_only" in norm_restr or "pure_cotton" in norm_restr:
        if composition_state.is_100_percent_verified and "cotton" in composition_state.composition_percentages:
            return None, tuple(consumed_rules)
        if composition_state.composition_percentages and (
            "cotton" not in composition_state.composition_percentages
            or any(
                k != "cotton" and v > 0
                for k, v in composition_state.composition_percentages.items()
            )
        ):
            return (
                DimensionEvaluation(
                    dimension=dimension,
                    status=SUPPORTED_INCOMPATIBLE,
                    consumed_personal_fields=("lifestyle.practical_restrictions",),
                    consumed_knowledge_fields=tuple(consumed_knowledge),
                    reasons=("violates_cotton_only_verified_composition",),
                ),
                tuple(consumed_rules),
            )
        if composition_state.is_partial_composition:
            return (
                DimensionEvaluation(
                    dimension=dimension,
                    status=UNKNOWN,
                    consumed_personal_fields=("lifestyle.practical_restrictions",),
                    consumed_knowledge_fields=tuple(consumed_knowledge),
                    missing_candidate_fields=("material_composition",),
                    reasons=("partial_composition_cannot_verify_pure_cotton",),
                    evidence_notes=("partial_composition_remaining_constituents_unknown",),
                ),
                tuple(consumed_rules),
            )
        if not verified_tokens or "cotton" not in verified_tokens:
            notes = []
            if "cotton" in composition_state.generic_made_from_materials:
                notes.append("generic_made_from_cotton_does_not_prove_pure_cotton")
            return (
                DimensionEvaluation(
                    dimension=dimension,
                    status=UNKNOWN,
                    rule_id=consumed_rules[0] if consumed_rules else None,
                    consumed_personal_fields=("lifestyle.practical_restrictions",),
                    consumed_knowledge_fields=tuple(consumed_knowledge),
                    missing_candidate_fields=("material_composition",),
                    reasons=("generic_composition_relationship_unverified_for_product",),
                    evidence_notes=tuple(notes),
                ),
                tuple(consumed_rules),
            )

    # 4. Required verified functional characteristics (never assume from material identity)
    features = verified_functional_features or {}
    for restr_key, feat_key, missing_reason in _CAPABILITY_REQUIREMENT_TOKENS:
        if restr_key in norm_restr:
            val = features.get(feat_key)
            if val is None:
                return (
                    DimensionEvaluation(
                        dimension=dimension,
                        status=UNKNOWN,
                        consumed_personal_fields=("lifestyle.practical_restrictions",),
                        missing_candidate_fields=(f"functional_characteristics.{feat_key}",),
                        reasons=(missing_reason,),
                        evidence_notes=("material_identity_does_not_prove_functional_performance",),
                    ),
                    (),
                )
            if val is False:
                return (
                    DimensionEvaluation(
                        dimension=dimension,
                        status=SUPPORTED_INCOMPATIBLE,
                        consumed_personal_fields=("lifestyle.practical_restrictions",),
                        reasons=(f"violates_practical_restriction_{restr_key}",),
                    ),
                    (),
                )

    return None, tuple(consumed_rules)


def evaluate_contextual_material_requirements(
    *,
    candidate_id: str,
    composition_state: MaterialCompositionState,
    practical_restrictions: str | None,
    verified_functional_features: Mapping[str, bool],
) -> tuple[DimensionEvaluation, ...]:
    """Evaluate each represented requirement independently using the D3 rules."""
    normalized = _norm_key(practical_restrictions) or ""
    requirements: dict[str, bool] = {}
    if any(keyword in normalized for keyword in _MEDICAL_RESTRICTION_KEYWORDS):
        requirements["medical"] = False
    for token, _ in _PRACTICAL_MATERIAL_RESTRICTION_TOKENS:
        if token in normalized:
            requirements[token] = composition_state.is_100_percent_verified
    if "cotton_only" in normalized or "pure_cotton" in normalized:
        requirements["cotton_only"] = (
            composition_state.is_100_percent_verified
            and "cotton" in composition_state.composition_percentages
        )
    for token, feature, _ in _CAPABILITY_REQUIREMENT_TOKENS:
        if token in normalized:
            requirements[token] = verified_functional_features.get(feature) is True

    results = []
    for token, verified in requirements.items():
        name = f"practical_restrictions:{candidate_id}:{token}"
        result, _ = evaluate_material_practical_restrictions(
            dimension=name,
            composition_state=composition_state,
            practical_restrictions=token,
            verified_functional_features=verified_functional_features,
        )
        results.append(result if result is not None else DimensionEvaluation(
            name, SUPPORTED_FEASIBLE if verified else UNKNOWN,
            consumed_personal_fields=("lifestyle.practical_restrictions",),
            reasons=("requirement_has_verified_support" if verified else "requirement_unverified",),
        ))
    return tuple(results)


def evaluate_material_preference_alignment(
    *,
    dimension: str,
    composition_state: MaterialCompositionState,
    preferred_materials: Sequence[str] = (),
    excluded_materials: Sequence[str] = (),
    cleared_material_preferences: bool = False,
    learning_controls: LearningControls | None = None,
) -> tuple[DimensionEvaluation, tuple[str, ...]]:
    """Evaluate positive material preferences vs explicit exclusions without generic promotion."""
    pref_set = set(_norm_tuple(preferred_materials))
    excl_set = set(_norm_tuple(excluded_materials))

    if cleared_material_preferences or (not pref_set and not excl_set):
        return (
            DimensionEvaluation(
                dimension=dimension,
                status=UNKNOWN,
                reasons=("material_preferences_cleared_or_absent",) if cleared_material_preferences else ("no_material_preferences_set",),
            ),
            (),
        )

    # LearningControls: when personalization/learning is disabled, explicit preferences still
    # represent user-declared choices, but inferred/learned preference weight is never added.
    _ = learning_controls  # preserved in boundary for trace consistency

    verified_tokens = set(composition_state.verified_tokens)
    consumed_knowledge = list(composition_state.consumed_knowledge_fields)
    consumed_rules = list(composition_state.consumed_rules)

    if not verified_tokens:
        notes: list[str] = []
        if composition_state.generic_made_from_materials:
            notes.append("generic_made_from_not_matched_as_verified_material_preference")
        if composition_state.generic_canonical_materials:
            notes.append("generic_ffo_material_not_matched_as_verified_material_preference")
        return (
            DimensionEvaluation(
                dimension=dimension,
                status=UNKNOWN,
                consumed_knowledge_fields=tuple(consumed_knowledge),
                missing_candidate_fields=("material",),
                reasons=("candidate_material_unknown_for_preference_alignment",),
                evidence_notes=tuple(notes),
            ),
            tuple(consumed_rules),
        )

    matched_excl = sorted(verified_tokens & excl_set)
    matched_pref = sorted(verified_tokens & pref_set)

    if matched_excl and matched_pref:
        return (
            DimensionEvaluation(
                dimension=dimension,
                status=CONFLICTING_INFORMATION,
                rule_id=consumed_rules[0] if consumed_rules else None,
                consumed_personal_fields=(
                    "preferences.explicit_style_preferences.preferred_materials",
                    "preferences.explicit_style_preferences.excluded_materials",
                ),
                consumed_knowledge_fields=tuple(consumed_knowledge),
                reasons=("conflicting_preferred_and_excluded_materials",),
            ),
            tuple(consumed_rules),
        )

    if matched_excl:
        return (
            DimensionEvaluation(
                dimension=dimension,
                status=SUPPORTED_INCOMPATIBLE,
                rule_id=consumed_rules[0] if consumed_rules else None,
                consumed_personal_fields=("preferences.explicit_style_preferences.excluded_materials",),
                consumed_knowledge_fields=tuple(consumed_knowledge),
                reasons=("matches_excluded_material",),
            ),
            tuple(consumed_rules),
        )

    if matched_pref:
        return (
            DimensionEvaluation(
                dimension=dimension,
                status=SUPPORTED_COMPATIBLE,
                rule_id=consumed_rules[0] if consumed_rules else None,
                consumed_personal_fields=("preferences.explicit_style_preferences.preferred_materials",),
                consumed_knowledge_fields=tuple(consumed_knowledge),
                reasons=("matches_preferred_material",),
            ),
            tuple(consumed_rules),
        )

    return (
        DimensionEvaluation(
            dimension=dimension,
            status=UNKNOWN,
            consumed_personal_fields=("preferences.explicit_style_preferences.materials",),
            consumed_knowledge_fields=tuple(consumed_knowledge),
            reasons=("material_preference_neutral_or_unmatched",),
        ),
        tuple(consumed_rules),
    )


# ---------------------------------------------------------------------------
# Standalone D3.6 Material Candidate Evaluator
# ---------------------------------------------------------------------------


def evaluate_material_candidate(
    *,
    candidate_id: str,
    source_kind: str,
    fashion_category: str = "material",
    canonical_id: str | None = None,
    candidate_attrs: Mapping[str, Any] | None = None,
    composition_percentages: Mapping[str, float | int] | str | None = None,
    inferred_materials: Sequence[str] = (),
    matched_items: Sequence[ResolvedKnowledgeItem] = (),
    knowledge_result: KnowledgeResolutionResult | None = None,
    practical_restrictions: str | None = None,
    verified_functional_features: Mapping[str, Any] | None = None,
    preferred_materials: Sequence[str] = (),
    excluded_materials: Sequence[str] = (),
    cleared_material_preferences: bool = False,
    learning_controls: LearningControls | None = None,
    is_synthetic: bool = False,
) -> MaterialEvaluationResult:
    """Evaluate material identity, composition, characteristics, practical restrictions, and preferences."""
    attrs = candidate_attrs or {}
    raw_materials: list[str] = []
    for key in ("upper_material", "material", "metal"):
        val = attrs.get(key)
        if isinstance(val, str) and _norm(val):
            nv = _norm(val)
            if nv and nv not in raw_materials:
                raw_materials.append(nv)
        elif isinstance(val, (list, tuple)):
            for v in val:
                nv = _norm(v)
                if nv and nv not in raw_materials:
                    raw_materials.append(nv)
    if fashion_category == "material" and canonical_id and _norm(canonical_id) not in raw_materials:
        nc = _norm(canonical_id)
        if nc:
            raw_materials.append(nc)

    # Also include composition percentage keys as queried material tokens
    pct_map, pct_mats = _parse_composition_input(composition_percentages)
    for pm in pct_mats:
        if pm not in raw_materials:
            raw_materials.append(pm)

    identities = resolve_material_identities(
        raw_materials,
        knowledge_result,
        candidate_construction=attrs.get("construction"),
        candidate_finish=attrs.get("finish"),
        candidate_texture=attrs.get("texture"),
    )

    # Collect generic FFO materials from matched_items (e.g. term-chelsea-boots -> leather)
    generic_ffo_mats: list[tuple[str, str | None]] = []
    for item in matched_items:
        if not (item.eligibility.eligible and item.eligibility.internal_inspection_allowed):
            continue
        for k in ("upper_material", "material", "metal"):
            val = item.attributes.get(k)
            if isinstance(val, str) and _norm(val):
                generic_ffo_mats.append((_norm(val) or "", item.doc_id))
            elif isinstance(val, (list, tuple)):
                for v in val:
                    if isinstance(v, str) and _norm(v):
                        generic_ffo_mats.append((_norm(v) or "", item.doc_id))

    # Operational product/wardrobe items only have verified composition from their own attributes
    explicit_cand_mats: list[str] = []
    for key in ("upper_material", "material", "metal"):
        val = attrs.get(key)
        if isinstance(val, str) and _norm(val):
            explicit_cand_mats.append(_norm(val) or "")
        elif isinstance(val, (list, tuple)):
            for v in val:
                if isinstance(v, str) and _norm(v):
                    explicit_cand_mats.append(_norm(v) or "")
    if fashion_category == "material" and source_kind == "ffo_concept" and canonical_id and _norm(canonical_id):
        if _norm(canonical_id) not in explicit_cand_mats:
            explicit_cand_mats.append(_norm(canonical_id) or "")

    comp_state = resolve_material_composition(
        source_kind=source_kind,
        candidate_materials=explicit_cand_mats,
        composition_percentages=composition_percentages,
        inferred_materials=inferred_materials,
        generic_ffo_materials=generic_ffo_mats,
        identities=identities,
        matched_items=matched_items,
    )

    # 1. Identity dimension
    any_ineligible = any((not i.eligible) and i.doc_id is not None for i in identities)
    any_eligible = any(i.eligible and i.internal_inspection_allowed for i in identities)
    any_test_only = any(i.is_test_only for i in identities) or any(
        "test_only_isolated_trust" in m.eligibility.restrictions for m in matched_items
    )
    customer_eligible = bool(identities) and all(i.customer_eligible for i in identities)

    if not identities:
        id_dim = DimensionEvaluation(
            dimension="material_identity_resolution",
            status=UNKNOWN,
            missing_candidate_fields=("material",),
            reasons=("no_material_input_provided",),
        )
    elif any_ineligible and not any_eligible:
        id_dim = DimensionEvaluation(
            dimension="material_identity_resolution",
            status=INELIGIBLE_KNOWLEDGE,
            reasons=tuple(
                dict.fromkeys(
                    i.eligibility_reason or GAP_INELIGIBLE_EVIDENCE
                    for i in identities
                    if not i.eligible
                )
            ),
        )
    elif any_eligible:
        id_dim = DimensionEvaluation(
            dimension="material_identity_resolution",
            status=INFORMATION_AVAILABLE,
            consumed_knowledge_fields=tuple(
                dict.fromkeys(f"{i.doc_id}.{i.entity_kind or 'material'}" for i in identities if i.doc_id and i.eligible)
            ),
            reasons=("material_identity_resolved",),
        )
    else:
        id_dim = DimensionEvaluation(
            dimension="material_identity_resolution",
            status=UNKNOWN,
            reasons=("unresolved_material_identity",),
        )

    # 2. Composition state dimension
    comp_status = (
        INFORMATION_AVAILABLE
        if comp_state.composition_state in (
            "verified_product_composition",
            "wardrobe_item_observation",
            "explicit_candidate_material",
        )
        else UNKNOWN
    )
    comp_dim = DimensionEvaluation(
        dimension="material_composition_state",
        status=comp_status,
        consumed_knowledge_fields=comp_state.consumed_knowledge_fields,
        reasons=(comp_state.composition_state,),
        evidence_notes=comp_state.notes,
    )

    # 3. Characteristics and construction dimension
    char_fields: list[str] = []
    char_rules: list[str] = []
    for ident in identities:
        if not ident.internal_inspection_allowed or not ident.doc_id:
            continue
        for k in ident.characteristics:
            char_fields.append(f"{ident.doc_id}.{k}")
        if ident.doc_id not in char_rules:
            char_rules.append(ident.doc_id)

    has_m4_8_limitation = fashion_category == "accessory" and bool(attrs.get("construction"))
    if has_m4_8_limitation:
        char_dim = DimensionEvaluation(
            dimension="material_characteristics_and_construction",
            status=UNSUPPORTED_KNOWLEDGE,
            policy_blockers=("m4_8_accessory_construction_unrepresentable_in_schema",),
            consumed_knowledge_fields=tuple(dict.fromkeys(char_fields)),
            reasons=(GAP_MISSING_CANDIDATE_CONSTRUCTION, "m4_8_accessory_construction_unrepresentable_in_schema"),
        )
    elif any_ineligible and not any_eligible:
        char_dim = DimensionEvaluation(
            dimension="material_characteristics_and_construction",
            status=INELIGIBLE_KNOWLEDGE,
            reasons=(GAP_INELIGIBLE_EVIDENCE,),
        )
    elif char_fields or any(attrs.get(k) for k in ("construction", "finish", "texture")):
        char_dim = DimensionEvaluation(
            dimension="material_characteristics_and_construction",
            status=INFORMATION_AVAILABLE,
            consumed_knowledge_fields=tuple(dict.fromkeys(char_fields)),
            reasons=("material_characteristics_available",),
            evidence_notes=("general_material_tendencies_distinct_from_verified_product_performance",),
        )
    else:
        char_dim = DimensionEvaluation(
            dimension="material_characteristics_and_construction",
            status=UNKNOWN,
            reasons=("no_supported_material_characteristics_available",),
        )

    # 4. Practical suitability dimension
    prac_override, prac_rules = evaluate_material_practical_restrictions(
        dimension="material_practical_suitability",
        composition_state=comp_state,
        practical_restrictions=practical_restrictions,
        verified_functional_features=verified_functional_features,
    )
    if prac_override is not None:
        prac_dim = prac_override
    elif comp_state.verified_materials:
        prac_dim = DimensionEvaluation(
            dimension="material_practical_suitability",
            status=INFORMATION_AVAILABLE,
            consumed_knowledge_fields=comp_state.consumed_knowledge_fields,
            reasons=("no_material_practical_restriction_violated",),
        )
    else:
        prac_dim = DimensionEvaluation(
            dimension="material_practical_suitability",
            status=UNKNOWN,
            reasons=("material_practical_suitability_unverified",),
        )

    # 5. Preference alignment dimension
    pref_dim, pref_rules = evaluate_material_preference_alignment(
        dimension="personal_material_preference_alignment",
        composition_state=comp_state,
        preferred_materials=preferred_materials,
        excluded_materials=excluded_materials,
        cleared_material_preferences=cleared_material_preferences,
        learning_controls=learning_controls,
    )

    # 6. Knowledge eligibility dimension
    if is_synthetic:
        elig_dim = DimensionEvaluation(
            dimension="knowledge_eligibility",
            status=NOT_EVALUATED,
            is_synthetic=True,
            reasons=("synthetic_material_evaluation_isolated",),
        )
    elif any_eligible and not any_ineligible:
        elig_dim = DimensionEvaluation(
            dimension="knowledge_eligibility",
            status=SUPPORTED_FEASIBLE if not any_test_only else INELIGIBLE_KNOWLEDGE,
            reasons=("published_material_knowledge_eligible_internal_only",)
            if not any_test_only
            else ("isolated_test_only_knowledge_receipt",),
        )
    elif any_ineligible:
        elig_dim = DimensionEvaluation(
            dimension="knowledge_eligibility",
            status=INELIGIBLE_KNOWLEDGE,
            reasons=("material_knowledge_ineligible_fail_closed",),
        )
    else:
        elig_dim = DimensionEvaluation(
            dimension="knowledge_eligibility",
            status=UNKNOWN,
            reasons=("no_material_knowledge_matched",),
        )

    all_rules = tuple(
        dict.fromkeys(
            [
                *comp_state.consumed_rules,
                *char_rules,
                *prac_rules,
                *pref_rules,
            ]
        )
    )

    return MaterialEvaluationResult(
        candidate_id=candidate_id,
        identities=identities,
        composition_state=comp_state,
        material_identity_resolution=id_dim,
        material_composition_state=comp_dim,
        material_characteristics_and_construction=char_dim,
        material_practical_suitability=prac_dim,
        personal_material_preference_alignment=pref_dim,
        knowledge_eligibility=elig_dim,
        consumed_rules=all_rules,
        is_synthetic=is_synthetic,
        is_test_only=any_test_only,
        customer_eligible=customer_eligible,
    )
