# VC-02 — Implementation Handoff (For Combined VC-03 + VC-04)

**Programme:** Fansivibe Unified Content & Catalogue Architecture V1
**Status:** Architecture & specification COMPLETE. **Zero production source code, DB migrations, or R2 uploads executed.**

---

## 1. Confirmed Baseline Facts

- **M3 Knowledge Corpus:** Authoritative archive = **489** docs (`published: 66, reviewed: 9, draft: 414`). Merged with 33 `dev_knowledge` batches = **1,013** docs (`published: 61, reviewed: 9, draft: 943`), +2 vs prior 1,011 checkpoint.
- **Status drift found:** 5 `term-*` docs (`term-fitted-top`, `term-oxford-shirt`, `term-pleated-trousers`, `term-trench-coat`, `term-wide-leg-jeans`) are `published` in authoritative archive but `draft` in `dev_knowledge` overlay.
- **Existing persistence reusable:** `products`, `product_variants`, `retailers`, `retailer_offers`, `offer_price_history`, `looks`, `saved_looks`, `wardrobe_items`, `visual_items`, `visual_assets`, `visual_provenance`, `feedback_events`, `discovery_events`, `media_upload_authorizations`.
- **Existing R2 helper:** `ProductionVisualAssetStorage` (`visuals/{provider}/{id}/{role}.{ext}`) cleanly isolated from private user uploads.
- **Existing Auth:** `require_operator_auth` (`X-Operator-Key`) already fails closed.
- **Existing Flutter templates:** `VisualCatalogueSection` supports `hair`, `accessories`, `footwear` only; remaining 5 Discover categories return `null` from `visualCatalogueSlugFor()`.

---

## 2. Unresolved Founder Decisions / Blockers

| # | Decision Needed | Impact | Default Recommendation |
|---|---|---|---|
| D1 | Reconcile 5 overlay status diffs (`term-fitted-top`, `term-oxford-shirt`, `term-pleated-trousers`, `term-trench-coat`, `term-wide-leg-jeans`) | Affects M3 customer eligibility for core shirts/trousers/jeans | Keep conservative (`draft` in overlay) until founder signs off review receipt |
| D2 | Admin Studio runtime choice | Determines VC-03/04 frontend effort | Lightweight private web SPA (or static React/HTML) calling `/v1/admin/catalogue/*` |
| D3 | Auth scope for V1 founder validation | Security vs speed | Keep `X-Operator-Key` + mandatory `X-Actor-Id` audit header; defer per-user RBAC to post-validation |
| D4 | Offer staleness TTL | When to hide/flag old manual prices | **14 days** (flag `stale`, exclude from strict budget guarantees) |
| D5 | Ethnic footwear placement | Category taxonomy clarity | Keep `Sandals and slides` as primary subcategory; add `ethnic_footwear` tag for juttis/mojaris/kolhapuris |

---

## 3. Recommended Sequence for Combined VC-03 + VC-04

### VC-03 — Backend Foundation & Admin API
1. **Alembic migration `0053`:** Add `catalogue_entries`, `catalogue_knowledge_mappings`, `look_components`, `catalogue_revisions`, and relax `visual_assets` from 1:1 to 1:N (`asset_role`, `sort_order`).
2. **Operator CRUD API (`/v1/admin/catalogue/*`):** Protected by `require_operator_auth` + `X-Actor-Id`; CRUD for entries, variants, offers (appending `offer_price_history`), M3 links, look components, and multi-image R2 upload via `ProductionVisualAssetStorage.upload_bytes` + `transcoder.py`.
3. **Workbook Importer:** Reuse `backend/app/data/ffo/excel_import.py` safe-ZIP/XML primitives to implement dry-run-first `catalogue_workbook_import.py` + `POST /v1/admin/catalogue/import`.
4. **Published Read Endpoints:** Extend `/v1/visual-catalogue` (all categories + structured `ext`) and add published read adapter into M4 `candidate_retrieval.py` preserving `is_published` M3 gate and `DEMAND_SIGNAL_AVAILABLE = False`.
5. **Analytics endpoint:** `GET /v1/admin/catalogue/analytics` aggregating existing `discovery_events` + `feedback_events`.

### VC-04 — Admin Studio, Flutter Templates & First 100 Batch
1. **Private Admin Studio:** Dashboard, library/filters, dynamic family forms (A–E), multi-image rights uploader, look composer, workbook upload (dry-run → confirm), customer card/detail preview, review/publish queue.
2. **Flutter template extensions:** Enable `beard`, `grooming`, `clothing`, `outfits`, `fullLooks` in `visualCatalogueSlugFor()`; add reusable sections for Barber Instructions, Grooming Steps/Do-Avoid, Color Swatches, Education Articles, and Trend Citations/Confidence.
3. **Collect & validate First 100 entries:** Populate VC-02I workbook from real authorized sources (zero fabricated links/prices/images), run dry-run import, complete rights review, publish, and execute real customer validation.
4. **Acceptance tests:** Unit/integration tests for lifecycle guards, rights blocking, M3 draft isolation, cross-brand separation, import idempotency, saved-entry preservation after unpublish, and Flutter widget tests for new detail sections.
