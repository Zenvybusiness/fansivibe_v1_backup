# FRA-02C.6 — Consolidated Product Quality and Functional Verification

12 December 2026 · Working tree on `main` at `ddb3f50`

## 1. Executive summary

The four quality corrections coexist in the guarded API replay and the original focused Flutter cases. The original Flutter-to-FastAPI live integration now completes on the approved disposable PostgreSQL target. Broad verification still found stale Flutter expectations, backend test-fixture failures and a broader backend run that did not finish. Browser coverage is separately reported below. This verification made no production code change and did not start FRA-03 or Module 5.

## 2. Policy, implementation and verification matrix

| Policy | Contract and implementation | Persistence | Verification and limit |
|---|---|---|---|
| QC-01 · DEC-044 | `application/outfits.py`, `api/routers/outfits.py` and Outfit Builder render grounded `occasionExplanation`. Requested Travel stays separate from actual Office preference contribution. Zero positive evidence does not become a match claim. | Versioned evidence follows the saved snapshot as historical display data. Legacy free text stays non-authoritative. | Mounted Generate, Compose and Swap plus a fresh session verified evidence. Flutter explanation and Saved Looks coverage passed in scoped cases. One wider injected K13 widget assertion still expects legacy occasion prose to act as request context. |
| QC-02 · DEC-045 | Builder APIs carry versioned `scoreSemantics`, and Flutter shows compatibility out of 100 and signed factor points. Unknown legacy scale can remain omitted. | Versioned scores survive save and reopen. Client snapshots do not feed ranking. | Mounted raw 43, normalized 0.43 and Swap agreement. Flutter score and result coverage passed. Score groups match the recorded prior run. |
| QC-03 · DEC-046 | Discovery DTOs preserve source amount/code. Owned slots have no acquisition amount or code, and incomplete comparable acquisition totals are withheld. Individual INR cap and outfit-subtotal cap stay distinct. | Normalization and SQL offers retain complete observed price/currency pairs. Existing historical records are unchanged. | Original Flutter assertions passed. Mounted regression verified zero vs null and eligible/unknown/mixed purchase cases, including boundary filters. A wider test expects a bare amount where the approved copy now says “currency unknown.” |
| QC-04 · DEC-047 | Facial interpreter and quality handoff separate default roll diagnostics, opt-in geometry limits, per-attribute availability and manual alternatives. Hairstyle and grooming display explicit limitations. | Existing confirmation, clear, history and merge authority retained. Guest analyses remain ephemeral. | Original 45° expectation is superseded, and new default/opt-in cases passed. Mounted guest upload used model doubles and real synthetic image validation. Prior live synthetic MediaPipe evidence remains separate from photographic accuracy. |

## 3. Original FRA-01 failures

- **Discovery currency API and widget assertions.** Corrected and verified. Both `discover_unified_api_test.dart` and `discover_unified_widgets_test.dart` passed in the full non-live Flutter group. Wider occasion-guidance suite failures below are separate assertions.
- **45° face roll.** Superseded by DEC-047 and verified in the guarded combined regression. Default geometry remains eligible for the synthetic ±45° cases while the symmetry proxy abstains. Opt-in cases retain the specified limit.
- **Flutter live integration.** Corrected at the environment layer for this verification. The original live file used the guarded protected DSN for port 55432 instead of falling back to port 5432. All three tests passed, including browser-independent Dart client registration, wardrobe creation, mock job 202, status and image reads, delete, account erase and revoked-token rejection. The ordinary development fallback was not changed.
- **Broad backend timeout.** Still incomplete. The prior loopback run reached 46% before its 240-second timeout. This run used an unreachable placeholder database, no test DSN and a 240-second cap. It displayed 39 pass markers and seven skips before stopping without an aggregate summary. The first unresolved area in collection order was the AI Stylist E2E file. See the bounded blocker probe below.

## 4. Backend and fixture comparison

