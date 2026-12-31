# AFC-10 — Migration `0055` Minimal Schema Proposal (APPROVAL GATE)

**Date:** 2026-12-31  
**Status:** **`PROPOSED — NOT CREATED OR APPLIED (AWAITING FOUNDER APPROVAL)`**  
**Revision chain:** `0054b_appearance_asset_roles` → **`0055_acquisition_campaigns_and_jobs`**  
**Infrastructure:** PostgreSQL 16 only (reuses `TryOnJobModel` lease/fencing pattern; **no Redis, Celery, or new microservices** per `DEC-083` `AFC-D4`).

---

## 1. Justification: Why Existing Models Are Insufficient
The only existing collection table is **`collection_runs`** ([models.py](file:///home/tony/projects/fansivibe_v1_backup/backend/app/infrastructure/db/models.py#L848)), whose status CHECK allows only `('running', 'completed', 'failed')` with 5 integer counters and no campaign config, per-item jobs, checkpoints, idempotency keys, retry metadata, worker leases, pause/cancel state, or source authorization refs.

---

## 2. Exact Minimal Schema (`2` New Tables, Zero Changes to Existing Tables)

### Table 1: `acquisition_campaigns`
```sql
CREATE TABLE acquisition_campaigns (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    campaign_code TEXT NOT NULL UNIQUE,
    status TEXT NOT NULL CHECK (status IN (
        'pending','queued','running','paused','awaiting_source_authorization',
        'completed','failed','cancelled','blocked'
    )),
    content_family TEXT NOT NULL DEFAULT 'A',
    primary_category TEXT NOT NULL,
    primary_subcategory TEXT,
    target_quantity INTEGER NOT NULL CHECK (target_quantity > 0),
    budget_min NUMERIC(12,2),
    budget_max NUMERIC(12,2),
    source_id TEXT NOT NULL,
    source_authorization_ref TEXT,
    automation_mode TEXT NOT NULL DEFAULT 'mode_2' CHECK (automation_mode IN ('mode_1','mode_2')),
    constraints_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    priority INTEGER NOT NULL DEFAULT 100,
    created_by TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX ix_acq_campaigns_status_prio ON acquisition_campaigns (status, priority, created_at);
```
*(Note: `mode_3` auto-publish is intentionally excluded from the CHECK constraint until `AFC-12` passes + separate founder approval.)*

### Table 2: `acquisition_jobs`
```sql
CREATE TABLE acquisition_jobs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    campaign_id UUID NOT NULL REFERENCES acquisition_campaigns(id) ON DELETE CASCADE,
    idempotency_key TEXT NOT NULL UNIQUE,
    source_id TEXT NOT NULL,
    source_product_id TEXT,
    status TEXT NOT NULL CHECK (status IN (
        'pending','queued','running','paused','retry_scheduled',
        'awaiting_evidence','awaiting_source_authorization','awaiting_founder_review',
        'completed','failed','cancelled','blocked'
    )),
    checkpoint_stage TEXT NOT NULL DEFAULT 'planned' CHECK (checkpoint_stage IN (
        'planned','acquired','visual_checked','identity_resolved',
        'enriched','quality_assessed','draft_saved','reviewed'
    )),
    attempt_count INTEGER NOT NULL DEFAULT 0 CHECK (attempt_count >= 0),
    max_attempts INTEGER NOT NULL DEFAULT 3 CHECK (max_attempts >= 1),
    next_retry_at TIMESTAMPTZ,
    is_permanent_failure BOOLEAN NOT NULL DEFAULT FALSE,
    last_error_code TEXT,
    last_error_summary TEXT CHECK (last_error_summary IS NULL OR char_length(last_error_summary) <= 2000),
    lease_owner TEXT,
    lease_token UUID,
    lease_expires_at TIMESTAMPTZ,
    catalogue_entry_id UUID REFERENCES catalogue_entries(id) ON DELETE SET NULL,
    payload_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX ix_acq_jobs_campaign_status ON acquisition_jobs (campaign_id, status);
CREATE INDEX ix_acq_jobs_claimable ON acquisition_jobs (status, next_retry_at, lease_expires_at);
```

---

## 3. Migration Impact & Rollback Plan
- **Existing tables touched:** **None.** Zero ALTERs, zero data backfills, zero downtime.
- **Rollback (`downgrade()`):**
  ```sql
  DROP TABLE IF EXISTS acquisition_jobs;
  DROP TABLE IF EXISTS acquisition_campaigns;
  ```
- **Next step:** Reply to approve creating migration `0055_acquisition_campaigns_and_jobs.py` (initially tested on disposable PG16 only — **never** applied to `fansivibe_catalogue_dev` without separate approval).
