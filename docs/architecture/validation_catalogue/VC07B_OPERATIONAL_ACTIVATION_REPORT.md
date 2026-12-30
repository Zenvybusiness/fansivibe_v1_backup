# VC-07B — Operational Activation Report

**Date:** 2026-12-29
**Repository:** `/home/tony/projects/fansivibe_v1_backup` (`main`, HEAD `4cf067a8`)
**Scope:** Persistent local catalogue environment activation (Ubuntu laptop only).
**Real catalogue entries collected:** `0` | **Published:** `0`.

---

## Summary Status Matrix

| # | Area | Status | Notes |
|---|---|---|---|
| 1 | Dedicated PostgreSQL 16 DB (`fansivibe_catalogue_dev`) & Alembic `0053` | **PASS** | Inside `fansivibe-vc03-postgres16` (`127.0.0.1:55433`, PG `16.16`), clean migration `0001` → `0053 (head)` |
| 2 | Dedicated least-privilege role (`fansivibe_catalogue_app`) & isolation | **PASS** | `super=False createdb=False createrole=False repl=False bypassrls=False`; `CREATE TABLE` denied; disposable DBs denied |
| 3 | Cloudflare R2 bucket (`fansivibe-media-dev`) read-only check | **PASS** | `MEDIA_STORAGE_PROVIDER=r2`, `R2_REGION=auto`, `head_bucket` OK, `0` objects under `visuals/catalogue_pilot/`, zero writes |
| 4 | Secret configuration (`~/.config/fansivibe/catalogue-pilot.env`) | **PASS** | Dir `0700`, runtime & migrator env files `0600`, outside Git, zero secrets printed/committed |
| 5 | Backend startup (`127.0.0.1:8000`) & hardened script | **PASS** | `backend/scripts/start_admin_studio.sh` verified across 2 clean start/restart cycles with `SO_REUSEADDR` fix |
| 6 | Admin Studio proxy, auth, CSRF & read-only API endpoints | **PASS** | `LOGIN=200`, `COFOUNDER=401`, `UNAUTH=401`, `CSRF_LOGOUT=403/200`, `SCHEMA_CATS=47`, `ENTRIES=0`, zero secret leakage |
| 7 | Interactive browser login click-through (`http://127.0.0.1:4173`) | **NOT RUN** | HTML served `200`; founder visual browser sign-in pending (prior VC-04 Brave CDP verified all 13 screens) |
| 8 | Backup & integrity verification (`pg_dump -Fc` + SHA-256) | **PASS** | `fansivibe_catalogue_dev_20261229T154946Z.dump` (`206,056B`, `0600`), `pg_restore --list` & `sha256sum -c` OK |
| 9 | Manual retailer mode (affiliate deferred) | **PASS** | Existing workflow preserved; no scraping or affiliate tracking enabled |
| 10 | Real catalogue entry collection (`FV100-001`) | **NOT RUN** | `0` collected / `0` published; awaiting founder-supplied real data & authorized assets |

---

## 1. Database Identity, Migration Version & Role Checks

- **Container reused:** `fansivibe-vc03-postgres16` (`postgres:16-alpine`, `127.0.0.1:55433->5432/tcp`, persistent Docker volume `f19146ea...`, `RestartPolicy=no`). Staging (`fansivibe-staging-postgres`) and PG18 (`fansivibe-postgres18`) untouched.
- **Database:** `fansivibe_catalogue_dev` (UTF8, owner `fansivibe_catalogue_migrator`).
- **Alembic version:** `0053 (head)` (migrated via `catalogue-pilot-migrator.env`, NOT `create_all`).
- **Tables confirmed (`0052` + `0053`):** `catalogue_import_batches`, `catalogue_entries`, `catalogue_knowledge_mappings`, `look_components`, `catalogue_revisions`, `catalogue_audit_events`, `visual_items`, `visual_assets`, `visual_provenance`.
- **Runtime role:** `fansivibe_catalogue_app` — `rolsuper=False`, `rolcreatedb=False`, `rolcreaterole=False`, `rolreplication=False`, `rolbypassrls=False`, `CREATE TABLE` denied (`InsufficientPrivilege`).
- **Isolation:** `PUBLIC` revoked on database and schema; `fansivibe_catalogue_app` denied access to `fansivibe_vc03_test` and `fansivibe_vc03_fresh_test`.
- **Data state:** `catalogue_entries` count = **`0`**.

## 2. Cloudflare R2 Bucket & Object Namespace

- **Bucket:** `fansivibe-media-dev` (private; confirmed as existing dev bucket from `backend/.env`).
- **Adapter key format (verified in `production_visual_asset_storage.py`):**
  `visuals/{provider}/{provider_asset_id}/original.{ext}` and `thumbnail.{ext}`.
  - Note: `visuals/catalogue_pilot/{asset_id}/original.{ext}` matches this regex when `provider="catalogue_pilot"`.
