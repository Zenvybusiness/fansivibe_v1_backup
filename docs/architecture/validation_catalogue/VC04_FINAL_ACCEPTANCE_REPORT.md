# VC-04 — Admin Studio Acceptance Report

**Scope:** VC-04 Private Admin Studio V1 (`admin_studio/`). No VC-05 work, commit, push, or deployment.
**Environment:** Linux x86_64, Node.js `v24.21.0`, Python `3.12.3` (`backend/.venv`), Mozilla Firefox `161.0.1` (no Playwright/Selenium/Chromium installed).
**Storage & DB:** Isolated disposable SQLite DB + isolated temporary `LocalCatalogueObjectStorage` (zero PostgreSQL mutation, zero Cloudflare R2 writes).

---

## 1. Confirmed Defects Found & Fixed in VC-04
1. **Logout CSRF gap (`admin_studio/server.mjs`):** `POST /auth/logout` did not verify `X-CSRF-Token` when a session existed. Fixed to enforce `X-CSRF-Token` (`403` on missing/invalid) and updated `admin_studio/public/app.js` logout handler to send the header.
2. **Base64 upload stack overflow (`admin_studio/public/app.js`):** `btoa(String.fromCharCode(...new Uint8Array(buf)))` throws `RangeError` on images larger than ~64 KB (below the 15 MB limit). Replaced with chunked `bytesToBase64(buf)`.
3. **Category dropdown mismatch (`admin_studio/public/app.js`):** `renderEditor` matched only `primary_subcategory` instead of `(primary_category, primary_subcategory)`. Fixed.
4. **Dead duplicate event listener (`admin_studio/public/app.js`):** Removed copy-paste `data-primary` listener inside `renderDynamic`.
5. **Dashboard subcategory truncation notice (`admin_studio/public/app.js`):** Added `showing ${Math.min(20, total)}` to the table header so operators know it is capped at 20 rows.

---

## 2. Live Runtime Verification Results (`vc04_live_acceptance.py` + `node --check`)
- `node --check admin_studio/server.mjs && node --check admin_studio/public/app.js` → **OK**.
- Live FastAPI + Node.js `admin_studio/server.mjs` proxy acceptance → **`VC04_LIVE_ACCEPTANCE=PASSED`**:
  - **Auth, Session Security & CSRF:** Unauthenticated `/auth/me` and `/api/entries` → `401`; wrong passcode → `401`; valid login → `200`, `HttpOnly; SameSite=Strict` cookie (`fv_admin_sid`), zero secrets (`FANSIVIBE_OPERATOR_API_KEY`, `FANSIVIBE_ADMIN_ACTOR_SECRET`, passcode) in `/`, `/app.js`, `/styles.css`, or `/auth/login` JSON; missing/invalid `X-CSRF-Token` on `POST /api/entries` and `POST /auth/logout` → `403`.
  - **Dashboard & Schema:** `GET /api/meta/schema` and `GET /api/analytics` (`target_final=1000`) → `200`.
  - **All 5 Content Families (`UI-A1`, `UI-B1`, `UI-C1`, `UI-D1`, `UI-E1`):** Create (`201`), edit (`200`), optimistic concurrency conflict (`409`), publish-before-approval gate (`409`), approve (`200`), publish (`200`), unpublish (`200`), archive (`200`).
  - **Media Management:** 1:N PNG upload (`201`), SHA-256 duplicate rejection (`409`), primary promotion (`PATCH .../primary` → `200`), thumbnail proxy (`GET /api/media/{id}/content?variant=thumbnail` → `200`, `image/*`).
  - **Variants, Retailer Offers, Knowledge Mapping, Look Composition:** All 4 sub-surfaces passed (`201`/`200`), including D1 `term-oxford-shirt` search & link and D4 stale-offer exclusion on preview.
  - **Customer Preview, Revisions & Audit:** `GET /api/entries/{id}/preview` returns `demand_signal_available: false` and excludes stale offer; revisions (`>= 3`) and audit events (`>= 10`) attributed to HMAC-verified `founder`.
  - **Workbook Import:** Template download (`200`, valid XLSX `PK` header), dry-run (`200`), confirmed import as drafts (`200`), duplicate re-import (`200`, `counts: {create: 0, update: 0, noop: 1}`).
  - **Logout:** CSRF-protected `POST /auth/logout` → `200`; subsequent `GET /auth/me` → `401`.

---

