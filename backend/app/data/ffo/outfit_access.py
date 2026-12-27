"""Internal K11.1 outfit knowledge access over validated FFO drafts.

No production scoring, API, Flutter, database, or customer eligibility changes.
"""
from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
from typing import Any, Mapping

from app.data.ffo import corpus
from app.data.ffo import garment_access

K11_SUBJECTS = (
    "outfit_fundamentals_composition",
    "garment_combination",
    "outfit_color_coordination",
    "fit_silhouette_proportion",
    "layering",
    "material_texture_pattern",
    "footwear",
    "accessories",
    "complete_appearance",
    "style_identity_aesthetic",
    "occasion_lifestyle_practical",
    "outfit_templates_formulas",
    "wardrobe_based_creation",
    "refinement_transformation_alternatives",
    "evidence_confidence_limitations",
    "feedback_history_learning",
)

SUBJECT_LABELS = {
    "outfit_fundamentals_composition": "Outfit fundamentals and composition",
    "garment_combination": "Garment combination intelligence",
    "outfit_color_coordination": "Outfit color coordination",
    "fit_silhouette_proportion": "Fit, silhouette and proportion coordination",
    "layering": "Layering intelligence",
    "material_texture_pattern": "Material, texture and pattern coordination",
    "footwear": "Footwear intelligence",
    "accessories": "Accessories intelligence",
    "complete_appearance": "Complete appearance coordination",
    "style_identity_aesthetic": "Style identity and aesthetic consistency",
    "occasion_lifestyle_practical": "Occasion, lifestyle and practical coordination",
    "outfit_templates_formulas": "Outfit templates and reusable formulas",
    "wardrobe_based_creation": "Wardrobe-based outfit creation",
    "refinement_transformation_alternatives": "Outfit refinement, transformation and alternatives",
    "evidence_confidence_limitations": "Outfit evidence, confidence and limitations",
    "feedback_history_learning": "Outfit feedback, history and learning",
}

SUBJECT_RULES = {
    "outfit_fundamentals_composition": "rule-k11-outfit-fundamentals",
    "garment_combination": "rule-k11-garment-combination",
    "outfit_color_coordination": "rule-k11-outfit-color-coordination",
    "fit_silhouette_proportion": "rule-k11-fit-silhouette-proportion",
    "layering": "rule-k11-layering",
    "material_texture_pattern": "rule-k11-material-texture-pattern",
    "footwear": "rule-k11-footwear",
    "accessories": "rule-k11-accessories",
    "complete_appearance": "rule-k11-complete-appearance",
    "style_identity_aesthetic": "rule-k11-style-identity-aesthetic",
    "occasion_lifestyle_practical": "rule-k11-occasion-lifestyle-practical",
    "outfit_templates_formulas": "rule-k11-outfit-templates",
    "wardrobe_based_creation": "rule-k11-wardrobe-based-creation",
    "refinement_transformation_alternatives": "rule-k11-refinement-transformation",
    "evidence_confidence_limitations": "rule-k11-evidence-confidence",
    "feedback_history_learning": "rule-k11-feedback-history-learning",
}

FORMULA_RULE_ID = SUBJECT_RULES["outfit_templates_formulas"]
FOOTWEAR_RULE_ID = SUBJECT_RULES["footwear"]
ACCESSORY_RULE_ID = SUBJECT_RULES["accessories"]
COMBINATION_RULE_ID = SUBJECT_RULES["garment_combination"]
LAYERING_RULE_ID = SUBJECT_RULES["layering"]
TRANSFORMATION_RULE_ID = SUBJECT_RULES["refinement_transformation_alternatives"]

COMPOSITION_ROLES = {
    "base_garment": ("base garment", "base layer"),
    "main_garment": ("main garment", "core garment"),
    "supporting_garment": ("supporting garment", "support garment"),
    "full_body_garment": ("full body garment", "full-body garment", "one-piece", "one piece"),
    "top": ("top", "upper garment"),
    "bottom": ("bottom", "lower garment"),
    "outer_layer": ("outer layer", "outerwear", "outer wear", "layer"),
    "intermediate_layer": ("intermediate layer", "middle layer", "mid layer"),
    "footwear": ("footwear", "shoes", "footwear piece"),
    "functional_accessory": ("functional accessory", "utility accessory"),
    "decorative_accessory": ("decorative accessory", "accent accessory"),
    "optional_accent": ("optional accent", "accent"),
    "traditional_component": ("traditional component", "traditional piece"),
}


