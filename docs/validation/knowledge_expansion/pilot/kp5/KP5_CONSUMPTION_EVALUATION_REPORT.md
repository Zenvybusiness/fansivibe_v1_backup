# KP5 Consumption Evaluation Report (focused, lifecycle-safe)

Method: KP3.1R views. View A = authoritative corpus (489 docs, **66 published**,
digest `6836d8e7…`). View B = in-memory merge of the 6 newly staged drafts.
View C = eligibility. No evaluator modified.

## Results (`KP5_BASELINE_CANDIDATE_RESULTS.json`, `KP5_DECISION_IMPACT_MATRIX.csv`)

| Scenario | Target | Evaluator | Changed | R-class |
|---|---|---|---|---|
| S1 | leather-belt | concept identity | lifecycle only (published→draft in B) | R4 |
| S2 | canvas-tote | concept identity | lifecycle only | R4 |
| S3 | classic | concept identity | lifecycle only | R4 |
| S4 | grunge | concept identity | none (draft already) | R4 |
| S5 | hair-caesar | concept identity | payload (construction_notes) | R4 |
| S6 | balbo-beard | concept identity | payload (construction_notes) | R4 |
| S7 | complete outfit incl. tie/tote/jeans | `evaluate_complete_outfit` | none | R4 |

## Honest conclusions

- No R1/R2/R3: no field was demonstrably consumed by any evaluator; claims are retrievable only internally via `claim_reference`; accessory/tote/belt payloads are read by K11 subtype resolution rules, not by the changed term fields.
- View C: staged docs are draft and non-customer-eligible; the published-only subset is 66 in View A and drops only in View B due to replacement mechanics (inspection artifact, not production state).
- Cumulative: **zero demonstrated finding improvements across all 33+7 scenarios**; this is expected until Module 4 D2/D3/D7 consumes these fields and must not be reported as a knowledge failure.
