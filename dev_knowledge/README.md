# Development knowledge overlay

Development-only, file-backed FFO draft knowledge. Nothing here is loaded by
the application's customer projection or any production eligibility path. The
authoritative corpus and every sealed development batch are stored as
deterministic ZIP archives under `dev_knowledge/archives/`; no loose corpus or
batch tree is required at runtime.

Governance: `DEC-045` (development-only FFO knowledge overlay).

## Final layout (KM05 cutover, 2026-12-26)

```
dev_knowledge/
  registry.json                 # base digest, authoritative archive, 20 batch archives
  archives/
    authoritative-corpus-e631903138b4.zip
    <label>-<batch_id>.zip      # 20 sealed overlay batch archives
  views/                        # generated readable view + SQLite cache (gitignored)
```

- `archives/authoritative-corpus-e631903138b4.zip` is the authoritative base
  corpus (SHA-256 `e9096a5efad33a4ad534991807c43e96f86c20108b7df7bf7ac68fe67dd29362`,
  496 entries, 489 documents, base manifest digest
  `e631903138b436e212c247b65843456b868de11a849ad082dfe34dcc72ad1e30`).
- The corpus loader reads the archive automatically when the former loose path
  `backend/app/data/ffo/knowledge/documents` is absent. It extracts the
  authoritative archive to `dev_knowledge/views/archive_cache/authoritative`
  on first use; this cache is generated and must not be edited or committed.
- `registry.json` is the shared artifact. It records `authoritative_archive`,
  `authoritative_archive_sha256`, `authoritative_archive_entries`, and for every
  batch `archive`, `archive_sha256` and `archive_entries`.
- Generated views, caches and SQLite files under `dev_knowledge/views/` are
  gitignored. Only `registry.json`, `archives/` and this README are permanent
  committed knowledge artifacts.
- The former loose `dev_knowledge/batches/` (681 files) and
  `backend/app/data/ffo/knowledge/` (495 files) trees were verified against the
  external `km04_backup` and moved to
  `C:\Users\user\AppData\Local\Temp\opencode\km05_quarantine\`
  (`dev_knowledge_batches/`, `ffo_knowledge/`). Pre-move and post-move tree
  digests matched the manifest at
  `C:\Users\user\AppData\Local\Temp\opencode\km05_premove_manifest.json`.

## Current batches

20 archived batches: 19 active and one superseded (`e498234a...` superseded by
`e9424a96...`). Overlay total: 581 draft records (515 creates + 66 updates).
Merged development index: 1,004 documents (489 authoritative base + 581 overlay
projected, with 66 updates replacing their base development view). The
production/customer projection remains the 489-document authoritative base and
54 customer-visible terms.

| Batch | Records | Composition / content |
|---|---|---|
| `5e861d59...` | 7 | 7 terms — isolated KE6 preload |
| `d3abd0d1...` | 39 | 16 terms, 23 rules — isolated KE6 consolidated |
| `ee7184cd...` | 21 | 21 terms — KE6 hair updates |
| `b0b33d69...` | 14 | 1 term, 13 rules — KE6 hair G1 |
| `745f2004...` | 6 | 4 terms, 2 rules — KE6 hair G2 |
| `5975f7ed...` | 23 | 23 terms — KE7 grooming U1 |
| `e575f106...` | 12 | 12 relationships — KE8 color U1 |
| `08b01452...` | 12 | 12 terms — KE8 color U2 |
| `72ff7a4d...` | 15 | 15 terms — KE9A garment U1 |
| `365629f8...` | 7 | 7 terms — KE9A garment U2 |
| `4b5c7094...` | 45 | 28 terms, 6 rules, 11 relationships — KE9A U3 |
| `1cde67c4...` | 152 | 74 terms, 8 rules, 70 relationships — KE9A U4 |
| `619daa9d...` | 40 | 25 terms, 8 rules, 7 relationships — KE9B U1 footwear |
| `c96dbc44...` | 55 | 36 terms, 7 rules, 12 relationships — KE9C U1 accessories |
| `e498234a...` | 38 | 30 terms, 5 rules, 3 relationships — KE10 U1 (superseded) |
| `b50d7c9e...` | 28 | 20 terms, 5 rules, 3 relationships — KE11 U1 aesthetics |
| `9f28c012...` | 35 | 27 terms, 5 rules, 3 relationships — KE12 U1 occasions/lifestyle |
| `f8393379...` | 7 | 7 rules — KE13 U1 trends |
| `e9424a96...` | 38 | 30 terms, 5 rules, 3 relationships — KE10 R9A replacement |
| `0ce72ccd...` | 25 | 25 rules — KE9B R9B |

All overlay records remain `draft`. Full archive labels and hashes are recorded
in `registry.json` and in the archive directory.

## Commands

Use `--root` before the subcommand for overlay commands. `stage-fixture` has its
own `--root` because it names the temporary fixture root.

### Validate a workbook (preflight, no write)

```powershell
python backend/scripts/dev_knowledge.py validate `
  --workbook <workbook.xlsx> `
  [--claims-csv <claims.csv>] [--base-manifest <base-manifest.json>]
