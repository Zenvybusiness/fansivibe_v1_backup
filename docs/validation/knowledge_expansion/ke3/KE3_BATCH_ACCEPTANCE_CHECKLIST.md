# KE3 Batch Acceptance Checklist

A batch = one founder-assigned set of KE2 records (recommended 5–10 pilot-scale).
Passing this checklist means **ready for technical ingestion review (KE4)** —
never customer release. Release remains governance (K15.3: usage decision →
lifecycle → separate release authorization).

## Gates (all must pass; any failure = hold, factual falsity = reject)

1. **Completeness**: required fields populated or explicitly UNKNOWN with reason; no blank-required cells.
2. **Identity consistency**: updates reference existing canonical_ids; creates use proposed_new_identity only; no alias collisions; variants linked via variant_of.
3. **Attribute validity**: values within VOCAB/schema constraints; no invented enum values; units where applicable.
4. **Evidence traceability**: every factual claim → EV-#### row → real locator (+section); claim support level recorded honestly (incl. contradictory).
5. **Claim support**: no claim marked supported on editorial/brand evidence alone where professional source required (per claim-requirements CSV); 2 currently-unsupported corpus claims remain flagged, not papered over.
6. **Uncertainty recorded**: conditions/exceptions/limitations present; subjective claims labeled subjective.
7. **Relationship consistency**: endpoints resolve or EXTERNAL-flagged; rel_type from registry; direction correct.
8. **Visual provenance**: every VIS row has creator/provenance/permissions; any `unknown` permission blocks that use (not the batch, unless the batch claims that use).
9. **Review requirements**: essential claims have R3 outcome or explicit pending state; reviewer ≠ researcher for essential claims; corrections preserve prior version + reason.
10. **Representation compatibility**: each row maps per KE2 mapping register, or is RG-tagged with its blocker named (RG-01…12) — RG rows may batch-collect but are **not ingestion-ready**.
11. **No lifecycle overreach**: no row claims published/released/approved status from spreadsheet state; corpus untouched by collection.
12. **Duplicate check**: no duplicate research (registry searched), no duplicate identities created across concurrent batches.

## Hold conditions (fixable before ingestion)

Missing locator/section · unclassified source in registry · permission unknown
where use claimed · reviewer expertise mismatch · unresolved conflict between
sources (needs scoped resolution note) · RG-blocked records (collect, don't ingest).

## Reject conditions (return to research)

Fabricated or unverifiable citation · AI-generated content presented as sourced ·
medical/suitability claims without professional basis · duplicate canonical
identity · evidence that does not support the claim as written · status cells
used to simulate approval/publication.

## Mapping to KE14–KE18

Gates 1–3, 7, 10 → KE14 (structure/ingestion quality) · 4–6, 9 → KE15 (evidence
& review quality) · 8 → KE16 (visual quality/rights) · 11–12 → KE17 (governance
integrity) · end-to-end batch dry-run → KE18 (decision usefulness with Module 4).
