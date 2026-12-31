# AFC-11 — Worker & Scheduler Acceptance

**Date:** 2026-12-31

- `run_worker_loop()` verified on disposable PostgreSQL 16 (`fansivibe_afc11_test`, `0001` → `0055_acquisition_orchestration`, dropped cleanly): processed 2 queued jobs sequentially with zero manual `Run Next Job` calls (**`AFC11_CONTINUOUS_WORKER_LOOP=PASS`**).
- Graceful shutdown supported via `SIGTERM`/`SIGINT` (`threading.Event`) in [afc_worker.py](file:///home/tony/projects/fansivibe_v1_backup/backend/scripts/afc_worker.py).
- Existing `FOR UPDATE SKIP LOCKED` + `populate_existing=True` lease fencing & bounded retries preserved intact.
