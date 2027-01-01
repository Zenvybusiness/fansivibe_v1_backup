# AFC — Amazon India Men's Fashion Product Collection Scope Correction

**Date:** 2026-12-31  
**Status:** **`SCOPE CORRECTED` · `WIKIMEDIA PAUSED IN CODE (HOST DB PAUSE PENDING)` · `AUTONOMOUS AMAZON ACQUISITION BLOCKED (MISSING CREDENTIALS)`**  
**Supersedes:** Previous Wikimedia reference collection objective and clothing-only correction.  
**Zero unauthorized scraping · Zero auto-publish · Zero destructive DB/R2 ops · Zero new migrations · Zero Git commits/pushes.**

---

## 1. Objective & Wikimedia Isolation
- **New AFC objective:** Exclusively **Amazon India (`amazon.in`) men's fashion products** in three categories:
  1. **Clothing**
  2. **Sneakers**
  3. **Accessories**
- **Target surface:** Existing **Combined Content Studio → Products** (`content_family = "A"`), supplying genuine shopping products to **Discover** and **AI Stylist**.
- **Code changes applied (existing modules preserved):**
  - `backend/app/application/orchestration_service.py`: `create_campaign()` now places any new `wikimedia_commons` campaign directly into `paused` status (preserving existing modules and data).
  - `backend/app/api/routers/admin_catalogue.py`: `POST /campaigns` no longer auto-enqueues `wikimedia_commons` discovery jobs unless `auto_enqueue` is explicitly `true`.
  - `admin_studio/public/app.js`: `#cmp-src` now labels `wikimedia_commons` as `paused — isolated reference` and adds `amazon_in (PA-API / Creators API — awaiting auth)`.
- **Persistent DB pause still required on host:** `127.0.0.1:5432` was unreachable and `/var/run/docker.sock` is not mounted in this sandbox. On the host with `fansivibe_catalogue_dev` running, pause existing campaign `FANSIVIBE-INITIAL-100` (`958c2441-2337-4094-bacf-e56082e08d25`) via `POST /campaigns/958c2441-2337-4094-bacf-e56082e08d25/pause` (preserves all **132** entries and **189.2 MB** R2 assets; **0** published; excluded from Amazon product targets).
- **Explicitly excluded from this campaign:** Hairstyles, beards, grooming, complete outfit photographs, style guides, trends, women's products, and unrelated reference images.

---

## 2. Existing Architecture Reused (No Parallel System)
- **Orchestration & campaigns:** `backend/app/application/orchestration_service.py` (`acquisition_campaigns`, `acquisition_jobs`, `FOR UPDATE SKIP LOCKED`, fencing, `mode_2` only).
- **Amazon adapter (API-based, fail-closed):** `backend/app/infrastructure/external/amazon_source.py` (`AmazonProductAdapter` supporting PA-API 5.0 SigV4 `SearchItems` and Rainforest API proxy).
- **Assisted Amazon acquisition & batch intake:** `backend/app/application/acquisition_service.py` (`prepare_assisted_amazon_draft`, `process_assisted_amazon_batch`).
- **Source registry:** `backend/app/domain/services/source_acquisition.py` (`SOURCE_REGISTRY["amazon_in"]`, `validate_safe_url`).
- **Affiliate & compliance gate:** `backend/app/domain/services/affiliate_verification.py` (ASIN extraction, `is_amazon_retailer`, `OfferPriceHistory` skip guard, server-side tracking tag check, `AMAZON_MOBILE_APP_APPROVED` gate, short-link verification level).
- **Identity, variants, offers, media & provenance:** `catalogue_service.py`, `repositories.py`, `models.py`, PostgreSQL, private R2 (`production_visual_asset_storage.py` — **not** used to rehost restricted Amazon images).
- **Intelligence (M3/M4/M5):** `catalogue_intelligence.py` (`enrich_product_fashion_intelligence`, `assess_product_quality_and_content`, `load_knowledge_eligibility_index`).
- **UI surfaces:** `admin_studio/public/app.js` (Combined Content Studio → Products & Collection Center), Discover, AI Stylist.

---

