# M14.4.1 — Market-Wide Trend Intelligence Engine Implementation Plan

**Document Identifier**: `docs/architecture/M14_4_1_MARKET_WIDE_TREND_ENGINE_IMPLEMENTATION_PLAN.md`  
**Milestone**: M14.4.1 — Implementation Planning (Read-Only Deliverable)  
**Baseline Contracts**:
- `docs/architecture/M14_3_3_FINAL_TREND_INTELLIGENCE_ARCHITECTURE_APPROVAL.md` (**FROZEN CONTRACT**)
- `M14_3_4_ARCHITECTURE_DOCUMENTATION_CORRECTION_REPORT.md` (**GAP-01**–**GAP-04** Resolved)
- `CURRENT_STATE.md` (Alembic Head `0041`)

**Authorization Status**: **PLANNING ONLY — M14.4 IMPLEMENTATION IS NOT AUTHORIZED.**  
No code, migrations, database records, environment files, or provider calls were modified or executed in preparing this plan.

---

## 1. Executive Summary

This plan defines the repository-grounded, dependency-ordered blueprint to implement **M14.4 — Market-wide Trend Intelligence Engine** on top of Fansivibe's approved M14.3.3/M14.3.4 architecture.

Today, the repository contains two disconnected trending implementations:
1. A stateless in-memory M14 prototype (`backend/app/trending/domain.py` + `backend/app/api/routers/trending.py`) consumed by Flutter `HomeScreen` via `TrendingClient` (`GET /v1/trending`).
2. A D6/D7/TRENDING-02 pipeline (`backend/app/domain/services/trends.py` + `backend/app/application/trends.py` + `backend/app/application/fashion_video_trends.py` + `backend/app/api/routers/discovery.py`) consumed by Flutter `DiscoverScreen` via `DiscoverClient.getTrending` (`GET /v1/discovery/trending`) and audited by `GET /v1/trends/analysis` (`backend/app/api/routers/trend_analysis.py`).

M14.4 consolidates these into **one shared Trend Intelligence engine** and **one canonical snapshot-backed repository** (`trend_concepts`, `trend_snapshots`, `trend_snapshot_items`, `trend_product_links`), enforcing:
- `>= 2` independent market-evidence families for publication (`DEC-T01`),
- signed growth-ratio velocity with `None` for zero/missing baselines (`DEC-T02`),
- 5-state lifecycle (`insufficient_evidence`, `emerging`, `rising`, `plateau`, `declining`) with `declining` hidden/demoted in the default feed (`DEC-T03`),
- immutable revisioned `TrendSnapshot` persistence (`DEC-T04`),
- fail-closed publication gating with previous-valid-snapshot fallback (`DEC-T05`),
- guest market-wide access and authenticated personalized re-ranking (`DEC-T06`),
- conservative `<= 30`-day YouTube-derived retention boundary until external policy/legal clearance (`DEC-T07`),
- canonical `GET /v1/discovery/trending` with `GET /v1/trending` backward-compatible alias (`DEC-T08`).

**Critical Pre-Execution Blockers Preserved**:
- **`DEC-T07` (`EXTERNAL VERIFICATION BLOCKED`)**: Long-term retention of YouTube-derived aggregates beyond 30 calendar days is blocked pending external legal/policy review.
- **Numerical Calibration (`CALIBRATION REQUIRED`)**: Scoring weights, normalization caps, confidence thresholds, and numerical lifecycle transition boundaries are intentionally unapproved and must not be hardcoded as final values without owner-reviewed live multi-family calibration.
- **Live Multi-Family Provider Readiness**: Fewer than two live market-evidence families are operationally verified today (YouTube adapter built but requires live re-verification + `DEC-T07`; GDELT DOC 2.0 hit `429` rate limits and `10.0s` `httpx.ReadTimeout` in D9C/D9C.2 smoke tests; Google Trends has no live adapter and is Alpha/GCP-blocked).

---

## 2. Architecture Baseline

### 2.1 Non-Negotiable Owner Decisions (`DEC-T01`–`DEC-T08`)

| Decision | Binding Contract | Implementation Consequence |
|---|---|---|
| **DEC-T01** | At least 2 independent market-evidence families required for publication | Single-family evidence (even across many videos/articles/queries) cannot publish; commerce and first-party user signals never count toward this gate. |
| **DEC-T02** | Signed growth-ratio velocity; `None` for zero/missing baseline | `(current - baseline) / baseline` when `baseline > 0`; `None` when baseline is `0` or missing. Never coerce missing/zero baseline to `0.0`, `1.0`, or `+100%`. |
| **DEC-T03** | Publish `emerging`, `rising`, `plateau`; hide/demote `declining` | `declining` items are persisted in `trend_snapshot_items` for historical auditability but excluded/hidden from the default consumer feed. `insufficient_evidence` is never published. |
| **DEC-T04** | Immutable snapshot revisions | Never overwrite `completed` snapshots or their `trend_snapshot_items` / `trend_product_links`. Re-runs create a new row with incremented `revision_number`. |
| **DEC-T05** | Publish only when `>= 2` independent families succeed and all gates pass; else serve last valid snapshot | Failed runs transition `processing -> failed` with `published_at = NULL`, `is_active = false`. API falls back to last active `completed` snapshot with `isStale = true`; cold-start returns `snapshotStatus = "cold_start_unavailable"`. |
| **DEC-T06** | Guest market-wide access; authentication required for personalized ranking | Both `GET /v1/discovery/trending` and `GET /v1/trending` use `get_optional_user_id`. Guest requests return invariant market-wide ranking (`isPersonalized = false`); authenticated requests may apply downstream personalization (`isPersonalized = true`). |
| **DEC-T07** | External policy/legal verification required for long-term YouTube-derived retention | Maintain `<= 30`-day ceiling (`EnforceYouTubeRetention`) and persist `retention_policy_version` on every `TrendSnapshot`. |
| **DEC-T08** | `GET /v1/discovery/trending` is canonical; `GET /v1/trending` is backward-compatible alias | Consolidate Flutter `HomeScreen` (`TrendingClient`) and `DiscoverScreen` (`DiscoverClient.getTrending`) onto canonical `GET /v1/discovery/trending` while keeping `/v1/trending` as a projection alias during migration. |