- **Read-only check:** `head_bucket` OK; `list_objects_v2(Prefix="visuals/")` returned `2` existing objects (untouched); `list_objects_v2(Prefix="visuals/catalogue_pilot/")` returned `0`.
- **Writes performed:** None (zero synthetic uploads).

## 3. Secret Configuration Readiness (No Values Exposed)

- `~/.config/fansivibe/` (`0700`)
- `~/.config/fansivibe/catalogue-pilot.env` (`0600`) — contains `FANSIVIBE_ENV`, `FANSIVIBE_ALLOW_DEV_TOKEN=false`, `FANSIVIBE_ENABLE_DOCS=false`, `DATABASE_URL` (runtime role), `FANSIVIBE_AUTH_SECRET`, `FANSIVIBE_OPERATOR_API_KEY`, `FANSIVIBE_ADMIN_ACTOR_SECRET`, `ADMIN_STUDIO_PASSWORD`, `ADMIN_STUDIO_ACTORS=founder`, `MEDIA_STORAGE_PROVIDER=r2`, `R2_BUCKET_NAME=fansivibe-media-dev`, `R2_ENDPOINT_URL`, `R2_ACCESS_KEY_ID`, `R2_SECRET_ACCESS_KEY`, `R2_REGION=auto`.
- `~/.config/fansivibe/catalogue-pilot-migrator.env` (`0600`) — separate migrator `DATABASE_URL`.
- Note: `backend/.env` stored an `https://...r2.cloudflarestorage.com` URL inside `R2_ACCOUNT_ID`; `catalogue-pilot.env` sets `R2_ENDPOINT_URL` explicitly.

## 4. Network Bindings, Auth & Startup Verification

- **Hardened script:** `backend/scripts/start_admin_studio.sh` (syntax OK; validates file mode `600`/`400`, required env vars, rejects disposable DBs, checks `fansivibe_catalogue_dev` + `0053` + least-privilege role, checks R2 bucket/creds, `SO_REUSEADDR` port checks, secure logs under `~/.local/state/fansivibe/logs/`, premature-exit diagnostics, clean child-only `Ctrl+C` shutdown).
- **Live acceptance results (2 consecutive start/restart cycles):**
  - Bindings: `127.0.0.1:8000` (`True`), `127.0.0.1:4173` (`True`), `0.0.0.0:8000` (`False`), `0.0.0.0:4173` (`False`).
  - Unauthenticated: `/api/entries` → `401`, direct `/v1/admin/catalogue/entries` → `401`, `cofounder` login → `401`.
  - Founder login: `200`, `HttpOnly=True`, `SameSite=Strict`, CSRF token present, operator key NOT leaked.
  - Endpoints: `/` → `200`, `/api/meta/schema` → `200` (`47` categories), `/api/analytics` → `200`, `/api/audit-events` → `200`, `/api/entries` → `200` (`0` entries), `/api/knowledge/search?q=oxford` → `200`.
  - CSRF logout: without token → `403`, with token → `200`.
  - Shutdown & restart: ports freed cleanly; rapid restart passed with zero errors.

## 5. Backup & Recovery Readiness

- **Verified baseline backup:** `~/.local/share/fansivibe/backups/catalogue/fansivibe_catalogue_dev_20261229T154946Z.dump` (`206,056` bytes, mode `0600`) + `.sha256` sidecar (`sha256sum -c` OK, `pg_restore --list` OK).
- **Proposed retention policy (awaiting founder approval):** 30-day rolling retention for daily custom-format dumps; manual deletion only (no auto-delete enabled).
- **R2 recovery note:** Database backups do not protect R2 media objects; enable R2 bucket versioning and retain offline copies of original authorized assets before bulk collection.

## 6. Startup/Shutdown & Next Step (`FV100-001`)

1. Start (after reboot, run `docker start fansivibe-vc03-postgres16` first):
   ```bash
   bash backend/scripts/start_admin_studio.sh
   ```
2. Open **`http://127.0.0.1:4173`**, log in as `founder` (passcode in `~/.config/fansivibe/catalogue-pilot.env`).
3. Follow the field-by-field **`FV100-001`** checklist in `docs/architecture/validation_catalogue/VC07B_FIRST_ENTRY_ACTIVATION_GUIDE.md`.
4. Stop cleanly with **`Ctrl+C`**.

## 7. Remaining Risks / Items Not Run

- **Interactive browser login:** `NOT RUN` in this turn (API proxy verified end-to-end; founder should perform visual login in browser).
- **`fansivibe-vc03-postgres16` `RestartPolicy=no`:** Container does not auto-start after host reboot (left unchanged to avoid altering shared dev container policy).
- **Unrelated host process:** An existing `uvicorn` process (`pid=24923`) was observed listening on Tailscale IP `100.105.35.91:8000`; left untouched. It does not conflict with `127.0.0.1:8000`.
- **R2 object versioning:** Not checked/changed (bucket policy untouched per safety boundary).
- **Real entries collected / published:** `0` / `0`.
