# AFC-10 — Orchestration Architecture Report

**Date:** 2026-12-31  
**Status:** **`STOPPED AT MIGRATION 0055 FOUNDER APPROVAL GATE`**

## Pipeline Dependency Order (Reusing Existing Services)
1. `AFC-02` — `collection_planner.py` (`generate_collection_plan`)
2. `AFC-03` / `AFC-03E` — authorized discovery or assisted intake (`acquisition_service.py`)
3. `AFC-04` — `product_acquisition.py` / `screenshot_product_extractor.py` (sequential `qwen3-vl:4b-instruct`, `num_ctx=4096`, `num_predict=512`, no new downloads)
4. `AFC-05` — `visual_acquisition.py` (rights gate, local storage only)
5. `AFC-06` — `fashion_matching.py` / `match_candidates.py` (`WP-01`–`WP-04`)
6. `AFC-07` — `enrich_product_fashion_intelligence()` (`catalogue_intelligence.py`)
7. `AFC-08` — `assess_product_quality_and_content()` (`catalogue_intelligence.py`)
8. `AFC-09` — `catalogue_service.py` draft persistence + `DEC-082` Studio founder review (`Mode 2`)

**No Redis / Celery / microservices added.** PostgreSQL-backed persistent orchestration awaits founder approval of [AFC10_MIGRATION_0055_PROPOSAL.md](file:///home/tony/projects/fansivibe_v1_backup/docs/architecture/autonomous_collector/AFC10_MIGRATION_0055_PROPOSAL.md).
