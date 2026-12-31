# AFC-03E — Batch Intake Acceptance Report

**Date:** 2026-12-31  
**Status:** **`PASS` (Synthetic Batch Regression + Real Brave 158 CDP Acceptance)**

## 1. Unit Regression (`test_09_assisted_batch_sequential_isolation_and_dedup`)
- Input: 4 synthetic items (`B0SYNTH001` valid, `B0SYNTH001` duplicate, `B0SYNTH002`/`B0WRONG999` ASIN mismatch, `B0SYNTH003` valid).
- Output: `counts = {"prepared": 2, "duplicate": 1, "failed": 1}`, `results = ["prepared", "duplicate", "failed", "prepared"]`, `code = "ASIN_MISMATCH"`, `customer_buy_url = None`, `auto_publish_allowed = False`, `price_history_allowed = False`.
- Full pytest suite (`test_afc02`, `test_afc03`, `test_afc03a`, `test_afc04`, `test_afc05`, `test_unified_catalogue_v1`, `test_vc07b1_combined_studio`): **`55 passed, 1 warning in 7.04s`**.

## 2. Real Brave 158 CDP Studio Acceptance (Disposable PG16 `fansivibe_afc03e_cdp_test`, dropped cleanly)
- `SINGLE_OK=true` (NOBERO metadata `B0H8SWQBNL` + `https://link.amazon/B04AKHWdS` → `FOUNDER_ATTESTED_UNVERIFIED_DESTINATION`, `buy_url: null (blocked)`).
- `BATCH_OK=true` (`1 prepared · 1 duplicate · 1 failed (auto-publish: false)`).
- `AUTO_OK=true` (`DISABLED` / `NOT APPROVED` status cards verified).
- `CONSOLE_ERRORS=0`, `PAGE_ERRORS=0`, **`AFC03E_STUDIO_CDP_PASSED=true`**, **`PG16_DROPPED_CLEANLY=true`**.

## 3. Screenshots (`docs/architecture/autonomous_collector/afc03e_collection_center_acceptance/`)
- [01_collection_center_single.png](file:///home/tony/projects/fansivibe_v1_backup/docs/architecture/autonomous_collector/afc03e_collection_center_acceptance/01_collection_center_single.png)
- [02_collection_center_batch.png](file:///home/tony/projects/fansivibe_v1_backup/docs/architecture/autonomous_collector/afc03e_collection_center_acceptance/02_collection_center_batch.png)
- [03_collection_center_autonomous.png](file:///home/tony/projects/fansivibe_v1_backup/docs/architecture/autonomous_collector/afc03e_collection_center_acceptance/03_collection_center_autonomous.png)
