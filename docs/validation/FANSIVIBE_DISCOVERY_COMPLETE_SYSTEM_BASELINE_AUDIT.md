# FANSIVIBE DISCOVERY — COMPLETE SYSTEM BASELINE AUDIT

12 December 2026 · Local checkout and isolated PostgreSQL evidence

## 1. Executive summary

Fansivibe has a substantial Discovery foundation. The checkout contains a catalogue collector, normalized products, source attribution, offer and price history, deterministic candidate ranking, an FFO bridge, trend analysis, interaction events, and a Flutter Discover tab. This audit verified the repository head schema on the isolated PostgreSQL instance, loaded 489 FFO documents, and exercised the real FastAPI handlers for health, knowledge, guest feeds, authentication rejection, and missing offers. The isolated database had zero products, offers, Discovery interactions, or collection runs. Its successful empty feeds establish API behavior, while positive recommendation, commerce, and freshness behavior remain unverified.

The configured application database on local port 5432 refused connections. A separate authorized disposable database on port 55432 ran PostgreSQL 18.6 at Alembic 0042. The earlier revision 0021 finding does not describe this test instance. The configured area's database contents, R2 inventory, and any past genuine ingestion remain unknown. The first implementation decision should follow verification of the intended target, the origin and rights of content, and a positive read through the existing collector-to-UI contracts in isolation.

**Evidence vocabulary.** `VERIFIED_RUNTIME` means directly observed on the specified environment or an isolated test. `VERIFIED_STATIC` means implementation/configuration inspected. `PARTIALLY_IMPLEMENTED` means part of the end-to-end capability exists. `NOT_FOUND` means no relevant implementation was found in inspected repo surfaces. `BLOCKED` identifies a check with a specific dependency. `UNKNOWN` means the available evidence does not establish the answer. Runtime references below apply to this checkout and target only.

## 2. Complete infrastructure inventory

| Component | Configuration, purpose and runtime evidence | Status |
|---|---|---|
| Checkout | Linux Mint 22.3 Zena, branch `main`, commit `ddb3f50840a164db25aabd8161c7ed6af32c9c7e`. Baseline is the working tree, which contains pending quality-contract, Module 3, and prior audit work. | VERIFIED_RUNTIME |
| Flutter | `newproject/flutter_application_1`, cached Flutter 3.35.7/Dart 3.9.2. `pubspec.yaml` and lockfile define packages/assets. Browser rendering with populated Discovery data remains blocked. | VERIFIED_RUNTIME / BLOCKED |
| FastAPI | `backend/app/main.py`, Python 3.12.3 virtualenv, `requirements.txt`, `requirements-prod.txt`, `Dockerfile`. No TCP listener on 8000. Mounted app tested in process without startup. | VERIFIED_RUNTIME |
| Docker and Compose | Docker available, Compose 5.8.1. `backend/docker-compose.yml` declares API, PostgreSQL and Ollama, staging adds proxy, production declares primary/canary backends, proxy and Prometheus. Deployment and CDN state unknown. | VERIFIED_RUNTIME / VERIFIED_STATIC |
| PostgreSQL | Configured loopback 5432 refused connections and development container `fansivibe-postgres18` was stopped. `fansivibe-module4-test` on 55432 verified for read-only inspection. `fansivibe-disposable-0041` on 55433 observed, identity and contents not queried. | BLOCKED / VERIFIED_RUNTIME |
| Cache | No Redis listener on 6379 or running Redis container observed. Existing SQL and in-process pacing/cache mechanisms have different lifetimes. No shared Discovery result cache found. | VERIFIED_RUNTIME / NOT_FOUND |
| Object storage | Effective non-production settings select R2. The storage abstraction supports S3-compatible storage and local development paths. No listener at 9000. Cloud account, bucket policy and inventory unavailable for verification. | VERIFIED_STATIC / BLOCKED |
| AI | Reasoning and vision enabled in settings. Loopback 11434 accepts a TCP connection. Provider identity, installed models, and inference were not exercised. Try-on configured as mock. | VERIFIED_RUNTIME / UNKNOWN |
| Workers | SQL-backed try-on jobs with lease/retry controls in `application/tryon_worker.py` and migrations 0037–0040. No running worker confirmed. Discovery source collectors are callable application/CLI jobs, while periodic operation and an external queue were not found. | VERIFIED_STATIC / NOT_FOUND |
| Health, telemetry, deployment | `/health` and `/ready` were exercised. `/metrics`, production Prometheus and reverse proxy are configured surfaces. Historical provider success/error dashboards, current alert delivery and deployed CI/CD execution were not verified. | VERIFIED_RUNTIME / UNKNOWN |
| Environment settings | Present names include `DATABASE_URL`, R2 account/bucket/access variables, `YOUTUBE_DATA_API_KEY`, `FANSIVIBE_OLLAMA_*` and `FANSIVIBE_VISION_*`, `FANSIVIBE_OPERATOR_API_KEY`, `FANSIVIBE_MEDIAPIPE_MODEL_PATH`, and `FANSIVIBE_TRYON_PROVIDER`. No configured Amazon/Rainforest credentials observed. Values omitted. | VERIFIED_STATIC |

## 3. Current system architecture

Solid arrows show exercised connections. Dashed arrows show code paths without a positive visit in this audit or an inactive dependency. The last node marks proposed scope outside this baseline.

```mermaid
flowchart LR
    Flutter["Flutter Discover / details"] -. "HTTP clients" .-> API["FastAPI routers"]
    Probe["Read-only ASGI GET probes"] --> API
    API --> PG["Disposable PostgreSQL · 0042"]
    API --> FFO["Local FFO / static knowledge"]
    API -. "configured target unavailable" .-> Dev["Development PostgreSQL · 5432"]
    API -. "signed media" .-> R2["Configured R2"]
    API -.-> Rank["Candidate retrieval / FFO bridge / ranking"]
    Rank -.-> PG
    Rank -.-> FFO
    Sources["Provider adapters"] -.-> Collector["Collectors / identity / observations"]
    Collector -.-> Dev
    API -.-> AI["Ollama / vision / try-on"]
    Proposed["Proposed future scope · rights-cleared visual collection and scheduled updates"]
    classDef proposed fill:#fff3d1,stroke:#886010,stroke-dasharray:5 5
    class Proposed proposed
```

## 4. Database and migration report

**VERIFIED_RUNTIME.** The isolated target was loopback 55432, database `fansivibe_test`, role `fansivibe_test_user`. The existing `backend/tests/db_safety.py` verified the target before queries. Session defaults were explicitly read-only with an 8-second statement timeout. Only aggregate counts, relation/index metadata and synthetic/non-user smoke requests were taken. No migrations, fixtures, startup recovery, or cleanup were run. The isolated target was at `0042`, matching `cd backend && .venv/bin/python -m alembic heads`. The configured 5432 target's version, compatibility, deployed revision and pending migrations are BLOCKED. Port 55433 was left alone.

| Inspected public relations | Aggregate count per table |
|---|---|
| `alembic_version` | 1 |
| `colors`, `materials`, `looks`, `wardrobe_categories` | 17, 16, 8, 5 |
| `event_types`, `run_types`, `signal_types` | 8, 4, 6 |
| `users`, `user_sessions`, `user_state`, `user_attribute_history`, `user_events`, `learning_signals`, `feedback_events`, `activity_days`, `analysis_runs`, `style_journey_weekly_snapshots` | 0 each |
| `wardrobe_items`, `wardrobe_wear_events`, `wardrobe_wear_groups`, `saved_looks` | 0 each |
| `products`, `product_source_map`, `product_observations`, `product_variants`, `retailers`, `retailer_offers`, `offer_price_history` | 0 each |
| `collection_runs`, `raw_source_records`, `search_interest_observations`, `media_attention_observations`, `media_attention_contributing_records`, `discovery_events` | 0 each |
| `media_upload_authorizations`, `tryon_jobs`, `rate_limit_buckets` | 0 each |

There were 38 public tables, system catalog/configuration schemas, and only `plpgsql` as an installed extension. Preferences live in User Model state rather than a standalone preferences table. No dedicated `visual_assets`, `media_assets`, knowledge-document, or vector table was found. Product media uses image URL arrays, uploaded assets use authorization/object references, and knowledge is file-backed. Migrations 0026–0032 introduce Discovery catalogue, observations, trends, events, offers, and attribution. Migrations 0033–0042 add media, worker, rate, and User Model schema changes. Compare `backend/alembic/versions/` and `backend/app/infrastructure/db/models.py`.

Verified indexes include product category/brand, unique source product identity and raw payload hash, unique observation per raw record, product/source observation time, unique retailer/source offer identity, offer lookup/freshness, collection source/time, and owner/guest event idempotency. No dedicated FTS/trigram index was observed. Same-head metadata and successful reads establish exercised schema compatibility. Insert/update compatibility, pending migrations of any other target, and recovery remain unknown. Tracked `fansivibe_backup.dump` and `backend/windows_pre_restore.dump` exist. Their contents, retention and restoration suitability were not evaluated, and possession does not establish backups in service.

## 5. Object storage and media report

