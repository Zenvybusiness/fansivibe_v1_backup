# M14.4.2 — Implementation Authorization Review & First-Milestone Scope Freeze

**Document Identifier**: `docs/architecture/M14_4_2_IMPLEMENTATION_AUTHORIZATION_REVIEW.md`  
**Milestone**: M14.4.2 — Read-Only Implementation Authorization Review  
**Baseline Contracts**:
- `docs/architecture/M14_3_3_FINAL_TREND_INTELLIGENCE_ARCHITECTURE_APPROVAL.md` (**FROZEN CONTRACT**)
- `M14_3_4_ARCHITECTURE_DOCUMENTATION_CORRECTION_REPORT.md` (**GAP-01**–**GAP-04** Resolved)
- `docs/architecture/M14_4_1_MARKET_WIDE_TREND_ENGINE_IMPLEMENTATION_PLAN.md`
- `M14_4_1_IMPLEMENTATION_PLAN_INVESTIGATION_REPORT.md`
- `CURRENT_STATE.md` (Alembic Head `0041`)

**Authorization Status**: **READ-ONLY REVIEW ONLY — NO IMPLEMENTATION IS AUTHORIZED BY THIS DOCUMENT.**  
All eight owner decisions (`DEC-T01`–`DEC-T08`), `DEC-T07` (`EXTERNAL VERIFICATION BLOCKED`), and numerical scoring calibration (`CALIBRATION REQUIRED`) are preserved unchanged.

---

## 1. Verification of M14.4-A — Canonical Schema and Repository

### 1.1 Alembic Head & Migration Baseline (Verified)

- **Actual Current Head**: `0041` (`backend/alembic/versions/0041_style_journey_weekly_snapshots.py`, `down_revision = "0040"`).
- **Verified Next Revision**: `0042` (`down_revision = "0041"`) is confirmed accurate.
- **Existing Trend Tables**: None of `trend_concepts`, `trend_snapshots`, `trend_snapshot_items`, or `trend_product_links` exist in `backend/app/infrastructure/db/models.py` or `backend/alembic/versions/`.
- **Hardcoded Head-Pin Tests Requiring Update in M14.4-A**:
  - `backend/tests/test_c10_analysis_idempotency.py` (lines 298, 301: `"0041"` → `"0042"`)
  - `backend/tests/test_m8a_events_foundation.py` (line 140: `"0041"` → `"0042"`)
  - `backend/tests/test_ephemeral_analysis.py` (lines 515, 518: `"0041"` → `"0042"`)
  - `backend/tests/conftest.py` (line 58: add `trend_product_links, trend_snapshot_items, trend_snapshots, trend_concepts` to the test database truncation list).

### 1.2 Four Canonical Tables, SQLAlchemy Models & Constraints

All four tables are purely additive and follow existing `models.py` / `0041` conventions (`Uuid` PK with `gen_random_uuid()`, `DateTime(timezone=True)` UTC timestamps, `JSONB` defaults, explicit `ck_*`/`uq_*`/`ix_*` names):

1. **`trend_concepts`** (`TrendConcept` ORM model):
   - Columns: `id` (`Uuid` PK), `slug` (`Text`, `NOT NULL`), `canonical_name` (`Text`, `NOT NULL`), `category` (`Text`, `NOT NULL`), `taxonomy_version` (`Text`, `NOT NULL`), `attributes` (`JSONB`), `is_active` (`Boolean`, default `true`), `created_at`, `updated_at`.
   - Uniqueness & Indexes: `uq_trend_concepts_slug` (`UNIQUE (slug)`), `ix_trend_concepts_category_slug` (`(category, slug)`).
