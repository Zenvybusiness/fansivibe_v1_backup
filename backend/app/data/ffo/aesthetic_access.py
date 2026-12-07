"""Internal K12.1 aesthetic and style-identity knowledge access over FFO corpus.

No K12.2 decision engine, production ranking, API, Flutter, database, or
customer eligibility changes.
"""
from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
from typing import Any

from app.data.ffo import corpus
from app.data.ffo import garment_access

K12_SUBJECTS = (
    "style_and_aesthetic_fundamentals",
    "aesthetic_taxonomy_and_relationships",
    "visual_aesthetic_characteristics",
    "garment_to_aesthetic",
    "outfit_to_aesthetic",
    "footwear_and_accessory_aesthetics",
    "complete_appearance_aesthetics",
    "personal_style_identity",
    "aesthetic_preferences_and_boundaries",
    "desired_style_and_visual_expression",
    "aesthetic_blending_and_contrast",
    "style_consistency_and_coherence",
    "style_suitability_and_practical_adaptation",
    "style_transformation_and_wardrobe_development",
    "aesthetic_evidence_confidence_and_uncertainty",
    "style_feedback_history_and_evolution",
)

SUBJECT_LABELS = {
    "style_and_aesthetic_fundamentals": "Style and aesthetic fundamentals",
    "aesthetic_taxonomy_and_relationships": "Aesthetic taxonomy and relationships",
    "visual_aesthetic_characteristics": "Visual aesthetic characteristics",
    "garment_to_aesthetic": "Garment-to-aesthetic intelligence",
    "outfit_to_aesthetic": "Outfit-to-aesthetic intelligence",
    "footwear_and_accessory_aesthetics": "Footwear and accessory aesthetics",
    "complete_appearance_aesthetics": "Complete appearance aesthetics",
    "personal_style_identity": "Personal style identity",
    "aesthetic_preferences_and_boundaries": "Aesthetic preferences and boundaries",
    "desired_style_and_visual_expression": "Desired style and visual expression",
    "aesthetic_blending_and_contrast": "Aesthetic blending and contrast",
    "style_consistency_and_coherence": "Style consistency and coherence",
    "style_suitability_and_practical_adaptation": "Style suitability and practical adaptation",
    "style_transformation_and_wardrobe_development": "Style transformation and wardrobe development",
    "aesthetic_evidence_confidence_and_uncertainty": "Aesthetic evidence, confidence and uncertainty",
    "style_feedback_history_and_evolution": "Style feedback, history and evolution",
}

SUBJECT_RULES = {
    "style_and_aesthetic_fundamentals": "rule-k12-style-aesthetic-fundamentals",
    "aesthetic_taxonomy_and_relationships": "rule-k12-aesthetic-taxonomy",
    "visual_aesthetic_characteristics": "rule-k12-visual-aesthetic-characteristics",
    "garment_to_aesthetic": "rule-k12-garment-aesthetic",
    "outfit_to_aesthetic": "rule-k12-outfit-aesthetic",
    "footwear_and_accessory_aesthetics": "rule-k12-footwear-accessory-aesthetic",
    "complete_appearance_aesthetics": "rule-k12-complete-appearance-aesthetic",
    "personal_style_identity": "rule-k12-personal-style-identity",
    "aesthetic_preferences_and_boundaries": "rule-k12-aesthetic-preferences-boundaries",
    "desired_style_and_visual_expression": "rule-k12-desired-style-expression",
    "aesthetic_blending_and_contrast": "rule-k12-aesthetic-blending-contrast",
    "style_consistency_and_coherence": "rule-k12-style-consistency-coherence",
    "style_suitability_and_practical_adaptation": "rule-k12-practical-aesthetic-adaptation",
    "style_transformation_and_wardrobe_development": "rule-k12-style-transformation",
    "aesthetic_evidence_confidence_and_uncertainty": "rule-k12-aesthetic-evidence-uncertainty",
    "style_feedback_history_and_evolution": "rule-k12-style-feedback-history-evolution",
}

