# KP1.3 Batch 03 → KP2.3 Handoff (validation and controlled staging)

KP2.3 receives (nothing staged):

- **Workbook**: `KP1_BATCH03_KNOWLEDGE_COLLECTION.xlsx` (8 update rows + 17 evidence rows) and `KP1_BATCH03_CLAIMS_INPUT.csv` (14: 8 attach, 6 hold).
- **Dry-run evidence**: `_dry_run_report.json` — 8 update / 17 noop; claims 8 attached / 6 held; no non-simple outcomes; exit 0 (structure only, not quality approval).
- **Binding**: `KP0_base_binding_manifest.json` (`e6319031…`) reused; no drift.
- **Known holds**: hair/butch exact lengths, chevron growth period, anchor face-shape claim, loafer universal formality, sneaker universal comfort.
- **Representation limits**: hair zones/fringe/growth RG-06; footwear construction claim-only; face-shape suitability unstructured.

KP2.3 steps: re-dry-run with identical binding → inspect per-record diffs → verify supported mappings & claim resolution → only then explicit isolated staging → snapshot validation → reviewer scheduling (blocked until register exists). Expect fresh-published demotion pattern in View B for loafers/white-sneakers (published targets) — handle via View A/B separation per KP3.1R.