def _label_key(value: object) -> str:
    if not isinstance(value, str):
        return ""
    return " ".join(value.casefold().replace("-", " ").replace("_", " ").split())


def _ref(doc: dict, index: dict) -> dict:
    return {
        "doc_id": doc["doc_id"],
        "revision": doc["version"],
        "status": doc["status"],
        "customer_eligible": _customer_eligible(doc, index),
    }


def _customer_eligible(doc: dict, index: dict) -> bool:
    if not corpus.is_customer_evidence(doc, index):
        return False
    if doc["doc_type"] == "rule":
        return corpus.is_rankable(doc, index["by_id"], None)
    return True


def concept_identity(
    index: dict, canonical_id: str, entity_kind: str | None = None,
) -> dict | None:
    term = None
    for candidate in index["by_canonical"].values():
        if candidate.get("canonical_id") != canonical_id:
            continue
        if entity_kind is not None and candidate.get("entity_kind") != entity_kind:
            continue
        term = candidate
        break
    if term is None:
        return None
    return {
        **_ref(term, index),
        "canonical_id": canonical_id,
        "entity_kind": term.get("entity_kind"),
        "name": term.get("payload", {}).get("name"),
        "payload": deepcopy(term.get("payload") or {}),
    }


def _unknown(query: object, kind: str = "unknown", canonical_ids: tuple[str, ...] = ()) -> dict:
    return {
        "query": query,
        "resolution": kind,
        "canonical_ids": canonical_ids,
        "identity": None,
    }


def resolve_outfit_concept(
    index: dict, value: object, *, entity_kind: str | None = None,
) -> dict:
    resolution = corpus.resolve_concept(index, value, entity_kind=entity_kind)
    if resolution.kind in ("unknown", "ambiguous"):
        return _unknown(value, resolution.kind, resolution.canonical_ids)
    canonical_id = resolution.canonical_ids[0]
    term = None
    for candidate in index["by_canonical"].values():
        if candidate.get("canonical_id") != canonical_id:
            continue
        if entity_kind is not None and candidate.get("entity_kind") != entity_kind:
            continue
        term = candidate
        break
    if term is None:
        return _unknown(value, resolution.kind, resolution.canonical_ids)
    kind = term.get("entity_kind")
    identity = concept_identity(index, canonical_id, kind)
    key = _label_key(value)
    exact = bool(
        identity
        and key in {_label_key(canonical_id), _label_key(identity.get("name") or "")}
    )
    return {
        "query": value,
        "resolution": "exact" if exact else resolution.kind,
        "canonical_ids": resolution.canonical_ids,
        "identity": identity,
    }


def resolve_composition_role(value: object) -> dict:
    query = value if isinstance(value, str) else ""
    key = _label_key(query)
    if not key:
        return {"query": value, "resolution": "unknown", "canonical_id": None}
    for canonical_id, aliases in COMPOSITION_ROLES.items():
        if key == canonical_id or key in {_label_key(alias) for alias in aliases}:
            return {
                "query": value,
                "resolution": "exact" if key == canonical_id else "alias",
                "canonical_id": canonical_id,
                "operational_category": None,
            }
    return {"query": value, "resolution": "unknown", "canonical_id": None}


def _rule_payload(index: dict, rule_id: str) -> dict:
    doc = index["by_id"].get(rule_id)
    if doc is None or doc.get("doc_type") != "rule":
        return {}
    return doc.get("payload") or {}


def _subtype_match(value: object, subtype: Mapping[str, Any]) -> tuple[str, str] | None:
    key = _label_key(value)
    if not key:
        return None
    subtype_id = subtype.get("id")
    name = subtype.get("name")
    aliases = subtype.get("aliases") or ()
    if key == _label_key(subtype_id):
        return "exact", str(subtype_id)
    if key == _label_key(name):
        return "exact", str(subtype_id)
    if key in {_label_key(alias) for alias in aliases}:
        return "alias", str(subtype_id)
    return None