### 2.2 Architectural Separation Invariants

1. **Market-Wide Invariance**: `popularity_score`, `velocity`, `confidence`, `lifecycle_stage`, and `market_rank` are strictly user-invariant.
2. **Personalization Boundary**: Downstream read-time layer operates only over eligible published `TrendSnapshotItem`s; never alters global scores, never promotes `insufficient_evidence`, and never leaks user context across shared caches.
3. **Deterministic Core**: Concept extraction, normalization, aggregation, scoring, and lifecycle classification are pure deterministic Python with zero LLM calls.

---

## 3. Existing-Code Reuse Inventory

Every component below was directly inspected in the repository.

### 3.1 Trend Source Adapters & Collection

| File Path | Current Responsibility & Behavior | Disposition |
|---|---|---|
| `backend/app/infrastructure/external/youtube_source.py` | `YouTubeSourceAdapter` (`source_id = "youtube_in"`): YouTube Data API v3 search + videos (`categoryId=26`, `regionCode=IN`), fail-closed `SourceAuthError` without `YOUTUBE_DATA_API_KEY`, pacing (`0.5s`), bounded retries (`2`), error taxonomy. | **Reuse** (with live re-verification and `DEC-T07` compliance). |
| `backend/app/infrastructure/external/gdelt_source.py` | `GdeltSourceAdapter` (`source_id = "gdelt_doc"`): GDELT DOC 2.0 slice-based adapter, `5.5s` pacing, `2 MB` body cap, adaptive slice splitting, `Retry-After` + exponential backoff (`5s`/`10s`/`20s`). | **Adapt / Stabilize** (operational timeout/429 handling needs stabilization before live multi-family activation). |
| `backend/app/infrastructure/external/amazon_source.py` | `AmazonSourceAdapter` (`source_id = "amazon_in"`): PA-API 5.0 SigV4 + Rainforest fallback; fails closed without credentials. | **Leave Unchanged** for commerce catalog ingestion (ineligible as market-evidence family per `DEC-T01`). |
| `backend/app/infrastructure/external/synthetic_search_interest_source.py` | `SYNTHETIC_SEARCH_INTEREST_RECORDS` (`synthetic: true`): offline deterministic test fixtures for search interest. | **Reuse in Tests Only** (strictly excluded from production market-evidence gates). |
| `backend/app/application/collection.py` | `CollectSource`, `CollectYouTubeVideos`, `CollectSearchInterest`, `CollectMediaAttention`, `verify_window_coverage`, `_source_registry`. Persists `CollectionRun` + `RawSourceRecord` + domain observations. | **Reuse & Extend** (add unified snapshot trigger / multi-family collection orchestration wrapper). |
| `backend/app/application/youtube_retention.py` | `EnforceYouTubeRetention`: bounded batch pruning (`<= 30` calendar days, `source == "youtube_in"`) from `raw_source_records`. | **Reuse** (mandatory enforcement for `DEC-T07`). |

### 3.2 Concept Extraction, Normalization, Aggregation & Scoring

| File Path | Current Responsibility & Behavior | Disposition |
|---|---|---|
| `backend/app/domain/services/fashion_concept_extraction.py` | `FashionConceptExtractor`, `VOCABULARY` (6 seeded concepts: `oversized_shirts`, `wide_leg_trousers`, `cargo_trousers`, `linen_shirts`, `denim_jackets`, `minimalist_sneakers`), `ExtractedVideoConcept`, `normalize_text`. Word-boundary regex + negative patterns; deterministic. | **Reuse & Adapt** (seed canonical `trend_concepts` registry; expand taxonomy configuration-driven without breaking existing slugs). |
| `backend/app/trending/domain.py` | Stateless M14 prototype (`TrendSignal`, `Trend`, `ProductCandidate`, `normalize_term`, `score_trend`, `build_trends`, `load_test_adapter`). Uses hardcoded `_ALIASES` and `load_test_adapter`. | **Adapt / Retire Prototype** (reuse `normalize_term` helper; retire `load_test_adapter` and uncalibrated `score_trend`/`build_trends` once canonical engine replaces `/v1/trending` backing). |
| `backend/app/domain/services/fashion_video_aggregation.py` | `aggregate_video_observations` -> `FashionVideoTrendSignal`: deduplicates by `video_id`, equal-half `upload_growth` (`None` on zero baseline), distinguishes `None` vs `0` for views/likes/comments, uncalibrated confidence/stage heuristics (`rising`, `plateau`, `declining`, `insufficient_evidence`). | **Adapt** (preserve deduplication, `None`-vs-`0` discipline, and zero-baseline guard; route output into unified multi-family aggregator; remove uncalibrated standalone publication). |
| `backend/app/domain/services/media_attention.py` | `MediaAttentionObservation`, 48h inception-anchored Jaccard story clustering (`0.70` threshold), closed 4-pair status matrix (`present/complete`, `suppressed/truncated`, `missing/unavailable`, `invalid/unavailable`), `0.0` vs `None` distinction. | **Reuse** (feed `media_attention` family evidence into unified engine). |
| `backend/app/domain/services/search_interest.py` | `SearchInterestObservation`, `normalize_search_interest`: validates relative search-interest payloads, preserves `present`/`missing`/`suppressed`/`invalid` (`None` for non-present), rejects synthetic in live path. | **Reuse** (feed `search_interest` family evidence once live adapter is authorized). |
| `backend/app/domain/services/trends.py` | D6 `compute_trend_candidates`, `TrendCandidate`, `TrendAnalysis`, `to_ffo_trend`, `DEMAND_SIGNAL_AVAILABLE = False`, `ObservationEvidence`. Catalog-only activity engine. | **Adapt** (keep catalog-activity diagnostics for `GET /v1/trends/analysis` audit parity; consolidate consumer trend scoring into the new canonical unified engine). |
| `backend/app/application/trends.py` | `AnalyzeTrends` (`TrendConfig` -> `TrendRepository.observations_in_window` -> `compute_trend_candidates`). | **Adapt** (preserve for D7 diagnostic parity until unified engine audit parity is verified). |
| `backend/app/application/fashion_video_trends.py` | `AggregateFashionVideoTrends` + `enrich_candidate_with_video_signal` (TRENDING-02). | **Adapt** (consolidate into unified multi-family trend pipeline). |

