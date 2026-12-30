# BHI-PILOT-01B — Database Activation & First-Product Input Gate Report

**Date:** 2026-12-30
**Status:** **`ACTIVATED TO 0054 — STOPPED AT FIRST-PRODUCT INPUT & R2 UPLOAD GATE`** *(zero synthetic records, zero live R2 writes, zero real products published, zero commits/pushes).*

## Phase A — Persistent Database Upgraded (`0053 -> 0054`) — **`PASS`**
- Backup verified: `~/.local/share/fansivibe/backups/catalogue/fansivibe_catalogue_dev_20261229T185136Z.dump` (`sha256sum -c` OK).
- Pre-migration baseline: `fansivibe_catalogue_dev|0053|0`.
- Applied migration **`0054`** via `catalogue-pilot-migrator.env` → **`0054 (head)`**.
- Post-migration checks:
  - `POST_DB=fansivibe_catalogue_dev|0054|0`
  - `VARIANT_ID_COL=1`, `VARIANT_ID_IDX=1` (`ix_visual_assets_variant`)
  - `PMC_TABLE=1`, `PMC_UQ_IDX=1` (`uq_pmc_pending_pair`)
  - `APP_ROLE_FLAGS=false,false,false,false,false` (`fansivibe_catalogue_app`)
  - `APP_PMC_SELECT=true`, `APP_PMC_INSERT=true`, `APP_PMC_UPDATE=true`
- Updated `backend/scripts/start_admin_studio.sh` default `EXPECTED_ALEMBIC_VERSION` from `0053` → **`0054`**.

## Phase B — Content Studio Startup Check — **`ACTION NEEDED (RESTART)`**
- An older `uvicorn` (`pid=1975182`) + Admin Studio (`pid=1975183`) session is already listening on `127.0.0.1:8000` / `127.0.0.1:4173` (left untouched).
- Read-only probe: `login=200`, `logout=200`, `/=200`, `/api/analytics=200`, `/api/entries=200`, `/api/acquisition/sources=404`, `/api/match-candidates=404` *(because the process started before WP-03/WP-04)*.
- **Exact action for founder:** Press `Ctrl+C` in that terminal and restart:
  ```bash
  bash backend/scripts/start_admin_studio.sh
  ```

## Phase C — First Real Product Inputs Needed (`FV-CLO-SH-001` — Oxford Shirt)
Fill `docs/architecture/validation_catalogue/pilot_01_templates/01_oxford_shirt.json` with **verified real facts only**:
- `brand`, `title`, `article_id` / model code, `gtin` (if available)
- `short_description` (factual, no fit guarantee claims)
- `specifications`: `material`, `fit`, `pattern`, `color`
- `variants`: real available `color`, `size`, `sku` rows
- `offers`: verified `retailer_slug`, HTTPS `product_url`, INR `price`, `in_stock`, UTC `last_checked_at` (**14-day TTL**)
- Authorized image files (`primary` + `detail` minimum) + source page URL + license/ownership confirmation
- Knowledge mapping candidate: `term-oxford-shirt` (read-only M3 ref)

## Phase D — Controlled R2 Authorization Gate (`0` Writes Performed)
- **Bucket:** `fansivibe-media-dev` (`MEDIA_STORAGE_PROVIDER=r2`, `R2_REGION=auto`, endpoint configured)
- **Proposed key pattern:**
  - Original: `visuals/founder_original/fv-clo-sh-001-primary-sha256/original.jpg`
  - Thumbnail: `visuals/founder_original/fv-clo-sh-001-primary-sha256/thumbnail.webp`
- **Status:** **`R2_WRITES_PERFORMED=0`** — waiting for founder to supply actual authorized image files and approve upload scope.

## Recovery Procedure
- Rollback `0054 -> 0053` only if needed (and only after confirming zero `product_match_candidates` data to retain):
  ```bash
  set -a && source ~/.config/fansivibe/catalogue-pilot-migrator.env && set +a
  cd backend && .venv/bin/alembic downgrade 0053
  ```
- Verified restore dump remains at `~/.local/share/fansivibe/backups/catalogue/fansivibe_catalogue_dev_20261229T185136Z.dump`.
