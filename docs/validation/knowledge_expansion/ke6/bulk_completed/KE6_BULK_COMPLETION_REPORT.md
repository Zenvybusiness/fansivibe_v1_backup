# KE6 bulk completion report

Input: 66 research candidates from `bulk_research/`. No live staging.

## Counts

| Measure | Result |
| --- | --- |
| Rows with an exact existing canonical identity (name or related identities) | 24 |
| Family-compatible parent bindings proposed | 20 (17 variant-action, 1 profile-enrichment, 2 new-collection) |
| Rows with no resolvable parent | 42 |
| Profiles supplied | 10 |
| Profiles passing schema, family and rule-reference checks | 10 |
| Profiles absent | 56 |
| Insufficient-evidence holds preserved | 15 |
| Ready updates | 0 |
| Proposed creations (mechanically valid, isolated validation) | 6 |
| Male-scope triage | 9 defer, 4 review, 53 retain |

## Proposed creations (validated in an isolated protected root)

Batch `529636bd512875bb2d2122e81b596f11b78d0d3b328e9349489ed7f9d01ca491`:
dry run authorized, commit `staged`, retry `existing`.

| Document | Canonical | Parent |
| --- | --- | --- |
| `term-hair-feed-in-braids` | `hair-feed-in-braids` | `hair-cornrows@1` |
| `term-hair-modern-pompadour` | `hair-modern-pompadour` | `hair-classic-pompadour@1` |
| `term-hair-brushed-up-undercut` | `hair-brushed-up-undercut` | `hair-textured-quiff@1` |
| `term-hair-french-braid` | `hair-french-braid` | none (independent) |
| `term-hair-dutch-braid` | `hair-dutch-braid` | none (independent) |
| `term-hair-flat-twists` | `hair-flat-twists` | `hair-two-strand-twists@1` |

These are proposals only. The identities are not reserved or authorized; the
grant does not exist.

## Files

- `bulk_completed/KE6_BULK_IDENTITY_BINDINGS.csv` - every binding with parent version and digest.
- `bulk_completed/KE6_BULK_PROFILE_COMPLETION.csv` - the ten profiles and their identity results.
- `bulk_completed/KE6_BULK_CREATE_SCOPE.csv`, `KE6_BULK_CREATE_ALLOCATIONS.json`,
  `KE6_BULK_CREATE_WORKBOOK.xlsx`, `KE6_BULK_CREATE_CLAIMS_INPUT.csv`.
- `KE6_BULK_ROW_DISPOSITIONS.csv`, `KE6_BULK_HOLD_REGISTER.csv`, `KE6_BULK_VALIDATION_REPORT.md`.

## Remaining blockers (human decisions)

1. Steward review of the 6 create claims/profiles and the 20 parent bindings; `limited` support is not upgraded.
2. Evidence metadata: titles/organizations/source types are unverified for most provenance rows (3 URLs returned no title). `source_type` is blank for 83 of 90 provenance rows.
3. The 15 `unknown` holds stay blocked.
4. 56 rows have no profile. Family alone cannot supply construction_class, construction, variation_axes or claim references, and inventing them is not allowed.
5. Some intended parents are themselves pending creates (rounded Afro, slick-back), so their variants cannot bind yet.
6. Profile-enrichment rows need merge semantics or a steward decision; replacing an existing profile is not done.
7. Governance must approve and reserve the 6 proposed create identities before any grant.
8. Male-scope decisions remain for the 9 deferred and 4 review candidates.

The existing 21-update batch and seven-record creation package are unchanged.
