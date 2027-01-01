# AFC — Assisted Amazon Product Acquisition Acceptance Report (`B0DP7PQX5Y` — Lymio Polo T-Shirt)

**Date:** 2026-12-31  
**Verdict:** **`IMPLEMENTATION & PIPELINE PASS (61/61)` · `ISOLATED PREVIEW VERIFIED` · `HOST BROWSER SCREENSHOTS & LIVE DB PAUSE PENDING`**  
**Scope:** Temporary founder-assisted Amazon India acquisition inside the existing AFC + Collection Center + Combined Content Studio → Products. Autonomous architecture preserved for future Creators API activation.  
**Zero Wikimedia collection · Zero scraping · Zero automated SiteStripe · Zero paid APIs · Zero auto-publish · Zero new migrations · Zero Git commits/pushes.**

---

## 1. Implementation Summary (Existing Components Reused)
- **Deterministic raw-text parser & conflict detector:** Added `parse_amazon_product_text()` inside existing [acquisition_service.py](file:///home/tony/projects/fansivibe_v1_backup/backend/app/application/acquisition_service.py). Parses single pasted Amazon text blocks into canonical identity, classification (`VC02_CATEGORY_INVENTORY.csv`), fashion attributes, commercial metadata, and `about_this_item` bullets without inventing missing values.
- **Governed draft persistence & duplicate ASIN guard:** Extended existing `prepare_assisted_amazon_draft()` (`acquisition_service.py`) and `POST /assisted-amazon-draft` (`admin_catalogue.py`) with optional `raw_product_text`, `observed_at`, `source_permission_note`, `intended_use`, `persist_draft`, and `storage_authorized`.
  - When `persist_draft=true` and `storage_authorized=false`, blocks DB write and returns `preview_only_storage_permission_required` with an explicit `storage_blocker`.
  - When `storage_authorized=true`, reuses canonical `collection_code = AMZ-{ASIN}`; submitting the same ASIN again reuses the existing draft (`existing_reused`) and appends a timestamped observation to `extension_payload.source_observations`.
- **Fashion intelligence enrichment:** Extended existing [catalogue_intelligence.py](file:///home/tony/projects/fansivibe_v1_backup/backend/app/application/catalogue_intelligence.py) with `beige` color compatibility, `t_shirts_and_polos` compatibility rules, `material` in expected unknown-attribute tracking, and `source_conflicts` propagation.
- **Combined Content Studio UI (`admin_studio/public/app.js`):**
  - Collection Center → **Single Product** now provides one large pasted-text input (`#cc-raw-text`), observation date, intended use, permission note, storage permission confirmation checkbox, optional screenshot/image + rights ref, optional SiteStripe short link, and single **Process Product** button.
  - Products editor now displays an explicit **`Missing product image`** warning when no authorized images exist, plus read-only **Quality Conflicts**, **Source Provenance**, and `mpn_hint_note` inside section `06 — FASHION INTELLIGENCE`.

---

## 2. First Genuine Product Acceptance Case (`B0DP7PQX5Y` — Lymio)
- **Source URL:** `https://www.amazon.in/dp/B0DP7PQX5Y`
- **ASIN:** `B0DP7PQX5Y` · **Canonical `collection_code`:** `AMZ-B0DP7PQX5Y`
- **Draft action:** `preview_only_storage_permission_required` (isolated preview — no DB write without explicit `storage_authorized=true`)
- **Classification:** `Clothing` → `T-shirts and polos` (`Men`, `Polo Shirt`, `Adult`)
- **Extracted source facts (`founder_supplied_unverified`, `independently_verified_against_amazon: false`):**
  - Brand: `Lymio` · Manufacturer: `J B Fashion, J B fashion_Surat-395004` · Model/Style: `POLO 40 to 43` · MPN: `Polo-43-Chiku-M` · Country of origin: `India`
  - Color: `Beige` · Fit: `Regular Fit` · Neck: `Collared Neck` · Collar: `Polo Collar` · Sleeve: `Half Sleeve` · Pattern: `Solid` · Closure: `Button` · Cuff: `No Cuff` · Season: `All` · Occasion: `Casual`
  - Weight: `300 g` · Dimensions: `28 x 24 x 1 centimeters` · Net quantity: `1 Count` · Unit count: `1 Count` · Number of items: `1`
  - Best sellers rank: `385 in Clothing & Accessories`, `9 in Men's Polos`
  - Customer rating: `3.6` · Review count: `2031`
- **Missing fields (kept `null` — never invented):** `material`, `price`, `mrp`, `availability`, `size` (`confirmed_variants=[]`).
- **MPN non-inference note:** *"Size not confirmed; do not infer size solely from manufacturer part number 'Polo-43-Chiku-M'."*
- **Quality conflict flagged:** **`QUANTITY_CONFLICT`** — `Pack of 2` vs `net_quantity=1 Count, unit_count=1 Count, number_of_items=1`.
- **Image status:** **`MISSING_PRODUCT_IMAGE`** (no unauthorized image stored or substituted).
- **Affiliate status:** **`MISSING_TRACKING_ID_CONFIG`** (`customer_buy_url: null`, `auto_publish_allowed: false`, `price_history_allowed: false`).
- **Hard compliance blockers:** `["MISSING_VISUAL_RIGHTS", "MISSING_TRACKING_ID_CONFIG", "AD_SPACE_NOT_AUTHORIZED"]`.
- **M3 knowledge refs (authoritative, read-only):** `["term-beige", "term-classic", "term-regular-fit", "term-relaxed-fit"]`.
- **Derived fashion intelligence (kept separate from source facts; `fit_guarantee: false`, `personal_recommendation: false`):**
  - Style: `casual`, `smart-casual` · Occasion: `casual`, `weekend outing`, `smart-casual outing` · Formality: `casual_to_smart_casual`
  - Season: `all_season`, `summer`, `spring` · Layering: `under unstructured blazer`, `under lightweight overshirt`, `standalone`
  - Compatible colors: `navy`, `olive`, `charcoal`, `white`, `black`, `brown`, `indigo`
  - Pair with: `navy chinos`, `olive chinos`, `charcoal trousers`, `dark indigo jeans`
  - Footwear: `white low-top sneakers`, `navy canvas sneakers`, `suede loafers`
  - Accessories: `minimal watch`, `leather or woven belt`, `wayfarer sunglasses`

---

## 3. Live Host Verification & Confirmed UI Defects Fixed
- **Environment verified (read-only):**
  - Database: `fansivibe_catalogue_dev` (`fansivibe_catalogue_app`, `127.0.0.1:55433`, revision **`0055_acquisition_orchestration`**)
  - Existing users: **`4`** · Wikimedia entries preserved & isolated: **`132`** (`B: 102`, `C: 23`, `D: 7`, **`0` published**) · `products`: **`0`**
  - Private R2: `fansivibe-media-dev` (`MEDIA_STORAGE_PROVIDER=r2`, keys set)
  - Amazon config: `AMAZON_ASSOCIATE_TAG` unset, `AMAZON_PAAPI_ACCESS_KEY` unset, `AMAZON_MOBILE_APP_APPROVED=false`
- **Wikimedia campaign paused via governed service:** `pause_campaign(db, UUID("958c2441-2337-4094-bacf-e56082e08d25"))` → `FANSIVIBE-INITIAL-100` status **`paused`**. Zero data/R2 deleted.
- **Backend & Studio restarted via configured launcher:** `EXPECTED_ALEMBIC_VERSION=0055_acquisition_orchestration bash backend/scripts/start_admin_studio.sh` → FastAPI (`127.0.0.1:8000/health -> 200`) & Private Admin Studio (`127.0.0.1:4173/auth/me -> 401`).
- **Two confirmed UI defects caught by live Brave 158 CDP & fixed in `admin_studio/public/app.js`:**
  1. **`Open in Product Studio (Draft)` crashed with `Uncaught (in promise)`** because it called non-existent `openNewEditor("A")` / `openEditor()` and mutated `state.editor`. Replaced with existing `openStudio("product", ...)` (`state.studio`).
  2. **Checkboxes (`#cc-persist`, `#cc-confirm`) misaligned** by global `input { width: 100%; }`. Applied `class="check"` + `style="width:auto;"`.
- **Real Brave 158 CDP acceptance (`LYMIO_LIVE_CDP_PASSED=true`, `CONSOLE_ERRORS=[]`, `PAGE_ERRORS=[]`):**
  - `docs/architecture/autonomous_collector/afc_lymio_live_acceptance/01_collection_center_input.png`
  - `docs/architecture/autonomous_collector/afc_lymio_live_acceptance/02_lymio_processed_result.png`
  - `docs/architecture/autonomous_collector/afc_lymio_live_acceptance/03_products_detail_preview.png`
  - `docs/architecture/autonomous_collector/afc_lymio_live_acceptance/04_products_fashion_intelligence.png`
- **Disposable PG16 fixture persistence & duplicate-ASIN test (clearly separated from genuine Lymio persistence):**
  - `fansivibe_lymio_dup_test` (cloned schema, dropped cleanly) → **`FIXTURE_PERSIST_AND_DEDUP=PASSED observations= 2`**.
  - Verified: `storage_authorized=false` blocks DB write (`0` rows), unverified image rejected (`MISSING_PRODUCT_IMAGE`), unverified short link blocked (`customer_buy_url=None`), first authorized fixture save creates `AMZ-B0FIXT0001` (`1` row), duplicate ASIN reuses existing ID and appends observation (`2` observations, still `1` row, `not_published`).
- **Checks & tests executed:**
  - `py_compile` → **PASS**
  - `node --check admin_studio/public/app.js` → **`APP_JS_OK`**
  - `pytest backend/tests/test_afc*.py backend/tests/test_amazon_product_adapter.py backend/tests/test_vc07b1_combined_studio.py -q` → **`61 passed, 13 skipped, 1 warning in 7.04s`**

### Remaining Founder Actions
1. Review the live Lymio `B0DP7PQX5Y` preview in Studio (`http://127.0.0.1:4173` → **Advanced Management → Collection Center → Single Product**).
2. Explicitly confirm source storage permission (check the storage-permission box) if you want `AMZ-B0DP7PQX5Y` persisted as an internal draft in `fansivibe_catalogue_dev` (still unpublished).
3. Enroll official Amazon India Creators API / PA-API credentials + written mobile app approval before autonomous collection or customer publication.
4. Confirm whether to add **Sweaters** and **Wallets** to `VC02_CATEGORY_INVENTORY.csv`.
5. **STOP** before starting the 10-product pilot until founder approves.
