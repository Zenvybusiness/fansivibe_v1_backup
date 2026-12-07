"""Internal, exact color knowledge access over the validated FFO corpus.

This module exposes color identities, aliases, relationships, alternatives,
claims and palette semantics without changing production scoring. Draft
documents are inspectable here but are never marked customer-eligible.
"""

from __future__ import annotations

from copy import deepcopy

from app.data.ffo import corpus

OPERATIONAL_COLOR_CODES = (
    "black",
    "white",
    "navy",
    "charcoal",
    "grey",
    "beige",
    "burgundy",
    "olive",
    "khaki",
    "cream",
    "light_blue",
    "blush",
    "tan",
    "silver",
    "gold",
    "indigo",
    "stone",
)

PALETTE_RULE_ID = "rule-color-palette-vocabulary"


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


def color_identity(index: dict, canonical_id: str) -> dict | None:
    """Exact canonical identity, including operational and lifecycle metadata."""
    term = index["by_canonical"].get(("term", canonical_id))
    if term is None:
        return None
    payload = term["payload"]
    database_code = canonical_id if canonical_id in OPERATIONAL_COLOR_CODES else None
    return {
        **_ref(term, index),
        "canonical_id": canonical_id,
        "name": payload.get("name"),
        "semantic_family": payload.get("semantic_family"),
        "temperature": payload.get("temperature"),
        "finish": payload.get("finish"),
        "attributes": {
            "relationships": tuple(payload.get("relationships") or ()),
        },
        "database_code": database_code,
        "database_valid": database_code is not None,
        "operational_mapping": {
            "kind": "exact_operational_code" if database_code else "ffo_only",
            "database_code": database_code,
            "approximate": False,
        },
        "aliases": _alias_refs(index, canonical_id),
        "related": color_relationships(index, canonical_id),
    }


def resolve_color(index: dict, value: object) -> dict:
    """Resolve an input label without guessing across distinct identities."""
    resolution = corpus.resolve_concept(index, value, entity_kind="color")
    if resolution.kind in ("unknown", "ambiguous"):
        return {
            "query": value,
            "resolution": resolution.kind,
            "canonical_ids": resolution.canonical_ids,
            "identity": None,
        }
    canonical_id = resolution.canonical_ids[0]
    identity = color_identity(index, canonical_id)
    exact = (
        isinstance(value, str)
        and identity is not None
        and _label_key(value) in {_label_key(canonical_id), _label_key(identity["name"])}
    )
    return {
        "query": value,
        "resolution": "exact" if exact else "alias",
        "canonical_ids": resolution.canonical_ids,
        "identity": identity,
    }


def color_relationships(index: dict, canonical_id: str) -> tuple[dict, ...]:
    """Relationship documents touching one canonical color, in stable order."""
    relationships = []
    for doc in sorted(index["by_id"].values(), key=lambda item: item["doc_id"]):
        if doc["doc_type"] != "relationship":
            continue
        if canonical_id not in (doc["subject"], doc["object"]):
            continue
        outgoing = doc["subject"] == canonical_id
        relationships.append({
            **_ref(doc, index),
            "rel_type": doc["rel_type"],
            "role": doc.get("role"),
            "direction": "outgoing" if outgoing else "incoming",
            "related_id": doc["object"] if outgoing else doc["subject"],
        })
    return tuple(relationships)


def color_alternatives(index: dict, canonical_id: str) -> tuple[dict, ...]:
    """Outgoing alternative candidates; aliases are never returned here."""
    alternatives = []
    for doc in sorted(index["by_id"].values(), key=lambda item: item["doc_id"]):
        if (
            doc["doc_type"] != "relationship"
            or doc.get("role") != "alternative"
            or doc["subject"] != canonical_id
        ):
            continue
        target = color_identity(index, doc["object"])
        alternatives.append({
            **_ref(doc, index),
            "rel_type": doc["rel_type"],
            "alternative_kind": doc.get("alternative_kind"),
            "canonical_id": doc["object"],
            "target": target,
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


def color_claims(index: dict, *, rule_id: str | None = None) -> tuple[dict, ...]:
    """Exact claim references from color rules, optionally one rule."""
    claims = []
    for doc in sorted(index["by_id"].values(), key=lambda item: item["doc_id"]):
        if doc["doc_type"] != "rule" or doc.get("entity_kind") != "color":
            continue
        if rule_id is not None and doc["doc_id"] != rule_id:
            continue
        for claim in doc.get("claims", ()):
            claims.append(claim_reference(index, doc["doc_id"], claim["claim_id"]))
    return tuple(claims)


def palette_concepts(index: dict) -> dict:
    """Palette request semantics and their exact claim references."""
    doc = index["by_id"].get(PALETTE_RULE_ID)
    if doc is None:
        return {"palettes": {}, "request_values": (), "reference": None}
    claim_refs = {
        claim["claim_id"]: claim_reference(index, doc["doc_id"], claim["claim_id"])
        for claim in doc.get("claims", ())
    }
    palettes = {}
    for key, entry in (doc["payload"].get("palettes") or {}).items():
        palettes[key] = {
            **deepcopy(entry),
            **_ref(doc, index),
            "claim_reference": claim_refs.get(entry.get("claim_id")),
        }
    return {
        "palettes": palettes,
        "request_values": tuple(
            doc["payload"].get("palette_requests")
            or doc["payload"].get("when", {}).get("palette_requests")
            or ()
        ),
        "reference": _ref(doc, index),
    }


__all__ = [
    "OPERATIONAL_COLOR_CODES",
    "PALETTE_RULE_ID",
    "claim_reference",
    "color_alternatives",
    "color_claims",
    "color_identity",
    "color_relationships",
    "palette_concepts",
    "resolve_color",
]
