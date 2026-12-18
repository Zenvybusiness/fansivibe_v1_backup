# D05-E — Discover Real Catalogue Integration Preparation

**Date:** 17 December 2026  
**Branch:** `d03-r1-discover-categories` (isolated Discover development branch; **not merged into `main`**)  
**Status:** Preparation & Architecture Verification Complete — **Stopped before external provider configuration, data ingestion, or API contract changes requiring approval**

---

## 1. Executive Summary & Preserved Boundaries

D05-E prepares Fansivibe Discover for integration with real, authorized fashion, grooming, and commerce data while preserving all approved and frozen work:

- **Frozen Home module preserved:** No files in `lib/features/home/` or Home backend modules were modified. `AppConfig.adaptiveHomeEnabled` remains `false` by default.
- **Discover production activation disabled:** `AppConfig.discoverCategoryExperienceEnabled` (`FANSIVIBE_DISCOVER_CATEGORIES`) remains `false` by default and forced `false` in `dart.vm.product` builds.
- **Approved D05-D Adaptive For You preserved:** Personalization logic, UI/UX, `authEpoch` account isolation, and existing test suites remain intact.
- **Existing Discover experiences preserved:** `For You`, `Trending`, `Complete Looks`, `Stylist Ensembles`, and all ten `Explore by Category` experiences (`Clothing`, `Sneakers`, `Hairstyles`, `Beards`, `Accessories`, `Outfits`, `Grooming`, `Bags`, `Watches`, `Jewelry`) remain intact.
- **No unauthorized ingestion or schema changes:** Zero production records, database schemas, or external provider configurations were modified.

---

## 2. Verified Existing Infrastructure Inventory

Before planning any new integration, the existing product, look, fashion knowledge, and image infrastructure was verified directly in the repository:

### 2.1 Commercial Product & Offer Infrastructure (Backend)
- **Database tables** ([models.py](../../backend/app/infrastructure/db/models.py)):
  - `products` (canonical normalized products: `title`, `brand`, `category`, `subcategory`, `attributes` JSONB, `price`, `currency`, `availability`, `product_url`, `image_urls` JSONB, `first_seen_at`, `last_verified_at`)
  - `product_source_map` (`(source, source_product_id)` uniqueness + `gtin` / `manufacturer_id` deduplication)
  - `product_observations`, `collection_runs`, `raw_source_records` (ingestion lineage & expiry pruning)
  - `retailers`, `product_variants`, `retailer_offers`, `offer_price_history` (multi-retailer offers & redirect tracking)
  - `discovery_events` (idempotent user/guest telemetry ledger)