## 3. Exact 13-Screen Browser Status
| # | Screen | Backend/Proxy Flow | Desktop Browser Screenshot |
|---|---|---|---|
| 1–13 | Dashboard, Library, Editor, Dynamic Fields, Media & Rights, Variants, Offers, Knowledge Mapper, Look Composer, Bulk Import, Review & Publish, Customer Preview, Revisions & Audit | **PASSED** (live Node proxy + FastAPI) | **BLOCKED in sandbox** (no Playwright/Selenium/Chromium; `firefox --headless --screenshot` exited `rc=1`) |

---

## 4. VC-04 Final Verdict & Remaining Blocker
**Status:** **PARTIALLY COMPLETE (Live Proxy/API/Security/Defect-Fix Acceptance PASSED; Desktop Browser Screenshot Walkthrough BLOCKED in Sandbox).**

Exact remaining check to close VC-04 on the Ubuntu host:
1. Launch FastAPI (isolated test DB) and `node admin_studio/server.mjs` per `admin_studio/README.md`.
2. Open `http://127.0.0.1:4173` in a real desktop browser (1280px/1440px), click through all 13 screens, and save screenshots under `docs/architecture/validation_catalogue/admin_studio_acceptance/`.

## 5. Consolidated Host Closure Script (Zero Extra Installs)
- `backend/scripts/vc04_brave_cdp_acceptance.mjs` (syntax-checked via `node --check`) — drives existing host Brave (`/usr/bin/brave-browser-stable`) over native Node v24 WebSocket CDP across all 13 screens, `1280×800` & `1440×900` overflow checks, >64 KB PNG upload, thumbnail `naturalWidth > 0`, reload persistence, workbook dry-run, logout, and zero console/page errors.
- `backend/scripts/vc03_vc04_host_closure.sh` (syntax-checked via `bash -n`) — single Ubuntu host command running (1) VC-03 live R2 HTTP/restart check (guards against any still-running PID), (2) read-only fresh-schema checks on `fansivibe_vc03_fresh_test`, and (3) `vc04_brave_cdp_acceptance.mjs`, saving output to `docs/architecture/validation_catalogue/admin_studio_acceptance/host_closure_summary.txt`.

## 6. Brave CDP Failure Root Cause & Fix (2026-12-29)
- **Failure:** `TypeError: Cannot read properties of null (reading 'click')` at `vc04_brave_cdp_acceptance.mjs:351` (`nav("library")`).
- **Root cause (test harness timing, NOT an Admin Studio defect):** `<nav id="nav-list"></nav>` is statically present in `index.html`, so `cdp.waitFor("#nav-list")` resolved immediately after `Page.reload()` before `app.js`'s async bootstrap (`fetch("/auth/me")` → `api("/meta/schema")` → `renderNav()`) populated the `<button data-screen="library">` elements.
- **Fix applied (`backend/scripts/vc04_brave_cdp_acceptance.mjs`):**
  - `nav(screenId)` now waits for `[data-screen="${screenId}"]:not([disabled])` before clicking.
  - Post-reload and post-login waits check both `#app-shell:not(.hidden)` and the target `[data-screen=...]` button; clicking `[data-open]` waits for `#entry-form`.
  - Added failure diagnostics capturing `currentScreen`, `url`, `viewTitle`, `loginVisible`/`shellVisible`, `navButtons`, `#content-area` text snippet, console/page errors, and `99_failure_diagnostic.png` without suppressing errors.
- **VC-04-only host command:** `node backend/scripts/vc04_brave_cdp_acceptance.mjs`


## 7. Final Host Brave CDP Acceptance — VC-04 **COMPLETE** (2026-12-29)

- **Status:** **PASSED**
- **Browser:** `/usr/bin/brave-browser-stable`
- **Screens covered:** All **13 Admin Studio screens** (**15 screenshots** saved under `docs/architecture/validation_catalogue/admin_studio_acceptance/`).
- **Large PNG upload:** **`97,453 bytes`** (proves chunked `bytesToBase64()` fix in real browser).
- **Media preview:** `complete=true`, `naturalWidth=180`.
- **Console errors:** `0` | **Page errors:** `0`.
- **Desktop resolutions checked:** `1440×900` and `1280×800`.
- **Shutdown handling fix:** Added explicit `SIGTERM`/`SIGKILL` cleanup + `stdio` detach + `process.exit(0)` in `backend/scripts/vc04_brave_cdp_acceptance.mjs` so the script exits promptly after printing `PASSED` without hanging or touching unrelated processes.
- **Final VC-04 Verdict:** **COMPLETE** within its verified private Admin Studio scope.
