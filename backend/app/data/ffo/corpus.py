"""FFO knowledge corpus — versioned curated-document ingestion (Phase 2A).

File-backed documents are validated against the envelope and applicable term
schema before indexing. Corpus checks also cover registered kinds and
relationship types, unique identifiers, and local alias targets.
"""

from __future__ import annotations

import json
from collections import defaultdict
from contextvars import ContextVar
from copy import deepcopy
from dataclasses import dataclass
from hashlib import sha256
from math import isnan
from pathlib import Path

from app.data.ffo import FFO_VERSION, list_schemas, load_schema, archive_store
from app.data.ffo.validation import corpus_schema_errors

_DEFAULT_DOCUMENTS_DIR = Path(__file__).resolve().parent / "knowledge" / "documents"
DOCUMENTS_DIR = _DEFAULT_DOCUMENTS_DIR
_RELATIONSHIPS_PATH = (
    Path(__file__).resolve().parent / "knowledge" / "relationships" / "relationship_types.json"
)
_ALIASES_PATH = DOCUMENTS_DIR.parent / "aliases" / "canonical_aliases.json"
_KNOWLEDGE_ROOT: ContextVar[Path | None] = ContextVar("ffo_knowledge_root", default=None)


def set_knowledge_root(root: Path | None):
    return _KNOWLEDGE_ROOT.set(Path(root) if root else None)


def reset_knowledge_root(token) -> None:
    _KNOWLEDGE_ROOT.reset(token)


def knowledge_path(default: Path, relative: str) -> Path:
    root = _KNOWLEDGE_ROOT.get()
    if root is not None:
        return root / relative
    default = Path(default)
    if default.exists():
        return default
    archive = archive_store.authoritative_root()
    if archive is not None:
        candidate = archive / relative
        if candidate.exists():
            return candidate
    return default


_knowledge_path = knowledge_path


DOC_TYPES = ("term", "alias", "relationship", "rule")
STATUSES = ("draft", "reviewed", "published", "deprecated")
SOURCE_TYPES = (
    "AUTHORITATIVE",
    "PROFESSIONAL",
    "INDUSTRY",
    "COMMUNITY",
    "INFERRED",
    "MODEL_GENERATED",
)


class CorpusError(ValueError):
    """A corpus document failed to load, validate, or index.

    Subclasses :class:`ValueError` (mirrors the KnowledgeError rationale)
    so callers treating bad system-owned content as a value problem keep
    working unchanged. Never carries user data.
    """


def validate_document(doc: dict) -> list[str]:
    """Structural validation of one knowledge document; [] means valid."""
    if not isinstance(doc, dict):
        return ["document must be an object"]

    doc_id = doc.get("doc_id")
    label = doc_id if isinstance(doc_id, str) else "<unknown>"
    errors = corpus_schema_errors("knowledge_document", doc)

    # JSON Schema accepts integral floats. Document revisions have always
    # used Python integers, including in the reasoning digest contract.
    if type(doc.get("version")) is float:
        errors.append("version: must be an integer revision")
    if "x-ffo-version" in doc and doc["x-ffo-version"] != FFO_VERSION:
        errors.append(f"x-ffo-version: expected {FFO_VERSION!r}")

    provenance = doc.get("provenance")
    confidence = provenance.get("confidence") if isinstance(provenance, dict) else None
    if isinstance(confidence, float) and isnan(confidence):
        errors.append("provenance.confidence: must be finite")

    kind = doc.get("entity_kind")
    registered_kind = kind in list_schemas()
    if kind is not None and not registered_kind:
        errors.append("entity_kind: must be a registered FFO schema")
    payload = doc.get("payload")
    if doc.get("doc_type") == "term" and registered_kind and isinstance(payload, dict):
        errors.extend(corpus_schema_errors(kind, payload, root="payload"))

    if doc.get("doc_type") == "relationship":
        rel_types = json.loads(_knowledge_path(_RELATIONSHIPS_PATH, "relationships/relationship_types.json").read_text(encoding="utf-8"))["relationships"]
        if doc.get("rel_type") not in rel_types:
            errors.append("rel_type: must be a known relationship type")

    if not errors:
        claim_ids: set[str] = set()
        for claim in doc.get("claims", []):
            claim_id = claim["claim_id"]
            if claim_id in claim_ids:
                errors.append(f"claims: duplicate claim_id '{claim_id}'")
            claim_ids.add(claim_id)
            review = claim.get("review")
            if review and review["document_version"] > doc["version"]:
                errors.append(f"claims.{claim_id}.review: document revision is in the future")
            for reference in claim.get("evidence") or ():
                if reference["kind"] == "local" and reference["doc_id"] == doc_id:
                    errors.append(f"claims.{claim_id}.evidence: self-reference is not support")

    return [f"{label}: {error}" for error in errors]