**VERIFIED_STATIC.** `backend/app/infrastructure/external/storage.py` contains the S3-compatible adapter and local handling. R2 settings name the account and bucket and use credentials that must remain server-side. `application/media.py` and `api/routers/media.py` implement upload authorization, presigned PUT (900 seconds), 30 authorizations per minute, 24-hour idempotency, secure completion with lease/retry handling, validation, hash/canonical asset processing, and signed owner-authorized access. The completion pipeline includes WebP encoding, a 2 MiB size ceiling at the staging and canonical checks, a 30-second lease, five attempts, and a default 25-second processing timeout. SQL rows link upload state/object keys, with consuming features owning media references. Static catalogue media may load through packaged static paths or permitted external URLs. The app has image-loading/fallback components. A general Discovery thumbnail pipeline, a production CDN cache policy, an approved ingestion-to-object workflow, and cloud lifecycle rules were not established.

**BLOCKED.** Bucket connectivity, policy, public access, TTL controls enforced at the bucket, per-category object counts/bytes, and backup/lifecycle were not verified. All requested cloud categories (hair, beard, outfit, product, FFO, user and wardrobe photos, try-on, thumbnails, other) are UNKNOWN. No bucket was listed and no private assets were fetched. The SQL upload table was empty on the verified target. A full non-private trace through object storage and database metadata requires a known licensed object and matching catalogue record, which were unavailable.

The available static trace is `fashion_catalog_seed.py::_seed_payload` → `/static/fixtures/fashion/{record_id}.png` → `CollectSource._process_record` and `DiscoveryRepository.upsert_product` → `products.image_urls` → For You image URL resolution → Flutter image widget. This is VERIFIED_STATIC and fixture-backed. Production visual capacity and storage/egress are UNKNOWN. Verify enforcement of size/format controls and signed URL behavior at the deployed API and object policies before using it for catalogue delivery. Provider image mirroring, transformations, cache duration, attribution, and external hosting requirements require provider-specific rights evidence.

## 6. Content inventory

| Category | Verified inventory and publication/availability | Provenance, images and limitations |
|---|---|---|
| Hair / beard and grooming | `CatalogKnowledgeSource` exposes four hairstyle and four grooming look definitions, eight total through `GET /v1/knowledge/looks`. Eight separate seeded SQL look rows are present. | Treat the SQL and in-memory listings as parallel surfaces. Beard is represented in grooming/FFO. No genuine licensed Discovery hair/beard source or complete asset mapping was verified. |
| FFO | 489 documents, 66 published, 9 reviewed, 414 draft. 222 terms, 194 rules, 62 relationships, 11 aliases. 28 schemas, with 20 returned on the default endpoint page. | Hair 98 and grooming 67 entity-kind documents include definitions/rules. Garment 27, outfit 14, textile 13, accessory 8, footwear 6, bag 3 and jewelry 1 likewise describe knowledge. Counts are documents per kind. |
| Outfit inspiration / Complete Looks | Zero assembled results from the wardrobe-disabled guest smoke. Nine static occasion definitions and 24 assistant wardrobe fixture entries exist in code. | Fixture/knowledge definitions do not establish curated customer outfit records, public rights, or drawable complete looks. |
| Fashion products / accessories | Zero normalized products, variants, offers, and source maps on 55432. `fashion_catalog_seed.py` and `fixture_source.py` contain synthetic product inputs. | Fixture labels, images and merchant-domain references do not establish a genuine retailer feed. |
| Visual references | `visual_assets.py`, `visual_references.py` and `backend/scripts/textured_quiff_visual_manifest.json` contain typed/tracked reference artifacts. Local byte audit counted 61 backend fixture images (60 unique, 386,188 bytes on disk) and 61 Flutter images (61 unique, 12,711,532 bytes), 121 distinct hashes across both sets. | Counts describe files, which include fixture silhouettes and app imagery. Rights, completeness, usable catalogue associations and customer publication remain UNKNOWN. No licensed media count is asserted. |
| Trend signals | Zero collection, raw, catalogue observation, search interest and media attention rows in the test database. Synthetic search-interest source exists. | Real demand, source timestamps and cadence are UNKNOWN. The synthetic fixture and bundled trend surfaces do not establish external popularity. |

For locally defined content, publication refers to the corresponding knowledge status or fixture surface. No record/image attribution completeness or licensed/genuine counts can be extrapolated to configured development or cloud storage. The runtime corpus digest was `6836d8e7ac7ea78615930631030bc3f533e770b1a2afcc81993f45ec21fc9b98` from `backend/app/data/ffo`.

## 7. External provider matrix

Every entry has zero provider-imported records in the isolated database. Remote connectivity, active subscriptions and usage rights were not exercised. Merchant mentions in fixtures were excluded as integration evidence.

| Provider | Adapter and configuration evidence | Data, controls and activation gap |
|---|---|---|
| Amazon India | `infrastructure/external/amazon_source.py`, `amazon_in`, credential/signing and affiliate configuration supported, current values absent in inspected config. VERIFIED_STATIC | Product metadata, images, price, availability, marketplace IDs and URLs. Code contains request pacing and retry logic. Verify approved API access, API family, cache and linking terms, region, quota, then exercise sanctioned fixture and readback. |
| Rainforest | Code branch in Amazon adapter, provider credentials absent in inspected config. VERIFIED_STATIC | Amazon source fallback option with provider key, response mapping and retries. Verify account terms, quota, attribution, and data/image retention. |
| YouTube | `youtube_source.py`, `youtube_in`, Data API key configured. VERIFIED_STATIC | Search/pagination/channel attribution, raw storage and retention logic. Requires approved key, quota and rights review, and evidence for transformation into customer trend or visual content. |
| GDELT | `gdelt_source.py`, separately invoked media-attention workflow. VERIFIED_STATIC | Windowed query, pacing, retry and media attribution. Check completeness, quotas and publisher rights. Media attention has a different meaning from demand. |
| Synthetic search interest | `synthetic_search_interest_source.py`; synthetic flag and typed observation persistence. VERIFIED_STATIC | Useful fixture input. A real demand provider, normalized time/region baseline and scheduled service were NOT_FOUND. |
| Myntra, AJIO, Flipkart | Retailers may appear in catalogue samples. Direct adapters and active credential configuration NOT_FOUND. | No verified feeds, offer refresh, affiliate attribution or terms. |
| Admitad, Awin, Cuelinks | Direct adapters and active credential configuration NOT_FOUND. | No verified affiliate conversion reconciliation or programme approval. |
| Unsplash, Pixabay, Pexels | Direct adapters and active credential configuration NOT_FOUND. | No verified visual collection/publishing pipeline or asset-rights ledger. |
| R2, Ollama/vision, GenLook | Existing image/AI infrastructure, R2 credentials configured by name, local AI port open, try-on effective mock. VERIFIED_STATIC / VERIFIED_RUNTIME for port only | Infrastructure dependencies rather than catalogue feeds. Real storage, inference and provider-generated try-on behavior remain UNKNOWN. |

## 8. Complete data-flow diagrams

The diagrams show inspected paths. See Sections 4, 9 and 11 for runtime scope and side effects.

```mermaid
flowchart TD
  S["Fixture / fashion seed / Amazon"] --> A["SourceAdapter batch"]
  A --> C["CollectSource · collection run"]
  C --> R["Raw payload hash / status"]
  R --> N["Normalize and validate"]
  N --> I["Identity decision / product upsert"]
  I --> P["Product and source map"]
  I --> O["Observation / normalized offer and price snapshot"]
  R --> F["Record failure / run counters"]
  Y["YouTube raw-only collector"] --> R
  P --> Q["Discovery API candidate reads"]
  O --> Q
```

```mermaid
flowchart TD
  V["External or fixture image URL"] --> P["Product image_urls"] --> D["For You URL resolution"] --> W["Flutter image / fallback"]
  U["Owner upload request"] --> A["Upload authorization"] --> B["Signed object PUT"] --> C["Completion / validation / WebP and hash"] --> E["Owner-authorized URL"] --> W
  L["Manifest-backed knowledge references"] --> K["Static or allowed reference lookup"] --> W
  X["Rights-cleared provider object → SQL → UI"] -. "full trace blocked" .-> W
```

```mermaid
flowchart TD
  P["Candidate title, category and attributes"] --> B["FFO bridge"] --> M["Canonical terms / aliases / mapping status"] --> E["Enriched candidate evidence"]
  E --> R["For You ranking and reason fields"]
  U["Guest / authenticated identity"] --> S["Owner state and allowed wardrobe / preference context"]
  S --> R
  T["Flutter query and filters"] --> Q["For You query parameters"] --> I["Escaped case-insensitive product substring matching"]
  I --> R --> F["Ranked Flutter results / empty state"]
  T --> L["Local sections also filter visible content"]
```

```mermaid
flowchart TD
  A["Complete Looks request / occasion / optional wardrobe"] --> B["Seen catalogue and eligible owned items"] --> C["Slot assembly / gaps"] --> D["Complete Looks cards and item actions"]
  C --> E["Merchant offer detail where mapped"]
  F["Product observations"] --> G["Freshness and trend scoring"]
  H["Search-interest observations"] --> G
  I["GDELT media attention"] --> G
  J["YouTube raw evidence"] --> P["Separate raw provenance"]
  G --> K["Trend analysis / Discovery trending"]
  L["Legacy curated trending"] --> M["Separate legacy trend route"]
```

