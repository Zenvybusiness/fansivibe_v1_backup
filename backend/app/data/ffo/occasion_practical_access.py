"""Internal K13.1 occasion, lifestyle, and practical knowledge access over FFO corpus.

No K13.2 decision engine, production ranking, operational enum/DB/API changes,
Flutter changes, or customer eligibility changes.
"""
from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
from typing import Any

from app.data.ffo import corpus
from app.data.ffo import garment_access

K13_SUBJECTS = (
    "occasion_and_context_fundamentals",
    "occasion_taxonomy_and_relationships",
    "dress_code_intelligence",
    "formality_and_situational_appropriateness",
    "professional_and_workplace_intelligence",
    "social_festive_and_cultural_occasions",
    "lifestyle_and_daily_routine_intelligence",
    "weather_climate_and_seasonal_intelligence",
    "comfort_movement_and_functional_intelligence",
    "time_effort_and_maintenance_intelligence",
    "budget_and_affordability_intelligence",
    "wardrobe_availability_and_resource_intelligence",
    "travel_and_multi_context_intelligence",
    "personal_goals_preferences_and_adaptation",
    "practical_conflicts_tradeoffs_and_alternatives",
    "contextual_evidence_uncertainty_and_evolution",
)

SUBJECT_LABELS = {
    "occasion_and_context_fundamentals": "Occasion and context fundamentals",
    "occasion_taxonomy_and_relationships": "Occasion taxonomy and relationships",
    "dress_code_intelligence": "Dress code intelligence",
    "formality_and_situational_appropriateness": "Formality and situational appropriateness",
    "professional_and_workplace_intelligence": "Professional and workplace intelligence",
    "social_festive_and_cultural_occasions": "Social, festive and cultural occasions",
    "lifestyle_and_daily_routine_intelligence": "Lifestyle and daily routine intelligence",
    "weather_climate_and_seasonal_intelligence": "Weather, climate and seasonal intelligence",
    "comfort_movement_and_functional_intelligence": "Comfort, movement and functional intelligence",
    "time_effort_and_maintenance_intelligence": "Time, effort and maintenance intelligence",
    "budget_and_affordability_intelligence": "Budget and affordability intelligence",
    "wardrobe_availability_and_resource_intelligence": "Wardrobe availability and resource intelligence",
    "travel_and_multi_context_intelligence": "Travel and multi-context intelligence",
    "personal_goals_preferences_and_adaptation": "Personal goals, preferences and contextual adaptation",
    "practical_conflicts_tradeoffs_and_alternatives": "Practical conflicts, trade-offs and alternatives",
    "contextual_evidence_uncertainty_and_evolution": "Contextual evidence, uncertainty and evolution",
}

SUBJECT_RULES = {
    "occasion_and_context_fundamentals": "rule-k13-occasion-context-fundamentals",
    "occasion_taxonomy_and_relationships": "rule-k13-occasion-taxonomy-relationships",
    "dress_code_intelligence": "rule-k13-dress-code-intelligence",
    "formality_and_situational_appropriateness": "rule-k13-formality-appropriateness",
    "professional_and_workplace_intelligence": "rule-k13-professional-workplace",
    "social_festive_and_cultural_occasions": "rule-k13-social-festive-cultural",
    "lifestyle_and_daily_routine_intelligence": "rule-k13-lifestyle-daily-routine",
    "weather_climate_and_seasonal_intelligence": "rule-k13-weather-climate-seasonal",
    "comfort_movement_and_functional_intelligence": "rule-k13-comfort-movement-functional",
    "time_effort_and_maintenance_intelligence": "rule-k13-time-effort-maintenance",
    "budget_and_affordability_intelligence": "rule-k13-budget-affordability",
    "wardrobe_availability_and_resource_intelligence": "rule-k13-wardrobe-availability-resources",
    "travel_and_multi_context_intelligence": "rule-k13-travel-multi-context",
    "personal_goals_preferences_and_adaptation": "rule-k13-personal-goals-adaptation",
    "practical_conflicts_tradeoffs_and_alternatives": "rule-k13-practical-conflicts-tradeoffs",
    "contextual_evidence_uncertainty_and_evolution": "rule-k13-contextual-evidence-evolution",
}

