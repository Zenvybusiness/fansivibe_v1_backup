# D06-A — Approved Discover Image and Knowledge Integration Preparation

**Date:** 18 December 2026  
**Branch:** `d03-r1-discover-categories` (isolated Discover development branch; **not merged into `main`**)  
**Status:** Preparation, Reconciliation & Safe Verification Complete — **Stopped before unauthorized ingestion, publication, or API/schema activation**

---

## 1. Founder Decisions & Preserved Boundaries

- **Image rights discipline:** Existing bundled Flutter images are **not** treated as automatically licensed; only assets with documented authorization are marked eligible.
- **Deferred scope preserved:** External commercial provider credentials (`AMAZON_*`, `RAINFOREST_API_KEY`, `R2_*`), `saved_products`, and `user_product_suppressions` migrations remain deferred.
- **Approved Adaptive For You & Frozen Home preserved:** No files in `lib/features/home/` or Home backend modules were touched. `AppConfig.adaptiveHomeEnabled` and `AppConfig.discoverCategoryExperienceEnabled` (`FANSIVIBE_DISCOVER_CATEGORIES`) remain `false` by default and forced `false` in production builds.
- **No DB migrations or production mutations:** Zero database schemas, production records, or backend API contracts were modified.

---

## 2. Step 1 — Reconciled Catalogue Inventory (37 vs 68 References)

### 2.1 Reconciliation Summary
The previously reported **37** Discover 2.0 references correspond to the original 5 knowledge/editorial categories in [discover_2_catalogue.dart](../../newproject/flutter_application_1/lib/features/discover/data/discover_2_catalogue.dart):
- `hair`: **12**
- `outfit`: **8**
- `beard`: **6**
- `grooming`: **6**
- `fullLooks` (`look`): **5**
- **Subtotal = 37**

The current **68** entries add **31** generic product-type (`piece` / `shoe`) references for the remaining shopping categories:
- `clothing` (`piece`): **8**
- `footwear` (`shoe`: 10 + `piece`: 1): **11**
- `accessories` (`piece` across Watches: 3, Jewelry: 3, Bags: 3, Eyewear/Belts/Headwear: 3): **12**
- **Total = 37 + 31 = 68**

> **Publication Rule:** Prototype availability in `discover_2_catalogue.dart` does **not** grant production publication eligibility. All 68 entries remain `Prototype / Dev-Only` until their corresponding visual assets and backend records pass provenance clearance.

### 2.2 Priority Categories: Hairstyles, Beards & Outfits (Reconciled Mapping)