```mermaid
flowchart TD
  P["Source product / retailer identity"] --> O["Offers and price history"] --> F["Flutter offers"] --> R["Backend redirect"]
  R --> D["Allowlisted destination"]
  R --> C["Attributed click event"]
  U["Discovery interaction"] --> T["Typed event validation and identity scope"] --> I["Idempotent event write"] --> S["Eligible learning / preference suggestion consumers"]
  S -. "ranking lift unverified" .-> N["Future recommendations"]
```

YouTube raw provenance does not feed the GDELT collector. A shared production trend refresh remains unverified.

## 9. Backend and frontend feature matrix

| Feature | Existing contract and client | DB/media readiness | Runtime, blocker and client behavior |
|---|---|---|---|
| Discover For You | `discovery.py`, `application/for_you.py`, `features/discover` screen/client and models | Head schema, 0 candidates. External or packaged images | VERIFIED_RUNTIME guest empty and query accepted. Screen has loading, retry/error and empty handling. Authenticated and positive-card behavior unverified. |
| Search and categories | Discover local filtering plus For You `q`, category/filter parameters and repository query. Knowledge category API separate | Category/brand indexes. Search is escaped `ILIKE` over title, brand, category and subcategory | VERIFIED_RUNTIME query-empty result. Paging contract exists. Arbitrary category coverage, positive matches, typo/alias/synonym expansion, autocomplete, recents, embeddings, image and NL search unverified or NOT_FOUND on this customer surface. |
| Trending | Discovery trend route and separately `/v1/trends/analysis`, `/v1/trending`; Flutter Discover and legacy trending clients | Observation and source tables empty. Image coverage unknown | VERIFIED_RUNTIME unauthenticated rejection. Positive authenticated trends, observation freshness and confidence calibration unverified. |
| Complete Looks | `/v1/discovery/looks/complete`, deterministic slot construction and wardrobe toggle | Products and wardrobe empty | VERIFIED_RUNTIME guest wardrobe-off empty result. Slot fill, actual owned inputs, gap navigation and budget/currency behavior require populated verification. |
| Visual cards and detail | Flutter Discover cards and route argument/context models. Product images and explanatory attributes come from feed, details use product/offer contracts or provided model | Static/external URL handling present, R2 unverified | VERIFIED_STATIC images and fallback paths. Responsive browser, image policy and positive navigation BLOCKED by target and content. |
| Commerce | Product offers route, retailer redirect, Flutter offer launcher and disclosure paths | Offer/retailer/price schema present, 0 rows | VERIFIED_RUNTIME unknown product 404. Existing GET redirect is a mutating attribution action and was deliberately not executed. |
| Saved / Today / Looks | `looks.py`, curated and Today flows, saved lookup/delete, Flutter Discover/Home/Profile call paths | 8 seeded looks, 0 saved | VERIFIED_RUNTIME GET looks auth rejection. Genuinely recommended-item save/restore and complete look identity across tabs unknown. |
| Wardrobe / Stylist / profile | Existing Flutter feature clients and owner routes, direct wardrobe use in For You and Complete Looks, independent assistant and analysis endpoints | User, wardrobe, analysis and media state empty. AI/storage unverified | VERIFIED_STATIC existing contracts. Prefill, persistence and owner-based quality journey unverified here. |
| Knowledge | `knowledge.py`, static catalogue, FFO listing and local file-backed domain | DB-independent contents except context used via separate APIs | VERIFIED_RUNTIME 8 knowledge looks, 5 categories, 28 FFO schema entries. Public knowledge list and personalized guidance are distinct surfaces. |
| Interactions | `POST /v1/discovery/events`, typed app client, event id/owner scoping. Generic `/v1/events`, `/v1/feedback` and assistant feedback separate | No Discovery event rows | VERIFIED_STATIC, mutation outside audit. Favourites/suggestions relationship has static evidence, but direct ranking lift and click-to-commission flow are UNKNOWN. |

### Endpoint inventory

The detailed mounted route catalog at the end of this section uses generated OpenAPI for input/output types and documented error codes, with handler/dependency symbols from source. It is a route inventory with the family dependency key below. FastAPI validation yields 422 where declared. Other errors can be emitted by code independently of OpenAPI. `guest` in a row's runtime column denotes the exact guest probe described in Section 14, with no owner credential supplied.

