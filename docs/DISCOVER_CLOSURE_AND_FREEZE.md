# D08 — Discover Development Closure and Conditional Freeze

**Status:** Conditionally Frozen at Technical Development-Candidate Level (18 December 2026)  
**Branch:** `d03-r1-discover-categories` (isolated Discover development branch; **not merged into `main`**)  
**Production Activation:** Disabled (`AppConfig.discoverCategoryExperienceEnabled` / `FANSIVIBE_DISCOVER_CATEGORIES` defaults `false` and is forced `false` in `dart.vm.product` builds)

---

## 1. Approved Functional Architecture & Activation Controls

| Surface / Contract | File / Symbol | Status |
|---|---|---|
| **Production Activation Gate** | [app_config.dart](newproject/flutter_application_1/lib/core/config/app_config.dart) | `AppConfig.discoverCategoryExperienceEnabled` (`FANSIVIBE_DISCOVER_CATEGORIES`) defaults `false` and is forced `false` in production (`dart.vm.product`). |
| **Discover Shell & Landing** | [discover_screen.dart](newproject/flutter_application_1/lib/features/discover/presentation/discover_screen.dart) | Hosts `Trending Now` (`SpotlightHeroCard`), `Adaptive For You`, `Explore by Category` (10 entries), `Stylist Ensembles`, and `Catalog Feed` with `_landingScrollController` scroll restoration. |
| **Adaptive For You** | [adaptive_for_you_view.dart](newproject/flutter_application_1/lib/features/discover/presentation/for_you/adaptive_for_you_view.dart) | Wired behind `enableCategoryExperience`, supporting all 7 customer states, `authEpoch` isolation, `ProductOfferComparisonSheet`, `LookDetailsScreen`, `product_save` event emission, and honest session-only `Not interested` disclosure. |
| **10 Explore by Category Experiences** | [discover_category_taxonomy.dart](newproject/flutter_application_1/lib/features/discover/domain/discover_category_taxonomy.dart), [discover_category_screen.dart](newproject/flutter_application_1/lib/features/discover/presentation/category_experience/discover_category_screen.dart), [discover_category_detail_screen.dart](newproject/flutter_application_1/lib/features/discover/presentation/category_experience/discover_category_detail_screen.dart) | `Clothing`, `Sneakers`, `Hairstyles`, `Beards`, `Accessories`, `Outfits`, `Grooming`, `Bags`, `Watches`, `Jewelry` with strict category isolation, in-category search/filters/collections, and knowledge detail views. |
| **Backend Look Image Contract (D06-B)** | [discover.py (schemas)](backend/app/api/schemas/discover.py), [discover.py (app)](backend/app/application/discover.py), [looks.py](backend/app/api/routers/looks.py), [repositories.py](backend/app/infrastructure/db/repositories.py) | Optional `imageUrl` on `LookSummary` (omitted when `None`) and `LookDetail`; fail-closed `resolve_look_image_url` enforcing `publication == "granted"`, non-expired `expires_at`, non-synthetic/non-fixture, and HTTPS-only in production/staging. |

---

## 2. Backend vs. Fixture Integration Inventory

- **Authoritative Backend-Connected Surfaces:**
  - `GET /v1/looks`, `GET /v1/looks/for-you`, `GET /v1/looks/{look_id}` (`CatalogKnowledgeSource` + `LookRepositorySQL` + `SavedLookRepositorySQL` `+0.03` boost).
  - `GET /v1/discovery/for-you`, `GET /v1/discovery/looks/complete`, `GET /v1/discovery/products/{id}/offers`, `POST /v1/discovery/events` (`DiscoveryRepositorySQL` + `WardrobeItemRepositorySQL` + `UserStateRepositorySQL`, `include_synthetic=False` in non-prototype mode).
  - `GET /v1/discovery/trending` (`DEMAND_SIGNAL_AVAILABLE = False` preserved; no fake popularity claims).
