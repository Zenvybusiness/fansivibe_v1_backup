# R9E-1B-D — Practical Color and Personal-Color Intelligence

## Result

One development-only batch added five limited claims to four existing KE8 rules. No color identities or schemas were added. The claims remain draft-only. The batch preserves the separation between color coordination, explicit customer preference, and individual complexion suitability.

### Changed canonical records

| Canonical record | Added claim IDs | Scope |
|---|---|---|
| `rule-color-relationships-and-combinations` | `draft-r9e1bd-01`, `draft-r9e1bd-02` | Hue-wheel relations are palette-generation aids, not universal outfit or personal-suitability verdicts; neutral/lower-chroma base plus accent is one optional composition strategy with no fixed ratio. |
| `rule-color-material-finish-lighting` | `draft-r9e1bd-03` | Appearance varies with stimulus, surroundings and observer adaptation; physical samples may differ under different illuminants. |
| `rule-color-identity-and-fundamentals` | `draft-r9e1bd-04` | Hue, lightness/value and saturation/chroma are separate descriptors; named colors and ordinary photographs are not calibrated measurements. |
| `rule-color-personal-harmony` | `draft-r9e1bd-05` | Limited simulated-face research does not establish universal seasonal or individual suitability rules; incomplete observation means suitability remains unknown. |

All support levels are `limited`; their conditions and limitations are stored with the claim records. The records retain their existing canonical IDs and rule effect boundaries.

## External evidence accessed

| Source | Locator used | Applied scope and limitation |
|---|---|---|
| [CIE e-ILV 17-22-040: perceived colour](https://www.cie.co.at/eilvterm/17-22-040) | Definition and Notes 1–2 | Supports hue/lightness/colourfulness descriptors and notes that perceived color depends on stimulus spectrum, area, surround, adaptation and experience. It does not provide clothing advice. |
| [ACT Color Measurement & Communication](https://www.contracttextiles.org/wp-content/uploads/2022/08/act_wp_color_white_paper.pdf) | Glossary, page 8: metamerism, primary light source, value, visual evaluation | Supports lighting-dependent comparison and light/dark value terminology. It is an industry textile reference, not a personal styling rule. |
| [Adobe Colour Wheel Combinations](https://www.adobe.com/uk/creativecloud/design/discover/color-wheel.html) | Complementary colors and palette workflow, lines 149–159 and 407–420 | Supports color-wheel relationship descriptions as design vocabulary. Graphic-design guidance does not establish a universal clothing compatibility score or fixed wardrobe ratio. |
| [Perrett & Sprengelmeyer (2021), *Clothing Aesthetics*](https://journals.sagepub.com/doi/10.1177/20416695211053361) | “Tests of Stylists’ Colour Recommendations” and “Colour Spaces,” lines 69–81 | The paper describes bounded experiments using simulated faces and notes gaps in testing agreement on seasonal recommendations. It does not justify a universal individual rule. |

## Controlled decision checks

The new test loads one verified corpus snapshot and compares authoritative-only inputs with the active development corpus. Results are bounded to these examples; no corpus-level accuracy or suitability rate is inferred.

| Scenario | Authoritative result | Development result | Actual consumed knowledge and remaining limit |
|---|---|---|---|
| Neutral outfit with an accent (`navy`, `beige`) | D3 color compatibility is the same neutral-anchored compatible result. | Same status; D3 records the applicable `rule-color-relationships-and-combinations` claim references, including `draft-r9e1bd-01` and `-02`, in its evidence trace. | Explanatory evidence trace changes; compatibility status and ranking do not. Hue-wheel pairing is not operationally scored. |
| Explicit navy preference; navy and white candidates | D5 preference alignment recognizes the explicit navy match; white has no matching preference. | Same D5 result. The D6 color preference tie-break is unchanged. | The candidate preference field is customer input, not complexion evidence. No new D6 rank effect is claimed for this batch. Existing navy/white/no-preference D6 behavior remains covered by `test_explicit_color_preference_reaches_outfit_evaluation_and_explanation`. |
| Personal-color request with no usable complexion observations | D2/D3 keep individual suitability policy-blocked/unknown. | Same withheld outcome. D2/D3 records the references from `rule-color-personal-harmony`, including `draft-r9e1bd-05`, alongside the abstention boundary. | New evidence supports the explanation boundary; it does not authorize a personal-suitability score. |
| Uncertain lighting or observation | No lighting condition is available on the D3 candidate input, so the evaluator cannot compare conditions. | Same blocker; no color or complexion attribute is inferred from the label. | Lighting claim `draft-r9e1bd-03` is stored and retrievable, but not applied to a decision because the current evaluator contract has no lighting/observation input. This is an explicit partial path. |

The evaluator changes are limited to evidence lineage: D3 traces the rule claim references relevant to its conditional compatibility finding, and D2/D3 traces the personal-harmony claims with its existing abstention. The batch does not change D6 weights or manufacture ranking movement. The new claims do not provide direct hue/lightness/saturation values for the actual garments.

## Ingestion and boundaries

- Batch: `a93299d238490bdb864575e4e864f228187dc1ae013e9442116724eade273c1a`.
- Stage result: four rule updates, no governance or record errors; import preserved the four canonical records and added five claims.
- Before: 489 authoritative, 607 active overlay, 1,011 merged active documents, 30 archives.
- After: 489 authoritative, 611 active overlay, 1,011 merged active documents, 31 verified archives.
- All overlay records remain draft-only. Customer eligibility is unchanged. No face, hairstyle or grooming work was reopened.
- `archive-verify` returned `ok: true` for all 31 archives; `verify` returned `ok: true`, 489 base documents, 611 overlay documents, and 1,011 merged/indexed documents.

## Verification

- Focused color evaluator and new scenario suite: 10 passed.
- Direct affected test after the final trace adjustment: 1 passed.
- Final focused color, skin, recommendation and explanation suite (`test_r9e1bd_color_intelligence.py`, `test_color_evaluation.py`, `test_skin_evaluation.py`, `test_recommendation_intelligence.py`, `test_explanation_intelligence.py`): **31 passed** in 325.49s.
- The previously noted stale authoritative-digest assertion was not part of this color-focused verification and was not changed.

## Readiness

General palette coordination is suitable for controlled development evaluation when expressed as conditional guidance with explicit preferences handled separately. Individual complexion-based suitability remains blocked. Lighting-aware evaluation remains partial until the existing candidate/context contract can represent observation conditions. Draft knowledge remains ineligible for customer activation.
