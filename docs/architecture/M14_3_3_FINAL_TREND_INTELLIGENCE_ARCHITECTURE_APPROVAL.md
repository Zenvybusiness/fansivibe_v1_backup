# M14.3.3 — Final Trend Intelligence Architecture Approval & Contract Freeze

**Document Identifier**: `docs/architecture/M14_3_3_FINAL_TREND_INTELLIGENCE_ARCHITECTURE_APPROVAL.md`  
**Milestone**: M14.3.3 — Final Architecture Approval & Contract Freeze (Updated in **M14.3.4** to resolve audit documentation gaps `GAP-01`–`GAP-04`)  
**Status**: **FROZEN CONTRACT** (Architecture & Semantic Contracts Approved; Implementation **NOT AUTHORIZED**)  
**Inputs Reconciled**:
- M14.3.1 — Final Trend Intelligence Architecture & Contract Decision Record *(historical investigation record referenced by M14.3.3; standalone file not present in repository — see M14.3.4 `GAP-04`)*
- M14.3.2 — Final Trend Intelligence Contract Corrections & Owner Decision Record *(historical investigation record referenced by M14.3.3; standalone file not present in repository — see M14.3.4 `GAP-04`)*
- Explicit Owner Decisions (`DEC-T01` through `DEC-T08`)
- M14.3.3 Audit & M14.3.4 Corrections (`M14_3_3_FINAL_ARCHITECTURE_AUDIT_REPORT.md`, `M14_3_4_ARCHITECTURE_DOCUMENTATION_CORRECTION_REPORT.md`)
- Repository & Documentation Baseline (`docs/architecture/TRENDING_ARCHITECTURE_DECISION.md`, `docs/architecture/TRENDING_PROVIDER_VALIDATION.md`, `docs/architecture/TRENDING_PROVIDER_ACCESS_MATRIX.md`, `docs/architecture/D8_GOOGLE_TRENDS_INTEGRATION_READINESS.md`, `docs/architecture/D9A_GOOGLE_TRENDS_IMPLEMENTATION_PREP.md`, `docs/validation/M14_TRENDING_REPORT.md`, and verified backend/Flutter source code)

**Status Classification Legend**:
- **OWNER-APPROVED**: Binding product/architecture decision explicitly approved by the owner (`DEC-T01`–`DEC-T08`).
- **VERIFIED**: Directly observed in repository files, schemas, or recorded validation outputs.
- **FROZEN CONTRACT**: Canonical semantic, data, API, or client boundary locked for M14.4+ implementation.
- **CALIBRATION REQUIRED**: Numerical parameter, weight, threshold, or cap intentionally left unapproved pending live-data calibration.
- **EXTERNAL VERIFICATION BLOCKED**: Blocked on third-party policy/legal verification before retention or usage rules can be finalized.
- **NOT AUTHORIZED**: Implementation, migrations, live provider activation, or M14.4 execution not yet authorized by the owner.

---

## 1. Executive Approval Summary

This document formalizes the **OWNER-APPROVED** Fansivibe Trend Intelligence architecture and establishes the **FROZEN CONTRACT** for all domain boundaries, scoring semantics, lifecycle states, snapshot persistence, personalization, product matching, API routes, and Flutter client consolidation prior to implementation.

**Key Outcomes**:
1. **Single Canonical Engine**: Fansivibe will consolidate the split M14 stateless prototype (`backend/app/trending/domain.py`, `backend/app/api/routers/trending.py`) and D6/D7/TRENDING-02 catalog/video pipelines (`backend/app/domain/services/trends.py`, `backend/app/application/trends.py`, `backend/app/application/fashion_video_trends.py`, `backend/app/api/routers/discovery.py`) into **one shared Trend Intelligence engine and canonical repository** (**FROZEN CONTRACT**).
2. **Strict Evidence & Publication Gates**: Publication requires at least **two independent market-evidence families** (`DEC-T01`, **OWNER-APPROVED**) and passage of all quality/evidence gates (`DEC-T05`, **OWNER-APPROVED**). Commerce availability and first-party telemetry can never independently make a trend publishable.
3. **Immutable Snapshots & Fail-Closed Serving**: Trend publication writes immutable revisioned `TrendSnapshot` records (`DEC-T04`, **OWNER-APPROVED**). If fewer than two independent evidence families succeed or gates fail, no new snapshot is published and the system serves the last valid snapshot with explicit staleness metadata (`DEC-T05`, **OWNER-APPROVED**).
4. **Separate Personalization & Guest Access**: Market-wide trends are guest-accessible (`DEC-T06`, **OWNER-APPROVED**) and strictly invariant to user data. Personalized re-ranking requires authentication (`DEC-T06`, **OWNER-APPROVED**), operates only over eligible market-wide trends, and reuses existing personalization contracts without adding redundant user model fields (**FROZEN CONTRACT**).
5. **Explicit Blockers Preserved**: Numerical scoring weights/thresholds remain **CALIBRATION REQUIRED**. Long-term YouTube-derived historical retention (`DEC-T07`) remains **EXTERNAL VERIFICATION BLOCKED**. Implementation (M14.4) remains **NOT AUTHORIZED** until explicit owner sign-off.

---

## 2. Owner Decision Register

All eight decisions below are **OWNER-APPROVED** and binding. Earlier assistant recommendations or alternative options are superseded wherever they conflict.

