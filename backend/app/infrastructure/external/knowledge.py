"""Knowledge source adapters.

`CatalogKnowledgeSource` serves the hairstyle and grooming look catalogs from
the in-code catalog (`app/data/catalog.py`) — deterministic, offline-safe, and
the approved knowledge seed (K9.1). It implements the `KnowledgeSource` port
with the two KN-10 access paths:

- ``lookup_hairstyle_look`` — exact keyed reads (validation, references).
- ``retrieve_hairstyle_looks`` — filtered/derived reads for the Decision
  Engine's candidate generation; deprecated entries are filtered, never
  served (KN-3), validated before they reach the engine.
- ``lookup_grooming_look`` — exact keyed reads for grooming looks.
- ``retrieve_grooming_looks`` — filtered/derived reads for the Decision
  Engine's candidate generation; deprecated entries are filtered, never
  served (KN-3), validated before they reach the engine.

The catalog content version (`knowledge_version`) is served alongside so
consumers can version-cite knowledge without touching user data (KN-7/KN-9).
"""

from __future__ import annotations

from copy import deepcopy
from typing import Optional

from app.data import catalog
from app.data.ffo import corpus, grooming_access
from app.domain.ports.external import KnowledgeError
from app.domain.value_objects import HairstyleRecommendation


# Fields a valid hairstyle look entry must carry (mirrors the wire DTO and
# the `looks` table payload contract).
_REQUIRED_TEXT_FIELDS = ("title", "description", "stylingTips", "maintenance", "bestFor")

# Fields a valid grooming look entry must carry (mirrors the wire DTO and
# the `looks` table payload contract for grooming).
_GREQUIRED_TEXT_FIELDS = ("title", "description", "stylingTips", "maintenance", "bestFor")


def _validate_occasion(entry: dict) -> dict:
    """Validate one `#21` occasion entry; raise `KnowledgeError` when malformed.

    Shape-only validation (DEC-014 freezes the 9 rows in `catalog.py`;
    this never invents codes — it only refuses to serve malformed rows).
    """
    code = entry.get("code")
    if not isinstance(code, str) or not code.strip():
        raise KnowledgeError("knowledge occasion entry has no stable code")
    label = entry.get("label")
    if not isinstance(label, str) or not label.strip():
        raise KnowledgeError(f"knowledge occasion '{code}' has invalid 'label'")
    order = entry.get("sortOrder")
    if isinstance(order, bool) or not isinstance(order, int) or order < 1:
        raise KnowledgeError(f"knowledge occasion '{code}' has invalid 'sortOrder'")
    return entry


def _validate_item_reference(entry: dict) -> dict:
    """Validate one `#22` item-reference entry; raise `KnowledgeError` if malformed.

    Frozen DEC-014 shape `{code, label, category, sortOrder}` — system-owned
    reference codes only (no user_id, price, vendor, stock, media, UUID).
    """
    code = entry.get("code")
    if not isinstance(code, str) or not code.strip():
        raise KnowledgeError("knowledge item entry has no stable code")
    label = entry.get("label")
    if not isinstance(label, str) or not label.strip():
        raise KnowledgeError(f"knowledge item '{code}' has invalid 'label'")
    category = entry.get("category")
    if not isinstance(category, str) or not category.strip():
        raise KnowledgeError(f"knowledge item '{code}' has invalid 'category'")
    order = entry.get("sortOrder")
    if isinstance(order, bool) or not isinstance(order, int) or order < 1:
        raise KnowledgeError(f"knowledge item '{code}' has invalid 'sortOrder'")
    return entry


def _validate_entry(entry: dict) -> dict:
    """Validate one catalog entry; raise `KnowledgeError` when malformed.

    Read-time validation (KNOWLEDGE_ARCHITECTURE §3.3): a look that fails
    validation is never served — the engine must not see fabricated rows.
    """
    code = entry.get("code")
    if not isinstance(code, str) or not code.strip():
        raise KnowledgeError("knowledge look entry has no stable code")

    for field in _REQUIRED_TEXT_FIELDS:
        if not isinstance(entry.get(field), str) or not entry.get(field).strip():
            raise KnowledgeError(f"knowledge look '{code}' has invalid '{field}'")

    reasons = entry.get("reasons")
    if not isinstance(reasons, list) or not reasons:
        raise KnowledgeError(f"knowledge look '{code}' has empty 'reasons'")

    score = entry.get("scoreSeed")
    if isinstance(score, bool) or not isinstance(score, (int, float)):
        raise KnowledgeError(f"knowledge look '{code}' has invalid 'scoreSeed'")
    if not (0.0 <= float(score) <= 1.0):
        raise KnowledgeError(f"knowledge look '{code}' has out-of-range 'scoreSeed'")

    return entry


