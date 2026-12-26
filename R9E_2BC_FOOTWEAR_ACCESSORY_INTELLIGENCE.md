# R9E-2B/C — Footwear and Accessory Intelligence

## Result

Imported two governed development-only updates to existing rules. No terms, schemas or authoritative records changed. The rules remain draft-only and customer eligibility is unchanged.

| Existing canonical record | Imported claim IDs | Supported addition |
|---|---|---|
| `rule-k11-footwear` (KE9B) | `draft-r9e2bc-01`–`04` | Individual fit inputs; hiking activity/terrain/load; outsole and surface limitations; item-level upper/material tradeoffs |
| `rule-k11-accessories` (KE9C) | `draft-r9e2bc-05`–`08` | Backpack size and torso fit; loaded-pack adjustment; item-level leather composition/performance claims; limit on transferring textile-apparel care guidance |

The claims are scoped. REI’s hiking footwear information supports hiking construction and terrain observations, not an office shoe’s comfort or safety. REI’s backpack sizing guidance concerns backpacks. FTC leather guides bound material/performance representations; they do not prove individual comfort or durability. FTC apparel-care rules are not treated as footwear-care guidance.

## Sources accessed

- [How to Choose Hiking Boots and Shoes — REI Expert Advice](https://www.rei.com/learn/expert-advice/hiking-boots.html), sections on activity and terrain, upper materials, outsoles and fit (article lines 44–54, 204–213, 270–300 and 304–315). Supports KE9B claims 01–04 within hiking/product scope.
- [How to Size and Fit a Backpack — REI Expert Advice](https://www.rei.com/learn/expert-advice/backpacks-adjusting-fit.html), torso sizing and brand/model variation (39–50), hip size (52–59), suspension adjustment (60–65) and representative load/strap adjustment (66–109). Supports KE9C claims 05–06.
- [Guides for Select Leather and Imitation Leather Products, 16 CFR Part 24 — FTC](https://www.ftc.gov/sites/default/files/documents/federal_register_notices/guides-select-leather-and-imitation-leather-products-16-cfr-part-24/950918guidesforselectleather.pdf#page=6), §§24.0–24.4 (PDF lines 350–354 and 428–435). The scope includes bags, shoes and belts and bounds claims about product composition and performance. Supports KE9B claim 04 and KE9C claim 07.
- [Care Labeling of Textile Wearing Apparel and Certain Piece Goods — FTC](https://www.ftc.gov/legal-library/browse/rules/care-labeling-textile-wearing-apparel-certain-piece-goods-text), §§423.1–423.6 (lines 21–45), including the stated exclusion for footwear and head/hand coverings. Supports KE9C claim 08’s boundary only.

These sources were accessed during this task. The inventory and batch evidence rows preserve their exact titles, publishers, URLs and locators.

## Consumption and scenarios

The new fields are consumed by the existing D3 footwear and accessory evaluators only when the matching K11 record is explicitly supplied in isolated internal inspection, the record is draft and internal inspection is allowed, and every attached claim has resolved external evidence. Consumption appends the claim statement/evidence field references and a bounded clarification note to the applicable physical/practical dimension. It does not change a dimension status, candidate eligibility, score or ranking.

| Scenario | Actual consumed claims | Observed decision behavior |
|---|---|---|
| Office footwear and belt | KE9B `01`, `04`; KE9C `07` | Candidate-level footwear fit and item material remain unknown without measurements/specifications. No office comfort or accessory-comfort claim was added. This was a paired component evaluation, not a combined outfit compatibility verdict. |
| Walking/travel with footwear and bag | KE9B `01`, `04`; KE9C `05`, `06`, `07` | Fit and backpack sizing/load adjustments were surfaced as missing product/wearer evidence. No walking comfort or bag fit was asserted. Hiking-specific claim `02` was not consumed in this scenario. |
| Wet-trail constraint | KE9B `01`, `03`, `04`; KE9C `05`, `06`, `07` | Traction and material claims remain unverified for supplied candidates; conditions alone do not prove grip or water resistance. Bag measurements and construction remain unknown. |
| Missing product/user specifications | KE9B `01`, `04`; KE9C `05`, `06`, `07` | Evaluator preserves unknown physical fit and product-level properties and carries sourced clarification fields. It does not infer size, capacity, adjustability, material or comfort. |

The authoritative-only and pre-batch development evaluations did not contain the new claim fields. Post-batch evaluation consumed the listed fields. For all matched candidates, evaluator dimension statuses were identical before and after the batch; this is an evidence/clarification improvement, not a recommendation or ranking improvement. `draft-r9e2bc-02` (hiking selection factors) and `draft-r9e2bc-08` (care boundary) were ingested but not consumed in these four traces. The current candidate contract has no accessory care request input.

Full actual candidate and dimension traces are in [scenario_results.json](docs/validation/knowledge_expansion/ke9bc/r9e2bc/scenario_results.json).

## Counts and verification

- Before: 489 authoritative, 615 active development overlay, 1,011 merged documents, 32 verified archives.
- After: 489 authoritative, 617 active development overlay records, 1,011 merged documents, 33 archive-backed batches plus the authoritative archive (34 verified archives).
- Both new records are updates to existing rule IDs. The eight claims remain draft-only.
- `dev_knowledge verify`: passed; 33 batches, 16 active and 17 superseded; merged/indexed parity 1,011; customer boundary unchanged.
- `dev_knowledge archive-verify`: passed after both imports.
- Focused scenario test: 1 passed. Final focused suite (`test_r9e2bc_footwear_accessory_intelligence.py`, footwear, accessory, outfit/aesthetic and K11 outfit tests): 65 passed. A non-fatal pytest cache permission warning appeared.
- The previously known stale authoritative digest assertion was not run or changed.

## Remaining limits

- No D5 preference scoring or D6 recommendation ranking changed. Existing ranking paths do not consume the new category-level claims as rankable signals, and the draft records cannot become customer-facing evidence.
- This work does not establish fit, comfort, traction, waterproofing, safety, material composition, care or product availability for any specific item. Product specifications and measurements remain required.
- The four scenarios evaluate supplied footwear/accessory candidates. They do not demonstrate automatic candidate generation or a final outfit-composition ranking. Existing outfit relationship rules remain conditional and are not broadened here.
- Backpack findings are limited to pack sizing/adjustment; no general claims were added for jewelry, hats, eyewear, belts or all-purpose accessory comfort.
- Care claim `draft-r9e2bc-08` has no matching care-request input in the inspected candidate contract and was not consumed.

No production activation, commit or push was performed.
