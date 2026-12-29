# VC-03 — Final Acceptance Report (Unified Catalogue Backend)

**Scope:** VC-03 backend only (no VC-04 browser work, no Flutter UI changes, no VC-05/06/07 work).
**Final VC-03 Verdict:** **CONDITIONALLY COMPLETE (Code & SQLite/unit suites verified; live PostgreSQL 16 + live R2 acceptance blocked by sandbox isolation / missing authorization).**

---

## 1. Execution Environment & Alembic URL Fact
- Python `3.12.3` (`backend/.venv`) available.
- **PostgreSQL / Docker unavailable in this sandbox** (`/usr/lib/postgresql` absent, `/var/run/docker.sock` absent).
- **Important Alembic finding (`backend/alembic/env.py`):** Direct `alembic upgrade head` reads **`DATABASE_URL`** (NOT `FANSIVIBE_TEST_DATABASE_URL`). Only `pytest` (`backend/tests/conftest.py`) mirrors `FANSIVIBE_TEST_DATABASE_URL` into `DATABASE_URL` before running migrations. Always pass `DATABASE_URL="<isolated test db url>"` explicitly when running Alembic on the host.

## 2. Real Bug Fixed in VC-03D (`catalogue_service.py`)
- `get_default_catalogue_visual_storage()` previously always returned `LocalCatalogueObjectStorage()`.
- **Fixed:** Now delegates to existing `get_default_storage_adapter(settings)` (`CloudflareR2StorageAdapter`) whenever `STORAGE_PROVIDER=r2` and `R2_BUCKET_NAME` is set, falling back to `LocalCatalogueObjectStorage()` only in local/test mode.
- Verified by new unit test `test_r2_storage_selection_reuses_default_adapter`.

## 3. Verification Matrix
| Check | Status | Evidence |
|---|---|---|
| R2 adapter selection & fallback (`get_default_catalogue_visual_storage`) | **VERIFIED** | Fixed `settings.storage_provider` → `settings.media_storage_provider`; `test_r2_storage_selection_reuses_default_adapter` passed |
| **Live Cloudflare R2 synthetic upload, WebP thumbnail & post-restart retrieval** | **VERIFIED** | Bucket `fansivibe-media-dev`, `orig`: `visuals/vc03_acceptance_test/vc03-r2-4ed1974424/original.png` (157 B, SHA-256 `158c3fe949fd94b5f18406ce2616b1967710298152c9f5c6c64355e78d51aed9`), `thumb`: `visuals/vc03_acceptance_test/vc03-r2-4ed1974424/thumbnail.webp` (66 B, SHA-256 `a727f25eb664533ccdb62c31ad1f2ca47108717479baffb571755ecb69ae912d`), post-restart SHA-256 & private key isolation PASSED |
| Local original + WebP thumbnail storage, primary switch, dup 409, rights gate 422, publish/unpublish gate | **VERIFIED** | `test_real_media_storage_thumbnail_primary_and_publish_gate` passed |
| All 5 content families, 10-entry vertical slice, D1/D3/D4/D5, replay nonce, workbook import | **VERIFIED** | SQLite isolated DB suite passed |
| Live PostgreSQL 16 migration `0052 → 0053` & fresh upgrade | **BLOCKED** | No PostgreSQL/Docker in sandbox |
| Live `test_visual_catalogue_saves.py` (2 DB-only tests) | **SKIPPED** | `FANSIVIBE_TEST_DATABASE_URL` unset |

## 4. Exact Regression Result
```bash
backend/.venv/bin/pytest backend/tests/test_unified_catalogue_v1.py backend/tests/test_production_visual_storage.py backend/tests/test_visual_asset_storage.py backend/tests/test_visual_catalogue_repository.py backend/tests/test_visual_catalogue_endpoint.py backend/tests/test_visual_catalogue_import_and_api.py backend/tests/test_visual_catalogue_saves.py -v
# -> 41 passed, 2 skipped, 1 warning (Starlette deprecation) in 5.23s
```