def _documents_dir() -> Path:
    root = _KNOWLEDGE_ROOT.get()
    if root is not None:
        return root / "documents"
    loose = Path(DOCUMENTS_DIR)
    if loose.exists() and any(loose.glob("*.json")):
        return loose
    if loose != _DEFAULT_DOCUMENTS_DIR:
        return loose
    archive = archive_store.authoritative_root()
    return archive / "documents" if archive is not None else loose


def load_documents(directory: Path | None = None) -> list[dict]:
    """Load `*.json` documents in sorted filename order; JSON errors raise."""
    docs = []
    for path in sorted(Path(directory or _documents_dir()).glob("*.json")):
        try:
            docs.append(json.loads(path.read_text(encoding="utf-8")))
        except (json.JSONDecodeError, OSError) as exc:
            raise CorpusError(f"cannot load corpus document '{path.name}': {exc}") from exc
    return docs


@dataclass(frozen=True)
class ConceptResolution:
    raw_value: object
    kind: str
    canonical_ids: tuple[str, ...] = ()


def _label_key(value: str) -> str:
    return " ".join(value.casefold().replace("-", " ").replace("_", " ").split())


def resolve_concept(
    index: dict, value: object, *, entity_kind: str | None = None,
) -> ConceptResolution:
    """Resolve an ID, term name or alias in scope without guessing on a tie."""
    if not isinstance(value, str) or not (key := _label_key(value)):
        return ConceptResolution(value, "unknown")
    scoped = index["labels"].get(key, {})
    ids = {
        canonical_id: kind
        for scope, matches in scoped.items()
        if entity_kind is None or scope == entity_kind
        for canonical_id, kind in matches.items()
    }
    candidates = tuple(sorted(ids))
    if len(candidates) != 1:
        return ConceptResolution(value, "ambiguous" if candidates else "unknown", candidates)
    canonical_id = candidates[0]
    kind = ids[canonical_id]
    if value == canonical_id and kind == "equivalent":
        kind = "exact"
    return ConceptResolution(value, kind, candidates)


def alias_documents_for_concept(
    index: dict, value: object, canonical_id: str, *, entity_kind: str,
) -> tuple[dict, ...]:
    """Return exact stored alias documents matching one resolved canonical identity."""
    if not isinstance(value, str) or not (key := _label_key(value)):
        return ()
    target = index["by_canonical"].get(("term", canonical_id))
    if target is None or target.get("entity_kind") != entity_kind:
        return ()
    return tuple(
        doc for doc in index["by_id"].values()
        if doc.get("doc_type") == "alias"
        and doc.get("canonical_id") == canonical_id
        and doc.get("entity_kind") in (None, entity_kind)
        and _label_key(doc.get("alias", "")) == key
    )


def concept_relationship(index: dict, source: str, target: str) -> str | None:
    """Describe a direct relationship from a local source to a local target."""
    terms = index["by_canonical"]
    if ("term", source) not in terms or ("term", target) not in terms:
        return None
    forward = index["relationships"].get((source, target), set())
    reverse = index["relationships"].get((target, source), set())
    if "IS_A" in forward and "IS_A" in reverse:
        return "ambiguous"
    if "IS_A" in forward:
        return "broader"
    if "IS_A" in reverse:
        return "narrower"
    return "related" if forward or reverse else None


