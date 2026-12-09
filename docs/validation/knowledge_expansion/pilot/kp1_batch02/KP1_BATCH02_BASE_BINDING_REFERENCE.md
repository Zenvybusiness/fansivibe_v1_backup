# KP1.2 Batch 02 Base Binding Reference

- **Manifest**: `../KP0_base_binding_manifest.json` (reused, not regenerated).
  Manifest digest: `e631903138b436e212c247b65843456b868de11a849ad082dfe34dcc72ad1e30`.
- **Corpus full digest in binding**: `6836d8e7ac7ea78615930631030bc3f533e770b1a2afcc81993f45ec21fc9b98`
  (re-verified equal to current authoritative corpus after Batch 02 dry-run).
- **Targets bound** (all v1): term-fitted-top, term-coat, term-blouse, term-black,
  term-charcoal, term-occasion-commuting, term-occasion-date, term-silk-tie.
- **Command used (read-only, no staging)**:
  `python backend/scripts/knowledge_ingest.py docs/validation/knowledge_expansion/pilot/kp1_batch02/KP1_BATCH02_KNOWLEDGE_COLLECTION.xlsx --base-manifest docs/validation/knowledge_expansion/pilot/KP0_base_binding_manifest.json --claims-csv docs/validation/knowledge_expansion/pilot/kp1_batch02/KP1_BATCH02_CLAIMS_INPUT.csv`
- Batch 01 draft proposals were **not** used as a binding source; the binding represents the authoritative corpus snapshot.