| Decision ID | Owner Choice | Status | Binding Contract |
|---|---|---|---|
| **DEC-T01** | **A** | **OWNER-APPROVED** | Require at least **two independent market-evidence families** for publication. |
| **DEC-T02** | **A** | **OWNER-APPROVED** | **Signed growth-ratio velocity**; `None` for zero or missing baseline. |
| **DEC-T03** | **A** | **OWNER-APPROVED** | Publish `emerging`, `rising`, and `plateau`; **hide or demote `declining`** in the default feed. |
| **DEC-T04** | **A** | **OWNER-APPROVED** | **Immutable snapshot revisions**; never overwrite published snapshots. |
| **DEC-T05** | **B** | **OWNER-APPROVED** | Publish only when at least two independent evidence families succeed and all publication gates pass. Otherwise **serve the last valid snapshot**. |
| **DEC-T06** | **A** | **OWNER-APPROVED** | **Guest access** for market-wide trends; **authentication required** for personalized ranking. |
| **DEC-T07** | **C** | **OWNER-APPROVED** (`EXTERNAL VERIFICATION BLOCKED`) | **External policy/legal verification required** before approving long-term YouTube-derived historical retention. |
| **DEC-T08** | **A** | **OWNER-APPROVED** | `GET /v1/discovery/trending` is **canonical**; `GET /v1/trending` remains a **backward-compatible alias** during migration. |

---

## 3. Canonical Architecture

**Status**: **FROZEN CONTRACT**

Fansivibe standardizes on **one shared Trend Intelligence engine** and **one canonical Trend repository**, eliminating the current architectural split between:
- `backend/app/trending/domain.py` + `backend/app/api/routers/trending.py` (stateless M14 prototype), and
- `backend/app/domain/services/trends.py` + `backend/app/application/trends.py` + `backend/app/application/fashion_video_trends.py` + `backend/app/api/routers/discovery.py` (D6/D7/TRENDING-02 pipelines) (**VERIFIED**).

### 3.1 Canonical Processing Pipeline

```text
Authorized providers
  → Collection and provenance
  → Canonical TrendConcept registry
  → Independent signal-family aggregation
  → Market-wide scoring and evidence gates
  → Lifecycle classification
  → Immutable regional TrendSnapshots
  → Market-wide ranking
  → Separate personalization layer
  → Canonical API (GET /v1/discovery/trending; alias GET /v1/trending)
  → Flutter HomeScreen and DiscoverScreen
```

### 3.2 Architectural Separation Invariants

1. **Market-Wide Invariance**: Market-wide metrics (`popularity_score`, `velocity`, `confidence`, lifecycle stage, and global rank) must **never** depend on individual user preferences, wardrobe items, discovery events, or feedback (**FROZEN CONTRACT**).
2. **Personalization Boundary**: Personalization is a strictly downstream, read-time (or user-scoped) layer that **only re-ranks eligible market-wide trends** from a published `TrendSnapshot`. It never promotes `insufficient_evidence` concepts, never alters market-wide scores, and never mutates snapshot records (**FROZEN CONTRACT**).
3. **Deterministic Core**: Concept extraction (`FashionConceptExtractor` in `backend/app/domain/services/fashion_concept_extraction.py`), aggregation, scoring, and lifecycle classification remain deterministic pure-domain logic; LLMs never invent trend labels, scores, or lifecycle stages (**VERIFIED** / **FROZEN CONTRACT**).

### 3.3 Disposition of D7 Analysis Router (`GET /v1/trends/analysis`)

**Status**: **FROZEN CONTRACT** (Added in M14.3.4, `GAP-03`)

- **Existing Artifact (**VERIFIED**)**: `backend/app/api/routers/trend_analysis.py` exposes `GET /v1/trends/analysis` (`TrendAnalysisResponse`), an authenticated read-only endpoint over D6 `AnalyzeTrends` (`backend/app/application/trends.py`) that reports window-level `catalog_activity` candidates, `publishedCandidates`, `TrendSignalSchema` components, and FFO `trend.schema.json` validation diagnostics.
- **Approved Disposition**:
  1. **Retain as an authenticated internal diagnostic/audit endpoint** — do **not** silently remove existing functionality.
  2. **Adapt to the unified Trend Intelligence engine** in M14.4+ so diagnostic candidate/gate inspection reads from the single canonical engine and repository rather than maintaining a divergent D6/D7 pipeline.
  3. **Deprecate only after** backward compatibility and audit requirements (window-scoped candidate qualification/exclusion reasons and FFO schema audit parity) are satisfied by canonical observability/audit tooling.
- **Relationship to Canonical & Alias Feeds**:
  - `GET /v1/discovery/trending` (`DEC-T08`) is the **canonical consumer-facing Trend Intelligence endpoint** (guest market-wide + authenticated personalized).
  - `GET /v1/trending` (`DEC-T08`) is the **backward-compatible consumer-facing alias** during Flutter client migration.
  - `GET /v1/trends/analysis` is **not** a consumer feed; it remains an authenticated internal diagnostic/audit endpoint.

---

## 4. Signal Family Contracts

**Status**: **FROZEN CONTRACT**

### 4.1 Signal Taxonomy & Boundaries

| Signal Class | Permitted Signal Families | Semantic Meaning | Publication Authority |
|---|---|---|---|
| **Market Evidence** | 1. **Creator / media attention** (e.g., YouTube fashion video upload/engagement velocity, GDELT editorial/media attention)<br>2. **Search interest** (e.g., Google Trends search momentum)<br>3. **Editorial attention** (curated/editorial media coverage) | Macro-level cultural and consumer attention signals within a region and window. | **Eligible** to contribute toward the `>= 2` independent market-evidence family gate (`DEC-T01`). |
| **Commerce Availability** | Retail catalog supply, listing availability, price, and stock status (e.g., Flipkart, Amazon.in). | Operational/supply facts (`catalog_operational` in `backend/app/domain/services/trends.py`). **Never direct consumer demand.** | **Cannot** independently make a trend publishable; cannot substitute for a market-evidence family. |
| **First-Party User Signals** | Impressions, clicks, saves, offer clicks, outfit interactions (`POST /v1/discovery/events`, `learning_signals`, `saved_looks`). | Individual user engagement and affinity. | **Owner-scoped personalization and internal telemetry only in V1.** Zero cross-user behavioral contribution to market-wide ranking in V1. |

