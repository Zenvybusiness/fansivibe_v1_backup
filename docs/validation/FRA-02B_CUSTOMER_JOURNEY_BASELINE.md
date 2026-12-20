# FRA-02B · Existing customer journey baseline

11 December 2026 · HEAD `ddb3f50` plus the existing working tree

## Executive summary

The mounted FastAPI and PostgreSQL journey succeeded from account creation and confirmed preference through owned wardrobe, outfit generation, alternatives, slot swap, save, and retrieval after a new login. The supported `preferredOccasions` field changed scores and ordering for some alternatives. The four-piece winner retained its score and membership across the three preference states within each run. This establishes a comparison baseline for the existing recommendation implementation.

One explanation gap is measurable. Generate returned “Matched for Travel across 4 categories” for the winning outfit while Compose reported zero occasion points for that same membership. Compose also describes the result as curated for Travel. These strings reflect request context and are insufficient evidence that the occasion scoring rule matched. Compose also emitted “occasion alignment (500%)” for an alternative with five raw occasion points. The raw breakdown and normalized total are the comparison fields. The calculation text has a percentage formatting defect.

## Architecture and contract matrix

`Flutter route → feature screen/state → typed client/repository → mounted FastAPI router → application use case → SQL repository / existing category, color, material, fit and compatibility rules → response DTO → recommendation snapshot / saved look`.

The customer routes below do not invoke Module 4's `build_shared_decision_session`. Activation of K8–K14 and new knowledge admission were outside this verification. Flutter paths below are relative to [lib](../../newproject/flutter_application_1/lib), backend paths to [backend/app](../../backend/app). HTTP paths are relative to `/v1`.

| Stage and status | Flutter action and contract | Backend, data and failure behavior |
| --- | --- | --- |
| Authentication and Profile edit · **Runtime verified** at API/DB | Auth screens and `auth_client.dart` use register/login and bearer sessions. `profile/presentation/preferences_screen.dart` and `profile/data/user_profile_client.dart` read/patch `/users/me`. `ProfileView` includes preference JSON, appearance, version and memory summary. | `auth.py` and `users.py` router → `GetProfile` / `UpdatePreferences` → owner `users`, `user_sessions`, `user_state`. Sparse patch and explicit null clear are supported. Unset preferences can be omitted from `preferences`; `memorySummary.preferredOccasions` can provide an empty list. |
| Wardrobe add/list/detail · **Runtime verified** at API/DB | Add Wardrobe Item and Wardrobe screens → `wardrobe_client.dart`, `wardrobe_api_models.dart`; POST item name, category, color and optional material/fit/media; GET list envelope or item. | `routers/wardrobe.py` → Wardrobe application services and `WardrobeItemRepositorySQL`; accepts seeded canonical vocabulary. Owner writes/readback verified. Invalid UUID 422, unknown/foreign item 404. No photo upload was needed. |
| Generate · **Runtime verified** at API/DB | Outfit Builder selections become `OutfitGenerateRequest` with occasion, mood, fit, palette and optional seed or advisory UUIDs. `outfit_client.dart` decodes `OutfitRecommendation`, with an optional response snapshot. | POST `/outfits/generate` → `GenerateOutfit` / `_derive_outfit`, owner wardrobe and profile reads, deterministic scorer, no save. 204 with `X-Outfit-Empty-Reason` for insufficient inventory; missing fields 422. |
| Compose · **Runtime verified** at API/DB | `outfit_generation_screen.dart::_fetchOutfits` calls Compose first and sends typed selections, optional query, preferences and weather. `OutfitCompositionResponse` returns candidate snapshots and optional score breakdown. | POST `/outfits/compose` → `ComposeOutfits`, owner facts plus temporary request, canonical shared scoring, candidate diversity and optional AI text. This run used deterministic text. 204 yields an explicit empty state. Typed Flutter failures are shown; the single-generate fallback is only reachable after the prior result branches, including test doubles. |
| Candidate retrieval · **Runtime verified** at API/DB | Recommendation slot picker → `OutfitClient.getCandidates`; slot, occupied UUIDs and limit → `OutfitCandidateItem[]`. | POST `/outfits/candidates` → `GetOutfitCandidates`, owner/category filter and exclusion of occupied items. No preference score or profile input. No external media calls for fixtures without images. |
| Slot swap · **Runtime verified** at API/DB | `outfit_slot_swap_sheet.dart` → `OutfitSlotSwapRequest/Response`; replacement, current UUIDs and optional pins. | POST `/outfits/swap-slot` → `SwapOutfitSlot`; validates slot, ownership, duplicates and pins, then recomputes compatibility using owner profile and legacy rules. Foreign replacement 404, malformed UUID 422. No write. |
| Recommendation presentation · **Partially verified** | `outfit_recommendation_screen.dart` renders typed recommendation, reason strings, alternative snapshots and swap result. It carries returned IDs forward to save. | Real response fields were compared to Dart DTOs and relevant Dart tests passed. End-to-end browser rendering is reported separately. |
| Save · **Runtime verified** at API/DB | Recommendation Save → `OutfitClient.saveOutfit`; POST `/outfits/saved` with title, `sourceContext=outfit`, snapshot, and `Idempotency-Key`. `SavedOutfit` stores ID and snapshot. | `SaveOutfit` validates UUID ownership before delegating to the shared saved-look service. Persists a saved snapshot and supporting activity/learning data. Missing key 422 and foreign snapshot 404. Catalog adapter is injected into save; the snapshot's actual selected items came from owner wardrobe. |
| Profile Saved Looks and fresh login · **Runtime verified** at API/DB | `saved_looks_screen.dart`, detail UI and `saved_looks_client.dart` use list/detail DTOs from GET `/looks/saved` and `/looks/saved/{id}`; delete uses the same owner-bound resource. | `routers/looks.py` / `SavedLookRepositorySQL` load the owner snapshot and hydrate current wardrobe references. Reopened payload was equal after fresh login. Foreign read/delete 404. |
| Shared Module 4 decision session · **Disconnected** from this journey | No customer call from the demonstrated screen chain. | Internal Module 4 code was not called by these routes. |

