# M14 — Complete Trending Intelligence Remaining Work Roadmap

**Document Identifier**: `docs/architecture/M14_COMPLETE_TRENDING_INTELLIGENCE_REMAINING_WORK_ROADMAP.md`  
**Date**: 2026-11-28  
**Authorization Status**: **PLANNING ONLY — NO IMPLEMENTATION AUTHORIZED**

---

## 1. Status Legend

- **COMPLETED** — Implemented and verified in repository.
- **PARTIALLY IMPLEMENTED** — Some functionality exists, but requirements remain.
- **NOT IMPLEMENTED** — No working implementation exists.
- **DISCONNECTED** — Implementation exists but is not connected to the intended flow.
- **BLOCKED** — Cannot proceed due to an external or technical blocker.
- **AWAITING AUTHORIZATION** — Planned and ready, but awaiting explicit owner approval.

---

## 2. Completed Foundation vs. Remaining Work Overview

| Workstream | Status | Summary |
|---|---|---|
| **Stage 1: Architecture & Planning** (`M14.3.3`, `M14.3.4`, `M14.4.1`, `M14.4.2`) | **COMPLETED** | Frozen contracts, `DEC-T01`–`DEC-T08`, 4-table schema spec, API/Flutter DTO contracts. |
| **Domain Building Blocks** (`FashionConceptExtractor`, `CatalogConceptMatcher`, `MediaAttentionObservation`, `SearchInterestObservation`, `PersonalizationPreferences`, `EnforceYouTubeRetention`) | **COMPLETED** | Pure-domain services & retention enforcement verified in repo (`AggregateFashionVideoTrends` is **DISCONNECTED**). |
| **M14.4-A: Canonical Schema & Repository (`0042`)** | **AWAITING AUTHORIZATION** | Ready to implement; zero external blockers. |
| **M14.4-B: Pure-Domain Unified Trend Engine** | **AWAITING AUTHORIZATION** | Depends on `M14.4-A` record contracts; zero external blockers (uses configurable `ScoringPolicy`). |
| **M14.4-C: Provider Stabilization & Calibration** | **BLOCKED** | Blocked on `DEC-T07` legal verification, 2nd live market-evidence family, and owner calibration sign-off. |
| **M14.4-D: Snapshot Publisher & Product Linking** | **AWAITING AUTHORIZATION** | Depends on `M14.4-A` + `M14.4-B`; offline-testable before `M14.4-C` completes. |
| **M14.4-E: Canonical API, Personalization & Alias** | **AWAITING AUTHORIZATION** | Depends on `M14.4-A` + `M14.4-D`. |
| **M14.4-F: Flutter Client & Screen Consolidation** | **AWAITING AUTHORIZATION** | Depends on `M14.4-E`. |
| **Stage 7: Operations & Production Readiness** | **BLOCKED** | Depends on `M14.4-C`–`F` + scheduling, monitoring, quota protection, and retention automation. |

---

## 3. Exact Recommended Implementation Order

### Milestone 1: `M14.4-A` — Canonical Schema & Repository (`AWAITING AUTHORIZATION`)
- **Dependencies**: Owner M14.4-A authorization (`Gate 0`).
- **Tasks**:
  1. Create Alembic migration `0042_trend_intelligence_snapshots.py` (`down_revision = "0041"`) for `trend_concepts`, `trend_snapshots`, `trend_snapshot_items`, `trend_product_links` with all `uq_*`, `ck_*`, `ix_*`, self-referential `ON DELETE RESTRICT` FKs, and partial unique index `uq_trend_snapshots_active_window` (`WHERE status = 'completed' AND is_active = true`).
  2. Add SQLAlchemy ORM models (`TrendConcept`, `TrendSnapshot`, `TrendSnapshotItem`, `TrendProductLink`) in `backend/app/infrastructure/db/models.py`.
  3. Add `TrendIntelligenceRepository` protocol + record dataclasses in `backend/app/domain/ports/repositories.py` and `TrendIntelligenceRepositorySQL` in `backend/app/infrastructure/db/repositories.py` (`seed_concepts`, `create_processing_snapshot`, `mark_snapshot_failed`, `publish_snapshot_atomic`, `get_active_snapshot`, `get_snapshot_by_id`, `list_snapshot_items`).
  4. Update `backend/tests/conftest.py` (`_TRUNCATE`) and head-pin tests (`test_c10_analysis_idempotency.py`, `test_m8a_events_foundation.py`, `test_ephemeral_analysis.py` from `"0041"` to `"0042"`).
