# AFC-04 — Extraction Adapter Register

**Date:** 2026-12-30

| Adapter / Extractor | Status | File | Notes |
|---|---|---|---|
| **JSON-LD (`schema.org/Product`)** | **`IMPLEMENTED`** | [product_acquisition.py](file:///home/tony/projects/fansivibe_v1_backup/backend/app/domain/services/product_acquisition.py) | Non-executing regex/JSON parse, HTTPS-only image refs |
| **Structured JSON / Feed** | **`IMPLEMENTED`** | [product_acquisition.py](file:///home/tony/projects/fansivibe_v1_backup/backend/app/domain/services/product_acquisition.py) | WP-01 normalization + INR currency parsing |
| **Supplier CSV** | **`IMPLEMENTED`** | [product_acquisition.py](file:///home/tony/projects/fansivibe_v1_backup/backend/app/domain/services/product_acquisition.py) | Formula-injection neutralization (`'`), 5 MB cap |
| **Excel Workbook (`.xlsx`)** | **`REUSED`** | [catalogue_workbook.py](file:///home/tony/projects/fansivibe_v1_backup/backend/app/application/catalogue_workbook.py) | Existing stdlib safe ZIP/XML importer |
| **Local Vision OCR (`qwen3-vl:4b-instruct`)** | **`IMPLEMENTED`** | [screenshot_product_extractor.py](file:///home/tony/projects/fansivibe_v1_backup/backend/app/ai/screenshot_product_extractor.py) | `num_ctx=4096`, `num_predict=512`, quote-grounded, graceful fallback |
| **Official Retailer APIs (`amazon_in`, `flipkart`, etc.)** | **`BLOCKED_AUTH` / `NOT_CONFIGURED`** | [source_acquisition.py](file:///home/tony/projects/fansivibe_v1_backup/backend/app/domain/services/source_acquisition.py) | Awaiting credentials / `AFC-D1` |