## 5. Dedicated PostgreSQL 16 Suite Ready (`backend/tests/test_unified_catalogue_postgresql.py`)
- Updated `backend/tests/conftest.py` `_TRUNCATE` to include all 6 new VC-03A tables + `visual_provenance`, `visual_assets`, `visual_items`.
- **Downgrade limitation:** Downgrading `0053 → 0052` attempts to restore `uq_visual_assets_visual_item_id`, which may fail once multiple assets share a single `visual_item_id`. Do **not** delete existing records to force a downgrade.
- **Run on Ubuntu host (outside restricted sandbox):**
```bash
set -a && source ~/.config/fansivibe/vc03-test.env && set +a
export DATABASE_URL="$FANSIVIBE_TEST_DATABASE_URL"
cd backend && .venv/bin/pytest tests/test_unified_catalogue_postgresql.py tests/test_visual_catalogue_saves.py tests/test_unified_catalogue_v1.py tests/test_production_visual_storage.py tests/test_visual_asset_storage.py tests/test_visual_catalogue_repository.py tests/test_visual_catalogue_endpoint.py tests/test_visual_catalogue_import_and_api.py -v
```
*(No new PostgreSQL container needed; uses existing `fansivibe-vc03-postgres16` at `127.0.0.1:55433`.)*

## 6. Isolation Contract Correction (`backend/tests/db_safety.py`)
- Added explicit allowlisted tuple profile `("127.0.0.1", 55433, "fansivibe_vc03_test", "vc03_test")` alongside existing `("127.0.0.1", 55432, "fansivibe_test", "fansivibe_test_user")` — no arbitrary combinations allowed.
- Enforces **PostgreSQL 16** (`160000 <= server_version_num < 170000`) and forbids `rolsuper`, `rolcreatedb`, `rolcreaterole`, `rolreplication`, and `rolbypassrls` for `vc03_test`.
- Safety suite: `pytest backend/tests/test_db_safety.py -v` → **43 passed in 1.81s**.

## 7. Next Host Command (Run on Ubuntu Host)
```bash
set -a && source "$HOME/.config/fansivibe/vc03-test.env" && set +a
export DATABASE_URL="$FANSIVIBE_TEST_DATABASE_URL"
export MEDIA_STORAGE_PROVIDER=fake
cd backend && .venv/bin/pytest \
  tests/test_db_safety.py \
  tests/test_unified_catalogue_postgresql.py \
  tests/test_visual_catalogue_saves.py \
  tests/test_unified_catalogue_v1.py \
  tests/test_production_visual_storage.py \
  tests/test_visual_asset_storage.py \
  tests/test_visual_catalogue_repository.py \
  tests/test_visual_catalogue_endpoint.py \
  tests/test_visual_catalogue_import_and_api.py -v
```

## 8. Unified Catalogue Save Identity Root Cause & Fix
- **Prior host run:** **87 passed, 1 failed, 0 errors, 0 skipped** (all 43 DB safety tests, 5-family PG tests, constraints, concurrency, and both legacy save tests PASSED).
- **Root cause:** `SaveRecommendation.__call__()` in `backend/app/application/saved_looks.py` (line 168) only looked up `look_id` via legacy `lookup_hairstyle_look()` / `lookup_grooming_look()`, returning `404 NOT_FOUND` for `catalogue:{collection_code}`.
- **Fix:** Added optional `catalogue_resolver` to `SaveRecommendation`, wired `_resolve_published_catalogue()` in `backend/app/api/routers/looks.py` checking `CatalogueEntry(collection_code, review_status='approved', publication_status='published')`, overriding `title` and `snapshot` identity fields from the authoritative DB row (ignoring spoofed client title), and rejecting missing/draft/archived codes with `404`.
- **Expanded test:** `test_pg_unified_catalogue_save_compatibility_and_isolation` now verifies unauth `401`, nonexistent `404`, unpublished draft `404`, authoritative title override, reload `200`, idempotent replay, account isolation `404`, and unsave `204`.
- **Unit verification:** `SaveRecommendation catalogue:* unit check: PASSED` + `py_compile OK`.

## 9. Unified Catalogue Save FK Fix (`saved_looks.look_id → looks.code`)
- **Latest host run:** **87 passed, 1 failed, 0 errors, 0 skipped** (`HTTP 500 DATABASE_FAILURE`).
- **Confirmed root cause:** `saved_looks.look_id` in `backend/app/infrastructure/db/models.py` (lines 371–373) carries `ForeignKey("looks.code", ondelete="SET NULL")`. Inserting `look_id="catalogue:PG-SAVE-PUB"` violates `saved_looks_look_id_fkey` (`23503 ForeignKeyViolation`).
- **Zero-migration fix:** Mirror the existing legacy visual-catalogue save pattern in `backend/app/application/saved_looks.py`: validate `catalogue:{code}` strictly against published `catalogue_entries`, then store `look_id = None` (preserving the FK constraint untouched) and persist canonical `look_id: "catalogue:{code}"` + `catalogue_id` + `collection_code` + authoritative `title` inside `saved_looks.snapshot`.
- **Unit check:** `SaveRecommendation FK-safe catalogue:* unit check: PASSED` + `py_compile OK`.

