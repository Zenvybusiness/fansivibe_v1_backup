# AFC-10.2 — Worker Recovery Acceptance

**Date:** 2026-12-31  
**Disposable PostgreSQL 16 (`0001` → `0055_acquisition_orchestration`, dropped cleanly):**
- `AFC10_ATOMIC_DOUBLE_CLAIM_EXCLUDED=PASS` (`FOR UPDATE SKIP LOCKED`)
- `AFC10_EXPIRED_LEASE_RECOVERY_AND_FENCING=PASS` (`populate_existing=True` blocks stale worker)
- `AFC10_2_LEASE_RENEWAL_AND_CANCEL_GUARD=PASS` (`renew_job_lease()` extends active lease and rejects cancelled/stale tokens)
- `AFC10_TRANSIENT_RETRY_BACKOFF=PASS` (respects `next_retry_at`)
- `AFC10_PERMANENT_COMPLIANCE_BLOCKED=PASS` (never retried)
- `AFC10_PAUSE_RESUME_CANCEL=PASS`
