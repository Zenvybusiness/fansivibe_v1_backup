# INT-02A and R1 reconciliation

Status on 2026-12-21: the INT-01 focused failures are reconciled, the application builds, and wider regression acceptance remains open. This record uses retained logs in this folder. The working tree and all local checkpoint archives were preserved. No branch integration, commit, or push occurred.

## Synchronization and conflict regions

Local `main` is `dafe77e`. The fetched `origin/main` was `719a005`, zero ahead and three behind. It subsequently advanced to `39cbcfc`, zero ahead and four behind. The four remote-only commits are `2b514ed`, `fc3d7d7`, `719a005`, and `39cbcfc`. Fifteen dirty tracked paths also differ on the remote branch. The exact list and safe synchronization recommendation are in `REMOTE_OVERLAP.md`.

The tracking ref advanced again during R1 to `c11adc3`, zero ahead and five behind. Its Outfit Builder UI work adds two overlaps, for 17 current dirty tracked paths that also differ remotely. The 15-file snapshot remains recorded separately in `REMOTE_OVERLAP.md`.

No unresolved merge markers were found in active backend source, Flutter source/tests, or `CURRENT_STATE.md`. The resolved regions retain saved-look planning and grooming sharing, owner-scoped User Model and analysis context, wardrobe draft and score schemas, confirmed occasion context, deterministic reasons, and optional AI styling. The five-tab shell remains Home, Discover, Stylist, Wardrobe, and Profile. The focused navigation suite passes 32 tests. A pushed Profile route now places Back in its visible top bar. The shell tab omits Back. This was an actual navigation defect caused by the prior control sitting inside collapsed details.

## Focused Flutter failure reconciliation

The INT-01 state recorded ten failures without naming each test. A broader R1 reproduction found 17 failing cases across seven focused suites in `flutter_targeted_before.log`. The subsequent focused run had 79 passes and two remaining stale assertions. After correcting those, `flutter_targeted_final.log` passed 32/32 for the affected suites, and the complete Flutter run contained no failures in these seven suites. Each reproduced case is listed below so the original ten are covered without guessing which ten INT-01 selected.

| Reproduced case | Classification and correction |
| --- | --- |
| AS07 pushed Profile header | Actual navigation regression. Back moved from collapsed details to the visible Profile top bar; assertion checks the current top bar and Back action. |
| AS07 Profile shell entry | Obsolete header expectation. Current top bar asserted, and absence of Back retained. |
| Assistant route to Wardrobe | Obsolete `Your Wardrobe` copy. Asserted the current `My Wardrobe` header while preserving the route and duplicate-key check. |
| Live Wardrobe insight and item list | Obsolete header and category component expectations. Current header and category card asserted; live insight and items still checked. |
| Null insight and item list | Obsolete header copy. Null insight and item availability checks remain. |
| Pending insight and item list | Obsolete header copy. Nonblocking list assertion remains. |
| Insight with action metadata | Obsolete header copy. No-dead-action assertion remains. |
| Guest Wardrobe | Obsolete Add label and header copy. Current add control, on-device items and zero repository calls remain asserted. |
| Wardrobe header and count | Obsolete `Style not set` display expectation. Current header, count, no fabricated house style and null recorded style are asserted. |
| Recorded style identity | Obsolete visible style display expectation. The recorded model value is asserted to remain `Test Style`; no fixed house style is shown. |
| Unavailable insight | Obsolete header copy. Missing insight and usable item list remain checked. |
| Backend category vocabulary | Obsolete `CategoryTile` type. Current `WardrobeCategoryCard` labels and excluded category remain checked. |
| Five-tab shell navigation | Obsolete Wardrobe and collapsed Profile title expectations. Current Wardrobe header and visible Profile top bar are asserted while all tab transitions remain exercised. |
| Category filter tap | Incorrect interaction with removed `CategoryTile`. Current category card is tapped; filtered item count remains asserted. |
| Real backend item list | Obsolete header copy. Backend item names and counts remain asserted. |
| Persisted clothes imagery | Obsolete `FansiImageWell` expectation. Current illustrative card wells are asserted, with no real or network photo fabricated. |
| Add clothes route and reload | Incorrect interaction with removed text button. Current Add clothes tooltip is tapped; route and backend reload checks remain. |

## Three original backend failures

1. `test_outfit_run_with_development_adapter_full_structure` had an exact top-level key assertion that omitted seven observation diagnostic fields. Those fields are already produced by the existing analysis quality path and carried in the owner-scoped `AnalysisRun.result` dictionary. The assertion now names all seven and retains the exact-key check and nested content checks.
2. `test_outfit_run_keeps_garment_when_appearance_fails` had the same exact-key omission. The assertion now names the diagnostics and still checks that garment data survives, appearance data is absent, and no profile or learning signal is written.
3. `test_11_2_no_schema_migration_required` used a path relative to `backend/`. It passes when invoked from that directory. The separate outfit consumer source-path test passes from the repository root, 11/11. No schema or migration was changed.