| Canonical ID (Flutter) | Category | Name | Backend Knowledge / DB Record | Prototype Image Ref | Publication Eligibility |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `french-crop` | `hair` | Textured French Crop | `crop-forward-blend-01` (draft manifest) | `ui04a-grooming-references.webp` | **Blocked** (rights unrecorded / draft synthetic) |
| `tapered-crop` | `hair` | Low Taper Crop | None | `ui04a-grooming-references.webp` | **Blocked** (rights unrecorded) |
| `caesar` | `hair` | Soft Caesar | None | `ui04a-grooming-references.webp` | **Blocked** (rights unrecorded) |
| `side-part` | `hair` | Classic Side Part | `HAIRSTYLE_LOOKS`: `side_part` (`looks`) | `ui04a-grooming-references.webp` | **Blocked** (`looks.image_ref` NULL; tile uncleared) |
| `quiff` | `hair` | Brushed Quiff | `HAIRSTYLE_LOOKS`: `textured_quiff` (`looks`) | `ui04a-grooming-references.webp` | **Blocked** (`tq-soft-blend-01` internal_only) |
| `buzz` | `hair` | Even Buzz Cut | `real-induction-cut-v81` (closest Wikimedia ref) | `ui04a-grooming-references.webp` | **Blocked** (subject release unverified) |
| `crew-cut` | `hair` | Rounded Crew Cut | None | `ui04a-grooming-references.webp` | **Blocked** (rights unrecorded) |
| `flow` | `hair` | Soft Layered Flow | None | `ui04a-grooming-references.webp` | **Blocked** (rights unrecorded) |
| `undercut` | `hair` | Disconnected Undercut | `HAIRSTYLE_LOOKS`: `brushed_up_undercut` (`looks`) | `ui04a-grooming-references.webp` | **Blocked** (`looks.image_ref` NULL) |
| `shag` | `hair` | Short Modern Shag | None | `ui04a-grooming-references.webp` | **Blocked** (rights unrecorded) |
| `mullet` | `hair` | Soft Tapered Mullet | None | `ui04a-grooming-references.webp` | **Blocked** (rights unrecorded) |
| `curly-fringe` | `hair` | Open Curly Fringe | None | `ui04a-grooming-references.webp` | **Blocked** (rights unrecorded) |
| `boxed-beard` | `beard` | Short Boxed Beard | `GROOMING_LOOKS`: `structured_goatee` (nearest) | `ui04a-grooming-references.webp` | **Blocked** (`looks.image_ref` NULL) |
| `stubble` | `beard` | Even Stubble | `GROOMING_LOOKS`: `classic_stubble` (`looks`) | `ui04a-grooming-references.webp` | **Blocked** (`looks.image_ref` NULL) |
| `full-beard` | `beard` | Rounded Full Beard | `GROOMING_LOOKS`: `full_beard` (`looks`) | `ui04a-grooming-references.webp` | **Blocked** (`looks.image_ref` NULL) |
| `goatee` | `beard` | Soft Goatee | `GROOMING_LOOKS`: `goatee_with_mustache` (`looks`) | `ui04a-grooming-references.webp` | **Blocked** (`looks.image_ref` NULL) |
| `mustache` | `beard` | Natural Chevron | None | `ui04a-grooming-references.webp` | **Blocked** (rights unrecorded) |
| `clean-shaven` | `beard` | Clean Shaven | None | `ui04a-grooming-references.webp` | **Blocked** (rights unrecorded) |
| `effortless` | `outfits` | Effortless Refinement | Dynamic `CompleteLooks` (no `looks` row) | `discover_hero_quiet_luxury.jpg` | **Blocked** (rights unrecorded) |
| `city-layers` | `outfits` | City Layers | Dynamic `CompleteLooks` | `wp1_city_layers_v1_768.webp` | **Conditional** (AI-generated example; label required) |
| `street-uniform` | `outfits` | Weekend Street Uniform | Dynamic `CompleteLooks` | `editorial_look_streetwear.jpg` | **Blocked** (rights unrecorded) |
| `court-side` | `outfits` | Court-Side Layers | Dynamic `CompleteLooks` | `wp4_inspiration_weekend_640.webp` | **Conditional** (AI-generated example; label required) |
| `courtyard` | `outfits` | Courtyard Fusion | Dynamic `CompleteLooks` | `wp2_courtyard_celebration_v1_768.webp` | **Conditional** (AI-generated example; label required) |
| `quiet-classic` | `outfits` | Quiet Classic | Dynamic `CompleteLooks` | `discover_look_modern_classics.jpg` | **Blocked** (rights unrecorded) |
| `coastal` | `outfits` | Coastal Neutrals | Dynamic `CompleteLooks` | `wp1_soft_contrast_v2_768.webp` | **Conditional** (AI-generated example; label required) |
| `modern-kurta` | `outfits` | Modern Kurta Layers | Dynamic `CompleteLooks` | `wp4_inspiration_fusion_640.webp` | **Conditional** (AI-generated example; label required) |
| `interview-ready`..`wedding-ready` (5) | `fullLooks` | 5 Full-Look Templates | None (`looks` has no `fullLooks`) | `ui04a-interview-ready.webp` / `wp*` | **Blocked / Conditional** |

