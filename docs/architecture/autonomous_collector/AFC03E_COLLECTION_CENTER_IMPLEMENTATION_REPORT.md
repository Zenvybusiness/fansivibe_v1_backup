# AFC-03E — Collection Center Implementation Report

**Date:** 2026-12-31  
**Placement:** Inside existing **DEC-082 Combined Content Studio → Advanced Management → Collection Center** (preserves all 12 sidebar items and approved visual design; zero duplicate admin app, zero new migrations).

## 1. Changes Implemented (Minimal, Reusing Existing Services)
1. **Sequential batch service** — Added `process_assisted_amazon_batch()` in [acquisition_service.py](file:///home/tony/projects/fansivibe_v1_backup/backend/app/application/acquisition_service.py): loops sequentially over submitted items calling existing `prepare_assisted_amazon_draft()` with per-item dedup (ASIN/URL) and fault isolation. Always returns `auto_publish_allowed=False`, `price_history_allowed=False`. Zero DB/R2 writes.
2. **Batch API endpoint** — Added `POST /assisted-amazon-batch` in [admin_catalogue.py](file:///home/tony/projects/fansivibe_v1_backup/backend/app/api/routers/admin_catalogue.py) (auth + CSRF via existing `_resolve_verified_actor`). Reuses existing `POST /assisted-amazon-draft` for Single Product mode.
3. **Studio Collection Center UI** — Added `{ id: "collection", label: "Collection Center" }` to `ADV_TABS` inside `renderAdvanced()` in [app.js](file:///home/tony/projects/fansivibe_v1_backup/admin_studio/public/app.js) with 3 modes:
   - **Single Product:** URL, ASIN, `link.amazon`/`amzn.to` Short Link, internal Expanded Destination URL, optional screenshot upload, optional rights evidence ref, founder confirmation → **Prepare Assisted Draft** → **Open in Product Studio (Draft)**.
   - **Batch Collection:** JSON array intake → **Validate & Process Batch** → per-item `prepared` / `duplicate` / `failed` summary.
   - **Autonomous Collection:** Future placement preserving explicit `DISABLED` / `PENDING (10 sales / 30d)` / `NOT APPROVED` status cards.

## 2. Assisted Collection vs Autonomous Source Acquisition
- **Assisted collection (active):** Founder supplies permitted product URL/ASIN, optional screenshot (sequential `qwen3-vl:4b-instruct`), optional owned/licensed image + rights ref, and SiteStripe Short Link.
- **Autonomous source acquisition (disabled):** Unattended Amazon discovery and unattended SiteStripe automation remain **`DISABLED`** until Amazon **Creators API** (10 sales / 30d) or an individually authorized feed is enabled.
