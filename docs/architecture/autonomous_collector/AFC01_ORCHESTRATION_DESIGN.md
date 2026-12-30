# AFC-01 — Autonomous Orchestration Design (PostgreSQL-Backed, Zero Extra Infra)

**Date:** 2026-12-30  
**Infrastructure Rule:** **NO Redis, NO Celery, NO external vector DB, NO microservices.** Use a single lightweight worker loop inside the existing Python/FastAPI repo backed by **PostgreSQL 16 `FOR UPDATE SKIP LOCKED`**.

## 1. Why PostgreSQL-Backed Jobs
- Survives browser close and backend restart (unlike in-process `BackgroundTasks`).
- Atomic leasing via `SELECT ... FOR UPDATE SKIP LOCKED` prevents double execution.
- Reuses existing PostgreSQL 16, backup (`pg_dump -Fc`), and audit conventions.
- Proposed **future migration (requires founder approval before AFC-10)**:
  - `acquisition_campaigns` (`id`, `name`, `category`, `target_count`, `mode`, `status`, `filters_json`, `created_by`, timestamps).
  - `acquisition_jobs` (`id`, `campaign_id`, `source_id`, `stage`, `idempotency_key` UNIQUE, `status`, `attempts`, `max_attempts`, `lease_owner`, `lease_expires_at`, `run_after`, `payload_json`, `last_error`, timestamps).

## 2. Job Lifecycle & Controls
- **States:** `queued` → `leased` → `running` → `succeeded` | `retry_wait` | `blocked` | `failed` | `paused` | `cancelled`.
- **Lease recovery:** Expired `lease_expires_at` automatically returns orphaned jobs to `queued` after process crash/restart.
- **Bounded concurrency:** Max `1` concurrent Ollama `qwen3-vl:4b-instruct` job (6 GB VRAM / 3.6 GB free RAM), max `2` lightweight HTTP metadata jobs (per-domain rate limit `1 req / 5s`).
- **Retry & backoff:** Exponential backoff (`30s`, `2m`, `10m`, max `3` attempts) for transient network/5xx errors ONLY. `403`, `503` anti-bot gates, CAPTCHAs, and `BLOCKED_AUTH` fail **immediately** (`blocked`, zero retry storms).
- **Kill switches:** Per-source `enabled` toggle + global `campaign.status = 'paused'` stops leasing within 1 poll tick (`2–5s`).
- **Idempotency:** Unique `idempotency_key` per `(campaign_id, source_id, normalized_ref, stage)`.
- **Audit & metrics:** Log every transition to `catalogue_audit_events`; track `attempted`, `eligible`, `blocked`, `published`, avg duration, error counts, and host memory headroom.