TAXONOMY_RULE_ID = SUBJECT_RULES["aesthetic_taxonomy_and_relationships"]
PROFILES_RULE_ID = SUBJECT_RULES["visual_aesthetic_characteristics"]
GARMENT_RULE_ID = SUBJECT_RULES["garment_to_aesthetic"]
OUTFIT_RULE_ID = SUBJECT_RULES["outfit_to_aesthetic"]
FOOTWEAR_ACCESSORY_RULE_ID = SUBJECT_RULES["footwear_and_accessory_aesthetics"]
EXPRESSION_RULE_ID = SUBJECT_RULES["desired_style_and_visual_expression"]
BLENDING_RULE_ID = SUBJECT_RULES["aesthetic_blending_and_contrast"]
TRANSFORMATION_RULE_ID = SUBJECT_RULES["style_transformation_and_wardrobe_development"]

_AMBIGUOUS_STYLE_LABELS = {
    "relaxed": ("fit", "visual_expression"),
    "casual": ("contextual_formality", "occasion_context"),
    "natural": ("mood_or_expression", "material_descriptor"),
    "bold": ("visual_expression", "color_or_pattern_intensity"),
}


@dataclass(frozen=True)
class AestheticProfile:
    canonical_id: str
    rule_id: str
    status: str
    customer_eligible: bool
    conditional: bool
    color: dict[str, Any]
    garment_structure: dict[str, Any]
    fit_and_silhouette: dict[str, Any]
    material_and_texture: dict[str, Any]
    pattern: dict[str, Any]
    outfit_composition: dict[str, Any]
    footwear_and_accessories: dict[str, Any]


@dataclass(frozen=True)
class VisualExpressionSpec:
    expression_id: str
    resolution: str
    intended_visual_direction: str
    characteristic_changes: tuple[str, ...]
    possible_supporting_aesthetics: tuple[str, ...]
    alternative_interpretations: tuple[str, ...]
    practical_limitations: tuple[str, ...]
    info_needed: tuple[str, ...]
    customer_eligible: bool = False


def _label_key(value: object) -> str:
    if not isinstance(value, str):
        return ""
    return " ".join(value.casefold().replace("-", " ").replace("_", " ").split())


def _rule_payload(index: dict, rule_id: str) -> dict:
    doc = index["by_id"].get(rule_id)
    if doc is None or doc.get("doc_type") != "rule":
        return {}
    return doc.get("payload") or {}


def _customer_eligible(doc: dict, index: dict) -> bool:
    if not corpus.is_customer_evidence(doc, index):
        return False
    if doc["doc_type"] == "rule":
        return corpus.is_rankable(doc, index["by_id"], None)
    return True


def _ref(doc: dict, index: dict) -> dict:
    return {
        "doc_id": doc["doc_id"],
        "revision": doc["version"],
        "status": doc["status"],
        "customer_eligible": _customer_eligible(doc, index),
    }


def concept_identity(
    index: dict, canonical_id: str, entity_kind: str | None = "aesthetic",
) -> dict | None:
    """Return canonical term identity metadata without upgrading draft eligibility."""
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
        "customer_eligible": False,
    }


def resolve_aesthetic_concept(index: dict, value: object) -> dict:
    """Resolve a canonical aesthetic term or alias strictly within entity_kind='aesthetic'."""
    resolution = corpus.resolve_concept(index, value, entity_kind="aesthetic")
    if resolution.kind in ("unknown", "ambiguous"):
        return _unknown(value, resolution.kind, resolution.canonical_ids)
    canonical_id = resolution.canonical_ids[0]
    identity = concept_identity(index, canonical_id, "aesthetic")
    if identity is None:
        return _unknown(value, "unknown", ())
    key = _label_key(value)
    exact = key in {_label_key(canonical_id), _label_key(identity.get("name") or "")}
    if exact:
        resolved_kind = "exact"
    elif resolution.kind == "equivalent":
        resolved_kind = "alias"
    else:
        resolved_kind = resolution.kind
    return {
        "query": value,
        "resolution": resolved_kind,
        "canonical_ids": resolution.canonical_ids,
        "canonical_id": canonical_id,
        "identity": identity,
        "customer_eligible": identity["customer_eligible"],
    }


