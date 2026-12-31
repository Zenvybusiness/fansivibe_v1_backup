# AFC-10 — Persistence & Recovery Report

**Date:** 2026-12-31

- **Gap verified in `backend/app/infrastructure/db/models.py`:** Only `collection_runs` (line 848) exists today (`status IN ('running','completed','failed')`, 5 counters, no campaign/job/checkpoint/lease/idempotency columns).
- **Existing lease pattern reused:** Mirrors `TryOnJobModel` (`lease_owner`, `lease_token`, `lease_expires_at`) for safe worker fencing and interrupted-job recovery.
- **No unapproved migrations applied:** Exact DDL proposed in [AFC10_MIGRATION_0055_PROPOSAL.md](file:///home/tony/projects/fansivibe_v1_backup/docs/architecture/autonomous_collector/AFC10_MIGRATION_0055_PROPOSAL.md).
