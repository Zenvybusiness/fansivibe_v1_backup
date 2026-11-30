# M14 — Complete Trending Intelligence Current State

**Document Identifier**: `docs/architecture/M14_COMPLETE_TRENDING_INTELLIGENCE_CURRENT_STATE.md`  
**Date**: 2026-11-28  
**Investigation Type**: Read-Only Repository-Grounded Audit  
**Authorization Status**: **NOT AUTHORIZED FOR IMPLEMENTATION** (`M14.4` remains planning/review only)

---

## 1. Executive Summary

Fansivibe has completed **Stage 1 (Architecture & Planning)** for M14 — Trending Intelligence (`M14.3.3` / `M14.3.4` / `M14.4.1` / `M14.4.2`) and has built substantial **pure-domain building blocks, source adapters, and catalog/personalization contracts** in earlier milestones (`D2`, `D5`, `D6`, `D7`, `D8`, `D9A`, `D9B`, `D9C`, `TRENDING-02`, `TRENDING-03A`, `DISCOVERY-04`).

However, the **end-to-end M14 Trending Intelligence system is NOT yet operational**:
1. **Two Disconnected Implementations Exist Today**:
   - `GET /v1/trending` (`backend/app/api/routers/trending.py`) runs a stateless in-memory prototype (`backend/app/trending/domain.py`) backed by `load_test_adapter` (demo fixture data), consumed by Flutter `HomeScreen`.
   - `GET /v1/discovery/trending` (`backend/app/api/routers/discovery.py`) runs the D6/D7 catalog-activity engine (`AnalyzeTrends`), which explicitly sets `DEMAND_SIGNAL_AVAILABLE = False` and publishes zero consumer-demand trends, consumed by Flutter `DiscoverScreen`.
2. **Canonical Persistence & Engine Are Not Implemented**: None of the four canonical tables (`trend_concepts`, `trend_snapshots`, `trend_snapshot_items`, `trend_product_links`), the unified multi-family domain engine, or the snapshot publisher exist in code or migrations (current Alembic head is `0041`).
3. **Production Publication Is Externally Blocked**: Fewer than two independent market-evidence families are operationally verified live, `DEC-T07` (YouTube-derived retention beyond 30 days) is `EXTERNAL VERIFICATION BLOCKED`, and numerical scoring/lifecycle calibration (`CALIBRATION REQUIRED`) is unapproved.

---

## 2. Actual Product Objective vs. Current Architecture

**Product Goal**: Fansivibe aims to understand market-wide fashion trends from reliable multi-family evidence, evaluate popularity/velocity/confidence/lifecycle, serve a consistent market-wide trending experience (including to guests), personalize trends downstream using the Fansivibe User Model, connect trends to products/outfits/wardrobes, and eventually learn from user feedback — while preserving the invariant: **Market popularity does not automatically mean personal suitability.**

**Assessment**: The approved `M14_3_3_FINAL_TREND_INTELLIGENCE_ARCHITECTURE_APPROVAL.md` architecture **fully supports** this product objective:
- Enforces strict separation between user-invariant market-wide snapshots (`TrendSnapshot` / `TrendSnapshotItem`) and downstream read-time personalization (`PersonalizeForYou`, `UserState`, `WardrobeAffinityContext`).
- Prevents commerce availability or first-party user signals from fabricating market-wide demand (`DEC-T01`).
- Connects trends to catalog products via `CatalogConceptMatcher` / `trend_product_links` without conflating `match_score` and trend `confidence`, and leaves wardrobe/outfit assembly to existing `AssembleCompleteLooks` / `PersonalizeForYou` contracts.

---

## 3. Approved Architecture Baseline (`DEC-T01`–`DEC-T08`)

All eight owner decisions in `docs/architecture/M14_3_3_FINAL_TREND_INTELLIGENCE_ARCHITECTURE_APPROVAL.md` are **COMPLETED** (frozen contract, non-negotiable):