- **Impacts**: DB (+4 additive tables); API/Flutter (none).
- **Required Tests**: `test_m14_4a_trend_schema_repository.py` on disposable PG (`fansivibe_disposable_test`), Alembic `0041 -> 0042 -> 0041 -> 0042` upgrade/rollback, head-pin tests.
- **Acceptance Criteria**: Single head `0042`; immutable `completed` snapshot swap (`DEC-T04`); `failed` snapshots never displace active snapshot (`DEC-T05`); nullable `velocity` (`DEC-T02`).
- **Rollback**: `alembic downgrade 0041`.

### Milestone 2: `M14.4-B` — Pure-Domain Unified Trend Engine (`AWAITING AUTHORIZATION`)
- **Dependencies**: `M14.4-A` (frozen record & concept slug contracts).
- **Tasks**:
  1. Implement `backend/app/domain/services/trend_engine.py` consolidating `fashion_concept_extraction.py`, `fashion_video_aggregation.py`, `media_attention.py`, and `search_interest.py` behind configurable `ScoringPolicy` (all numerical weights/thresholds marked `CALIBRATION REQUIRED`).
  2. Enforce `>= 2` independent market-evidence families (`DEC-T01`), excluding `catalog_operational` and first-party user signals.
  3. Enforce signed growth-ratio velocity with `None` for zero/missing baseline (`DEC-T02`), `None`-vs-`0` preservation, and 5-state lifecycle (`insufficient_evidence`, `emerging`, `rising`, `plateau`, `declining` per `DEC-T03`) with missing-data degradation guard.
  4. Retire `load_test_adapter` / uncalibrated `score_trend` usage from production paths (keep `normalize_term`).
- **Impacts**: Domain layer only; DB/API/Flutter (none).
- **Required Tests**: 100% offline unit tests covering `DEC-T01`, `DEC-T02`, `DEC-T03`, `DEC-T05` gate logic, and deterministic replay.
- **Acceptance Criteria**: Zero DB/network/LLM dependencies; single-family concepts never pass publication gate.
- **Rollback**: Revert `trend_engine.py` (no runtime wiring yet).

### Milestone 3: `M14.4-D` — Snapshot Publisher & Product Linking (`AWAITING AUTHORIZATION`)
- **Dependencies**: `M14.4-A`, `M14.4-B`. *(Can be built & tested offline before `M14.4-C` live provider activation.)*
- **Tasks**:
  1. Implement `backend/app/application/trend_publisher.py` orchestrating multi-family collection, normalization, `trend_engine.py` evaluation, `CatalogConceptMatcher` product linking (`trend_product_links`), and atomic `TrendIntelligenceRepository` snapshot publication (`processing -> completed` or `processing -> failed`).
  2. Wire `EnforceYouTubeRetention` (`<= 30`-day check) and `retention_policy_version` stamping (`DEC-T07`).
  3. Implement provider-isolated partial-failure handling and previous-valid-snapshot fallback (`DEC-T05`).
- **Impacts**: Application layer + DB writes to `trend_snapshots` / `items` / `product_links`.
- **Required Tests**: Disposable PG integration tests with fake/fixture providers covering partial failure, cold-start `failed` persistence, revision increment, and `CatalogConceptMatcher` fixture exclusion.
- **Rollback**: Disable publisher invocation; existing API unaffected until `M14.4-E`.