### 2.3 Remaining 31 Product-Type References (Grooming, Clothing, Footwear, Accessories)
- **Grooming (6):** `morning-care`, `gentle-cleanser`, `wash-day`, `beard-brush`, `body-wash`, `light-fragrance` — FFO grooming knowledge exists; **0** live commercial `products`.
- **Clothing (8):** `oxford-shirt`, `cream-tee`, `straight-trousers`, `straight-jeans`, `knit-polo`, `wool-coat`, `ivory-kurta`, `navy-overshirt` — **50** synthetic seed records exist in `FashionCatalogSeedAdapter` (dev-only, `include_synthetic=False`); **0** live authorized `products`.
- **Footwear / Sneakers (11):** 10 `shoe` + 1 `piece` (`canvas-trainers`, `court-leather-sneakers`, `suede-runners`, `canvas-high-tops`, `brown-loafers`, `plain-derbies`, `plain-oxfords`, `suede-boots`, `flat-sandals`, plus 2 `footwear` entries) — **12** synthetic `footwear` seeds (dev-only); **0** live authorized `products`.
- **Accessories / Bags / Watches / Jewelry (12):** `leather-watch`, `steel-field-watch`, `mesh-dress-watch`, `round-frames`, `silver-ring`, `box-chain-necklace`, `brushed-cuff`, `canvas-tote`, `leather-briefcase`, `nylon-crossbody`, `leather-belt`, `cotton-cap` — **0** live authorized `products`.

---

## 3. Step 2 — Asset-Level Rights & Provenance Matrix

### 3.1 Authorized vs Blocked Image List

| Asset / Set | Count | Source & Rights Holder | License & Permitted Use | Attribution & Model Release | Status |
| :--- | :---: | :--- | :--- | :--- | :--- |
| **Wikimedia Real Hairstyle Refs** (`textured_quiff_visual_manifest.json`: `real-cornrows-reference-01`, `real-pompadour-reference-01`, `real-ponytail-reference-01`, `real-induction-cut-v81`, `real-high-and-tight-v81`) | 5 sets (6 images) | Wikimedia Commons original downloads (e.g. Mark S. Kettenhofen / U.S. Navy, Chrismillar) | `permission: "licensed"`, `internal_use: "granted"`, `publication: "pending"` | Attribution recorded per asset; **subject/model release & onward commercial use unverified**; master files not in git | **Internal / Test Only** (blocked from prod until release verified & R2 uploaded) |
| **WP1–WP4 AI-Generated Editorials** (`wp1_*`, `wp2_*`, `wp3_*`, `wp4_*` in `assets/images/`) | 48 WEBPs | Built-in imagegen tool (2026-12-04), documented in `ADAPTIVE_CX_VISUAL_ASSET_PLAN.md` | First-party generated editorial examples; zero customer/catalog inputs | Fictional Indian adult subjects; **must display `"AI-generated example"` label**; `ke0/visual_references.csv` needs update from `unknown-not-recorded` | **Conditional Editorial Only** (never for real commercial products) |
| **Synthetic Hairstyle Illustrations** (`tq-soft-blend-01` .. `pony-single-low-01` in `textured_quiff_visual_manifest.json`) | 7 sets (28 views) | Codex built-in `image_gen` (2026-12-04) | `permission: "internal_only"`, `publication: "pending"` | Synthetic; below target res (556×695); unreviewed by barber | **Blocked for Production** |
| **Flutter Discover & Category JPGs** (`discover_cat_*.jpg`, `discover_look_*.jpg`, `discover_hero_*.jpg`, `discover_item_*.jpg`, `discover_moodboard_*.jpg`, `discover_foryou_*.jpg`, `editorial_look_streetwear.jpg`) | 20 JPGs | Unrecorded (`ke0/visual_references.csv` = `not-recorded` / post-KE0 additions) | `unknown-not-recorded` | No recorded license, attribution, or model release | **Blocked for Production** |
| **Flutter UI04a Contact Sheets & Avatar** (`ui04a-*.webp`, `profile_avatar.png`) | 5 files | Unrecorded | `unknown-not-recorded` | No recorded provenance | **Blocked for Production** |
| **Backend Procedural Fixture PNGs** (`backend/app/static/fixtures/fashion/*.png`) | 61 PNGs (+ `default_fixture.png`) | `generate_fixture_assets.py` | Dev/test fixture only (`is_fixture=True`) | N/A | **Blocked for Production** |