def _alias_mapping_kinds() -> dict[tuple[str, str], str]:
    config = json.loads(_knowledge_path(_ALIASES_PATH, "aliases/canonical_aliases.json").read_text(encoding="utf-8"))
    return {
        (_label_key(alias), entry["canonical"]): entry["mapping_kind"]
        for entry in config["canonical_entities"]
        if entry.get("mapping_kind") in ("related", "broader", "narrower")
        for alias in entry["aliases"]
    }


def _validate_profile_references(doc: dict, references: list[dict], by_id: dict) -> None:
    profile_id = doc["doc_id"]
    seen = set()
    for position, ref in enumerate(references):
        path = f"{profile_id}: payload.profile.claim_references[{position}]"
        target_id = ref["doc_id"]
        key = (target_id, ref["claim_id"])
        if key in seen:
            raise CorpusError(f"{path}: duplicate claim reference")
        seen.add(key)
        if target_id == profile_id:
            raise CorpusError(f"{path}: profile cannot reference itself")
        target = by_id.get(target_id)
        if target is None:
            raise CorpusError(f"{path}: unknown document '{target_id}'")
        allowed_kinds = (
            ("hair", "grooming", "accessory")
            if ref["role"] == "visual_effect"
            else (doc["entity_kind"],)
        )
        if target["doc_type"] != "rule" or target.get("entity_kind") not in allowed_kinds:
            raise CorpusError(f"{path}: expected a compatible rule for role '{ref['role']}'")
        if type(ref["revision"]) is not int or ref["revision"] != target["version"]:
            raise CorpusError(f"{path}: stale or invalid revision for '{target_id}'")
        claim = next((c for c in target.get("claims", ()) if c["claim_id"] == ref["claim_id"]), None)
        if claim is None:
            raise CorpusError(f"{path}: unknown claim '{ref['claim_id']}' in '{target_id}'")
        if ref["role"] == "construction" and claim["claim_type"] != "construction":
            raise CorpusError(f"{path}: construction role requires a construction claim")

    # Profile links end at rules. Local claim evidence can still link back to
    # this profile, directly or through other documents or profiles.
    pending = [ref["doc_id"] for ref in references]
    visited = set()
    while pending:
        target_id = pending.pop()
        if target_id == profile_id:
            raise CorpusError(f"{profile_id}: cyclic profile evidence dependency")
        if target_id in visited or target_id not in by_id:
            continue
        visited.add(target_id)
        target = by_id[target_id]
        pending.extend(
            ref["doc_id"] for claim in target.get("claims", ())
            for ref in claim.get("evidence", ()) if ref["kind"] == "local"
        )
        if target["doc_type"] == "term" and target.get("entity_kind") in ("hair", "grooming"):
            pending.extend(
                ref["doc_id"] for ref in target["payload"].get("profile", {}).get("claim_references", ())
            )


