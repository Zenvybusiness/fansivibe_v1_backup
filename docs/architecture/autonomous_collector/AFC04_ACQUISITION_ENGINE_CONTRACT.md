# AFC-04 — Acquisition Engine Contract

**Date:** 2026-12-30  
**Module:** [product_acquisition.py](file:///home/tony/projects/fansivibe_v1_backup/backend/app/domain/services/product_acquisition.py)  
**Migration impact:** **None** (`fansivibe_catalogue_dev` remains at `0054`).

## Pipeline
`AFC-03 acquisition_task` → source authorization & DNS/SSRF/size guard → deterministic extraction (`json_ld` / `structured_feed` / `supplier_csv`) → optional sequential local Ollama fallback ([screenshot_product_extractor.py](file:///home/tony/projects/fansivibe_v1_backup/backend/app/ai/screenshot_product_extractor.py)) → WP-01 normalization → `field_evidence` + conflict preservation → category-specific completeness check → WP-03 JSON v1.0 validation → **AFC-05 `visual_handoff`**.

## Explicit Statuses
`ACQUIRED`, `PARTIAL`, `SOURCE_BLOCKED`, `INVALID_SOURCE_DATA`, `CONFLICT_REVIEW_REQUIRED`, `RESOURCE_LIMIT_REACHED`.
- `auto_publish_allowed` is always `False`.
- Unknown fields remain `null` / listed in `missing_fields` — never fabricated.
