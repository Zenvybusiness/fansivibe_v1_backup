# KE6 R01 ingestion handoff

Use the R01 working workbook and matching claims CSV together. The exact existing targets, current revisions and base digests are listed in the identity outcomes CSV. Regenerate the full base binding and compare the target versions, digests, selected staging and parent pins before any future authorized attempt. Review the four explicit holds separately and omit them from draft attachment. Evidence remains professionally unreviewed.

The executed diagnostic used the current full base binding and the legacy importer in its no-write mode. A future dry-run comparison can use the supported commands below. Use protected temporary or approved working paths for the base and report.

```powershell
python backend/scripts/knowledge_ingest.py --emit-base-manifest <workdir>/base.json
python backend/scripts/knowledge_ingest.py docs/validation/knowledge_expansion/ke6/KE6_R01_KNOWLEDGE_COLLECTION.xlsx --base-manifest <workdir>/base.json --claims-csv docs/validation/knowledge_expansion/ke6/KE6_R01_CLAIMS_INPUT.csv --report <workdir>/r01-dry-run.json
```

The diagnostic result is technically ready for authorized update review. Operational ingestion remains unavailable until the protected live launcher and trust installation are approved and verified, and the applicable KE6 update grant is active. The batch needs no new allocations. Any proposed burr/induction merge, Princeton alias or parent change requires separate evidence and authority.

After authorization, use the installed protected entry point for an authority-checked dry run, governed draft commit and verified retry. Compare Views A/B/C and give Module 4 the exact candidate identities, claims, sources and held items. Professional approval, publication and customer use follow their separate controls. R02, R03 and R04 remain outside this batch.

## GG3-O2 protected launcher

DEC-042 authorizes the implementation and isolated tests. The operational launcher and its R01 invocation are documented in ../../global_governance/gg3/GG3_O2_OPERATIONAL_LAUNCHER_HANDOFF.md. The launcher's live bootstrap, approved principals, live update grant and actual staging remain separately gated. The earlier legacy diagnostic instructions remain valid for no-write checks.
