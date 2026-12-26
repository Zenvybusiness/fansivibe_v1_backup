# R9E-1B-C — Practical Beard and Grooming Knowledge Intelligence

## Result

One bounded development batch updated **two existing KE7 rules** with four source-scoped practical claims. No new canonical identities or schema fields were added. The original records, claims and archive history were preserved. The claims remain draft-only, isolated-inspection-only, non-rankable and non-customer-eligible.

| Measure | Before | After |
|---|---:|---:|
| Authoritative base | 489 | 489 |
| Active development overlay | 605 | 607 |
| Merged active documents / index | 1,011 | 1,011 |
| Verified archives | 29 | 30 |

Batch: `85b3da8fd0cb1208f3818aa5d04c1543fc8d3a57e0eb4e69964448ceb9f52a18`.

## Updated records and evidence

| Existing record | Actual new claim ID | Added guidance and limits |
|---|---|---|
| `rule-grooming-beard-construction` | `draft-draft-r9e1bc-01` | For customer-reported sparse regions, discuss an outline that leaves or clears those areas, or arranging nearby longer hairs. This is not proof a named style is feasible or that growth will fill in. |
| `rule-grooming-beard-construction` | `draft-draft-r9e1bc-02` | Confirm the requested cheek and neckline edge before cutting; professional landmark methods are examples, not universal lines or face-shape rules. |
| `rule-grooming-maintenance-routine` | `draft-draft-r9e1bc-03` | AAD dermatologist guidance: daily face/beard washing with a gentle cleanser for the skin type, rinsing, moisturizing, and using conditioner/oil sparingly according to reported needs. No routine duration or required product is claimed. |
| `rule-grooming-maintenance-routine` | `draft-draft-r9e1bc-04` | For close shaving/edge cleanup, AAD advises shaving with growth direction, avoiding tension/pressure, rinsing residue and moisturizing. This does not imply the customer has ingrown hairs or a skin condition. |

Sources were accessed directly:

- [DIY treatment for 5 common beard problems](https://www.aad.org/public/everyday-care/skin-care-secrets/face/diy-treatment-common-beard-problems), American Academy of Dermatology — “Sparse or patchy hair growth” and “Ingrown hairs” sections. The AAD supports styling options for sparse areas and conditional shaving precautions; it does not establish that a specific requested beard will work.
- [A dermatologist's top tips for a healthy beard](https://www.aad.org/public/everyday-care/skin-care-secrets/face/healthy-beard), American Academy of Dermatology — “three-step skin care plan” and “top tips for trimming your beard” sections. Supports gentle cleansing, moisturizing and careful trimming guidance.
- [How to Trim a Beard Neckline](https://www.menshealth.com/grooming/a35367652/beard-neckline-tutorial/), Men's Health — barber and stylist interviews on outline choices and differing approaches. Its landmark suggestion is recorded as an example, not a standard.

Wahl's [Beard guide](https://wahlusa.com/amfile/file/download/file/474/product/468/) was also opened. Its comb-with-growth and start-longer/step-down advice is already represented by existing KE7 claims, so it was not duplicated. Cleveland Clinic's [beard growth overview](https://health.clevelandclinic.org/cant-grow-a-full-beard-theres-an-explanation-for-that) was reviewed but not used to assert biological causes or diagnose uneven growth.

## D2.4 consumption

The internal application path queries the two updated rules only for `isolated_inspection=True` with `usage_purpose="internal_inspection"`. D2.4 checks draft lifecycle, internal eligibility, non-customer eligibility, supported/limited claim support and resolved external evidence before consuming a claim. It attaches the claim statement/evidence, relevant customer input or missing field, and conditional rationale to the existing D2.4 dimension and trace. Returned dimension objects now carry the same rationale as the trace.

This is internal diagnostic consumption. It does not change D2.4 outcome status, legacy candidate order, scoring, customer explanation, or customer eligibility. Construction and maintenance remain blocked by the existing APP-06/07 and POL-18 boundaries.

## Four matched scenarios

Each case was evaluated with identical input against authoritative records, the development corpus before this batch, and the development corpus after it. Full dimension fields and traces are in [scenario_results.json](docs/validation/knowledge_expansion/ke7/r9e1bc/scenario_results.json).

| Scenario | New claims consumed after batch | Actual input applied / clarification | Outcome and ranking |
|---|---|---|---|
| Uneven cheek coverage; requests full beard | `...-01`, `...-03` | Consumed `appearance.beard.beard_coverage_pattern=cheeks_less_dense`; daily minutes remain missing. Added sparse-region styling options without a feasibility or growth prediction. | `policy_blocked` remains. Legacy candidate order unchanged: structured goatee, classic stubble, full beard, goatee with moustache. |
| Short beard; requests classic stubble | `...-02`, `...-03`, `...-04` | Consumed requested style; daily minutes missing. Added a request to confirm the edge and conditional close-shave care. | `policy_blocked` remains. Same legacy order. Existing numeric length evidence does not establish a universal minimum for the requested variant. |
| Low-maintenance request, 3 daily minutes | `...-02`, `...-03`, `...-04` | Consumed `maintenance.available_daily_minutes=3` and requested style. AAD's daily routine is surfaced, but no sourced time demand exists to compare with 3 minutes. | `policy_blocked` remains because candidate-specific maintenance demand is not structured. Same legacy order; no forced ranking change. |
| Coverage and length unknown; requests full beard | `...-01`, `...-03` | The personal boundary preserves coverage and length as missing; the sparse-region claim does not fill either field. Daily minutes are also missing. | `policy_blocked` remains; no attribute inferred. Same legacy order. |

All four new-development evaluations remain `customer_eligible=false`, with score, ranking and customer-explanation influence false. The new claims are absent from the authoritative and pre-batch development results. This is evidence of internal D2.4 consumption, not proof of customer-facing recommendation readiness.

## Verification and remaining limits

- Targeted matched-scenario test after the D2.4 fix: **1 passed**. Final post-fix focused suite (`test_r9e1bc_beard_grooming_intelligence.py`, `test_grooming_evaluation.py`, `test_grooming_combined_quality.py`): **62 passed** in 141.98s; one non-fatal pytest cache warning.
- A four-file focused run also reported **77 passed, 1 failed**. The lone failure was `test_grooming_consumer.py::test_authorization_fail_closed_and_dormant_gates`, where an authoritative content digest assertion expected `69c81623…` and observed `f36119c1…`. This task changed no authoritative corpus files; the test was left unchanged.
- The batch updated two existing rules, produced four attached claims and no governance or record errors. Exact source passages/locators are in [evidence_inventory.json](docs/validation/knowledge_expansion/ke7/r9e1bc/evidence_inventory.json).
- Final `archive-verify`: **30/30**. `verify`: **29 batches**, 12 active and 17 superseded; 489 base, 607 draft overlay (522 creates, 85 updates), 1,011 merged/indexed. Customer boundary unchanged.
- D2.4 still lacks non-synthetic, candidate-specific regional coverage, construction and maintenance requirements. It therefore returns existing blocked outcomes instead of personalized suitability ranks. The user model does not record ingrown-hair history; guidance remains conditional and does not invent that history.
- No production activation, commit or push.

