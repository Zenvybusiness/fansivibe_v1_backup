# D1.3 — Identity, Rule, and Relationship Resolution

## 1. Canonical & Alias Identity Resolution

`KnowledgeResolver` delegates canonical and alias resolution to `corpus.resolve_concept` without minting new identifiers, creating synonyms, or performing fuzzy guessing:

- **Exact canonical ID:** e.g. `canvas-tote` -> `resolution_kind="exact"`, `canonical_id="canvas-tote"`, `alias_used=None`.
- **Supported alias:** e.g. `tote-bag` -> `resolution_kind="narrower"` (via `alias-tote-bag`), `canonical_id="canvas-tote"`, `alias_used="tote-bag"`, `mapping_kind="narrower"`. The alias is never conflated with the target term.
- **Unresolved external endpoints:** `modernism` and `hip-hop` resolve to `resolution_kind="unknown"`, `resolution_status="unresolved"`.
- **Cross-domain mismatch:** Querying a valid canonical ID under an incompatible domain (e.g. `navy` in `garment`) yields `resolution_status="cross_domain_mismatch"`, `resolution_kind="cross_domain_mismatch"`, `eligible=False`.
- **Deprecated & ambiguous identities:** `status == "deprecated"` resolves with `resolution_status="deprecated"` and `eligible=False`; ties resolve to `resolution_status="ambiguous"` with `candidate_ids`.
- **Operational catalog vs FFO:** Operational codes (`textured_quiff`, `structured_goatee`, `office`, `navy`, `slim`) resolve via `KnowledgeSource` / `catalog` / domain operational mappers, explicitly recording `related` vs `exact` mapping kind and `unmapped_operational_catalog_item` when no FFO mapping exists.

## 2. Rule & Relationship Resolution

- **Rules:** `_extract_rules_for_domain` retrieves bounded rule references (`doc_id`, `revision`, `status`, `when`, `effect`, `customer_eligible`) without executing rule text or interpreting principles as machine-executable conditions.
- **Relationships:** `_extract_relationships` performs bounded direct relationship lookup (`subject`/`object` touching the resolved `canonical_id`), recording `endpoints_resolved=False` when an endpoint (such as `modernism` or `hip-hop`) is not a local canonical term. No unrestricted graph traversal is performed.