def build_index(docs: list) -> dict:
    """Validate + index documents; duplicates/collisions raise CorpusError.

    Index: by_id, by_canonical {(doc_type, canonical_id): doc} for terms
    (terms own canonicals — aliases legally share targets, FFO §35),
    aliases {alias: canonical_id}, versions {doc_id: version}.
    Same doc_id twice is always a duplicate (files are the source of
    truth — no merge). Alias targets must resolve to a term canonical_id
    in the same set (relationship subjects/objects stay free strings:
    they may name external concepts).
    """
    by_id: dict[str, dict] = {}
    by_canonical: dict[tuple, dict] = {}
    versions: dict[str, int] = {}

    for doc in docs or []:
        errors = validate_document(doc)
        doc_id = doc.get("doc_id") if isinstance(doc, dict) else None
        if errors:
            raise CorpusError("; ".join(errors))
        if doc_id in by_id:
            raise CorpusError(f"duplicate doc_id '{doc_id}'")
        canonical_id = doc.get("canonical_id")
        if doc["doc_type"] == "term":
            key = ("term", canonical_id)
            if key in by_canonical:
                raise CorpusError(
                    f"canonical collision: '{canonical_id}' already claimed by a 'term' doc"
                )
            by_canonical[key] = doc
        by_id[doc_id] = doc
        versions[doc_id] = doc["version"]

    for doc_id, doc in by_id.items():
        for claim in doc.get("claims", []):
            for reference in claim.get("evidence") or ():
                if reference["kind"] == "local" and reference["doc_id"] not in by_id:
                    target = reference["doc_id"]
                    raise CorpusError(
                        f"{doc_id}: claims.{claim['claim_id']}.evidence: unknown local document '{target}'"
                    )

        if doc["doc_type"] == "term" and doc.get("entity_kind") in ("hair", "grooming"):
            payload = doc["payload"]
            profile = payload.get("profile")
            if profile is not None:
                _validate_profile_references(doc, profile["claim_references"], by_id)
            variant = payload.get("variant_of")
            if (variant is not None) != (payload.get("catalog_classification") == "named_variation"):
                raise CorpusError(f"{doc['doc_id']}: named variation must have a pinned parent")
            if variant is not None:
                if (
                    not isinstance(variant, dict) or set(variant) != {"canonical_id", "revision"}
                    or not isinstance(variant["canonical_id"], str) or type(variant["revision"]) is not int
                ):
                    raise CorpusError(f"{doc['doc_id']}: invalid named-variation pin")
                parent = by_canonical.get(("term", variant["canonical_id"]))
                parent_profile = (
                    parent["payload"].get("profile")
                    if parent and parent["entity_kind"] == doc["entity_kind"]
                    else None
                )
                if (
                    profile is None or parent is doc or parent_profile is None
                    or parent["version"] != variant["revision"] or parent["payload"].get("variant_of")
                    or parent_profile["family"] != profile["family"]
                ):
                    raise CorpusError(f"{doc['doc_id']}: invalid or stale named-variation parent")

    return {
        "by_id": by_id, "versions": versions,
        **_canonical_projection(by_id, by_canonical),
    }


def _canonical_projection(by_id: dict, by_canonical: dict) -> dict:
    alias_mapping_kinds = _alias_mapping_kinds()
    relationships: dict[tuple[str, str], set[str]] = defaultdict(set)
    labels: dict[str, dict[str, dict[str, str]]] = defaultdict(lambda: defaultdict(dict))
    for (_, canonical), term in by_canonical.items():
        name = term["payload"].get("name")
        for label in (canonical, name):
            if isinstance(label, str) and (key := _label_key(label)):
                labels[key][term["entity_kind"]][canonical] = "equivalent"

    scoped_aliases: dict[tuple[str, str], str] = {}
    literal_aliases: dict[str, set[str]] = defaultdict(set)
    for doc_id, doc in by_id.items():
        if doc["doc_type"] == "relationship":
            relationships[doc["subject"], doc["object"]].add(doc["rel_type"])
        if doc["doc_type"] != "alias":
            continue
        alias, target = doc["alias"], doc["canonical_id"]
        term = by_canonical.get(("term", target))
        if term is None:
            raise CorpusError(f"alias '{alias}' targets unknown term '{target}'")
        scope = term["entity_kind"]
        if doc.get("entity_kind") not in (None, scope):
            raise CorpusError(f"{doc_id}: alias scope does not match target kind '{scope}'")
        key = _label_key(alias)
        if not key:
            raise CorpusError(f"{doc_id}: alias has no lookup text after normalization")
        previous = scoped_aliases.setdefault((scope, key), target)
        if previous != target:
            raise CorpusError(f"alias collision: '{alias}' maps to two canonicals in '{scope}'")
        literal_aliases[alias].add(target)
        matches = labels[key][scope]
        matches.setdefault(target, alias_mapping_kinds.get((key, target), "equivalent"))

    # Preserve the legacy literal map for current consumers. A cross-domain
    # homonym requires scope and cannot be expressed in that flat map.
    aliases = {alias: next(iter(ids)) for alias, ids in literal_aliases.items() if len(ids) == 1}
    return {
        "by_canonical": by_canonical, "aliases": aliases,
        "labels": labels, "relationships": relationships,
    }


