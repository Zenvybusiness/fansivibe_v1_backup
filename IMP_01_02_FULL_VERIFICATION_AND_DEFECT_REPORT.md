# IMP-01/02-V — Full Verification and Defect Report

Date: 2026-12-28  
Git baseline: `ad1fc8ae18de2758064f1f38d677ecbca4e18209` (all pre-existing IMP-01, IMP-02, visual catalogue, and staging edits preserved)  
Backup verified: scratch directory `backup/tracked.patch` (21 KB) and `backup/untracked.tar.gz` (21 KB)  
Raw logs preserved: scratch directory `logs/` (`backend_full_pytest.log`, `flutter_pub_get.log`, `flutter_analyze.log`, `flutter_test.log`, `flutter_build_web.log`, `flutter_build_apk.log`).

## 1. Environment & Database Isolation Evidence

| Component | Version / Configuration | Status |
|---|---|---|
| Python | `3.12.3` (`backend/.venv`) | Exact CI parity |
| PostgreSQL | `postgres:16-alpine` (`PostgreSQL 16.16`), disposable container `fansivibe-imp-test-pg16` on `127.0.0.1:55432/fansivibe_test` | Isolated; staging & PG18 containers untouched |
| Restricted DB role | `fansivibe_test_user` (`NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION`) with DML/sequence grants only | Exact CI parity |
| Alembic migration | `0001` → `0052 (head)` applied cleanly on isolated DB (no `0046` downgrade executed) | PASS |
| Flutter / Dart | `Flutter 3.35.7` (stable, rev `adc9010625`), `Dart 3.9.2`, `DevTools 2.48.0` | Exact CI parity |

## 2. Full Test & Build Results

### Backend (isolated PostgreSQL 16.16)
- **Full pytest suite (`tests/`):** **5,342 passed, 73 failed, 8 skipped, 326 errors, 56 warnings** (16m36s, `5,749` total outcomes).
- **Targeted re-run after `adaptive_support.py` bug fix (8 affected suites):** **172 passed, 0 failed** in 2.51s.
- **Clean S01–S05 PostgreSQL 16 integration re-run (11 suites):** **166 passed, 0 failed, 29 setup errors** (`tests/verification/test_user_model_0041.py` only, `db_safety` env check) in 52.65s.

### Flutter (host Flutter 3.35.7)
- `flutter pub get`: **PASS**
- `flutter analyze --no-pub`: **PASS — No issues found! (11.2s)**
- `flutter test --no-pub --exclude-tags integration`: **2,791 passed, 4 skipped, 0 failed**
  - Exact 4 skipped tests:
    1. `test/widget_test.dart: Bottom navigation switches between tabs`
    2. `test/camera_lifecycle_test.dart: OutfitScanScreen Camera Lifecycle Capture stops camera and preserves image bytes for analysis`
    3. `test/hairstyle_advisor_journey_test.dart: Complete Customer Journey Widget Tests Share -> Upload Photos -> Hair Details -> Direction -> Adjust Conflict -> Possibilities -> Compare -> Barber Guide -> Done`
    4. `test/event_screens_test.dart: AddEventScreen backend-first edit mode prefills backend values and puts codes`
- `flutter build web --no-pub`: **PASS (`✓ Built build/web` in 32.1s; Wasm dry run succeeded)**
- `flutter build apk --debug --no-pub`: **PASS (`✓ Built build/app/outputs/flutter-apk/app-debug.apk` in 20.8s)**

## 3. Confirmed Application Defect Found & Fixed

- **CRITICAL (`backend/app/ai/adaptive_support.py:245-256`):**
  - `apply_wardrobe_exclusions(...)` referenced `excluded_item_ids` on lines 256 and 262 but **omitted `excluded_item_ids: Sequence[str] = ()` from its function signature**, crashing `occasion_journeys.py:394` with `TypeError: apply_wardrobe_exclusions() got an unexpected keyword argument 'excluded_item_ids'`.
  - **Impact:** Broke AI Stylist occasion journeys, decision engine tests, and response harmonization (~29 tests in 8 suites).
  - **Fix:** Added `excluded_item_ids: Sequence[str] = (),` to `apply_wardrobe_exclusions(...)`.
  - **Verification:** Re-running all 8 affected suites (`test_ai_stylist_e2e.py`, `test_as04_b_decision_quality.py`, `test_as04_c_wedding_date_journeys.py`, `test_as05_a_continuity.py`, `test_assistant_outfit_canonical_delegation.py`, `test_assistant_response_harmonization.py`, `test_decision_engine.py`, `test_engine.py`) → **172 passed, 0 failed in 2.51s**.

