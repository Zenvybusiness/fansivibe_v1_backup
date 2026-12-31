# AFC-12A — Consolidated Acceptance Matrix (`AFC-01` through `AFC-11`)

**Date:** 2026-12-31

| Stage | Status | Primary Evidence |
|---|---|---|
| **AFC-01 (Architecture `DEC-083`)** | **Implemented and verified** | `DEC-083` (`AFC-D1`–`AFC-D7`), zero duplicate engines |
| **AFC-02 (Collection Planner)** | **Implemented and verified** | `test_afc02_collection_planner.py` (`73 passed` suite) |
| **AFC-03 (Product Discovery)** | **Implemented and verified (fail-closed)** | `test_afc03_product_discovery.py`; live zero-API Amazon discovery externally blocked |
| **AFC-03A/C/D/E (Amazon Assisted + Collection Center)** | **Implemented and verified** | `link.amazon`/`amzn.to`, server-side `fansivibestor-21`, `0` price history, real Qwen3-VL `14.74s` OCR, Brave 158 CDP screenshots |
| **AFC-04 (Acquisition & Local Vision)** | **Implemented and verified** | `qwen3-vl:4b-instruct` (`num_ctx=4096`, `num_predict=512`), `test_afc04_product_acquisition.py` |
| **AFC-05 (Visual Rights Engine)** | **Implemented and verified** | `validate_visual_rights()`, `VISUAL_RIGHTS_PENDING` enforced; live R2 writes externally blocked |
| **AFC-06 (Identity, Variants & Cross-Retailer Matching)** | **Implemented and verified** | `WP-01/03/04` + PG16 `AFC06_PG16_ALL=PASSED` |
| **AFC-07 (M3 Fashion Enrichment)** | **Implemented and verified** | Real M3 index (`1013` total / `66` eligible), `test_afc07_fashion_enrichment.py` |
| **AFC-08 (Quality & Content Generation)** | **Implemented and verified** | Non-bypassable compliance gates, `test_afc08_quality_and_content.py` |
| **AFC-09 (Presentation & Governed Publication)** | **Implemented and verified (backend + Studio `06`)** | `customer_view` strips internal keys, PG16 `AFC09_PG16_ALL=PASSED`, Brave 158 CDP `06` panel; full Flutter walkthrough deferred to `AFC-12B` |
| **AFC-10/10.1/10.2 (Migration `0055` & Orchestration)** | **Implemented and verified (disposable PG16)** | `0055_acquisition_orchestration` (`DEC-085`), `FOR UPDATE SKIP LOCKED` + fencing, 10-item batch, Brave 158 CDP `Campaigns` tab; `fansivibe_catalogue_dev` untouched |
| **AFC-11 (Maintenance, Feeds, Permissions, Deletion)** | **Implemented and verified** | `run_worker_loop()`, `afc_worker.py`, `feed_sync.py`, `revoke_and_delete_source_data()`, PG16 `AFC11_PG16_ALL=PASSED` |
| **Commercial Permissions (Amazon/Admitad/Myntra/R2)** | **Externally blocked** | `AMAZON_MOBILE_APP_APPROVED=false`, Creators API pending, Admitad mobile app pending, `VISUAL_RIGHTS_PENDING` |
