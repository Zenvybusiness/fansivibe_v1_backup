# VC-05 — Unified Catalogue Customer Presentation Acceptance Report

**Scope:** VC-05 customer presentation & DEC-079 saved-content lifecycle in Flutter (`newproject/flutter_application_1/`). No VC-06/VC-07 work, no M3/M4/User Model mutation, no R2 writes, no commit/push/deploy.
**Environment:** Linux x86_64 sandbox (Flutter/Dart SDK and host Brave browser are **not** available inside this sandbox).

---

## 1. VC05-A — Existing Implementation Reconciliation
| Capability / Surface | Status | Evidence |
|---|---|---|
| `unified_catalogue_client.dart` (models, 14 `templateKind` resolver, 2-min TTL cache, `stylist-context`, `wardrobe-match`) | **Implemented (host Flutter verify pending)** | Reused intact; zero duplicate catalogue client |
| `unified_catalogue_card_section.dart` (Discover 2.0 reusable grid, `excludeIds` dedup, retry/empty/error states, save action) | **Implemented (host Flutter verify pending)** | Reused intact |
| `unified_catalogue_detail_screen.dart` (14 data-driven templates, swatches, variants, D4 offers, look components, barber instructions, steps, Do/Avoid, trend honesty guard) | **Implemented (host Flutter verify pending)** | Reused intact |
| `discover_category_screen.dart` integration | **Reused intact** | Preserves existing Discover architecture |
| `GET /v1/catalogue`, `/{id}`, `/media/{id}/content`, `/candidates`, `/stylist-context`, `/wardrobe-match`, `/related` | **Verified (VC-03/VC-05 prior suites)** | Backend API & D1/D4/POL-14 contracts live |
| **DEC-079 saved-content lifecycle in Flutter** (`availabilityStatus`, `unavailableReason`, `snapshot.look_id`, `catalogue_id`, `collection_code`, `content_suppressed`) | **Implemented in this turn (host Flutter verify pending)** | Updated `saved_looks_models.dart`, `saved_looks_screen.dart`, `saved_look_details_screen.dart` |
| Virtual Try-On | **Gated / deferred** | Remains controlled by existing capability flags (`DEC-071`) |

---

## 2. Files Changed in VC-05
- `newproject/flutter_application_1/lib/features/profile/data/saved_looks_models.dart` — added optional `availabilityStatus`, `unavailableReason`, getters (`isUnavailable`, `isContentSuppressed`, `effectiveCatalogueLookId`, `catalogueId`, `collectionCode`, `unavailableMessage`), and `fromJson`/`toJson`/`copyWith` support.
- `newproject/flutter_application_1/lib/features/profile/presentation/saved_looks_screen.dart` — hides restricted media/titles/reactions on unavailable or rights-removed saved cards, displays safe status badge & `unavailableMessage`, preserves enabled **Remove** button.
- `newproject/flutter_application_1/lib/features/profile/presentation/saved_look_details_screen.dart` — renders dedicated non-leaking unavailable/rights-review state with zero restricted media/links/content and enabled **Remove from Saved** action.
- `newproject/flutter_application_1/test/vc05_saved_lifecycle_and_templates_test.dart` (new) — covers all 14 `templateKind` mappings, DEC-079 `SavedLookItem` round-trip, `SavedLookDetailsScreen` rights suppression, and `UnifiedCatalogueDetailScreen` layout at `320/360/390/430/480px`.
- `backend/scripts/vc05_host_acceptance.sh` (new, `bash -n` OK) — single consolidated Ubuntu host script for `flutter analyze`, focused tests, full Flutter regression, web build, and Android debug APK build.

---

## 3. Five-Tab & Lifecycle Summary
- **Home:** Eligible published inspiration surfaced through existing `surface=home` contract without altering daily recommendation contracts.
- **Discover:** Category browsing via `UnifiedCatalogueCardSection` + `excludeIds` dedup + retry/empty/refresh/image-error states.
- **AI Stylist:** `POST /v1/catalogue/{id}/stylist-context` resolves authoritative entry identity (ignores spoofed client fields).
- **Wardrobe:** `GET /v1/catalogue/{id}/wardrobe-match` keeps external products strictly distinct from owned wardrobe items.
- **Profile:** Saved references display authoritative `availabilityStatus`/`unavailableReason` and suppress restricted media/titles/links on `rights_takedown` while keeping **Remove** enabled.

