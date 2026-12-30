# AFC-03 — Discovery Engine Contract

**Date:** 2026-12-30  
**Module:** [product_discovery.py](file:///home/tony/projects/fansivibe_v1_backup/backend/app/domain/services/product_discovery.py)  
**Migration impact:** **None** (`fansivibe_catalogue_dev` remains at `0054`).

## Pipeline
`AFC-02 discovery_task` → `generate_research_queries()` (deterministic primary + broadened fallback) → authorized `DiscoveryAdapter` selection (rejects unauthorized adapters) → `canonicalize_product_url()` (HTTPS + SSRF + tracking-param strip + domain allowlist) → `_category_relevant()` → `_budget_compatible()` (preserves unknown price!) → URL/listing-ID dedup → WP-01 `classify_fashion_match()` hints (`auto_merge_allowed: False`) → **AFC-04 `acquisition_tasks`** (or explicit `SOURCE_BLOCKED` / `EMPTY` / `DUPLICATE_ONLY` / `PARTIAL` / `FAILED`).

## Invariants
- Never treats search snippets as verified specifications (`is_verified_spec: False`).
- Never treats candidates as published catalogue entries (`is_published: False`, `auto_publish_allowed: False`).
- Never auto-merges uncertain cross-retailer matches.
- Never activates unavailable/unauthorized sources.