def _validate_grooming_entry(entry: dict) -> dict:
    """Validate one grooming catalog entry; raise `KnowledgeError` when malformed.

    Read-time validation (KNOWLEDGE_ARCHITECTURE §3.3): a look that fails
    validation is never served — the engine must not see fabricated rows.
    """
    code = entry.get("code")
    if not isinstance(code, str) or not code.strip():
        raise KnowledgeError("knowledge grooming entry has no stable code")

    for field in _GREQUIRED_TEXT_FIELDS:
        if not isinstance(entry.get(field), str) or not entry.get(field).strip():
            raise KnowledgeError(f"knowledge grooming look '{code}' has invalid '{field}'")

    reasons = entry.get("reasons")
    if not isinstance(reasons, list) or not reasons:
        raise KnowledgeError(f"knowledge grooming look '{code}' has empty 'reasons'")

    score = entry.get("scoreSeed")
    if isinstance(score, bool) or not isinstance(score, (int, float)):
        raise KnowledgeError(f"knowledge grooming look '{code}' has invalid 'scoreSeed'")
    if not (0.0 <= float(score) <= 1.0):
        raise KnowledgeError(f"knowledge grooming look '{code}' has out-of-range 'scoreSeed'")

    return entry


def _to_recommendation(entry: dict) -> HairstyleRecommendation:
    return HairstyleRecommendation(
        id=entry["code"],
        name=entry["title"],
        description=entry["description"],
        matchScore=float(entry["scoreSeed"]),
        reasons=list(entry["reasons"]),
        stylingTips=entry["stylingTips"],
        maintenance=entry["maintenance"],
        bestFor=entry["bestFor"],
    )


def _to_grooming_recommendation(entry: dict) -> "GroomingRecommendation":
    """Convert a validated grooming catalog entry to a wire DTO."""
    from app.domain.value_objects import GroomingRecommendation  # noqa: F811

    return GroomingRecommendation(
        id=entry["code"],
        name=entry["title"],
        description=entry["description"],
        matchScore=float(entry["scoreSeed"]),
        reasons=list(entry["reasons"]),
        stylingTips=entry["stylingTips"],
        maintenance=entry["maintenance"],
        bestFor=entry["bestFor"],
        icon=None,
    )


def _is_deprecated(entry: dict) -> bool:
    return bool(entry.get("deprecated", False))


def _load_corpus_index() -> dict:
    try:
        return corpus.build_index(corpus.load_documents())
    except corpus.CorpusError as exc:
        raise KnowledgeError(f"invalid knowledge corpus: {exc}") from exc


