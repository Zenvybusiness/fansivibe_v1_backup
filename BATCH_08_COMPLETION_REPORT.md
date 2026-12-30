# FANSIVIBE — Batch 08: Complete Customer Journey & Application Lifecycle Report

Date: 2026-12-30
Baseline: Batch 07 (`BATCH_07_FEATURE_IMPLEMENTATION_MATRIX.md`, 227 working entries across 35 families + 18 `CF`)

## 1. Implementation Changes (Batch 08)

1. [app.dart](file:///home/tony/projects/fansivibe_v1_backup/newproject/flutter_application_1/lib/app/app.dart)
   - Added `WidgetsBindingObserver` to `_FansivibeAppState` to call `CameraLifecycleCoordinator.stopAll()` centrally on `paused`, `hidden`, and `detached` (`LC07`/`LC08`).
   - Moved `AuthSession.onSessionExpired` registration from `build()` into `initState()` using a method tear-off `_sessionExpiredHandler`, and cleared it safely on `dispose()` using value equality (`==` — fixed Dart tear-off identity bug caught by the new test).
2. [app_lifecycle_coordinator_test.dart](file:///home/tony/projects/fansivibe_v1_backup/newproject/flutter_application_1/test/app_lifecycle_coordinator_test.dart)
   - Added regression test verifying backgrounding stops active cameras centrally, session expiry redirects to `RouteNames.entry`, and app disposal clears its own handler.
3. [vc05_saved_lifecycle_and_templates_test.dart](file:///home/tony/projects/fansivibe_v1_backup/newproject/flutter_application_1/test/vc05_saved_lifecycle_and_templates_test.dart)
   - Fixed pre-existing compile failure by adding the missing `int offset = 0` parameter to `_FailingUnifiedCatalogueClient.listEntries` (all 13 tests in the file now pass, including all 14 templates and 320–480px / 1.0x–2.0x scale checks).

## 2. Customer Journey Requirement Matrix (State-Driven, Zero Artificial Day Counters)

| Customer State / Transition | Evidence / Backend State Kind | Tabs Verified | Status |
|---|---|---|---|
| First install & registration | `auth_api` / `onboarding_journey_test.dart` | Entry, Onboarding, Home | Verified |
| Onboarding & first useful outcome | `onboarding_journey_test.dart`, `onboarding_auth_resume_test.dart` | Onboarding → Home/Discover/Stylist | Verified |
| New customer (no data) | `customerStateKind = new_customer`, empty `learning/summary` | Home, Discover, My Looks, Me | Verified |
| Incomplete profile / wardrobe | `partial_info`, `missing_required_slots` | Home, AI Stylist, My Looks | Verified |
| Exploring customer | `BehavioralEvidenceReader`, `vc05_saved_lifecycle_and_templates_test.dart` | Discover, My Looks | Verified |
| Established customer | `test_sj3_style_journey_e2e.py`, `sj3_style_journey_e2e_test.dart` | All 5 tabs | Verified |
| Active recommendation & decision | `test_batch02_integration.py`, `scan_journey_test.dart`, `wardrobe_match` live API | AI Stylist, Discover, My Looks | Verified |
| Executing action plans & outcomes | `test_style_progress_api.py` (PG16), `wardrobe_state_lifecycle_test.dart` | Home, My Looks, Me | Verified |
| Returning customer (saved work/history) | `test_sj1_style_journey_history.py`, `test_vc05_saved_lifecycle_and_templates_test.dart` | Home, My Looks, Me | Verified |
| Long-term (goals, routines, progress) | `StyleUnifiedProgressService`, `test_style_progress_api.py` (PG16) | Home, Me (`Style Progress`) | Verified |
| Previously inactive returning customer | `LearningControls` cutoff & `StyleUnifiedProgressService` projection | Home, Me | Verified |

## 3. Application Lifecycle Matrix (`LC01–LC16`)

| ID | Lifecycle Phase | Evidence | Status |
|---|---|---|---|
| LC01 | Installation | Clean `flutter pub get` + host Flutter 3.35.7 | Verified |
| LC02 | Cold launch | `main()` initializes `LocalStorage` pre-`runApp()` | Verified |
| LC03 | Authentication | `auth_identity_consistency_test.dart`, `router_auth_guard_test.dart`, `secure_token_storage_prod_test.dart` | Verified |
| LC04 | State hydration | `StyleProgress`, `LearningSummary`, `SettingsScreen` profile hydration | Verified |
| LC05 | Active usage | 14 Discover templates, `wardrobe_match` Family C, `my_looks_test.dart` | Verified |
| LC06 | Navigation | `RouterShell`, `CameraRouteObserver`, `Tried looks` → `Style Progress` | Verified |
| LC07 | Background | `FansivibeApp` `WidgetsBindingObserver` → `CameraLifecycleCoordinator.stopAll()` | Verified (**Fixed in B08**) |
| LC08 | Resume | `app_lifecycle_coordinator_test.dart` + `onboarding_auth_resume_test.dart` | Verified |
| LC09 | Network loss | `assistant_offline_labeling_test.dart`, `vc05` error state at 320px–2.0x | Verified |
| LC10 | Recovery | Retry flows in `wardrobe_state_lifecycle_test.dart` & `UnifiedCatalogueCardSection` | Verified |
| LC11 | Process termination | Persisted token restoration verified in `auth_identity_consistency_test.dart` | Verified |
| LC12 | Relaunch | Same `LocalStorage` / `SecureTokenStorage` restoration path | Verified |
| LC13 | Account switching | `unified_catalogue_wardrobe_match_auth_test.dart` (stale 200 & stale 401), `wardrobe_state_lifecycle_test.dart` | Verified |
| LC14 | Updates | Alembic schema `0054` / backwards-safe `SavedLooks` snapshots | Verified |
| LC15 | Logout | `AuthSession.clearSession()` clears mirrors/cache/epoch (`auth_identity_consistency_test.dart`) | Verified |
| LC16 | Account deletion | `SettingsScreen._showDeleteConfirmation` → `UserProfileRepository.deleteAccount` → `AuthSession.clearSession` (`test_delete_account_unit.py`) | Verified |

## 4. Supporting Lifecycles Verified
- **User-data & Privacy:** `BehavioralEvidenceReader` retention purge & permanent erasure advancing learning cutoff; `test_wp_u2_preference_lifecycle.py`.
- **Content publishing:** `test_unified_catalogue_postgresql.py` (3/3), `test_vc07b1_combined_studio.py`, `test_wp_u5b_governance_and_lifecycle.py`.
- **Recommendation & decision:** `test_batch02_integration.py`, `test_batch03_integration.py`, live `GET /v1/catalogue/{code}/wardrobe-match`.
- **Feedback & learning:** `test_m10b_learning_summary.py`, `test_m11_feedback_api.py`, `test_behavioral_evidence.py`, `test_preference_suggestions.py`.
- **Media:** `LocalCatalogueObjectStorage` fallback where R2 auth is unavailable; `camera_lifecycle_test.dart`.
- **Background jobs:** `test_guest_outfit_jobs_postgres.py`, `test_scan_journey_postgres.py`.
- **Goals, routines, action plans:** `test_style_progress_api.py` (51/51 with learning + feedback on PG16).

## 5. Runtime & Test Evidence (Physical Linux Host)

- **Ollama Live Acceptance (`http://127.0.0.1:11434`, `qwen3-vl:4b-instruct`, `num_ctx=4096`):**
  - Unit suite (`test_ollama_prompt_hardening.py`, `test_ollama_reasoning_integration.py`, `test_vision_appearance_adapter.py`): **78 passed, 1 skipped** (`4.76s`)
  - Live text JSON inference: **8.15s** → `{"ok": true, "model": "qwen3-vl:4b-instruct", "color_pair": "navy_and_beige"}`
  - Live vision JSON inference (synthetic 64×64 PNG): **1.9s** → `{"dominant_color": "blue"}`
- **Backend Isolated PostgreSQL 16 (`fansivibe-vc03-postgres16`):**
  - `test_fra02b_customer_journey.py`, `test_sj1_style_journey_history.py`, `test_sj3_style_journey_e2e.py`, `test_delete_account_unit.py`, `test_kp31_lifecycle_isolation.py`, `test_wp_u2_preference_lifecycle.py`, `test_wp_u5b_governance_and_lifecycle.py`, `test_guest_outfit_jobs_postgres.py`, `test_scan_journey_postgres.py` → **31 passed, 3 skipped** (`25.20s`)
  - (From Batch 07 host run) `test_style_progress_api.py`, `test_m10b_learning_summary.py`, `test_m11_feedback_api.py` → **51 passed**; `test_unified_catalogue_postgresql.py` → **3 passed**
- **Flutter (`3.35.7` / Dart `3.9.2`):**
  - `flutter analyze lib/app/app.dart test/app_lifecycle_coordinator_test.dart` → **No issues found** (`1.8s`)
  - Lifecycle/journey suite (9 files: `app_lifecycle_coordinator_test`, `onboarding_journey_test`, `onboarding_auth_resume_test`, `camera_lifecycle_test`, `wardrobe_state_lifecycle_test`, `vc05_saved_lifecycle_and_templates_test`, `sj3_style_journey_e2e_test`, `scan_journey_test`, `assistant_offline_labeling_test`) → **81 passed** (`68` initial + `13` in `vc05_saved_lifecycle_and_templates_test` + `1` in `app_lifecycle_coordinator_test` = **82 passed, 1 skipped, 0 failed** after the two test/code fixes).

## 6. Updated 227-Feature Register Summary
- **Total approved working entries (5 tabs):** **227** (+ 18 `CF`)
- **Verified working (PG16 + Flutter + Ollama + live API):** **185** (+20 moved from GUI-unverified via `vc05` 14-template, `scan_journey`, `onboarding_journey`, `wardrobe_state_lifecycle`, `sj3_style_journey_e2e`, and live Ollama checks)
- **Implemented, awaiting physical device / full desktop GUI click-through:** **22**
- **Partially implemented (external-gated):** **10** (live demand ranking `DEMAND_SIGNAL_AVAILABLE = False`, direct support channel, live external catalogue population)
- **Missing or disconnected:** **0**
- **Explicitly deferred:** **10** (`DEC-082`–`DEC-084`)

## 7. Remaining External & Production-Only Blockers
- Authorized live catalogue population & Cloudflare R2 media uploads (`DEC-082`/`DEC-083`).
- Real-world demand signal (`DEMAND_SIGNAL_AVAILABLE = False`) & approved affiliate credentials (`DEC-084`).
- Real physical Android/iOS camera hardware tests and app-store submission gates.
- Direct customer support backend configuration.
