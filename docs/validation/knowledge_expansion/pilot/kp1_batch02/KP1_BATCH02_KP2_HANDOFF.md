# KP1.2 Batch 02 → KP2.2 Handoff (validation and staging)

KP2.2 receives (nothing is staged yet):

- **Workbook**: `KP1_BATCH02_KNOWLEDGE_COLLECTION.xlsx` (8 update rows + 15 evidence rows).
- **Claims input**: `KP1_BATCH02_CLAIMS_INPUT.csv` (12 rows: 9 attach, 3 hold).
- **Dry-run evidence**: `_dry_run_report.json` (8 update / 15 noop; claims 9 attached / 3 held; exit 0) — structure check only, **not** knowledge-quality approval.
- **Binding**: `KP0_base_binding_manifest.json` (`e6319031…`) reused; no drift.

KP2.2 steps: (1) re-run dry-run with identical binding and confirm identical plan;
(2) inspect old→new diffs per staged proposal; (3) verify claims/evidence resolution;
(4) confirm no blocking outcomes before any `--stage`; (5) only then explicit isolated staging;
(6) isolated snapshot validation; (7) reviewer scheduling remains blocked until a register exists.

Open items for KP2.2: focused verification of accessory `construction` transform
before any silk-tie construction field is ingested (currently claims-only);
existing evaluator non-consumption of new payload fields is expected and not a staging blocker.