def _k11_subtype_resolution(
    index: dict, value: object, rule_id: str, *, source_name: str,
) -> dict | None:
    payload = _rule_payload(index, rule_id)
    field = "footwear_subtypes" if source_name == "footwear" else "accessory_subtypes"
    for subtype in payload.get(field) or ():
        match = _subtype_match(value, subtype)
        if match is None:
            continue
        resolution, canonical_id = match
        return {
            "query": value,
            "resolution": resolution,
            "canonical_ids": (canonical_id,),
            "canonical_id": canonical_id,
            "identity": deepcopy(dict(subtype)),
            "source": "k11",
            "customer_eligible": False,
        }
    return None


def resolve_footwear_concept(index: dict, value: object) -> dict:
    k11 = _k11_subtype_resolution(index, value, FOOTWEAR_RULE_ID, source_name="footwear")
    if k11 is not None:
        return k11
    return resolve_outfit_concept(index, value, entity_kind="footwear")


def resolve_accessory_concept(index: dict, value: object) -> dict:
    k11 = _k11_subtype_resolution(index, value, ACCESSORY_RULE_ID, source_name="accessory")
    if k11 is not None:
        return k11
    return resolve_outfit_concept(index, value, entity_kind="accessory")


def claim_refs(
    index: dict, source: str, claim_id: str | None = None,
) -> tuple[dict, ...]:
    rule_id = SUBJECT_RULES.get(source, source)
    doc = index["by_id"].get(rule_id)
    if doc is None or doc.get("doc_type") != "rule":
        return ()
    claims = doc.get("claims") or ()
    if claim_id is not None:
        claims = [claim for claim in claims if claim.get("claim_id") == claim_id]
    return tuple(
        garment_access.claim_reference(index, rule_id, claim["claim_id"])
        for claim in claims
    )


def evidence_refs(
    index: dict, source: str, claim_id: str | None = None,
) -> tuple[dict, ...]:
    return tuple(
        reference
        for claim in claim_refs(index, source, claim_id)
        for reference in claim.get("evidence") or ()
    )


def subject_claims(index: dict, subject: str) -> tuple[dict, ...]:
    return claim_refs(index, subject)


def subject_coverage(index: dict) -> dict[str, dict]:
    coverage: dict[str, dict] = {}
    for subject, rule_id in SUBJECT_RULES.items():
        doc = index["by_id"].get(rule_id)
        claims = subject_claims(index, subject)
        coverage[subject] = {
            "label": SUBJECT_LABELS[subject],
            "rule_id": rule_id,
            "present": doc is not None and doc.get("doc_type") == "rule",
            "status": doc.get("status") if doc is not None else None,
            "customer_eligible": _customer_eligible(doc, index) if doc is not None else False,
            "claim_count": len(claims),
            "claims": claims,
        }
    return coverage


def outfit_relationships(
    index: dict, canonical_id: str | None = None, rel_type: str | None = None,
) -> tuple[dict, ...]:
    relationships = []
    for doc in sorted(index["by_id"].values(), key=lambda item: item["doc_id"]):
        if doc.get("doc_type") != "relationship":
            continue
        if canonical_id is not None and canonical_id not in (doc.get("subject"), doc.get("object")):
            continue
        if rel_type is not None and doc.get("rel_type") != rel_type:
            continue
        relationships.append({
            **_ref(doc, index),
            "rel_type": doc["rel_type"],
            "subject": doc["subject"],
            "object": doc["object"],
            "conditional": bool((doc.get("payload") or {}).get("conditional")),
            "payload": deepcopy(doc.get("payload") or {}),
        })
    return tuple(relationships)


def layering_relationships(index: dict) -> tuple[dict, ...]:
    return outfit_relationships(index, rel_type="LAYERED_WITH")


@dataclass(frozen=True)
class OutfitRoleRequirement:
    role: str
    required: bool
    minimum: int
    maximum: int | None
    alternatives: tuple[str, ...]
    conditions: tuple[str, ...]


@dataclass(frozen=True)
class ValidatedSubstitution:
    role: str
    original_category: str
    replacement_categories: tuple[str, ...]
    conditions: tuple[str, ...]
    compatibility_constraints: tuple[str, ...]
    evidence_refs: tuple[dict, ...]
    eligibility_status: str


