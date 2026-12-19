# Fansivibe Living Discovery · LD0/LD1 activation

12 December 2026 · Controlled synthetic verification of the current working tree

## 1. Executive summary

The existing collector loaded 60 synthetic products into the isolated PostgreSQL database. A second run skipped all 60 inputs without duplicating products, source mappings, raw records or observations. The populated API served a guest feed, fixture images, filtered search, anchored Complete Looks and catalogue activity. It accepted guest and authenticated events. Development PostgreSQL was healthy and already at the current revision. Live R2 and external provider readiness remain open.

## 2. Infrastructure status

| Component | Evidence |
|---|---|
| Development PostgreSQL | Docker showed `fansivibe-postgres18` healthy, started at 17:40 IST, with `backend_postgres18` mounted at `/var/lib/postgresql`. Port 5432 is published on all IPv4 and IPv6 interfaces. A read-only container-local query on `fansivibe` returned `0042`, equal to the single repository head. There are zero pending revisions between those values. The previous audit observed the container stopped. The reason for the previous stop is unknown. |
| Disposable PostgreSQL | `fansivibe-module4-test` publishes 55432 on IPv4 loopback and has a separate Docker-managed volume. Live revision `0042`, 38 tables. The historical 55433 container was excluded. |
| Backup and recovery | The checkout contains `fansivibe_backup.dump`, identified as PostgreSQL custom format. Backup age, scope, schedule, retention and recoverability were unverified. For an approved recovery, inspect the dump TOC with `pg_restore --list`, verify provenance and restore into a separate recovery target before considering promotion. |
| R2 | `backend/app/infrastructure/external/storage.py` implements S3-compatible R2 access, bucket metadata probe and signed GET/PUT operations. Settings require `MEDIA_STORAGE_PROVIDER=r2`, `R2_BUCKET_NAME`, `R2_ACCESS_KEY_ID`, `R2_SECRET_ACCESS_KEY` and `R2_ENDPOINT_URL` or `R2_ACCOUNT_ID`. Region and timeout controls are optional. The current dotenv contains provider, bucket, key ID, secret key and account ID fields. Values were suppressed. The configured principal's scope, intended bucket environment, live bucket connectivity and public access policy require an approved read-only principal and bucket designation. |
| Media | `backend/app/application/media.py` and `api/routers/media.py` implement private media authorization, signed transport and owner checks. The isolated service used the in-memory fake adapter. Discovery fixtures use packaged local static files, with an observed PNG response. Public catalogue storage and private asset delivery need separately verified deployment policies. |
| Backend | Python 3.12.3, cached virtual environment, `pip check` reported no broken requirements. Uvicorn bound to `127.0.0.1:18801` with lifespan off. `/health`, `/ready` and CORS preflight for `http://127.0.0.1:18802` returned 200. PostgreSQL was the live dependency for these flows. The standard development script also checks Ollama and its configured vision model. |
| Flutter | Flutter 3.35.7 and Dart 3.9.2. Cached dependencies supported offline test and web compilation. `lib/core/config/app_config.dart` takes `ASSISTANT_BASE_URL` and defaults to `http://localhost:8000`. The verification build used the isolated URL on port 18801. |

Development startup handoff, for separate owner authorization if the service stops again. Inspect `docker ps -a` and the existing volume, run `docker start fansivibe-postgres18`, then `docker exec fansivibe-postgres18 pg_isready -U fansivibe -d fansivibe`. Load the approved development environment privately and check the live revision against `cd backend && .venv/bin/python -m alembic heads`. Obtain authorization for any migration and confirm a recoverable backup if revisions differ. Check the required Ollama model if AI workflows are in scope, then start the API against the verified target and check health and readiness. `start.sh` bundles container start, Alembic upgrade, Ollama and a Tailscale-bound API. Use the individual steps when only part of that procedure is authorized. Development was inspected without starting or migrating it.

## 3. Environment safety verification

`backend/tests/db_safety.py` validated driver, loopback endpoint, database `fansivibe_test`, restricted login `fansivibe_test_user`, owner `fansivibe_test_admin`, and application engine identity. Read-only preflight confirmed zero other client connections, no role memberships or RLS bypass, and only migration-seeded lookup data. The initial conservative all-empty check halted before writes because of lookup rows. Migrations were traced before permitting those exact counts. Existing fixture tests ran first, and all 38 table counts matched the pre-test baseline afterward.