### 3.3 Product Matching & Personalization

| File Path | Current Responsibility & Behavior | Disposition |
|---|---|---|
| `backend/app/domain/services/catalog_concept_matcher.py` | `CatalogConceptMatcher` -> `MatchedCatalogProduct`: deterministic category + subcategory + attribute + pattern matching, excludes `fixture`/`synthetic` products, keeps `match_score` separate from trend `confidence`, never fabricates price/stock/URLs. | **Reuse** (directly powers `trend_product_links` generation). |
| `backend/app/domain/services/personalization.py` | `PersonalizationPreferences`, `UserPersonalizationContext`, `WardrobeAffinityContext`, `build_wardrobe_affinity_context`, `rank_personalized_candidates`. Hard exclusions before scoring; neutral missing attributes. | **Reuse** (adapt/extend with a trend-item adapter to score eligible `TrendSnapshotItem`s without duplicating preference rules). |
| `backend/app/domain/services/vibe_mapping.py` | `resolve_vibe_attributes()` and `resolve_effective_occasions()`. | **Reuse** (provides style vibe attributes for authenticated trend personalization). |
| `backend/app/application/for_you.py` & `complete_looks.py` | `PersonalizeForYou` (guest isolation guard `_resolve_context`, `UserStateRepository`, `WardrobeItemRepository`) and `AssembleCompleteLooks`. | **Reuse Pattern / Contracts** (do not duplicate user-state or wardrobe loading logic). |

### 3.4 Database Models & Repositories

| File Path | Current Responsibility & Behavior | Disposition |
|---|---|---|
| `backend/app/infrastructure/db/models.py` | Existing tables: `UserState`, `CollectionRun`, `RawSourceRecord`, `Product`, `ProductSourceMap`, `ProductObservation`, `SearchInterestObservation`, `MediaAttentionObservation`, `MediaAttentionContributingRecord`, `DiscoveryEvent`, `RetailerOffer`, `StyleJourneyWeeklySnapshots`. | **Reuse & Extend** (leave existing observation/product/user tables intact; add `TrendConcept`, `TrendSnapshot`, `TrendSnapshotItem`, `TrendProductLink`). |
| `backend/app/domain/ports/repositories.py` & `backend/app/infrastructure/db/repositories.py` | `DiscoveryRepositorySQL`, `TrendRepositorySQL`, `SearchInterestRepositorySQL`, `MediaAttentionRepositorySQL`, `UserStateRepositorySQL`, `WardrobeItemRepositorySQL`, `StyleJourneySnapshotRepositorySQL`. | **Reuse & Extend** (add `TrendIntelligenceRepository` port + SQL implementation for concepts, snapshots, items, product links, and active-snapshot queries). |

### 3.5 API Routers & Schemas

| File Path | Current Responsibility & Behavior | Disposition |
|---|---|---|
| `backend/app/api/routers/discovery.py` & `backend/app/api/schemas/discovery.py` | `GET /v1/discovery/trending` (`discovery.py:500-608`): currently uses `Depends(get_current_user_id)` (`line 525`) and calls `AnalyzeTrends`. `MatchedProductSummarySchema` (`lines 346-357`). | **Adapt** (switch to canonical snapshot-backed engine, `get_optional_user_id`, unified canonical DTO, cursor pagination). |
| `backend/app/api/routers/trending.py` & `backend/app/api/schemas/trending.py` | `GET /v1/trending` and `GET /v1/trending/{trend_id}`: currently uses `Depends(get_current_user_id)` (`lines 76, 94`) and stateless `load_test_adapter`. | **Adapt as Alias** (delegate to canonical snapshot-backed engine with `get_optional_user_id`, projecting to `TrendingFeed`/`TrendItemSchema` during Flutter migration). |
| `backend/app/api/routers/trend_analysis.py` & `backend/app/api/schemas/trend_analysis.py` | `GET /v1/trends/analysis`: authenticated read-only D7 diagnostic/audit endpoint over `AnalyzeTrends` + FFO `trend.schema.json`. | **Retain & Adapt** (adapt to unified engine/repository per `GAP-03`; deprecate only after audit parity). |
| `backend/app/api/deps.py` | Provides `get_current_user_id`, `get_optional_user_id`, `get_trend_repository`, etc. | **Reuse & Extend** (add `get_trend_intelligence_repository`). |

### 3.6 Flutter Clients, Models & Screens

| File Path | Current Responsibility & Behavior | Disposition |
|---|---|---|
| `newproject/flutter_application_1/lib/features/trending/data/trending_client.dart`, `trending_models.dart`, `trending_repository.dart` | `TrendingClient` calls `GET /v1/trending` with `Authorization: Bearer ...`, non-null `velocity`, no pagination/cold-start fields. Consumed by `HomeScreen`. | **Consolidate / Deprecate** (migrate `HomeScreen` to unified canonical trend repository/DTO targeting `GET /v1/discovery/trending`). |
| `newproject/flutter_application_1/lib/features/discover/data/discover_client.dart`, `discover_models.dart`, `discover_repository.dart` | `DiscoverClient.getTrending` (`line 354`) calls `GET /v1/discovery/trending` with `requireAuth: true` (`line 381`). Consumed by `DiscoverScreen`. | **Adapt** (update to canonical DTO, `requireAuth: false` for guest + optional Bearer for auth, cursor pagination, `cold_start_unavailable` handling). |
| `newproject/flutter_application_1/lib/features/home/presentation/home_screen.dart` | Fetches `limit: 2` via `TrendingRepository`, maps to `HomeTrendingItem`, tracks `_trendingIsStale`. | **Adapt** (swap repository call to unified canonical trend repository; preserve UI & 65/35 cards). |
| `newproject/flutter_application_1/lib/features/discover/presentation/discover_screen.dart` | Fetches `_repository.getTrending()`, filters `publishable`, displays empty/error states. | **Adapt** (handle canonical DTO, `cold_start_unavailable`, `isStale`, `declining` exclusion, pagination; preserve UI & 65/35 cards). |