def _project_hairstyle_profile(
    index: dict,
    canonical_id: str,
    *,
    eligibility_preview: bool = False,
    qualitative_approvals: dict[str, corpus.QualitativeRuleApproval] | None = None,
) -> dict | None:
    """Inspect one exact profile or preview evidence eligibility in isolation.

    The preview does not authorize term publication or serve any customer path.
    The adapter normally supplies a fully validated index. Recheck pins so a
    missing or stale dependency in an isolated snapshot cannot substitute a claim.
    """
    term = index["by_canonical"].get(("term", canonical_id))
    if term is None or term.get("entity_kind") != "hair":
        return None
    profile = term["payload"].get("profile")
    if profile is None or (eligibility_preview and not corpus.is_customer_evidence(term, index)):
        return None

    by_id = index["by_id"]
    claims = []
    for reference in profile["claim_references"]:
        target = by_id.get(reference["doc_id"])
        claim = None
        if target is not None and target["version"] == reference["revision"]:
            claim = next(
                (item for item in target.get("claims", ()) if item["claim_id"] == reference["claim_id"]),
                None,
            )
        if claim is not None and eligibility_preview:
            if not corpus.is_customer_evidence(target, index) or not corpus.is_rankable(
                target, by_id, qualitative_approvals,
            ):
                claim = None
            elif any(
                evidence["kind"] == "local"
                and (evidence["doc_id"] not in by_id
                     or not corpus.is_customer_evidence(by_id[evidence["doc_id"]], index))
                for evidence in claim.get("evidence", ())
            ):
                claim = None
        if claim is None:
            if reference["essential"]:
                return None
            continue
        claims.append({
            **reference,
            "document_status": target["status"],
            "document_provenance": target["provenance"],
            "claim": claim,
        })

    return deepcopy({
        "canonical_id": canonical_id,
        "doc_id": term["doc_id"],
        "name": term["payload"].get("name", term["payload"]["style"]),
        "revision": term["version"],
        "status": term["status"],
        "provenance": term["provenance"],
        "family": profile["family"],
        "construction_class": profile["construction_class"],
        "construction": profile["construction"],
        "variation_axes": profile["variation_axes"],
        "claims": claims,
        **{
            field: term["payload"][field]
            for field in ("catalog_batch", "catalog_classification", "variant_of", "construction_notes")
            if field in term["payload"]
        },
    })


# Internal comparison candidates. Catalog copy does not establish the full
# regional construction of either canonical profile.
_RELATED_HAIRSTYLE_PROFILES = {
    "textured_quiff": "hair-textured-quiff",
    "classic_pompadour": "hair-classic-pompadour",
}

_GROOMING_LOOK_ASSOCIATIONS = {
    "structured_goatee": ("grooming-classic-goatee", "Chin framing is shared; upper-lip coverage and the exact perimeter are unresolved."),
    "classic_stubble": ("grooming-stubble", "The 3 mm catalog target describes stubble; overlapping length ranges do not establish a named variant."),
    "full_beard": ("grooming-full-beard", "Full-beard framing is shared; the catalog does not establish regional coverage or moustache connection."),
    "goatee_with_mustache": ("grooming-goatee-with-moustache", "Both combine chin and upper-lip hair; the catalog does not specify mouth-corner connection."),
}


