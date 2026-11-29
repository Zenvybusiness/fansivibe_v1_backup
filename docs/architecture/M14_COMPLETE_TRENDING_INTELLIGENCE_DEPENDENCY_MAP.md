# M14 — Complete Trending Intelligence Dependency Map

**Document Identifier**: `docs/architecture/M14_COMPLETE_TRENDING_INTELLIGENCE_DEPENDENCY_MAP.md`  
**Date**: 2026-11-28  
**Scope**: Cross-stage, component, data-flow, API, Flutter, and external blocker dependencies.

---

## 1. Complete End-to-End Dependency Graph

```mermaid
flowchart TD
    G0["Gate 0: Owner M14.4 Authorization"] --> A["M14.4-A: Canonical Schema & Repo (0042)"]
    A --> B["M14.4-B: Pure-Domain Trend Engine (Offline)"]

    B --> D["M14.4-D: Snapshot Publisher & Product Linking"]
    A --> D

    EXT_T07["External Blocker: DEC-T07 Legal Clearance (YouTube >30d)"] --> C["M14.4-C: Provider Stabilization & Calibration"]
    EXT_FAM2["External Blocker: 2nd Live Market Family (GDELT Stable or Google Trends)"] --> C
    B --> C
    C -->|"Calibrated ScoringPolicy & >=2 Live Families"| PROD_PUB["Production Snapshot Publication"]
    D --> PROD_PUB

    D --> E["M14.4-E: Canonical API & Personalization"]
    A --> E
    E --> F["M14.4-F: Flutter Client & Screen Consolidation"]

    PROD_PUB --> PROD_READY["Stage 7: Production Readiness"]
    F --> PROD_READY
    OPS["Ops: Scheduling, Monitoring, Quota & Retention Enforcement"] --> PROD_READY
```

---

## 2. Stage-by-Stage Dependency Matrix

| Stage / Milestone | Depends On | Can Run In Parallel With | Critical Path? |
|---|---|---|---|
| **Stage 1: Architecture & Planning** | Owner decisions `DEC-T01`–`DEC-T08` *(Completed)* | — | Completed |
| **M14.4-A: Schema & Repository (`0042`)** | Gate 0 (Owner Authorization) | Technically disjoint from `M14.4-B`, but **sequential A → B recommended** to prevent DTO/record drift | **Yes** |
| **M14.4-B: Pure-Domain Engine** | `M14.4-A` (concept slug & repository record contracts) | `M14.4-A` (if contracts frozen), `M14.4-C` external legal/provider outreach | **Yes** |
| **M14.4-C: Provider Stabilization & Calibration** | `M14.4-B` (engine policy hooks), `DEC-T07` clearance, 2nd live market family | `M14.4-D` (using offline fixtures), `M14.4-E` (against seeded/fixture snapshots) | **Yes (Production)** |
| **M14.4-D: Snapshot Publisher & Product Linking** | `M14.4-A`, `M14.4-B`, `CatalogConceptMatcher` (existing) | `M14.4-C` (can be built & tested offline before live provider activation) | **Yes** |
| **M14.4-E: Backend API & Personalization** | `M14.4-A`, `M14.4-D`, `PersonalizeForYou` / `UserState` (existing) | `M14.4-C` | **Yes** |
| **M14.4-F: Flutter Consolidation** | `M14.4-E` (canonical `GET /v1/discovery/trending` DTO & guest access) | `M14.4-C` | **Yes** |
| **Stage 7: Production Readiness** | `M14.4-C`, `M14.4-D`, `M14.4-E`, `M14.4-F`, Ops scheduling/monitoring | — | **Yes** |

---

## 3. Target Data-Flow & Architectural Separation

