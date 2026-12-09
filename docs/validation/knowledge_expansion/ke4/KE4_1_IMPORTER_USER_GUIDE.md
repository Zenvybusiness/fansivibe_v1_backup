# KE4.1 Importer User Guide

Offline tool. It reads the KE2 workbook, validates it, and reports proposed
changes. **It never modifies the FFO corpus.** Staging (opt-in) writes draft
proposals to a directory you choose, outside the corpus.

## Commands (actual, from repo root)

Dry-run (default; prints human summary):

```
python backend/scripts/knowledge_ingest.py docs/validation/knowledge_expansion/ke2/Fansivibe_Knowledge_Master.xlsx
```

Machine-readable report to stdout / file:

```
python backend/scripts/knowledge_ingest.py <workbook.xlsx> --json
python backend/scripts/knowledge_ingest.py <workbook.xlsx> --report report.json
```

Explicit staging (the only write mode):

```
python backend/scripts/knowledge_ingest.py <workbook.xlsx> --stage <staging-dir>
```

Exit codes: `0` clean plan · `2` holds/conflicts/rejects present (see report) ·
`1` fatal (malformed workbook, contract violation, unsafe staging path).

Linux: identical commands from repo root with `python3` (stdlib only).

## What the outcomes mean

- `update` / `create` — a draft proposal was produced (create only for
  `synthetic-`/`test-` prefixed proposed identities; real new identities hold
  for governance: `identity-approval-required`).
- `noop` — collection-only sheet row (evidence/visual/review/trend): retained
  in staging sidecar, no FFO proposal.
- `hold` — needs correction or a pending decision (missing version, unsupported
  populated field, RG-01 face rows, unresolved refs). Reasons are per-record.
- `conflict` — duplicate identity/alias or stale version.
- `reject` — malformed row (e.g. bad operation); any reject blocks staging.

## KE4.2 addendum — base-content binding (required for updates)

Before preparing update rows, snapshot the corpus you are editing against:

```
python backend/scripts/knowledge_ingest.py <any.xlsx> --emit-base-manifest base-manifest.json
python backend/scripts/knowledge_ingest.py filled.xlsx --base-manifest base-manifest.json
```

Updates without a binding **hold** (`base-content binding required`); rows whose
target changed since binding was emitted hold with `base-digest-mismatch`.
Re-emit the manifest only when re-preparing the batch against a new snapshot.
A tampered manifest (digest mismatch against its own contents) is rejected.
Every run's batch id binds workbook + mapping register + base corpus digest +
binding — a changed corpus never returns a stale staged batch.

## Filling the workbook for the importer

- Every data row needs `collection_record_id` (KE2-COLL-####, unique per batch)
  or it is skipped as blank.
- Updates: `existing_canonical_id` + `existing_version` (exact corpus version).
  Blank version fields on updates **hold** — the importer will not guess.
- `UNKNOWN` = genuinely unknown (never applied as a value). Blank on optional
  fields = unchanged/not-applicable. `N/A` = explicitly not applicable.
- Lists use `;` separators (escape literal `;` as `\;`).
- `review_status`/`review_outcome`/lifecycle cells are workflow notes only —
  the importer ignores them for eligibility and warns. Nothing you type there
  publishes, approves, or releases anything.
- Palette rows: `record_class=palette` + `member_color_refs` must be existing
  canonical color IDs. Formula rows: required/optional component tokens;
  formulas land as entries in the templates rule proposal, not as new docs.

## Staging layout

`<stage>/<batch_id>/report.json`, `sidecar.json`, `records/<doc_id>.json`.
Re-running with the same workbook returns `existing` (idempotent, no overwrite).
Staging under the corpus tree or through a symlink/junction is rejected.
Staged files are proposals for review — they are **not** loaded by the corpus
loader and have no customer effect.