2. **`trend_snapshots`** (`TrendSnapshot` ORM model):
   - Columns: `id` (`Uuid` PK), `region` (`Text`, `NOT NULL`), `window_start`, `window_end` (`DateTime(timezone=True)`, `NOT NULL`), `taxonomy_version`, `scoring_version`, `retention_policy_version` (`Text`, `NOT NULL` — tracks `DEC-T07`), `revision_number` (`Integer`, `NOT NULL`), `status` (`Text`, `NOT NULL`), `is_active` (`Boolean`, `NOT NULL`, default `false`), `supersedes_snapshot_id` (`Uuid`, nullable), `superseded_by_snapshot_id` (`Uuid`, nullable), `source_coverage` (`JSONB`), `succeeded_family_count` (`Integer`, default `0`), `failure_reason` (`Text`, nullable), `generated_at`, `published_at` (nullable).
   - Check Constraints:
     - `status IN ('processing', 'completed', 'failed')`
     - `window_end > window_start`
     - `revision_number >= 1`
     - `(status = 'completed' AND published_at IS NOT NULL) OR (status != 'completed' AND published_at IS NULL AND is_active = false)`
   - Foreign Keys: Self-referential `supersedes_snapshot_id -> trend_snapshots.id` (`ON DELETE RESTRICT`), `superseded_by_snapshot_id -> trend_snapshots.id` (`ON DELETE RESTRICT`).
   - Uniqueness & Indexes:
     - `uq_trend_snapshots_revision`: `UNIQUE (region, window_start, window_end, taxonomy_version, scoring_version, revision_number)`
     - `uq_trend_snapshots_active_window`: Partial unique index on `(region, window_start, window_end)` `WHERE status = 'completed' AND is_active = true`
     - `ix_trend_snapshots_region_status_published`: `(region, status, published_at DESC)`
3. **`trend_snapshot_items`** (`TrendSnapshotItem` ORM model):
   - Columns: `id` (`Uuid` PK), `snapshot_id` (`Uuid`, `NOT NULL`), `concept_id` (`Uuid`, `NOT NULL`), `lifecycle_stage` (`Text`, `NOT NULL`), `is_publishable` (`Boolean`, default `false`), `popularity_score` (`Float`, `NOT NULL`), `velocity` (`Float`, **NULLABLE** per `DEC-T02`), `confidence` (`Float`, `NOT NULL`), `market_rank` (`Integer`, `NOT NULL`), `supporting_signals` (`Integer`, `NOT NULL`), `freshness_hours` (`Float`, nullable), `evidence_families` (`JSONB`), `provenance` (`JSONB`), `gate_reasons` (`JSONB`).
   - Check Constraints: `lifecycle_stage IN ('insufficient_evidence', 'emerging', 'rising', 'plateau', 'declining')`, `popularity_score >= 0.0`, `confidence >= 0.0 AND confidence <= 1.0`, `market_rank >= 1`, `supporting_signals >= 0`.
   - Foreign Keys: `snapshot_id -> trend_snapshots.id` (`ON DELETE CASCADE`), `concept_id -> trend_concepts.id` (`ON DELETE RESTRICT`).
   - Uniqueness & Indexes: `uq_trend_snapshot_items_snapshot_concept` (`UNIQUE (snapshot_id, concept_id)`), `ix_trend_snapshot_items_snapshot_rank` (`(snapshot_id, market_rank)`), `ix_trend_snapshot_items_snapshot_stage` (`(snapshot_id, lifecycle_stage)`).
4. **`trend_product_links`** (`TrendProductLink` ORM model):
   - Columns: `id` (`Uuid` PK), `snapshot_item_id` (`Uuid`, `NOT NULL`), `product_id` (`Uuid`, `NOT NULL`), `match_score` (`Float`, `NOT NULL`), `match_reasons` (`JSONB`), `created_at`.
   - Check Constraints: `match_score >= 0.0 AND match_score <= 1.0`.
   - Foreign Keys: `snapshot_item_id -> trend_snapshot_items.id` (`ON DELETE CASCADE`), `product_id -> products.id` (`ON DELETE CASCADE`) (verified `products.id` is `Uuid` in `models.py`).
   - Uniqueness & Indexes: `uq_trend_product_links_item_product` (`UNIQUE (snapshot_item_id, product_id)`), `ix_trend_product_links_item_score` (`(snapshot_item_id, match_score DESC)`).

### 1.3 Repository Operations & Transaction Boundaries