### 4.2 Independence Rule (`DEC-T01`)

- A trend concept requires evidence from **at least two independent market-evidence families** to pass publication gating (**OWNER-APPROVED**).
- Multiple queries, records, videos, articles, or channels within **one** family (e.g., 20 YouTube videos across 5 channels, or 10 GDELT queries) constitute **one** family, not multiple independent families (**FROZEN CONTRACT**).
- Existing `DEMAND_SIGNAL_AVAILABLE = False` in `backend/app/domain/services/trends.py` (**VERIFIED**) remains respected until authorized multi-family market evidence is wired and calibrated.

---

## 5. Scoring Semantics

**Status**: **FROZEN CONTRACT** (Semantics) / **CALIBRATION REQUIRED** (Numerical Weights, Thresholds, Caps)

### 5.1 Canonical Metric Definitions

| Metric | Semantic Definition | Scope |
|---|---|---|
| **`popularity_score`** | Normalized magnitude of observed market attention within the regional observation window. | Market-wide (user-invariant) |
| **`velocity`** | **Signed growth ratio** over comparable time windows (`DEC-T02`, **OWNER-APPROVED**). Returns **`None`** when the baseline period is zero or missing. | Market-wide (user-invariant) |
| **`confidence`** | Reliability of the trend evidence, reflecting source independence, freshness, completeness, and observation volume. | Market-wide (user-invariant) |
| **`personal_relevance_score`** | User-specific alignment computed by the separate personalization layer over eligible market-wide trends. | User-scoped (never persisted in global snapshots) |

### 5.2 Missing-Data & Zero-Baseline Semantics

1. **Missing != Zero**: Missing observations are **not** zero observations. Absent metrics (e.g., `view_count = None` in `ExtractedVideoConcept`, `value_status in {'missing', 'suppressed', 'invalid'}` in D8/D9A) must remain explicitly `None` / unavailable (**FROZEN CONTRACT**; consistent with `backend/app/domain/services/fashion_video_aggregation.py` **VERIFIED**).
2. **Unavailable Families**: Unavailable signal families must be represented explicitly in coverage/status metadata and **must not be imputed as zero** (**FROZEN CONTRACT**).
3. **Zero/Missing Baseline Velocity (`DEC-T02`)**: When the earlier comparable sub-window has zero or missing observations, `velocity` must be `None` (never `+100%`, `0.0`, or infinity) (**OWNER-APPROVED**).

### 5.3 Uncalibrated Parameters

- **No numerical weights, thresholds, decay half-lives, or confidence caps** are approved by M14.3.3.
- Existing heuristic constants in `backend/app/domain/services/trends.py` (`VOLUME_TARGET`, `SOURCE_TARGET`, `FRESH_HOURS`, `STALE_HOURS`, `MIN_OBSERVATIONS`, `GROWTH_RISING`, `GROWTH_DECLINING`, `MIN_PUBLISH_CONFIDENCE`) and `backend/app/domain/services/fashion_video_aggregation.py` (`MIN_VIDEOS`, etc.) (**VERIFIED**) are uncalibrated placeholders only and remain **CALIBRATION REQUIRED** prior to production publication.

---

## 6. Lifecycle Semantics

**Status**: **FROZEN CONTRACT** (Enum & Visibility) / **CALIBRATION REQUIRED** (Numerical Transitions)

### 6.1 Canonical Lifecycle Enum

1. `insufficient_evidence`
2. `emerging`
3. `rising`
4. `plateau`
5. `declining`

*(Note: `fashion_video_aggregation.py` and `trends.py` currently define `insufficient_evidence`, `rising`, `plateau`, and `declining` (**VERIFIED**); `emerging` is added to the canonical frozen enum for M14.4+.)*

### 6.2 Publication & Default Feed Visibility (`DEC-T03`)

| Lifecycle Stage | Publishable? | Default Feed Visibility (`DEC-T03`) | Notes |
|---|---|---|---|
| `insufficient_evidence` | **Never** | Excluded | Must never be promoted by personalization or commerce availability. |
| `emerging` | **Yes** (when evidence gates pass) | **Published** | Early upward momentum meeting multi-family evidence gates. |
| `rising` | **Yes** (when evidence gates pass) | **Published** | Sustained positive velocity meeting evidence gates. |
| `plateau` | **Yes** (when evidence gates pass) | **Published** | Stabilized high-attention trend meeting evidence gates. |
| `declining` | Retained for historical analysis | **Hidden or demoted** in default feed | Retained in immutable snapshots for historical analysis; not shown as active default trend. |

### 6.3 Missing-Data Transition Guard

- **Missing observations must not fabricate `plateau` or `declining` transitions** (**FROZEN CONTRACT**). If an observation window lacks required data, the concept degrades to `insufficient_evidence` (or preserves explicit missing/unavailable status) rather than inferring a slowdown or decline.
- Exact numerical boundaries separating `emerging`, `rising`, `plateau`, and `declining` remain **CALIBRATION REQUIRED**.

---

## 7. Snapshot and Persistence Contracts

**Status**: **FROZEN CONTRACT** (Schema Contracts; **No migrations created in M14.3.3**)

### 7.1 Canonical Tables

1. `trend_concepts`
2. `trend_snapshots`
3. `trend_snapshot_items`
4. `trend_product_links`

*(See Section 11 for the exact reconciliation with M14.3.2 historical investigation notes and prior M14.1/M13 schema drafts.)*

### 7.2 Snapshot Requirements (`DEC-T04`, `DEC-T05`)

