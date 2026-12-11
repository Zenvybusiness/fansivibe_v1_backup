# KE6 R02 ingestion handoff

Use `KE6_R02_KNOWLEDGE_COLLECTION.xlsx` + `KE6_R02_CLAIMS_INPUT.csv` together. Targets are existing draft v1 terms (KE6-008..015) with base digests recorded in `KE6_R02_IDENTITY_AND_VARIANT_OUTCOMES.csv`.

No-write diagnostic (system temp workdir outside Git):
```powershell
python backend/scripts/knowledge_ingest.py --emit-base-manifest <workdir>/base.json docs/validation/knowledge_expansion/ke6/KE6_R02_KNOWLEDGE_COLLECTION.xlsx
python backend/scripts/knowledge_ingest.py docs/validation/knowledge_expansion/ke6/KE6_R02_KNOWLEDGE_COLLECTION.xlsx --base-manifest <workdir>/base.json --claims-csv docs/validation/knowledge_expansion/ke6/KE6_R02_CLAIMS_INPUT.csv --report <workdir>/r02-dry-run.json
```

Diagnostic result: update 8, noop 9, 0 errors (`KE6_R02_IMPORTER_DRY_RUN.json`). Evidence rows are no-op on re-run because evidence refs are collection-sidecar; hairstyle rows produce draft update proposals.

Constraints:
- Caesar: preserve existing KE5 staged proposal/reconciliation; no additive/competing R02 claim attached.
- No real staging/commit was performed. Real governed staging remains blocked on protected launcher + verified operator/bootstrap + applicable grant (GG3/O3 not activated).
- R01 preserved; R03 not started.