- **Port**: `TrendIntelligenceRepository` protocol + typed record dataclasses in `backend/app/domain/ports/repositories.py`.
- **Implementation**: `TrendIntelligenceRepositorySQL` in `backend/app/infrastructure/db/repositories.py`.
- **Required Operations**:
  1. `upsert_concepts` / `seed_concepts` (idempotent `ON CONFLICT (slug)` for `FashionConceptExtractor.VOCABULARY` slugs).
  2. `create_processing_snapshot` (inserts `status = 'processing'`, `is_active = false`, `published_at = NULL`, next `revision_number`).
  3. `mark_snapshot_failed` (single transaction: `processing -> failed`, persists `failure_reason`, `source_coverage`, `succeeded_family_count`; `is_active = false`, `published_at = NULL`; prior `completed` snapshot untouched).
  4. `publish_snapshot_atomic` (single transaction: inserts `trend_snapshot_items` + `trend_product_links`, deactivates prior active `completed` snapshot for `(region, window_start, window_end)` by setting `is_active = false` and `superseded_by_snapshot_id = new_id` **without mutating `status = 'completed'` or item/link rows** per `DEC-T04`, and transitions new snapshot `processing -> completed`, `is_active = true`, `published_at = now()`, `supersedes_snapshot_id = prior_id`).
  5. `get_active_snapshot` (returns active `completed` snapshot for `region` for `DEC-T05` serving/fallback) and `get_snapshot_by_id` / `list_snapshot_items` (ordered by `market_rank` for deterministic cursor pagination).
- **Existing Code Conflicts**: None. `deps.py`, API routers, and Flutter clients do not need to be modified in M14.4-A.

---

## 2. Verification of M14.4-B — Pure-Domain Engine

### 2.1 Exact Pure-Domain Scope

M14.4-B implements the deterministic pure-Python trend engine (`backend/app/domain/services/trend_engine.py`, reusing `fashion_concept_extraction.py`, `media_attention.py`, and `search_interest.py` contracts) covering:
1. **Canonical Domain Contracts**: `EvidenceFamily` enum (`creator_media_attention`, `search_interest`, `editorial_attention`), `LifecycleStage` 5-state enum (`insufficient_evidence`, `emerging`, `rising`, `plateau`, `declining`), typed observation/result dataclasses, and `ScoringPolicy` configuration object (marking all numerical parameters `CALIBRATION REQUIRED`).
2. **Evidence-Family Classification & Independence (`DEC-T01`)**: Classifies observations by family; rejects `catalog_operational` and first-party user signals from market-evidence counts; counts multiple records/channels/queries in one family as **1** family.
3. **Freshness & Data-Quality Evaluation**: Evaluates observation volume, source/channel diversity, completeness (`present` vs. `missing`/`suppressed`/`invalid`), and age relative to `window_end`.
4. **Popularity Semantics**: User-invariant regional attention magnitude within the observation window.
5. **Signed Growth-Ratio Velocity (`DEC-T02`)**: `(current - baseline) / baseline` when `baseline > 0`; explicitly `None` when baseline is `0` or missing.
6. **Missing vs. Zero Semantics**: Preserves `None` vs. `0`; never imputes unavailable families as `0`.
7. **Confidence Semantics**: Deterministic `[0.0, 1.0]` reliability score parameterized by `ScoringPolicy` (no hardcoded/approved final weights or caps).
8. **Lifecycle Classification (`DEC-T03`)**: Assigns `insufficient_evidence`, `emerging`, `rising`, `plateau`, or `declining`; missing data degrades to `insufficient_evidence` (never fabricating `plateau` or `declining`); `declining` flagged as hidden/demoted in default feed.
9. **Publication-Gate Validation (`DEC-T01`, `DEC-T05`)**: Enforces `>= 2` independent market-evidence families, non-fixture/non-synthetic source check, and quality/confidence gate.

### 2.2 Dependency Isolation

M14.4-B can be implemented and unit-tested **100% offline** with **zero** database, API, Flutter, or external provider dependencies. No scoring weights, lifecycle thresholds, or confidence caps are approved or frozen by M14.4-B.

---

## 3. Resolution & Classification of Critical Contract Conflicts

