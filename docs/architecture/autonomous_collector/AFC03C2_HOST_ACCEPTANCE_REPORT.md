# AFC-03C.2 — Host Acceptance Report

**Date:** 2026-12-31  
**Host Verdict:** **`PASS` (All Host Infrastructure & Disposable PostgreSQL 16 + Brave CDP + Flutter Checks Passed)**

## 1. Host Environment Verified
- **Docker:** Running (`fansivibe-vc03-postgres16`, `fansivibe-staging-api`, `fansivibe-staging-postgres`, `fansivibe-postgres18`).
- **Brave Browser:** `Brave Browser 158.1.100.62` (`/usr/bin/brave-browser`).
- **Ollama:** `qwen3-vl:4b-instruct` (`ee4b975b58c1`, `3.3 GB`, zero new downloads).
- **Flutter:** `/home/tony/development/flutter/bin/flutter`.
- **Backup verified:** `/home/tony/.gemini/antigravity-cli/brain/6ec21c09-b43f-4137-9f19-3589687cdf65/scratch/afc03c2_backup_20261231/` (`SHA256SUMS.txt` — all 10 files `OK`).

## 2. Disposable PostgreSQL 16 Acceptance (`fansivibe_afc03c2_test`, dropped cleanly)
Ran full Alembic migrations `0001` → **`0054b_appearance_asset_roles`** on a fresh empty database inside `fansivibe-vc03-postgres16` (zero writes to `fansivibe_catalogue_dev`):
- `PG16_CHECK_1_AMZ_NO_PRICE_HISTORY=PASS` (`0` rows written for Amazon offer)
- `PG16_CHECK_2_SOLE_AMZ_BLOCKS_PUBLISH=PASS`
- `PG16_CHECK_3_MISSING_SERVER_TAG_FAIL_CLOSED=PASS` (`MISSING_TRACKING_ID_CONFIG`)
- `PG16_CHECK_4_WRONG_CLIENT_TAG_REJECTED=PASS` (`TAG_MISMATCH`)
- `PG16_CHECK_5_SHORT_LINK_NOT_CUSTOMER_ELIGIBLE=PASS` (`FOUNDER_ATTESTED_UNVERIFIED_DESTINATION`, `buy_url=None`)
- `PG16_CHECK_6_NON_AMZ_HISTORY_AND_MIXED_OFFERS=PASS` (`1` price-history row for Flipkart; Amazon excluded from `customer_view`)
- `PG16_CHECK_7_EDIT_INVALIDATES=PASS`
- **`AFC03C2_PG16_ALL=PASSED`** · **`PG16_DROPPED_CLEANLY=true`**

## 3. Host Brave CDP, Backend & Flutter Regressions
- **Brave 158 CDP (`afc03d_sim_sitestripe_cdp.mjs`, simulated local SiteStripe):** **`PASS`** (`linkType="short"`, `https://amzn.to/3Sim03D` → `FOUNDER_ATTESTED_UNVERIFIED_DESTINATION`, `commercial_blocked=true`, `buy_url=null`, invalid link rejected `INVALID_URL`, 6/6 fail-closed error states, `duplicate_idempotent=true`, `auto_published=false`, `live_amazon_touched=false`).
- **Backend pytest:** `53 passed, 1 warning in 7.79s` (`test_afc02`, `test_afc03`, `test_afc03a`, `test_afc04`, `test_afc05`, `test_unified_catalogue_v1`, `test_vc07b1_combined_studio`).
- **Flutter test (`test/discover_product_offers_test.dart`):** **`+6: All tests passed!`**