def resolve_style_concept(index: dict, value: object) -> dict:
    """Resolve an aesthetic, substyle, visual expression, cultural tradition, or ambiguous label.

    Preserves ambiguity for multi-context labels (e.g. 'relaxed', 'casual', 'natural', 'bold')
    and keeps cultural traditions and external movements distinct from canonical aesthetics.
    """
    key = _label_key(value)
    if not key:
        return {
            "query": value,
            "resolution": "unknown",
            "concept_kind": "unknown",
            "canonical_id": None,
            "possible_kinds": (),
            "identity": None,
            "customer_eligible": False,
        }

    # Check if this label is inherently ambiguous across style dimensions
    if key in _AMBIGUOUS_STYLE_LABELS:
        possible = _AMBIGUOUS_STYLE_LABELS[key]
        classifications = _rule_payload(index, TAXONOMY_RULE_ID).get("style_concept_classifications") or {}
        entry = classifications.get(key) or {}
        return {
            "query": value,
            "resolution": "ambiguous",
            "concept_kind": entry.get("kind", "ambiguous"),
            "canonical_id": None,
            "possible_kinds": possible,
            "related_to": tuple(entry.get("related_to") or ()),
            "identity": None,
            "customer_eligible": False,
        }

    # Try canonical aesthetic resolution first
    aesthetic = resolve_aesthetic_concept(index, value)
    if aesthetic["resolution"] != "unknown":
        return {
            "query": value,
            "resolution": aesthetic["resolution"],
            "concept_kind": "aesthetic",
            "canonical_id": aesthetic.get("canonical_id"),
            "possible_kinds": ("aesthetic",),
            "identity": aesthetic["identity"],
            "customer_eligible": aesthetic["customer_eligible"],
        }

    # Try cultural tradition resolution
    cultural = corpus.resolve_concept(index, value, entity_kind="culture")
    if cultural.kind not in ("unknown", "ambiguous"):
        cid = cultural.canonical_ids[0]
        identity = concept_identity(index, cid, "culture")
        return {
            "query": value,
            "resolution": "exact" if _label_key(cid) == key else cultural.kind,
            "concept_kind": "cultural_tradition",
            "canonical_id": cid,
            "possible_kinds": ("cultural_tradition",),
            "identity": identity,
            "customer_eligible": bool(identity and identity["customer_eligible"]),
        }

    # Check taxonomy classifications (substyle, visual_expression, temporary_direction, external movements)
    classifications = _rule_payload(index, TAXONOMY_RULE_ID).get("style_concept_classifications") or {}
    for term_key, meta in classifications.items():
        if _label_key(term_key) == key:
            kind = meta.get("kind", "unknown")
            return {
                "query": value,
                "resolution": "related" if meta.get("related_to") else "exact",
                "concept_kind": kind,
                "canonical_id": None,
                "possible_kinds": (kind,),
                "related_to": tuple(meta.get("related_to") or ()),
                "distinct_from": tuple(meta.get("distinct_from") or ()),
                "identity": None,
                "customer_eligible": False,
            }

    return {
        "query": value,
        "resolution": "unknown",
        "concept_kind": "unknown",
        "canonical_id": None,
        "possible_kinds": (),
        "identity": None,
        "customer_eligible": False,
    }


def resolve_visual_expression(index: dict, value: object) -> VisualExpressionSpec | None:
    """Resolve a desired visual expression concept into structured K12.1 guidance."""
    key = _label_key(value)
    if not key:
        return None
    payload = _rule_payload(index, EXPRESSION_RULE_ID)
    expressions = payload.get("expressions") or {}
    aliases = payload.get("aliases") or {}

    matched_id = None
    resolution = "exact"
    for expr_id in expressions:
        if _label_key(expr_id) == key:
            matched_id = expr_id
            break
    if matched_id is None:
        for alias_label, target_id in aliases.items():
            if _label_key(alias_label) == key and target_id in expressions:
                matched_id = target_id
                resolution = "alias"
                break
    if matched_id is None:
        return None

    spec = expressions[matched_id]
    return VisualExpressionSpec(
        expression_id=matched_id,
        resolution=resolution,
        intended_visual_direction=str(spec.get("intended_visual_direction") or ""),
        characteristic_changes=tuple(spec.get("characteristic_changes") or ()),
        possible_supporting_aesthetics=tuple(spec.get("possible_supporting_aesthetics") or ()),
        alternative_interpretations=tuple(spec.get("alternative_interpretations") or ()),
        practical_limitations=tuple(spec.get("practical_limitations") or ()),
        info_needed=tuple(spec.get("info_needed") or ()),
        customer_eligible=False,
    )