| Issue / Contract Point | Verified Repository State | Classification | Resolution Path |
|---|---|---|---|
| **`schemas/trending.py:33` non-null `velocity: float` vs. `DEC-T02` nullable velocity** | `TrendItemSchema.velocity` is `float` (non-nullable), whereas `DEC-T02` requires `None` on zero/missing baseline. | **Can be resolved in a later milestone** (`M14.4-E`) | Update `TrendItemSchema.velocity` to `Optional[float] = None` when `/v1/trending` is backed by the canonical engine in `M14.4-E`. Does not block M14.4-A or M14.4-B. |
| **`discovery.py:525` guest authentication alignment (`DEC-T06`)** | `get_discovery_trending` uses `Depends(get_current_user_id)` (401 without Bearer). | **Can be resolved in a later milestone** (`M14.4-E`) | Switch to `Depends(get_optional_user_id)` in `M14.4-E` when canonical API is wired. Does not block M14.4-A or M14.4-B. |
| **`trending.py:76,94` compatibility endpoint authentication (`DEC-T06`)** | `get_trending` and `get_trend_detail` use `Depends(get_current_user_id)`. | **Can be resolved in a later milestone** (`M14.4-E`) | Switch to `Depends(get_optional_user_id)` in `M14.4-E`. Does not block M14.4-A or M14.4-B. |
| **`discover_client.dart:381` guest access (`DEC-T06`)** | `DiscoverClient.getTrending` passes `_headersFor(requireAuth: true)`. | **Can be resolved in a later milestone** (`M14.4-F`) | Switch to optional Bearer token in `M14.4-F` alongside Flutter DTO consolidation. Does not block M14.4-A or M14.4-B. |
| **Snapshot failure & cold-start behavior (`DEC-T05`)** | Frozen in `M14_3_3` §7.2–7.3 & §10.2: failed runs persist `status = 'failed'`, never mint empty `completed` snapshots; API returns `cold_start_unavailable`. | **Documentation clarification only (already resolved in M14.3.4)** | Enforced at DB/repo layer in `M14.4-A` (`ck_trend_snapshots_published_completed`), publisher in `M14.4-D`, API in `M14.4-E`. No blocker. |
| **`DEC-T05` previous-valid-snapshot fallback** | Frozen in `M14_3_3` §7.3: on gate/provider failure, serve last active `completed` snapshot with `isStale = true`. | **Documentation clarification only (already resolved)** | `uq_trend_snapshots_active_window` + `get_active_snapshot` in `M14.4-A`; serving fallback in `M14.4-D`/`M14.4-E`. No blocker. |
| **`DEC-T04` immutable snapshot revisions** | Frozen in `M14_3_3` §7.2 & §7.4: never overwrite `completed` snapshots or items/links; increment `revision_number`. | **Documentation clarification only (already resolved)** | Enforced by `M14.4-A` schema constraints (`ON DELETE RESTRICT` self-FKs) and `publish_snapshot_atomic`. No blocker. |

**Result**: Zero unresolved conflicts block **M14.4-A** or **M14.4-B**.

---

## 4. A/B Execution Order Analysis

- **Independence**: Technically, `M14.4-A` (DB schema + repository) and `M14.4-B` (pure-domain engine) touch disjoint files and have no runtime circular dependency.
- **Integration Risk of Parallel Execution**: Running `M14.4-A` and `M14.4-B` in parallel risks subtle drift in field names, enum values, nullability (`velocity`, `freshness_hours`), and record shapes between `domain/ports/repositories.py` and `domain/services/trend_engine.py`, and widens the unreviewed change surface.
- **Recommended Order**: **Sequential — `M14.4-A` first, then `M14.4-B`**.
  - **Why `M14.4-A` first**:
    1. Matches `M14_3_3` §14 (Phase 1 before Phase 2) and `M14_4_1` §9.
    2. Freezes the canonical persistence tables, check constraints, enum values, and repository port records (`TrendConceptRecord`, `TrendSnapshotRecord`, `TrendSnapshotItemRecord`, `TrendProductLinkRecord`) before the domain engine is written.
    3. Carries zero external, legal (`DEC-T07`), or calibration (`CALIBRATION REQUIRED`) blockers, is 100% additive, and has a clean `alembic downgrade 0041` rollback.

---

## 5. Proposed First-Milestone Authorization Scope (M14.4-A)

