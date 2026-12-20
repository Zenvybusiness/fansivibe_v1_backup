# WD-D4 Windows reconciliation

## Scope and evidence

S01 supports an empty local composition, slot selection, replacement and removal,
bounded owner-scoped evaluation and saving through the existing outfit endpoint.
The existing generator requires a top and bottom. The current wardrobe contract
does not identify one-piece garments independently, so those combinations remain
unsupported. No physical-fit decision is made.

S02 uses the customer's saved outfits as supported references. The original
snapshot and reference identity remain intact. Matching compares recorded
category, color and material; alternatives and missing requirements are explicit.
Selections require confirmation. External catalog publication and live image
extraction remain gated. The existing outfit scanner remains accessible, with
no automatic transfer of its output into the saved-reference matcher.

S03 retains the selected occasion through evaluation and saving, and optionally
links an owned event. Existing composition receives all selected garments as
mandatory anchors. Occasion scoring is limited by the existing category rules.
Weather is unknown by default and can be supplied explicitly for supported
conditions. No location or forecast is inferred.
The existing Stylist receiver accepts one anchor, an occasion and optional event
context. Full multi-anchor and context handoff requires protected receiver work.

S04 uses immutable saved snapshots, current collection availability, revised
combinations, deletion and the existing confirmed wear sheet. Save retries retain
the idempotency key. Account changes invalidate open screens and parent refresh
runs on return. Persistent replay and concurrency remain unverified.

S05 derives category counts and current-item wear rankings from actual data.
Multi-garment wear groups are counted from the owner ledger with a bounded scan
and labeled as a lower bound if incomplete. Existing save and wear services
provide learning signals. Guest selections are ephemeral and cannot call
authenticated evaluation or persistence.

S06 reuses the existing scorer, candidate generation, privacy controls, save and
wear services. S07 uses the existing theme and navigation entry points without a
visual redesign. S08 uses focused offline tests; live services and native
acceptance remain pending.

## Finding and journey reconciliation

| IDs | Evidence and remaining work |
| --- | --- |
| B01-02 | Parent refresh on return and explicit insight refresh. Runtime freshness remains to be verified. |
| B01-09 | Manual-from-empty and saved-reference recreation are available. Governed external references remain pending. |
| B01-10 | Occasion reaches evaluation and composition. Existing scoring taxonomy limits occasion distinctions. |
| B01-12 | Historical unavailable items and refresh are supported. Deletion impact preview remains open. |
| B03-03, B03-04, B03-07, B03-10 | Provisional association with ownership, snapshot and replay evidence. Original criteria unavailable. |
| B04-03, B04-06, B04-09 | Provisional association with matching, occasion and privacy-gated evaluation. Original criteria unavailable. |
| B05-01, B05-02, B05-03, B05-04, B05-05 | Provisional association with historical lifecycle, insights and account isolation. Original criteria unavailable. |

J05, J06, J07, J10 and J11 have the independently feasible flows above.
J12 and account and failure-recovery journeys remain provisional pending original
criterion-level and cross-tab evidence. This does not close any of the 56 findings.

## Open gates

Retain D2 visual corrections, brown taxonomy, extraction attribute persistence,
the original pagination finding, physical body-fit authorization, verified
measurements and composition, catalog authority, protected Stylist integration,
PostgreSQL concurrency and persistent replay, skipped database tests, live
extraction and reasoning, cross-tab integration, Android and iOS acceptance, and
all approved release gates. D5 has not started.