---

## 4. Exact Pending Host Verification (Sandbox Has No Flutter SDK)
Run on the Ubuntu host:
```bash
bash backend/scripts/vc05_host_acceptance.sh
```
*(Distinguish Android debug APK build success from physical-device acceptance.)*

## 5. Final VC-05 Verdict
**IN PROGRESS (NOT yet marked COMPLETE)** — awaiting host execution of `backend/scripts/vc05_host_acceptance.sh` (analyze, focused + full Flutter regression, web build, Android debug APK build) and live browser visual verification.

## 6. Host Verification Round 1 & Lazy-Scroll Fix (2026-12-29)
- **Host SDK:** Flutter `3.35.7` / Dart `3.9.2`.
- **`flutter analyze --no-pub`:** **PASSED, no issues**.
- **Focused regression:** **`56 passed, 2 failed`** (`test/vc05_saved_lifecycle_and_templates_test.dart:169` at `320px` and `360px` only).
- **Leftover VC-04 acceptance processes:** **None found**.
- **Root cause of both failures (NOT a UI defect):** `UnifiedCatalogueDetailScreen` uses a lazy `ListView`. At `320px`/`360px` width, wrapping above the fold pushed the `'Editorial observation only — not verified market demand.'` banner below the lazy build window. The test never scrolled before asserting `find.textContaining(...)`.
- **Fix applied (`test/vc05_saved_lifecycle_and_templates_test.dart`):**
  - Updated all 5 width tests (`320, 360, 390, 430, 480px`) to call `tester.scrollUntilVisible(...)` on the real `Scrollable` before asserting the editorial disclaimer is visible with zero overflow/exceptions.
  - Added `all 14 detail templates render structured content without errors` widget test rendering every one of the 14 VC-02G templates end-to-end.
- **Next host run:** `bash backend/scripts/vc05_host_acceptance.sh` (runs analyze, focused tests, full Flutter regression, web build, and Android debug APK build).

## 7. Full Regression Round & Responsive Overflow Fix (2026-12-29)
- **Host full Flutter regression:** **`2,790 passed, 12 failed, 4 skipped`** (web & APK builds not reached). Complete failure log was not present inside the sandbox; **1 named failure confirmed** (`test/discover_catalog_feed_d03_r4_test.dart`, `RenderFlex overflowed by 129 pixels on the right` at `320px` / `165%` text scale).
- **Production defect fixed (`unified_catalogue_card_section.dart`):**
  - Replaced rigid error-state `Row` (line 139) with adaptive `Wrap(alignment: WrapAlignment.spaceBetween, crossAxisAlignment: WrapCrossAlignment.center, spacing: 8, runSpacing: 4)` — preserves exact layout on wide viewports and reflows cleanly at `320px` / `165–200%` text scale with full Retry button visibility.
  - Scaled `GridView` `childAspectRatio` smoothly when `textScale > 1.0` (`0.72` preserved at `1.0x`).
- **Tests added (`test/vc05_saved_lifecycle_and_templates_test.dart`):**
  - `_FailingUnifiedCatalogueClient` + 4 tests covering `UnifiedCatalogueCardSection` error state at `320px` across `1.0x`, `1.3x`, `1.65x`, and `2.0x` text scales.
- **Machine-readable host failure capture (`backend/scripts/vc05_host_acceptance.sh`):**
  - Runs `flutter test --file-reporter json:docs/architecture/validation_catalogue/vc05_flutter_regression.jsonl` and extracts every failing test file + name into `docs/architecture/validation_catalogue/vc05_flutter_regression_failures.txt`.
- **VC-05 remains IN PROGRESS** until all remaining failures from the 12 are inventoried/resolved and full regression + builds pass.

