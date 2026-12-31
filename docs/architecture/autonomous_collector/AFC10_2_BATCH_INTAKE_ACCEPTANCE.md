# AFC-10.2 — Synthetic 10-Item Batch Intake Acceptance

**Date:** 2026-12-31  
**Data Label:** Explicitly **synthetic** (`SYNTH-BATCH10`, `B0SYNTH001..009`, `B0WRONG999`).

- Submitted 10 items (1 duplicate `idempotency_key` skipped at enqueue → 9 unique jobs; 1 cancelled before run).
- Executed sequentially via `execute_next_job()` on disposable PG16 `fansivibe_afc10_2_test`:
  - `awaiting_founder_review`: **`5`**
  - `blocked`: **`2`** (`MISSING_EVIDENCE` + `ASIN_MISMATCH`)
  - `retry_scheduled`: **`1`** (`TRANSIENT_TIMEOUT`)
  - `cancelled`: **`1`**
- Zero Amazon `OfferPriceHistory` rows written (`[]`).
- **`AFC10_2_SYNTH_BATCH10_ISOLATION=PASS`**