Every `TrendSnapshot` (`trend_snapshots`) must persist:
- **Immutable UUID snapshot ID** (`id`).
- **Region and comparable observation window** (`region`, `window_start`, `window_end`).
- **Versioning metadata**: `taxonomy_version`, `scoring_version`, `retention_policy_version`.
- **`generated_at` timestamp** (UTC) and **`published_at` timestamp** (nullable UTC; set only when execution status reaches `completed`).
- **Source coverage and collection status** (explicitly recording which independent evidence families succeeded, failed, or were unavailable).
- **Execution status (`status`) vs. publication/supersession metadata** (`revision_number`, `supersedes_snapshot_id`, `superseded_by_snapshot_id`, `is_active`):
  - **Allowed `status` enum values**: `processing`, `completed`, `failed`.
  - **Allowed transitions**:
    - `processing` → `completed` (**terminal execution state**): All publication gates and `>= 2` independent market-evidence family checks passed (`DEC-T05`). Sets `published_at`, marks this revision active for `(region, window_start, window_end)`, and sets `superseded_by_snapshot_id` on the prior active `completed` snapshot (if any) without mutating the prior snapshot's `status` (`completed` remains immutable) or item/score rows (`DEC-T04`).
    - `processing` → `failed` (**terminal execution state**): Fewer than two independent evidence families succeeded, providers were unavailable, collection failed, or a publication gate failed (`DEC-T05`). `published_at` remains `NULL`; `is_active` remains `False`; never servable.
    - No transitions out of `completed` or `failed`. Corrections or re-runs always create a new immutable `trend_snapshots` row with incremented `revision_number` (`DEC-T04`, **OWNER-APPROVED**).
- **Stable pagination bound to `snapshot_id`**: Cursor/page reads must pin to a specific `snapshot_id` so concurrent snapshot publication cannot cause item drift, duplicates, or skipped ranks.

### 7.3 Publication, Fallback, and Cold-Start Gate (`DEC-T05`)

- **Gate Pass**: A new `TrendSnapshot` transitions to `completed` and becomes the active servable snapshot **only** when at least **two independent market-evidence families** succeed **and** all evidence and quality gates pass (**OWNER-APPROVED**).
- **Gate Fail / Partial Outage (With Prior Valid Snapshot)**: When fewer than two independent evidence families succeed, all providers are unavailable, or collection/gate validation fails, the current run transitions to `failed` (non-servable). **Do not publish a new snapshot.** Continue serving the **last valid `completed` snapshot** with explicit staleness metadata (`isStale = true`, `staleReason`, `snapshotAgeSeconds`, `generatedAt`) (**OWNER-APPROVED**).
- **Cold-Start Behavior (No Prior Valid Snapshot)**: When no valid `completed` snapshot exists (due to no eligible market evidence, fewer than two independent evidence families, all providers unavailable, or collection failure on initial run):
  - **Do not fabricate empty successful trend results** or mint a `completed` snapshot with `items = []` to mask missing evidence.
  - Record the failed attempt as `status = 'failed'` with explicit failure/coverage metadata.
  - At the API layer (§10.1), return an explicit cold-start unavailable response (`snapshotId = null`, `snapshotStatus = "cold_start_unavailable"`, `isStale = true`, `staleReason`, `items = []`, `hasNext = false`, `nextCursor = null`) with zero fabricated trend items or scores.

### 7.4 Natural Uniqueness, Foreign Keys, and Referential Integrity

*(No migrations created in M14.3.3/M14.3.4; contracts below govern M14.4 schema planning.)*

| Table | Natural Uniqueness Constraint | Foreign Keys & Referential Integrity | Required Indexes |
|---|---|---|---|
| **`trend_concepts`** | `UNIQUE (slug)` (canonical normalized concept identifier; `taxonomy_version` recorded on concept and pinned on snapshot) | Referenced by `trend_snapshot_items.concept_id` | Index on `(category, slug)` |
| **`trend_snapshots`** | `UNIQUE (region, window_start, window_end, taxonomy_version, scoring_version, revision_number)` | Self-referential `supersedes_snapshot_id -> trend_snapshots.id` (`ON DELETE RESTRICT`), `superseded_by_snapshot_id -> trend_snapshots.id` (`ON DELETE RESTRICT`) | Partial unique index ensuring at most one active published snapshot per `(region, window_start, window_end)` (`WHERE status = 'completed' AND is_active = true`); index on `(region, status, published_at DESC)` |
| **`trend_snapshot_items`** | `UNIQUE (snapshot_id, concept_id)` (one row per concept per immutable snapshot) | `snapshot_id -> trend_snapshots.id` (`ON DELETE CASCADE`); `concept_id -> trend_concepts.id` (`ON DELETE RESTRICT`) | Index on `(snapshot_id, market_rank)` for deterministic cursor pagination; index on `(snapshot_id, lifecycle_stage)` |
| **`trend_product_links`** | `UNIQUE (snapshot_item_id, product_id)` (snapshot-scoped product matches preserve historical immutability per `DEC-T04`) | `snapshot_item_id -> trend_snapshot_items.id` (`ON DELETE CASCADE`); `product_id -> products.id` (`ON DELETE CASCADE`) | Index on `(snapshot_item_id, match_score DESC)` |

---

## 8. Personalization Contracts

**Status**: **FROZEN CONTRACT**

### 8.1 Reused Repository Contracts (**VERIFIED**)

The Trend Intelligence personalization layer must reuse existing Fansivibe domain/application contracts rather than duplicating user preference or wardrobe logic:
- `UserState` (`backend/app/infrastructure/db/models.py`, `UserStateRepository` in `backend/app/domain/ports/repositories.py`)
- `PersonalizationPreferences` (`backend/app/domain/services/personalization.py`)
- `resolve_vibe_attributes()` (`backend/app/domain/services/vibe_mapping.py`)
- `WardrobeAffinityContext` (`backend/app/domain/services/personalization.py`)
- `PersonalizeForYou` (`backend/app/application/for_you.py`)
- `AssembleCompleteLooks` (`backend/app/application/complete_looks.py`)

### 8.2 Binding Personalization Rules