class CatalogKnowledgeSource:
    """`KnowledgeSource` backed by `catalog.HAIRSTYLE_LOOKS` and
    `catalog.GROOMING_LOOKS`.

    Deterministic test/unit source and the approved knowledge seed. The
    running API also uses it (no user data — catalog only, KN-2/KN-9). A
    DB-backed implementation of the same port can replace it without
    touching consumers.
    """

    knowledge_version: str = catalog.KNOWLEDGE_VERSION

    def lookup_hairstyle_look(self, code: str) -> Optional[HairstyleRecommendation]:
        for entry in catalog.HAIRSTYLE_LOOKS:
            entry = _validate_entry(entry)
            if entry["code"] == code:
                return _to_recommendation(entry)
        return None

    def retrieve_hairstyle_looks(self) -> list[HairstyleRecommendation]:
        return [
            _to_recommendation(entry)
            for entry in catalog.HAIRSTYLE_LOOKS
            if not _is_deprecated(_validate_entry(entry))
        ]

    def lookup_internal_hairstyle_profile(self, canonical_id: str) -> dict | None:
        """Inspect an exact canonical profile, including unpublished guidance."""
        return _project_hairstyle_profile(_load_corpus_index(), canonical_id)

    def retrieve_internal_hairstyle_profiles(self) -> list[dict]:
        """Inspect typed profiles in canonical ID order using one corpus snapshot."""
        index = _load_corpus_index()
        return [
            profile
            for _, canonical_id in sorted(index["by_canonical"])
            if (profile := _project_hairstyle_profile(index, canonical_id)) is not None
        ]

    def inspect_hairstyle_look_association(self, code: str) -> dict | None:
        """Return the original look and any internal related comparison candidate."""
        look = self.lookup_hairstyle_look(code)
        if look is None:
            return None
        canonical_id = _RELATED_HAIRSTYLE_PROFILES.get(code)
        association = None
        if canonical_id is not None:
            profile = self.lookup_internal_hairstyle_profile(canonical_id)
            if profile is not None:
                association = {"qualification": "related", "profile": profile}
        return {"look": look, "association": association}

    def lookup_grooming_look(self, code: str) -> Optional["GroomingRecommendation"]:
        """Exact keyed read for a grooming look by its stable code."""
        for entry in catalog.GROOMING_LOOKS:
            entry = _validate_grooming_entry(entry)
            if entry["code"] == code:
                return _to_grooming_recommendation(entry)
        return None

    def lookup_internal_grooming_profile(self, canonical_id: str) -> dict | None:
        """Inspect an exact canonical ID, including draft construction evidence."""
        return grooming_access.grooming_profile(_load_corpus_index(), canonical_id)

    def retrieve_internal_grooming_profiles(self) -> list[dict]:
        """List grooming profiles in canonical ID order from a single snapshot."""
        index = _load_corpus_index()
        return [
            profile
            for (_, canonical_id), term in sorted(index["by_canonical"].items())
            if term.get("entity_kind") == "grooming"
            if (profile := grooming_access.grooming_profile(index, canonical_id)) is not None
        ]

    def lookup_internal_grooming_claim(self, doc_id: str, revision: int, claim_id: str) -> dict:
        """Resolve only the supplied grooming evidence revision."""
        return grooming_access.lookup_claim(_load_corpus_index(), doc_id, revision, claim_id)

    def retrieve_internal_general_grooming(
        self, *, objective: str | None = None, region: str | None = None,
    ) -> dict:
        return grooming_access.general_grooming(_load_corpus_index(), objective=objective, region=region)

    def inspect_grooming_look_association(self, code: str) -> dict | None:
        """Report the operational look and its internal comparison status."""
        look = self.lookup_grooming_look(code)
        if look is None:
            return None
        candidate = _GROOMING_LOOK_ASSOCIATIONS.get(code)
        association = {"qualification": "unresolved", "reason": "No verified canonical comparison."}
        if candidate:
            canonical_id, reason = candidate
            profile = self.lookup_internal_grooming_profile(canonical_id)
            association = {
                "canonical_id": canonical_id,
                "revision": profile["revision"] if profile and profile["complete"] else None,
                "qualification": "related" if profile and profile["complete"] else "unresolved",
                "reason": reason if profile and profile["complete"] else "Canonical comparison unavailable.",
            }
        return {"look": look, "association": association}

    def retrieve_grooming_looks(self) -> list["GroomingRecommendation"]:
        """Filtered/derived reads for the Decision Engine's candidate generation.

        Deprecated entries are filtered, never served (KN-3), validated before
        they reach the engine.
        """
        return [
            _to_grooming_recommendation(entry)
            for entry in catalog.GROOMING_LOOKS
            if not _is_deprecated(_validate_grooming_entry(entry))
        ]

    def retrieve_occasions(self) -> list[dict]:
        """Ordered `#21` occasion rows from the frozen K9.1 config (DEC-014 P-1).

        Served verbatim in config order (deterministic `sortOrder` 1..9);
        malformed rows raise instead of serving invented vocabulary.
        """
        return [_validate_occasion(dict(entry)) for entry in catalog.KNOWLEDGE_OCCASIONS]

    def retrieve_item_references(self) -> list[dict]:
        """Ordered `#22` item-reference rows from the K9.1 config (DEC-014 P-2).

        Currently content-gated (empty): the architecture serves the catalog
        once authoritative content is supplied; nothing is invented here.
        """
        return [_validate_item_reference(dict(entry)) for entry in catalog.ITEM_REFERENCES]

    def retrieve_corpus_documents(self, doc_type: str | None = None) -> list[dict]:
        """Validated Phase 2A corpus documents, optionally filtered by type.

        Read-only integration over the file-backed corpus: every served doc
        passed `corpus.build_index` (shape, provenance, FFO references,
        duplicates). Unknown `doc_type` or an invalid seed raises
        `KnowledgeError` — never partial data. Deterministic doc_id order.
        """
        if doc_type is not None and doc_type not in corpus.DOC_TYPES:
            raise KnowledgeError(f"unknown corpus doc_type '{doc_type}'")
        index = _load_corpus_index()
        docs = [index["by_id"][doc_id] for doc_id in sorted(index["by_id"])]
        if doc_type is not None:
            docs = [doc for doc in docs if doc["doc_type"] == doc_type]
        return docs
