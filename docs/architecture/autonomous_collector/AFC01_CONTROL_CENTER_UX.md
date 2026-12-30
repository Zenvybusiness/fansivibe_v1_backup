# AFC-01 — Founder Autonomous Acquisition Control Center UX (`DEC-082` Preserved)

**Date:** 2026-12-30  
**Design Rule:** Preserve the approved `DEC-082` navy-sidebar Combined Content Studio (`#142337`, `#344b65`, `#233e58`, `#f5f6f9`, white rounded panels). The founder manages **campaigns and exceptions**, not manual data entry.

## 1. Entry Point
Add a single **Autonomous Campaigns** section inside **Advanced Management** (with summary counters surfaced on the existing Dashboard only when campaigns exist). Unrelated Product / Hairstyle / Beard studios remain untouched.

## 2. Core Views
1. **Campaigns List & Create:** Category/subcategory target (e.g. *"5 men's shirts, ₹500–₹2,500"*), mode selector (`Mode 1 Assisted` / `Mode 2 Autonomous → Draft Approval`; `Mode 3 Auto-Publish` shown locked/disabled), source toggles with live status badges (`ENABLED` / `BLOCKED_AUTH` / `NOT_CONFIGURED`).
2. **Live Job Monitor:** Active/queued/retry/blocked jobs, lease owner, per-source kill-switch button, `Pause` / `Resume` / `Cancel`, host resource guard indicator (Ollama VRAM/RAM headroom).
3. **Exception & Quality Gate Queue:** Grouped buckets for `BLOCKED_ACCESS` (offer 1-click Mode B screenshot upload), `MISSING_SPECS`, `RIGHTS_BLOCKED`, `MATCH_CONFLICT` (links directly to WP-04 Match Review Queue), and `STALE_OFFER`.
4. **Batch Review & Customer Preview:** Filterable image-first cards showing publication gate checklist (`11/11` green vs specific blocker), side-by-side customer card/detail preview, and **Approve Selected as Published** (Mode 2 explicit action).
5. **Maintenance & Metrics Strip:** Attempted / Eligible / Blocked / Published counts, offer freshness health, broken links, rights takedown log, and operational errors.

## 3. Navigation Flow
```mermaid
flowchart LR
    D["Dashboard (real counts)"] --> C["Campaigns & Targets"]
    C --> J["Job Monitor (Pause/Kill-Switch)"]
    J --> E["Exception Queue (Access/Specs/Rights/Match)"]
    E --> M["WP-04 Match Review Queue"]
    E --> B["Mode B Screenshot Fallback (AC-03)"]
    J --> R["Validated Drafts & Preview"]
    R --> P["Founder Batch Publish"]
```
