# AFC-12A — Worker & Scheduler Acceptance

**Date:** 2026-12-31

- Continuous worker (`run_worker_loop` + `backend/scripts/afc_worker.py`) verified across `AFC-11` and `AFC-12A` Scenario A (`2/2` queued jobs processed with zero manual `Run Next Job` calls).
- Worker interruption/recovery & stale-token fencing verified (`SCENARIO_D_RECOVERY_FENCING=PASS`).
- Graceful `SIGTERM`/`SIGINT` shutdown, bounded retry backoff, and permanent compliance block (`is_permanent_failure=True`) verified.
- Zero Redis, zero Celery, zero new migrations beyond approved `0055_acquisition_orchestration`.