FUNDAMENTALS_RULE_ID = SUBJECT_RULES["occasion_and_context_fundamentals"]
TAXONOMY_RULE_ID = SUBJECT_RULES["occasion_taxonomy_and_relationships"]
DRESS_CODE_RULE_ID = SUBJECT_RULES["dress_code_intelligence"]
FORMALITY_RULE_ID = SUBJECT_RULES["formality_and_situational_appropriateness"]
PROFESSIONAL_RULE_ID = SUBJECT_RULES["professional_and_workplace_intelligence"]
SOCIAL_CULTURAL_RULE_ID = SUBJECT_RULES["social_festive_and_cultural_occasions"]
LIFESTYLE_RULE_ID = SUBJECT_RULES["lifestyle_and_daily_routine_intelligence"]
WEATHER_RULE_ID = SUBJECT_RULES["weather_climate_and_seasonal_intelligence"]
COMFORT_RULE_ID = SUBJECT_RULES["comfort_movement_and_functional_intelligence"]
TIME_MAINTENANCE_RULE_ID = SUBJECT_RULES["time_effort_and_maintenance_intelligence"]
BUDGET_RULE_ID = SUBJECT_RULES["budget_and_affordability_intelligence"]
RESOURCE_RULE_ID = SUBJECT_RULES["wardrobe_availability_and_resource_intelligence"]
TRAVEL_RULE_ID = SUBJECT_RULES["travel_and_multi_context_intelligence"]
ADAPTATION_RULE_ID = SUBJECT_RULES["personal_goals_preferences_and_adaptation"]
CONFLICT_RULE_ID = SUBJECT_RULES["practical_conflicts_tradeoffs_and_alternatives"]
EVIDENCE_RULE_ID = SUBJECT_RULES["contextual_evidence_uncertainty_and_evolution"]

_AMBIGUOUS_OCCASION_INPUTS = {
    "formal": ("dress_code", "formal-social-event"),
    "casual": ("dress_code", "casual-outing"),
    "evening": ("time_of_day", "dinner", "date", "party", "formal-social-event"),
    "event": ("celebration", "wedding", "party", "ceremony"),
    "other": ("unknown_or_custom",),
    "all": ("ui_meta_filter",),
}

_DRESS_CODE_ALIASES = {
    "black tie": "black_tie",
    "smart casual": "smart_casual",
    "business casual": "business_casual",
    "business professional": "business_professional",
    "business formal": "business_formal",
    "semi formal": "semi_formal",
    "cocktail": "cocktail_attire",
    "cocktail attire": "cocktail_attire",
    "uniform": "uniform_required",
    "uniform required": "uniform_required",
    "protective clothing": "protective_clothing_required",
    "protective clothing required": "protective_clothing_required",
    "ppe": "protective_clothing_required",
    "modest": "modest_coverage",
    "modest coverage": "modest_coverage",
    "other": "other_custom",
    "custom": "other_custom",
}


@dataclass(frozen=True)
class DressCodeSpec:
    dress_code_id: str
    resolution: str
    definition: str
    conditional_visual_characteristics: tuple[str, ...]
    common_garment_characteristics: tuple[str, ...]
    potential_outfit_structures: tuple[str, ...]
    contextual_variability: str
    explicit_requirement_precedence: str
    limitations: tuple[str, ...]
    evidence_refs: tuple[dict[str, Any], ...]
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


def _term_identity(index: dict, canonical_id: str, entity_kind: str) -> dict | None:
    for candidate in index["by_canonical"].values():
        if candidate.get("canonical_id") != canonical_id:
            continue
        if candidate.get("entity_kind") != entity_kind:
            continue
        return {
            **_ref(candidate, index),
            "canonical_id": canonical_id,
            "entity_kind": entity_kind,
            "name": (candidate.get("payload") or {}).get("name"),
            "payload": deepcopy(candidate.get("payload") or {}),
        }
    return None


def occasion_identity(index: dict, canonical_id: str) -> dict | None:
    """Return structured canonical occasion term identity without upgrading draft eligibility."""
    return _term_identity(index, canonical_id, "occasion")


def resolve_occasion(index: dict, value: object) -> dict:
    """Resolve an occasion label into canonical occasion identity while preserving ambiguity."""
    key = _label_key(value)
    if not key:
        return {
            "query": value,
            "resolution": "unknown",
            "canonical_id": None,
            "possible_interpretations": (),
            "identity": None,
            "customer_eligible": False,
        }

    if key in _AMBIGUOUS_OCCASION_INPUTS:
        return {
            "query": value,
            "resolution": "ambiguous",
            "canonical_id": None,
            "possible_interpretations": _AMBIGUOUS_OCCASION_INPUTS[key],
            "identity": None,
            "customer_eligible": False,
        }

    resolution = corpus.resolve_concept(index, value, entity_kind="occasion")
    if resolution.kind in ("unknown", "ambiguous"):
        return {
            "query": value,
            "resolution": resolution.kind,
            "canonical_id": None,
            "possible_interpretations": resolution.canonical_ids,
            "identity": None,
            "customer_eligible": False,
        }

    canonical_id = resolution.canonical_ids[0]
    identity = occasion_identity(index, canonical_id)
    if identity is None:
        return {
            "query": value,
            "resolution": "unknown",
            "canonical_id": None,
            "possible_interpretations": (),
            "identity": None,
            "customer_eligible": False,
        }

    exact = key in {_label_key(canonical_id), _label_key(identity.get("name") or "")}
    resolved_kind = "exact" if exact else ("alias" if resolution.kind == "equivalent" else resolution.kind)
    return {
        "query": value,
        "resolution": resolved_kind,
        "canonical_id": canonical_id,
        "possible_interpretations": (canonical_id,),
        "identity": identity,
        "customer_eligible": identity["customer_eligible"],
    }