| Family | Purpose, dependencies and Flutter connection |
|---|---|
| Discovery | For You reads products, FFO and optional owner state. Complete Looks reads products and optional wardrobe. Trending reads observations. Product details/offers read retailer records, redirect uses URL validation and writes an event. Flutter Discover client and detail views. |
| Looks, outfits, events | Looks is curated/recommended/saved, outfits is composition/generation/saving, events represent user occasions. SQL owner and wardrobe state where applicable. Home/Discover/Profile, outfit builder and events features. |
| Trends, trending | Computed catalogue/observation and legacy trend surfaces. Trends evaluation contracts are distinct guidance surfaces. Flutter clients exist for legacy trends and trend consumption, with positive evaluation placement unverified. |
| Wardrobe, users, learning | Owner-specific wardrobe, preferences, profile and learning state, SQL-backed except explicit ephemeral paths. Flutter wardrobe/profile/learning. Wardrobe media uses storage references. |
| Assistant, reasoning, feedback, analysis | Assistant chat/feedback and typed appearance workflows use owner data on durable paths. Image workflows may use media storage, vision or model services, with ephemeral contracts for supported modes. Flutter Stylist, Scan and appearance features. |
| Knowledge | File-backed FFO and catalogue read surfaces, no paid provider needed. Used by knowledge tooling and domain consumers. Frontend call site for each operator/schema route was not established. |
| Media, try-on | Upload authorization, object URL and asynchronous try-on jobs. SQL lease/state, configured storage and optional try-on worker/provider. Flutter media and try-on. |
| Auth, runtime | Auth/session, probes and metrics. Flutter auth for customer identity. Metrics and readiness have operational consumers rather than customer tab call sites. |
| Method and route | Inputs | Output and documented error codes | Identity / handler / direct dependencies | Probe |
|---|---|---|---|---|
| GET `/health` | — | 200 object | see handler · `main.py:243 health` | 200 |
| GET `/health/ready` | detailed | 200 object, 422 | see handler · `main.py:281 ready` · get_db, get_ollama_probe | — |
| GET `/metrics` | — | 200 — | see handler · `main.py:249 metrics` | — |
| GET `/ready` | detailed | 200 object, 422 | see handler · `main.py:281 ready` · get_db, get_ollama_probe | 200 |
| POST `/v1/analysis/aesthetic/guidance/v1` | authorization · Payload | 200 AestheticGuidanceResponse, 503, 422 | owner · `garment_guidance.py:487 owner_guidance` · get_current_user_id, get_garment_guidance_gate, get_garment_guidance_owner_repository, get_garment_guidance_wardrobe_repository | — |
| POST `/v1/analysis/aesthetic/guidance/v1/ephemeral` | Payload | 200 AestheticGuidanceResponse, 503, 422 | see handler · `garment_guidance.py:473 guest_guidance` · ephemeral_rate_limit, get_garment_guidance_gate | — |
| POST `/v1/analysis/body-appearance` | Idempotency-Key, authorization · Body_create_body_appearance_run_v1_analysis_body_appearance_post | 202 AsyncAccepted, 422 | owner · `analysis.py:243 create_body_appearance_run` · get_current_user_id, get_db | — |
| POST `/v1/analysis/color/guidance/v1` | authorization · Payload | 200 ColorGuidanceResponse, 503, 422 | owner · `garment_guidance.py:487 owner_guidance` · get_current_user_id, get_garment_guidance_gate, get_garment_guidance_owner_repository, get_garment_guidance_wardrobe_repository | — |
| POST `/v1/analysis/color/guidance/v1/ephemeral` | Payload | 200 ColorGuidanceResponse, 503, 422 | see handler · `garment_guidance.py:473 guest_guidance` · ephemeral_rate_limit, get_garment_guidance_gate | — |
| POST `/v1/analysis/garment` | Idempotency-Key, authorization · Body_create_garment_run_v1_analysis_garment_post | 202 AsyncAccepted, 401, 409, 413, 422, 503 | owner · `analysis.py:310 create_garment_run` · get_current_user_id, get_db, get_storage_adapter | — |
| POST `/v1/analysis/garment/ephemeral` | Body_create_garment_ephemeral_v1_analysis_garment_ephemeral_post | 200 object, 422, 429, 503 | see handler · `analysis.py:581 create_garment_ephemeral` · ephemeral_rate_limit | — |
| POST `/v1/analysis/garment/guidance/v1` | authorization · Payload | 200 GarmentGuidanceResponse, 503, 422 | owner · `garment_guidance.py:487 owner_guidance` · get_current_user_id, get_garment_guidance_gate, get_garment_guidance_owner_repository, get_garment_guidance_wardrobe_repository | — |
| POST `/v1/analysis/garment/guidance/v1/ephemeral` | Payload | 200 GarmentGuidanceResponse, 503, 422 | see handler · `garment_guidance.py:473 guest_guidance` · ephemeral_rate_limit, get_garment_guidance_gate | — |
| DELETE `/v1/analysis/garment/runs/{run_id}/assets` | run_id*, authorization | 200 CleanupExtractionAssetsResponse, 401, 404, 422 | owner · `analysis.py:464 cleanup_garment_extraction_assets` · get_current_user_id, get_db, get_storage_adapter | — |
| POST `/v1/analysis/garment/runs/{run_id}/save` | run_id*, Idempotency-Key, authorization · SaveExtractedGarmentsRequest | 200 SaveExtractedGarmentsResponse, 401, 404, 409, 422, 503 | owner · `analysis.py:411 save_extracted_garments` · get_current_user_id, get_db, get_storage_adapter | — |
| POST `/v1/analysis/grooming` | Idempotency-Key, authorization · CreateGroomingRunRequest/null | 202 AsyncAccepted, 422, 401, 409 | owner · `analysis.py:217 create_grooming_run` · get_current_user_id, get_db | — |
| POST `/v1/analysis/grooming/ephemeral` | EphemeralGroomingProfile | 200 object, 422, 429, 503 | see handler · `analysis.py:553 create_grooming_ephemeral` · ephemeral_rate_limit | — |
| POST `/v1/analysis/grooming/guidance/v1` | authorization · Payload | 200 EligibleGroomingResponse, 503, 422 | owner · `garment_guidance.py:487 owner_guidance` · get_current_user_id, get_garment_guidance_gate, get_garment_guidance_owner_repository, get_garment_guidance_wardrobe_repository | — |
| POST `/v1/analysis/grooming/guidance/v1/ephemeral` | Payload | 200 EligibleGroomingResponse, 503, 422 | see handler · `garment_guidance.py:473 guest_guidance` · ephemeral_rate_limit, get_garment_guidance_gate | — |
| POST `/v1/analysis/hairstyle` | Idempotency-Key, authorization · Body_create_hairstyle_run_v1_analysis_hairstyle_post | 202 AsyncAccepted, 422, 401, 409 | owner · `analysis.py:126 create_hairstyle_run` · get_current_user_id, get_db | — |
| POST `/v1/analysis/hairstyle/ephemeral` | Body_create_hairstyle_ephemeral_v1_analysis_hairstyle_ephemeral_post | 200 object, 422, 429, 503 | see handler · `analysis.py:486 create_hairstyle_ephemeral` · ephemeral_rate_limit | — |
| POST `/v1/analysis/occasion/guidance/v1` | authorization · Payload | 200 OccasionGuidanceResponse, 503, 422 | owner · `occasion_guidance.py:955 owner_occasion_guidance` · get_current_user_id, get_occasion_guidance_catalog_repository, get_occasion_guidance_event_repository, get_occasion_guidance_gate, get_occasion_guidance_owner_repository, get_occasion_guidance_saved_look_repository, get_occasion_guidance_wardrobe_repository, get_occasion_guidance_weather_context | — |
| POST `/v1/analysis/occasion/guidance/v1/ephemeral` | Payload | 200 OccasionGuidanceResponse, 503, 422 | see handler · `occasion_guidance.py:916 guest_occasion_guidance` · ephemeral_rate_limit, get_occasion_guidance_catalog_repository, get_occasion_guidance_gate, get_occasion_guidance_weather_context | — |
| POST `/v1/analysis/outfit` | Idempotency-Key, authorization · Body_create_outfit_run_v1_analysis_outfit_post | 202 AsyncAccepted, 401, 409, 413, 422, 503 | owner · `analysis.py:270 create_outfit_run` · get_current_user_id, get_db | — |
| POST `/v1/analysis/outfit/ephemeral` | Body_create_outfit_ephemeral_v1_analysis_outfit_ephemeral_post | 200 object, 422, 429, 503 | see handler · `analysis.py:521 create_outfit_ephemeral` · ephemeral_rate_limit | — |
| POST `/v1/analysis/outfit/guidance/v1` | authorization · EvaluateOutfit | 200 OutfitGuidanceResponse, 503, 422 | owner · `garment_guidance.py:487 owner_guidance` · get_current_user_id, get_garment_guidance_gate, get_garment_guidance_owner_repository, get_garment_guidance_wardrobe_repository | — |
| POST `/v1/analysis/outfit/guidance/v1/ephemeral` | EvaluateOutfit | 200 OutfitGuidanceResponse, 503, 422 | see handler · `garment_guidance.py:473 guest_guidance` · ephemeral_rate_limit, get_garment_guidance_gate | — |
| GET `/v1/analysis/runs` | page, page_size, authorization | 200 AnalysisRunList, 422, 401 | owner · `analysis.py:194 list_analysis_runs` · get_current_user_id, get_db | — |
| GET `/v1/analysis/runs/{run_id}` | run_id*, authorization | 200 AnalysisRun, 404, 422, 401 | owner · `analysis.py:178 get_analysis_run` · get_current_user_id, get_db | — |
| GET `/v1/analysis/runs/{run_id}/candidates/{candidate_id}/image` | run_id*, candidate_id*, authorization | 200 —, 401, 404, 503, 422 | owner · `analysis.py:351 get_garment_candidate_crop_image` · get_current_user_id, get_db, get_storage_adapter | — |
| POST `/v1/assistant/chat` | authorization · AssistantRequest | 200 AssistantReply, 422 | see handler · `main.py:550 assistant_chat` · get_db, get_weather_provider | — |
| POST `/v1/assistant/chat-with-image` | Body_chat_with_image_v1_assistant_chat_with_image_post | 200 AssistantReply, 422, 429, 503 | see handler · `assistant.py:122 chat_with_image` · ephemeral_rate_limit | — |
| POST `/v1/assistant/feedback` | authorization · AssistantCardFeedback | 204, 401, 422, 429 | owner · `assistant.py:40 submit_assistant_card_feedback` · get_current_user_id, get_db | — |
| POST `/v1/auth/login` | LoginRequest | 200 AuthResponse, 401, 422, 429 | see handler · `auth.py:116 sign_in` · auth_rate_limit, get_db | — |
| POST `/v1/auth/logout` | authorization | 204, 401, 422 | see handler · `auth.py:138 sign_out` · get_db | — |
| POST `/v1/auth/register` | Idempotency-Key · RegisterRequest | 201 AuthResponse, 409, 422, 429 | see handler · `auth.py:83 register_account` · auth_rate_limit, get_db | — |
| POST `/v1/auth/social` | SocialSignInRequest | 200 —, 422, 502 | see handler · `auth.py:169 social_sign_in` · get_db | — |
| POST `/v1/discovery/events` | authorization · DiscoveryEventsBatchRequest | 202 DiscoveryEventsIngestResponse, 422 | optional · `discovery.py:622 ingest_discovery_events` · get_discovery_event_repository, get_optional_user_id | — |
| GET `/v1/discovery/for-you` | page, page_size, categories, exclude_categories, brands, exclude_brands, min_price, max_price, currency, colors, materials, fits, silhouettes, in_stock_only, include_synthetic, is_guest, q, authorization | 200 ForYouDiscoveryResponse, 422 | optional · `discovery.py:151 get_for_you_recommendations` · get_candidate_repository, get_optional_user_id, get_user_state_repository, get_wardrobe_repository | guest 200 · 0 |
| GET `/v1/discovery/looks/complete` | limit, max_budget, target_occasion, target_aesthetic, anchor_product_id, anchor_wardrobe_item_id, allow_wardrobe, include_synthetic, authorization | 200 CompleteLooksDiscoveryResponse, 422 | optional · `discovery.py:335 get_complete_looks` · get_candidate_repository, get_optional_user_id, get_wardrobe_repository | guest 200 · 0 |
| GET `/v1/discovery/offers/{offer_id}/redirect` | offer_id*, guest_session_id, surface, position, authorization | 307 —, 422 | optional · `discovery.py:748 redirect_to_offer` · get_candidate_repository, get_discovery_event_repository, get_optional_user_id | — |
| GET `/v1/discovery/products/{product_id}/offers` | product_id* | 200 ProductOffersResponse, 422 | see handler · `discovery.py:648 get_product_offers` · get_candidate_repository | 404 missing product |
| GET `/v1/discovery/trending` | window_start, window_end, limit, category, authorization | 200 DiscoveryTrendingResponse, 422 | owner · `discovery.py:511 get_discovery_trending` · get_current_user_id, get_trend_repository | guest 401 |
| POST `/v1/events` | authorization · EventCreate | 201 UserEvent, 401, 422 | owner · `events.py:109 create_event` · get_current_user_id, get_db | — |
| GET `/v1/events` | from, sort, order, page, page_size, authorization | 200 UserEventList, 401, 422 | owner · `events.py:137 list_events` · get_current_user_id, get_db | — |
| GET `/v1/events/{event_id}` | event_id*, authorization | 200 UserEvent, 401, 404, 422 | owner · `events.py:169 get_event` · get_current_user_id, get_db | — |
| PUT `/v1/events/{event_id}` | event_id*, authorization · EventUpdate | 200 UserEvent, 401, 404, 422 | owner · `events.py:185 update_event` · get_current_user_id, get_db | — |
| DELETE `/v1/events/{event_id}` | event_id*, authorization | 204, 401, 404, 422 | owner · `events.py:215 delete_event` · get_current_user_id, get_db | — |
| POST `/v1/events/{event_id}/outfit` | event_id*, authorization | 200 app__api__schemas__events__OutfitRecommendation, 401, 404, 422, 503 | owner · `events.py:237 generate_event_outfit` · get_current_user_id, get_db | — |
| POST `/v1/feedback` | Idempotency-Key, authorization · FeedbackCreate | 204, 401, 404, 409, 422, 429 | owner · `feedback.py:47 submit_recommendation_feedback` · get_current_user_id, get_db | — |
| GET `/v1/knowledge/categories` | page, page_size | 200 VocabularyList, 422 | see handler · `knowledge.py:92 list_knowledge_categories` · get_db | 200 · 5 |
| GET `/v1/knowledge/colors` | page, page_size | 200 VocabularyList, 422 | see handler · `knowledge.py:112 list_knowledge_colors` · get_db | — |
| GET `/v1/knowledge/ffo` | page, page_size | 200 FfoSchemaList, 422 | see handler · `knowledge.py:184 list_ffo_schemas` | 200 · total 28 |
| GET `/v1/knowledge/ffo/{name}` | name* | 200 object, 404, 422 | see handler · `knowledge.py:202 get_ffo_schema` | — |
| GET `/v1/knowledge/items` | page, page_size | 200 ItemReferenceList, 422 | see handler · `knowledge.py:167 list_knowledge_items` | — |
| GET `/v1/knowledge/looks` | occasion, style, page, page_size | 200 KnowledgeLookList, 422 | see handler · `knowledge.py:67 list_knowledge_looks` | 200 · 8 |
| GET `/v1/knowledge/materials` | page, page_size | 200 VocabularyList, 422 | see handler · `knowledge.py:132 list_knowledge_materials` · get_db | — |
| GET `/v1/knowledge/occasions` | page, page_size | 200 VocabularyList, 422 | see handler · `knowledge.py:150 list_knowledge_occasions` | — |
| GET `/v1/learning/journey/history` | timezone, limit, authorization | 200 StyleJourneyHistoryResponse, 401, 422, 429 | owner · `learning.py:109 get_style_journey_history` · get_current_user_id, get_db | — |
| POST `/v1/learning/journey/snapshots` | authorization · RecordWeeklySnapshotRequest | 200 WeeklySnapshotResponse, 401, 422, 429 | owner · `learning.py:155 record_weekly_snapshot` · get_current_user_id, get_db | — |
| GET `/v1/learning/summary` | authorization | 200 LearningSummary, 401, 429, 422 | owner · `learning.py:69 get_learning_summary` · get_current_user_id, get_db | — |
| GET `/v1/looks` | occasion, style, fit, cursor, limit, authorization | 200 LookFeed, 401, 422 | owner · `looks.py:420 get_look_feed` · get_current_user_id | guest 401 |
| GET `/v1/looks/for-you` | cursor, limit, authorization | 200 ForYouFeed, 401, 422 | owner · `looks.py:468 get_for_you_feed` · get_current_user_id, get_db | — |
| POST `/v1/looks/saved` | Idempotency-Key, authorization · SaveLookRequest | 201 SavedLook, 404, 409, 422, 401 | owner · `looks.py:299 save_look` · get_current_user_id, get_db | — |
| GET `/v1/looks/saved` | page, page_size, include_items, authorization | 200 SavedLookList, 422, 401 | owner · `looks.py:334 list_saved_looks` · get_current_user_id, get_db, get_storage_adapter | — |
| GET `/v1/looks/saved/{saved_look_id}` | saved_look_id*, include_items, authorization | 200 SavedLook, 401, 404, 422 | owner · `looks.py:372 get_saved_look` · get_current_user_id, get_db, get_storage_adapter | — |
| DELETE `/v1/looks/saved/{saved_look_id}` | saved_look_id*, authorization | 204, 401, 404, 422 | owner · `looks.py:399 delete_saved_look` · get_current_user_id, get_db | — |
| GET `/v1/looks/today` | variant, vibe, city, lat, lon, latitude, longitude, authorization | 200 TodayLook, 401, 404, 422 | owner · `looks.py:140 get_today_look` · get_current_user_id, get_db, get_storage_adapter, get_weather_provider | — |
| POST `/v1/looks/today` | seed, vibe, city, lat, lon, latitude, longitude, occasion, keepId, rank, replaceId, authorization | 200 TodayLook, 401, 404, 422, 503 | owner · `looks.py:192 regenerate_today_look` · get_current_user_id, get_db, get_storage_adapter, get_weather_provider | — |
| POST `/v1/looks/today/save` | Idempotency-Key, authorization · SaveLookRequest | 201 SavedLook, 404, 409, 422, 401 | owner · `looks.py:247 save_today_look` · get_current_user_id, get_db | — |
| GET `/v1/looks/{look_id}` | look_id*, authorization | 200 LookDetail, 401, 404, 422 | owner · `looks.py:510 get_look_detail` · get_current_user_id | — |
| POST `/v1/media/uploads` | Idempotency-Key, authorization · UploadAuthorizationRequest | 201 UploadAuthorizationResponse, 401, 409, 422, 429, 500, 503 | owner · `media.py:51 authorize_media_upload` · get_current_user_id, get_db, get_storage_adapter | — |
| POST `/v1/media/uploads/{upload_id}/complete` | upload_id*, authorization · UploadCompleteRequest/null | 200 PublishedMediaRefResponse, 400, 401, 404, 409, 410, 422, 429, 500, 503 | owner · `media.py:113 complete_media_upload` · get_current_user_id, get_db, get_storage_adapter | — |
| GET `/v1/media/url` | uploadId, objectKey, authorization | 200 MediaDownloadUrlResponse, 401, 404, 422, 500 | owner · `media.py:145 get_media_url` · get_current_user_id, get_db, get_storage_adapter | — |
| POST `/v1/outfits/candidates` | authorization · OutfitCandidatesRequest | 200 OutfitCandidatesResponse, 401, 422, 429 | owner · `outfits.py:309 get_outfit_candidates` · get_current_user_id, get_db, get_storage_adapter | — |
| POST `/v1/outfits/compose` | authorization · OutfitCompositionRequest | 200 OutfitCompositionResponse, 401, 422, 429, 503 | owner · `outfits.py:345 compose_outfits` · get_current_user_id, get_db, get_storage_adapter | — |
| POST `/v1/outfits/generate` | authorization · OutfitGenerateRequest | 200 app__api__schemas__outfits__OutfitRecommendation, 401, 422, 429, 503 | owner · `outfits.py:115 generate_outfit` · get_current_user_id, get_db | — |
| POST `/v1/outfits/saved` | Idempotency-Key, authorization · SaveLookRequest | 201 SavedLook, 401, 404, 409, 422, 429 | owner · `outfits.py:167 save_outfit` · get_current_user_id, get_db | — |
| POST `/v1/outfits/swap-slot` | authorization · OutfitSlotSwapRequest | 200 OutfitSlotSwapResponse, 401, 404, 409, 422, 429, 503 | owner · `outfits.py:251 swap_outfit_slot` · get_current_user_id, get_db | — |
| POST `/v1/reasoning` | authorization · FashionReasoningRequest | 200 FashionReasoningResponse, 422, 429, 502, 503, 504 | see handler · `reasoning.py:107 reason_fashion_query` · get_fashion_reasoner, reasoning_rate_limit | — |
| POST `/v1/reasoning/query` | authorization · FashionReasoningRequest | 200 FashionReasoningResponse, 422, 429, 502, 503, 504 | see handler · `reasoning.py:107 reason_fashion_query` · get_fashion_reasoner, reasoning_rate_limit | — |
| GET `/v1/trending` | region, limit, authorization | 200 TrendingFeed, 422 | owner · `trending.py:87 get_trending` · get_current_user_id | guest 401 |
| GET `/v1/trending/{trend_id}` | trend_id*, authorization | 200 TrendItemSchema, 422 | owner · `trending.py:111 get_trend_detail` · get_current_user_id | — |
| GET `/v1/trends/analysis` | window_start, window_end, authorization | 200 TrendAnalysisResponse, 422 | owner · `trend_analysis.py:199 get_trend_analysis` · get_current_user_id, get_trend_repository | guest 401 |
| POST `/v1/trends/evaluation/v1` | authorization · TrendEvaluationRequestSchema | 200 TrendEvaluationResponseSchema, 503, 422 | owner · `trend_analysis.py:489 evaluate_trend_owner` · get_current_user_id, get_media_attention_repository, get_search_interest_repository, get_trend_evaluation_gate, get_trend_repository, get_trend_user_state_repository, get_trend_wardrobe_repository | — |
| POST `/v1/trends/evaluation/v1/ephemeral` | EphemeralTrendEvaluationRequestSchema | 200 TrendEvaluationResponseSchema, 503, 422 | see handler · `trend_analysis.py:523 evaluate_trend_ephemeral` · ephemeral_rate_limit, get_media_attention_repository, get_search_interest_repository, get_trend_evaluation_gate, get_trend_repository | — |
| GET `/v1/tryon/capabilities` | authorization | 200 TryOnCapabilitiesResponse, 401, 422 | owner · `tryon.py:51 get_tryon_capabilities` · get_current_user_id | — |
| POST `/v1/tryon/jobs` | Idempotency-Key, authorization · Body_submit_tryon_job_v1_tryon_jobs_post | 202 TryOnJobSubmitted, 401, 409, 422, 429, 503 | owner · `tryon.py:223 submit_tryon_job` · get_current_user_id, get_storage_adapter, get_tryon_repository, get_tryon_wardrobe_repository, tryon_rate_limit | — |
| GET `/v1/tryon/jobs/{job_id}` | job_id*, authorization | 200 TryOnJobStatus, 401, 404, 422 | owner · `tryon.py:311 get_tryon_job` · get_current_user_id, get_storage_adapter, get_tryon_repository | — |
| DELETE `/v1/tryon/jobs/{job_id}` | job_id*, authorization | 204, 401, 404, 422 | owner · `tryon.py:507 delete_tryon_job` · get_current_user_id, get_storage_adapter, get_tryon_repository | — |
| POST `/v1/tryon/jobs/{job_id}/cancel` | job_id*, authorization | 200 TryOnJobStatus, 401, 404, 409, 422 | owner · `tryon.py:475 cancel_tryon_job` · get_current_user_id, get_tryon_repository | — |
| GET `/v1/tryon/jobs/{job_id}/image` | job_id*, authorization | 200 —, 401, 404, 409, 422 | owner · `tryon.py:371 get_tryon_image` · get_current_user_id, get_storage_adapter, get_tryon_repository | — |
| POST `/v1/tryon/jobs/{job_id}/retry` | job_id*, authorization | 202 TryOnJobSubmitted, 401, 404, 409, 422 | owner · `tryon.py:438 retry_tryon_job` · get_current_user_id, get_storage_adapter, get_tryon_repository, get_tryon_wardrobe_repository, tryon_rate_limit | — |
| GET `/v1/users/me` | authorization | 200 ProfileView, 401, 404, 422 | owner · `users.py:343 get_me` · get_current_user_id, get_db | — |
| PATCH `/v1/users/me` | authorization · UpdatePreferencesRequest | 200 ProfileView, 401, 404, 422 | owner · `users.py:379 update_me` · get_current_user_id, get_db | — |
| DELETE `/v1/users/me` | authorization | 204, 401, 404, 429, 503, 422 | owner · `users.py:482 delete_me` · auth_rate_limit, get_current_user_id, get_db, get_storage_adapter | — |
| POST `/v1/users/me/attribute-actions` | authorization · AttributeActionRequest | 200 ProfileView, 401, 404, 409, 422 | owner · `users.py:358 apply_attribute_action` · get_current_user_id, get_db | — |
| GET `/v1/users/me/facial-profile` | journey, authorization | 200 object, 401, 404, 422 | owner · `users.py:321 get_my_facial_profile` · get_current_user_id, get_db | — |
| POST `/v1/users/me/learning-controls` | authorization · LearningControlRequest | 200 ProfileView, 422 | owner · `users.py:288 apply_learning_control` · get_current_user_id, get_db | — |
| GET `/v1/users/me/preference-suggestions` | authorization | 200 PreferenceSuggestionsView, 422 | owner · `users.py:273 get_preference_suggestions` · get_current_user_id, get_db | — |
| POST `/v1/users/me/preference-suggestions/{suggestion_id}/review` | suggestion_id*, authorization · ReviewPreferenceSuggestion | 200 ProfileView, 422 | owner · `users.py:303 review_preference_suggestion` · get_current_user_id, get_db | — |
| GET `/v1/wardrobe/insight` | authorization | 200 WardrobeInsight, 401, 204, 429, 422 | owner · `wardrobe.py:323 get_wardrobe_insight` · get_current_user_id, get_db | — |
| GET `/v1/wardrobe/items` | category, color, sort, order, page, page_size, authorization | 200 ListEnvelope, 401, 422, 429 | owner · `wardrobe.py:121 list_wardrobe_items` · get_current_user_id, get_db, get_storage_adapter | — |
| POST `/v1/wardrobe/items` | authorization · WardrobeItemCreate | 201 WardrobeItem-Output, 401, 409, 422, 413, 429 | owner · `wardrobe.py:176 add_wardrobe_item` · get_current_user_id, get_db, get_storage_adapter | — |
| GET `/v1/wardrobe/items/{item_id}` | item_id*, authorization | 200 WardrobeItem-Output, 401, 404, 422 | owner · `wardrobe.py:218 get_wardrobe_item` · get_current_user_id, get_db, get_storage_adapter | — |
| PATCH `/v1/wardrobe/items/{item_id}` | item_id*, authorization · WardrobeItemPatch | 200 WardrobeItem-Output, 401, 404, 422 | owner · `wardrobe.py:242 update_wardrobe_item` · get_current_user_id, get_db, get_storage_adapter | — |
| DELETE `/v1/wardrobe/items/{item_id}` | item_id*, authorization | 204, 401, 404, 503, 422 | owner · `wardrobe.py:294 delete_wardrobe_item` · get_current_user_id, get_db, get_storage_adapter | — |
| GET `/v1/wardrobe/wear-summary` | authorization | 200 WearSummary, 401, 429, 422 | owner · `wardrobe.py:440 get_wear_summary` · get_current_user_id, get_db | — |
| POST `/v1/wardrobe/wears` | Idempotency-Key, authorization · WearEventLogRequest | 201 WearEventLogResponse, 401, 404, 409, 422 | owner · `wardrobe.py:358 log_wear_events` · get_current_user_id, get_db | — |
| GET `/v1/wardrobe/wears` | item_id, page, page_size, authorization | 200 WearEventList, 401, 422 | owner · `wardrobe.py:402 list_wear_events` · get_current_user_id, get_db | — |