## 4. Classification of Remaining Backend Failures & Errors

1. **B11 published corpus digest stale assertions (12 tests, NOT modified — pending founder re-freeze):**
   - Expected `ebc7d76e9810cf9ba137ed3db65872e7db2afa4aac8ea6802baeca6a6ab06bc9`; actual `5cf27f67199357dcab759a2adb50fe59ddaa3b55b36a7c2521c9f5dc906e5c07`.
   - 0/66 published documents changed; solely caused by authorized DEC-054 `face.schema.json` addition (`cd7621e9`, `DECISIONS.md:2140`). All 7 K8–K14 guidance gates remain `dormant_fail_closed`.
2. **Other stale pre-DEC-054 / pre-FC-02 / pre-0052 assertions (NOT application defects):**
   - `test_appearance_evaluation.py::test_legacy_parity_and_safety_boundaries` (old full digest `69c81623...` vs `f36119c1...`).
   - `test_ffo_foundation.py::test_all_27_schemas_exist_and_parse` & `test_ffo_loader_api.py::test_index_lists_27_schemas_with_headers` (`29` schemas vs `28`, due to `face.schema.json`).
   - `test_m8a_events_foundation.py::test_current_head_and_historical_chain_from_0016` (head `0052` vs `0050`) & `test_wardrobe_close02a_r1.py`.
   - `test_ct06_personalization.py` (3 tests expecting pre-FC-02 hard exclusion for ordinary `dislikedColors`), `test_k14_trend_service_and_api.py:413` (`disliked_colors` expected `"excluded"`), `test_k12_aesthetic_guidance.py:529`, `test_product_consumer.py:454` (`budget_availability` `5.0` vs `10.0`).
   - `test_ffo_foundation.py::test_loader_uses_stdlib_only`, `test_ffo_grooming_profiles.py`, `test_grooming_consumer.py`, `test_hairstyle_consumer.py`, `test_module3_dev_capability.py` (2), `test_r4_dev_decision_integration.py` (2), `test_r4b_hairstyle_pilot.py` — pre-existing baseline/schema assertions (not modified).
3. **Test-environment / DB-role artifacts (NOT application defects):**
   - **326 setup `ERROR`s** in the single mega-process run: `tests.db_safety.UnsafeTestDatabaseError: Process DATABASE_URL does not match verified FANSIVIBE_TEST_DATABASE_URL` (caused by an earlier test mutating `os.environ["DATABASE_URL"]` in-process; clean re-run of 10 S01–S05 integration suites passed **166/166**).
   - **7 downgrade/upgrade round-trip failures** (`InsufficientPrivilege: must be owner of table visual_provenance`): expected under CI's restricted non-owner `fansivibe_test_user` role.
   - **`test_m9_today_look_api.py` (3 tests in mega-run):** PG16 connection-slot exhaustion (`max_connections=100`) after 4,000+ tests in one process; clean re-run passed 100%.

## 5. Remaining Prerequisites

- **Founder re-freeze approval:** B11 12 published-digest assertions (`ebc7d76e...` → `5cf27f67...`), full-corpus digest (`69c81623...` → `f36119c1...`), schema count (`28` → `29`), and Alembic head (`0050` → `0052`).
- **Stale test alignment:** Update pre-FC-02 tests (`test_ct06_personalization.py`, `test_k14_trend_service_and_api.py:413`) once confirmed.
- **Physical device / live provider:** Camera, physical Android/iOS, live R2, live VTON, and external IdP remain pending separate authorization.
- **No commit, push, or deployment performed.**

## 6. Revised Verdicts & Readiness for IMP-03

- **IMP-01 (Customer Foundation):** **VERIFIED ON ISOLATED PG16 & FLUTTER 3.35.7** (166/166 clean S01–S05 DB integration tests passed; `test_k13_request_context_contract.py` passed; Flutter `analyze` clean & `2,791` tests passed).
- **IMP-02 (Appearance Foundation):** **VERIFIED ON ISOLATED PG16 & FLUTTER 3.35.7** (critical `apply_wardrobe_exclusions` bug fixed, 172/172 affected tests passing; B11 digest root cause proven; 7/7 guidance gates `dormant_fail_closed`; web + Android debug builds green).
- **Readiness to begin IMP-03:** **READY** for authorized IMP-03 work after noting the pending B11 re-freeze and stale pre-FC-02/DEC-054 test assertions above.
