# Development knowledge overlay

Development-only, file-backed FFO draft knowledge. Nothing here is loaded by
the application, the customer projection, or any production eligibility path.
The authoritative corpus remains `backend/app/data/ffo/knowledge/documents`.

Governance: `DEC-045` (development-only FFO knowledge overlay).

## Layout

```
dev_knowledge/
  registry.json                 # batch list, base digest, hashes
  batches/<batch_id>/
    manifest.json               # every file hash
    report.json                 # importer report, base binding, authorization
    sidecar.json                # evidence/collection-only rows
    records/<doc_id>.json       # draft FFO documents
```

`registry.json` is the shared artifact. A consumer needs read access only.
Producers add a reviewed sealed batch; they do not share private fixture keys or
protected operational credentials through this directory.

## Current batches

| Batch | Records | Content |
|---|---|---|
| `5e861d59...` | 7 | Seven live parent hairstyle terms |
| `d3abd0d1...` | 39 | Consolidated acceptance package: 16 terms, 23 rules |
| `ee7184cd...` | 21 | Development representation of the committed 21 term updates |
| `b0b33d69...` | 14 | G1 expansion: natural swept-back term + 13 supporting rules |
| `745f2004...` | 6 | G2 expansion: 4 identity terms + 2 terminology/construction rules |
| `5975f7ed...` | 23 | KE7 U1: existing beard/moustache terms improved with evidence claims |
| `e575f106...` | 12 | KE8 U1: source-backed color palette relationships |
| `08b01452...` | 12 | KE8 U2: prepared color terms imported after the record-class correction |
| `72ff7a4d...` | 15 | KE9A U1: existing men's garment terms improved with construction/fit claims |
| `365629f8...` | 7 | KE9A U2: garment construction terms improved with source-backed claims |

All 156 overlay records are `draft`. The merged development index is 579
documents: 489 authoritative + 90 new overlay terms/rules/relationships, with
66 overlay updates replacing their base development view. The production
default remains 489 documents and 54 customer-visible terms.

## Commands

Use `--root` before the subcommand for overlay commands. `stage-fixture` has its
own `--root` because it names the temporary fixture root.

### Validate a workbook (preflight, no write)

```powershell
python backend/scripts/dev_knowledge.py validate `
  --workbook <workbook.xlsx> `
  [--claims-csv <claims.csv>] [--base-manifest <base-manifest.json>]
```

New creates normally report `hold` here. That is the expected pre-authorization
state; `stage-fixture` supplies the development grant and allocations.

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

The command prints the sealed batch path under the temp root. It does not write
the corpus or a Windows registry.

### Import, verify, retrieve

```powershell
python backend/scripts/dev_knowledge.py --root dev_knowledge import-batch --batch <sealed-batch>
python backend/scripts/dev_knowledge.py --root dev_knowledge verify
python backend/scripts/dev_knowledge.py --root dev_knowledge stats
python backend/scripts/dev_knowledge.py --root dev_knowledge get <doc_id>
python backend/scripts/dev_knowledge.py --root dev_knowledge search <text>
```

`import-batch` verifies the manifest hashes, base digest, record count and
filenames before copying an immutable batch directory. It records the import in
`registry.json`. `verify` rechecks every batch, rejects duplicate overlay IDs,
builds the merged index (identity uniqueness, profile references, variant pins,
local evidence), requires all overlay records to remain drafts, and keeps
overlay-only identities out of the base customer index.

## Shared workflow for two founders

1. One founder stages and imports a batch into the shared overlay.
2. `registry.json` and the sealed batch directory are the handoff.
3. The other founder runs `verify`, `stats`, `get` or `search` with read access.
4. Neither founder needs a private fixture key or protected credential to
   consume the overlay. Write access to the shared directory is a filesystem
   ACL decision; do not place keys or credentials in it.
5. Rebase the overlay only through a new recorded decision if the authoritative
   base digest changes.

## Boundaries

- No review, publication, eligibility, release or production activation.
- No modifications to protected live batches, the authoritative corpus, or the
  production registry.
- Alias creates are not supported by the fixture create shapes and stay held.
- The 21-update batch is a development representation derived from the approved
  frozen inputs; the protected live batch was not read or modified.
