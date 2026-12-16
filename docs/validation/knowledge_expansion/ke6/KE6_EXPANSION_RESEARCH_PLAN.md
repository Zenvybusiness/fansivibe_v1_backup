# KE6 inventory reconciliation and expansion plan

## Reconciled counts

| Measure | Count | Meaning |
| --- | --- | --- |
| Candidate names | 100 | Syllabus names collected (plus 1 corpus reconciliation row) |
| Canonical hairstyle identities named | 31 | Unique candidate IDs in the inventory |
| Variants or aliases classified | 5 | Rows routed as existing variant/alias or terminology |
| Structured knowledge records in corpus | 489 | Authoritative corpus documents |
| Published knowledge | 66 | Usable published records |
| Draft/non-published corpus records | 423 | See status breakdown |
| Live staged records (batch) | 21 | 21-update protected batch |
| Stored candidate rows | 21 | 19 live staged + 2 authoritative |
| Prepared create candidates | 7 | Not created yet |

Corpus status: draft 414, published 66, reviewed 9.

### Why 21 / 19 / 1 / 2 appear
- The 21-document live batch covers 19 candidates in the 100 list; the other 2 batch documents are outside that list (supporting/other records). The 101st inventory row (corpus reconciliation) also matches a staged update, which is why a raw CSV count can read 20 staged / 22 stored while the 100-candidate count is 19 staged / 21 stored.
- Of the 21 stored candidate rows, 19 are live staged updates and 2 were already authoritative.
- The authoritative rows are: hair-caesar (Existing authoritative term, Independent); hair-blunt-fringe-crop (Existing variant or alias, Named variation).
- "One authoritative category" counts a row whose identity is a broader category/terminology entry, not a new standalone hairstyle; "two authoritative candidates" counts the two stored rows. They are different units (row classification vs stored documents), which is the source of the apparent mismatch.
- Names collected are not knowledge stored: 79 candidate names have no stored record yet, including the 7 prepared creates.

## Prioritized bulk collection plan

Targets: 66 rows (43 held, 23 missing).

| Batch | Priority | Family | Rows | Required actions |
| --- | --- | --- | --- | --- |
| KE6-B01 | P1 | medium_and_long_layered | 1 | Evidence improvement (reuse existing research) (1) |
| KE6-B02 | P2 | medium_and_long_layered | 6 | Variant representation (5), Existing profile enrichment (1) |
| KE6-B03 | P2 | braids | 5 | Existing profile enrichment (3), Variant representation (2) |
| KE6-B04 | P2 | natural_texture | 5 | Variant representation (4), Existing profile enrichment (1) |
| KE6-B05 | P2 | pixie | 5 | Variant representation (4), Existing profile enrichment (1) |
| KE6-B06 | P2 | bob_and_lob | 4 | Variant representation (4) |
| KE6-B07 | P2 | parted | 4 | Existing profile enrichment (2), Variant representation (2) |
| KE6-B08 | P2 | swept | 4 | Variant representation (4) |
| KE6-B09 | P2 | lifted | 3 | Variant representation (3) |
| KE6-B10 | P2 | tied_and_arranged | 3 | Variant representation (3) |
| KE6-B11 | P2 | twists_and_locs | 3 | Variant representation (3) |
| KE6-B12 | P3 | braids | 3 | New knowledge collection (3) |
| KE6-B13 | P3 | lifted | 3 | New knowledge collection (3) |
| KE6-B14 | P3 | medium_and_long_layered | 2 | New knowledge collection (2) |
| KE6-B15 | P3 | twists_and_locs | 2 | New knowledge collection (2) |
| KE6-B16 | P3 | pixie | 1 | New knowledge collection (1) |
| KE6-B17 | P3 | tied_and_arranged | 1 | New knowledge collection (1) |
| KE6-B18 | P4 | natural_texture | 3 | Supporting record (no new hairstyle) (2), Variant representation (1) |
| KE6-B19 | P4 | lifted | 2 | Variant representation (2) |
| KE6-B20 | P4 | swept | 2 | Variant representation (2) |
| KE6-B21 | P4 | tied_and_arranged | 2 | Variant representation (2) |
| KE6-B22 | P4 | medium_and_long_layered | 1 | Supporting record (no new hairstyle) (1) |
| KE6-B23 | P4 | twists_and_locs | 1 | Variant representation (1) |

Action totals:

- Variant representation: 42
- New knowledge collection: 12
- Existing profile enrichment: 8
- Supporting record (no new hairstyle): 3
- Evidence improvement (reuse existing research): 1

Priority: P1 reuses existing research batches R01-R04; P2 held identities/profiles; P3 new independent or named-variation knowledge; P4 supporting/modifier records.

Male relevance: the two explicit deferrals (classic pixie, blunt bob) are create candidates, not in these 66 rows; no row here is auto-deferred without evidence, and no gender-exclusive reclassification is made.
