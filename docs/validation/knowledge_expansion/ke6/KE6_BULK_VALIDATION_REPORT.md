# KE6 bulk research validation

Dataset rows: 66. Ready to ingest: 0. Blocked: 66.

## Hard blockers

- Rows with a target identity or parent: 0.
- Rows with a profile: 10; profiles passing schema/family/rule checks: 10.
- Support: [('limited', 51), ('unknown', 15)] (unknown rows preserved as holds).
- Provenance entries: 90; source_type filled: 7; independently re-opened this turn: 7.
- Rows whose dataset source URL is absent from provenance: 16.
- Variant rows without a resolved parent: 42.

## Reason counts

| Reason | Count |
| --- | --- |
| no_target_identity_or_parent | 66 |
| no_profile | 56 |
| variant_parent_unresolved | 42 |
| source_not_in_provenance | 16 |
| hold_insufficient_evidence | 15 |
| male_scope_defer | 9 |

## Men's scope triage

- Defer as low male relevance: 9: Long pixie, Textured pixie, Asymmetrical pixie, Undercut pixie, Asymmetrical bob, French bob, Layered bob, Curly bob, Bixie.
- Review as possibly unisex: 4: Butterfly cut, Chignon, French twist, Pinned updo.
- Retain: 53.

## Ingestion scope

- Update scope: 0 records (no row names an existing target document).
- Create scope: 0 records (no row supplies an approved canonical/document identity or complete validated profile).
- Required authorization: none. The existing 21-update batch and 7-record creation package are unchanged.

## What is needed to make rows ingestible

1. A target: existing canonical/doc ID for enrichment/variant, or a proposed identity for create.
2. Exact parent version and digest for every variant binding.
3. A complete profile (family, construction_class, construction, variation_axes, claim_references).
4. Source metadata (title, organization, source type) for every provenance row and a re-opened source where the claim is new.
5. Steward review; `limited` support is not upgraded.