---

## 4. Database and Migration Plan

### 4.1 Migration Baseline & Conventions

- **Current Alembic Head**: `0041` (`backend/alembic/versions/0041_style_journey_weekly_snapshots.py`).
- **Next Migration Revision**: `0042` (`down_revision = "0041"`).
- **Repository Conventions Observed**:
  - `Uuid` primary keys with `server_default=sa.text("gen_random_uuid()")`.
  - `DateTime(timezone=True)` with `server_default=sa.func.now()` for UTC timestamps.
  - `JSONB` with `server_default=sa.text("'{}'::jsonb")` / `'[]'::jsonb`.
  - Explicit `CheckConstraint`, `UniqueConstraint`, and `Index` names (`ck_*`, `uq_*`, `ix_*`).
  - Complete `downgrade()` dropping indexes and tables in reverse dependency order.
- **Test Files with Hardcoded Head Pins** (must be updated when `0042` is created):
  - `backend/tests/test_c10_analysis_idempotency.py` (`"0041"` -> `"0042"`)
  - `backend/tests/test_m8a_events_foundation.py` (`"0041"` -> `"0042"`)
  - `backend/tests/test_ephemeral_analysis.py` (`"0041"` -> `"0042"`)
  - `backend/tests/conftest.py` (add new tables to the truncation list).

### 4.2 Canonical Entities & Schema Specification

#### 1. `trend_concepts`
- **Purpose**: Canonical normalized fashion concept registry.
- **Columns**:
  - `id`: `Uuid` PK (`gen_random_uuid()`)
  - `slug`: `Text`, `NOT NULL` (e.g., `oversized_shirts`)
  - `canonical_name`: `Text`, `NOT NULL`
  - `category`: `Text`, `NOT NULL`
  - `taxonomy_version`: `Text`, `NOT NULL`
  - `attributes`: `JSONB`, `NOT NULL`, default `'{}'::jsonb`
  - `is_active`: `Boolean`, `NOT NULL`, default `true`
  - `created_at`, `updated_at`: `DateTime(timezone=True)`, `NOT NULL`
- **Constraints & Indexes**:
  - `uq_trend_concepts_slug`: `UNIQUE (slug)`
  - `ix_trend_concepts_category_slug`: `Index("category", "slug")`

#### 2. `trend_snapshots`
- **Purpose**: Immutable, revisioned regional market-wide snapshot metadata and execution/publication state.
- **Columns**:
  - `id`: `Uuid` PK (`gen_random_uuid()`)
  - `region`: `Text`, `NOT NULL` (e.g., `"IN"`)
  - `window_start`: `DateTime(timezone=True)`, `NOT NULL`
  - `window_end`: `DateTime(timezone=True)`, `NOT NULL`
  - `taxonomy_version`: `Text`, `NOT NULL`
  - `scoring_version`: `Text`, `NOT NULL`
  - `retention_policy_version`: `Text`, `NOT NULL` (tracks `DEC-T07` boundary)
  - `revision_number`: `Integer`, `NOT NULL` (`>= 1`)
  - `status`: `Text`, `NOT NULL` — `CHECK (status IN ('processing', 'completed', 'failed'))`
  - `is_active`: `Boolean`, `NOT NULL`, default `false`
  - `supersedes_snapshot_id`: `Uuid`, `NULLABLE`, `FK("trend_snapshots.id", ondelete="RESTRICT")`
  - `superseded_by_snapshot_id`: `Uuid`, `NULLABLE`, `FK("trend_snapshots.id", ondelete="RESTRICT")`
  - `source_coverage`: `JSONB`, `NOT NULL`, default `'{}'::jsonb` (per-family success/failure/unavailable metadata)
  - `succeeded_family_count`: `Integer`, `NOT NULL`, default `0`
  - `failure_reason`: `Text`, `NULLABLE`
  - `generated_at`: `DateTime(timezone=True)`, `NOT NULL`, default `now()`
  - `published_at`: `DateTime(timezone=True)`, `NULLABLE`
- **Constraints & Indexes**:
  - `ck_trend_snapshots_window_span`: `window_end > window_start`
  - `ck_trend_snapshots_revision_positive`: `revision_number >= 1`
  - `ck_trend_snapshots_published_completed`: `(status = 'completed' AND published_at IS NOT NULL) OR (status != 'completed' AND published_at IS NULL AND is_active = false)`
  - `uq_trend_snapshots_revision`: `UNIQUE (region, window_start, window_end, taxonomy_version, scoring_version, revision_number)`
  - `uq_trend_snapshots_active_window`: **Partial unique index** on `(region, window_start, window_end)` `WHERE status = 'completed' AND is_active = true` (guarantees at most one active published snapshot per region/window)
  - `ix_trend_snapshots_region_status_published`: `Index("region", "status", sa.text("published_at DESC"))`

#### 3. `trend_snapshot_items`
- **Purpose**: Immutable per-concept market-wide metrics bound to one `TrendSnapshot`.
- **Columns**:
  - `id`: `Uuid` PK (`gen_random_uuid()`)
  - `snapshot_id`: `Uuid`, `NOT NULL`, `FK("trend_snapshots.id", ondelete="CASCADE")`
  - `concept_id`: `Uuid`, `NOT NULL`, `FK("trend_concepts.id", ondelete="RESTRICT")`
  - `lifecycle_stage`: `Text`, `NOT NULL` — `CHECK (lifecycle_stage IN ('insufficient_evidence', 'emerging', 'rising', 'plateau', 'declining'))`
  - `is_publishable`: `Boolean`, `NOT NULL`, default `false`
  - `popularity_score`: `Float`, `NOT NULL` (`>= 0.0`)
  - `velocity`: `Float`, `NULLABLE` (`None` when baseline is zero/missing per `DEC-T02`)
  - `confidence`: `Float`, `NOT NULL` (`0.0 <= confidence <= 1.0`)
  - `market_rank`: `Integer`, `NOT NULL` (`>= 1`)
  - `supporting_signals`: `Integer`, `NOT NULL` (`>= 0`)
  - `freshness_hours`: `Float`, `NULLABLE`
  - `evidence_families`: `JSONB`, `NOT NULL`, default `'[]'::jsonb`
  - `provenance`: `JSONB`, `NOT NULL`, default `'[]'::jsonb`
  - `gate_reasons`: `JSONB`, `NOT NULL`, default `'[]'::jsonb`
