# AUDIT-05 — Data and Communication

**Source Specs:** `docs/expected_product/D06 DATA/01_DATA_ARCHITECTURE_MASTER_PLAN.md` (24 Data Domains `DD01`–`DD24`, 32 Data Architecture Dimensions `DA01`–`DA32`, 18 Communication Categories `CC01`–`CC18`), `features/07_CROSS_FEATURE_INTEGRATION.md` (10 cross-tab pairs, `XC01`–`XC37`), `D06_R1.8_B_SEMANTIC_RECONCILIATION.md` (676 provisional entries; 668 exact line matches).

> **Important Semantic Caveat:** Per D06 itself, the historical **676 communication entries** are *provisional heuristic proposals, human semantic review outstanding*. They are **not** counted as 676 independently verified runtime contracts.

---

## 1. Coverage Matrix (Exact Denominators)

| D06 Registry | Count | Evidence in Actual Repository | Status |
|---|---|---|---|
| Data Domains (`DD01`–`DD24`) | **24** | Mapped across 44 SQLAlchemy models (`models.py`), JSONB `UserState.preferences`, archive-backed `dev_knowledge/` (1,002 docs), R2/storage adapters | **PARTIAL** (schema exists; DB runtime blocked here) |
| Data Architecture Dimensions (`DA01`–`DA32`) | **32** | Ownership, provenance, validation, versioning (`0001`–`0051`), export/erasure (`personal_data_export.py`, `assessment_removal.py`) | **PARTIAL** (semantic verification pending) |
| Communication Categories (`CC01`–`CC18`) | **18** | 27 FastAPI routers, Flutter repository clients, `UserSession` `ChangeNotifier`/`ValueNotifier` invalidation (`profileVersion`, `savedLooksVersion`, `authVersion`) | **PARTIAL** (Flutter/DB runtime blocked) |
| Shared Capabilities | **18** | Partially represented in `lib/shared/` (18 dirs) and `backend/app/application/` | **PARTIAL** |
| Cross-Tab Pairs (`07_CROSS_FEATURE_INTEGRATION.md`) | **10** | Wired via `app_router.dart`, `UserSession` notifiers, shared backend APIs | **NOT VERIFIED E2E** |
| Provisional Communication Entries (`D06-R1.8-B`) | **676** *(668 exact matches)* | Heuristic documentation proposals only; **not** certified runtime contracts | **UNDETERMINED (semantic audit pending)** |

---

## 2. Database Schema & Persistence Health (`backend/app/infrastructure/db/`)

- **Models:** 44 SQLAlchemy ORM classes in `backend/app/infrastructure/db/models.py` covering Identity/Sessions (`Users`, `UserSession`, `UserState`), Looks/Analysis (`Looks`, `AnalysisRuns`, `SavedLooks`, `UserAttributeHistory`), Learning/Feedback/Progress (`LearningSignals`, `FeedbackEvents`, `ActivityDays`, `StyleJourneyWeeklySnapshots`, `StyleChallenge`, `StyleRealWorldAction`, `StyleOutcomeRecord`, `StyleRoutine`, `StyleRoutineCheckIn`, `StylePreparationTask`), Wardrobe (`WardrobeCategories`, `Colors`, `Materials`, `WardrobeItems`, `WardrobeWearEvents`, `WardrobeWearGroups`), Discovery/Products/Offers (`CollectionRun`, `RawSourceRecord`, `Product`, `ProductSourceMap`, `ProductObservation`, `SearchInterestObservation`, `MediaAttentionObservation`, `MediaAttentionContributingRecord`, `DiscoveryEvent`, `Retailer`, `ProductVariant`, `RetailerOffer`, `OfferPriceHistory`), Media/Try-On/Scan (`MediaUploadAuthorization`, `TryOnJobModel`, `ScanStylistContext`), and Infra (`RateLimitBucket`, `EventType`, `UserEvent`, `RunTypes`, `SignalTypes`).
- **Alembic chain:** `0001_initial_schema.py` → `0051_textured_quiff_catalog_parity.py` (`0007` absent; `alembic heads` → **`0051 (head)`**).
- **Known migration/data caveats:**
  - Migration `0046` downgrade-safety restriction documented in `CURRENT_STATE.md`.
  - Historical `0047` `scan_stylist_context` export-classification gap **is now resolved in source** (`backend/app/infrastructure/db/personal_data_export.py:21`), though DB test `test_personal_data_export.py` was not re-run in this environment.
  - `WardrobeWearGroups.saved_look_id` (`0049`) verified historically on isolated PostgreSQL 18 (`OUT-03V`), not re-run here.

---

## 3. Ten Cross-Tab Relationships (D05 §6)

| Pair | Expected Exchange | Actual Mechanism | Verif |
|---|---|---|---|
| Home ↔ Discover | Objective/context ↔ references | `app_router.dart`, shared `UserSession` | NOT VERIFIED |
| Home ↔ Stylist | Intention/request ↔ result/status | `stylist_request.dart`, `decision_composition.py` | **FAIL (backend import)** |
| Home ↔ My Looks | Look/resource/action ↔ progress | `savedLooksVersion`, `style_progress.py` | NOT VERIFIED |
| Home ↔ Me | Requirements ↔ confirmed facts/progress | `profileVersion` notifier, `users.py` | BLOCKED (Flutter SDK) |
| Discover ↔ Stylist | Reference/constraints ↔ recreation | `app_router.dart` extras, `outfits.py` | **FAIL (backend import)** |
| Discover ↔ My Looks | Save/continue ↔ saved state | `looks.py`, `savedLooksVersion` | NOT VERIFIED |
| Discover ↔ Me | Interest ↔ confirmed preferences | `aeda80b9` (`profileEpoch` + `profileVersion`) | BLOCKED (Flutter SDK) |
| Stylist ↔ My Looks | Validated result ↔ resources/actions | `outfit_recommendation_screen.dart`, `wardrobe.py` | **FAIL (backend import)** |
| Stylist ↔ Me | Contextual acquisition ↔ facts | `users.py`, `UserAttributeHistory` | NOT VERIFIED |
| My Looks ↔ Me | Resources/outcomes ↔ goals/progress | `style_progress.py`, `learning.py` | **PARTIAL** (no outfit-wear consumer) |

---

## 4. Data Authority & Synchronization Gaps
1. **Product & offer authority:** Tables exist (`Product`, `RetailerOffer`, `OfferPriceHistory`), but launch scope (D01 §9) defers e-commerce/live prices/retailers.
2. **Stale cache risk:** `AdaptiveForYouView` and `AdaptiveCompleteLooksView` rely on client-side `profileEpoch` guards (`aeda80b9`), **unverified** under Flutter widget/runtime tests in this environment.
3. **Unconsumed evidence:** `WardrobeWearGroups.saved_look_id` persists outfit wear, but no `LearningService` / `UserModel` consumer ingests it.
4. **D06-R1.8-B semantic review:** Human semantic review of the 676 communication entries remains outstanding.
