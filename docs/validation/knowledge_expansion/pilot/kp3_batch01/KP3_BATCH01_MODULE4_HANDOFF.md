# KP3.1 Batch 01 → Module 4 Handoff (decision/consumption gaps)

Evidence: KP3.1 scenarios; all gaps are **consumption** gaps, not missing knowledge.

| # | Domain | Staged field | Access today | Evaluator limitation | Customer usefulness | Module 4 package | Acceptance scenario |
|---|---|---|---|---|---|---|---|
| 1 | KE9A garment | payload.construction_notes/sleeve/neckline/length | garment_access.concept_identity | garment_intelligence never reads them | Richer garment understanding, layering/occasion reasoning | D3 Fashion intelligence | Same 3-item outfit: construction-aware layering finding changes when sleeve/neckline supplied, no size claims |
| 2 | KE6 hair | payload.volume/texture | corpus resolver | K7 pilot uses code constants, not corpus payload | Appearance suitability from real knowledge | D2 Appearance intelligence | hair-buzz with KNOWN volume vs UNKNOWN produces distinct, explained feasibility wording |
| 3 | KE9B footwear | payload.sole_type/comfort | K11 subtype rules | term payload unused in footwear resolution | Practical/style footwear findings | D3 | chelsea-boots with sole_type changes a practical finding; no medical claim |
| 4 | KE8 color | added claims (undertone) | claim_reference | no color finding/explanation reads term claims | Explanation evidence | D7 Explanation intelligence | beige explanation cites its claim when present, same ranking |
| 5 | KE12 occasion | added claims | claim_reference | findings use payload only (already rich) | Explanation evidence | D5 Contextual + D7 | daily-work explanation includes evidence, same dress findings |
| 6 | Lifecycle | published→draft demotion in proposals | corpus status | proposal mechanics replace published docs with drafts | Prevents silent customer-visibility loss | D8 Shared decision quality (+ governance) | Enrichment batch on published record keeps published doc intact and stages additive claims |

D0/D1/D4/D6 dependencies: none of these fields currently reach candidate
generation, filtering, scoring or ranking; consuming them is a D3/D2/D7
task preceded by D1 information resolution. Not every collection gap is
Module 4: none of the above is a knowledge gap; separate evidence-review
and release restrictions still apply.

## KP3.1R addendum - lifecycle isolation (not a Module 4 package)

Finding: enrichment proposals replaced 3 published docs with drafts in the KP3.1 candidate snapshot (published subset 66 -> 63). Corrected by test-only dual views (A authoritative / B isolated inspection) in `backend/tests/test_kp31_lifecycle_isolation.py` (4 passed). No evaluator or production code changed.

Module 4 implication (D8 shared decision quality): future enriched-knowledge consumption must read proposed content through an explicit proposal channel (separate index/claims override) while customer-facing retrieval always resolves the authoritative published version. No customer-eligibility change is authorized by this addendum.