`*` marks required parameters. “See handler” covers public or route-local policy, including credentials submitted in auth bodies, approval gates and internal checks. An em dash in Probe means no direct smoke. Routes hidden from OpenAPI are `POST /v1/outfits/generate-multi` (compatibility composition, `OutfitCompositionRequest` → `OutfitCompositionResponse`), and operator-only `GET /v1/tryon/health`, `GET /v1/tryon/health/credits`, `POST /v1/tryon/maintenance/retention-cleanup` (worker/provider diagnostics and mutation respectively, 200/401 documented). `GET /v1/media/url` additionally accepts undocumented snake_case parameter aliases. Several route families overlap in data or wording: curated Looks and knowledge Looks, legacy and Discovery For You, legacy and computed Trending, general and Discovery event streams, and save paths for looks and generated outfits. Their contracts must be tested separately.

## 10. Cross-module integration report

| Journey | Connection and classification |
|---|---|
| Discover hairstyle → personal suitability | **Partially connected.** Curated hair cards, distinct hairstyle analysis and FFO rules exist. A generic fashion product rank based on style/wardrobe does not establish hair suitability, and this audit found no validated item-ID-to-analysis round trip. |
| Discover hairstyle → AI Stylist | **Disconnected for a verified shared candidate context.** Stylist exists as an independent flow. No stable automatic handoff with selected hair reference, evidence and source rights was verified. |
| Discover outfit → save → retrieve | **Partially connected.** Discover detail and existing Saved Looks routes provide components. Complete Looks identity and fresh-session reopening of a positive Discover result were unverified. FRA-02B verified other save/retrieve paths historically. |
| Discover outfit → use wardrobe | **Partially connected.** Optional wardrobe dependency and outfit slot selection are implemented. No owned rows were present here. |
| Discover outfit → find missing items | **Partially connected.** Slot/gap results, product cards and retailer offers are available as contracts. No positive composed set or reliable all-item subtotal was observed. |
| Discover product → retailer offers | **Connected in code, positive runtime unknown.** Product ID joins active offers and variants, with comparative price/freshness payload and a Flutter comparison sheet. 404 was observed for an absent product. |
| Discover → save preferences | **Partially connected.** User Model preference and learning APIs exist. Interaction signals can produce suggestions depending on eligible consumers; direct durable capture from every Discovery action is unverified. |
| Feedback → future recommendations | **Partially connected.** Typed interactions, idempotency and preference suggestion infrastructure exist. Systematic ranking adaptation, quality change and consent behavior have no observed production evidence. |
| Home / Profile / recommendation history | **Partially connected.** Today/curated looks, saved content, owner preference and analysis-history APIs exist alongside Discover. A universal Discovery recommendation-history timeline or shared ID across all kinds was not found. |
| FFO / media / try-on | **Partially connected.** The FFO bridge enriches typed candidates, AI Stylist uses separate knowledge/context paths, and media URLs and try-on are existing reusable contracts. No direct licensed Discovery visual asset forwarded into a real try-on was verified. |

