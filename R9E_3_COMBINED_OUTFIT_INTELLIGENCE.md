# R9E-3 — Combined Outfit, Aesthetic, Occasion and Lifestyle Intelligence

## Result

The existing KE10–KE12 corpus already has broad draft guidance for outfit components, layering, substitutions, aesthetics, occasion variation and practical constraints. A new knowledge batch was not justified: the gaps seen here were in the recommendation handoff and in what the current evaluator can prove, not missing reusable records. No corpus records or eligibility rules were changed.

Fixed one concrete D6 → D3 input gap in `recommend_outfits_internal`: each generated outfit candidate now carries the colors of its selected items and the requested aesthetic. D3 can therefore evaluate the actual assembled outfit instead of receiving an outfit with those fields absent. Existing D6 scoring, preference tie-breaks and hard constraints were not changed.

This is a narrow evaluator-input improvement, not demonstrated ranking improvement. In five matched runs, authoritative-only and injected-development candidate order and compatibility points were identical. D3 returned `unknown` for component compatibility in every scenario; it returned `supported_feasible` for component completeness. The available evidence did not justify stronger compatibility or occasion claims.

## Existing knowledge and evidence boundary

Existing reusable records include `rule-k11-outfit-fundamentals`, `rule-k11-garment-combination`, `rule-k11-layering`, `rule-k11-outfit-templates`, `rule-k11-occasion-lifestyle-practical`, `rule-k11-style-identity-aesthetic` and `rule-k11-evidence-confidence`. They cover flexible outfit slots, conditional component combinations and substitutions, layering, style mixing, occasion and practical factors, and uncertainty. Existing outfit formula rules do not become D6 rank signals just because they are present in the injected corpus.

The five traces actually surfaced these canonical resolved references in D3: `term-loafers`, `term-cotton`, `term-leather`, `term-classic`, `term-wool`, `term-linen`, `term-white`, `term-cream`, and `rule-color-personal-harmony` (scenario-specific subsets are in the JSON trace). No new R9E-3 claim IDs were created or consumed. The rule reference `rule-color-personal-harmony` was evidence returned in the existing D3 color evaluation; it did not create a D6 ranking change. Outfit candidate colors and aesthetic were passed as real inputs and appear in D3’s evaluated color identities and aesthetic labels.

External references checked to bound the advice:

- [UGA Career Center — Dress for Success](https://career.uga.edu/dress_for_success): guidance varies by workplace/company; when a dress code is unclear, ask the workplace. This is career-center guidance, not a universal office standard.
- [REI Expert Advice — Layering Basics](https://www.rei.com/learn/expert-advice/layering-basics.html): explains outdoor layer functions and notes that activity and personal exertion affect clothing needs. Its outdoor examples do not establish universal fashion or comfort suitability.

These sources support conditional interpretation of existing guidance. No new record is attributed to them.

## Matched scenarios

All candidates below were supplied to the existing D6 candidate-input path; none were automatically generated from a catalog. Each baseline used the same customer/preferences and candidate set without the injected merged snapshot. Development used the same inputs with the verified merged snapshot injected. `ranking_points` are the existing D6 compatibility points.

| Scenario | Selected supplied items | D3 finding and actual inputs/references | Baseline → development |
|---|---|---|---|
| Office wardrobe | Navy Oxford shirt (`…0001`), beige chinos (`…0002`), brown loafers (`…0003`) | Completeness `supported_feasible`; compatibility `unknown`. D3 received navy/beige/brown. References: `term-loafers`, `term-cotton`, `term-leather`; color evidence field `rule-color-personal-harmony`. | Same look, 75.5 points; no ranking change. |
| Date / classic preference | Burgundy shirt (`…000b`), black trousers (`…000c`), black loafers (`…000d`) | Completeness `supported_feasible`; compatibility `unknown`. D3 received burgundy/black and explicit aesthetic `classic`. References: `term-loafers`, `term-cotton`, `term-classic`, `term-wool`, `term-leather`; color evidence field `rule-color-personal-harmony`. | Same look, 83 points; no ranking change. |
| Hot weather / walking | White T-shirt (`…0015`), beige linen shorts (`…0016`), white sneakers (`…0017`) | Completeness `supported_feasible`; compatibility `unknown`. D3 received white/beige. References: `term-cotton`, `term-linen`; color evidence field `term-white`. No claim of comfort or heat suitability was established for these specific products. | Same look, 70.5 points; no ranking change. |
| Travel / low maintenance | Blue shirt (`…001f`), navy trousers (`…0020`), white sneakers (`…0021`) | Completeness `supported_feasible`; compatibility `unknown`. D3 received blue/navy/white. Reference: `term-cotton`; color evidence field `rule-color-personal-harmony`. Maintenance preference was supplied, but no travel or care record changed D6 scoring. | Same look, 70.5 points; no ranking change. |
| Indian wedding / incomplete components | Cream kurta (`…0029`), cream churidar (`…002a`); no footwear candidate supplied | Completeness `supported_feasible` for the supplied top/bottom slots; compatibility `unknown`. D3 received cream. References: `term-cotton`; color evidence field `term-cream`. Event formality, host/venue requirements, and footwear requirements remain unknown; this is not a verified complete formal-event recommendation. | Same look, 79.5 points; no ranking change. |

Exact UUIDs, selected slots, D3 fields, scores, holds and supplied candidate inventories are recorded in [scenario_results.json](docs/validation/knowledge_expansion/ke9e/scenario_results.json).

Rejected items: none in the supplied candidate fixtures; each scenario produced one ranked composition. No rejection or substitution was invented. D6’s composition assembler generated combinations from supplied items, but this test did not establish a new semantic substitution capability.

## Decision-path status

- **D3 input handoff: improved.** Selected component colors and the requested aesthetic now reach the existing outfit evaluator. The trace shows the actual fields evaluated.
- **D6 selection/ranking: unchanged.** It continues to rank with the existing compatibility score and preference tie-break. No K11 draft rule was made rankable and no numeric weight was introduced.
- **K11 formulas, occasion/lifestyle constraints, and substitutions: partial.** Their records exist, but generated D6 candidates do not identify a requested formula for the evaluator, and the current D6 ranking does not use the K11 formula/occasion guidance as a ranking contract. The precise missing connection is a supported formula/occasion result in the D6 candidate-ranking contract. No ranking change was asserted without it.
- **Practical suitability: partial.** Weather, care, material performance, fit and comfort remain unknown where item-level construction/specification and customer constraints were absent. Category knowledge does not establish an individual item’s properties.
- **Cultural context: conditional.** “Indian wedding” alone does not establish the host’s dress code or venue requirements. The system needs those requirements from the user or event context before claiming suitability.

## Counts and verification

- Before and after: 489 authoritative documents, 617 active development overlay records, 1,011 merged active documents, 34 verified archives.
- No knowledge batch, schema, authoritative document or customer eligibility changed. Development knowledge remains draft-only.
- `python -m pytest -q backend/tests/test_r9e3_combined_outfit_intelligence.py backend/tests/test_recommendation_intelligence.py backend/tests/test_outfit_and_aesthetic_evaluation.py backend/tests/test_k11_outfit_intelligence.py backend/tests/test_k11_outfit_guidance.py`: **81 passed**. One non-fatal pytest cache permission warning.
- After adding consumed reference fields to the trace, the five-scenario test was rerun: **1 passed** (same cache warning).
- `python backend/scripts/dev_knowledge.py archive-verify`: **34/34 archives verified**, `ok: true`.
- Customer boundary was checked in the scenario test. No production activation, commit or push.

## Remaining limits

The evaluator now receives the assembled colors and target aesthetic, but the sample did not produce a more specific compatibility status or a changed ranking. Occasion requirements and item-level practical specifications remain incomplete. Full K11 formula/substitution use in candidate ranking needs an existing-contract connection and evidence-backed acceptance criteria; this task did not expand that contract.