Dotenv and AI paths were disabled, storage was fake, test credentials were loaded from the protected local source and the browser blocked external requests. Python probes used a loopback-only socket audit hook. No real customer data, object-storage changes, external provider calls or merchant transactions were used. The development query was read-only. Pre-existing Git edits and concurrent additions were preserved.

## 4. Database inventory

| Table group | Before collection | Run 1 | Run 2 |
|---|---:|---:|---:|
| Products | 0 | 60 | 60 |
| Source mappings | 0 | 60 | 60 |
| Raw records | 0 | 60 | 60 |
| Product observations | 0 | 60 | 60 |
| Collection runs | 0 | 1 | 2 |
| Retailers / variants / offers / price history | 0 each | 0 each | 0 each |
| Accounts / sessions / user state / wardrobe / Discovery events | 0 each | 0 each | 0 each |

The eight nonzero reference-table counts were revision 1, colours 17, event types 8, knowledge looks 8, materials 16, run types 4, signal types 6 and wardrobe categories 5. All other tables started empty. The final guarded snapshot showed 4 synthetic accounts, 4 user states, 7 sessions, 1 wardrobe item, 1 learning signal from the wardrobe flow and 3 Discovery events. Catalogue inventories matched run 2. Synthetic runtime data was left in the disposable target for follow-up reproduction. DB-backed pytest fixtures truncate those tables and should be run before reseeding.

## 5. Collection engine results

From `backend/`, with guarded `DATABASE_URL` supplied privately, ran `.venv/bin/python -m app.application.collection --list-sources` and then `.venv/bin/python -m app.application.collection --source fashion_seed --max-records 60` twice.

| Run | Status | Fetched | Inserted | Updated | Skipped | Failed | Verified / possible identity |
|---|---|---:|---:|---:|---:|---:|---:|
| First | completed | 60 | 60 | 0 | 0 | 0 | 0 / 12 |
| Repeat | completed | 60 | 0 | 0 | 60 | 0 | 0 / 0 |

`backend/app/application/collection.py` uses the existing adapter, raw persistence, normalization, validation, identity resolution and SQL repository. Possible identities remained separate. Replays retain existing observations, while each run gets a new run row. The selected tests separately exercised invalid payloads, per-record errors, multi-source identity and commerce fixtures. The only failing assertion required absolute HTTPS image URLs. See §15. The CLI lists Amazon and YouTube adapters alongside local fixtures. Only `fashion_seed` ran.

## 6. FFO integration results

The stored catalogue produced API `ffoConcepts` including `linen` for Pure Linen Unstructured Summer Blazer, `beige`, `british-tailoring`, `cotton` and `linen` for Gurkha Waistband Linen-Cotton Trousers, and `beige`, `linen`, `relaxed-fit` and `tapered` for Handloom Linen Drawstring Trousers. `backend/app/domain/services/ffo_bridge.py` distinguishes exact and equivalent identities from approximate mappings and records confidence, provenance and unmapped values. Existing bridge and knowledge integration tests cover aliases, generic labels, candidate enrichment, unmapped attributes and corpus membership. API explanations exposed score reasons and `synthetic_fixture_catalog` provenance. The response's concept ID list does not expose individual mapping confidence. No FFO files changed.

## 7. Personalization results

Guest top three were the Indigo Duffle, D-Frame Sunglasses and Corduroy Cap at 15 points each. A new account saw the same ordering and scores, even though the API set `isPersonalized=true`. The flag currently follows authentication state. Adding an owned navy cotton top moved Classic Heavyweight Chino Shorts to first at 30 points, with palette and wardrobe balance evidence. Versioned profile updates persisted navy/minimalist/tops and then black/streetwear/bottoms with a ₹4,500 budget. The first update moved the Minimalist Leather Crossbody Pouch to first at 30 points. The second moved the Corduroy Cap to first at 30 points. These top results explicitly cited aesthetic matches. The same run did not isolate colour and category effects from the style change. A persisted accessories exclusion still returned 60 items including accessories. The stored ₹4,500 budget also did not cap this feed: the live app displayed ₹6,899 boots. The explicit request price cap did filter correctly. The explicit request filter and stored style exclusion travel through different paths. See §15. Versionless style-preference writes returned 422 and required the current profile version.

## 8. Search results