The guarded combined selection was **530 passed, five failed, one deselected**. Four `test_attribute_history_writers.py` cases construct literal strings such as `synthetic scan` or `guest-synthetic` as image bytes. The current image signature gate rejects them before the authority assertions. This is a test-fixture failure with unexercised branches in those cases. Other guarded authority, isolation, and history tests ran successfully. The fifth failure, `test_migration_head_is_current`, resolved relative `alembic` from the repository root. The unchanged test passed when rerun from `backend/`. The schema downgrade test was deselected under the no-schema-change restriction. The full collection reported 5,147 selected and three deselected. The two explicit selectors cover the offer migration round trip and a legacy test class that creates/drops a database on port 5432. No complete backend-suite result is claimed.

The sanitized FRA-02B replay returned ten Compose rows per branch. Office had score counts `0.43×4, 0.41×4, 0.39×2`; Date `0.43×4, 0.39×4, 0.36×2`; clear `0.43×4, 0.36×4, 0.34×2`. The same generated set won in all three current branches and scored 0.43. The saved swapped set reopened with identical metadata. Current aliases were T1+B1+O1+F1 for Generate and T2+B1+O1+F1 after Swap. Historical QC-02 used fresh UUIDs and its winner was T2+B2+O1+F1. The first two score groups retained their membership multiset by aliases. The last tied group selected T1 sets this run and T2 sets historically. Existing `rank_outfit_candidates` sorts by score, item count and lexicographical garment UUIDs. New UUIDs prevent an exact cross-run tie-membership claim. Within the run, the same shared input IDs governed the comparison, and the per-branch selected alternative, actual contribution and swap checks passed.

## 5. Flutter and build

Full non-live selection **2,107 passed, two failed, one skipped**. The one skip is the existing `SJ3_LIVE_E2E` opt-in Home test. Separately guarded original live integration **three passed**. Combined unique Flutter count **2,110 passed, two failed, one skipped**. No widget/API rerun is counted again.

The two failures are in `occasion_guidance_feature_test.dart`. “saved_look reference forwarded without auto restrictions” uses a legacy snapshot with `occasionMatch: 'date'`; the current isolated guidance request derives occasion from explicit `selectedOccasion` or `occasion`, so the request has no occasion value. This agrees with preserving legacy display prose as untrusted context. “ForYou recommendation prices keep actual currency identity” expects bare `42`; Flutter shows `42 (currency unknown)`. Neither expectation was changed. Scoped Dart analysis found no error or warning and one existing redundant import in Saved Looks. The Flutter web build succeeded with the existing SDK and dependencies.

## 6. PostgreSQL safety and persistence

Live TCP identity, restricted role and application-engine target were verified by the unchanged guard for `fansivibe-module4-test`, `127.0.0.1:55432`, `fansivibe_test`, role `fansivibe_test_user`. Revision remained `0042`. All 38 public counts matched after the regression group, original live Flutter run, replay and browser attempts reported below. Guarded fixtures cleaned the synthetic rows. The original Dart live test also ran its own job deletion and account erasure path. No other database was used for writes. The broader run never received the protected credential.

Fresh-login replay verified preferences and explicit clears, wardrobe retrieval, save and historical metadata, and owner-specific reads. The existing guest suite verified ephemeral separation. Guarded Commerce tests verified source price/currency and offer retention behavior. Four stale photo fixtures limit historical writer scenario coverage as described above.

## 7. Browser investigation

The compiled Flutter CanvasKit UI was served on loopback and used real mounted FastAPI, with synthetic users, garments and products seeded through guarded setup. The browser host used the configured loopback CORS origin. CDP recorded visible semantics and latched network responses; the separate browser client received no database credential. Browser provider selection was synthetic only for appearance.

Two earlier consolidated attempts stopped at sign-in because the visible app had no actionable DOM semantics for the email control at the moment of targeting. Re-enabling Flutter semantics on retry plus CDP Accessibility enabled real login, then Profile and Wardrobe reads. This is evidence of timing and harness fragility. Builder option names combine the heading and description on one accessibility node, and Travel initially overlapped the bottom navigation region. Exact-label targeting missed all four required input groups. The button could be identified while the form remained unsubmitted. Discovery controls are also below editorial content and respond to scrolling in their own viewport. For Face Scan, camera permission was denied in one attempt and gallery automation did not produce any captured image, leaving Analyze at 0/3. These observed preconditions explain those attempts without establishing a production form or API defect.

## 8. Browser journey results

### Journey A · Outfit Builder