## 3. Actual Amazon India Acquisition Capability Audit
| Check | Actual Observed State | Impact |
|---|---|---|
| `backend/.env` env vars | Only `DATABASE_URL` and `R2_*` are set. **Zero** `AMAZON_*`, `PAAPI_*`, or `RAINFOREST_*` keys exist. | `AmazonProductAdapter.has_credentials == False`; fails closed with `SourceAuthError`. |
| `get_settings()` | `amazon_associate_tag=None`, `amazon_mobile_app_approved=False`, `amazon_mobile_app_approval_evidence_ref=None`, `amazon_paapi_access_key=None`, `amazon_paapi_secret_key=None`, `rainforest_api_key=None`, `amazon_paapi_region="eu-west-1"`. | Cannot verify affiliate tags, call PA-API/Creators API, or approve customer-facing Amazon offers. |
| `SOURCE_REGISTRY["amazon_in"]` | `authorized=False`, `status="BLOCKED_AUTH"`, `rate_limit_rpm=0`. | Blocked from unauthorized autonomous discovery. |
| Prior Associates account | SiteStripe screenshot in AFC-03C.3 visually confirmed Store/Tracking ID **`fansivibestor-21`** and Short Link enabled. | Account alone does **not** grant API access, scraping permission, R2 image storage rights, permanent price history storage, or mobile app approval. |
| **Autonomous acquisition verdict** | **`BLOCKED`** | Cannot discover or retrieve 10 genuine Amazon India products autonomously without official API credentials. |
| **Assisted acquisition verdict** | **`READY (INTERNAL DRAFTS ONLY)`** | Reuses `prepare_assisted_amazon_draft()` / `process_assisted_amazon_batch()` with founder-supplied URLs + SiteStripe links + optional local `qwen3-vl:4b-instruct` OCR (`unverified_ocr`). |
| **Customer publication verdict** | **`BLOCKED`** | Requires `AMAZON_MOBILE_APP_APPROVED=true` + evidence ref, independent short-link verification (Creators API), permitted image rights, and founder review. |

### Exact Founder Actions Required to Unblock
1. **Unblock autonomous product discovery & retrieval:** Qualify for and enroll **Amazon India Creators API / PA-API 5.0** (existing repo docs note **10 qualifying sales / 30 days** for Creators API), then provide in `backend/.env` (never committed):
   - `AMAZON_ASSOCIATE_TAG=fansivibestor-21`
   - `AMAZON_PAAPI_ACCESS_KEY=<key>`
   - `AMAZON_PAAPI_SECRET_KEY=<secret>`
   - `AMAZON_PAAPI_REGION=<region>`
   *(Or explicitly authorize an approved commercial API/feed contract — do not use unauthorized scraping.)*
2. **Unblock mobile customer display:** Obtain written **Amazon Associates mobile application approval** and configure:
   - `AMAZON_MOBILE_APP_APPROVED=true`
   - `AMAZON_MOBILE_APP_APPROVAL_EVIDENCE_REF=<approval_doc_ref>`
3. **Pause existing Wikimedia campaign on host PG16:** Call `POST /campaigns/958c2441-2337-4094-bacf-e56082e08d25/pause` (no deletion).

---

## 4. Canonical Taxonomy Mapping Audit (`VC02_CATEGORY_INVENTORY.csv`)
Existing `VC02_CATEGORY_INVENTORY.csv` was audited **before** modifying anything:

| Scope Category | Requested Items | Canonical Pair in `VC02_CATEGORY_INVENTORY.csv` | Status / Gap |
|---|---|---|---|
| **Clothing** | Shirts | `Clothing / Shirts` (`FV-CLO-SH`) | Mapped |
| **Clothing** | T-shirts, polo shirts | `Clothing / T-shirts and polos` (`FV-CLO-TP`) | Mapped |
| **Clothing** | Jeans | `Clothing / Jeans` (`FV-CLO-JN`) | Mapped |
| **Clothing** | Trousers, chinos, cargo pants | `Clothing / Trousers and chinos` (`FV-CLO-TR`) | Mapped (notes cover chinos, trousers, cargos) |
| **Clothing** | Jackets, blazers | `Clothing / Jackets and blazers` (`FV-CLO-JK`) | Mapped |
| **Clothing** | Hoodies, sweatshirts | `Clothing / Hoodies and sweatshirts` (`FV-CLO-HS`) | Mapped |
| **Clothing** | **Sweaters** | *(no dedicated row; light knit overlap in `Hoodies and sweatshirts`)* | **Taxonomy gap** — decide whether to add `Sweaters and knitwear` or map into `FV-CLO-HS` |
| **Clothing** | Men's ethnic wear | `Clothing / Indian and ethnic wear` (`FV-CLO-ET`) | Mapped |
| **Sneakers** | Casual, lifestyle, low-top, high-top, retro sneakers | `Footwear / Sneakers` (`FV-FTW-SN`) | Mapped as subcategory; silhouette types belong in attributes/tags |
| **Accessories** | Watches | `Accessories / Watches` (`FV-ACC-WT`) | Mapped |
| **Accessories** | Sunglasses | `Accessories / Eyewear` (`FV-ACC-EW`) | Mapped (scope excludes optical frames) |
| **Accessories** | Belts | `Accessories / Belts` (`FV-ACC-BL`) | Mapped |
| **Accessories** | **Wallets** | *(not present in any subcategory or notes)* | **Taxonomy gap** — add `Wallets` (or expand `Caps and other accessories` notes) before ingestion |
| **Accessories** | Bracelets, chains, rings | `Accessories / Jewellery` (`FV-ACC-JW`) | Mapped |
| **Accessories** | Caps, ties | `Accessories / Caps and other accessories` (`FV-ACC-OT`) | Mapped |
| **Accessories** | Bags | `Accessories / Bags` (`FV-ACC-BG`) | Mapped |

### Confirmed Adapter Code Gap (`amazon_source.py`)
`AmazonProductAdapter._parse_paapi_item()` and `_parse_rainforest_item()` currently emit non-canonical category strings (`tops/shirts`, `outerwear/jackets`, `footwear/shoes`, `bottoms/pants`, `accessories/accessories`) that do **not** match `valid_category_pairs()` in `catalogue_contract.py`. Fix that mapping when live Amazon API credentials are wired and tested.

---

## 5. Existing Products Interface Check (`admin_studio/public/app.js`)
Combined Content Studio → **Products** (`content_family = "A"`) already includes sections for:
- `01` Identity & classification (title, brand, category, subcategory)
- `02` Media & rights/provenance (primary + additional images, permission evidence, provider, license, attribution)
- `03` Structured specifications (from `VC02_FIELD_DICTIONARY.csv`)
- `04` Variants (color, size, SKU)
- `05` Commerce (retailer, INR price, HTTPS link, Amazon manual affiliate verification, variant link, availability, verified date)
- `06` Fashion Intelligence (suitability, guidance, read-only M3 refs, compliance blockers, missing fields, `Fit guarantee: false`, `Personal recommendation: false`)

*Note:* Amazon images must follow official API URL/hotlink policy (never rehost restricted Amazon listing images to R2), and `OfferPriceHistory` writes are already disabled for Amazon retailers (`is_amazon_retailer()`).

---

## 6. First Pilot (10 Products) & Proposed 100-Product Campaign
- **Pilot collected in this turn:** **`0` genuine Amazon India products** (autonomous API credentials missing; zero synthetic fixtures or Wikimedia refs counted).
- **10-product pilot target (once authorized Amazon acquisition is enabled):** `6` Clothing · `2` Sneakers · `2` Accessories (`mode_2` drafts → founder review).
- **Proposed 100-product campaign (DO NOT execute until pilot accepted & founder approves):** `60` Clothing · `20` Sneakers · `20` Accessories (`mode_2`, budget-configured, category-balanced).

---

## 7. Verification Run
- `backend/.venv/bin/python -m py_compile backend/app/application/orchestration_service.py backend/app/api/routers/admin_catalogue.py` → **PASS**
- `node --check admin_studio/public/app.js` → **PASS**
- `backend/.venv/bin/pytest backend/tests/test_afc*.py backend/tests/test_amazon_product_adapter.py backend/tests/test_vc07b1_combined_studio.py -q` → **`59 passed, 13 skipped, 1 warning in 6.28s`**