1. **Hard Exclusions Before Scoring**: Excluded categories, brands, or hard constraints are filtered before computing `personal_relevance_score` (**FROZEN CONTRACT**, matching `PersonalizeForYou` invariant).
2. **Neutral Missing Profile Attributes**: Missing profile or style attributes remain neutral (`0` adjustment) — never penalized or fabricated (**FROZEN CONTRACT**).
3. **Wardrobe Complementarity, Not Exclusion**: Missing wardrobe categories are **not** automatic exclusions; owned wardrobe items can improve relevance via complementarity (**FROZEN CONTRACT**).
4. **Budget & Price Constraints**: Budget and price constraints (`min_price`, `max_price`, `currency`) apply to matched products/offers (`TrendProductLink`) where supported (**FROZEN CONTRACT**).
5. **Guest & Cold-Start Behavior**: Guest and cold-start users receive **market-wide ordering** (`DEC-T06`, **OWNER-APPROVED**).
6. **Immutability of Global State**: Personalization **never** modifies market-wide metrics or global `TrendSnapshot` / `TrendSnapshotItem` records (**FROZEN CONTRACT**).
7. **No Redundant User Model Fields**: No redundant `User` or `UserState` model fields may be introduced without a separate owner-approved requirement (**FROZEN CONTRACT**).

---

## 9. Product Matching Contracts

**Status**: **FROZEN CONTRACT**

### 9.1 Reused Matcher (**VERIFIED**)

- Reuse `CatalogConceptMatcher` (`backend/app/domain/services/catalog_concept_matcher.py`), which already enforces fixture exclusion (`attributes["fixture"] = True` / `attributes["synthetic"] = True`), category/attribute alignment, non-fabrication of price/stock/offers, and confidence separation (**VERIFIED**).

### 9.2 Strict Separation of Concerns

The contract strictly separates five independent states:
1. **Trend publication eligibility** (governed by multi-family market evidence gates).
2. **Product matching eligibility** (concept-to-catalog attribute compatibility).
3. **Product availability** (in-stock / active listing status).
4. **Price freshness** (24-hour refresh boundary per affiliate terms in `TRENDING_PROVIDER_ACCESS_MATRIX.md` **VERIFIED**).
5. **Affiliate offer validity** (valid merchant offer & tracked outbound link).

### 9.3 Binding Matching Invariants

- A published `TrendConcept` / `TrendSnapshotItem` **remains valid even when zero matching products are available** (`matched_products = []`) (**FROZEN CONTRACT**).
- Available products **cannot** independently make an unsupported trend publishable (**FROZEN CONTRACT**).
- **Product `match_score` and trend `confidence` remain strictly separate** (**FROZEN CONTRACT**).

---

## 10. API and Flutter Contracts

**Status**: **FROZEN CONTRACT**

### 10.1 Backend API Endpoints (`DEC-T08`, `DEC-T06`)

| Aspect | Canonical Contract | Compatibility Alias |
|---|---|---|
| **Endpoint** | `GET /v1/discovery/trending` (**OWNER-APPROVED**) | `GET /v1/trending` (and `GET /v1/trending/{trend_id}` during migration) |
| **Market-Wide Mode** | **Guest accessible** (`DEC-T06`, **OWNER-APPROVED**, via `get_optional_user_id`); regional shared ranking; zero user-specific inputs (`isPersonalized = false`, `personalRelevanceScore = null`). | Same canonical backing engine & snapshot once migrated. |
| **Personalized Mode** | **Authentication required** (`DEC-T06`, **OWNER-APPROVED**); user-specific ranking over eligible market-wide trends (`isPersonalized = true`, `personalRelevanceScore` populated); **no shared cache leakage** of private user context. | N/A (or authenticated passthrough). |
| **Pagination** | Cursor bound to immutable `snapshotId` (`nextCursor`, `hasNext`); deterministic ordering (`marketRank` in market-wide mode; personalized rank in auth mode); stable across concurrent snapshot publication. | Same snapshot-bound pagination contract. |
| **Error Behavior** | `401` on invalid/expired Bearer token; `422` on invalid query params, region, or malformed/mismatched `cursor`; `500`/`503` on database failure. Never fabricates mock/synthetic trends. | Same error contract. |

*(**Guest-Access Alignment — VERIFIED**): Currently, **both** `backend/app/api/routers/discovery.py:525` (`GET /v1/discovery/trending`) and `backend/app/api/routers/trending.py:76,94` (`GET /v1/trending`, `GET /v1/trending/{trend_id}`) enforce `Depends(get_current_user_id)` (401 without Bearer), and `DiscoverClient.getTrending` (`discover_client.dart:381`) passes `requireAuth: true`. In M14.4, both routers and the consolidated Flutter client must align to `DEC-T06` (`get_optional_user_id` for guest market-wide access; authentication required for personalized ranking).*

### 10.2 Unified Canonical Response DTO & Backward-Compatibility Mapping (`GAP-02`)

**Status**: **FROZEN CONTRACT** (All keys camelCase per API-19)

#### Canonical Envelope (`GET /v1/discovery/trending`)