---

## 4. Step 3 — Infrastructure Integration & Minimal Proposed API Changes

### 4.1 Client Integration Completed (Backwards-Compatible)
- **`LookDetail.imageUrl` ([discover_models.dart](../../newproject/flutter_application_1/lib/features/discover/data/discover_models.dart#L71-L135)):** Added optional `final String? imageUrl;` parsed from `json['imageUrl'] ?? json['image_url']` and serialized only when non-null.
- **`LookDetailsScreen` ([look_details_screen.dart](../../newproject/flutter_application_1/lib/features/discover/presentation/look_details_screen.dart#L250-L290)):** Renders `AtelierImage` when `look.imageUrl` is non-empty (matching `LookCard`), falling back cleanly on broken assets and preserving the existing `'Look Image'` placeholder when `imageUrl` is `null`.

### 4.2 Proposed Minimal Backend API Changes (Documented Only — Not Applied)
To serve cleared `looks.image_ref` visuals over existing endpoints without breaking existing clients:
1. **`backend/app/api/schemas/discover.py`:** Add optional `imageUrl: Optional[str] = None` to `LookSummary` and `LookDetail`.
2. **`backend/app/application/discover.py` (`GetLookFeed`, `GetLookDetail`, `GetForYouFeed`):** Project `looks.image_ref` (when `publication == "granted"` and R2/CDN URL is resolved) to `imageUrl`, returning `None` when `image_ref` is `NULL`.
3. **No new endpoints or DB migrations required** — `looks.image_ref` (JSONB) and `CloudflareR2StorageAdapter` already exist.

---

## 5. Step 4 — Safe Verification Results & Captures

Verified in isolated Flutter test environment (`discover_d06_a_preparation_test.dart` with `D06_A_CAPTURE=true` and `_FakeD06ARepository` serving `includeSynthetic: false` / empty live commerce):
- `dart format` & `dart analyze` on `discover_models.dart`, `look_details_screen.dart`, and `discover_d06_a_preparation_test.dart`: **0 issues**.
- `flutter test --no-pub --dart-define=D06_A_CAPTURE=true test/discover_d06_a_preparation_test.dart`: **All tests passed** covering:
  - Backwards-compatible `LookSummary` & `LookDetail` JSON parsing (`imageUrl` present vs omitted).
  - `LookDetailsScreen` rendering `AtelierImage` for valid asset, `'Image unavailable'` fallback on missing asset, and `'Look Image'` placeholder when `imageUrl == null`.
  - Strict category isolation in `DiscoverCategoryScreen` (`Hairstyles` excludes Beards/Outfits).
  - Responsive `320px` width at `165%` text scale with zero overflow exceptions.
  - Clean account boundary (`AuthSession.saveSession` -> `AuthSession.clearSession` blocks `LookDetailsScreen` for guests).
- **Representative Screenshots:** Saved to `docs/validation/D06_A/` (`look-detail-imaged-dark.png`, `discover-320-165-light.png`).

---

## 6. Realistic Remaining Category Coverage Gaps & Next Approval Requirements

- **Remaining Gaps:** All 10 categories currently have **0** cleared live records in production (`products` = 0, `looks.image_ref` = `NULL`). Clothing, Sneakers, Grooming, Accessories, Bags, Watches, and Jewelry depend on external commercial feed activation (`AmazonProductAdapter`).
- **Next Approval Requirements:**
  1. **Founder Image Clearance:** Provide or sign off on licensed Hairstyle, Beard, and Outfit master images (with model release where applicable) and update `ke0/visual_references.csv` / R2 manifests.
  2. **Backend Schema Projection Approval:** Approve adding optional `imageUrl` to `LookSummary` and `LookDetail` in `backend/app/api/schemas/discover.py`.
  3. **Later Phase (Deferred):** External provider credentials (`AMAZON_*`, `RAINFOREST_API_KEY`, `R2_*`) and `saved_products` / `user_product_suppressions` migrations.
