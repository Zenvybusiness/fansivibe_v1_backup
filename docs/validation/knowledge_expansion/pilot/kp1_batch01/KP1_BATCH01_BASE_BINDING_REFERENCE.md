# KP1 Batch 01 — Base Binding Reference

- **Manifest**: `../KP0_base_binding_manifest.json` (prepared in KP0 against the
  489-document snapshot; manifest digest `e631903138b436e2…`).
- **Corpus_full_digest in binding**: `6836d8e7ac7ea78615930631030bc3f533e770b1a2afcc81993f45ec21fc9b98`
  (matches current authoritative corpus; re-verified after batch dry-run).
- **Workflow used**:
  ```
  python backend/scripts/knowledge_ingest.py KP1_BATCH01_KNOWLEDGE_COLLECTION.xlsx \
      --base-manifest ../KP0_base_binding_manifest.json
  ```
  Result: batch `e442001f…`, summary {update: 6, noop: 10}, exit 0.
- **Rules honored**: manifest was NOT refreshed to conceal drift (no drift
  occurred); workbook rows carry KP0-prepared versions (all v1 targets);
  published targets (B1/B4/B8 terms) produced draft-only proposals.
- **Next batch**: prepare a fresh manifest only when deliberately re-baselining
  (new snapshot), via `--emit-base-manifest`; never mid-batch to bypass a mismatch.
