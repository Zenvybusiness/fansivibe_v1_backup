# AFC-12D — Scheduler & Recovery Acceptance

**Date:** 2026-12-31

- Reuses verified `AFC-10.1`/`10.2`/`11`/`12A` PostgreSQL orchestration (`0055_acquisition_orchestration`, `run_worker_loop()`, `afc_worker.py`, `FOR UPDATE SKIP LOCKED`, `populate_existing=True` lease fencing, bounded retries, pause/resume/cancel).
- Zero Redis or Celery added.