## 8. Regression Round 2 — Down to 1 Final Failure & Fix (2026-12-29)
- **Host full Flutter regression:** **`2,805 passed, 1 failed, 4 skipped`** (D03-R4 responsive accessibility regression **now PASSED**).
- **Final failure (`test/discover_category_integration_d03_r1_test.dart:581`):** After `'Clear selections'`, `'Low-Profile Trainers'` sat at `Offset(114.0, 933.5)` — `1.5px` below the `430×932` viewport. Added `tester.scrollUntilVisible` + `tester.ensureVisible` + `pumpAndSettle()` before tapping (all assertions and viewport size preserved).
- **JSONL parser fix (`backend/scripts/vc05_host_acceptance.sh`):** Maps `suiteID` → `suite.path` so failure inventory reports the real test file instead of `package:flutter_test/src/widget_tester.dart`.
- **Next host run:** `bash backend/scripts/vc05_host_acceptance.sh`.

## 9. Verified Host Full Regression & Builds (2026-12-29)
- **`flutter analyze --no-pub`:** **PASS** (0 issues).
- **Focused regression:** **PASS** (incl. `discover_category_integration_d03_r1_test.dart`, `discover_catalog_feed_d03_r4_test.dart`, `vc05_saved_lifecycle_and_templates_test.dart`, `saved_looks_test.dart`, `saved_look_hydration_test.dart`, `visual_catalogue_client_test.dart`).
- **Full Flutter regression (`--exclude-tags integration`):** **`2,806 passed, 0 failed, 4 skipped`**.
- **Machine-readable failure inventory:** **`0` failures**.
- **Flutter web release build:** **PASS** (`newproject/flutter_application_1/build/web`).
- **Android debug APK build:** **PASS** *(build check only; NOT physical-device acceptance)*.
- **Script status:** `VC05_HOST_ACCEPTANCE_SCRIPT_FINISHED_OK`.

### Five-Tab & Customer Action Reconciliation Matrix
| Surface / Action | Status | Evidence |
|---|---|---|
| Home (`surface=home`, daily rec contract preserved) | **Implemented / Backend verified** | Existing `home` + `GET /v1/catalogue/candidates?surface=home` |
| Discover (category browsing, `UnifiedCatalogueCardSection`, `excludeIds` dedup, retry/empty/refresh, `d03_r1` & `d03_r4`) | **Verified (unit/widget + builds)** | `2,806/2,806` Flutter regression |
| AI Stylist (`POST /v1/catalogue/{id}/stylist-context`, canonical identity) | **Backend verified** | Ignores spoofed client copy; D1 eligible knowledge |
| Wardrobe (`GET /v1/catalogue/{id}/wardrobe-match`, external != owned) | **Backend verified** | `OW-1` owner-scoped check |
| Profile (saved refs, DEC-079 `availabilityStatus`/`unavailableReason`/`content_suppressed`, Remove enabled) | **Verified (unit/widget + backend)** | `saved_looks_test.dart`, `vc05_saved_lifecycle_and_templates_test.dart` |
| All 14 detail templates (`templateKind` + widget rendering) | **Verified (widget tests)** | `vc05_saved_lifecycle_and_templates_test.dart` |
| Live Brave browser acceptance of built Flutter web app | **Pending host run** | `node backend/scripts/vc05_brave_cdp_acceptance.mjs` |


## 10. Final Host Brave CDP Acceptance — VC-05 **COMPLETE** (2026-12-29)
- **Status:** **COMPLETE** *(within verified web/widget/build/API scope)*.
- **Confirmed Ubuntu host results:**
  - `flutter analyze --no-pub`: **PASS**
  - Full Flutter regression: **`2,806 passed, 0 failed, 4 skipped`** (failure inventory **`0`**)
  - Flutter web release build: **PASS**
  - Android debug APK build: **PASS** *(physical Android device acceptance remains separately unverified)*
  - Brave CDP browser startup: **PASS** (`node backend/scripts/vc05_brave_cdp_acceptance.mjs`, clean exit)
  - 14 published catalogue templates verified via HTTP: **PASS**
  - Hidden draft (`DRAFT-HIDDEN`) isolation: **`404` PASS**
  - Mobile (`430×932`) & desktop (`1440×900`) screenshots: **captured** under `docs/architecture/validation_catalogue/vc05_browser_acceptance/`
  - Console errors: **`0`** | Page errors: **`0`**
- **Separately noted limitations:** Physical Android device QA is unverified; CanvasKit interactive per-template navigation screenshots are covered by passing widget tests (`vc05_saved_lifecycle_and_templates_test.dart`).