def corpus_versions(index: dict) -> dict:
    """Per-document versions {doc_id: version} from a built index."""
    return dict(index.get("versions", {}))


def is_published(doc: dict) -> bool:
    """Check document lifecycle independently of references and rankability."""
    return doc["status"] == "published"


def is_customer_evidence(doc: dict, index: dict) -> bool:
    """Check publication of a validated record and its canonical dependencies."""
    if not is_published(doc):
        return False
    terms = index["by_canonical"]
    if doc["doc_type"] == "alias":
        target = terms.get(("term", doc["canonical_id"]))
        return target is not None and is_published(target)
    if doc["doc_type"] == "relationship":
        for endpoint in (doc["subject"], doc["object"]):
            target = terms.get(("term", endpoint))
            if target is not None and not is_published(target):
                return False
    return True


def customer_canonical_index(index: dict) -> dict:
    """Derive current canonical lookup from the full validated corpus index.

    External relationship endpoints can remain evidence, but cannot form a
    customer canonical edge without two eligible local terms.
    """
    terms = {
        key: term for key, term in index["by_canonical"].items() if is_published(term)
    }
    canonical_docs = {}
    for doc_id, doc in index["by_id"].items():
        if doc["doc_type"] == "alias" and is_customer_evidence(doc, index):
            canonical_docs[doc_id] = doc
        elif doc["doc_type"] == "relationship" and is_published(doc):
            if all(("term", doc[field]) in terms for field in ("subject", "object")):
                canonical_docs[doc_id] = doc
    return _canonical_projection(canonical_docs, terms)


def lookup_historical_term(index: dict, canonical_id: str) -> dict | None:
    """Resolve a published or deprecated identity by exact canonical ID."""
    term = index["by_canonical"].get(("term", canonical_id))
    return term if term is not None and term["status"] in ("published", "deprecated") else None


def has_numeric_confidence(doc: dict) -> bool:
    """Whether a validated document can populate numeric retrieval evidence."""
    return doc["provenance"]["confidence"] is not None


@dataclass(frozen=True)
class QualitativeRuleApproval:
    """Externally supplied decision pins. The pilot has no production supplier."""

    review_digest: str
    usage_digest: str
    release_digest: str | None = None