| Field | Type | Required? | Market-Wide / Guest | Personalized (Auth) | Cold-Start (No Valid Snapshot) |
|---|---|---|---|---|---|
| `snapshotId` | `UUID \| null` | Required | Active `completed` snapshot UUID | Active `completed` snapshot UUID | `null` |
| `snapshotStatus` | `string` | Required | `"completed"` | `"completed"` | `"cold_start_unavailable"` |
| `region` | `string` | Required | Requested region (e.g., `"IN"`) | Requested region | Requested region |
| `windowStart` | `string \| null` | Required | ISO-8601 UTC | ISO-8601 UTC | `null` |
| `windowEnd` | `string \| null` | Required | ISO-8601 UTC | ISO-8601 UTC | `null` |
| `generatedAt` | `string \| null` | Required | Snapshot `generated_at` ISO-8601 | Snapshot `generated_at` ISO-8601 | `null` |
| `isStale` | `bool` | Required | `false` (fresh) or `true` (fallback `DEC-T05`) | `false` or `true` (fallback) | `true` |
| `staleReason` | `string \| null` | Optional (`null` if fresh) | `null` or failure reason | `null` or failure reason | `"no_valid_snapshot"` (or specific gate reason) |
| `snapshotAgeSeconds` | `int \| null` | Optional | Age in seconds | Age in seconds | `null` |
| `isPersonalized` | `bool` | Required | `false` | `true` | `false` |
| `isGuest` | `bool` | Required | `true` (if unauthenticated) | `false` | `true` or `false` |
| `sourceCoverage` | `int` | Required | Count of succeeding evidence families | Count of succeeding evidence families | `0` |
| `directDemandAvailable` | `bool` | Required | `true` when `>= 2` market families pass | `true` when `>= 2` market families pass | `false` |
| `limitations` | `list[string]` | Required | Truthful disclosures | Truthful disclosures | Explicit cold-start disclosure |
| `nextCursor` | `string \| null` | Required | Opaque cursor pinned to `snapshotId` or `null` | Opaque cursor pinned to `snapshotId` or `null` | `null` |
| `hasNext` | `bool` | Required | `bool` | `bool` | `false` |
| `items` | `list[CanonicalTrendItemSchema]` | Required | Published items (`emerging`, `rising`, `plateau`; `declining` hidden/demoted per `DEC-T03`) | Re-ranked published items | `[]` |

#### Canonical Item (`CanonicalTrendItemSchema`)

- **Required**: `trendId` (`string` canonical slug), `displayName` (`string`), `category` (`string`), `region` (`string`), `lifecycleStage` (`"emerging" | "rising" | "plateau" | "declining"`), `popularityScore` (`float`), `confidence` (`float`), `marketRank` (`int`), `supportingSignals` (`int`), `sources` (`list[string]`), `provenance` (`list[dict]`), `matchedProducts` (`list[MatchedProductSummarySchema]`).
- **Optional / Nullable**: `velocity` (`float | null` — `null` when baseline is zero/missing per `DEC-T02`), `personalRelevanceScore` (`float | null` — `null` in market-wide/guest mode; populated only when `isPersonalized = true`), `freshnessHours` (`float | null`), `explanation` (`DiscoveryTrendItemExplanationSchema | null`).

#### Backward-Compatibility Mapping (`TrendingFeed` & `DiscoveryTrendingResponse`)

| Canonical Field | Legacy `TrendingFeed` / `TrendItemSchema` (`schemas/trending.py`) | Legacy `DiscoveryTrendingResponse` / `DiscoveryTrendItemSchema` (`schemas/discovery.py`) | Migration Rule |
|---|---|---|---|
| `trendId` | `trendId` | `concept` | Alias projection maps `trendId` ↔ `concept`. |
| `displayName` | `displayName` | `canonicalName` | Alias projection maps `displayName` ↔ `canonicalName`. |
| `lifecycleStage` | *(absent)* | `catalogActivityStatus` | Canonical uses 5-state lifecycle enum (§6.1); alias omits or projects safely. |
| `velocity` | `velocity: float` (non-null) | `catalogGrowth: float \| null` | Canonical `velocity: float \| null` (`DEC-T02`); `/v1/trending` legacy alias must be updated or safely handle `null` before retiring `TrendingClient`. |
| `popularityScore` | *(absent)* | `strength: float \| null` | Canonical exposes `popularityScore` (`float`); alias may omit. |
| `matchedProducts` | `TrendProductSchema` (`externalId`, `priceInr`, `inStock`) | `MatchedProductSummarySchema` (`productId`, `price`, `availability`, `matchScore`, `matchReasons`) | Canonical uses `MatchedProductSummarySchema`; `/v1/trending` alias projects fields while preserving `null` for missing values. |
| `snapshotId`, `staleReason`, `snapshotAgeSeconds`, `nextCursor`, `hasNext`, `isPersonalized`, `personalRelevanceScore` | Only `isStale: bool = False`, `generatedAt`, `region` | Only `generatedAt`, `windowStart`, `windowEnd`, `sourceCoverage` | Additive on canonical `GET /v1/discovery/trending`; projected/omitted cleanly by `/v1/trending` alias until `TrendingClient` is consolidated. |

### 10.3 Flutter Client & UI Direction

- **Preserve Existing Screens**: Preserve existing `HomeScreen` (`newproject/flutter_application_1/lib/features/home/presentation/home_screen.dart`) and `DiscoverScreen` (`newproject/flutter_application_1/lib/features/discover/presentation/discover_screen.dart`) behavior during migration (**FROZEN CONTRACT**).
- **Consolidate Clients & DTOs**: Currently Flutter has two separate trending paths: `TrendingClient` (`lib/features/trending/data/trending_client.dart` calling `/v1/trending`, used by `HomeScreen`) and `DiscoverClient.getTrending` (`lib/features/discover/data/discover_client.dart` calling `/v1/discovery/trending`, used by `DiscoverScreen`) (**VERIFIED**). M14.4 must consolidate these clients and DTOs through the **canonical contract in §10.2** targeting `GET /v1/discovery/trending` (**FROZEN CONTRACT**).
- **UI Safety**: Avoid unrelated UI redesigns; preserve the Digital Atelier 65% visual / 35% content card proportions (**FROZEN CONTRACT**).

---

## 11. Canonical Naming Reconciliation

**Status**: **FROZEN CONTRACT** (No migrations created in M14.3.3)