@dataclass(frozen=True)
class FlexibleOutfitFormula:
    formula_id: str
    name: str
    intended_purpose: str
    roles: tuple[OutfitRoleRequirement, ...]
    permitted_substitutions: dict[str, tuple[str, ...]]
    conditional_context: tuple[str, ...]
    practical_limitations: tuple[str, ...]
    evidence_refs: tuple[dict, ...]
    validated_substitutions: tuple[ValidatedSubstitution, ...] = ()


def _strings(value: object) -> tuple[str, ...]:
    if not isinstance(value, list):
        return ()
    return tuple(str(item) for item in value if isinstance(item, str))


def _validated_substitutions(raw: object) -> tuple[ValidatedSubstitution, ...]:
    if not isinstance(raw, list):
        return ()
    return tuple(
        ValidatedSubstitution(
            role=entry["role"], original_category=entry["original_category"],
            replacement_categories=_strings(entry.get("replacement_categories")),
            conditions=_strings(entry.get("conditions")),
            compatibility_constraints=_strings(entry.get("compatibility_constraints")),
            evidence_refs=tuple(entry["evidence_refs"]), eligibility_status="customer_eligible",
        )
        for entry in raw
        if isinstance(entry, dict)
        and entry.get("review_status") == "verified"
        and entry.get("eligibility_status") == "customer_eligible"
        and isinstance(entry.get("role"), str) and entry["role"].strip()
        and isinstance(entry.get("original_category"), str) and entry["original_category"].strip()
        and _strings(entry.get("replacement_categories"))
        and _strings(entry.get("evidence_refs"))
    )


def reusable_outfit_formulas(index: dict) -> tuple[FlexibleOutfitFormula, ...]:
    raw_formulas = _rule_payload(index, FORMULA_RULE_ID).get("formulas") or ()
    formulas = []
    for raw in raw_formulas:
        raw_roles = raw.get("roles") or ()
        roles = tuple(
            OutfitRoleRequirement(
                role=str(role.get("role") or ""),
                required=bool(role.get("required")),
                minimum=int(role.get("minimum", 1 if role.get("required") else 0) or 0),
                maximum=role.get("maximum"),
                alternatives=_strings(role.get("alternatives")),
                conditions=_strings(role.get("conditions")),
            )
            for role in raw_roles
            if isinstance(role, dict)
        )
        raw_substitutions = raw.get("permitted_substitutions") or {}
        permitted = {
            str(role): _strings(options)
            for role, options in raw_substitutions.items()
        } if isinstance(raw_substitutions, dict) else {}
        validated_substitutions = _validated_substitutions(raw.get("validated_substitutions"))
        formulas.append(
            FlexibleOutfitFormula(
                formula_id=str(raw.get("formula_id") or ""),
                name=str(raw.get("name") or ""),
                intended_purpose=str(raw.get("intended_purpose") or ""),
                roles=roles,
                permitted_substitutions=permitted,
                conditional_context=_strings(raw.get("conditional_context")),
                practical_limitations=_strings(raw.get("practical_limitations")),
                evidence_refs=tuple(raw.get("evidence_refs") or ()),
                validated_substitutions=validated_substitutions,
            )
        )
    return tuple(formulas)


def transformation_relationships(index: dict) -> tuple[dict, ...]:
    raw = _rule_payload(index, TRANSFORMATION_RULE_ID).get("transformations") or ()
    return tuple(deepcopy(dict(item)) for item in raw if isinstance(item, dict))


__all__ = [
    "ACCESSORY_RULE_ID",
    "COMBINATION_RULE_ID",
    "COMPOSITION_ROLES",
    "FORMULA_RULE_ID",
    "FOOTWEAR_RULE_ID",
    "FlexibleOutfitFormula",
    "ValidatedSubstitution",
    "K11_SUBJECTS",
    "LAYERING_RULE_ID",
    "OutfitRoleRequirement",
    "SUBJECT_LABELS",
    "SUBJECT_RULES",
    "TRANSFORMATION_RULE_ID",
    "claim_refs",
    "concept_identity",
    "evidence_refs",
    "layering_relationships",
    "outfit_relationships",
    "resolve_accessory_concept",
    "resolve_composition_role",
    "resolve_footwear_concept",
    "resolve_outfit_concept",
    "reusable_outfit_formulas",
    "subject_claims",
    "subject_coverage",
    "transformation_relationships",
]