[Mounted outfit router](../../backend/app/api/routers/outfits.py) · [Outfit use cases](../../backend/app/application/outfits.py) · [Scoring rules](../../backend/app/domain/services/analysis_rules.py) · [Dart outfit contract](../../newproject/flutter_application_1/lib/features/outfit_builder/data/outfit_models.dart) · [Saved Looks client](../../newproject/flutter_application_1/lib/features/profile/data/saved_looks_client.dart)

## Reproducible synthetic scenario

The [verification test](../../backend/tests/test_fra02b_customer_journey.py) registers two synthetic accounts and assigns stable aliases to server-generated item UUIDs. It uses the mounted app with real authentication, repositories and PostgreSQL. The first synthetic customer owns the six garments below. The second owns a white cotton top for foreign-ID probes. All item creation is manual through the existing wardrobe API. There are no image assets, wear logs or rating feedback before the comparison.

| Alias | Item | API category / color / material |
| --- | --- | --- |
| T1 | Navy cotton shirt | tops / navy / cotton |
| T2 | White cotton shirt | tops / white / cotton |
| B1 | Black cotton trousers | bottoms / black / cotton |
| B2 | Beige cotton trousers | bottoms / beige / cotton |
| O1 | Charcoal wool jacket | outerwear / charcoal / wool |
| F1 | Black shoes | footwear / black / omitted |

The initial explicit owner preference was `preferredOccasions: ["office"]`, then `["date"]`, then an explicit null clear. The unrelated stored `maxBudget: 140` was held constant and verified after the fresh login. No request budget was supplied because the generation and composition schemas provide no temporary budget field. Request context stayed `travel`, `minimal`, `regular`, `neutral`. These API inputs are structurally valid. The current manual Builder cards offer different fit and palette options, so the API sample is not a literal transcription of the browser clicks. The request did not rewrite the owner preference. Requests omitted the seed so the top-ranked result was used. Ties sort by count and then canonical UUID order. Repeat runs can therefore choose different equally scored aliases when PostgreSQL allocates fresh UUIDs. Compare score groups and category membership across recreated runs. Within one run the UUIDs and wardrobe remain fixed.

Sanitized examples, with UUIDs represented by aliases:

```json
{"preferredOccasions":["office"],"maxBudget":140}
{"occasion":"travel","mood":"minimal","fit":"regular","colorPalette":"neutral"}
{"slot":"tops","currentGarmentIds":["<top>","<bottom>","O1","F1"],"limit":20}
{"title":"<returned title>","sourceContext":"outfit","snapshot":{"components":[{"id":"<swapped top>"},{"id":"<bottom>"},{"id":"O1"},{"id":"F1"}]}}
```

The actual save sends the **complete** returned outfit snapshot. The abbreviated example shows its canonical references only. The expected outcome was at least one eligible alternative top, successful owner-only replacement and a durable save visible to a newly authenticated session.

## Preference, rules, ranking and explanation

Representative guarded run in one fixed wardrobe:

| Phase | Generate winner / score | Compose alternatives | Best three-piece with footwear | Best top + bottom |
| --- | --- | ---: | --- | --- |
| Confirmed office | T1 + B2 + O1 + F1 / 0.43 | 10 returned, 4 tied leaders at 0.43 | 0.41, 5 occasion points, first at rank 5 | 0.39, 5 points |
| Confirmed date | T1 + B2 + O1 + F1 / 0.43 | 10 returned, same 4 tied leaders | 0.36, 0 points, first at rank 9 | 0.39, 5 points, first at rank 5 |
| Explicit clear | T1 + B2 + O1 + F1 / 0.43 | 10 returned, same 4 tied leaders | 0.36, 0 points, first at rank 5 | 0.34, 0 points |

The change altered ordering and score among alternatives without turning the preference into a hard filter. Some lower candidates fell outside the returned ten. No owned item was removed from the wardrobe or categorically excluded by the changed preference. Occupied IDs and foreign IDs are separate candidate eligibility boundaries. The alternate top was T2 in the representative run. Swapping T1 for T2 preserved the remaining three UUIDs and yielded a 0.43 recommendation.

**Module 2.** `_preferred_occasions` reads owner JSONB; Generate, Compose and Swap combine the temporary requested occasion and the persisted list before calling the scorer. PostgreSQL confirmed the clear, new login did not restore it, and unrelated preferences and style profile were preserved. The representative profile versions were 1, 2 and 3. Learning controls and feedback/wear repositories are other code-level inputs. The controlled comparison kept behavioral data absent. Persisted budget was a control field, with no budget effect in this route contract. Candidate lookup consumes wardrobe and slot, independent of the profile preference.

**Module 3 and current knowledge authority.** Vocabulary validation uses database seeds. Current compatibility logic uses in-process category→occasion mappings and coverage, color, material, season, formality, palette and fit terms, plus bounded preference/favorite and behavioral terms where supported. The occasion rule adds five points only when one occasion is common to all selected categories. Office suits tops/bottoms/footwear under these mappings, date suits tops/bottoms, and Travel alone earns zero for both. The four-piece winner combines footwear and outerwear and earns zero occasion points in all phases. No request-scoped FFO retrieval, claim provenance or approved K8–K14 evaluator is shown in this route chain. Some static color conventions reflect prior FFO vocabulary work. This does not establish live FFO claim influence. Compose's optional LLM prose was disabled for repeatability. Its deterministic output remains genuine application behavior.

**Module 4.** Shared session, governed evidence tree and cross-domain explanation attribution are absent from this mounted customer flow. The existing implementation normalizes a compatibility score and ranks score descending, then more selected items, then lexically by UUID. The top Compose breakdown reported `occasionMatch=0.0`, `paletteMatch=0.0`, `fitMatch=0.0` and `totalScore=0.43`. The response emitted “Curated for Travel settings” and “Palette 'neutral' not confirmed across 4 items.” The legacy reason string “Picked for a Travel occasion” likewise does not identify the persisted preference or the score contribution. Grounded explanation parity is a separate FRA-03 comparison dimension. Composition returned ten rows at the requested cap, which is not a count of all latent combinations.

## Runtime and negative cases