| Decision | Binding Contract | Current Codebase Alignment |
|---|---|---|
| **DEC-T01** | `>= 2` independent market-evidence families required for publication | `NOT IMPLEMENTED` in unified engine (prototype uses `load_test_adapter`; D6 uses `catalog_operational` only; TRENDING-02 video pipeline is `DISCONNECTED`). |
| **DEC-T02** | Signed growth-ratio velocity; `None` for zero/missing baseline | `PARTIALLY IMPLEMENTED` (`trends.py` and `fashion_video_aggregation.py` return `None` on zero baseline; `trending/domain.py` and `schemas/trending.py:33` use non-null `float` and coerce to `0.0`). |
| **DEC-T03** | Publish `emerging`, `rising`, `plateau`; hide/demote `declining` | `NOT IMPLEMENTED` (`emerging` is absent from `trends.py` and `fashion_video_aggregation.py`; `declining` hiding/demotion not wired). |
| **DEC-T04** | Immutable snapshot revisions; never overwrite published snapshots | `NOT IMPLEMENTED` (no `trend_snapshots` table or revisioned publisher exists). |
| **DEC-T05** | Publish only when `>= 2` families & gates pass; else serve previous valid snapshot | `NOT IMPLEMENTED` (no snapshot fallback or `cold_start_unavailable` response exists). |
| **DEC-T06** | Guest market-wide access; auth required for personalization | `NOT IMPLEMENTED` (`discovery.py:525`, `trending.py:76,94`, `discover_client.dart:381`, `home_screen.dart:644`, and `discover_screen.dart:131,137` all block guests). |
| **DEC-T07** | External policy/legal verification before long-term YouTube-derived retention (`<= 30`d boundary until verified) | `PARTIALLY IMPLEMENTED` / `BLOCKED` (`EnforceYouTubeRetention` enforces `<= 30`d on `raw_source_records`; external legal clearance for derived aggregates is `BLOCKED`). |
| **DEC-T08** | `GET /v1/discovery/trending` canonical; `GET /v1/trending` backward-compatible alias | `NOT IMPLEMENTED` (both endpoints run separate divergent pipelines). |

---

## 4. Stage-by-Stage Current Repository State

| Stage | Scope | Primary Status | Verified Repository Evidence |
|---|---|---|---|
| **Stage 1** | Architecture & Planning (`M14.3.3`, `M14.3.4`, `M14.4.1`, `M14.4.2`) | **COMPLETED** | Frozen contracts in `docs/architecture/M14_3_3_FINAL_TREND_INTELLIGENCE_ARCHITECTURE_APPROVAL.md`, gaps `GAP-01`–`GAP-04` resolved in `M14_3_4_ARCHITECTURE_DOCUMENTATION_CORRECTION_REPORT.md`, implementation plan (`M14_4_1`), and authorization review (`M14_4_2`) complete. |
| **Stage 2 (M14.4-A)** | Database & Repository (`trend_concepts`, `trend_snapshots`, `trend_snapshot_items`, `trend_product_links`) | **AWAITING AUTHORIZATION** *(Not Implemented)* | Alembic head is `0041` (`0041_style_journey_weekly_snapshots.py`). None of the 4 canonical tables exist in `backend/app/infrastructure/db/models.py` or `alembic/versions/`. |
| **Stage 3 (M14.4-B)** | Pure-Domain Trend Intelligence Engine | **PARTIALLY IMPLEMENTED** *(Reusable parts exist; unified engine Not Implemented)* | `FashionConceptExtractor`, `MediaAttentionObservation`, `SearchInterestObservation`, `CatalogConceptMatcher`, `PersonalizationPreferences` exist. `AggregateFashionVideoTrends` is **DISCONNECTED**. Unified multi-family engine (`trend_engine.py`), `emerging` stage, and `ScoringPolicy` are **NOT IMPLEMENTED**. |
| **Stage 4 (M14.4-C / D)** | Data Integration & Snapshot Publication | **PARTIALLY IMPLEMENTED / BLOCKED** | `YouTubeSourceAdapter`, `GdeltSourceAdapter`, `CollectYouTubeVideos`, `CollectMediaAttention`, `EnforceYouTubeRetention` exist as CLI/use-cases, but **no scheduler/cron/worker** triggers them (`backend/app/workers/` only has `transcoder.py`). Google Trends live adapter is **NOT IMPLEMENTED / BLOCKED**. Snapshot publisher is **NOT IMPLEMENTED**. |
| **Stage 5 (M14.4-E)** | Backend API (`GET /v1/discovery/trending`, `/v1/trending`, `/v1/trends/analysis`) | **PARTIALLY IMPLEMENTED** *(Divergent & Auth-Gated)* | All 3 routers exist, but `/v1/trending` uses `load_test_adapter` + non-null `velocity: float`; `/v1/discovery/trending` uses D6 `AnalyzeTrends`; both enforce `get_current_user_id` (`401` for guests); no cursor pagination or canonical DTO. |
| **Stage 6 (M14.4-F)** | Flutter Integration (`HomeScreen`, `DiscoverScreen`, clients) | **PARTIALLY IMPLEMENTED** *(Split & Auth-Gated)* | `HomeScreen` uses `TrendingClient` (`/v1/trending`, non-null `double velocity`, skips if guest at `home_screen.dart:644`). `DiscoverScreen` uses `DiscoverClient.getTrending` (`/v1/discovery/trending`, `requireAuth: true`, skips if guest at `discover_screen.dart:131,137`, hardcodes Media Attention inactive at `discover_screen.dart:1640-1645`). |
| **Stage 7** | Production Readiness & Product Validation | **BLOCKED** | Blocked on `DEC-T07` external legal verification, `< 2` operationally verified live market-evidence families, `CALIBRATION REQUIRED` numerical weights/thresholds, and absence of automated collection/publication scheduling. |

---

## 5. Existing Component Reuse Map

