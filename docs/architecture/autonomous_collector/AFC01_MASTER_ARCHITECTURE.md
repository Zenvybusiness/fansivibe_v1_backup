# AFC-01 — Master Autonomous Acquisition Architecture

**Date:** 2026-12-30  
**Status:** Architecture & Feasibility Proposal (no production code, no migrations, no auto-publication).

```mermaid
flowchart TD
    P["B1. Collection Planner (Targets + Gap Analysis)"] --> D["B2. Autonomous Discovery (Authorized Sources / Feeds / Permitted Search)"]
    D --> A["B3. Product Acquisition & Normalization (WP-03 Sink)"]
    D --> V["B4. Visual Acquisition & Rights Gate (WP-02 / R2)"]
    A --> I["B5. Identity & Cross-Retailer Matching (WP-01 + WP-04)"]
    V --> I
    I --> E["B6. Fashion Intelligence Enrichment (Read-Only M3 + M4 Rules)"]
    E --> G["B7. Template Content Generation (Existing Card/Detail Contract)"]
    G --> Q{"B8. Mandatory Publication Gate"}
    Q -->|Fail / Missing / Unlicensed| X["Exception Queue (Founder Control Center)"]
    Q -->|Pass — Mode 2 (Default)| C["B9. Founder Batch Approval (Content Studio)"]
    Q -->|Pass — Mode 3 (DISABLED)| PUB["Governed Auto-Publish"]
    C --> PUB
    PUB --> APP["B10. Flutter App: Discover / AI Stylist / Wardrobe / Home / Profile"]
    PUB --> MNT["B11. Maintenance Loop: Price/Stock Refresh, Takedown, Affiliates"]
    MNT --> Q
```

## Sequence: Autonomous Product Lifecycle
```mermaid
sequenceDiagram
    participant Planner as Collection Planner
    participant Worker as PG-Backed Worker
    participant Source as Authorized Source / Feed
    participant Core as WP-01..WP-04 Services
    participant DB as PostgreSQL 16 + Private R2
    participant App as Flutter Customer App

    Planner->>DB: Enqueue campaign & slot jobs
    Worker->>DB: Lease job (FOR UPDATE SKIP LOCKED)
    Worker->>Source: Discover & fetch permitted product metadata
    Source-->>Worker: Structured facts + source evidence
    Worker->>Core: Normalize → JSON v1.0 → classify_fashion_match()
    Core->>DB: Persist draft (not_published) + observation + candidates
    Worker->>Core: Run B8 Publication Gate (identity, rights, offers, M3)
    Core-->>DB: Route to Validated Drafts OR Exception Queue
    Note over DB: Founder approves in Mode 2 (Mode 3 remains disabled)
    DB->>App: Published catalogue card + detail + offers
```

## Three Governed Operational Modes
1. **Mode 1 — Assisted Collection (Fallback, AC-01):** Founder supplies URL, screenshot (`qwen3-vl:4b-instruct`), or supplier file.
2. **Mode 2 — Autonomous Discovery → Draft → Founder Approval (Target Default):** Worker discovers, extracts, matches, enriches, validates, and parks complete drafts in Content Studio; founder approves/publishes.
3. **Mode 3 — Governed Auto-Publication (`DISABLED`):** Only enabled per explicitly approved source + policy after real-world AFC-12 acceptance and explicit founder authorization.

**Core principle:** The final output is a **governed, customer-rendering catalogue record** in PostgreSQL/R2 — never just a JSON file or report.