| Boundary | Observed result |
| --- | --- |
| Register and authenticate two owners | 201 and 200. Owner Profile initially had no explicit occasion. Stored values reappeared after a separate successful login. |
| Wardrobe inventory | Six owner additions returned 201, 200 list returned exactly their server IDs. A second owner had one separate item. |
| Generate/Compose/Candidates/Swap | 200 for full wardrobe. Candidates omitted the occupied top and returned only the owner alternative. Swap returned the previous and replacement UUIDs plus unchanged other components. |
| Save and new session retrieval | 201 via outfit save. Saved-list and detail 200. New authenticating client retrieved identical detail, with four hydrated IDs matching snapshot. SQL read joined the saved owner to all selected garment owners and reloaded the cleared preference and unchanged budget. |
| Unavailable inventory and malformed inputs | Empty wardrobe and tops-only responses returned empty 204 with `empty_wardrobe` and `missing_required_category`. Missing Generate inputs and malformed item or swap IDs returned 422. Well-formed unknown item ID returned 404. |
| Owner isolation and advisory UUIDs | Foreign wardrobe read and foreign swap 404. Foreign saved-look detail/delete and save from foreign components 404. Advisory `preferredItemIds` with foreign/unknown UUIDs returned the same outfit as the post-save control; they did not select a foreign garment. |
| Guest and failure side effects | Unauthenticated Generate, Compose, Wardrobe and Saved Looks returned 401, with neither owner session attached. Missing save key 422. After negative cases, PostgreSQL still contained exactly one saved look and seven garments across both accounts. Scoped user-state, feedback and learning table counts matched their pre-negative-case values. Guest advice routes that work without owner data were outside this owner-only journey. |

Representative in-process HTTP timings, including local PostgreSQL and captured with `perf_counter`: Generate 9.0/24.3/20.4 ms, Compose 13.8/22.4/18.0 ms for office/date/clear. Swap 20.9 ms, save 28.9 ms, initial saved detail 7.6 ms and fresh-session detail 6.4 ms. These are single-run samples, without product latency targets or browser rendering time.

## Commands and verification levels

The guard was run before and after each write-enabled group. It verified the authenticated restricted TCP role and SQLAlchemy engine against the recorded [FRA-02A environment](FRA-02A_POSTGRESQL_VERIFICATION.md). Reconfirmed repository and installed head `0042`. The test fixture called the normal guarded Alembic upgrade at the existing head and provided pre/post truncation. No migration definition was changed.

From `backend/`, with shell tracing disabled and the local FRA-02A runner secret available:

```bash
umask 077
set +x
unset DATABASE_URL
export FANSIVIBE_TEST_DATABASE_URL="$(cat "$HOME/.local/state/fansivibe/fra02a-test-url")"
export FANSIVIBE_DISABLE_DOTENV=1 FANSIVIBE_DISABLE_LLM=1 FANSIVIBE_ATTRIBUTE_HISTORY_ENABLED=false
export FANSIVIBE_DISABLE_REASONING=true FANSIVIBE_DISABLE_VISION=true PYTHONDONTWRITEBYTECODE=1
.venv/bin/python -m alembic heads
.venv/bin/python -m pytest -q -s --tb=short -ra -p no:cacheprovider \
  --basetemp=/tmp/fra02b-api \
  tests/test_fra02b_customer_journey.py tests/test_m13_outfits_api.py \
  tests/test_m11_p3_wardrobe_to_outfit.py tests/test_p1_1_outfit_swap.py \
  tests/test_outfit_generation_e2e.py tests/test_saved_looks.py \
  tests/test_saved_looks_delete_api.py
```

The temporary `/tmp/fra02a-verify-tcp.py prepare` and `post` helper wrapped the commands using `PYTHONPATH=. .venv/bin/python`. It calls the unchanged `tests.db_safety.verify_isolated_test_target` with `DATABASE_URL` bound to the test URL and counts all public tables through a read-only transaction. For subsequent reruns the same helper behavior can be reconstructed by setting `DATABASE_URL` from the protected test variable inside a short-lived preflight process and invoking the guard before using the fixture. The special browser pytest runs appended `tests/_fra02b_browser_probe.py` to the command, or ran that file alone. It launches loopback Uvicorn and a local asset server inside the same guarded fixture. Its browser child never received the database secret.

From `newproject/flutter_application_1/` under Bash:

```bash
DART_SUPPRESS_ANALYTICS=true FLUTTER_SUPPRESS_ANALYTICS=true CI=true \
  flutter --suppress-analytics test --no-pub --reporter expanded \
  test/{style_preferences_screen,preferences_sync,preferences_settings_persistence,user_profile_repository,wardrobe_screen,wardrobe_client,wardrobe_auth_isolation,outfit_builder_api,outfit_builder_screens,outfit_recommendation_reasons,outfit_slot_swap,saved_looks,saved_look_hydration,auth_api,auth_pipeline,web_auth_persistence,auth_identity_consistency}_test.dart

CI=true FLUTTER_SUPPRESS_ANALYTICS=true DART_SUPPRESS_ANALYTICS=true \
  flutter --suppress-analytics build web --no-pub --no-web-resources-cdn \
  --dart-define=ASSISTANT_BASE_URL=http://127.0.0.1:18262 --output=/tmp/fra02b-web
```

The focused Flutter client and widget run finished with **258 passed, 0 failed, 0 skipped** across 17 files. It exercised preference editing/sync, profile persistence parsing, Wardrobe, Builder, recommendation reasons, swap, saved look hydration, sign-in and session restoration. Those tests include HTTP doubles. The Flutter Web build succeeded from the current sources without fetching dependencies.

The final combined run passed **96 journey/regression tests plus one temporary browser probe**, with zero test failures or skips. The 96 include one new mounted journey and 95 existing outfit/swap/saved-look regressions. The first run's one journey harness error assumed that an empty preference is always present in the profile JSON. The harness was corrected to recognize the existing omission contract. Existing tests and application behavior were untouched. Earlier browser probe errors came from an incorrect Brave executable path and teardown of its temporary profile, after one browser run had already observed a real login. The final combined count does not turn a partial browser interaction into browser journey success.

### Browser-to-backend evidence · partially verified

Headless Brave loaded the current Flutter Web build on `127.0.0.1:18263`, with FastAPI on `127.0.0.1:18262`. The probe seeded the synthetic account and six garments through actual mounted APIs before browser sign-in. CDP observed browser `POST /auth/login` 200 and `GET /users/me`, `GET /wardrobe/items`, and `GET /looks/saved` 200, including the explicit Saved Looks page read. The browser reached `#/stylist/build-outfit`. Automated card selection and the free-text alternative did not produce a browser `POST /outfits/compose`. No browser recommendation render, outfit save, preference write, wardrobe add, or new-session re-open of a saved outfit was confirmed. The blocker was completing the Builder interaction in this headless Flutter semantics harness. Backend Composer availability was independently verified. No claim of a product UI failure follows from the automation result.

The final standalone browser probe exited with **1 passed, 0 failed, 0 skipped** as a bounded smoke harness. It used synthetic credentials for browser sign-in and the default development in-memory storage adapter, with the fixture omitting media references. The browser's data work remained within the disposable database and fixture cleanup. Browser probe files were temporary and are not shipped with the regression.

## Cleanup and readiness

After the final API suite and again after the last browser probe, the live guard and application engine verification passed, the schema stayed at `0042` with 38 public tables, and the row-count difference across those tables was empty. The 12 scoped application tables, including Users, User Sessions, User State, Wardrobe Items and Saved Looks, returned to zero. No other clients were observed during final checks. No manual database cleanup, credential changes, unrelated database writes, application code changes, or test changes outside the new verification test were made.

**FRA-02C** has a reproducible API and database journey plus targeted Flutter regression evidence. A complete browser journey remains open if required by FRA-02C's scope. **FRA-03** can reuse the alias-based wardrobe, preference states, scoring observations and saved-item integrity assertions as an existing-engine comparison baseline. Compare tied membership by score group or preserve the exact UUIDs within the comparison run. Track reason/provenance separately from score. The tests do not cover real image media, model-generated prose, provider behavior or a browser-driven save. Neither next phase was started.

Repository files changed are this report, [CURRENT_STATE.md](../../CURRENT_STATE.md), and the [isolated mounted-route verification test](../../backend/tests/test_fra02b_customer_journey.py). The temporary browser harness and isolated web build were made for verification only. Skill used was `audit-verify-explain-grade-5`.
