"""Internal, exact K10.1 garment and fit knowledge access.

This module exposes the validated FFO corpus without changing production
scoring, APIs, database models or Flutter. Draft knowledge is inspectable
here but is never marked customer-eligible.
"""

from __future__ import annotations

from copy import deepcopy

from app.data.ffo import corpus

K10_SUBJECTS = (
    "garment_identity",
    "construction",
    "materials",
    "pattern_surface",
    "fit",
    "silhouette",
    "body_garment",
    "size_fit",
    "visual_effects",
    "comfort",
    "preferences",
    "alternatives",
    "evidence",
    "learning",
)

SUBJECT_RULES = {
    "garment_identity": "rule-garment-identity-and-taxonomy",
    "construction": "rule-construction-and-anatomy",
    "materials": "rule-fiber-fabric-and-material",
    "pattern_surface": "rule-pattern-and-surface",
    "fit": "rule-fit-taxonomy",
    "silhouette": "rule-silhouette-and-proportion",
    "body_garment": "rule-body-to-garment-relationship",
    "size_fit": "rule-size-physical-fit-evidence",
    "visual_effects": "rule-visual-effects-and-appearance",
    "comfort": "rule-comfort-movement-and-practicality",
    "preferences": "rule-preferences-style-and-context",
    "alternatives": "rule-selection-transformation-alternatives",
    "evidence": "rule-evidence-confidence-and-limitations",
    "learning": "rule-history-feedback-and-learning",
}

TERM_KINDS = (
    "garment",
    "garment_construction",
    "fit",
    "silhouette",
    "material",
    "textile",
    "pattern",
)

MEASUREMENT_RULE_ID = "rule-size-physical-fit-evidence"

PROFILE_FIT_VALUES = {
    "compression": "compression-fit",
    "fitted": "fitted-fit",
    "regular": "regular-fit",
    "relaxed": "relaxed-fit",
    "loose": "loose-fit",
    "oversized": "oversized-fit",
}

BUILDER_FIT_VALUES = {
    "slim": "slim-fit",
    "relaxed": "relaxed-fit",
    "tailored": "tailored-fit",
}


def _label_key(value: str) -> str:
    return " ".join(value.casefold().replace("-", " ").replace("_", " ").split())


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


def _alias_refs(index: dict, canonical_id: str) -> tuple[dict, ...]:
    return tuple(
        {
            **_ref(doc, index),
            "alias": doc["alias"],
        }
        for doc in sorted(index["by_id"].values(), key=lambda item: item["doc_id"])
        if doc["doc_type"] == "alias" and doc["canonical_id"] == canonical_id
    )


def concept_identity(index: dict, canonical_id: str, entity_kind: str) -> dict | None:
    """Exact canonical identity for one supported knowledge kind."""
    term = index["by_canonical"].get(("term", canonical_id))
    if term is None or term.get("entity_kind") != entity_kind:
        return None
    payload = deepcopy(term["payload"])
    return {
        **_ref(term, index),
        "canonical_id": canonical_id,
        "entity_kind": entity_kind,
        "name": payload.get("name"),
        "payload": payload,
        "aliases": _alias_refs(index, canonical_id),
        "related": concept_relationships(index, canonical_id),
    }


def resolve_garment_concept(
    index: dict, value: object, *, entity_kind: str | None = None,
) -> dict:
    """Resolve a label, alias or canonical ID without guessing on a tie."""
    resolution = corpus.resolve_concept(index, value, entity_kind=entity_kind)
    if resolution.kind in ("unknown", "ambiguous"):
        return {
            "query": value,
            "resolution": resolution.kind,
            "canonical_ids": resolution.canonical_ids,
            "identity": None,
        }
    canonical_id = resolution.canonical_ids[0]
    term = index["by_canonical"].get(("term", canonical_id))
    if term is None:
        return {
            "query": value,
            "resolution": resolution.kind,
            "canonical_ids": resolution.canonical_ids,
            "identity": None,
        }
    identity = concept_identity(index, canonical_id, term["entity_kind"])
    exact = (
        isinstance(value, str)
        and identity is not None
        and _label_key(value) in {
            _label_key(canonical_id),
            _label_key(identity["name"] or ""),
        }
    )
    return {
        "query": value,
        "resolution": "exact" if exact else resolution.kind,
        "canonical_ids": resolution.canonical_ids,
        "identity": identity,
    }


def resolve_operational_fit(
    index: dict, value: object, *, source: str = "profile",
) -> dict:
    """Map stored Profile or Builder fit values without changing the bridge."""
    mappings = {"profile": PROFILE_FIT_VALUES, "builder": BUILDER_FIT_VALUES}
    if source not in mappings:
        raise ValueError(f"unknown fit value source: {source}")
    canonical_id = mappings[source].get(_label_key(str(value or "")))
    if canonical_id is None:
        return resolve_garment_concept(index, value, entity_kind="fit")
    return {
        "query": value,
        "resolution": "operational_fit_value",
        "source": source,
        "canonical_ids": (canonical_id,),
        "identity": concept_identity(index, canonical_id, "fit"),
    }


