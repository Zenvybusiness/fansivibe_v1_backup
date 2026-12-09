# KP0 Founder Collection Guide

## Which files

- **Work from**: `KP0_pilot_workbook.xlsx` (copy it per batch; never edit the
  blank master `ke2/Fansivibe_Knowledge_Master.xlsx`).
- **Binding**: `KP0_base_binding_manifest.json` — prepared against the current
  corpus snapshot. Keep it with the batch; do not regenerate mid-batch
  (regenerating silently would defeat stale-content protection).
- **Assignments**: `KP0_FIRST_BATCH_RESEARCH_ASSIGNMENTS.md` (B1–B8) +
  `KP0_FIRST_BATCH_RESEARCH_PROMPTS.md`. Full 37: `KP0_pilot_37_execution_register.csv`.

## Daily workflow

1. Take one batch row (B1–B8). Open its existing target knowledge first
   (payload/claims in register) so you complete, not duplicate.
2. Research with the matching prompt. Create `15_Evidence` rows first
   (one EV per source, reused across claims). Inspect sources yourself —
   registry candidates marked unverified are **not** evidence until read.
3. Fill only the listed fields. `UNKNOWN` when unsure; blank only when
   optional/not-applicable. Lists use `;`.
4. Dry run:
   `python backend/scripts/knowledge_ingest.py <batch-workbook.xlsx> --base-manifest KP0_base_binding_manifest.json`
5. Read holds literally: each names the field/record/blocker. Fix data or
   accept the hold (RG-blocked fields stay blank + note). Re-run.
6. When summary shows only update/create/noop: stage explicitly with `--stage`.
   Staged ≠ published; review (R3) + governance happen after, outside Excel.

## Rules that protect the corpus

- Never type reviewed/approved/published into status cells to "make it pass" —
  importer strips and warns; it changes nothing.
- Never invent canonical IDs. New identities (palette/formula names, TO-CREATE
  entries) need founder approval first; importer holds them until then.
- One writer per sheet per batch; collection IDs allocated by assigner.
- If dry-run reports `base-digest-mismatch`, the corpus moved since binding —
  stop, re-prepare the batch against a fresh manifest deliberately.
- Visuals: metadata only for now; unknown permission = no use. No downloads.

## When a record needs professional review

Essential claims (feasibility, conditional compatibility, construction) always.
Tendency/description claims: reviewer spot-check. Subjective claims: label
subjective, never universal. Reviewer availability is unresolved — until a
register exists, mark review `awaiting-review` honestly.