The duplicate `analysis.py` imports were removed while retaining the privacy gate, shared facial profile and approved reference symbols. The optional styling guard now avoids both AI enrichment calls when a required garment is present. Unanchored recommendations retain their existing optional enrichment path. The mandatory anchor is still checked in composition, and focused D3–D5 and analysis tests pass 89 with two skips. The exact `preferredItemId` handoff is now tested with an anchored repository double; its suite passes 40/40. This test correction keeps mandatory garment verification.

## Full verification and remaining failures

The full Flutter log reports 2,565 passed, four skipped and 60 failed, for 2,629 results. The 60 failures are in 15 suites outside the reconciled seven. After that run, a progress indicator defect was corrected by supplying numeric accessibility progress values. The affected event/outfit/Builder run then passed 73 tests with one remaining old anchored test double, which was corrected and passed in the 40-test Builder suite. The full suite was not repeated after these narrow corrections, so the 60-failure figure remains the last complete run count.

| Suite group in the 60-failure run | Count | Evidence and classification |
| --- | ---: | --- |
| `event_screens_test`, `outfit_slot_swap_test` | 10 | Actual progress semantics regression. Flutter rejected values such as `39%` and `82 out of 100` on a progress bar. Numeric semantics corrected; affected targeted tests pass. |
| `outfit_builder_screens_test` | 5 | One obsolete legacy generation test double was corrected to assert required anchored composition and passes. The other four need case-level reconciliation. |
| `body_appearance_dialog_test`, `camera_lifecycle_test`, `hairstyle_scan_screen_test` | 15 | Photo and guided-scan expectations conflict with the existing appearance-photo gate or current controls. These were already identified as a baseline area in the remote pre-commit report; individual cases still need a controlled product-contract review. |
| `digital_wardrobe_e2e_test`, `p5_1_garment_extraction_test`, `wardrobe_item_photo_test` | 7 | Current illustration/photo and extraction interactions differ from older test fixtures. One Wardrobe photo failure expects removed `FansiImageWell`. Remaining cases are unresolved test-versus-behavior differences. |
| `outfit_generation_e2e_test` | 3 | Scheduler semantics failures include the same numeric progress defect. A separate focused rerun was not completed for this suite. |
| `profile_established_user_test`, `profile_landing_golden_test`, `profile_screen_test` | 18 | Duplicate/hidden Profile text expectations and golden differences. The remote pre-commit audit identified outdated Profile/golden expectations. Current golden changes need separate reference review. |
| `skin_body_editor_test` | 1 | Network-unreachable output appears in the failure log; the exact case remains unverified. |
| `flutter_to_fastapi_integration_test` | 1 | Requires the deferred PostgreSQL-backed integration environment. |

The full backend collection found 5,390 tests. Its offline run was bounded at 45% after slow Windows GG33 protected-staging child-process tests, so there is no valid full pass/fail/skip count. One isolated GG33 concurrent-writer case passed in 19.14 seconds. The test file contains multiple spawned-process cases and 45-second joins, explaining cumulative delay. Earlier portions of the partial run also contain failures; their causes are unclassified without a completed summary. `backend_full_final.log` is retained as partial evidence, and `backend_collected.log` retains the collected count. PostgreSQL and live Ollama verification remain deferred.

Full Flutter analysis reported three existing informational notices and no errors or warnings. The final targeted analysis after the Profile and progress changes reported no issues. The web build succeeded. `git diff --check` passed. The latest logs are `flutter_full.log`, `flutter_analyze_final.log`, `flutter_analyze_postfix.log`, `flutter_web_build_postfix.log`, `flutter_score_targeted.log`, `flutter_builder_targeted.log`, `backend_targeted.log`, and `backend_outfit_consumer.log`.

A scoped `dart format --output=none --set-exit-if-changed` check reported formatting changes in `profile_landing_sections.dart`, `outfit_builder_widgets.dart`, and `outfit_builder_screens_test.dart`. Those files contain existing broader formatting differences. The formatter was not allowed to rewrite the full files during this narrow integration batch. This is a style limitation, not an analyzer or build failure. Full regression testing also generated golden comparison images under `test/failures/` and changed some previously tracked validation PNGs; those artifacts were retained for review.

## Readiness

INT-02B should remain on hold. The focused INT-01 corrections and application shell are usable for review, but the 60-failure full Flutter result and incomplete full backend run prevent a trustworthy green integration baseline. Review the remaining product-contract differences and backend partial failures before synchronization. Reconcile the 15 overlapping remote paths file by file, then test the integrated result. No sync operation was performed here.