- **Disclosed Local Fixture / Prototype Surfaces:**
  - `discover_2_catalogue.dart` (`68` entries) -> `DiscoverySession` -> `DiscoverCategoryScreen` / `EntryDetail` (`Trending Now` `See All`, `Stylist Ensembles`, and the 10 `Explore by Category` collections).
  - `D06_D_ASSET_CLEARANCE_MANIFEST.json`: `0` production-cleared assets, `54` conditional internal-staging assets (`WP1`–`WP4` + 5 Wikimedia sets missing model releases), `115` blocked assets.

---

## 3. Verification Evidence & Git Commit References

- **Backend Discover Suite (`fansivibe_test` PostgreSQL at `127.0.0.1:55432`):**
  - `test_discovery_api.py`, `test_for_you_personalization.py`, `test_discovery_search.py`, `test_complete_looks.py`, `test_m14_discover_api.py`, `test_m12_p1_for_you.py`, `test_d06_b_look_image_contract.py`, `test_d06_c_publication_readiness.py`, `test_d06_d_visual_staging.py`: **146 / 146 passed**.
- **Flutter Discover & Saved Looks Suite (`dart analyze lib/features/discover` clean):**
  - All 21 `discover_*_test.dart`, `discovery_*_test.dart`, and `saved_*_test.dart` suites (including `REG-01`–`REG-13`): **212 / 212 passed**.
- **Frozen Home Integrity:** `git status --short newproject/flutter_application_1/lib/features/home/` clean (`0` modifications).
- **Native Mobile Verification:**
  - Flagged Android debug APK (`FANSIVIBE_DISCOVER_CATEGORIES=true`) built cleanly (`build/app/outputs/flutter-apk/app-debug.apk`).
  - Android runtime (`0` `adb` devices) and iOS (`Linux` host, no macOS/Xcode) gates remain **open**.
- **Scoped Git Commits (`d03-r1-discover-categories`):** Recorded in `git log` for D08 closure (backend image contract & tests, Flutter Discover candidate & tests, D05–D08 validation docs & captures).

---

## 4. Open Risks, Release Blockers vs. Deferred Scope

### Mandatory Release Blockers (Before Production Activation)
1. **Commercially Cleared Imagery:** `0` cleared Hairstyle, Beard, and Category Tile visuals (`D06_D_ASSET_CLEARANCE_MANIFEST.json`).
2. **Authorized Real Catalogue Population:** `0` live authorized `products` rows and `0` cleared `looks.image_ref` rows in production.
3. **R2 & External Provider Configuration:** `R2_*` and `AMAZON_*` / `RAINFOREST_API_KEY` remain unconfigured.
4. **Native Mobile Runtime Verification:** Physical/emulated Android runtime smoke and independent native iOS (macOS/Xcode) verification.

### Deferred Optional Functionality (Non-Blocking for Candidate Freeze)
1. Persistent product bookmarking (`saved_products` table + `isSaved` hydration).
2. Persistent `Not Interested` suppression (`product_dismiss` + `user_product_suppressions`).
3. Live consumer demand trend signals (`DEMAND_SIGNAL_AVAILABLE = False`).

---

## 5. Release Dependency Owners & Reopening Criteria

- **Owners:**
  - **Founder / Content:** Asset licensing, model releases, and commercial provider/R2 credential authorization.
  - **Backend:** Staged R2 upload, `looks.image_ref` population, `AmazonProductAdapter` ingestion, and optional `saved_products` / `product_dismiss` migrations when approved.
  - **Mobile / QA:** Android device/emulator and iOS macOS/Xcode runtime verification.
- **Reopening Criteria:** Discover development on `d03-r1-discover-categories` may only reopen for: (1) confirmed defects/security issues, (2) approved catalogue/R2 ingestion (`D09+`), (3) approved `saved_products` / `product_dismiss` contracts, or (4) native Android/iOS runtime verification findings.