- **Constraints & Indexes**:
  - `uq_trend_snapshot_items_snapshot_concept`: `UNIQUE (snapshot_id, concept_id)`
  - `ix_trend_snapshot_items_snapshot_rank`: `Index("snapshot_id", "market_rank")` (deterministic cursor pagination)
  - `ix_trend_snapshot_items_snapshot_stage`: `Index("snapshot_id", "lifecycle_stage")`

#### 4. `trend_product_links`
- **Purpose**: Snapshot-scoped product matches (`CatalogConceptMatcher` output), preserving historical immutability (`DEC-T04`).
- **Columns**:
  - `id`: `Uuid` PK (`gen_random_uuid()`)
  - `snapshot_item_id`: `Uuid`, `NOT NULL`, `FK("trend_snapshot_items.id", ondelete="CASCADE")`
  - `product_id`: `Uuid`, `NOT NULL`, `FK("products.id", ondelete="CASCADE")`
  - `match_score`: `Float`, `NOT NULL` (`0.0 <= match_score <= 1.0`)
  - `match_reasons`: `JSONB`, `NOT NULL`, default `'[]'::jsonb`
  - `created_at`: `DateTime(timezone=True)`, `NOT NULL`, default `now()`
- **Constraints & Indexes**:
  - `uq_trend_product_links_item_product`: `UNIQUE (snapshot_item_id, product_id)`
  - `ix_trend_product_links_item_score`: `Index("snapshot_item_id", sa.text("match_score DESC"))`

### 4.3 Transaction Boundaries & Execution-vs-Publication State

1. **Snapshot Creation**: Insert `trend_snapshots` row with `status = 'processing'`, `is_active = false`, `published_at = NULL`, and next `revision_number` (`COALESCE(MAX(revision_number), 0) + 1`).
2. **Gate Failure**: Within a single transaction, update `status = 'failed'`, `failure_reason`, `source_coverage`, `succeeded_family_count`. `is_active` stays `false`; `published_at` stays `NULL`. Prior active `completed` snapshot is untouched.
3. **Gate Pass (Atomic Swap)**: Within a single database transaction:
   - Bulk-insert `trend_snapshot_items` and `trend_product_links` for the new `snapshot_id`.
   - Lock/update the prior active `completed` snapshot (if any) for `(region, window_start, window_end)` to set `is_active = false` and `superseded_by_snapshot_id = new_id` (its `status` remains `'completed'` and its items/links are never mutated).
   - Update the new snapshot to `status = 'completed'`, `is_active = true`, `published_at = now()`, `supersedes_snapshot_id = prior_id`.
   - Commit atomically.

### 4.4 Upgrade, Rollback & Data Compatibility Risks

- **Upgrade**: Purely additive (`0042` creates 4 new tables; no existing tables altered). Zero impact on existing `products`, `product_observations`, `search_interest_observations`, `media_attention_observations`, or `user_state` rows.
- **Rollback**: `downgrade()` drops `trend_product_links`, `trend_snapshot_items`, `trend_snapshots`, `trend_concepts` cleanly. Safe to roll back before consumer traffic relies on `0042`.
- **Compatibility Risk**: `trend_concepts` must be seeded with the 6 existing `VOCABULARY` concepts from `fashion_concept_extraction.py` (either via idempotent seed helper or data-seed step) so `concept_id` FK lookups never fail during initial runs.

---

## 5. Market-Wide Engine Implementation Sequence

Each stage below is independently testable as a pure-domain or repository-backed unit. **No unapproved numerical weights or thresholds are introduced** (`CALIBRATION REQUIRED`).