def aesthetic_visual_profile(index: dict, canonical_id: str) -> AestheticProfile | None:
    """Return the structured draft visual characteristic profile for an aesthetic."""
    doc = index["by_id"].get(PROFILES_RULE_ID)
    if doc is None:
        return None
    profiles = (doc.get("payload") or {}).get("profiles") or {}
    raw = profiles.get(canonical_id)
    if not isinstance(raw, dict):
        return None
    return AestheticProfile(
        canonical_id=canonical_id,
        rule_id=PROFILES_RULE_ID,
        status=doc["status"],
        customer_eligible=_customer_eligible(doc, index),
        conditional=True,
        color=deepcopy(raw.get("color") or {}),
        garment_structure=deepcopy(raw.get("garment_structure") or {}),
        fit_and_silhouette=deepcopy(raw.get("fit_and_silhouette") or {}),
        material_and_texture=deepcopy(raw.get("material_and_texture") or {}),
        pattern=deepcopy(raw.get("pattern") or {}),
        outfit_composition=deepcopy(raw.get("outfit_composition") or {}),
        footwear_and_accessories=deepcopy(raw.get("footwear_and_accessories") or {}),
    )


def aesthetic_relationships(
    index: dict, canonical_id: str | None = None, rel_type: str | None = None,
) -> tuple[dict, ...]:
    """Return relationship documents touching aesthetic concepts, with review flags."""
    taxonomy_payload = _rule_payload(index, TAXONOMY_RULE_ID)
    aesthetic_ids = set(taxonomy_payload.get("canonical_aesthetics") or ())
    audit = taxonomy_payload.get("historical_relationship_audit") or {}

    results = []
    for doc in sorted(index["by_id"].values(), key=lambda item: item["doc_id"]):
        if doc.get("doc_type") != "relationship":
            continue
        subj = doc.get("subject")
        obj = doc.get("object")
        if subj not in aesthetic_ids and obj not in aesthetic_ids and not doc["doc_id"].startswith("rel-k12-"):
            continue
        if canonical_id is not None and canonical_id not in (subj, obj):
            continue
        if rel_type is not None and doc.get("rel_type") != rel_type:
            continue
        audit_entry = audit.get(doc["doc_id"])
        results.append({
            **_ref(doc, index),
            "rel_type": doc["rel_type"],
            "subject": subj,
            "object": obj,
            "conditional": bool((doc.get("payload") or {}).get("conditional", True)),
            "payload": deepcopy(doc.get("payload") or {}),
            "requires_review": bool(audit_entry and audit_entry.get("status") == "requires_review"),
            "audit_note": audit_entry.get("issue") if isinstance(audit_entry, dict) else None,
        })
    return tuple(results)


def garment_aesthetic_relationships(index: dict, garment_id: str | None = None) -> tuple[dict, ...]:
    """Return conditional garment-to-aesthetic contribution records."""
    contributions = _rule_payload(index, GARMENT_RULE_ID).get("garment_contributions") or ()
    items = [deepcopy(dict(item)) for item in contributions if isinstance(item, dict)]
    if garment_id is not None:
        key = _label_key(garment_id)
        items = [item for item in items if _label_key(item.get("garment_id")) == key]
    return tuple(items)


def outfit_aesthetic_relationships(index: dict) -> dict[str, Any]:
    """Return outfit-level aesthetic interpretation roles and footwear/accessory contributions."""
    outfit_payload = _rule_payload(index, OUTFIT_RULE_ID)
    fa_payload = _rule_payload(index, FOOTWEAR_ACCESSORY_RULE_ID)
    return {
        "interpretation_roles": deepcopy(outfit_payload.get("interpretation_roles") or {}),
        "footwear_contributions": deepcopy(fa_payload.get("footwear_contributions") or {}),
        "accessory_contributions": deepcopy(fa_payload.get("accessory_contributions") or {}),
        "customer_eligible": False,
    }


