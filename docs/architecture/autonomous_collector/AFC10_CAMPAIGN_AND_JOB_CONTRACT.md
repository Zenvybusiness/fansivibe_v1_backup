# AFC-10 — Campaign & Job Lifecycle Contract

**Date:** 2026-12-31  
**Automation modes (`DEC-083`):** `mode_1` (assisted fallback) · **`mode_2` (default: draft → founder approve)** · `mode_3` (auto-publish **`DISABLED`** until `AFC-12` PASS + separate authorization).

## 12-State Job Lifecycle
`pending` → `queued` → `running` → (`paused` | `retry_scheduled` | `awaiting_evidence` | `awaiting_source_authorization` | `awaiting_founder_review` | `completed` | `failed` | `cancelled` | `blocked`)

- **Permanent compliance failures** (`MISSING_VISUAL_RIGHTS`, `SOURCE_NOT_AUTHORIZED`, `ASIN_MISMATCH`, `TAG_MISMATCH`, `HARD_IDENTITY_CONFLICT`, `SOURCE_TAKEDOWN_REQUIRED`) set `is_permanent_failure=true` and transition to `blocked` — **never retried as transient errors**.
- **Transient failures** (e.g. Ollama timeout) retry with bounded `max_attempts=3` via `retry_scheduled` + `next_retry_at`.
- **Checkpoints:** `planned` → `acquired` → `visual_checked` → `identity_resolved` → `enriched` → `quality_assessed` → `draft_saved` → `reviewed`.