### Personalization, search, trends and synchronization

`application/for_you.py::_resolve_context` bypasses owner reads for guest, merges explicit and stored categories, brands, occasions, colours, materials, fits, silhouettes, aesthetics, price range and currency for authenticated users, and reads owner wardrobe for affinity. Missing preference evidence is neutral. Candidate search → hard exclusions/budget → bridge enrichment → scoring → stable ranking and explanations is deterministic in this route. Face shape, hair length/type, beard traits, body attributes, saved looks and past clicks were not established as direct rank features in this route. Some are available elsewhere in User Model, appearance analysis or Stylist. Returning users can have different inputs and suggestions than guests/new users. Relevance and causal adaptation were not measured. FFO aliases and relationships support canonical enrichment. Unmapped data remains available with limited evidence, while reviewed/draft artifacts and broader guidance rollout require their own gates. FFO lexical retrieval, synonym handling inside knowledge, and deterministic similarity helpers are not evidence of general Discovery semantic search. The current practical search baseline is existing paginated filtered SQL, with catalogue kind/occasion/suitability coverage constrained by existing records and route schemas.

`CollectSource` writes bounded runs, hashes raw payloads, maps source identity and writes observations. Retailer offer updates can update timestamps/price history. An active-offer predicate and stock/availability fields are present. Novel raw hashes and upsert keys help repeat batches converge. No provider-wide change-data cursor, completed scan reconciliation of disappeared inventory, automatic stale deactivation, durable production schedule or recent successful collection was verified. Read-only command to enumerate built-in sources from `backend/`: `.venv/bin/python -m app.application.collection --list-sources`. Existing write invocation, reference only: `.venv/bin/python -m app.application.collection --source <fixture_catalog|fashion_seed|amazon_in|youtube_in> --max-records 200`; YouTube also supports `--prune-expired`. GDELT and search-interest have separate callable workflows. Raw evidence retention is implemented for supported sources, and automated retention success remains UNKNOWN.