```

Validation reads the archive-backed base corpus and contract/relationship/alias
configs automatically. New creates normally report `hold` here; that is the
expected pre-authorization state and `stage-fixture` supplies the grant.

### Stage an authorized fixture batch (system temp only)

Updates:

```powershell
python backend/scripts/dev_knowledge.py stage-fixture `
  --workbook <workbook.xlsx> `
  --scope-csv <scope.csv> `
  --claims-csv <claims.csv> `
  --root "$env:TEMP\fansivibe_dev_fixture" `
  --decision-ref DEC-045 `
  --grant-id <dev-grant-id> `
  --revocation-ref <dev-revocation-id> `
  --registry-id KE6-DEV `
  --expect-base-digest e631903138b436e212c247b65843456b868de11a849ad082dfe34dcc72ad1e30
```

Creates: add `--allocations <allocations.json>`.

Add `--mode dev-operational` when the batch uses real canonical IDs under the
DEC-045 development boundary. The default `fixture` mode keeps the plain GG3.2
fixture identity restriction (`test-`/`synthetic-` IDs for creates).

The command builds the base manifest from the archive-backed corpus and prints
the sealed batch path under the temp root. It does not write the repository
corpus, a registry or a Windows registry.

### Import, archive, verify, retrieve

```powershell
python backend/scripts/dev_knowledge.py --root dev_knowledge import-batch --batch <sealed-batch>
python backend/scripts/dev_knowledge.py --root dev_knowledge archive-verify
python backend/scripts/dev_knowledge.py --root dev_knowledge verify
python backend/scripts/dev_knowledge.py --root dev_knowledge stats
python backend/scripts/dev_knowledge.py --root dev_knowledge get <doc_id>
python backend/scripts/dev_knowledge.py --root dev_knowledge search <text>
python backend/scripts/dev_knowledge_view.py build
```

`import-batch` verifies the sealed batch manifest, base digest, record count and
filenames, then writes an immutable deterministic ZIP to
`dev_knowledge/archives/<label>-<batch_id>.zip` and records its archive name,
SHA-256 and entry count in `registry.json`. No loose batch directory is kept.
Importing an already-registered batch resolves and re-verifies its archive.
`archive-verify` checks every registered archive. `archive-build` is
idempotent: when loose documents are absent it keeps and verifies the
registered authoritative archive rather than failing. `verify` rechecks every
overlay archive, rejects duplicate overlay IDs, builds the merged index
(identity uniqueness, profile references, variant pins, local evidence),
requires all overlay records to remain drafts, and keeps overlay-only identities
out of the base customer index. `dev_knowledge_view.py build` writes generated
views/caches under the ignored `dev_knowledge/views/` directory.

## Shared workflow for two founders

1. One founder stages and imports a batch into the shared overlay; the result is
   `registry.json` plus an archive in `dev_knowledge/archives/`.
2. `registry.json` and `archives/` are the handoff.
3. The other founder runs `archive-verify`, `verify`, `stats`, `get` or `search`
   with read access; the first run may extract the authoritative cache under
   `views/archive_cache/`.
4. Neither founder needs a private fixture key or protected credential to
   consume the overlay. Write access to the shared directory is a filesystem
   ACL decision; do not place keys or credentials in it.
5. Rebase the overlay only through a new recorded decision if the authoritative
   base digest changes.

## Recovery and Ubuntu verification

- If a post-cutover integrity check fails, stop and restore the original loose
  layout from the verified external quarantine: move
  `km05_quarantine\dev_knowledge_batches` back to `dev_knowledge\batches` and
  `km05_quarantine\ffo_knowledge` back to
  `backend\app\data\ffo\knowledge`. The same files are also preserved in
  `km04_backup`; compare against `km05_premove_manifest.json` before resuming.
  Never delete the archives or registry while restoring.
- Ubuntu/founder handoff only needs `backend/`, `dev_knowledge/registry.json`,
  `dev_knowledge/archives/` and `dev_knowledge/README.md`. Run
  `python3 backend/scripts/dev_knowledge.py --root dev_knowledge archive-verify`
  then `verify`; the archive cache is created automatically under ignored
  `views/`. No loose `batches/` or `backend/app/data/ffo/knowledge/` directory
  is required. Cutover was verified on Windows (Python 3.13.5); independent
  Ubuntu execution remains a founder check.

## Boundaries

- No review, publication, eligibility, release or production activation.
- No modifications to protected live batches, the authoritative corpus, or the
  production registry.
- Alias creates are not supported by the fixture create shapes and stay held.
- The 21-update batch is a development representation derived from the approved
  frozen inputs; the protected live batch was not read or modified.