- **Repository & Use Cases:**
  - `DiscoveryRepositorySQL` ([repositories.py](../../backend/app/infrastructure/db/repositories.py#L2554)): Already implements `start_run`, `insert_raw_if_absent`, `upsert_product`, `get_candidates`, `count_candidates`, `get_by_id`, `get_product_offers`, `get_offer_by_id`, and `finish_run`.
  - `RetrieveProductCandidates` ([candidate_retrieval.py](../../backend/app/application/candidate_retrieval.py)), `PersonalizeForYou` ([for_you.py](../../backend/app/application/for_you.py)), `AssembleCompleteLooks` ([complete_looks.py](../../backend/app/application/complete_looks.py)).
  - `NormalizedProduct` ([normalization.py](../../backend/app/domain/services/normalization.py)): Pure-Python deterministic validation & normalization boundary (never fabricates missing price/currency/availability/attributes).
- **Existing External Source Adapters:**
  - `AmazonProductAdapter` ([amazon_source.py](../../backend/app/infrastructure/external/amazon_source.py)): Supports Amazon PA-API 5.0 (SigV4) and Rainforest API proxy; fails closed with `SourceAuthError` when unconfigured; marks `fixture: False`; uses direct CDN URLs (`m.media-amazon.com`) with zero local binary hosting.
  - `FashionCatalogSeedAdapter` ([fashion_catalog_seed.py](../../backend/app/infrastructure/external/fashion_catalog_seed.py)): **50 synthetic dev/test records** (`tops`: 14, `bottoms`: 12, `outerwear`: 12, `footwear`: 12) — **blocked from production** (`include_synthetic=False`).
  - `GdeltSourceAdapter` ([gdelt_source.py](../../backend/app/infrastructure/external/gdelt_source.py)) & `YouTubeSourceAdapter` ([youtube_source.py](../../backend/app/infrastructure/external/youtube_source.py)): Editorial/media trend signals only; `DEMAND_SIGNAL_AVAILABLE = False` ([trends.py](../../backend/app/domain/services/trends.py#L89)) remains enforced so no fake popularity/bestselling claims are emitted.

### 2.2 Look & Editorial Infrastructure
- **Database tables:** `looks` (`code`, `title`, `image_ref` JSONB, `content_version`, `published_at`, `deprecated_at`, `payload` JSONB) and `saved_looks` (`source_context IN ('hairstyle', 'grooming', 'outfit', 'daily')`).
- **Look Use Cases & Routes:** `GetLookFeed` (`GET /v1/looks`), `GetLookDetail` (`GET /v1/looks/{look_id}`), `GetForYouFeed` (`GET /v1/looks/for-you`), and `CompleteLooks` (`GET /v1/discovery/looks/complete`).
- **Flutter Look Card:** `LookSummary.imageUrl` ([discover_models.dart](../../newproject/flutter_application_1/lib/features/discover/data/discover_models.dart)) + `LookCard` ([discover_widgets.dart](../../newproject/flutter_application_1/lib/features/discover/presentation/widgets/discover_widgets.dart)) already render verified asset or network URLs via `AtelierImage` with 65/35 proportions and an honest `Image unavailable` fallback.

### 2.3 Fashion Knowledge Infrastructure
- **Backend Knowledge Seed:** `CatalogKnowledgeSource` ([knowledge.py](../../backend/app/infrastructure/external/knowledge.py)) backed by [catalog.py](../../backend/app/data/catalog.py):
  - `HAIRSTYLE_LOOKS`: **4** entries (`textured_quiff`, `classic_pompadour`, `side_part`, `brushed_up_undercut`)
  - `GROOMING_LOOKS`: **4** entries (`structured_goatee`, `classic_stubble`, `full_beard`, `goatee_with_mustache`)
  - `KNOWLEDGE_OCCASIONS`: **9** entries; `WARDROBE`: **24** reference items
- **FFO Knowledge Corpus:** `backend/app/data/ffo/knowledge/documents/` contains **489** JSON documents (`term`: 222, `rule`: 194, `relationship`: 62, `alias`: 11), plus `source_classes.json` enforcing that model-generated knowledge cannot automatically become authoritative.
- **Flutter Discover 2.0 Local Knowledge Catalogue:** [discover_2_catalogue.dart](../../newproject/flutter_application_1/lib/features/discover/data/discover_2_catalogue.dart) contains **68** curated prototype entries (`hair`: 12, `beard`: 6, `outfit`: 8, `fullLooks`: 5, `clothing`: 8, `footwear`/`shoe`: 11, `accessories`: 12 [including Watches: 3, Jewelry: 3, Bags: 3, Eyewear/Belts/Headwear: 3], `grooming`: 6).

### 2.4 Image & Storage Infrastructure
- **Object Storage:** `CloudflareR2StorageAdapter` ([storage.py](../../backend/app/infrastructure/external/storage.py)) implementing `ObjectStoragePort` (S3-compatible SigV4, streaming, sanitized logs, `MEDIA_STORAGE_PROVIDER` / `R2_*` settings).
- **Visual Provenance & Clearance Contracts:** [visual_assets.py](../../backend/app/data/ffo/visual_assets.py) (SHA-256, dimensions, format validation, safe keys) and [visual_references.py](../../backend/app/data/ffo/visual_references.py) (`Provenance`, `PhotoSource`, `SourceCandidate`, `Lifecycle`, `Clearance`, `REQUIRED_VIEWS` for `hairstyle`).

---

## 3. Separation of Data Planes

Fansivibe Discover must never conflate its three distinct data planes:

| Data Plane | Purpose | Authoritative Storage / Contract | Commercial / Price Claims |
| :--- | :--- | :--- | :--- |
| **1. Editorial Inspiration** | Curated lookbooks, `Stylist Ensembles`, `Trending Now` editorial hero, outfit moodboards | `looks` table (`image_ref`, `payload`), `CompleteLooks`, curated editorial assets | Never invents prices; `totalCatalogPrice` only computed when backed by verified `products` |
| **2. Professional Fashion Knowledge** | Haircuts, barber instructions, beard contours, grooming routines, garment/fit/fabric guidance | `CatalogKnowledgeSource` + FFO corpus (489 docs) + `discover_2_catalogue.dart` | Zero merchant/price/stock fields; suitability & technique guidance only |
| **3. Exact Commercial Product Records** | Shoppable clothing, sneakers, grooming products, bags, watches, jewelry, accessories | `products` + `product_variants` + `retailer_offers` + `product_source_map` | Exact `price`, `currency`, `availability`, `product_url`, `image_urls` from authorized feeds only |

---

## 4. Source-to-Category Mapping (10 Explore Categories)

| # | Customer Category | Canonical Taxonomy (`Category`) | Data Plane(s) | Authorized Primary Sources |
| :- | :--- | :--- | :--- | :--- |
| 1 | **Hairstyles** | `Category.hair` | Knowledge + Editorial | `CatalogKnowledgeSource` (`looks`) + FFO Hair Knowledge + Licensed/Original Fansivibe Barber Visuals on R2 |
| 2 | **Beards** | `Category.beard` | Knowledge + Editorial | `CatalogKnowledgeSource` (`looks`) + FFO Grooming Knowledge + Licensed/Original Beard Contour Visuals on R2 |
| 3 | **Outfits** | `Category.outfits` (+ `fullLooks`) | Editorial + Composed Commerce | `looks` / `CompleteLooks` (`AssembleCompleteLooks` over verified `products` + `wardrobe_items`) + Approved Editorial Lookbook Assets |
| 4 | **Clothing** | `Category.clothing` | Commercial Product + Knowledge | `AmazonProductAdapter` (PA-API 5.0 / authorized affiliate feeds for `tops`, `bottoms`, `outerwear`) + FFO Garment Bridge |
| 5 | **Sneakers** | `Category.footwear` (`Sneakers`) | Commercial Product + Knowledge | `AmazonProductAdapter` / Authorized Brand & Retailer Feeds (`footwear` / `sneakers` subcategory) |
| 6 | **Grooming** | `Category.grooming` | Knowledge + Commercial Product | FFO Grooming Routines (knowledge) + `AmazonProductAdapter` / Authorized Grooming Retailer Feeds (cleansers, clays, oils, trimmers) |
| 7 | **Accessories** | `Category.accessories` | Commercial Product + Knowledge | `AmazonProductAdapter` / Authorized Retailer Feeds (`belts`, `eyewear`, `headwear`) |
| 8 | **Bags** | `Category.accessories` (`Bags`) | Commercial Product + Knowledge | `AmazonProductAdapter` / Authorized Retailer Feeds (`subcategory: bags`, totes, briefcases, crossbody) |
| 9 | **Watches** | `Category.accessories` (`Watches`) | Commercial Product + Knowledge | `AmazonProductAdapter` / Authorized Watch Retailer Feeds (`subcategory: watches`) |
| 10 | **Jewelry** | `Category.accessories` (`Jewellery`) | Commercial Product + Knowledge | `AmazonProductAdapter` / Authorized Jewelry Retailer Feeds (`subcategory: jewelry`) |

---

## 5. Category-by-Category Data Coverage Plan

| Category | Flutter Discover 2.0 Prototype Count | Backend Knowledge / Seed Count | Live DB `products` / `looks` Image Count | Image Availability & Rights Clearance | Initial Authorized Target (Phase 1) |
| :--- | :---: | :---: | :---: | :--- | :--- |
| **Hairstyles** | 12 | 4 (`HAIRSTYLE_LOOKS`) | 0 (`looks.image_ref` is `NULL`) | 1 category tile (`discover_cat_hairstyles.jpg`) + contact sheet (`ui04a-grooming-references.webp`); **rights clearance required** before prod | **Priority 1:** 12–16 styles in `looks` with cleared front/side/back R2 visuals |
| **Beards** | 6 | 4 (`GROOMING_LOOKS`) | 0 (`looks.image_ref` is `NULL`) | 1 category tile (`discover_cat_beards.jpg`) + contact sheet; **rights clearance required** before prod | **Priority 1:** 6–8 beard contours in `looks` with cleared R2 visuals |
| **Outfits** | 13 (8 `outfits` + 5 `fullLooks`) | `CompleteLooks` dynamic assembly | 0 live `products`; 2 local editorial looks | `discover_look_urban_minimal.jpg`, `discover_look_modern_classics.jpg`, `editorial_look_streetwear.jpg`, `wp1_*`/`wp2_*` WEBPs; **rights clearance required** | **Priority 1:** 8–12 curated `looks` + dynamic `CompleteLooks` from verified `products` |
| **Clothing** | 8 | 50 synthetic (`FashionCatalogSeedAdapter`, dev-only) | 0 live authorized `products` | 61 backend PNGs are **dev-only procedural fixtures**; `discover_cat_clothing.jpg` & `discover_item_wool_coat.jpg` require clearance | **Priority 2:** 50–100 authorized `tops`/`bottoms`/`outerwear` via `AmazonProductAdapter` CDN URLs |
| **Sneakers** | 11 (`shoe`: 10 + `piece`: 1) | 12 synthetic `footwear` (dev-only) | 0 live authorized `products` | `discover_cat_sneakers.jpg`, `discover_item_samba.jpg` (requires clearance); CDN hotlinks once ingested | **Priority 2:** 25–40 authorized sneakers via `AmazonProductAdapter` CDN URLs |
| **Grooming** | 6 | FFO grooming rules + `GROOMING_LOOKS` | 0 live authorized `products` | `discover_cat_grooming.jpg` + `ui04a-grooming-references.webp` | **Priority 3:** 6 routines (knowledge) + 20–30 authorized grooming products |
| **Accessories** | 3 (belts/eyewear/caps) | 0 | 0 live authorized `products` | `discover_cat_accessories.jpg`, `discover_moodboard_accents.jpg` | **Priority 3:** 20–30 authorized belts, eyewear, headwear |
| **Bags** | 3 (`canvas-tote`, `leather-briefcase`, `nylon-crossbody`) | 0 | 0 live authorized `products` | `discover_cat_bags.jpg` | **Priority 3:** 15–25 authorized bags |
| **Watches** | 3 (`leather-watch`, `steel-field-watch`, `mesh-dress-watch`) | 0 | 0 live authorized `products` | `discover_cat_watches.jpg` | **Priority 3:** 15–25 authorized watches |
| **Jewelry** | 3 (`silver-ring`, `box-chain-necklace`, `brushed-cuff`) | 0 | 0 live authorized `products` | `discover_cat_jewelry.jpg` | **Priority 3:** 15–25 authorized jewelry pieces |

---

## 6. Approved Image Provenance Inventory

| Asset Group | Location | Count | Current Classification | Production Eligibility |
| :--- | :--- | :---: | :--- | :--- |
| **Backend Procedural Fixtures** | `backend/app/static/fixtures/fashion/*.png` | 61 (+ `default_fixture.png`) | Synthetic dev-only placeholders generated by `generate_fixture_assets.py` | **Blocked for production** (`is_fixture=True`) |
| **FFO Visual Reference Contracts** | `backend/app/data/ffo/visual_references.py` | Schema ready (0 cleared prod sets) | Governance contract (`Provenance`, `PhotoSource`, `Clearance`) | **Ready as clearance gate**; assets require `commercial_display="granted"` |
| **Flutter Discover Category & Look JPGs** | `newproject/flutter_application_1/assets/images/discover_*.jpg`, `editorial_look_streetwear.jpg` | 20 JPGs (19 `discover_*` + 1 `editorial_*`) | Bundled prototype/editorial assets | **Pending founder rights verification** (`commercial_display` sign-off) |
| **Flutter UI04a & WP1–WP4 WEBPs** | `newproject/flutter_application_1/assets/images/ui04a-*.webp`, `wp*.webp` | 50 WEBPs (+ `profile_avatar.png`) | Bundled UI/prototype editorial assets | **Pending founder rights verification** |
| **Authorized Provider CDN URLs** | `products.image_urls` (e.g., `m.media-amazon.com`) | 0 ingested in `fansivibe_test` / prod | External authorized merchant CDN hotlinks | **Eligible upon provider activation** (never downloaded/re-hosted locally) |
| **Cloudflare R2 (`ObjectStoragePort`)** | `CloudflareR2StorageAdapter` (`R2_*` env) | Unconfigured in local dev | First-party cleared visual storage (Hairstyles, Beards, Outfits) | **Eligible upon R2 configuration & provenance receipt** |

---

## 7. Priority Integration Plan: Hairstyles, Beards & Outfits First

1. **Reuse `looks` + `CatalogKnowledgeSource` + `LookSummary.imageUrl`:**
   - Populate `looks.image_ref` with approved R2 keys / signed URLs for the 4 existing `HAIRSTYLE_LOOKS` and 4 `GROOMING_LOOKS` (Beards), then expand to the 12 Hairstyles and 6 Beards in `discover_2_catalogue.dart` via data-only knowledge/look seeding after provenance sign-off.
   - `GetLookFeed` (`GET /v1/looks`) and `GetForYouFeed` (`GET /v1/looks/for-you`) already serialize `imageRef` when present; `LookSummary.imageUrl` and `LookCard` already render it via `AtelierImage`.
2. **Reuse `DiscoveryRepositorySQL` & `AmazonProductAdapter` for Commerce:**
   - Run `AmazonProductAdapter` ingestion jobs per category (`tops`, `bottoms`, `outerwear`, `footwear`/`sneakers`, `grooming`, `accessories`/`bags`/`watches`/`jewelry`) into `products` + `retailer_offers` via `DiscoveryRepositorySQL.upsert_product`.
   - Keep `include_synthetic=False` on all production/customer endpoints so synthetic fixtures never leak.
3. **Strict Category Isolation:**
   - Preserve `DiscoverCategoryEntryPoint.scopedCollection` (`Sneakers` within `Category.footwear`; `Bags`, `Watches`, `Jewelry` within `Category.accessories`) and `ProductFilterCriteria.categories` / `subcategories` in `DiscoveryRepositorySQL`. Never fall back to unrelated categories when a category has 0 authorized records.
4. **No Duplicate Services:**
   - Do not create separate catalogue microservices or duplicate Flutter repositories; extend `DiscoverRepository` / `DiscoveryRepositorySQL` only where needed.

---

## 8. Future Backend Contracts (Documented Only — Not Implemented)

The following contracts are documented for future approval and **not** implemented in D05-E:

### 8.1 Persistent Product Bookmarking (`product_save` / `product_unsave`)
- **Current state:** `POST /v1/discovery/events` ([discovery_events.py](../../backend/app/application/discovery_events.py)) already accepts `product_save` and `product_unsave` into `discovery_events`, but there is no read/hydration table or endpoint to return saved products across sessions.
- **Required future contract:**
  - Table `saved_products` (`id`, `user_id` FK `users.id ON DELETE CASCADE`, `product_id` FK `products.id ON DELETE CASCADE`, `surface`, `created_at`, `UNIQUE(user_id, product_id)`).
  - Endpoints: `GET /v1/discovery/saved-products` (cursor-paginated, authenticated user-scoped only), `PUT /v1/discovery/saved-products/{product_id}` (idempotent bookmark), `DELETE /v1/discovery/saved-products/{product_id}`.
  - Hydration: Add optional `isSaved: bool` on `ProductRecommendationItemSchema` (default `False` for guests; user-scoped lookup for authenticated users).

### 8.2 Persistent `Not Interested` Feedback (`product_dismiss`)
- **Current state:** `product_dismiss` is in `_DEFERRED_EVENT_TYPES` in [discovery_events.py](../../backend/app/application/discovery_events.py#L49) and rejected by DB constraint `ck_discovery_events_event_type` ([models.py](../../backend/app/infrastructure/db/models.py#L1570)). `AdaptiveForYouView` discloses in-session-only hiding.
- **Required future contract:**
  - Allow `product_dismiss` in `discovery_events` (`ck_discovery_events_event_type` migration) and add `user_product_suppressions` (`user_id`, `product_id`, `reason`, `expires_at`, `created_at`, `UNIQUE(user_id, product_id)`).
  - Endpoints: `POST /v1/discovery/events` (`product_dismiss`) + `DELETE /v1/discovery/suppressions/{product_id}` (undo).
  - Filtering: `RetrieveProductCandidates` / `PersonalizeForYou` excludes active suppressed `product_id`s for that `user_id` before ranking (never leaking across accounts or guests).

---

## 9. Expected Customer Experience

- **For You:** Personalized recommendations from authorized `products` (`include_synthetic=False`), user-scoped `WardrobeItems`, and `SavedLooks` (`+0.03` boost on `looks/for-you`), with honest empty states when a user's filters or unpopulated categories have zero verified items.
- **Trending:** `DEMAND_SIGNAL_AVAILABLE` remains `False` until authorized trend pipelines are active; editorial `Trending Now` hero and curated references remain clearly labeled without fabricated popularity claims.
- **Complete Looks & Stylist Ensembles:** Multi-slot outfits assembled from verified `products` + owned `wardrobe_items` (`totalCatalogPrice` only shown when complete and currency-consistent), plus curated editorial ensembles.
- **Explore by Category (10 Categories):** Immediate, category-isolated browsing with verified imagery, accurate attributes/pricing, and valid detail sheets (barber instructions for Hairstyles, contour guidance for Beards, multi-retailer offers for commercial products).

---

## 10. Implementation Dependencies & Approval Gates

1. **Image Rights Sign-Off (Founder):** Confirm commercial display clearance for the 70 bundled Flutter editorial/category assets and/or provide licensed Hairstyle, Beard, and Outfit master images.
2. **External Provider Credentials (Founder):** Configure `AMAZON_ASSOCIATE_TAG`, `AMAZON_PAAPI_ACCESS_KEY`, `AMAZON_PAAPI_SECRET_KEY` (or `RAINFOREST_API_KEY`) and `MEDIA_STORAGE_PROVIDER=r2` + `R2_*` credentials in the isolated environment.
3. **Database Schema Approval (If Expanding Contracts):** Separate approval required before adding `saved_products`, `user_product_suppressions`, or altering `ck_discovery_events_event_type`.
4. **Ingestion & Smoke Verification:** Run staged ingestion into `fansivibe_test` first, verify `include_synthetic=False` returns real records, and keep `FANSIVIBE_DISCOVER_CATEGORIES=false` in production until all acceptance tests pass.

---

## 11. Prioritized Acceptance Tests

| Priority | Test Scope | Verification Criteria |
| :- | :--- | :--- |
| **P0** | **Category Isolation & Zero-Leakage** | All 10 categories return only in-category items; empty categories show honest empty state without unrelated fallback; `include_synthetic=False` excludes all 50 seed/61 fixture items. |
| **P0** | **Image Provenance & Rendering** | Every served Hairstyle, Beard, Outfit, and Product card renders a valid cleared image (R2 or provider CDN) with `AtelierImage` 65/35 proportions; missing/broken URLs fall back cleanly. |
| **P0** | **Account Isolation & Auth Reset** | Switching between User A, User B, and Guest clears Discover state (`authEpoch`), prevents preference/wardrobe/saved-look leakage, and enforces owner-scoped queries. |
| **P1** | **Hairstyles, Beards & Outfits End-to-End** | `GET /v1/looks`, `GET /v1/looks/{id}`, and `GET /v1/discovery/looks/complete` return image-backed references with valid barber/contour/slot details and `ProductOfferComparisonSheet` handoff. |
| **P1** | **Commercial Product Offers & Redirects** | `GET /v1/discovery/products/{id}/offers` returns exact non-fabricated price/currency/availability and valid `307` affiliate/merchant redirect. |
| **P2** | **Responsive, Theme & Accessibility** | Light/dark `ColorScheme` parity and `320px` width at `165%` text scale across all 10 categories and `For You` without overflow. |
| **P2** | **Frozen Home & Prod Flag Guard** | Frozen Home tests pass unchanged; `AppConfig.discoverCategoryExperienceEnabled` and `AppConfig.adaptiveHomeEnabled` remain `false` in production builds. |