`GET /v1/discovery/for-you` returned 60 visible products. `q=linen` returned 4, tops 14, navy 1, price at most ₹2,000 returned 14, Jaipur Indigo returned 3, and linen plus tops plus ₹4,000 returned 1. Page two returned its own slice and navigation metadata. Unmatched text and `include_synthetic=false` each returned zero. `page=0` returned 422. Existing SQL tests covered case, whitespace, wildcard escaping, filtering before pagination and authentication. This is structured keyword search with exact field filters. Semantic relevance and synonyms as search expansion were outside this phase.

## 9. Complete Looks results

The live guest request returned a compatible synthetic outfit at ₹9,695 uncapped. Casual with a ₹6,000 ceiling returned ₹5,196. A ₹0 guest cap returned no combinations. The product anchor returned a synthetic look at ₹12,895. A synthetic owned navy top anchor returned one look with one owned item and ₹4,197 purchase subtotal under ₹5,000. The same wardrobe anchor returned 401 for a guest.

`backend/app/domain/services/outfit_compatibility.py` gates capped combinations on known comparable prices and currency. `purchase_subtotal` returns null for unknowable catalogue totals and zero for owned-only combinations. Existing QC03 API tests passed for INR, null currency, USD, zero and strict cap handling. They also verify an uncapped comparable USD subtotal and suppression of an unknown subtotal. Existing Complete Looks tests covered privacy, missing slots, incomplete combinations, compatibility and reasons. The prior currency concern did not reproduce in these scoped contracts.

## 10. Commerce results

The populated fixture product's offers endpoint returned 200 with `isSyntheticFixture=true` and zero offers. A missing product returned 404. The selected fixtures separately verified retailer and variant creation, multi-retailer price isolation, observed price and currency handling, offer refresh and history, active versus inactive offers and domain checks. Redirect responses were inspected without following destinations. The existing endpoint records offer-click attribution and guards the merchant domain. A populated genuine marketplace, approved affiliate configuration, operational freshness targets and transaction execution remain unverified. See `backend/app/api/routers/discovery.py` and `tests/test_product_offers_api.py`.

## 11. Events and learning results

The live API accepted one guest impression and one authenticated product save with 202. Each re-send acknowledged the same event as a replay with zero new admissions. An unsupported surface returned 422. Existing event tests cover conflicts, identity ownership, validation, clicks, save and unsave. The live top three stayed identical after the save. The event handler persists and acknowledges telemetry. The ranking path shown here uses verified profile and wardrobe evidence. Existing evaluation modules accept Discovery events, but this run established no mounted feedback-to-rank update. A Flutter product-save tap also returned 202 from the event API and added one row. The Saved looks table stayed empty. Durable product saves and their hydration were unverified.

## 12. Trending results

Guest Trending returned 401. Authenticated Trending returned two catalogue-activity buckets when limited to two, 60 observations, one source, and explicit fixture evidence. An older window returned 200 with zero observations and zero items. The response reported `insufficient_evidence` and `directDemandAvailable=false`. Existing trend tests cover time windows, confidence as a data-quality heuristic, provenance and auth boundaries. Synthetic observations describe catalogue activity only.

## 13. Flutter verification

The existing web application compiled using the isolated endpoint. The fixture PNG served over that same backend. Flutter's 139 Discovery tests exercised API models, widgets, editorial surfaces, offers, telemetry, loading and fallbacks using controlled test doubles. The browser used the packaged guest entry and blocked external requests. Home → Discover navigation and the Discover → For You tab were observed. The guest For You tab displayed calibration content without a For You API request. The guest API feed is populated independently of that UI gate. See [guest Discover](assets/ld0-ld1/guest-discover.png) and [guest For You calibration](assets/ld0-ld1/guest-for-you.png). Screens shown by the app may combine packaged editorial content with catalogue data. The Home example was an editorial asset. An established synthetic account signed in through Flutter. Browser traffic confirmed 200 responses for For You, Complete Looks, Trending and multiple fixture PNGs. The For You accessibility tree exposed the Corduroy Cap hero, a populated product grid, a Load more control and synthetic Complete Looks. Retail purchase was disabled for fixtures. Load more requested page 2, Jackets & Coats requested `categories=outerwear`, and the search field sent `q=linen`. All returned 200. Three linen fixture titles appeared in the rendered accessibility tree. See [authenticated catalogue card](assets/ld0-ld1/authenticated-catalogue.png) and [authenticated keyword search](assets/ld0-ld1/authenticated-search.png). The accompanying 84% affinity card was derived from a clamped client score, and the wardrobe foundation fallback, collection cards and accessories included static content. The Saved API returned 200 during bootstrap. Full Saved hydration, native rendering and genuine commerce remain unverified.