def aesthetic_blending_relationships(index: dict, aesthetic_id: str | None = None) -> dict[str, Any]:
    """Return conditional blending mechanisms, examples, and relationship records."""
    payload = _rule_payload(index, BLENDING_RULE_ID)
    examples = [deepcopy(dict(ex)) for ex in (payload.get("conditional_examples") or ()) if isinstance(ex, dict)]
    if aesthetic_id is not None:
        key = _label_key(aesthetic_id)
        examples = [
            ex for ex in examples
            if any(_label_key(p) == key for p in (ex.get("pair") or ()))
        ]
    rels = [
        rel for rel in aesthetic_relationships(index, canonical_id=aesthetic_id)
        if rel["rel_type"] in ("COMPLEMENTS", "CONTRASTS_WITH", "ASSOCIATED_WITH")
    ]
    return {
        "blending_mechanisms": tuple(payload.get("blending_mechanisms") or ()),
        "conditional_examples": tuple(examples),
        "relationships": tuple(rels),
        "outcomes": tuple(payload.get("outcomes") or ()),
        "customer_eligible": False,
    }


def aesthetic_transformation_relationships(index: dict, direction: str | None = None) -> tuple[dict, ...]:
    """Return structured style transformation direction records."""
    raw = _rule_payload(index, TRANSFORMATION_RULE_ID).get("transformations") or ()
    items = [deepcopy(dict(item)) for item in raw if isinstance(item, dict)]
    if direction is not None:
        key = _label_key(direction)
        items = [item for item in items if _label_key(item.get("direction")) == key]
    return tuple(items)


def claim_refs(
    index: dict, source: str, claim_id: str | None = None,
) -> tuple[dict, ...]:
    """Return traceable claim references for a K12 subject or rule doc_id."""
    rule_id = SUBJECT_RULES.get(source, source)
    doc = index["by_id"].get(rule_id)
    if doc is None or doc.get("doc_type") != "rule":
        return ()
    claims = doc.get("claims") or ()
    if claim_id is not None:
        claims = [claim for claim in claims if claim.get("claim_id") == claim_id]
    doc_eligible = _customer_eligible(doc, index)
    return tuple(
        {
            **garment_access.claim_reference(index, rule_id, claim["claim_id"]),
            "customer_eligible": doc_eligible,
        }
        for claim in claims
    )


def evidence_refs(
    index: dict, source: str, claim_id: str | None = None,
) -> tuple[dict, ...]:
    """Return evidence references attached to K12 claims."""
    return tuple(
        reference
        for claim in claim_refs(index, source, claim_id)
        for reference in claim.get("evidence") or ()
    )


def subject_claims(index: dict, subject: str) -> tuple[dict, ...]:
    return claim_refs(index, subject)


def subject_coverage(index: dict) -> dict[str, dict]:
    """Return coverage status and claim counts across all 16 K12 subjects."""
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


__all__ = [
    "AestheticProfile",
    "BLENDING_RULE_ID",
    "EXPRESSION_RULE_ID",
    "FOOTWEAR_ACCESSORY_RULE_ID",
    "GARMENT_RULE_ID",
    "K12_SUBJECTS",
    "OUTFIT_RULE_ID",
    "PROFILES_RULE_ID",
    "SUBJECT_LABELS",
    "SUBJECT_RULES",
    "TAXONOMY_RULE_ID",
    "TRANSFORMATION_RULE_ID",
    "VisualExpressionSpec",
    "aesthetic_blending_relationships",
    "aesthetic_relationships",
    "aesthetic_transformation_relationships",
    "aesthetic_visual_profile",
    "claim_refs",
    "concept_identity",
    "evidence_refs",
    "garment_aesthetic_relationships",
    "outfit_aesthetic_relationships",
    "resolve_aesthetic_concept",
    "resolve_style_concept",
    "resolve_visual_expression",
    "subject_claims",
    "subject_coverage",
]
