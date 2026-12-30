# AFC-02 — Collection Planner Contract

**Date:** 2026-12-30  
**Module:** [collection_planner.py](file:///home/tony/projects/fansivibe_v1_backup/backend/app/domain/services/collection_planner.py) (`schema_version: "1.0"`)  
**Migration impact:** **None** (reuses PostgreSQL `0054` read-only + `catalogue_contract.py` + `source_acquisition.py`).

## 1. `CollectionObjective` Inputs
- `name`, `target_count` (`1..500`), `categories` (validated against all `47` authoritative pairs from `valid_category_pairs()`).
- Optional constraints: `budget_min_inr`, `budget_max_inr`, `styles`, `occasions`, `colors`, `fits`, `market` (default `"IN"`), `approved_source_ids`, `knowledge_doc_ids` (validated against `1,013` M3 docs; overlay status drift surfaced in `knowledge_drift_doc_ids`).
- Governance defaults: `require_approved_primary_image=True`, `require_https_offer=True`, `max_offer_age_days=14`, `max_attempts_per_task=3`, `auto_publish_enabled=False`.

## 2. Read-Only Catalogue Coverage (`analyze_catalogue_coverage`)
Keeps counts strictly separate:
- `published` (`publication_status == 'published'` AND `review_status == 'approved'`)
- `draft` (never counted as customer-ready inventory)
- `unavailable` (`unpublished`, `archived`, `removed`, `rights_takedown`)

Reports: `missing_categories`, `budget_distribution_published`, `missing_budget_segments`, `missing_colors`, `missing_fits`, `missing_occasions`, `missing_knowledge_mapping_published`, `existing_collection_codes`.

## 3. Deterministic Plan Output (`generate_collection_plan`)
- Deterministic SHA-256 `plan_id`, `slot_id`, and `task_id` (identical objective → identical output).
- Deduplicates overlapping slot requirements (`skipped_duplicate_slots`).
- Checks WP-03 `SOURCE_REGISTRY` fail-closed: returns **`SOURCE_BLOCKED`** whenever zero authorized autonomous sources (`authorized_api` / `approved_feed` / `permitted_extract`) are enabled — never activates unavailable sources or fabricates products.
