# R3 — Shared Module 3 development knowledge access

Boundary: DEC-045 (development-only FFO knowledge overlay) and DEC-047
(development fixture amendments A1/A2/A3a/A3b). Read-only; no commit, push or
protected staging access.

## Shared snapshot (committed on `main`, `e506846`)

| Measure | Value |
| --- | --- |
| Git HEAD / `origin/main` | `e506846` |
| Authoritative documents | 489 |
| Base manifest digest | `e631903138b436e212c247b65843456b868de11a849ad082dfe34dcc72ad1e30` |
| Authoritative full digest | `6836d8e7ac7ea78615930631030bc3f533e770b1a2afcc81993f45ec21fc9b98` |
| Authoritative published digest | `88bbc3eaf39acd884c823d75912418d4fed3846ae1b9eb6054661c2bee3e8083` |
| Customer-visible terms | 54 (unchanged) |
| Development overlay batches | 10 |
| Overlay records | 156 draft (90 creates, 66 updates) |
| Combined development index | 579 |
| Combined content hash | `7968ddc833528dbbb5a370aa1653894aa83ae2cf11c1d44b0f79f49cfa202ef5` |
| Supported ingestion shapes | 29 (6 frozen operational + 23 development) |

Overlay batches are tracked under `dev_knowledge/batches/<batch_id>/` with
`registry.json`, per-batch `manifest.json`, `report.json`, `sidecar.json`, and
`records/*.json`. Every record is `draft`.

## Access method

Both founders read the same committed Git snapshot. No database, API, broker,
protected staging access, private signing key or administrator privilege is
needed. `dev_knowledge.py` resolves the corpus and overlay relative to its own
file path (`BACKEND = Path(__file__).resolve().parents[1]`), and
`overlay_batches()` reads `root / "batches" / entry["batch_id"]` from the
registry — it never reads the `source` provenance path recorded at import time.

Read-only commands from the repository root:

```powershell
python backend/scripts/dev_knowledge.py --root dev_knowledge verify
python backend/scripts/dev_knowledge.py --root dev_knowledge stats
python backend/scripts/dev_knowledge.py --root dev_knowledge get term-hair-box-braids
python backend/scripts/dev_knowledge.py --root dev_knowledge search pleat
```

## Read-only verification for the second founder

After receiving the approved Git changes (`origin/main` at `e506846` or later):

```powershell
git rev-parse HEAD
python backend/scripts/dev_knowledge.py --root dev_knowledge verify
python backend/scripts/dev_knowledge.py --root dev_knowledge stats
python backend/scripts/dev_knowledge.py --root dev_knowledge get term-hair-box-braids
python backend/scripts/dev_knowledge.py --root dev_knowledge get term-grooming-anchor-beard
python backend/scripts/dev_knowledge.py --root dev_knowledge get term-color-chocolate-brown
python backend/scripts/dev_knowledge.py --root dev_knowledge get rel-color-burgundy-pairs-with-beige
python backend/scripts/dev_knowledge.py --root dev_knowledge get term-shirt
python backend/scripts/dev_knowledge.py --root dev_knowledge get term-pleat
python -c "import sys; sys.path.insert(0,'backend'); from app.data.ffo import corpus, excel_import; b=corpus.load_documents(); print(len(b), excel_import.build_base_manifest(b)['manifest_digest'], len(corpus.customer_canonical_index(corpus.build_index(b))['by_canonical']))"
```

Expected: `verify` returns `"ok": true` with 10 batches, 489 base, 156 overlay
(90 creates, 66 updates), 579 merged, all `draft`, base digest
`e6319031…1e30`, customer boundary unchanged. The last command prints
`489 e631903138b436e212c247b65843456b868de11a849ad082dfe34dcc72ad1e30 54`.

To confirm production/staging refusal:

```powershell
$env:FANSIVIBE_ENV='production'; python backend/scripts/dev_knowledge.py --root dev_knowledge verify
Remove-Item Env:FANSIVIBE_ENV
```

Expected: `development overlay is disabled in production/staging`, exit 1.

## Limitations

- `registry.json` `source` fields contain the producer's historical absolute
  temp paths (`C:\Users\user\AppData\Local\Temp\opencode\…`). They are
  provenance metadata only and are not used by verify, stats, get or search.
- Overlay records are drafts. No publication, customer eligibility, professional
  review or production activation is granted by DEC-045/DEC-047.
- Future rebase of the overlay requires a new recorded decision if the
  authoritative base digest changes.

## Future knowledge update workflow

1. Producer stages a batch under system temp via `stage-fixture` using the
   existing GG3.2 fixture authority (never protected staging).
2. Producer imports the sealed batch into `dev_knowledge/` via `import-batch`,
   then runs `verify`.
3. Commit the updated `registry.json` and the new `dev_knowledge/batches/`
   directory to the shared `main` branch. Do not commit temp fixtures, keys or
   credentials.
4. The second founder pulls and repeats the read-only verification commands
   above.

## Production boundary

`backend/app` and the Flutter app contain no `dev_knowledge` references.
Module 4 `knowledge_resolution.py` uses the base corpus only.
`dev_environment()` refuses `FANSIVIBE_ENV=production|staging`, and
`customer_boundary()` rejects any overlay-only identity in the customer
canonical index or any non-draft overlay record.

## Verification scope

- **R3 local verification: complete** (working tree + isolated fresh checkout from `e506846`, 190 regression tests passed).
- **Second-founder laptop verification: pending** (not performed in this session).

Local isolated fresh checkout from committed `HEAD` (`e506846`, via
`git archive`) reproduced all 10 batches, identical identities/versions/content
hashes, and all retrieval checks. Regression suites on this machine: 190 passed
(`test_ffo_excel_import.py` 81, `test_module3_dev_capability.py` 39,
`test_gg3_o2_operational_ingest.py` 31, `test_gg33_protected_staging.py` 39).
Actual execution on the second founder's laptop is not yet performed.