| Stage | Responsibility | Reuse | Dependencies | Inputs -> Outputs | Failure Behavior | Acceptance Criteria |
|---|---|---|---|---|---|---|
| **1. Source Collection** | Fetch raw records from authorized market-evidence providers within `[window_start, window_end)`. | `YouTubeSourceAdapter`, `GdeltSourceAdapter`, `CollectSource`, `CollectMediaAttention`, `CollectSearchInterest` | Provider credentials, network/DB | `(region, window, configs) -> per-family RawSourceRecord batches + CollectionResult` | Provider-isolated: one source exception/timeout marks that source failed without aborting sibling families. | Partial outage recorded in `source_coverage`; zero unhandled exceptions. |
| **2. Source Normalization** | Validate & normalize raw provider payloads into typed observations. | `FashionConceptExtractor.extract_from_raw_record`, `normalize_search_interest`, `media_attention` normalizer | Stage 1 | `RawSourceRecord -> ExtractedVideoConcept / SearchInterestObservation / MediaAttentionObservation` | Reject malformed/synthetic records (`synthetic=True`, `fixture=True`); preserve `None` for missing metrics. | Missing != 0; synthetic/fixture records never enter market evidence. |
| **3. Canonical Concept Matching** | Map normalized terms/queries/texts to canonical `TrendConcept` slugs. | `FashionConceptExtractor.VOCABULARY`, `normalize_term` | Stage 2, `trend_concepts` | `observations -> grouped by canonical concept slug` | Unmatched or ambiguous terms are excluded (never LLM-invented). | Deterministic slug mapping; negative patterns enforced. |
| **4. Evidence-Family Classification & Independence** | Classify each observation into its market-evidence family (`creator_media_attention`, `search_interest`, `editorial_attention`) and verify `>= 2` independent families (`DEC-T01`). | `SIGNAL_KIND` constants in `search_interest.py`, `media_attention.py`, `fashion_video_trends.py` | Stage 3 | `per-concept observations -> per-family buckets + independent_family_count` | Commerce (`catalog_operational`) and first-party user signals excluded; multiple records in 1 family count as 1 family. | Single-family concept fails `DEC-T01` independence check. |
| **5. Evidence Quality & Freshness Evaluation** | Compute data completeness, observation volume, channel/outlet diversity, and age relative to `window_end`. | `fashion_video_aggregation.py` age/dedup logic, `media_attention.py` status matrix | Stage 4 | `family buckets -> QualityMetrics (freshness_hours, completeness, volume)` | Missing/suppressed/truncated observations flagged explicitly; never imputed as `0`. | Freshness and completeness accurately reflect newest valid timestamp and status. |
| **6. Popularity & Signed Velocity** | Compute `popularity_score` and signed growth-ratio `velocity` (`DEC-T02`) across comparable sub-windows. | Half-window split logic in `trends.py` & `fashion_video_aggregation.py` | Stage 5, **Calibration** | `windowed family metrics -> (popularity_score, velocity: float | None)` | Zero or missing baseline sub-window yields `velocity = None` (never `0.0` or `+100%`). | Signed ratio exact; `None` on zero/missing baseline. |
| **7. Confidence Calculation** | Compute `confidence` in `[0.0, 1.0]` from independence, freshness, completeness, and volume. | Structure from `trends.py` / `fashion_video_aggregation.py` | Stage 5, **Calibration** | `QualityMetrics + family_count -> confidence: float` | Uncalibrated weights remain behind explicit `ScoringPolicy` config (`CALIBRATION REQUIRED`). | Deterministic `0.0 <= confidence <= 1.0` for identical inputs. |
| **8. Lifecycle Classification** | Assign `insufficient_evidence`, `emerging`, `rising`, `plateau`, or `declining` (`DEC-T03`). | Lifecycle constants (`STAGE_*` + `emerging`) | Stage 6, 7, **Calibration** | `(velocity, popularity, confidence, family_count) -> lifecycle_stage` | Missing data degrades to `insufficient_evidence` (never fabricates `plateau` or `declining`). | `declining` flagged for feed hiding/demotion; `insufficient_evidence` non-publishable. |
| **9. Publication-Gate Validation** | Enforce `DEC-T01` (`>= 2` independent families), `DEC-T05` (all gates pass), non-fixture, and `confidence` threshold. | `publishable` + `reasons` audit pattern | Stage 4, 7, 8 | `scored concepts -> (gate_passed: bool, gate_reasons)` | If `< 2` families succeeded globally or no concepts pass, snapshot gate fails (`DEC-T05`). | Zero single-family or `insufficient_evidence` items pass gate. |
| **10. Immutable Snapshot Creation** | Persist `TrendSnapshot` (`processing -> completed`), `TrendSnapshotItem`s, and supersede prior active snapshot atomically (`DEC-T04`). | `TrendIntelligenceRepository` (new) | Stage 9, Migration `0042` | `validated items -> committed TrendSnapshot (is_active=True)` | DB error rolls back transaction; `processing -> failed` recorded if gate fails. | Prior `completed` snapshot remains immutable; `revision_number` increments. |
| **11. Previous-Valid-Snapshot Fallback** | On gate/collection failure, serve last active `completed` snapshot with `isStale = true`; on cold start, return `cold_start_unavailable` (`DEC-T05`). | `TrendIntelligenceRepository.get_active_snapshot` | Stage 10 | `(region, current_run_status) -> ServableSnapshot | ColdStartUnavailable` | Never mints empty `completed` snapshot on cold-start failure. | Stale fallback exposes `isStale=true`, `staleReason`, `snapshotAgeSeconds`. |
| **12. Product Matching & Linking** | Match published concepts to non-fixture catalog products and persist `trend_product_links`. | `CatalogConceptMatcher` (`catalog_concept_matcher.py`) | Stage 10, `products` table | `(published_items, catalog_products) -> TrendProductLink rows` | Zero matches is valid (`matched_products = []`); fixtures strictly excluded. | `match_score` separate from `confidence`; no fabricated price/stock. |

---

## 6. Provider Readiness Matrix

No external provider calls were executed and no secret values were inspected/printed. Status is verified from `backend/app/config/settings.py`, adapter source files, and `CURRENT_STATE.md` / `M14_3_3_FINAL_TREND_INTELLIGENCE_ARCHITECTURE_APPROVAL.md`.

| Provider / Signal Family | Readiness Tier | Adapter & Code Evidence | Credentials & Policy | Quotas, Batching, Pacing & Retries | Partial-Failure & Freshness Behavior |
|---|---|---|---|---|---|
| **YouTube Data API v3 (`youtube_in`)** | **Implemented — Requires Live Re-Verification + `DEC-T07`** | `YouTubeSourceAdapter` (`youtube_source.py`), `CollectYouTubeVideos` (`collection.py`), `FashionConceptExtractor`, `aggregate_video_observations`. | `Settings.youtube_data_api_key` (`YOUTUBE_DATA_API_KEY`, `repr=False`). `DEC-T07` (`EXTERNAL VERIFICATION BLOCKED`) caps retention at `<= 30` days via `EnforceYouTubeRetention`. | Search + videos batching; `0.5s` pacing; `10.0s` timeout; `2` retries with `0.5s`–`10.0s` backoff. Maps `403` quota / `429` to `SourceRateLimitError`. | Fails closed with `SourceAuthError` if key missing. Sibling families continue if YouTube fails. |
| **GDELT DOC 2.0 (`gdelt_doc`)** | **Implemented — Unstable in Smoke Tests** | `GdeltSourceAdapter` (`gdelt_source.py`), `CollectMediaAttention` (`collection.py`), `media_attention.py`. | Public API (no key required). | `250` max records/request, `2 MB` cap, `5.5s` pacing (shared-IP limitation noted), `10.0s` timeout, `3` retries (`5s`/`10s`/`20s` backoff). D9C/D9C.2 hit `429` and `10.0s` `httpx.ReadTimeout`. | Adaptive slice splitting on cap; `SourceRateLimitError` / `SourceTransientError` on exhaustion. Needs timeout/pacing tuning before production. |
| **Google Trends (`search_interest`)** | **Not Implemented (Live Adapter) / Blocked** | `SearchInterestObservation` (`0028`), `search_interest.py`, `CollectSearchInterest`, `synthetic_search_interest_source.py` (test-only). | **Credentials Missing / External Approval Required**: Alpha API is application-gated; BigQuery requires GCP service account (`D8_GOOGLE_TRENDS_INTEGRATION_READINESS.md`). | Unknown live quota until Alpha/GCP access is granted. | `synthetic_search_interest` is strictly blocked from production gates. |
| **Amazon.in / Rainforest / Flipkart (`commerce`)** | **Partial (Amazon Built; Flipkart/Rainforest Live Unverified)** | `AmazonSourceAdapter` (`amazon_source.py`), `CatalogConceptMatcher`. | `Settings` defines `amazon_associate_tag`, `amazon_paapi_access_key`, `amazon_paapi_secret_key`, `rainforest_api_key`. PA-API requires 3 qualifying sales / 180d. | `1.0s` pacing, `10.0s` timeout, `2` retries. Price freshness bounded to 24h per affiliate terms. | Commerce only — **cannot** count toward `>= 2` market-evidence families (`DEC-T01`). |