## 14. Test results

| Final suite | Passed | Failed | Skipped | Deselected |
|---|---:|---:|---:|---:|
| Backend, 19 selected files | 337 | 1 | 0 | 2 |
| Flutter, `test/discover*_test.dart` | 139 | 0 | 0 | 0 |
| Flutter live client smoke | 1 | 0 | 0 | 0 |
| Total test outcomes | 477 | 1 | 0 | 2 |

Backend selection from `backend/` used `.venv/bin/python -m pytest -q -ra -p no:cacheprovider -k 'not downgrade'` on `test_{db_safety,d3_collection,d10_persistence_and_integration,d11_knowledge_integration,ffo_bridge,discovery_candidates_unit,discovery_candidate_retrieval_db,for_you_personalization,discovery_api,discovery_search,complete_looks,product_offers_api,multi_retailer_offers,discovery_events,adaptive_personalization,d6_trend_engine,d7_trend_api,d9b_search_interest,d9b_media_attention}.py`. Two cases were deselected because they perform schema downgrades. An initial broad run was interrupted before the downgrade cases, with 133 passes and the same image-path failure. It is excluded from the final totals to avoid counting reruns twice. Flutter used `flutter test --no-pub --reporter expanded test/discover*_test.dart`. Live browser and HTTP probes are tracked separately from test totals.

The existing live Discovery client smoke passed against a separately guarded loopback API on port 8000. It exercised guest For You, Complete Looks, guest Trending denial, synthetic registration and authenticated catalogue activity. The command was `flutter test --no-pub --reporter expanded --dart-define=ASSISTANT_BASE_URL=http://127.0.0.1:8000 test/smoke_live_discover_client.dart`. The general Flutter-to-FastAPI model/analysis journey, full suites and live R2 were outside this activation.

## 15. Defect register

| Severity | Component | Evidence and root cause | Customer impact | Recommended correction | Blocks external integration? |
|---|---|---|---|---|---|
| Medium | Collection image contract | `test_d3_collection.py:345` required every fixture image string to begin with HTTPS. The fixture pipeline stores packaged relative paths. A resolved fixture PNG returned 200. | The mismatch breaks CI and obscures provider URL expectations. | Define separate packaged fixture and provider URL expectations. Assert the fixture resolves and provider URLs follow the approved policy. | Yes for release gating. |
| Medium | For You personalization flag | New user and guest had equal ranks and reasons, but `discovery.py:315` sets the flag from guest status. | An authenticated feed can appear tailored before any evidence applies. | Set the flag from applied ranking evidence and test an empty-profile account. | No for adapter development. |
| High | Stored hard category exclusion and budget | A versioned profile PATCH accepted `excludedGarmentCategories=[accessories]`; For You still returned accessories. `for_you.py` builds hard criteria from `excluded_categories`; the mounted style-preference exclusion was not applied on this path. A ₹4,500 stored budget allowed a ₹6,899 product into the live grid. | Users may see explicitly excluded categories or over-budget products. | Establish which profile constraints bind this feed, wire the intended constraints into candidate filtering and verify the resulting rows end to end. | Yes before exposing hard exclusions in a provider-backed feed. |
| Medium | Trending explanatory copy | Fixture-derived buckets were present while the limitation says fixture-derived observations are never published as trends. Payload correctly labelled catalogue activity and fixture evidence. | Readers can confuse what the result excludes versus what it includes. | Make the limitation distinguish synthetic catalogue activity from published demand trends. | Yes for publication claims. |
| Medium | Development network exposure | Docker publishes PostgreSQL on all IPv4 and IPv6 interfaces. Effective firewall rules were outside this check. | The database can be reachable wherever network policy permits. | Confirm intended consumers and scope the bind or firewall accordingly. | Deployment review required. |
| Medium | Flutter affinity display | The fixture hero showed a 30-point ranking as a percentage and the adjacent local summary displayed 84% affinity. `existing_user_for_you_widgets.dart` adds 12 to a local style score and clamps the result to 84–96. | The screen can imply calibrated fit or personalization confidence without evidence. | Use evidence-backed labels and remove or substantiate the local percentage. | Yes for customer-facing personalization claims. |
| Open gap | Feedback and ranking | Live save persisted and replayed; tested top three remained unchanged. | Recorded engagement has no demonstrated live ranking benefit. | Define and verify an approved learning path before claiming adaptation. | No for ingestion. |