def resolve_operational_occasion(
    index: dict,
    vocabulary: str,
    code: object,
) -> dict[str, Any]:
    """Resolve an operational vocabulary code to its canonical concept and mapping kind."""
    vocabs = _rule_payload(index, TAXONOMY_RULE_ID).get("operational_vocabularies") or {}
    vocab_map = vocabs.get(vocabulary)
    if not isinstance(vocab_map, dict) or not isinstance(code, str) or not code.strip():
        return {
            "vocabulary": vocabulary,
            "operational_code": code,
            "canonical_id": None,
            "dress_code_id": None,
            "mapping_kind": "unsupported_mapping",
            "identity": None,
            "customer_eligible": False,
        }

    lookup = code.strip().casefold()
    entry = None
    matched_code = code
    for raw_key, meta in vocab_map.items():
        if raw_key.casefold() == lookup:
            entry = meta
            matched_code = raw_key
            break

    if not isinstance(entry, dict):
        return {
            "vocabulary": vocabulary,
            "operational_code": code,
            "canonical_id": None,
            "dress_code_id": None,
            "mapping_kind": "unsupported_mapping",
            "identity": None,
            "customer_eligible": False,
        }

    cid = entry.get("canonical_id")
    identity = occasion_identity(index, cid) if isinstance(cid, str) else None
    return {
        "vocabulary": vocabulary,
        "operational_code": matched_code,
        "canonical_id": cid,
        "dress_code_id": entry.get("dress_code_id"),
        "mapping_kind": entry.get("mapping_kind", "unsupported_mapping"),
        "legacy_code": entry.get("legacy_code"),
        "note": entry.get("note") or entry.get("notes"),
        "identity": identity,
        "customer_eligible": bool(identity and identity["customer_eligible"]),
    }


def resolve_dress_code(index: dict, value: object) -> DressCodeSpec | None:
    """Resolve a dress code concept separately from occasion."""
    key = _label_key(value)
    if not key:
        return None
    codes = _rule_payload(index, DRESS_CODE_RULE_ID).get("dress_codes") or {}
    matched_id = None
    resolution = "exact"
    for dc_id in codes:
        if _label_key(dc_id) == key:
            matched_id = dc_id
            break
    if matched_id is None and key in _DRESS_CODE_ALIASES:
        target = _DRESS_CODE_ALIASES[key]
        if target in codes:
            matched_id = target
            resolution = "alias"
    if matched_id is None:
        return None

    spec = codes[matched_id]
    return DressCodeSpec(
        dress_code_id=matched_id,
        resolution=resolution,
        definition=str(spec.get("definition") or ""),
        conditional_visual_characteristics=tuple(spec.get("conditional_visual_characteristics") or ()),
        common_garment_characteristics=tuple(spec.get("common_garment_characteristics") or ()),
        potential_outfit_structures=tuple(spec.get("potential_outfit_structures") or ()),
        contextual_variability=str(spec.get("contextual_variability") or ""),
        explicit_requirement_precedence=str(spec.get("explicit_requirement_precedence") or ""),
        limitations=tuple(spec.get("limitations") or ()),
        evidence_refs=tuple(deepcopy(spec.get("evidence_refs") or ())),
        customer_eligible=False,
    )