| Canonical Domain Entity | Canonical DB Table | Superseded / Alternative Names (M14.3.2 & Prior Drafts) | Reconciliation Rule |
|---|---|---|---|
| **`TrendConcept`** | `trend_concepts` | `TrendEntity`, `trend_entities` (`TRENDING_PROVIDER_VALIDATION.md` §14) | **Use `TrendConcept` / `trend_concepts`**. Do not use competing `TrendEntity` terminology. |
| **`TrendSnapshot`** | `trend_snapshots` | `trend_snapshots` (`TRENDING_ARCHITECTURE_DECISION.md` §9, `TRENDING_PROVIDER_VALIDATION.md` §14) | Canonical name retained; extended with immutable revision, region, version, and coverage fields (§7.2). |
| **`TrendSnapshotItem`** | `trend_snapshot_items` | `trend_items` (`TRENDING_ARCHITECTURE_DECISION.md` §9, `TRENDING_PROVIDER_VALIDATION.md` §14) | **Use `TrendSnapshotItem` / `trend_snapshot_items`** to make snapshot ownership explicit. |
| **`TrendProductLink`** | `trend_product_links` | `trend_products` (`TRENDING_PROVIDER_VALIDATION.md` §14) / `MatchedProductSummarySchema` | **Use `TrendProductLink` / `trend_product_links`** for concept/snapshot-to-catalog links; product catalog records remain in existing `products` / offer tables. |
| *(Rejected / Not Created)* | *(None)* | `trend_sources` (`TRENDING_PROVIDER_VALIDATION.md` §14) | Source configuration remains in environment-driven `Settings` (`backend/app/config/settings.py`), not a separate `trend_sources` table (`TRENDING_ARCHITECTURE_DECISION.md` §9 **VERIFIED**). |

---

## 12. External Policy Blockers

### `DEC-T07` — YouTube-Derived Historical Retention

- **Status**: **EXTERNAL VERIFICATION BLOCKED** (`DEC-T07`, Option C, **OWNER-APPROVED**)
- **Repository Baseline (**VERIFIED**)**:
  - `backend/app/application/youtube_retention.py` and `DiscoveryRepositorySQL.prune_expired_source_records` (`backend/app/infrastructure/db/repositories.py`) enforce a strict **30-calendar-day ceiling** (`1 <= max_age_days <= 30`) on raw YouTube records in `raw_source_records` (`source="youtube_in"`), per YouTube API Services Developer Policies Section III.E / III.E.4 (`CURRENT_STATE.md` TRENDING-03A, **VERIFIED**).
- **Blocked Question**:
  - Whether **derived/aggregated** trend metrics, snapshot scores, or concept counts computed from YouTube API data may be retained indefinitely beyond 30 calendar days without refreshing or deleting the underlying YouTube-derived values.
- **Binding Constraints Until Resolved**:
  1. **Do not assume** that anonymized or aggregated YouTube-derived metrics are exempt from YouTube API Services Developer Policies Section III.E / III.E.4.
  2. **Do not authorize** indefinite retention of YouTube-derived snapshots or derived historical series.
  3. **Maintain conservative retention boundary**: Enforce the `<= 30` calendar-day refresh/purge boundary on YouTube-derived data and record `retention_policy_version` on every `TrendSnapshot` until external legal/policy counsel provides written verification.
- **Required External Verification**:
  - Formal legal/policy review of YouTube API Services Developer Policies Section III.E.4 regarding derived statistical aggregates (`popularity_score`, `velocity`, `confidence`, and `TrendSnapshotItem` history) when raw `raw_source_records` are pruned at 30 days.

---

## 13. Calibration and Provider Readiness Blockers

### 13.1 Scoring & Lifecycle Calibration (**CALIBRATION REQUIRED**)

The following numerical parameters are **not approved** and cannot be frozen until sufficient concurrent real-world multi-family evidence is collected and reviewed by the owner:
- Signal-family combination weights (e.g., creator/media attention vs. search interest vs. editorial attention).
- Normalization curves and confidence caps (`VOLUME_TARGET`, `SOURCE_TARGET`, `FRESH_HOURS`, `STALE_HOURS`, `MIN_OBSERVATIONS`, `MIN_PUBLISH_CONFIDENCE`).
- Exact numerical velocity/acceleration thresholds separating `emerging`, `rising`, `plateau`, and `declining`.
- Staleness grace windows for fallback snapshot serving (`DEC-T05`).

### 13.2 Provider Access & Readiness Reconciliation (**VERIFIED** vs. **BLOCKED**)

Previous documentation must not be misread as claiming all providers are uniformly absent or unimplemented. Repository inspection establishes three distinct readiness tiers (**VERIFIED**):