Browser login returned 200. Profile showed the API-seeded Office preference after `GET /v1/users/me` 200. Wardrobe showed six garments after `GET /v1/wardrobe/items` 200. The Browser did not edit the preference or create the fixture garments. The Builder form opened through the real route. Earlier runs could not select its required grouped controls or submit Compose. Saved Looks did open with a 200 on the empty collection. Mounted API replay independently verified Compose, normalized score and signed-factor data, Swap, saved historical metadata and fresh-login reopening. This API evidence does not complete browser actions.

### Journey B · Discovery

Browser login, Discover entry, and Trending/Looks 200 were observed. The guarded setup seeded one INR product, one missing a price, and one missing currency. Earlier attempts did not reach the For You budget surface. The focused mounted tests independently verified exact-cap admission, lower-cap exclusion, zero vs null, owned-only and mixed bundles, incomplete subtotals, and Flutter tests verified scope separation and Dream Outfit illustration. The generic For You route's default filter and the dedicated Budget Discovery activity have different eligibility criteria. Neither the browser seed nor Trending proves browser price handling.

### Journey C · Appearance

The authenticated browser reached Face Scan and read the owner facial-profile assessment (200). The first capture attempt had camera permission denied and 0/3 accepted images after the gallery interaction. A synthetic-only camera feed then produced a real browser preview and 1/3 captures. The harness initially attempted to press Continue even though successful camera capture already advances the angle. Consent interaction was observed separately, with Analyze disabled while captures were incomplete. Mounted tests processed a valid synthetic upload with stubbed vision and MediaPipe evidence, and confirmed unavailable symmetry with no default roll-induced retake. Widget tests rendered the limitation message and kept manual options available. An installed Ollama inventory check returned `qwen3-vl:4b-instruct`; live Ollama inference was not used. The prior QC-04 CPU MediaPipe run is actual synthetic model evidence, separate from representative validation.

## 9. Module 2 authority

Guarded reads, preference clear, guest boundaries, two-account ownership, and confirmed/corrected attributes passed existing regressions. Raw image-derived material does not become manual authority. The stale photo-fixture tests leave individual history-writer branches short of proof in this consolidated run. A separate successful checkout test should use valid existing synthetic images and leave all assertions intact.

## 10. Module 3 governance

The current corpus loads **489 documents** (66 published, 9 reviewed, 414 draft), digest `6836d8e7ac7ea78615930631030bc3f533e770b1a2afcc81993f45ec21fc9b98`, matching the prior baseline. The internal eligibility tests ran. The approved application of term/rule claims still requires matching published evidence and applicable gate authorization. Existing reviewer and provenance controls stand. Representative face validation remains unavailable on the audit evidence; the repository-generated face is purely synthetic.

## 11. Module 4 and production boundaries

`test_shared_decision_quality.py` and focused eligibility/consumer checks covered the internal comparison surface. Application request paths still use their existing recommendation entry points. No customer router references `build_shared_decision_session`, and this verification did not enable a connection. The mounted replay's unchanged score groups and documented tie cutoff behavior are consistent with preserved scoring. The seven real K8–K14 providers each returned dormant/fail-closed. Historical metadata served on saved views remains historical. No new publication, authorization, authentication bypass, test fixture or setting was added to production.

## 12. Gaps and authorization

| ID | Journey and layer | Evidence / impact | Severity | FRA-03 architecture / customer integration / production release | Follow-up and authorization |
|---|---|---|---|---|---|
| V06-01 | A / B / C, browser interaction | Earlier selectors missed grouped, offscreen or disabled controls. Progress and actual requests are tracked separately below. | Medium | No / blocks unverified affected surfaces / same | Independent browser or manual confirmation of remaining steps; test-only harness work. |
| V06-02 | A, Saved Looks widget expectation | Injected K13 test expects legacy `occasionMatch` as request context. Explicit context convention explains absent occasion. Production gate dormant. | Low | No / test alignment required before changing this seam / scoped release review | Approve test expectation alignment or explicitly decide compatibility policy. |
| V06-03 | B, price widget expectation | “42” expectation conflicts with truthful “42 (currency unknown)” presentation. | Low | No / no known customer defect / green release suite still requires alignment | Approve test-only expectation correction. |
| V06-04 | C, history writer fixture | Four tests pass strings as images and fail signature validation before review assertions. | Medium | No / verify the remaining branches / affected release evidence incomplete | Approve replacement with valid authorized synthetic images in tests. |
| V06-05 | All, backend suite | Broader run terminated with no aggregate. Focused suite is independently complete. | Medium | No / depends on surface / prevents claiming full release regression | Isolate first no-DB integration hang in an approved runnable environment. |
| V06-06 | C, model calibration | Synthetic/model-double coverage and previous live synthetic MediaPipe. No representative approved set or current live Ollama inference evidence. | High for production geometry claims | No / blocks new appearance-driven decision gates / blocks calibrated claims | Separate consent, dataset and calibration protocol; approved model/version probe. |
| V06-07 | A, fixture reproducibility | Top and tail tied membership vary across fresh generated UUIDs. Same-run memberships and score groups verified. | Low | No / pin IDs for future comparative test / no defect shown | Use fixed synthetic item identities in authorized comparison harness. |