def occasion_relationships(
    index: dict,
    canonical_id: str | None = None,
    rel_type: str | None = None,
) -> tuple[dict[str, Any], ...]:
    """Return K13 relationship documents touching occasion or climate concepts."""
    results = []
    for doc in sorted(index["by_id"].values(), key=lambda item: item["doc_id"]):
        if doc.get("doc_type") != "relationship" or not doc["doc_id"].startswith("rel-k13-"):
            continue
        subj = doc.get("subject")
        obj = doc.get("object")
        if canonical_id is not None and canonical_id not in (subj, obj):
            continue
        if rel_type is not None and doc.get("rel_type") != rel_type:
            continue
        payload = doc.get("payload") or {}
        results.append({
            **_ref(doc, index),
            "rel_type": doc["rel_type"],
            "subject": subj,
            "object": obj,
            "conditional": bool(payload.get("conditional", True)),
            "requires_review": bool(payload.get("requires_review", False)),
            "payload": deepcopy(payload),
        })
    return tuple(results)


def dress_code_requirements(index: dict, dress_code: str | None = None) -> dict[str, Any]:
    """Return dress code precedence policy and structured dress code specs."""
    payload = _rule_payload(index, DRESS_CODE_RULE_ID)
    spec = resolve_dress_code(index, dress_code) if dress_code is not None else None
    return {
        "precedence_policy": deepcopy(payload.get("precedence_policy") or {}),
        "conflict_preservation": payload.get("conflict_preservation"),
        "available_dress_codes": tuple((payload.get("dress_codes") or {}).keys()),
        "resolved_dress_code": spec,
        "customer_eligible": False,
    }


def formality_characteristics(index: dict) -> dict[str, Any]:
    """Return contextual formality contributors, category non-determinism, and semantic distinctions."""
    payload = _rule_payload(index, FORMALITY_RULE_ID)
    return {
        "contributing_characteristics": tuple(payload.get("contributing_characteristics") or ()),
        "category_non_determinism": deepcopy(payload.get("category_non_determinism") or {}),
        "semantic_distinctions": deepcopy(payload.get("semantic_distinctions") or {}),
        "customer_eligible": False,
    }


def climate_conditions(index: dict, canonical_id: str | None = None) -> dict[str, Any] | tuple[dict[str, Any], ...]:
    """Return one or all canonical climate/environmental condition terms."""
    if canonical_id is not None:
        return _term_identity(index, canonical_id, "climate") or {
            "canonical_id": canonical_id,
            "resolution": "unknown",
            "customer_eligible": False,
        }
    items = [
        _term_identity(index, doc["canonical_id"], "climate")
        for doc in sorted(index["by_id"].values(), key=lambda item: item["doc_id"])
        if doc.get("doc_type") == "term" and doc.get("entity_kind") == "climate"
    ]
    return tuple(item for item in items if item is not None)


def environmental_requirements(index: dict) -> dict[str, Any]:
    """Return weather/climate distinctions, information boundaries, and non-inference guards."""
    payload = _rule_payload(index, WEATHER_RULE_ID)
    return {
        "environmental_conditions": tuple(payload.get("environmental_conditions") or ()),
        "concept_distinctions": tuple(payload.get("concept_distinctions") or ()),
        "weather_information_boundary": deepcopy(payload.get("weather_information_boundary") or {}),
        "non_inference_guards": tuple(payload.get("non_inference_guards") or ()),
        "customer_eligible": False,
    }


def lifestyle_requirements(index: dict) -> dict[str, Any]:
    """Return User Model lifestyle field mappings and non-inference guards."""
    payload = _rule_payload(index, LIFESTYLE_RULE_ID)
    return {
        "user_model_fields": tuple(payload.get("user_model_fields") or ()),
        "conditional_mappings": deepcopy(payload.get("conditional_mappings") or ()),
        "non_inference_guards": tuple(payload.get("non_inference_guards") or ()),
        "customer_eligible": False,
    }


def functional_requirements(index: dict) -> dict[str, Any]:
    """Return comfort, movement, and functional suitability distinctions."""
    payload = _rule_payload(index, COMFORT_RULE_ID)
    return {
        "functional_contexts": tuple(payload.get("functional_contexts") or ()),
        "suitability_distinctions": tuple(payload.get("suitability_distinctions") or ()),
        "non_guarantee_guards": tuple(payload.get("non_guarantee_guards") or ()),
        "customer_eligible": False,
    }


def time_and_maintenance_requirements(index: dict) -> dict[str, Any]:
    """Return time, effort, and maintenance distinctions and User Model field bindings."""
    payload = _rule_payload(index, TIME_MAINTENANCE_RULE_ID)
    return {
        "user_model_fields": tuple(payload.get("user_model_fields") or ()),
        "distinct_concepts": tuple(payload.get("distinct_concepts") or ()),
        "practical_relationships": tuple(payload.get("practical_relationships") or ()),
        "non_inference_guards": tuple(payload.get("non_inference_guards") or ()),
        "customer_eligible": False,
    }