---

## 7. API and Flutter Migration Plan

### 7.1 Backend Endpoints & Auth Alignment (`DEC-T06`, `DEC-T08`)

1. **Canonical `GET /v1/discovery/trending`** (`backend/app/api/routers/discovery.py:500`):
   - Replace `Depends(get_current_user_id)` (`line 525`) with `Depends(get_optional_user_id)` (`DEC-T06`).
   - Query active `completed` `TrendSnapshot` for `region` (default `"IN"`).
   - **Guest (`user_id is None`)**: Return market-wide items (`emerging`, `rising`, `plateau`; `declining` hidden/demoted per `DEC-T03`) ordered by `market_rank` with `isPersonalized = false`, `isGuest = true`, `personalRelevanceScore = null`.
   - **Authenticated (`user_id is not None`)**: Apply downstream personalization layer (`UserState` + `WardrobeAffinityContext` + `PersonalizationPreferences`) over the snapshot's eligible items; return `isPersonalized = true`, `isGuest = false`, `personalRelevanceScore` populated. Ensure `Cache-Control: private, no-store` on personalized responses.
   - **Pagination**: Opaque cursor encoding `(snapshot_id, offset_or_rank, mode)` validated against the requested `snapshot_id` (`422` on malformed or mismatched cursor).
   - **Cold-Start (`DEC-T05`)**: When no `completed` snapshot exists, return HTTP `200` with `snapshotId = null`, `snapshotStatus = "cold_start_unavailable"`, `isStale = true`, `staleReason`, `items = []`, `hasNext = false`, `nextCursor = null`.
2. **Backward-Compatible Alias `GET /v1/trending` & `GET /v1/trending/{trend_id}`** (`backend/app/api/routers/trending.py:73, 92`):
   - Replace `Depends(get_current_user_id)` (`lines 76, 94`) with `Depends(get_optional_user_id)` (`DEC-T06`).
   - Backed by the **same canonical snapshot repository** (retiring `load_test_adapter` from production routes).
   - Project canonical items onto `TrendingFeed` / `TrendItemSchema` (updating `velocity: Optional[float] = None` in `schemas/trending.py` per `DEC-T02` so zero-baseline `None` is not coerced to `0.0`).
3. **Diagnostic Audit Router `GET /v1/trends/analysis`** (`backend/app/api/routers/trend_analysis.py`):
   - Retain as authenticated (`get_current_user_id`) internal diagnostic/audit endpoint (`GAP-03`).
   - Adapt in M14.4+ to inspect canonical engine candidates/gates and FFO `trend.schema.json` diagnostics; deprecate only after audit parity is verified.

### 7.2 Flutter Client & UI Consolidation

1. **Unified Client & Repository**:
   - Consolidate `TrendingClient` (`lib/features/trending/data/trending_client.dart`) and `DiscoverClient.getTrending` (`lib/features/discover/data/discover_client.dart:354`) onto the canonical `GET /v1/discovery/trending` contract (`M14_3_3` §10.2).
   - Update `DiscoverClient.getTrending` from `requireAuth: true` (`line 381`) to optional auth (send Bearer token when `AuthSession.isAuthenticated`, omit for guest access per `DEC-T06`).
   - Handle nullable `velocity` (`double?`), `snapshotId`, `snapshotStatus == 'cold_start_unavailable'`, `isStale`, `staleReason`, `nextCursor`, `hasNext`, and `isPersonalized`.
2. **Screen Integration (Zero Unrelated UI Changes)**:
   - **`HomeScreen`** (`lib/features/home/presentation/home_screen.dart`): Replace `TrendingRepository` (`GET /v1/trending`) with the consolidated canonical trend repository (`limit: 2`); preserve `HomeTrendingItem` mapping, `_trendingIsStale`, and 65/35 Digital Atelier cards.
   - **`DiscoverScreen`** (`lib/features/discover/presentation/discover_screen.dart`): Update `DiscoveryTrendingResponse` consumption for `cold_start_unavailable`, `isStale`, `declining` exclusion, and cursor pagination; preserve existing tabs, filters, and 65/35 cards.
   - Retire `lib/features/trending/` only after `HomeScreen` migration and regression tests pass.

---

## 8. Testing Strategy and Acceptance Criteria

All new tests must run offline with deterministic fixtures/fakes (no live network calls, no secret exposure).