The current scoped currency tests passed. Those older concerns are tracked as regression risks rather than confirmed defects in this checkout.

## 16. Preserve / Activate / Improve / Build matrix

| Preserve | Activate | Improve | Build when authorized |
|---|---|---|---|
| SourceAdapter, CollectSource, SQL catalogue, FFO bridge, ranking, Complete Looks, offers, telemetry and Flutter screens | Repeatable guarded fixture collection, loopback API and Flutter build | Image contract, personalization disclosure, trend wording, network policy, operational and recovery evidence | Approved provider adapters or configuration, rights and provenance gates, public catalogue delivery and scheduled synchronization operations |

## 17. External provider integration readiness

| Next integration | Readiness |
|---|---|
| Visual inspiration | Existing catalogue metadata and Flutter rendering provide a base. Scope content rights, provenance, CDN and publication policy. Live R2 permission and delivery evidence are open. |
| Fashion products | Bounded fixture ingestion, normalized records, stable identity and search are ready for an approved provider design. Establish the provider's currency, stock, variants, identifier quality, URL policy, rate limits and error contracts. |
| Affiliate commerce | Synthetic offer, redirect and attribution contracts provide a foundation. Approved affiliate account, allowed domains, disclosures, fresh offers and real redirect monitoring remain prerequisites. |
| Scheduled synchronization | CLI bounds, run counters and replay behavior are verified. Scheduling privileges, overlap protection, retries, retention, monitoring and freshness ownership require operational verification before enabling a periodic job. |

## 18. Remaining blockers

Approved read-only R2 scope and public delivery policy. Development network and backup recovery confirmation. Image-contract CI failure. Mounted browser verification of product-detail and offer sheets, durable saves, error recovery and affiliate attribution. Provider rights, production policy, scheduling safeguards and actual demand data. Real provider traffic and provider writes await separate authorization.

## 19. Final verdict

| Question | Status | Evidence |
|---|---|---|
| Does collection work? | VERIFIED_POSITIVE | Completed bounded runs, 60 inserted and 60 skipped on repeat. |
| Can it populate PostgreSQL? | VERIFIED_POSITIVE | 60 products with corresponding raw records, observations and mappings at 0042. |
| Does FFO enrichment work? | VERIFIED_POSITIVE | Exact fixture concept IDs reached populated For You results. |
| Does personalization work with populated content? | VERIFIED_POSITIVE | Live aesthetics and wardrobe context changed ordering with matching reasons. The new-user flag and saved category exclusion require correction. |
| Does search return relevant records? | VERIFIED_POSITIVE | Live linen, combined filters and pagination returned the expected fixture slices. |
| Does Complete Looks work? | VERIFIED_POSITIVE | Live anchored, capped and uncapped outcomes, supported by currency and privacy tests. |
| Does commerce work? | VERIFIED_POSITIVE for synthetic contracts | Empty fixture offers, missing-product response and dedicated retailer and redirect tests. Genuine affiliate execution is NOT_TESTED. |
| Can Flutter show populated Discovery? | VERIFIED_POSITIVE for authenticated Web | Real API-fed synthetic products, fixture images and Complete Looks rendered. Guest For You showed calibration. |
| What requires fixes? | FAILED for image assertion | See §15 for the regression, disclosure and infrastructure gaps. |
| Are we ready for the next stage? | BLOCKED for external activation | The isolated baseline supports planning and approved adapter design. Deployment and provider acceptance evidence are still open. |

Skill used · `audit-verify-explain-grade-5`. Scripts and raw logs stayed in temporary storage. The report and four screenshot assets are the repository evidence.

Evidence references include the [baseline audit](FANSIVIBE_DISCOVERY_COMPLETE_SYSTEM_BASELINE_AUDIT.md), [prior guarded PostgreSQL verification](FRA-02A_POSTGRESQL_VERIFICATION.md), [test guard](../../backend/tests/db_safety.py), [collection entry point](../../backend/app/application/collection.py), [Discovery router](../../backend/app/api/routers/discovery.py), [Flutter client](../../newproject/flutter_application_1/lib/features/discover/data/discover_client.dart) and [development startup script](../../start.sh).