def qualitative_rule_digest(doc: dict, by_id: dict, *, release: bool = False) -> str:
    """Bind decisions to the rule, claim reviews and referenced local source bodies."""
    rule = dict(doc)
    if not release:
        for key in ("status", "published_at"):
            rule.pop(key, None)
    local_sources = {
        ref["doc_id"]: by_id.get(ref["doc_id"])
        for claim in doc.get("claims", ())
        for ref in claim.get("evidence") or ()
        if ref["kind"] == "local"
    }
    snapshot = {
        "purpose": "ffo-qualitative-release/1" if release else "ffo-qualitative-review/1",
        "rule": rule,
        "local_sources": local_sources,
    }
    canonical = json.dumps(snapshot, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return sha256(canonical.encode("utf-8")).hexdigest()


def qualitative_rule_reviewed(doc: dict, by_id: dict, approval: QualitativeRuleApproval) -> bool:
    """Check a validated rule against its separately supplied review and usage pins."""
    if doc["doc_type"] != "rule" or has_numeric_confidence(doc) or doc["status"] == "draft":
        return False
    payload = doc["payload"]
    claims = doc.get("claims", ())
    if not payload["when"] or not any(
        claim["statement"] == payload["effect"]
        and claim.get("applicability", {}).get("conditions") == payload["when"]
        for claim in claims
    ):
        return False
    for claim in claims:
        applicability = claim.get("applicability", {})
        if (
            claim.get("support") not in ("limited", "supported")
            or not claim.get("evidence")
            or not applicability.get("scope")
            or not applicability.get("conditions")
            or not claim.get("limitations")
            or claim.get("review", {}).get("document_version") != doc["version"]
        ):
            return False
        for ref in claim["evidence"]:
            if ref["kind"] == "external":
                if not ref.get("locator"):
                    return False
            else:
                source = by_id.get(ref["doc_id"])
                # Pilot sources terminate at existing published numeric records.
                if source is None or not is_published(source) or not has_numeric_confidence(source):
                    return False
    digest = qualitative_rule_digest(doc, by_id)
    return approval.review_digest == digest and approval.usage_digest == digest


def is_rankable(doc: dict, by_id: dict, approvals: dict[str, QualitativeRuleApproval] | None) -> bool:
    """Preserve numeric retrieval and fail closed for unapproved qualitative rules."""
    if has_numeric_confidence(doc):
        return True
    approval = approvals.get(doc["doc_id"]) if approvals else None
    return (
        is_published(doc)
        and approval is not None
        and qualitative_rule_reviewed(doc, by_id, approval)
        and all(claim["support"] == "supported" for claim in doc["claims"])
        and approval.release_digest == qualitative_rule_digest(doc, by_id, release=True)
    )


def stale_claim_review_ids(doc: dict) -> tuple[str, ...]:
    """Identify explicitly reviewed claims pinned to older document revisions."""
    return tuple(
        claim["claim_id"]
        for claim in doc.get("claims", [])
        if claim.get("review") and claim["review"]["document_version"] < doc["version"]
    )


def content_digest(documents: list[dict]) -> str:
    """Versioned internal identity of content and its file-backed interpretation."""
    relationships = json.loads(_knowledge_path(_RELATIONSHIPS_PATH, "relationships/relationship_types.json").read_text(encoding="utf-8"))["relationships"]
    snapshot = {
        "identity_version": "ffo-content/2",
        "ffo_version": FFO_VERSION,
        "documents": sorted(documents, key=lambda doc: doc["doc_id"]),
        "schemas": {name: load_schema(name) for name in list_schemas()},
        "relationship_types": sorted(set(relationships)),
        "alias_mapping_kinds": [
            (alias, target, kind)
            for (alias, target), kind in sorted(_alias_mapping_kinds().items())
        ],
    }
    canonical = json.dumps(snapshot, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return sha256(canonical.encode("utf-8")).hexdigest()


def evidence_content(doc: dict) -> dict:
    """Validated knowledge content for the reasoning layer (Phase 3D).

    Returns the knowledge-bearing subset of a validated corpus document,
    always including its doc_id so consumers can verify belonging. Raises
    CorpusError on invalid docs (missing content where required) — never
    invents or summarizes. Per type:
      term → entity_kind + canonical_id + full payload
      alias → alias + canonical_id (+ entity_kind when present)
      relationship → rel_type + subject + object
      rule → full payload (when/effect)
    """
    errors = validate_document(doc)
    if errors:
        raise CorpusError("; ".join(errors))
    doc_type = doc["doc_type"]
    base: dict = {"doc_id": doc["doc_id"]}
    if doc_type == "term":
        base.update({
            "entity_kind": doc["entity_kind"],
            "canonical_id": doc["canonical_id"],
            "payload": dict(doc["payload"]),
        })
    elif doc_type == "alias":
        base.update({"alias": doc["alias"], "canonical_id": doc["canonical_id"]})
        if doc.get("entity_kind") is not None:
            base["entity_kind"] = doc["entity_kind"]
    elif doc_type == "relationship":
        base.update({
            "rel_type": doc["rel_type"],
            "subject": doc["subject"],
            "object": doc["object"],
        })
    elif doc_type == "rule":
        base.update({"payload": dict(doc["payload"])})
    else:  # unreachable post-validation; defensive, never silent
        raise CorpusError(f"unknown doc_type '{doc_type}'")
    if "claims" in doc:
        base["claims"] = deepcopy(doc["claims"])
    return base