### Milestone 4: `M14.4-E` — Canonical API, Personalization & Alias (`AWAITING AUTHORIZATION`)
- **Dependencies**: `M14.4-A`, `M14.4-D`.
- **Tasks**:
  1. Update `GET /v1/discovery/trending` (`backend/app/api/routers/discovery.py`, `schemas/discovery.py`) to serve active `completed` `TrendSnapshot`s using the unified canonical DTO (`M14_3_3` §10.2), `Depends(get_optional_user_id)` (`DEC-T06`), snapshot-bound cursor pagination, `declining` hiding/demotion (`DEC-T03`), `isStale` fallback, and `cold_start_unavailable` response (`DEC-T05`).
  2. Wire downstream personalization layer (auth only: `UserState`, `WardrobeAffinityContext`, `PersonalizationPreferences`, `resolve_vibe_attributes()`) with `Cache-Control: private, no-store`.
  3. Update `GET /v1/trending` & `GET /v1/trending/{trend_id}` (`routers/trending.py`, `schemas/trending.py:33`) to `get_optional_user_id`, nullable `velocity: Optional[float] = None` (`DEC-T02`), and canonical snapshot projection (`DEC-T08`).
  4. Adapt `GET /v1/trends/analysis` (`routers/trend_analysis.py`) to inspect the unified engine (`GAP-03`).
- **Impacts**: Backend API & schemas; DB/Flutter (none).
- **Required Tests**: API integration tests for guest vs. auth, cursor mismatch `422`, concurrent snapshot stability, cold-start, stale fallback, alias parity, and `trend_analysis` auth guard.
- **Rollback**: Feature-flag or revert router wiring.

### Milestone 5: `M14.4-F` — Flutter Client & Screen Consolidation (`AWAITING AUTHORIZATION`)
- **Dependencies**: `M14.4-E`.
- **Tasks**:
  1. Consolidate `TrendingClient` (`lib/features/trending/data/`) and `DiscoverClient.getTrending` (`lib/features/discover/data/discover_client.dart:381`) onto canonical `GET /v1/discovery/trending` with optional Bearer auth (`DEC-T06`), nullable `velocity` (`double?`), `cold_start_unavailable`, `isStale` metadata, and cursor pagination.
  2. Remove guest-blocking guards in `HomeScreen._fetchTrending` (`home_screen.dart:644`) and `DiscoverScreen._loadTrendingIntelligence` (`discover_screen.dart:131,137`).
  3. Remove hardcoded `'Inactive / Unverified'` Media Attention row in `discover_screen.dart:1640-1645` and drive status from canonical `sourceCoverage` / `limitations`.
  4. Preserve 65% image / 35% content Digital Atelier cards and existing `HomeScreen` / `DiscoverScreen` layouts.
- **Impacts**: Flutter data + presentation wiring; Backend/DB (none).
- **Required Tests**: `HomeScreen` & `DiscoverScreen` widget/repository tests for guest mode, auth mode, `cold_start_unavailable`, `isStale` banner, nullable `velocity`, pagination, and 65/35 card preservation.
- **Rollback**: Keep `/v1/trending` alias live until Flutter rollout is verified.

### Milestone 6: `M14.4-C` & Stage 7 — Provider Stabilization, Calibration & Production Readiness (`BLOCKED`)
- **Dependencies**: External blockers resolved + `M14.4-B` / `M14.4-D`.
- **Required Owner & External Gates**:
  1. **`DEC-T07` External Legal/Policy Verification**: Written clearance on YouTube-derived historical aggregates > 30 days (or enforce 30-day derived snapshot expiry).
  2. **Second Live Market-Evidence Family**: Stabilize `GdeltSourceAdapter` (`429` / `10.0s` timeout + cross-worker pacing) OR provision Google Trends Alpha/BigQuery credentials + live adapter.
  3. **Live YouTube Verification**: Verify `YOUTUBE_DATA_API_KEY` quota and live collection in target environment.
  4. **Numerical Calibration (`CALIBRATION REQUIRED`)**: Collect concurrent multi-family live data, calibrate `ScoringPolicy` weights/caps/lifecycle thresholds, and obtain owner sign-off.
  5. **Production Operations**: Implement scheduled collection/publication/retention jobs (cron/worker), Prometheus metrics & alerting, quota circuit breakers, and snapshot retention pruning.

