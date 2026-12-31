# AFC-11 — Maintenance Architecture Report

**Date:** 2026-12-31  
**Migration Impact:** **None** (reuses `0055_acquisition_orchestration` + existing `product_source_map`, `product_observations`, `retailer_offers`, `catalogue_entries`, `catalogue_audit_events`). Zero Redis, zero Celery, zero duplicate engines.

- **AFC-11A:** `run_worker_loop()` (`orchestration_service.py`) + [afc_worker.py](file:///home/tony/projects/fansivibe_v1_backup/backend/scripts/afc_worker.py).
- **AFC-11B/C/E/F:** [feed_sync.py](file:///home/tony/projects/fansivibe_v1_backup/backend/app/domain/services/feed_sync.py) (streaming CSV, XXE-safe XML, incremental diff with partial-feed suppression, 14-dimension fail-closed permissions, Myntra original-only image guard, Admitad link preservation).
- **AFC-11G:** `revoke_and_delete_source_data()` (`orchestration_service.py`) + `POST /sources/{source_id}/revoke-and-delete` (`admin_catalogue.py`, requires `confirm=true`).
