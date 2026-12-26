# R9C — Actual Decision Consumption

## Controlled connection

Added the guarded `fashion-consumption-pilot` command to `backend/scripts/dev_knowledge.py`. It loads the archive-backed authoritative and active development corpora once, then reuses `evaluate_fashion_candidates_internal` and `evaluate_grooming_intelligence_internal` with `isolated_inspection=True` and `usage_purpose="internal_inspection"`. No records are written. The existing R4B hairstyle pilot is preserved.

Two Module 2 contexts are exercised against authoritative-only and merged development knowledge:

- **Office/classic:** office occasion, prefer navy and classic, dislike red, exclude leather jackets, walking commute.
- **Weekend/minimal:** casual occasion, prefer burgundy and minimal, dislike beige, exclude leather jackets, walking commute.

Two grooming profiles are compared: a declared short, even beard with stated length/density/growth fields, and a missing beard profile. Face and skin remain unknown in the D3 scenarios.

## Consumption matrix

| Path | Retrieved / consumed records | Baseline versus development | Limits and verdict |
|---|---|---|---|
| Hair, existing R4B | `term-hair-classic-pompadour`, `term-hair-classic-side-part`, `term-hair-brushed-up-undercut`, `term-hair-textured-quiff`; `rule-hairstyle-natural-side-part-placement`. | Low-maintenance case scores changed from 0.94/0.87/0.82/0.78 to 0.94/0.90/0.89/0.85. Texture case changed from 0.94/0.85/0.78 to 0.96/0.87/0.82. Top and relative order stayed the same in these two cases; explicit pompadour exclusion remained respected. | Limited-support draft heuristic. No general improvement claim. Pilot preserved. |
| Beard and grooming | `term-grooming-anchor-beard` resolves; D2.4 consumes no FFO guidance fields. | Both profiles are unchanged between corpora. Candidate ordering is unchanged; score, ranking and explanation influence are false. The missing profile remains unknown. | D2.4 evidence gate rejects non-customer-eligible draft knowledge. Density, construction, maintenance and suitability remain blocked or unsupported. Exact blocker; no governance bypass. |
| Color coordination | `term-navy`, `term-burgundy`, `term-beige`, `rule-color-relationships-and-combinations`. The pair’s color relationship is `supported_compatible`; the office pair does not satisfy its explicit navy preference and preference alignment is `supported_incompatible`. | Same dimensions with authoritative-only and merged corpora; D3 is non-scored. | No complexion input or suitability score. Overlay record `rel-color-burgundy-pairs-with-beige` was not identified as a consumed field. Existing relationship path works; that added relation is not proven to affect decisions. |
| Garment | `term-shirt`, `term-shirt.category`, `.subcategory`; `term-trousers`. | Shirt practical and office-occasion dimensions are `supported_feasible` in both evaluations. The excluded leather-jacket candidate becomes `supported_incompatible` from the explicit user exclusion. | Measurements and individual garment fit remain unknown. Candidate-level category exclusion is respected. |
| Footwear | `term-chelsea-boots.canonical_id`, `.formality`, `.material`, `.upper_material`. | Office/casual occasion dimension is `supported_feasible` in both. No rank is produced. | `footwear_physical_fit_and_comfort` stays `unknown`; no comfort or size was invented. Evaluator reports the FFO footwear payload is unused by K11 subtypes. |
| Accessory | `term-leather-belt.canonical_id`, `.use_case`, and `term-trousers`. | Identity and use-case are available in both; no ranked outcome. | Accessory physical feasibility is `unsupported_knowledge`; construction is not representable in the current evaluator schema. |
| Outfit composition | `rule-k11-outfit-templates.formulas.everyday-separates` / `.relaxed-casual`, `rule-k11-occasion-lifestyle-practical`, component terms, and color relationship rule. Weekend development evaluation also consumed `rule-ke10-u1-layering-order`, `rule-ke11-u1-aesthetic-coherence`, and `rule-ke12-u1-dress-code-hierarchy`. | Required top/bottom composition and formula are compatible in the office case. The evaluator returns dimensions, not recommendation rankings. | Formula payloads include optional roles, conditions and substitution text. The evaluator checks required roles and simple alternatives; it does not validate free-text substitutions or optional-role conditions. Some component compatibility and practical outcomes remain unknown. |
| Aesthetic and occasion | `term-classic`; `rule-ke11-u1-aesthetic-coherence`; `rule-k11-occasion-lifestyle-practical`; candidate `term-chelsea-boots.formality`. | Explicit aesthetic alignment and office occasion are evaluated from user context and item formality; no numeric ranking is produced. | Aesthetic characteristic coverage can remain `unknown`. KE12 records can resolve, but the observed D3 occasion result uses candidate formality/K11 context; no independent KE12 conclusion was established. |

All D3 pilot results are customer-ineligible. Consumed field paths and baseline/development dimension deltas are emitted by the pilot; no candidate score or rank is fabricated.

## Negative controls and readiness

- Active set: 489 base, 586 overlay, 1,002 merged. Customer-boundary verification ran before scenarios.
- Held backpack/messenger and Indian-versus-Western tailoring IDs are absent from the active index.
- No face, skin, or trend query is issued. The pilot supplies no footwear comfort value. Beard suitability remains gated; complexion suitability is not evaluated.
- Explicit garment exclusion is honored; missing appearance values remain unknown.
- Production and staging are rejected by the existing `dev_environment()` guard before corpus loading.
- Controlled internal dimension testing is suitable for explicit color preferences/relationships, canonical garment and footwear descriptors, basic required-role formulas, and bounded aesthetic/occasion fields. Draft evidence remains ineligible to customers.
- Not ready for ranking: beard suitability or maintenance, personal-color suitability, footwear fit/comfort, accessory physical feasibility, optional formula roles/substitution validation, full KE12 reasoning, or live trends. Customer-facing production consumers remain unwired to this harness.

## Verification

- Final affected tests: **4 passed**: the two new pilot tests plus the R4 authoritative/development count and R4B pilot assertions. A transient setup error from a missing local `KnowledgeQuery` import was fixed and the R4 count test then passed.
- Pytest emitted non-fatal Windows cache permission warnings. No customer evaluation, record change, archive change, commit, or push.
