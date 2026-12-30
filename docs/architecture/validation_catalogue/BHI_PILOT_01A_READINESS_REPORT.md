# BHI-PILOT-01A — Real Product Pilot Readiness Report

**Date:** 2026-12-30
**Status:** **`READY FOR FOUNDER APPROVAL GATE`** *(no migration applied to `fansivibe_catalogue_dev`, zero live R2 writes, zero real products published, zero retailer API keys required).*

## 1. Worktree Backup Verified
- Saved outside Git with `chmod 700` directory and verified `SHA256SUMS.txt` (`git_baseline.txt: OK`, `tracked.patch: OK`, `untracked.tar.gz: OK`, total `2.2M`).

## 2. WP-04 Verification Gaps Closed (Disposable PG16 at `0054`)
Tested on `fansivibe_wp04_pg_test` inside `/fansivibe-vc03-postgres16` (`127.0.0.1:55433`, dropped cleanly after run):
- `PG16_WP04_DEDUP=PASS` (duplicate pending pair prevented)
- `PG16_WP04_HARD_CONFLICT_BLOCKED=PASS` (`409 HARD_CONFLICT_BLOCKED` on conflicting GTINs)
- `PG16_WP04_CONCURRENT`: **`ok=1, rejected=1`** (`('stale', 'Candidate already reviewed (approved_exact).')`)
- `PG16_WP04_SOURCEMAP_UNIQUE_AND_AUDIT=PASS` (`ProductSourceMap` count = `1`, `audit_history` count = `1`, zero auto-publication)

## 3. Persistent Catalogue Readiness (`fansivibe_catalogue_dev`)
- **Identity:** `fansivibe_catalogue_dev` on `127.0.0.1:55433` (`fansivibe-vc03-postgres16`, PG `16.16`)
- **Alembic revision:** **`0053`** (untouched)
- **Entries:** **`0`**
- **Roles:** least-privilege `fansivibe_catalogue_app` (`super/createdb/createrole/repl/bypassrls = False`) + separate `fansivibe_catalogue_migrator`
- **Fresh backup & restore check:** `~/.local/share/fansivibe/backups/catalogue/fansivibe_catalogue_dev_20261229T185136Z.dump` (`202K`, mode `0600`, `sha256sum -c` OK). Restored into disposable `fansivibe_pilot_restore_check` → verified **`0053`**, **`0` entries**, disposable DB dropped.

## 4. Exact Safe `0053 -> 0054` Migration Procedure (Awaiting Founder Authorization)
```bash
# Run ONLY after explicit founder authorization:
set -a && source ~/.config/fansivibe/catalogue-pilot-migrator.env && set +a
cd backend && .venv/bin/alembic upgrade 0054 && .venv/bin/alembic current
```
*(Rollback if ever needed: `.venv/bin/alembic downgrade 0053`, after verifying backup.)*

## 5. Five API-Free Pilot Templates Validated
All 5 blank JSON v1.0 templates created & validated under `docs/architecture/validation_catalogue/pilot_01_templates/`:
- `01_oxford_shirt.json` (`FV-CLO-SH-001`)
- `02_chinos.json` (`FV-CLO-TR-001`)
- `03_sneakers.json` (`FV-FOO-SN-001`)
- `04_wristwatch.json` (`FV-ACC-WA-001`)
- `05_grooming_product.json` (`FV-BEA-GR-001`)

## 6. Exact Founder Decisions Required to Begin Real Collection
1. Authorize upgrading `fansivibe_catalogue_dev` from **`0053` → `0054`**.
2. Authorize live **Cloudflare R2** writes to `fansivibe-media-dev` (`visuals/{provider}/{asset_id}/...`) for your supplied authorized product images.
3. Supply real verified product facts, authorized images, and HTTPS retailer links for the 5 slots (starting with `FV-CLO-SH-001`).
