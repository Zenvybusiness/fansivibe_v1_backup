# KP3.1 Batch 01 Consumption and Decision Impact Evaluation

Status: **Evaluation complete (offline, source-traced). No evaluator changed, no
corpus modified, no Module 4 work started.** Companions: 9 register files in this
directory (+ results JSON). Customer eligibility stayed disabled throughout.

## 1. Staged batch and snapshot integrity

Batch `932a938a4d95f755` verified: workbook digest `932a938a4d95f755…`,
mapping digest `aad8aec5471b3d53…`, base binding manifest
`e631903138b436e212c247b65843456b868de11a849ad082dfe34dcc72ad1e30`
against corpus full digest `6836d8e7…9b98` (matches current corpus; no drift).
Snapshot A (authoritative) = **489 docs**, digest `6836d8e7…`; Snapshot B
(baseline + 6 staged replacements, no duplicates) = **489 docs**, digest
`47530063a8bf7eb0…`. All six remain draft; canonical resolution is exact in
both snapshots for all six labels.

**Lifecycle finding (important):** 3 staged targets were published in A
(`term-dark-denim-jeans`, `term-beige`, `term-chelsea-boots`) and are draft in
B → the published-only customer subset drops 66 → 63. For customer-facing
retrieval this is a **regression caused by the proposal mechanics**, not an
improvement; it must be handled by additive staging or lifecycle-aware
proposals in future batches.

## 2. Exact knowledge changes

`KP3_BATCH01_KNOWLEDGE_CHANGE_REGISTER.csv`: 26 rows = **8 substantive payload
fields** (B1 construction_notes; B2 construction_notes/sleeve/neckline/length;
B3 volume; B8 sole_type/comfort) + **12 added claims** + 6 lifecycle rows.
B4 and B7 have **zero payload changes** (claim-only), reconfirming KP2.1. No
version/lifecycle row is counted as fashion intelligence.

## 3. Retrieval and access

All six resolve exactly; payload is exposed through `garment_access.concept_identity`.
Customer-eligible flag: A true → B false for the 3 demoted published records;
unchanged true/false otherwise (B2/B3 draft both). Staged drafts never became
customer-eligible.

## 4. Field-level consumption (source trace)

`KP3_BATCH01_FIELD_CONSUMPTION_MATRIX.csv`:

- Garment `construction_notes`, `sleeve`, `neckline`, `length` → exposed by
  access layer, **no evaluator reads them** → R4.
- Hair `volume` → not consulted by K7 pilot (interpretations are code
  constants in `hairstyle_pilot.py`) → R5.
- Footwear `sole_type`, `comfort` → `outfit_access.resolve_footwear_concept`
  uses K11 subtype rules, not term payload → R5.
- Beige undertone (sidecar/claim) → retrievable via `claim_reference` only → R3/R2-limited.

## 5. Evaluator scenarios (identical inputs, only snapshot differs)

`KP3_BATCH01_EVALUATION_SCENARIOS.csv` + `KP3_BATCH01_BASELINE_CANDIDATE_RESULTS.json`:

- S7 `evaluate_complete_outfit` (same 3-item outfit, occasion daily-work,
  synthetic_internal): **identical** `supported_with_conditions`.
- S8 `evaluate_occasion_practical` (daily-work): **identical** `needs_information`.
- S9/S10 resolutions: same canonical IDs (identity dict differs only by embedded payload).
- S1–S6, S11: retrieval-level differences as above.

## 6. Decision impact classifications

`KP3_BATCH01_DECISION_IMPACT_MATRIX.csv`: **R3 ×6** (consumed/retrieved but no
finding change: S4, S5, S7, S8, S9, S10), **R4 ×3** (S1, S2, S6), **R5 ×2**
(S3, S11). **No R1 (meaningful finding change) exists in this batch.** No
numerical improvement score is assigned; a changed output would not automatically
be a better output.

## 7. Claim and evidence consumption

`KP3_BATCH01_CLAIM_CONSUMPTION_MATRIX.csv`: 12 attached claims are structurally
valid and internally retrievable via `claim_reference`; none is consumed by an
evaluator or explanation path traced in source; all require professional review
and none is customer-eligible. 3 held claims (B3-C1 source quality, B3-C3
unsupported, B8-C3 member-gated) preserve their status. No trusted receipts.

## 8. Negative and regression verification

- UNKNOWN hair length/texture: not written into payload (validated earlier;
  no fabricated value in staged doc).
- Held claims absent from staged docs; qualified statements retain qualifiers
  ("variants exist", shade-dependent beige, context-scoped workplace lists).
- Existing unrelated knowledge preserved (deepcopy diffs show only listed paths).
- Importer suite re-ran green (48 passed) in KP2.1; no new ingestion defect found
  in KP3.1 evaluation runs.

## 9. Maturity (per record)

`KP3_BATCH01_MATURITY_REGISTER.csv`: all six are researched→staged (yes),
internally retrievable (yes/partial), **actually consumed: no**, finding change
demonstrated: no, professionally reviewed: no, authorized for release: no.
No percentage score is computed or implied.
