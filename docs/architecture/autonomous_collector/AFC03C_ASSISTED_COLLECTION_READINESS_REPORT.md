# AFC-03C — Real Amazon Assisted Collection Readiness Report

**Date:** 2026-12-31  
**Gate Verdict:** **`SOFTWARE READY (WITH 4 TARGETED COMPLIANCE GAPS)` · `SIMULATED ACCEPTANCE: PASS` · `REAL-WORLD ACCEPTANCE: NOT STARTED (STOPPED AT FIRST REAL PRODUCT GATE)`**

> Do **not** mark **AFC-03**, **AFC-04**, or **AFC-05** as operationally complete without real-world evidence. Zero migrations, zero persistent DB writes, zero live R2 writes, zero unauthorized scraping, zero artificial affiliate clicks, zero new model downloads, zero auto-publication, zero Git commits/pushes. **`AFC-06` NOT STARTED.**

---

## 1. Readiness Distinction (Software vs Simulated vs Real-World)

| Layer | Software Readiness | Simulated Acceptance | Real-World Acceptance |
|---|---|---|---|
| **AFC-02 Collection Planner** | `READY` | `PASS` | `PENDING` (assisted mode active) |
| **AFC-03 Product Discovery** | `READY` (multi-retailer) | `PASS` (fail-closed) | **`BLOCKED`** (zero-API Amazon discovery prohibited) |
| **AFC-03A Manual Amazon Verification (`affiliate_verification.py` + `catalogue_service.py` + `admin_catalogue.py` + Studio `05 — COMMERCE`)** | `READY` (needs 4 gaps below closed before live publish) | `PASS` (PG16 + Brave CDP in AFC-03A.1/03A.2) | **`NOT STARTED`** (awaits 1 real product + Short Link) |
| **AFC-03D SiteStripe Short Link Controller** | `DESIGNED` (unattended blocked) | `PASS` (DOM simulation harness) | **`BLOCKED`** (unattended prohibited; manual fallback active) |
| **AFC-04 Acquisition & Local Vision (`screenshot_product_extractor.py`)** | `READY` (`qwen3-vl:4b-instruct` present on host) | `PASS` (synthetic OCR 9/9) | **`NOT STARTED`** (awaits real product screenshot) |
| **AFC-05 Visual Engine (`visual_acquisition.py`)** | `READY` (rights gate enforced) | `PASS` (local storage + dedup) | **`NOT STARTED`** (awaits owned/licensed image; zero R2 writes) |

---

## 2. Host Verification & Backup Executed