Trend code in `app/domain/services/trends.py` has bounded freshness windows (24–168h) and a heuristic confidence blend of volume, coverage and freshness. Catalogue movements reflect supply/observations, synthetic search interest is labeled, and GDELT is media attention with time, source and geographic metadata. YouTube has raw source/channel evidence. No real consumer demand or fresh reach was verified. Legacy `app/trending/domain.py` has a distinct feed. Multi-retailer pricing and redirect attribution are supported statically in `repositories.py` and `discovery.py`, while currency conversion, settlement/commission reporting, automatic inventory synchronization and per-merchant legal compliance were not verified. Historical FRA-02C recorded two Discover currency assertions and a null-currency/uncapped subtotal concern. This audit did not change or rerun those particular failures.

Flutter source review covered `features/discover/presentation/discover_screen.dart`, `look_details_screen.dart`, the editorial/offer/impression widgets, `data/discover_repository.dart`, and `data/discover_client.dart`. UI has live request branches as well as bundled editorial/mock material in `discover_mock_data.dart`, used by the screen. Guest session, established user and empty/error/load branches exist. Legacy `getForYouFeed` and `getLookDetail` both have presentation call sites. API-exposed provider collection is not a customer screen control. Existing client methods across application families were inventoried by route/feature. Exhaustive deprecation of every duplicate call path would require instrumented UI coverage. No browser visit was conducted because the configured target was unavailable and the isolated target lacked populated data.

## 11. Security and operational risk register

| Severity | Evidence and consequence | Mitigation / verification |
|---|---|---|
| High | Configured database refused connections. 55432 is verified test data and has no positive Discovery catalogue. A superficially healthy build can show empty content. | Identify owner, intended role, target, revision and authorized data baseline per environment. Keep separate test and runtime DSNs. |
| High | R2 settings exist, but access policy and real asset lifecycle are unknown. Upload completion enforces size (2 MiB staging/canonical checks), image validation, bounded processing, and object metadata. Real private asset isolation remains unverified. | Obtain independently scoped test bucket/principal and authorized aggregate read-only access. Review URL expiry, deletion, origin, ACL, signed object key scope and recovery. |
| High | Raw payloads, product images, media attention inputs and user interactions have different legal and privacy boundaries. No rights ledger or approved catalogue inventory observed. | Establish provider licence, attribution, expiry, retention, consent and disclosure evidence before customer publication. |
| High | Lack of observed scheduler, operational collection history and stale-feed reconciliation means content can age silently. | Specify freshness SLO, alert on failed runs and lag, verify per-source recovery and replay semantics. |
| High | Two tracked database dumps of unknown sensitivity/recovery value. | Confirm provenance and sanitize through repository governance if needed. Verify managed backup cadence and restore in isolation. |
| High | Auth and owner scope appear in dependencies and repository reads. Positive cross-owner Discovery/offer/media coverage is missing in this run. | Verify allowed and denied contract combinations with disposable accounts before enabling real data. Avoid provider/raw payloads in logs. |
| Medium | Merchant redirect has allowlist/validation behavior and mutates event data from GET. No intrusive test run. Image resolution and storage/upload handling are distinct URL boundaries with separate SSRF considerations. | Confirm URL policy for redirects, remote fetches and signed links, including destination origin and no private network access. Verify click semantics, idempotency and disclosure. |
| Medium | Event owner/guest scoped unique keys, transaction commits, retries and lease limits exist. Integration behavior during provider partial failure and concurrency is unverified. Request correlation and metrics exist. | Verify retry/idempotency in isolation, redact auth/media/provider identifiers, and monitor status without collecting payloads. |
| Medium | SQL substring search and bounded synchronous ranking have no representative load evidence. | Benchmark safe datasets with query plans and concurrency. Add cache/index changes only when measured. |
| Medium | Dev secret/config names and guarded disposable envs are local. Deployed production guardrails, CORS, auth rate behavior and secret rotation are unknown. | Verify in target config through operator-controlled views and secrets manager. Keep local files out of artifacts. |

## 12. Reusable infrastructure

Preserve the source adapter boundaries, run/provenance envelopes, normalization/identity decisions, SQL observation and offer schemas, price history, event idempotency, and resolved media/client models. For inspiration content, the most reusable pieces are source identity, fetch metadata, versioned normalization, rights-aware visual reference and canonical FFO terms, with distinct product vs. reference entities where the evidence model requires it. Reuse deterministic ranking and Complete Looks, owner-scoped User Model and wardrobe reads, existing auth/storage authorization, Flutter Discover screen/card composition, and the guarded database test fixtures. Preserve separate trend provenance classes and negative-control fixtures.

## 13. Missing capabilities

- **NOT_FOUND** in inspected customer paths: live visual-provider ingestion and verified rights ledger, active demand-data provider, scheduled multi-source synchronization/deactivation workflow, unified search across all appearance content, relevance instrumentation on realistic samples, and commission/settlement reporting.
- **PARTIALLY_IMPLEMENTED**: searchable product text and attribute constraints, FFO enrichments, provenance and media infrastructure for visuals, offers/price comparison, and behavioural suggestions. Existing components have incomplete proof of full customer journeys.
- **Inactive or BLOCKED**: configured development PostgreSQL, real R2 access checks, genuine enrolled product/provider flows, populated commerce/trends, and an approved positive browser session. Dormancy is observed only for the inspected local/test environment.

## 14. Maturity assessment

Scores are ordinal checkpoints. 0 means an assessed area has no operational result, 1–3 indicates fixtures, scaffolding or an empty/error smoke, 4–6 indicates substantial contracts or constrained runtime, 7–8 indicates broad verified behavior in scope, and 9–10 requires representative sustained evidence. UNKNOWN indicates evidence below the threshold for an estimate.

| Area | Implementation /10 | Runtime /10 | Basis |
|---|---:|---:|---|
| Infrastructure | 6 | 4 | Configs, app mounts in process, dev listener down |
| Database | 8 | 6 | 38 tables and matching head on disposable, intended target blocked |
| Object storage | 6 | UNKNOWN | Authorizations and processing, no bucket verification |
| Content inventory | 4 | 3 | Seed looks and knowledge, empty catalogue |
| External providers | 5 | UNKNOWN | Adapters, no approved external probe |
| Ingestion | 6 | UNKNOWN | Bounded orchestration and fixture paths, no prior successful run in target |
| Synchronization | 3 | UNKNOWN | Updates and retention primitives, no observed production refresh |
| FFO integration | 7 | 5 | Corpus loads and bridge unit coverage |
| User Model integration | 7 | 3 | Owner path static, guest and auth boundaries exercised |
| Personalization | 6 | 3 | Empty guest behavior, positive rank quality unknown |
| Search | 4 | 3 | SQL and q contract, no populated match |
| Trending | 6 | 2 | Observation workflows, unauthenticated rejection only |
| Commerce | 6 | 2 | Offer schema and miss path |
| Frontend | 7 | UNKNOWN | Extensive Flutter source/widget coverage exists, no real Discovery browser replay here |
| Cross-module integration | 5 | 3 | Shared state and routes, limited probe evidence |
| Security | 6 | 4 | Auth/owner/signing controls and negative smoke, deployed policy absent |
| Testing | 7 | 6 | 122 verified selected passes, 14 guarded skips |
| Operational readiness | 4 | 2 | Health available in process, dashboard/alerts/freshness/deployment unknown |

