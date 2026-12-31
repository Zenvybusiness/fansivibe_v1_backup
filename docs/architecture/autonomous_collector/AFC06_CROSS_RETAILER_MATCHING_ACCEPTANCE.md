# AFC-06 — Cross-Retailer Matching Acceptance

**Date:** 2026-12-31  
**Data Labeling:** Canonical seed uses genuine NOBERO `B0H8SWQBNL` metadata; cross-retailer Flipkart/AJIO records are explicitly **synthetic** (`synthetic_fk`, `synthetic_aj`, `B0NEW00001`).

## 1. Disposable PostgreSQL 16 Results (`fansivibe_afc06_test`, dropped cleanly)
- `AFC06_1_SAME_ASIN_EXACT_MATCH=PASS` (repeated NOBERO `B0H8SWQBNL` → `EXACT_MATCH`, matched existing `product_id`, zero duplicate)
- `AFC06_2_BATCH_AGAINST_EXISTING_CATALOGUE=PASS` (`B0H8SWQBNL` → `EXACT_MATCH`, `B0NEW00001` → `NO_MATCH`)
- `AFC06_3_CONFLICTING_BRAND_BLOCKED=PASS` (identical title, `FakeBrand` vs `NOBERO` → `CONFLICT`, `auto_merge_allowed=False`)
- `AFC06_4_DIFF_MODEL_NO_AUTO_MERGE=PASS` (`MODEL-B` vs `MODEL-A` → `auto_merge_allowed=False`)
- `AFC06_5_MISSING_IDS_NO_AUTO_MERGE=PASS` (missing authoritative identifiers never auto-merge)
- `AFC06_6_WP04_CONFLICT_BLOCK_AND_REJECT=PASS` (`approved_exact` blocked with `409` on hard conflict; `rejected` persisted)
- `AFC06_7_MIXED_RETAILER_VARIANT_OFFERS=PASS` (Amazon `0` price history, excluded in `customer_view`; synthetic Flipkart `1` price history, eligible with exact `variant_id`)
- **`AFC06_PG16_ALL=PASSED`** · **`PG16_DROPPED_CLEANLY=true`**

## 2. Pytest Regression Suite
`test_wp01_fashion_matching.py`, `test_wp03_acquisition.py`, `test_wp04_match_review.py`, `test_afc02..05`, `test_afc03a`, `test_unified_catalogue_v1`, `test_vc07b1_combined_studio` → **`63 passed, 1 warning in 7.30s`**.