## 13. Readiness

- **FRA-03A · Ready.** Read-only customer solution and contract work can proceed with explicit distinctions among confirmed user facts, knowledge eligibility, decision disposition, evidence quality and customer presentation. Browser and calibration gaps belong in the acceptance criteria.
- **FRA-03B · Conditionally ready.** The internal shared-session and current engine are available for controlled verification. Use an authorized knowledge snapshot, fixed synthetic garment IDs, confirmed profile inputs, separately labeled fixture sources and exact abstention/evidence invariants. Keep every comparison internal and gated.
- **Future customer integration · Not ready.** Complete the affected live browser journeys, fix or align selected tests under authorization, resolve representative appearance calibration where relied upon, verify deployed model and release scope, and obtain separate customer-route, publication and launch approval.

## 14. Commands and files

Backend combined regression invocation (from repository root, guarded wrapper with existing privileged test mechanism and disabled external inference). Child pytest flags were `-q --tb=short -ra -p no:cacheprovider --basetemp=/tmp/qc03-pytest`.

```sh
/tmp/qc04-backend-run backend/tests/test_db_safety.py backend/tests/test_fra02b_customer_journey.py backend/tests/test_qc01_occasion_explanation.py backend/tests/test_attribute_actions.py backend/tests/test_attribute_history_writers.py backend/tests/test_wardrobe_api.py backend/tests/test_preferences_settings_persistence.py backend/tests/test_preferences_sync_api.py backend/tests/test_m13_outfits_api.py backend/tests/test_p2s2_explainability.py backend/tests/test_guest_ephemeral_adapters.py backend/tests/test_discovery_api.py backend/tests/test_discovery_search.py backend/tests/test_complete_looks.py backend/tests/test_multi_retailer_offers.py backend/tests/test_product_offers_api.py backend/tests/test_d4_normalization_identity.py backend/tests/test_wp_m3_4_face_intelligence.py backend/tests/test_wp_m3_5_cross_domain_quality.py backend/tests/test_wp_m3_2_hair_beard_intelligence.py backend/tests/test_shared_facial_intelligence.py backend/tests/test_hairstyle_consumer.py backend/tests/test_grooming_api.py backend/tests/test_grooming_consumer.py backend/tests/test_ephemeral_analysis.py backend/tests/test_ffo_eligible_decision.py backend/tests/test_shared_decision_quality.py backend/tests/test_ext07_appearance_evaluation_harness.py -k 'not test_alembic_0031_downgrade_and_reupgrade_round_trip'
```

No-DB broader run used a synthetic unreachable loopback DSN, no live test DSN, disabled dotenv, reasoning and LLM, and an unreachable loopback vision host. Source head was checked separately from `backend/`.

```sh
timeout 240s backend/.venv/bin/python -m pytest -q --tb=short -ra -p no:cacheprovider --basetemp=/tmp/qc06-broad backend/tests --deselect=backend/tests/test_multi_retailer_offers.py::test_alembic_0031_downgrade_and_reupgrade_round_trip --deselect=backend/tests/test_media_lifecycle_remediation_p32.py::TestWorkstream3PostgreSQLServerTimeSemantics
timeout --signal=INT --kill-after=8s 20s backend/.venv/bin/python -m pytest -vv --full-trace -p no:cacheprovider backend/tests/test_ai_stylist_e2e.py::test_1_empty_wardrobe
# From backend/
.venv/bin/python -m pytest -q --tb=short -p no:cacheprovider tests/test_ephemeral_analysis.py::test_migration_head_is_current
```