| Component | Location | Status | Reuse Disposition |
|---|---|---|---|
| **Concept Extraction** | `backend/app/domain/services/fashion_concept_extraction.py` | **COMPLETED** | Reuse `FashionConceptExtractor`, `VOCABULARY` (6 seeded concepts), `normalize_text`, negative patterns to seed `trend_concepts` and normalize text. |
| **Video Aggregation** | `backend/app/domain/services/fashion_video_aggregation.py` | **DISCONNECTED** | Reuse `video_id` deduplication, equal-half `upload_growth` (`None` on zero baseline), `None`-vs-`0` engagement tracking; integrate into unified engine. |
| **Media Attention** | `backend/app/domain/services/media_attention.py` | **COMPLETED** | Reuse `MediaAttentionObservation`, 48h Jaccard clustering (`0.70`), and 4-pair status matrix. |
| **Search Interest** | `backend/app/domain/services/search_interest.py` | **COMPLETED** | Reuse `SearchInterestObservation` and `normalize_search_interest` once a live adapter is authorized. |
| **Catalog Concept Matcher** | `backend/app/domain/services/catalog_concept_matcher.py` | **COMPLETED** | Reuse `CatalogConceptMatcher` directly for `trend_product_links` (fixture exclusion + separate `match_score`). |
| **Personalization & Vibe** | `backend/app/domain/services/personalization.py`, `vibe_mapping.py`, `application/for_you.py` | **COMPLETED** | Reuse `PersonalizationPreferences`, `WardrobeAffinityContext`, `resolve_vibe_attributes()`, and guest-isolation pattern. |
| **YouTube Retention** | `backend/app/application/youtube_retention.py` | **COMPLETED** | Reuse `EnforceYouTubeRetention` (`<= 30`-day ceiling on `raw_source_records`). |
| **YouTube & GDELT Adapters** | `backend/app/infrastructure/external/youtube_source.py`, `gdelt_source.py` | **PARTIALLY IMPLEMENTED** | Reuse `YouTubeSourceAdapter` (needs live re-verification); stabilize `GdeltSourceAdapter` (`429` / `10.0s` timeout / shared-IP pacing). |
| **Stateless Prototype** | `backend/app/trending/domain.py` | **DISCONNECTED** *(Prototype)* | Reuse `normalize_term`; retire `load_test_adapter` and uncalibrated `score_trend` / `build_trends` from production routes. |

---

## 6. Critical Contract Mismatches & Technical Debt

1. **`velocity` Nullability (`DEC-T02`)**: `backend/app/api/schemas/trending.py:33` (`velocity: float`) and `newproject/flutter_application_1/lib/features/trending/data/trending_models.dart:62,75` (`final double velocity;`) are non-nullable, whereas `DEC-T02` requires `None` for zero/missing baselines.
2. **Guest Access Enforcement (`DEC-T06`)**: `discovery.py:525`, `trending.py:76,94`, `discover_client.dart:381` (`requireAuth: true`), `home_screen.dart:644`, and `discover_screen.dart:131,137` all block guest users from market-wide trending, even though `get_optional_user_id` already exists in `backend/app/api/deps.py:151`.
3. **Disconnected Pipelines**: `AggregateFashionVideoTrends` (`backend/app/application/fashion_video_trends.py`) is not wired to any API router or publisher. `CollectYouTubeVideos` and `CollectMediaAttention` are CLI-only with no background scheduler.
4. **Hardcoded UI Assumptions**: `discover_screen.dart:1640-1645` hardcodes `Media Attention` as `'Inactive / Unverified'` rather than reading dynamic `sourceCoverage` / family status from the canonical API.
5. **Dual Flutter Clients**: `HomeScreen` (`TrendingClient`) and `DiscoverScreen` (`DiscoverClient.getTrending`) call different endpoints with incompatible DTOs.

---

## 7. Provider & Production Readiness Summary

- **YouTube (`youtube_in`)**: Adapter & `Settings.youtube_data_api_key` exist; requires live re-verification and `DEC-T07` legal clearance for derived retention beyond 30 days.
- **GDELT DOC 2.0 (`gdelt_doc`)**: Public API adapter exists (`5.5s` in-memory pacing); unstable in smoke tests (`429` rate limits, `10.0s` `httpx.ReadTimeout`, and single-process pacing limitation).
- **Google Trends (`search_interest`)**: Domain/DB contracts exist (`0028`), but **no live adapter** exists; blocked on Alpha API approval or GCP BigQuery credentials.
- **Commerce (`amazon_in`, `flipkart`, `rainforest`)**: Ineligible as market-evidence families per `DEC-T01`; usable only for product catalog matching (`trend_product_links`).
- **Overall Production Verdict**: **BLOCKED** — fewer than two independent market-evidence families are operationally verified live, `DEC-T07` is unresolved, and scoring/lifecycle parameters require live calibration (`CALIBRATION REQUIRED`).

