# KE4.2 — Pilot Execution Handoff

Pilot collection itself is **not** started by KE4.2. This handoff defines the
exact authorized next step when founders approve.

## Authorized-on-approval scope

32 supported entries' domains, in two waves:
- **Wave 1 (test-executed paths)**: KE6 hairstyles (5), KE8 colors/palettes (5),
  KE9A garments (5), KE9B footwear (3), KE10 formulas (5), KE12 occasions (3).
- **Wave 2 (after first synthetic dry-run batch each)**: KE7 beard (3),
  KE9C accessories (3), KE11 aesthetics (2).
- **Blocked**: KE5 face ×3 (RG-01 — collect as linked completions only if AD-1
  approved; otherwise defer), TO-CREATE ×2 (identity decisions first).

## Founder workflow (verified in KE4.2 demo)

```powershell
# 1. Prepare base binding against the snapshot batches will be authored against
python backend/scripts/knowledge_ingest.py <any.xlsx> --emit-base-manifest base-manifest.json
# 2. Fill workbook copy (never the blank master), unique KE2-COLL ids per row
# 3. Dry run (default; writes nothing):
python backend/scripts/knowledge_ingest.py filled-workbook.xlsx --base-manifest base-manifest.json --report report.json
# 4. Fix holds/conflicts; re-run until summary shows only update/create/noop
# 5. Stage explicitly:
python backend/scripts/knowledge_ingest.py filled-workbook.xlsx --base-manifest base-manifest.json --stage staging-dir
```

Linux: same commands with `python3`. Binding rule: if the corpus changes after
manifest emission, affected update rows hold with `base-digest-mismatch` —
re-emit the manifest only when the batch is re-prepared against the new snapshot.

## Batch discipline (from KE3)

5–10 records per batch; evidence registry rows before claim refs rely on them;
explicit `doc_id#claim_id` in related_records for evidence attachment;
reviewer pass (R3) before any ingestion consideration; acceptance checklist
(`KE3_BATCH_ACCEPTANCE_CHECKLIST.md`) per batch. Staged proposals ≠ published
knowledge — governance (K15.3 receipts + lifecycle) remains the only path corpus-ward.

## Acceptance register

T1–T22 all pass (see `KE4_2_acceptance_test_register.csv`); T20 note: isolated
load executed via staging records dir; full evaluator-consumption pass over a
staged candidate snapshot remains a pilot-batch-1 dry-run verification item.