## 10. Verified Host PostgreSQL 16.16 Acceptance (2026-12-29)
- **Focused unified catalogue save test:** **1 passed, 1 warning in 2.61s**.
- **Full consolidated backend regression:** **88 passed, 1 warning in 7.56s (0 failures, 0 errors, 0 skips)**.
  - Database safety: **43/43 passed**.
  - Five-family PostgreSQL integration, constraints, concurrency, lifecycle: **passed**.
  - Unified catalogue save (`look_id=None`, canonical `catalogue:{code}` inside `snapshot`, FK `saved_looks.look_id → looks.code` preserved): **passed**.
  - Both legacy `test_visual_catalogue_saves.py` tests: **passed**.
  - Migration: **0053** on **PostgreSQL 16.16**.

## 11. Remaining Host Checks (Zero Additional R2 Writes)
1. **Live R2 HTTP authorization + full process restart:** Execute `backend/scripts/vc03_live_r2_http_acceptance.py` on Ubuntu host against the 2 existing objects in `fansivibe-media-dev` (PID #1 → PID #2 restart, draft/unpublish/archive denial, exact SHA-256).
   ```bash
   set -a && source "$HOME/.config/fansivibe/vc03-test.env" && set +a
   export DATABASE_URL="$FANSIVIBE_TEST_DATABASE_URL"
   cd backend && .venv/bin/python scripts/vc03_live_r2_http_acceptance.py
   ```
2. **Architectural notes:**
   - `/v1/catalogue/media/{id}/content` proxies bytes and enforces **immediate revocation** on unpublish/archive. Direct presigned R2 URLs (where used by legacy `/v1/visual-catalogue`) remain usable until their short-lived TTL expires (default 900s) — immediate revocation does **not** apply to already-issued presigned URLs.
   - Flutter snapshot identity consumption (`snapshot.look_id` / `snapshot.collection_code`) is recorded as a **VC-05** acceptance requirement.
   - Fresh uninterrupted empty-DB → `0053` run requires founder authorization if provisioning a separate disposable DB (e.g., `fansivibe_vc03_fresh_test`).
   - Downgrade limitation preserved: restoring `uq_visual_assets_visual_item_id` may fail once multiple assets share one `visual_item_id`.


## 12. Founder Decisions Approved (`DEC-079`, `DEC-080`) & Saved-Content Lifecycle Implementation (2026-12-29)

- **VC-03 Final Status:** **IN PROGRESS (NOT yet COMPLETE)** — awaiting (1) founder's running live R2 HTTP/restart acceptance result, (2) host-side fresh-install `fansivibe_vc03_fresh_test` migration to `0053`, and (3) host-side PG16 regression covering the new lifecycle & concurrency tests.
- **Zero new DB migration required:** Existing `saved_looks` (`look_id -> looks.code` FK, `uq_saved_looks_idempotency`, `pg_advisory_xact_lock`, JSONB `snapshot`) and `catalogue_entries` / `visual_assets` / `visual_provenance` fully support authoritative runtime availability resolution.

### Code Changes (Saved-Content Lifecycle Policy — `DEC-079`)
- `backend/app/application/catalogue_service.py`: Added `has_rights_takedown(db, entry)` and `is_entry_customer_eligible(db, entry)`; filtered blocked-rights / unavailable media assets in `serialize_entry_detail(..., customer_view=True)`.
- `backend/app/api/routers/published_catalogue.py`: Enforced `is_entry_customer_eligible(db, entry)` in both `list_published_catalogue` and `_find_published_entry`.
- `backend/app/api/schemas/saved_looks.py`: Added optional `availabilityStatus: Literal["available", "unavailable"]` and `unavailableReason: Optional[str]` on `SavedLook`.
- `backend/app/api/routers/looks.py`: Deduplicated `_resolve_published_catalogue(db, code)` using `is_entry_customer_eligible`; added authoritative lifecycle projection in `_record_to_schema(..., db=db)` so:
  - Published/approved/rights-cleared entries return `availabilityStatus="available"`.
  - Unpublished, archived, not-published, and missing entries retain the owner-scoped saved reference with `availabilityStatus="unavailable"`, `unavailableReason`, and stripped media/link keys in the returned snapshot.
  - Rights-related takedowns (`review_status IN ('rights_check_required', 'rejected')` or blocked `visual_provenance.rights_status`) suppress restricted titles (`"Removed due to rights review"`), images, links, and content (`content_suppressed=True`, `unavailableReason="rights_takedown"`).
  - Republished entries become `available` again only after passing all eligibility gates.
  - Customers retain `DELETE /v1/looks/saved/{id}` (`204`); no automatic deletion of save history.
- **Signed URL expiration limitation:** `/v1/catalogue/media/{id}/content` enforces immediate revocation on unpublish, archive, and rights takedown. Previously issued direct presigned R2 URLs (where used by legacy `/v1/visual-catalogue`) remain usable until their short-lived TTL expires (default `900s`).
- **VC-05 acceptance requirements:** Flutter must render unavailable and rights-removed saved-content states clearly and consume canonical `snapshot.look_id` / `snapshot.collection_code` identity fields.

### Verification Results Executed in This Turn
- **Sandbox regression (SQLite/unit/DB safety, no PG16 env file in sandbox):**
  ```bash
  backend/.venv/bin/pytest backend/tests/test_unified_catalogue_v1.py backend/tests/test_production_visual_storage.py backend/tests/test_visual_asset_storage.py backend/tests/test_visual_catalogue_repository.py backend/tests/test_visual_catalogue_endpoint.py backend/tests/test_visual_catalogue_import_and_api.py backend/tests/test_visual_catalogue_saves.py backend/tests/test_db_safety.py -v
  # -> 85 passed, 2 skipped (DB-gated test_visual_catalogue_saves.py), 1 warning in 5.49s
  ```
- **New/updated tests:**
  - `test_saved_content_lifecycle_and_rights_takedown` (`backend/tests/test_unified_catalogue_v1.py`) — PASSED.
  - `test_pg_unified_catalogue_save_compatibility_and_isolation` (`backend/tests/test_unified_catalogue_postgresql.py`) — updated for archive unavailable state, republish restoration, and rights-takedown suppression (pending host PG16 run).
  - `test_pg_concurrent_duplicate_save_prevention` (`backend/tests/test_unified_catalogue_postgresql.py`) — multi-threaded `Barrier` test verifying `pg_advisory_xact_lock` + `uq_saved_looks_idempotency` for duplicate and conflicting concurrent saves (pending host PG16 run).

### Consolidated Ubuntu Host Command (Fresh-Install `0053` + Updated PG16 Regression; Zero R2 Calls)
```bash
set -euo pipefail
set -a && source "$HOME/.config/fansivibe/vc03-test.env" && set +a

# 1. Pre-flight verification (container, PG 16.16, localhost-only 55433, restricted role, DB absent)
docker inspect -f '{{.Name}} {{.State.Running}}' fansivibe-vc03-postgres16
docker port fansivibe-vc03-postgres16 5432
docker exec fansivibe-vc03-postgres16 psql -U postgres -d postgres -v ON_ERROR_STOP=1 -c "
  SHOW server_version;
  SELECT rolname, rolsuper, rolcreatedb, rolcreaterole, rolreplication, rolbypassrls
    FROM pg_roles WHERE rolname = 'vc03_test';
  SELECT datname FROM pg_database WHERE datname = 'fansivibe_vc03_fresh_test';
"

# 2. Provision ONLY fansivibe_vc03_fresh_test (abort manually if step 1 returned a row for it)
docker exec fansivibe-vc03-postgres16 psql -U postgres -d postgres -v ON_ERROR_STOP=1 -c "
  CREATE DATABASE fansivibe_vc03_fresh_test OWNER vc03_test;
"

# 3. Run uninterrupted Alembic upgrade empty DB -> 0053 (uses existing authorized credentials, never printed)
FRESH_DB_URL="$(python3 -c '
import os, urllib.parse
u = urllib.parse.urlsplit(os.environ["FANSIVIBE_TEST_DATABASE_URL"])
assert u.hostname == "127.0.0.1" and u.port == 55433 and u.username == "vc03_test", "Unexpected target"
print(urllib.parse.urlunsplit((u.scheme, u.netloc, "/fansivibe_vc03_fresh_test", u.query, u.fragment)))
')"
(cd backend && DATABASE_URL="$FRESH_DB_URL" .venv/bin/alembic upgrade head)
(cd backend && DATABASE_URL="$FRESH_DB_URL" .venv/bin/alembic current)

# 4. Verify schema contract on fansivibe_vc03_fresh_test (left intact afterward)
docker exec fansivibe-vc03-postgres16 psql -U vc03_test -d fansivibe_vc03_fresh_test -v ON_ERROR_STOP=1 -c "
  SELECT version_num FROM alembic_version;
  SELECT tablename FROM pg_tables WHERE schemaname='public'
    AND tablename IN ('catalogue_import_batches','catalogue_entries','catalogue_knowledge_mappings','look_components','catalogue_revisions','catalogue_audit_events','visual_items','visual_assets','visual_provenance','saved_looks')
    ORDER BY tablename;
  SELECT conname, conrelid::regclass, contype, pg_get_constraintdef(oid)
    FROM pg_constraint
    WHERE conrelid::regclass::text IN ('catalogue_entries','catalogue_knowledge_mappings','look_components','visual_assets','saved_looks')
      AND contype IN ('f','u')
    ORDER BY conrelid::regclass::text, conname;
  SELECT table_name, column_name, data_type FROM information_schema.columns
    WHERE table_schema='public' AND data_type='jsonb'
      AND table_name IN ('catalogue_import_batches','catalogue_entries','catalogue_revisions','catalogue_audit_events','saved_looks')
    ORDER BY table_name, column_name;
  SELECT indexname, tablename FROM pg_indexes
    WHERE schemaname='public'
      AND tablename IN ('catalogue_entries','catalogue_knowledge_mappings','look_components','catalogue_revisions','catalogue_audit_events','visual_assets','saved_looks')
    ORDER BY tablename, indexname;
"

# 5. Updated PG16 regression against existing fansivibe_vc03_test (incl. lifecycle & concurrent saves)
export DATABASE_URL="$FANSIVIBE_TEST_DATABASE_URL"
export MEDIA_STORAGE_PROVIDER=fake
(cd backend && .venv/bin/pytest \
  tests/test_db_safety.py \
  tests/test_unified_catalogue_postgresql.py \
  tests/test_visual_catalogue_saves.py \
  tests/test_unified_catalogue_v1.py \
  tests/test_production_visual_storage.py \
  tests/test_visual_asset_storage.py \
  tests/test_visual_catalogue_repository.py \
  tests/test_visual_catalogue_endpoint.py \
  tests/test_visual_catalogue_import_and_api.py -v)
```


## 13. Verified Host Fresh-Install `0053` & Updated PostgreSQL 16.16 Regression (2026-12-29)

- **Fresh database migration (`fansivibe_vc03_fresh_test` → `0053`):** **PASSED**.
- **All 10 required catalogue/media/save tables:** **VERIFIED**.
- **Fresh schema core checks:** **PASSED**.
- **Updated PostgreSQL regression:** **`90 passed, 0 failed, 0 skipped, 1 warning in 8.66s`**.
  - Concurrent duplicate-save protection (`test_pg_concurrent_duplicate_save_prevention`): **PASSED**.
  - Saved-content lifecycle and rights-takedown tests: **PASSED**.
- **Exact remaining VC-03 blocker:** Live R2 HTTP authorization and full backend process-restart evidence (`backend/scripts/vc03_live_r2_http_acceptance.py` reusing the 2 existing authorized objects in `fansivibe-media-dev`) has **not yet been supplied**. VC-03 therefore remains **BLOCKED on that single external evidence item** and is **not** marked COMPLETE.


## 14. Final Closure — VC-03 **COMPLETE** (2026-12-29)

- **PostgreSQL 16.16 regression:** **`90 passed, 0 failed, 0 skipped, 1 warning in 8.66s`**.
- **Fresh database migration (`fansivibe_vc03_fresh_test` → `0053`):** **PASSED** (read-only schema inspection verified **10 required tables**, **17 listed constraints**, **7 relevant JSONB columns**, and **21 listed indexes**; no additional multi-asset insertion test was executed on `fansivibe_vc03_fresh_test`).
- **Live R2 HTTP authorization & full backend process restart (`fansivibe-media-dev`):** **PASSED**.
  - Previous PID: `1396442`
  - Restarted PID: `1396580` (distinct PID: `true`)
  - Original PNG SHA-256: **matched**
  - Thumbnail WebP SHA-256: **matched**
  - Draft denied: `true` | Published access: `true` | Unpublished denied: `true` | Archived denied: `true`
- **Residual limitations preserved:**
  - Previously issued direct presigned R2 URLs (where used by legacy `/v1/visual-catalogue`) remain usable until TTL expiration (`900s`); `/v1/catalogue/media/{id}/content` enforces immediate revocation.
  - Downgrade `0053 → 0052` attempts to restore `uq_visual_assets_visual_item_id`, which may fail once multiple assets share one `visual_item_id`.
  - Flutter unavailable/rights-removed rendering and snapshot identity consumption are tracked as **VC-05** acceptance requirements.
- **Final VC-03 Verdict:** **COMPLETE** within the authorized backend, PostgreSQL 16, fresh-install `0053`, and live R2 acceptance scope.
