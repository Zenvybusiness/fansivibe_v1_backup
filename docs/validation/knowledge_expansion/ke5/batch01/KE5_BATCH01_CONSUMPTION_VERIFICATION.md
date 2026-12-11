# KE5.2 Batch 01 Retrieval and Consumption Verification

Status: **isolated draft proposals; no evaluator consumption or decision improvement demonstrated.**

Method: loaded authoritative corpus (View A), replaced the 11 target rules with staged drafts in memory (View B), and checked customer-canonical eligibility (View C). Retrieval was exercised through `corpus.evidence_content` and direct index lookup. No files outside the staging directory were written.

## Lifecycle views

| View | Documents | Published | Reviewed | Draft | Claims | Result |
|---|---:|---:|---:|---:|---:|---|
| A - authoritative | 489 | 66 | 9 | 414 | 431 | digest `6836d8e7...9b98` unchanged |
| B - isolated replacement | 489 | 66 | 9 | 414 | 442 | no duplicates, validation errors `[]`, full content digest `b5c8b445...73c1` |
| C - eligibility | 11 staged rules | - | - | 11 | 11 | all non-customer-eligible; customer-canonical projection equal to A |

All 11 targets were already `draft` version 1, so View B causes no published-to-draft demotion. The staging is an isolated proposal set, not a lifecycle change.

## Scenarios

| Scenario | Knowledge exercised | Retrieved | Consumed by evaluator | Classification |
|---|---|---|---|---|
| S1 Hair/fringe construction | part placement, crown/side volume, face-framing endpoint, fringe/brow coverage | 4/4 rules | No direct reference; production reasoning is published-only | R4 |
| S2 Grooming construction | brow visibility, beard edge boundaries, beard volume placement | 3/3 rules | No direct reference; anchor remains deferred | R4 |
| S3 Eyewear geometry | rim geometry, rim prominence, visible bridge lines, dispensing fit | 4/4 rules | No direct reference; no prescription or fit measurement consumed | R4 |
| S4 Claims/evidence | 11 new claims, 22 external evidence references | 11/11 claims | No explanation or evaluator path consumes them | R4 |
| S5 Lifecycle | A/B/C views | 11/11 staged records | No customer-eligible or rankable record | isolation artifact only |
| S6 Anchor | `term-grooming-anchor-beard` | not staged | Old batch only; K5-D3 absent | deferred |
| S7 Decision outputs | rule IDs in `backend/app` | none | 0 evaluator references; no output change | R4 |

**Counts: R1 = 0, R2 = 0, R3 = 0, R4 = 11, R5 = 0.**

## Retrieval evidence

- `corpus.evidence_content` returns each staged rule's `payload` and claims; all 11 are retrievable for internal inspection.
- `corpus.is_rankable` returns `False` for all 11; no qualitative approval exists and the records are draft.
- `corpus.is_customer_evidence` returns `False` for all 11.
- Production `reasoning.py` uses published-only retrieval; staged drafts are excluded from reasoning evidence.
- `backend/app/**` contains no direct reference to these rule IDs; the only references are corpus documents, tests, and validation artifacts.
- Claim/evidence references are traceable (22/22 have locators), but this is retrieval of provenance, not field consumption.

## Qualitative review gap

`corpus.qualitative_rule_reviewed` requires at least one claim whose `statement` equals `payload.effect` and whose applicability `conditions` equal `payload.when`. The staged records currently satisfy **0/11** of that pairing. The new claims are provisional condensation, not review-ready claim mirrors. Any future professional review must reconcile claim text and conditions before rankability can be considered.

## Evidence limitation

The two limited new claims (`brow visibility`, `dispensing fit`) retain the existing evidence register. Temporary source PDFs were cleaned and were not re-fetched in this pass. They remain limited; no promotion or stronger support is claimed.

## Handoff conclusion

Hair/fringe, grooming, eyewear, and claim knowledge is retrievable for internal inspection in the isolated view. It is not consumed by any evaluator and must not be described as improving recommendations. No production, schema, evaluator, importer, review, publication, or eligibility change was made.
