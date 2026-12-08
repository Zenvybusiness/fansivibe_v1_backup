"""Internal K14.1 trend knowledge access over the FFO corpus.

Mirrors the K13 access pattern: subjects map to rule documents whose
claims are the reusable static methodology. Dynamic trend assessments
(observations, popularity, growth) are NOT knowledge documents and never
live here — see ``app.domain.services.trends`` (D6) for catalog facts and
K14.2 for future assessment evaluation. All K14.1 documents are draft and
customer-ineligible by construction.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from app.data.ffo import corpus
from app.data.ffo import garment_access

K14_SUBJECTS = (
    "trend_fundamentals",
    "trend_taxonomy_and_identity",
    "trend_sources_and_collection",
    "signal_interpretation",
    "popularity_intelligence",
    "momentum_and_growth",
    "trend_lifecycle_and_persistence",
    "geographic_and_market_relevance",
    "seasonal_and_temporal_relevance",
    "fashion_concept_relationships",
    "visual_trend_understanding",
    "market_availability_and_adoption",
    "personal_trend_relevance",
    "trend_adaptation_and_alternatives",
    "evidence_confidence_and_uncertainty",
    "trend_evolution_and_feedback",
)

SUBJECT_LABELS = {
    "trend_fundamentals": "Trend fundamentals",
    "trend_taxonomy_and_identity": "Trend taxonomy and identity",
    "trend_sources_and_collection": "Trend sources and collection",
    "signal_interpretation": "Signal interpretation",
    "popularity_intelligence": "Popularity intelligence",
    "momentum_and_growth": "Momentum and growth",
    "trend_lifecycle_and_persistence": "Trend lifecycle and persistence",
    "geographic_and_market_relevance": "Geographic and market relevance",
    "seasonal_and_temporal_relevance": "Seasonal and temporal relevance",
    "fashion_concept_relationships": "Fashion concept relationships",
    "visual_trend_understanding": "Visual trend understanding",
    "market_availability_and_adoption": "Market availability and adoption",
    "personal_trend_relevance": "Personal trend relevance",
    "trend_adaptation_and_alternatives": "Trend adaptation and alternatives",
    "evidence_confidence_and_uncertainty": "Evidence, confidence and uncertainty",
    "trend_evolution_and_feedback": "Trend evolution and feedback",
}

# Subjects share methodology documents; no per-subject duplication.
SUBJECT_RULES = {
    "trend_fundamentals": "rule-k14-trend-fundamentals",
    "trend_taxonomy_and_identity": "rule-k14-trend-taxonomy-resolution",
    "trend_sources_and_collection": "rule-k14-trend-signal-semantics",
    "signal_interpretation": "rule-k14-trend-signal-semantics",
    "popularity_intelligence": "rule-k14-trend-fundamentals",
    "momentum_and_growth": "rule-k14-trend-fundamentals",
    "trend_lifecycle_and_persistence": "rule-k14-trend-fundamentals",
    "geographic_and_market_relevance": "rule-k14-trend-temporal-geographic",
    "seasonal_and_temporal_relevance": "rule-k14-trend-temporal-geographic",
    "fashion_concept_relationships": "rule-k14-trend-taxonomy-resolution",
    "visual_trend_understanding": "rule-k14-trend-relevance-adaptation",
    "market_availability_and_adoption": "rule-k14-trend-relevance-adaptation",
    "personal_trend_relevance": "rule-k14-trend-relevance-adaptation",
    "trend_adaptation_and_alternatives": "rule-k14-trend-relevance-adaptation",
    "evidence_confidence_and_uncertainty": "rule-k14-trend-evidence-eligibility",
    "trend_evolution_and_feedback": "rule-k14-trend-relevance-adaptation",
}

FUNDAMENTALS_RULE_ID = SUBJECT_RULES["trend_fundamentals"]
SIGNAL_SEMANTICS_RULE_ID = SUBJECT_RULES["signal_interpretation"]
TAXONOMY_RULE_ID = SUBJECT_RULES["trend_taxonomy_and_identity"]
TEMPORAL_RULE_ID = SUBJECT_RULES["geographic_and_market_relevance"]
EVIDENCE_RULE_ID = SUBJECT_RULES["evidence_confidence_and_uncertainty"]
RELEVANCE_RULE_ID = SUBJECT_RULES["personal_trend_relevance"]


def _customer_eligible(doc: dict, index: dict) -> bool:
    if not corpus.is_customer_evidence(doc, index):
        return False
    if doc["doc_type"] == "rule":
        return corpus.is_rankable(doc, index["by_id"], None)
    return True


def claim_refs(
    index: dict,
    source: str,
    claim_id: str | None = None,
) -> tuple[dict[str, Any], ...]:
    """Return traceable claim references for a K14 subject or rule doc_id."""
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
    """Return evidence references attached to K14 claims."""
    return tuple(
        reference
        for claim in claim_refs(index, source, claim_id)
        for reference in claim.get("evidence") or ()
    )


def subject_coverage(index: dict) -> dict[str, dict[str, Any]]:
    """Knowledge/contract coverage per subject (claims may be shared)."""
    coverage: dict[str, dict[str, Any]] = {}
    for subject in K14_SUBJECTS:
        refs = claim_refs(index, subject)
        coverage[subject] = {
            "label": SUBJECT_LABELS[subject],
            "rule_id": SUBJECT_RULES[subject],
            "claim_count": len(refs),
            "customer_eligible": any(r.get("customer_eligible") for r in refs),
        }
    return coverage


@dataclass(frozen=True)
class TrendSubjectResolution:
    """Resolution of one source term to canonical fashion knowledge."""

    raw_term: str
    classification: str  # exact | alias | related | ambiguous | unresolved
    canonical_ids: tuple[str, ...] = ()


def resolve_trend_subject(
    index: dict,
    term: object,
    *,
    entity_kind: str | None = None,
) -> TrendSubjectResolution:
    """Resolve a trend subject term against canonical fashion concepts.

    Delegates identity to ``corpus.resolve_concept`` — slugification is
    never evidence of identity. Related-but-not-equivalent kinds stay
    ``related``; multiple candidates stay ``ambiguous``; no match stays
    ``unresolved`` with the original terminology preserved.
    """
    resolution = corpus.resolve_concept(index, term, entity_kind=entity_kind)
    kind = resolution.kind
    if kind == "exact":
        classification = "exact"
    elif kind == "equivalent":
        classification = "alias"
    elif kind == "ambiguous":
        classification = "ambiguous"
    elif kind == "unknown":
        classification = "unresolved"
    else:  # broader, narrower, related, ...
        classification = "related"
    return TrendSubjectResolution(
        raw_term=term if isinstance(term, str) else "",
        classification=classification,
        canonical_ids=tuple(resolution.canonical_ids),
    )


def resolve_trend_subjects(
    index: dict,
    terms: Any,
    *,
    entity_kind: str | None = None,
) -> tuple[TrendSubjectResolution, ...]:
    """Resolve each concept of a multi-concept trend subject separately."""
    return tuple(
        resolve_trend_subject(index, term, entity_kind=entity_kind) for term in terms or ()
    )