- **Durable backup outside `/tmp`:** `/home/tony/.gemini/antigravity-cli/brain/6ec21c09-b43f-4137-9f19-3589687cdf65/scratch/afc03c_backup_20261231/` (`SHA256SUMS.txt` — `CURRENT_STATE.md`, `DECISIONS.md`, `git_head.txt`, `afc_docs_and_services.tar.gz` all **`OK`**). *(Note: `/home/tony/fansivibe_backups` returned `Read-only file system` inside the sandbox.)*
- **Host Ollama check (`ollama list`):** **`VERIFIED ON HOST`**
  - `qwen3-vl:4b-instruct` (`ee4b975b58c1`, `3.3 GB`, already installed — **zero new model downloads**).
  - Guardrails confirmed in [screenshot_product_extractor.py](file:///home/tony/projects/fansivibe_v1_backup/backend/app/ai/screenshot_product_extractor.py): sequential single-image processing, `num_ctx=4096`, `num_predict=512`, `temperature=0.0`, `MAX_SCREENSHOT_BYTES=10MB`.
- **Regression suite:** `backend/.venv/bin/pytest backend/tests/test_afc02_collection_planner.py backend/tests/test_afc03_product_discovery.py backend/tests/test_afc03a_amazon_affiliate.py backend/tests/test_afc04_product_acquisition.py backend/tests/test_afc05_visual_acquisition.py -q` → **`36 passed in 2.62s`**.
- **Flutter app restriction audit (`newproject/flutter_application_1/lib/`):** **`0` matches** for `WebView` / `webview`, `price_history` / `priceHistory`, `price_alert` / `priceAlert`.

---

## 3. Code Audit: 4 Concrete Compliance & Implementation Gaps Found

| # | Gap | Exact Location | Risk & Required Minimal Fix |
|---|---|---|---|
| **1** | **`OfferPriceHistory` written unconditionally for Amazon offers** | [catalogue_service.py](file:///home/tony/projects/fansivibe_v1_backup/backend/app/application/catalogue_service.py#L943), [repositories.py](file:///home/tony/projects/fansivibe_v1_backup/backend/app/infrastructure/db/repositories.py#L2980) & [L3011](file:///home/tony/projects/fansivibe_v1_backup/backend/app/infrastructure/db/repositories.py#L3011) | **High compliance risk.** Amazon Associates & Mobile Application Policy prohibit price history/tracking for Amazon offers. Skip `OfferPriceHistory` inserts when `slug in ("amazon_in", "amazon")` or `is_amazon_url(product_url)`; keep price history intact for non-Amazon retailers. |
| **2** | **`fansivibestor-21` not configured server-side** | [admin_catalogue.py](file:///home/tony/projects/fansivibe_v1_backup/backend/app/api/routers/admin_catalogue.py#L649), [catalogue_service.py](file:///home/tony/projects/fansivibe_v1_backup/backend/app/application/catalogue_service.py#L966), [test_afc03a_amazon_affiliate.py](file:///home/tony/projects/fansivibe_v1_backup/backend/tests/test_afc03a_amazon_affiliate.py#L11) | Caller supplies `expected_tag` (defaults to `None`); `fansivibestor-21` does not appear anywhere in `backend/app/` or `admin_studio/`. Configure server-side `expected_tag = "fansivibestor-21"` (fail-closed on mismatch or missing tag) once founder confirms channel approval. |
| **3** | **No mobile app channel approval gate** | [affiliate_verification.py](file:///home/tony/projects/fansivibe_v1_backup/backend/app/domain/services/affiliate_verification.py), [catalogue_service.py](file:///home/tony/projects/fansivibe_v1_backup/backend/app/application/catalogue_service.py#L259-L286) | Publication currently allows Amazon offers when `founder_confirmed=True`. Add an explicit `amazon_mobile_app_approved` config flag (default `False`) so customer publication stays blocked until Amazon Associates approves the mobile app channel. |
| **4** | **Short-link destination trust boundary** | [affiliate_verification.py](file:///home/tony/projects/fansivibe_v1_backup/backend/app/domain/services/affiliate_verification.py#L77-L98) | `expanded_destination_url` is caller-supplied and does **not** independently prove where `https://amzn.to/...` resolves. Automated HTTP expansion is **not permitted** (artificial-click risk). Fail closed unless authorized verification exists (Creators API) or record explicit founder-attested capture metadata (`link_generation_method`, `verified_at`, `evidence_ref`). |

*(Minor UX gap: AFC-04 screenshot OCR and AFC-05 visual acquisition are standalone tested modules; `05 — COMMERCE` does not yet bundle all 6 assisted inputs in a single form. Reuse existing services — do **not** build a duplicate engine.)*

---

## 4. Amazon-Specific Restrictions Audit Summary

| Restriction | Codebase Status | Required Guard |
|---|---|---|
| **Price history / tracking / alerts** | Backend writes `OfferPriceHistory` unconditionally (**Gap #1**); Flutter UI has **0** price-history/alert screens | Exclude Amazon offers from `OfferPriceHistory` writes; preserve for non-Amazon retailers |
| **Amazon image storage / R2 rehosting** | `visual_acquisition.py` enforces `validate_visual_rights()` + `allow_r2_upload` | Never upload Amazon product images or cropped screenshots to R2; use owned/licensed photos only |
| **WebView / Amazon app emulation** | Flutter app has **0** `WebView` references | Open verified `buy_url` (`https://amzn.to/...`) externally only |
| **Affiliate disclosure** | Documented in AFC-03B/03D | Ensure *"As an Amazon Associate, I earn from qualifying purchases."* appears near customer-facing Amazon links |
| **Customer-facing link format** | `catalogue_service.py` + Flutter `unified_catalogue_client.dart` use backend-gated `buy_url` | Always use verified Amazon-generated Short Link (`amzn.to`/`amzn.in`); keep expanded destination internal |

---

## 5. Single-Product Assisted Collection Workflow (Reusing Existing Services)

Accepts exactly 6 inputs without creating any duplicate engine:
1. **Original Amazon product URL** (`https://www.amazon.in/dp/<ASIN>`)
2. **Verified ASIN** (10-char uppercase, matched against product URL and selected variant)
3. **Permitted product information** (founder-verified descriptors entered in existing `DEC-082` Studio `01 — IDENTITY`..`04 — ATTRIBUTES`)
4. **Permitted screenshot evidence** *(optional)* — processed sequentially by existing `screenshot_product_extractor.py` (`qwen3-vl:4b-instruct`, `num_ctx=4096`, `num_predict=512`, `internal_evidence_only`, `unverified_ocr`)
5. **Owned or licensed product images** — processed by existing `visual_acquisition.py` (`approved_for_public` + non-empty `rights_evidence_ref`; never Amazon images; local only until R2 authorized)
6. **Amazon-generated SiteStripe Short Link** (`https://amzn.to/...` or `https://amzn.in/...`) — entered in existing Studio `05 — COMMERCE` → verified via `POST /entries/{entry_id}/offers/{offer_id}/verify-amazon` → `affiliate_verification.py` (keeps `auto_publish=false` until mobile app channel approval is confirmed)

---

## 6. Exact Founder Instructions for First Real Product Acceptance Gate

1. **Pre-check (isolated environment only):** Do **not** write to `fansivibe_catalogue_dev` or live R2. Use a disposable PostgreSQL 16 DB cloned from schema `0054` (same pattern as [afc03a2_amazon_cdp.mjs](file:///home/tony/projects/fansivibe_v1_backup/backend/scripts/afc03a2_amazon_cdp.mjs)) or Combined Content Studio pilot draft mode.
2. **Confirm Tracking ID & Channel Approval:** Confirm in Amazon Associates Central whether **`fansivibestor-21`** is approved for the intended promotional channel, and initiate separate **Mobile Application Policy** approval before enabling customer publication.
3. **Pick 1 real Amazon India product** (e.g., Men's Oxford shirt, INR 500–1,500) in your normal browser:
   - Copy the canonical `https://www.amazon.in/dp/<ASIN>` URL and note the exact 10-char **ASIN** / variant.
   - Click SiteStripe **Get Link → Short Link** and copy the generated `https://amzn.to/...` link.
   - Optionally capture **1 product screenshot** for local `qwen3-vl:4b-instruct` draft extraction (`internal_evidence_only`).
   - Provide **1 owned or licensed product image** (never download/rehost an Amazon image).
4. **Provide those 6 inputs** for the first real single-product acceptance run. Keep publication **`BLOCKED`** until Gaps #1–#4 above are resolved and mobile app channel approval is confirmed.