def concept_relationships(index: dict, canonical_id: str) -> tuple[dict, ...]:
    """Relationship documents touching one canonical concept, in stable order."""
    relationships = []
    for doc in sorted(index["by_id"].values(), key=lambda item: item["doc_id"]):
        if doc["doc_type"] != "relationship":
            continue
        if canonical_id not in (doc["subject"], doc["object"]):
            continue
        outgoing = doc["subject"] == canonical_id
        target = index["by_canonical"].get(
            ("term", doc["object"] if outgoing else doc["subject"])
        )
        relationships.append({
            **_ref(doc, index),
            "rel_type": doc["rel_type"],
            "role": doc.get("role"),
            "direction": "outgoing" if outgoing else "incoming",
            "related_id": doc["object"] if outgoing else doc["subject"],
            "related_entity_kind": target.get("entity_kind") if target else None,
        })
    return tuple(relationships)


def concept_alternatives(index: dict, canonical_id: str) -> tuple[dict, ...]:
    """Outgoing alternative candidates with their explicit conditions."""
    alternatives = []
    for doc in sorted(index["by_id"].values(), key=lambda item: item["doc_id"]):
        if (
            doc["doc_type"] != "relationship"
            or doc.get("role") != "alternative"
            or doc["subject"] != canonical_id
        ):
            continue
        target = index["by_canonical"].get(("term", doc["object"]))
        target_identity = (
            concept_identity(index, doc["object"], target["entity_kind"])
            if target is not None
            else None
        )
        alternatives.append({
            **_ref(doc, index),
            "rel_type": doc["rel_type"],
            "alternative_kind": doc.get("alternative_kind"),
            "canonical_id": doc["object"],
            "target": target_identity,
            "claims": tuple(
                claim_reference(index, doc["doc_id"], claim["claim_id"])
                for claim in doc.get("claims", ())
            ),
            "limitations": tuple(doc.get("limitations") or ()),
        })
    return tuple(alternatives)


def claim_reference(
    index: dict, doc_id: str, claim_id: str, *, revision: int | None = None,
) -> dict:
    """Resolve one exact claim and its local evidence revisions."""
    doc = index["by_id"].get(doc_id)
    if doc is None:
        return {"reference": None, "claim": None, "issue": "missing_document"}
    if revision is not None and revision != doc["version"]:
        return {"reference": None, "claim": None, "issue": "revision_mismatch"}
    claim = next((item for item in doc.get("claims", ()) if item["claim_id"] == claim_id), None)
    if claim is None:
        return {"reference": None, "claim": None, "issue": "missing_claim"}

    evidence = []
    for ref in claim.get("evidence") or ():
        if ref["kind"] == "local":
            source = index["by_id"].get(ref["doc_id"])
            evidence.append({
                "kind": "local",
                "doc_id": ref["doc_id"],
                "revision": source["version"] if source else None,
                "status": source["status"] if source else None,
                "resolved": source is not None,
            })
        else:
            evidence.append(deepcopy(ref))
    return {
        "reference": {
            "doc_id": doc_id,
            "revision": doc["version"],
            "claim_id": claim_id,
            "customer_eligible": _customer_eligible(doc, index),
        },
        "claim": deepcopy(claim),
        "evidence": evidence,
        "issue": None,
    }


def subject_claims(index: dict, subject: str) -> tuple[dict, ...]:
    """Exact claim references for one approved K10.1 subject."""
    rule_id = SUBJECT_RULES.get(subject)
    doc = index["by_id"].get(rule_id) if rule_id else None
    if doc is None or doc["doc_type"] != "rule":
        return ()
    return tuple(
        claim_reference(index, doc["doc_id"], claim["claim_id"])
        for claim in doc.get("claims", ())
    )


def subject_coverage(index: dict) -> dict[str, dict]:
    """Coverage summary for every approved K10.1 subject."""
    coverage = {}
    for subject, rule_id in SUBJECT_RULES.items():
        doc = index["by_id"].get(rule_id)
        claims = subject_claims(index, subject)
        coverage[subject] = {
            "rule_id": rule_id,
            "present": doc is not None and doc["doc_type"] == "rule",
            "status": doc["status"] if doc is not None else None,
            "customer_eligible": _customer_eligible(doc, index) if doc is not None else False,
            "claim_count": len(claims),
            "claims": claims,
        }
    return coverage


def concepts(index: dict, entity_kind: str) -> tuple[dict, ...]:
    """Exact canonical identities for one supported knowledge kind."""
    return tuple(
        identity for canonical_id in sorted(
            term["canonical_id"]
            for term in index["by_canonical"].values()
            if term.get("entity_kind") == entity_kind
        )
        if (identity := concept_identity(index, canonical_id, entity_kind)) is not None
    )


def measurement_contract(index: dict) -> dict | None:
    """The measurement/ease ownership contract and its exact claims."""
    doc = index["by_id"].get(MEASUREMENT_RULE_ID)
    if doc is None:
        return None
    return {
        **_ref(doc, index),
        "payload": deepcopy(doc["payload"]),
        "claims": tuple(
            claim_reference(index, doc["doc_id"], claim["claim_id"])
            for claim in doc.get("claims", ())
        ),
    }


__all__ = [
    "BUILDER_FIT_VALUES",
    "K10_SUBJECTS",
    "MEASUREMENT_RULE_ID",
    "PROFILE_FIT_VALUES",
    "SUBJECT_RULES",
    "TERM_KINDS",
    "claim_reference",
    "concept_alternatives",
    "concept_identity",
    "concept_relationships",
    "concepts",
    "measurement_contract",
    "resolve_garment_concept",
    "resolve_operational_fit",
    "subject_claims",
    "subject_coverage",
]
