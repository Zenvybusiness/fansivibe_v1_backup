# KP3.1 Batch 01 → Next Collection Recommendations

Lessons (from actual results, not assumed):

1. **Prioritize fields evaluators actually read.** In this batch, enriched
   construction/zone/sole fields were retrieved but unconsumed (R4/R5). Next
   batches should prefer fields with existing consumers (garment fit/silhouette/
   material/category; color semantic_family; occasion payload; rule when/effect
   inputs) until Module 4 D3/D2 consumes construction detail.
2. **Do not replace published documents with draft proposals for enrichment.**
   The candidate snapshot lost 3 records from published-only retrieval.
   Stage additive claim proposals (or new claims on the existing published doc
   via governance) instead of full-document draft replacements.
3. **Keep construction/zone/comfort fields collection-only for now** rather
   than deprioritizing them entirely: they are Module 4 inputs (handoff #1–#3).
4. **Require accessible sources for essential claims.** Wahl (403) and SATRA
   (member-gated) blocked two claims; prefer open full-text professional sources
   or arrange access before assigning such fields.
5. **Texture/length hair fields stay UNKNOWN** until licensed-barber review;
   do not infer from photos.
6. **Evidence registry**: claims attached to staged drafts are retrievable only
   internally; plan explanation-level consumption (D7) explicitly.
7. **Field requirements needing clarification**: how to represent "variants
   exist" qualifiers, palette naming, and claim IDs (provisional `draft-<ref>`
   prefix needs a governance convention).

No change to the Master Excel standard is made by these recommendations; any
standard amendment requires separate documented approval.