| Test Area | Required Coverage |
|---|---|
| **Evidence Independence (`DEC-T01`)** | Multi-record single-family (e.g., 20 YouTube videos across 5 channels) rejected; `>= 2` independent market families accepted; commerce/user signals rejected as market-evidence families. |
| **Missing & Zero Semantics (`DEC-T02`)** | `None` vs `0` preserved; zero or missing baseline yields `velocity = None` (never `0.0` or `+100%`); missing data degrades to `insufficient_evidence` (never fabricates `plateau`/`declining`). |
| **Confidence, Freshness & Lifecycle (`DEC-T03`)** | Freshness decay, `emerging`/`rising`/`plateau` published, `declining` persisted in snapshot but hidden/demoted in default feed, `insufficient_evidence` never published. |
| **Immutable Snapshots & Fallback (`DEC-T04`, `DEC-T05`)** | `processing -> completed` and `processing -> failed` transitions; re-runs increment `revision_number` without mutating prior `completed` rows; partial/total provider failure serves prior valid snapshot with `isStale=true`; cold-start returns `cold_start_unavailable` with `items=[]`. |
| **Guest vs. Auth & Pagination (`DEC-T06`)** | Guest receives invariant market-wide ranking (`isPersonalized=false`, `personalRelevanceScore=null`); auth receives personalized ranking over eligible items only; cursor pinned to `snapshotId` rejects mismatched/malformed cursors with `422` and prevents drift across concurrent publication. |
| **Alias & Diagnostic Parity (`DEC-T08`, `GAP-03`)** | `GET /v1/trending` projects canonical snapshot with `velocity: null` support; `GET /v1/trends/analysis` requires auth and preserves audit diagnostics. |
| **Migration Upgrade/Rollback** | `alembic upgrade head` (`0042`), `downgrade 0041`, re-upgrade `0042`; unique/FK/partial-index enforcement on PostgreSQL; updated `0042` head-pin tests. |
| **Flutter Regression** | `HomeScreen` and `DiscoverScreen` widget/repository tests for guest mode, auth mode, `cold_start_unavailable`, `isStale` banner, nullable `velocity`, and 65/35 card preservation. |

---

## 9. Dependency-Ordered Implementation Roadmap

| Milestone | Scope | Dependencies | Likely Files | DB / API / Flutter Impact | Rollback & Blockers |
|---|---|---|---|---|---|
| **M14.4-A: Canonical Schema & Repository** | Add `trend_concepts`, `trend_snapshots`, `trend_snapshot_items`, `trend_product_links` (`0042`), ORM models, `TrendIntelligenceRepository`, concept seeding. | Gate 0 (Owner M14.4 Auth) | `0042_*.py`, `models.py`, `ports/repositories.py`, `db/repositories.py`, `conftest.py`, head-pin tests | DB: +4 additive tables. API/Flutter: None. | `alembic downgrade 0041`. No external blocker. |
| **M14.4-B: Unified Domain Engine (Pure)** | Implement Stages 2–9 (multi-family normalization, `DEC-T01` independence, `DEC-T02` velocity, 5-state lifecycle, `DEC-T05` gates) behind configurable `ScoringPolicy`. | M14.4-A (concept slugs) | New `domain/services/trend_engine.py`, `fashion_concept_extraction.py` | DB/API/Flutter: None. | Pure domain module; **calibration weights provisional** until M14.4-C. |
| **M14.4-C: Provider Stabilization & Calibration** *(Blocked)* | Re-verify YouTube live + resolve `DEC-T07`; stabilize GDELT or wire Google Trends Alpha/BQ; calibrate `ScoringPolicy` on concurrent multi-family data. | **Blockers**: `DEC-T07` legal clearance; 2nd live market-evidence family; owner calibration sign-off | `gdelt_source.py` / new search adapter, `ScoringPolicy` config | Live provider readiness & calibrated weights. | **Cannot activate production publication until resolved.** |
| **M14.4-D: Snapshot Publisher & Product Linking** | Implement Stages 1, 10–12: orchestrate collection, atomic snapshot revisioning, previous-valid fallback, `CatalogConceptMatcher` persistence, `EnforceYouTubeRetention` check. | M14.4-A, M14.4-B | New `application/trend_publisher.py`, `collection.py`, `catalog_concept_matcher.py` | DB: writes `trend_snapshots` / `items` / `product_links`. | Disable publisher job; prior snapshots unaffected. |
| **M14.4-E: Canonical API, Personalization & Alias** | Update `GET /v1/discovery/trending` (canonical DTO, `get_optional_user_id`, cursor pagination, personalization layer, cold-start), adapt `GET /v1/trending` alias & `GET /v1/trends/analysis`. | M14.4-A, M14.4-D | `routers/discovery.py`, `schemas/discovery.py`, `routers/trending.py`, `schemas/trending.py`, `routers/trend_analysis.py`, `deps.py` | API: canonical + alias routes updated. | Feature-flag or revert router wiring. |
| **M14.4-F: Flutter Consolidation** | Consolidate `TrendingClient` + `DiscoverClient.getTrending` onto canonical DTO, migrate `HomeScreen` & `DiscoverScreen`, preserve 65/35 cards. | M14.4-E | `discover_client.dart`, `discover_models.dart`, `discover_screen.dart`, `home_screen.dart`, `trending/*` | Flutter: unified client & DTOs; zero UI redesign. | Keep `/v1/trending` alias live until Flutter rollout completes. |

---

## 10. Risks, Blockers, and Unresolved Decisions

1. **`DEC-T07` (`EXTERNAL VERIFICATION BLOCKED`)**: YouTube API Services Developer Policies Section III.E.4 review for derived aggregates beyond 30 days is unresolved. Until cleared, `EnforceYouTubeRetention` (`<= 30` days) and `retention_policy_version` remain mandatory.
2. **Fewer Than Two Verified Live Market-Evidence Families**: YouTube requires live re-verification; GDELT DOC 2.0 has unresolved `429` / `10.0s` timeout instability; Google Trends has no live adapter and is Alpha/GCP-gated.
3. **Numerical Calibration (`CALIBRATION REQUIRED`)**: Scoring weights, confidence caps, and lifecycle velocity thresholds cannot be finalized until concurrent multi-family data is collected and owner-approved.
4. **Shared-IP Pacing for GDELT**: `GdeltSourceAdapter`'s in-memory `5.5s` pacer cannot coordinate across multiple worker processes sharing an egress IP.

---

## 11. Explicit Implementation Authorization Boundary

This document is an **implementation plan only** (`M14.4.1`).  
**M14.4 implementation (database models, Alembic migrations, domain/application engine code, API router changes, background jobs, live provider activation, and Flutter client/screen changes) remains STRICTLY NOT AUTHORIZED** until the owner reviews this plan and grants explicit M14.4 execution authorization.