### Verification executed and coverage

- **VERIFIED_RUNTIME.** Read-only ASGI GET checks returned `/health` 200, `/ready` 200 with DB connected, knowledge looks 200/8, categories 200/5, FFO metadata 200/28 total with 20 on first page, Looks 401, For You guest 200/0 both with and without `q=linen`, Complete Looks with wardrobe disabled 200/0, Discovery Trending 401, Trends Analysis 401, legacy Trending 401, and dummy product offers 404. The probe used `httpx.ASGITransport` without lifespan, verified the existing test guard, and constrained PostgreSQL to read-only. Listeners were checked locally and PostgreSQL relations/counters and index names were queried through the restricted role. No startup, browser, object writes or merchant redirects ran.
- **VERIFIED_RUNTIME.** From `backend/`, using a synthetic intentionally unreachable database connection and clearing the test DSN:

  ```bash
  env -u FANSIVIBE_TEST_DATABASE_URL FANSIVIBE_DISABLE_DOTENV=1 \
    DATABASE_URL='<synthetic-unreachable-DSN>' PYTHONDONTWRITEBYTECODE=1 \
    .venv/bin/python -m pytest -q -p no:cacheprovider \
      --basetemp=/tmp/discovery-audit-tests tests/test_ffo_bridge.py \
      tests/test_discovery_candidates_unit.py tests/test_d9b_search_interest.py \
      tests/test_d9b_media_attention.py tests/test_d6_trend_engine.py
  ```

  **122 passed, 0 failed, 14 skipped** in 1.98 seconds. The skips were test-DB fixture cases deliberately excluded from this read-only run. Existing guarded integration suites cover ingestion, persistence and users, plus media/security tests and scripted live probes. The Flutter `test/discover_*.dart` files cover repository/API models, unified and editorial widget flows, offers, telemetry and established users. They were inspected, and not run for this baseline. Live client probes, any R2 verifier scripts that write, provider tests, and browser flows requiring synthetic account creation were excluded. Existing FRA-02A/B aggregate verification applies to those historic runs and scoped journeys.

### Capacity and cost

No throughput, latency or storage-capacity measurement was performed. Isolated PostgreSQL reported max_connections 100, shared_buffers 128 MiB, work_mem 4 MiB and eight worker processes. Application pool settings are 5 persistent connections plus up to 10 overflow per process and a 30s wait. Instance and proxy worker counts affect the aggregate connection budget.

| Scale | Architecture-based readiness observation |
|---|---|
| 1,000 users | The repo supplies a serviceable pilot shape with managed auth, bounded API requests and owner scope. Concurrent activity, active records and SLO remain unmeasured. |
| 10,000 users | Collect HTTP/pool/ranking metrics and validate multi-instance rate limiting and refresh cadence. Total registered users alone gives no concurrency estimate. |
| 100,000 users | Requires evidenced concurrency, query plans, cache/media hit rates, background capacity and backup recovery objectives before any capacity claim. |
| 10,000 records | Existing category indexes and paging supply a benchmark baseline. Substring searches can scan matching partitions or large subsets. |
| 100,000 records | Evaluate selective filters, representative substring terms, ranking window, and history-table growth with EXPLAIN and staged synthetic data. |
| 1 million records | Current design lacks measured search/ingestion throughput at this size. Dedicated search indexing or partitioning should follow measured need. |

Cost drivers include SQL and history retention, object requests/storage and delivery, provider quota/account costs, worker processing, and AI inference. Exact contract prices and deployment budgets were not reviewed.

## 15. Preserve / Activate / Improve / Build matrix

| Decision | Components |
|---|---|
| PRESERVE | Source contract, provenance/run records, identity and upsert semantics, offer/price history, FFO and typed references, User Model/wardrobe owner gates, typed Flutter clients, SQL migration and isolation guards. |
| ACTIVATE | Verified isolated development baseline for representative reads, sanctioned fixture-backed provider replay, existing offer/trend routes once populated, read-only R2 verification on an explicitly designated bucket. |
| IMPROVE | Freshness/observability, media URL and rights checks, UI source labeling, search relevance and performance evidence, currency availability semantics, cross-tab IDs and safe pagination. |
| BUILD | Rights-cleared visual catalogue intake/publishing where existing media/reference models end, required recurring synchronization/reconciliation, approved demand integration if needed and supported. |
| VERIFY | Primary configured database target, account rights and licence, bucket governance, positive authorization and commerce, operational deployment, browser journeys, workload assumptions, recovery. |

## 16. Dependency and blocker map

1. Confirm the intended runtime and owner of the 5432 database and separately confirm a test sandbox's lifecycle. Compare actual revision, feature tables, counts and backups with this report before planning schema work.
2. Obtain approved representative content and read-only R2 test target access. Record source rights, attribution, domain/URL policy, quota, and provider-specific retention.
3. Establish positive synthetic integration evidence for collection provenance, import idempotency, offer normalization, wardrobe/profile ranking, and Flutter query/detail/empty/error flows. This step needs separate permission for isolated fixture writes.
4. Verify refresh, failure/retry, deactivation and retention with agreed measurement and non-production controls. Then determine if new provider adapters or infrastructure are necessary.

## 17. Development handoff

1. Transfer the repository plus authorized working-tree work through your approved Git workflow. Verify `git status --short` against the handoff. The current branch hash alone omits uncommitted quality-contract code, knowledge work and audit reports. Keep environment files, protected credentials, development dumps and personal media out of the handoff bundle.
2. Match Python 3.12, Flutter 3.35.7/Dart 3.9.2, PostgreSQL 18 for parity with 55432, and supported Docker Compose if using the declared local stack. Reference `backend/README.md`, `backend/.env.example`, `backend/docker-compose.yml`, the Flutter pubspec and existing lockfile. Dependency setup below is for the receiving laptop with installation authorization.
3. Use distinct private app and disposable test credentials provisioned by the environment owner. Set `DATABASE_URL` to the verified runtime target and `FANSIVIBE_TEST_DATABASE_URL` only when running tests with the existing guard. Set `FANSIVIBE_ENV`, auth secret, approved CORS origin, `MEDIA_STORAGE_PROVIDER=fake` for local simulation or the authorized R2 credential bundle and media signing settings. Configure Ollama/vision host and model separately where authorized. Use a secret manager or protected local env file and placeholders in documentation.
4. Before startup or fixtures, confirm the correct DSN and current head. Follow the authorized bootstrap decision for the designated target. Knowledge content and schemas load from versioned files. A local synthetic fashion or fixture source is optional for positive Discovery smoke, and importing it requires authorized disposable writes.

```bash
# In the checkout, after dependency and target approval
cd backend
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
# Load approved private environment outside the checkout.
.venv/bin/python -m alembic heads
.venv/bin/python -m alembic current
# Bootstrap only when the intended target is verified and migration authorized:
# .venv/bin/python -m alembic upgrade head
.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000
```

```bash
# In a second terminal, from the checkout
cd newproject/flutter_application_1
flutter pub get
flutter run -d chrome --dart-define=ASSISTANT_BASE_URL=http://127.0.0.1:8000
```

Use the approved frontend origin when binding a web port. The stock API lifespan can perform recovery, so only start it against an appropriate authorized target. If network access is needed for a physical device, choose the approved bind/address and the corresponding configuration. No cloud PostgreSQL service was verified. **Neon is optional.** Per-laptop isolated PostgreSQL plus Git is sufficient for development with reproduced fixtures. A shared approved development PostgreSQL can serve multi-device continuity when shared state is a requirement. Configured R2 is designed as shared object storage, but its access, policy and portability were not verified here.

## 18. Remaining unknowns

- Intended application database revision, schema, content, role grants and history, because configured 5432 was unavailable. The controller at 55433 was observed only at listener/container level.
- Real bucket identity and policy, count/bytes by category, full non-private object-to-Flutter trace, retention/CDN/egress, and private-owner access rules in deployment.
- Genuine provider record counts, real credentials validity, rate limits, geographic quality, affiliate disclosures, creator rights and merchant agreements. No provider call was made.
- Populated personalized ranking quality, search matching and paging on real-size datasets, offer availability, currency and multi-retailer comparison, saved Discover journey and event-driven adaptation.
- Active scheduler, production worker health, previous ingestion and provider failure history, actual cache/DB capacity, production CI/CD, backups and monitoring.
- Positive full customer journeys, including cross-account media/collection controls and browser rendering with populated imagery and source attribution.

## 19. Final verdict

The core Discovery architecture already exists and is worth reusing. On this laptop, the strongest current evidence is a same-head isolated PostgreSQL schema, an accessible local FFO corpus, selected unit coverage, and real guest, authentication and missing-record API responses. Flutter-to-API contracts exist for Discovery, Complete Looks, offers and interactions. Successful live ingestion, licensed visual delivery, populated commerce and recommendation journeys remain unevidenced in the current runtime.

Before external API integration, establish the intended test/runtime targets, confirm provider and image rights, obtain approved representative fixtures, and prove one positive collection-to-Flutter journey through the existing product, offer, media and ranking contracts. Review that evidence alongside refresh/retention expectations before choosing implementation scope.
