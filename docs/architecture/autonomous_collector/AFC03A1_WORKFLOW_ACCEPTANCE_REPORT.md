# AFC-03A.1 — Complete Manual Amazon Affiliate Workflow Acceptance Report

**Date:** 2026-12-30  
**Status:** **`COMPLETE (IMPLEMENTATION + PG16 + BRAVE CDP + FLUTTER FIX) — LIVE ACCOUNT & ADMITAD ENROLLMENT PENDING`**  
*(Zero migrations, zero persistent DB writes, zero live R2 writes, zero AFC-06 work, zero commits/pushes.)*

## 1. Production Call Sites Wired (Zero Duplicate Services)
| Production Layer | File & Function | Wired Behavior |
|---|---|---|
| **Domain rules** | [affiliate_verification.py](file:///home/tony/projects/fansivibe_v1_backup/backend/app/domain/services/affiliate_verification.py) | `verify_amazon_affiliate_link()`, `filter_customer_eligible_offers()`, `is_amazon_url()` |
| **Serialization gate** | [catalogue_service.py](file:///home/tony/projects/fansivibe_v1_backup/backend/app/application/catalogue_service.py) `_serialize_offer()` + `serialize_entry_detail()` | Computes `affiliate_verification_status`, `customer_eligible`, `buy_url` (never leaks unverified Amazon link); excludes ineligible offers when `customer_view=True`; invalidates automatically if `product_url`, `affiliate_url`, or `variant_id` changes |
| **Publish gate** | [catalogue_service.py](file:///home/tony/projects/fansivibe_v1_backup/backend/app/application/catalogue_service.py) `validate_entry_payload(..., for_publish=True)` | Blocks commercial publish when zero eligible offers remain (sole unverified Amazon); allows publish when valid non-Amazon offer exists |
| **Server-side save & audit** | [catalogue_service.py](file:///home/tony/projects/fansivibe_v1_backup/backend/app/application/catalogue_service.py) `verify_and_save_amazon_offer()` | Validates server-side (`422` on mismatch/short link/unconfirmed), persists `offer.affiliate_url` + `entry.extension_payload["amazon_affiliate_verifications"]` + `CatalogueAuditEvent` (`verify_amazon_affiliate`) |
| **Admin API** | [admin_catalogue.py](file:///home/tony/projects/fansivibe_v1_backup/backend/app/api/routers/admin_catalogue.py) `POST /entries/{entry_id}/offers/{offer_id}/verify-amazon` | Auth + CSRF protected; proxied automatically via `admin_studio/server.mjs` |
| **Content Studio UI (`DEC-082`)** | [app.js](file:///home/tony/projects/fansivibe_v1_backup/admin_studio/public/app.js) (`05 — COMMERCE`) | Shows **Open Original Product**, **Amazon Affiliate URL**, optional **Expanded Destination URL**, **Founder verified** checkbox, **Verify & Save** button, status badge, inline error text, and automatic invalidation on edit |

## 2. Verification Executed
- **Syntax checks:** `node --check admin_studio/public/app.js` + `py_compile` on `catalogue_service.py` & `admin_catalogue.py` → **`PASS`**.
- **Full regression suite (`AFC-03A` + `AFC-02..05` + `WP-01..04` + `test_unified_catalogue_v1` + `test_vc07b1_combined_studio`):** **`57 passed, 1 warning in 6.24s`**.
- **Disposable PostgreSQL 16 integration (`fansivibe_afc03a1_test`, schema cloned from `0054`, dropped cleanly):** **`AFC03A1_PG16_ALL=PASSED`** covering:
  1. Sole unverified Amazon offer blocks publish & hidden from `customer_view=True`.
  2. Rejects `ASIN_MISMATCH`, `TAG_MISMATCH`, `UNVERIFIED_SHORT_LINK`, and `PENDING_FOUNDER_CONFIRMATION`.
  3. Valid verification persists (`VERIFIED`, `customer_eligible=True`, `buy_url == affiliate_url`).
  4. Fresh SQLAlchemy session (simulated backend restart) retains verified link.
  5. Editing `affiliate_url` immediately invalidates verification (`customer_view` returns `[]`).
  6. Adding valid Flipkart offer allows publication while excluding unverified Amazon.

## 3. AFC-03A.2 Brave CDP Browser Acceptance (`PASS`)
- **Script:** [afc03a2_amazon_cdp.mjs](file:///home/tony/projects/fansivibe_v1_backup/backend/scripts/afc03a2_amazon_cdp.mjs) (isolated ports `18097`/`14197`/`19237`, disposable PG16 `fansivibe_afc03a2_cdp_test` cloned from `0054` and dropped cleanly; live `127.0.0.1:4173` & `fansivibe_catalogue_dev` untouched).
- **Result:** **`AFC03A2_CDP_PASSED=true`**, **`CONSOLE_ERRORS=0`**, **`PAGE_ERRORS=0`**, **`OPEN_ORIGINAL_SAFE=true`**.
- **Verified in real Brave browser:**
  - `AMZ_BUY_URL=https://www.amazon.in/dp/B0GQRCK5K2?tag=fansivibe-21`
  - `FK_BUY_URL=https://www.flipkart.com/shirt/p/itm-cdp`
  - Mismatched ASIN rejected visibly (`Affiliate ASIN 'None' does not match original ASIN 'B0GQRCK5K2'.`).
  - Verified link persisted across full page reload & reopened draft.
  - Editing affiliate URL immediately cleared founder confirmation checkbox & set chip to `PENDING_REVERIFICATION`.
- **5 screenshots saved:** `docs/architecture/autonomous_collector/afc03a2_cdp_acceptance/{01_amazon_input,02_validation_error,03_verified_saved,04_reopened_persisted,05_edit_invalidated}.png`.

## 4. Real Defects Caught & Fixed During AFC-03A.2
1. **Flutter offer URL leak (`unified_catalogue_client.dart`):** Read raw `json['product_url']` instead of backend-gated `json['buy_url']`. Fixed to return `null` when `customer_eligible == false` and prefer `buy_url` (`flutter analyze` clean in `0.6s`).
2. **Admin Studio `api()` error stringification (`app.js`):** Nested `detail.message` rendered as `"[object Object]"`. Fixed.
3. **Admin Studio `verify-amazon` JSON body (`app.js`):** Missing `JSON.stringify(...)`. Fixed.
4. **Admin Studio live edit invalidation DOM (`app.js`):** Unchecked checkbox & updated badge DOM immediately on edit. Fixed.

## 5. Still Pending (External)
- **Live Amazon Associates link test** (awaits founder-provided real Amazon product + SiteStripe link).
- **Live Admitad India autonomous feed** (awaits founder registration on `https://www.admitad.com/`).