def resource_requirements(index: dict) -> dict[str, Any]:
    """Return combined budget/affordability and wardrobe ownership/availability contracts."""
    budget = _rule_payload(index, BUDGET_RULE_ID)
    resource = _rule_payload(index, RESOURCE_RULE_ID)
    return {
        "budget_concepts": tuple(budget.get("budget_concepts") or ()),
        "budget_state_distinctions": deepcopy(budget.get("state_distinctions") or {}),
        "currency_rules": tuple(budget.get("currency_rules") or ()),
        "ownership_states": tuple(resource.get("ownership_states") or ()),
        "availability_reasons": tuple(resource.get("availability_reasons") or ()),
        "resource_principles": tuple(resource.get("resource_principles") or ()),
        "customer_eligible": False,
    }


def multi_context_requirements(index: dict) -> dict[str, Any]:
    """Return travel and multi-context evaluation dimensions and boundaries."""
    payload = _rule_payload(index, TRAVEL_RULE_ID)
    return {
        "multi_context_dimensions": tuple(payload.get("multi_context_dimensions") or ()),
        "flexible_principles": tuple(payload.get("flexible_principles") or ()),
        "boundaries": tuple(payload.get("boundaries") or ()),
        "customer_eligible": False,
    }


def practical_conflict_types(index: dict) -> dict[str, Any]:
    """Return the 10 conflict categories, requirement levels, and supported resolutions."""
    payload = _rule_payload(index, CONFLICT_RULE_ID)
    return {
        "conflict_categories": tuple(payload.get("conflict_categories") or ()),
        "requirement_levels": tuple(payload.get("requirement_levels") or ()),
        "supported_resolutions": tuple(payload.get("supported_resolutions") or ()),
        "prohibitions": tuple(payload.get("prohibitions") or ()),
        "customer_eligible": False,
    }


def contextual_evidence_rules(index: dict) -> dict[str, Any]:
    """Return information source distinctions, lifecycle rules, and non-mutation invariants."""
    payload = _rule_payload(index, EVIDENCE_RULE_ID)
    return {
        "information_sources": tuple(payload.get("information_sources") or ()),
        "lifecycle_rules": deepcopy(payload.get("lifecycle_rules") or {}),
        "non_mutation_invariants": tuple(payload.get("non_mutation_invariants") or ()),
        "customer_eligible": False,
    }


def claim_refs(
    index: dict,
    source: str,
    claim_id: str | None = None,
) -> tuple[dict[str, Any], ...]:
    """Return traceable claim references for a K13 subject or rule doc_id."""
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
    index: dict,
    source: str,
    claim_id: str | None = None,
) -> tuple[dict[str, Any], ...]:
    """Return evidence references attached to K13 claims."""
    return tuple(
        reference
        for claim in claim_refs(index, source, claim_id)
        for reference in claim.get("evidence") or ()
    )


def subject_claims(index: dict, subject: str) -> tuple[dict[str, Any], ...]:
    return claim_refs(index, subject)


def subject_coverage(index: dict) -> dict[str, dict[str, Any]]:
    """Return coverage status and claim counts across all 16 K13 subjects."""
    coverage: dict[str, dict[str, Any]] = {}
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
    "ADAPTATION_RULE_ID",
    "BUDGET_RULE_ID",
    "COMFORT_RULE_ID",
    "CONFLICT_RULE_ID",
    "DRESS_CODE_RULE_ID",
    "DressCodeSpec",
    "EVIDENCE_RULE_ID",
    "FORMALITY_RULE_ID",
    "FUNDAMENTALS_RULE_ID",
    "K13_SUBJECTS",
    "LIFESTYLE_RULE_ID",
    "PROFESSIONAL_RULE_ID",
    "RESOURCE_RULE_ID",
    "SOCIAL_CULTURAL_RULE_ID",
    "SUBJECT_LABELS",
    "SUBJECT_RULES",
    "TAXONOMY_RULE_ID",
    "TIME_MAINTENANCE_RULE_ID",
    "TRAVEL_RULE_ID",
    "WEATHER_RULE_ID",
    "claim_refs",
    "climate_conditions",
    "contextual_evidence_rules",
    "dress_code_requirements",
    "environmental_requirements",
    "evidence_refs",
    "formality_characteristics",
    "functional_requirements",
    "lifestyle_requirements",
    "multi_context_requirements",
    "occasion_identity",
    "occasion_relationships",
    "practical_conflict_types",
    "resolve_dress_code",
    "resolve_occasion",
    "resolve_operational_occasion",
    "resource_requirements",
    "subject_claims",
    "subject_coverage",
    "time_and_maintenance_requirements",
]