Flutter project commands used the cached SDK tool and permitted local test sockets. The live test was run separately within the backend db fixture so cleanup ran even on failure.

```sh
find test -name '*_test.dart' ! -name flutter_to_fastapi_integration_test.dart -print0 | sort -z | xargs -0 /tmp/qc03-flutter test --no-pub --reporter expanded
/tmp/qc03-flutter test --no-pub --reporter expanded test/flutter_to_fastapi_integration_test.dart
dart --suppress-analytics analyze lib/shared/appearance lib/shared/outfit_explanation lib/shared/outfit_score lib/features/outfit_builder lib/features/discover lib/features/hairstyle lib/features/grooming lib/features/profile/presentation/saved_look_details_screen.dart lib/features/profile/presentation/saved_looks_screen.dart
/tmp/qc03-flutter build web --no-pub --no-web-resources-cdn --dart-define=ASSISTANT_BASE_URL=http://127.0.0.1:18264 --output=/tmp/qc06-web
```

Browser and replay invocation from the repository root. Browser retries reused the guarded command with the browser test alone. Temporary Python/CDP scripts, logs and build stayed under `/tmp`.

```sh
FANSIVIBE_CORS_ORIGINS='["http://127.0.0.1:18265"]' /tmp/qc04-backend-run -s /tmp/test_qc06_live_flutter.py /tmp/test_qc06_browser.py backend/tests/test_fra02b_customer_journey.py
FANSIVIBE_CORS_ORIGINS='["http://127.0.0.1:18265"]' /tmp/qc04-backend-run -s /tmp/test_qc06_browser.py
```

Only this report and CURRENT_STATE.md are deliverable changes. No production runtime code, fixture in the repository, schema, gate or prior working-tree change was modified. Skill used: audit-verify-explain-grade-5.

## 15. Final browser retry evidence




- **A · Browser presentation verified through Builder entry.** The final retry attempted Travel, Minimal, Relaxed, Cool, and Build Outfit with combined-label targets. The route stayed at `/stylist/build-outfit` and no Compose POST appeared. The harness did not independently prove that every intended option received its selected state or that the submit button became enabled. The last verified editable-data outcome is the seeded Office preference and six garments read in the browser. Swap, save, sign-out/re-login, and a browser-produced historical result are unverified.
- **B · Browser pricing read verified.** The final retry selected For You. Browser-generated `GET /v1/discovery/for-you?page=1&page_size=20&include_synthetic=true` and `GET /v1/discovery/looks/complete?limit=5&allow_wardrobe=true&include_synthetic=true` returned 200. Flutter exposed the synthetic product title and **₹350** in its semantics, and recorded a Discovery interaction with POST 202. The visible owner-only and mixed subtotal cards, unknown-price and unknown-currency labels, Dream Outfit and the budget submission were not confirmed in that browser run. The budget activity controls were never reached, so there is no observed exact-cap or below-cap browser request. This is a positive browser read and display, plus separate mounted/Flutter budget evidence.
- **C · Browser capture verified, analysis not submitted.** The resumed attempt used the synthetic camera and clicked Take Photo three times, the existing consent control, and Analyze Photos. The recorded route then showed Discover, with no appearance-analysis POST observed. Route motion without an API request and prior hit-testing results leave the Analyze target and navigation as a harness gap. No photo limitation or manual-option rendering can be attributed to that browser attempt.
- **Backend broad blocker bound.** The main broad tool returned nonzero without a footer. The targeted 20-second verbose probe reached `test_ai_stylist_e2e.py::test_1_empty_wardrobe` and emitted no test outcome in the observed run. The fixture uses mocked repositories and a mounted TestClient. A narrower causal claim about startup, a request wait, or the app itself is unsupported without a completed traceback. The safe focused run and the source-head rerun completed.
- **Outcome.** Consolidated verification is partial. All four policies have positive scoped evidence. Reported broader assertions, test-fixture gaps and uncompleted browser transactions prevent an unqualified sign-off. Recommend starting FRA-03A only with separate authorization and carrying the known gaps into its acceptance criteria.
