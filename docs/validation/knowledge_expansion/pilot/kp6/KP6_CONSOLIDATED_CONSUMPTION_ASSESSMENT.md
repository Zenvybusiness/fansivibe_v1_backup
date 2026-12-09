# KP6 Consolidated Consumption Assessment (40 scenarios)

Strict R1–R8 retained. Historical registers are not rewritten; clarification
notes are recorded here.

## Verified findings (against existing reports)

1. **Garment construction fields** (`construction_notes`, sleeve, neckline,
   length) are exposed by `garment_access.concept_identity` but read by no
   evaluator → R4. (Batches 01–03, KP5.)
2. **Hairstyle logic** uses code-defined constants in `hairstyle_pilot.py`;
   corpus hair payload is not consumed → R5 for the payload. K7 remains
   internal-only.
3. **Grooming construction** is access-read (`grooming_access` reads
   `construction_notes`) but no customer-facing finding demonstrates influence → R4.
4. **Footwear** resolution uses K11 subtype rules, not term payload → R4/R5.
5. **Term claim evidence** is retrievable internally (`claim_reference`) but
   unconsumed by explanation paths → R4.
6. **Occasion evidence enrichment** does not change contextual findings
   (payloads already rich; claims internal-only) → R4.
7. **Draft proposals require isolated access**; published-only retrieval in
   View A is unchanged (66), demotions occur only in View B → lifecycle
   artifact, not improvement (KP3.1R mechanism).
8. **Formula vs decision principle semantics** must remain separate (M4-7).
9. **Accessory construction** has no structured representation (M4-8).

## R3 clarification (no silent rewrite)

Earlier batches classified some unchanged-finding scenarios as R3 ("consumed
but finding unchanged"). Under the strict rule used from KP3.2 onward, R3
requires demonstrated field consumption; none of those cases demonstrated it.
They are therefore **effectively R4** for auditing purposes. Original registers
(`KP3_BATCH01_DECISION_IMPACT_MATRIX.csv` etc.) are preserved unchanged; this
clarification is the authoritative reading for handoff purposes.

## Level separation

Identity retrieval (works) · field availability in access payloads (works) ·
actual field consumption (none demonstrated) · explanation consumption (none) ·
finding change (none) · customer eligibility (disabled). No scenario reached
level 3+.

Conclusion: decision quality has not been demonstrated to improve from collected
knowledge; that is a Module 4 consumption gap, not evidence against the knowledge.