- **Milestone Identifier**: `M14.4-A` — Canonical Trend Intelligence Schema & Repository
- **Exact Objective**: Add the four canonical Trend Intelligence database tables (`trend_concepts`, `trend_snapshots`, `trend_snapshot_items`, `trend_product_links`), SQLAlchemy ORM models, `TrendIntelligenceRepository` port and SQL implementation, concept seeding from `FashionConceptExtractor.VOCABULARY`, and Alembic migration `0042` with full upgrade/rollback verification.
- **In-Scope Components**:
  - Alembic migration `0042` (`down_revision = "0041"`).
  - SQLAlchemy models (`TrendConcept`, `TrendSnapshot`, `TrendSnapshotItem`, `TrendProductLink`) and relationships.
  - Repository port dataclasses & `TrendIntelligenceRepository` protocol (`domain/ports/repositories.py`).
  - `TrendIntelligenceRepositorySQL` (`infrastructure/db/repositories.py`) implementing `upsert_concepts`/`seed_concepts`, `create_processing_snapshot`, `mark_snapshot_failed`, `publish_snapshot_atomic` (immutable revision swap per `DEC-T04`), `get_active_snapshot`, `get_snapshot_by_id`, `list_snapshot_items`.
  - Test harness truncation list and `0041 -> 0042` head-pin updates.
- **Expected New Files**:
  - `backend/alembic/versions/0042_trend_intelligence_snapshots.py`
  - `backend/tests/test_m14_4a_trend_schema_repository.py`
- **Expected Modified Files**:
  - `backend/app/infrastructure/db/models.py`
  - `backend/app/domain/ports/repositories.py`
  - `backend/app/infrastructure/db/repositories.py`
  - `backend/tests/conftest.py`
  - `backend/tests/test_c10_analysis_idempotency.py`
  - `backend/tests/test_m8a_events_foundation.py`
  - `backend/tests/test_ephemeral_analysis.py`
- **Explicit Exclusions**:
  - No `M14.4-B` domain scoring/lifecycle engine (`domain/services/trend_engine.py`).
  - No `M14.4-C` provider stabilization, live provider calls, `DEC-T07` retention changes, or numerical calibration.
  - No `M14.4-D` snapshot publisher orchestration or background jobs.
  - No `M14.4-E` API router/schema/deps changes (`discovery.py`, `trending.py`, `trend_analysis.py`, `deps.py`).
  - No `M14.4-F` Flutter client or UI changes.
  - No modifications to existing tables (`products`, `raw_source_records`, `user_state`, etc.).
- **Required Tests**:
  - PostgreSQL integration tests on disposable DB verifying: all constraints (`uq_*`, `ck_*`, `uq_trend_snapshots_active_window` partial unique index), FK cascade/restrict behavior, nullable `velocity` (`None` preserved), `processing -> failed` transition, `processing -> completed` atomic swap preserving prior `completed` snapshot immutability (`DEC-T04`), `revision_number` increment, `get_active_snapshot` fallback readiness (`DEC-T05`), and concept seeding.
  - Migration upgrade/rollback test: `0041 -> 0042 -> 0041 -> 0042` cleanly dropping and recreating all 4 tables.
  - Existing head-pin tests (`test_c10_analysis_idempotency.py`, `test_m8a_events_foundation.py`, `test_ephemeral_analysis.py`) passing with `"0042"`.
- **Acceptance Criteria**:
  1. Single Alembic head at `0042` with clean `upgrade()` and `downgrade()`.
  2. All 4 tables, indexes, and constraints match `M14_3_3` §7.2–7.4 exactly.
  3. Re-publishing for the same `(region, window_start, window_end)` increments `revision_number`, sets `is_active = false` + `superseded_by_snapshot_id` on the prior snapshot without mutating its `status = 'completed'` or its `trend_snapshot_items` / `trend_product_links`.
  4. Failed runs persist `status = 'failed'`, `published_at = NULL`, `is_active = false`, and never displace the active `completed` snapshot.
  5. Zero changes to API, Flutter, or existing domain/provider behavior.
- **Migration & Rollback Requirements**:
  - Purely additive migration `0042` (`down_revision = "0041"`).
  - Rollback via `alembic downgrade 0041` drops `trend_product_links`, `trend_snapshot_items`, `trend_snapshots`, `trend_concepts` in reverse dependency order with zero impact on existing tables.
- **Safety Checks**:
  - Run tests only against disposable PostgreSQL (`fansivibe_disposable_test`), never production DB.
  - Zero external network/provider calls, zero secret logging, `git diff --check` clean.
- **Completion Evidence Required**:
  - Exact file list, `compileall` exit 0, disposable-DB pytest output for `test_m14_4a_trend_schema_repository.py` + head-pin tests, Alembic `0042 -> 0041 -> 0042` verification output, `git diff --check` output, and `CURRENT_STATE.md` update.