```mermaid
flowchart LR
    subgraph Providers["Market-Evidence Providers (External)"]
        YT["YouTube Data API v3 (youtube_in)"]
        GD["GDELT DOC 2.0 (gdelt_doc)"]
        GT["Google Trends (Future / Blocked)"]
    end

    subgraph Ingestion["Stage 4: Collection & Retention"]
        COL["CollectYouTubeVideos / CollectMediaAttention / CollectSearchInterest"]
        RAW["raw_source_records & Observation Tables"]
        RET["EnforceYouTubeRetention (<=30d)"]
    end

    subgraph Engine["Stage 3: Pure-Domain Engine (Market-Wide, User-Invariant)"]
        EXT["FashionConceptExtractor & Normalizers"]
        FAM["Evidence-Family Grouping & DEC-T01 Gate (>=2 families)"]
        SCORE["Popularity, DEC-T02 Velocity (None on 0 baseline), Confidence, 5-State Lifecycle"]
    end

    subgraph Persistence["Stage 2: Immutable Snapshot Persistence (0042)"]
        SNAP["trend_snapshots (processing -> completed | failed)"]
        ITEMS["trend_snapshot_items (DEC-T03 lifecycle, market_rank)"]
        LINKS["trend_product_links (CatalogConceptMatcher, separate match_score)"]
    end

    subgraph Serving["Stage 5 & 6: API, Personalization & Flutter"]
        API["GET /v1/discovery/trending (Canonical) & GET /v1/trending (Alias)"]
        PERS["Downstream Personalization (Auth Only: UserState + WardrobeAffinityContext)"]
        UI["Flutter HomeScreen & DiscoverScreen (Guest = Market-Wide; Auth = Personalized)"]
    end

    YT & GD & GT --> COL --> RAW
    RAW --> RET
    RAW --> EXT --> FAM --> SCORE
    SCORE --> SNAP --> ITEMS
    ITEMS --> LINKS
    ITEMS & LINKS --> API
    API -->|"Guest (DEC-T06)"| UI
    API -->|"Auth (DEC-T06)"| PERS --> UI
```

---

## 4. Critical Path & Parallelizable Workstreams

### Critical Path to Offline-Verified E2E System
1. **Owner Authorization (`Gate 0`)** → **`M14.4-A` (Schema/Repo `0042`)** → **`M14.4-B` (Pure-Domain Engine)** → **`M14.4-D` (Snapshot Publisher)** → **`M14.4-E` (Canonical API + Personalization)** → **`M14.4-F` (Flutter Consolidation)**.

### Critical Path to Production Live Publication
1. **`DEC-T07` External Legal Verification** (or strict `<= 30`-day derived snapshot lifecycle).
2. **Second Live Market-Evidence Family** (stabilize `GdeltSourceAdapter` against `429`/timeout + cross-worker pacing, OR provision Google Trends Alpha/BigQuery).
3. **Concurrent Multi-Family Calibration (`M14.4-C`)** + Owner sign-off on `ScoringPolicy` weights & lifecycle thresholds.
4. **Operational Scheduling & Monitoring** (cron/worker for collection, snapshot publication, and `EnforceYouTubeRetention`).

### Parallelizable Tasks (Once `M14.4-A` + `M14.4-B` Are Complete)
- **Track 1**: `M14.4-D` (Publisher) → `M14.4-E` (API) → `M14.4-F` (Flutter) using deterministic offline fixtures.
- **Track 2**: `M14.4-C` (Provider stabilization, `DEC-T07` legal review, live multi-family calibration).
- **Track 3**: `GET /v1/trends/analysis` audit adaptation to the unified engine (`GAP-03`).

---

## 5. Frozen Contracts Required Before Downstream Work

1. **Before `M14.4-B`**: `TrendConceptRecord`, `TrendSnapshotRecord`, `TrendSnapshotItemRecord`, `TrendProductLinkRecord` (`M14.4-A`).
2. **Before `M14.4-E`**: `TrendSnapshot` active-query & cursor-pagination contract, `CanonicalTrendItemSchema` (`M14_3_3` §10.2).
3. **Before `M14.4-F`**: `GET /v1/discovery/trending` canonical camelCase DTO, `cold_start_unavailable` envelope, nullable `velocity`, and `get_optional_user_id` guest access (`M14.4-E`).
4. **Before Production Activation**: `ScoringPolicy` calibrated weights/thresholds and `DEC-T07` retention policy version (`M14.4-C`).