| Provider / Signal Family | Adapter Availability (Code) | Credential Configuration | Live Access Verification | Current Readiness Verdict |
|---|---|---|---|---|
| **YouTube Data API v3 (`youtube_in`)** | **VERIFIED**: `YouTubeSourceAdapter` (`backend/app/infrastructure/external/youtube_source.py`), `CollectYouTubeVideos` (`backend/app/application/collection.py`), `FashionConceptExtractor` & `aggregate_video_observations` (`TRENDING-02`). | **VERIFIED**: `Settings.youtube_data_api_key` (`YOUTUBE_DATA_API_KEY`, `repr=False`) in `backend/app/config/settings.py`. Prior M14.2/env-isolation triage in `CURRENT_STATE.md` notes `YOUTUBE_DATA_API_KEY` presence in local `backend/.env` when CWD=`backend/`. | **REQUIRES CURRENT VERIFICATION** (and `DEC-T07` retention clearance for long-term derived storage). | Adapter built; live validation & `DEC-T07` external verification required before production activation. |
| **GDELT DOC 2.0 (`gdelt`)** | **VERIFIED**: `GdeltSourceAdapter` (`backend/app/infrastructure/external/gdelt_source.py`), `CollectMediaAttention` (`backend/app/application/collection.py`), 5.5s pacing (`DEC-029`). | No API key required (public API). | **PARTIALLY VERIFIED / UNSTABLE**: D9C observed `HTTP 200 OK` (`2,799` bytes) and parsed `fashion` records, but hit 5s rate limits (`429`); D9C.2 single-request smoke timed out at `10.0s` (`httpx.ReadTimeout`). | Operational reliability / cold-archive latency unresolved (`CURRENT_STATE.md` D9C.2). |
| **Google Trends (Search Interest)** | **PARTIAL**: Domain contracts & `search_interest_observations` (`0028`) exist (`D9B`), using `synthetic_search_interest_source.py` for offline tests. No live `GoogleTrendsAdapter`. | **NOT CONFIGURED**: Alpha API is application-gated (`D8_GOOGLE_TRENDS_INTEGRATION_READINESS.md`); BigQuery requires GCP service account (`TRENDING_PROVIDER_ACCESS_MATRIX.md`). | **NOT TESTED / BLOCKED** on Alpha acceptance or BigQuery GCP credentials + storage terms. | **BLOCKED** on owner Alpha application / GCP provisioning. |
| **Commerce (`amazon_in`, `flipkart`, `rainforest`)** | **PARTIAL**: `AmazonSourceAdapter` (`backend/app/infrastructure/external/amazon_source.py`), `CatalogConceptMatcher`. No Flipkart/Rainforest live adapters. | `Settings` defines `amazon_associate_tag`, `amazon_paapi_access_key`, `amazon_paapi_secret_key`, `rainforest_api_key` (`backend/app/config/settings.py`). | **NOT VERIFIED** live; PA-API requires 3 qualifying sales / 180d (`TRENDING_PROVIDER_ACCESS_MATRIX.md`). | **Commerce only** — cannot satisfy the `>= 2` market-evidence family gate (`DEC-T01`). |

---

## 14. Implementation Dependency Graph

**Status**: **FROZEN CONTRACT** (Execution **NOT AUTHORIZED** until M14.4 sign-off)

```text
[Gate 0: Owner Authorization for M14.4]
   │
   ├──► [Blocker 1: DEC-T07 External Policy/Legal Verification (YouTube derived retention)]
   ├──► [Blocker 2: Second Independent Market-Evidence Family Access (e.g., Google Trends Alpha/BQ or stabilized GDELT)]
   │
   ▼
[Phase 1: Canonical Schema & Persistence (Alembic Migration)]
   │  trend_concepts, trend_snapshots (immutable revisions), trend_snapshot_items, trend_product_links
   │
   ▼
[Phase 2: Unified Trend Engine & Canonical Repository]
   │  Consolidate app/trending/domain.py + app/domain/services/trends.py + fashion_video_trends.py
   │  Enforce >=2 independent market-evidence families (DEC-T01), signed velocity/None baseline (DEC-T02)
   │
   ├─────────────────────────────────────────┐
   ▼                                         ▼
[Phase 3A: Offline Calibration]      [Phase 3B: Product Matching & Personalization]
   │  Calibrate weights, thresholds,    │  Wire CatalogConceptMatcher (separate match_score)
   │  lifecycle bounds (emerging..      │  Wire PersonalizeForYou / UserState / WardrobeAffinityContext
   │  declining) on concurrent data     │  (guest = market-wide; auth = re-ranked)
   │                                    │
   └──────────────────┬─────────────────┘
                      ▼
[Phase 4: Snapshot Publisher & Canonical API]
   │  Immutable revisioned TrendSnapshots + fallback to last valid snapshot (DEC-T04, DEC-T05)
   │  Canonical GET /v1/discovery/trending (guest market-wide, auth personalized) + GET /v1/trending alias (DEC-T06, DEC-T08)
   │
   ▼
[Phase 5: Flutter Client Consolidation]
      Consolidate TrendingClient + DiscoverClient.getTrending behind shared contract
      Preserve HomeScreen & DiscoverScreen behavior and 65/35 Digital Atelier cards
```

---

## 15. Final Implementation Readiness Assessment

| Dimension | Status | Summary |
|---|---|---|
| **Architecture & Domain Boundaries** | **FROZEN CONTRACT** | Single canonical engine, `TrendConcept` / `TrendSnapshot` / `TrendSnapshotItem` / `TrendProductLink`, strict market-vs-commerce-vs-first-party boundaries. |
| **Owner Decisions (`DEC-T01`–`DEC-T08`)** | **OWNER-APPROVED** | All 8 binding decisions locked without modification. |
| **Personalization & Product Matching Reuse** | **FROZEN CONTRACT** | Existing `UserState`, `PersonalizationPreferences`, `resolve_vibe_attributes()`, `WardrobeAffinityContext`, `PersonalizeForYou`, `AssembleCompleteLooks`, and `CatalogConceptMatcher` verified in repo. |
| **API & Flutter Consolidation Plan** | **FROZEN CONTRACT** | `GET /v1/discovery/trending` canonical, `GET /v1/trending` alias, guest market-wide / auth personalized, shared Flutter client/DTO contract. |
| **YouTube Long-Term Derived Retention (`DEC-T07`)** | **EXTERNAL VERIFICATION BLOCKED** | Conservative `<= 30`-day boundary remains mandatory until external policy/legal verification is completed. |
| **Numerical Weights & Lifecycle Thresholds** | **CALIBRATION REQUIRED** | No weights, caps, or numerical thresholds approved; requires concurrent live multi-family evidence. |
| **Live Multi-Family Provider Readiness** | **PARTIALLY READY / BLOCKED** | YouTube adapter & setting exist; GDELT hit rate-limit/timeout in smoke tests; Google Trends remains unconfigured/Alpha-gated. Fewer than two operationally verified live market-evidence families are ready today. |
| **M14.4 Implementation Authorization** | **NOT AUTHORIZED** | M14.3.3 completes architecture approval and semantic contract freeze only. **Do not begin M14.4** until explicitly authorized by the owner. |

