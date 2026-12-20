# I11-A Recovery B — FC06

## Final launch gate

`main` remains at `57cfce8f362ad7767fc4bac383015a65f3e5c125`. Existing dirty and untracked work remains. Added persistent appearance upload gates, identity settings protection, and improved goal/outcome transparency. No migrations, Git mutations, provisioning or external network access.

| Feature or consumer | Behavior | Direct evidence | Customer impact | Launch status |
|---|---|---|---|---|
| Home | Saved context filtered by permission in `main.py` and `today.py` | `test_privacy_controls.py` projection | Current task remains | BLOCKED — full consumer test coverage pending |
| Discover | `for_you.py` skips wardrobe reads without both permissions | Enabled/disabled `test_privacy_controls.py` | General recommendations remain | I12 VERIFICATION |
| AI Stylist | `build_feedback_context` respects learning controls and current outcome | `test_outcome_learning.py`, `test_learning_controls.py` | Current task remains | I12 VERIFICATION |
| Wardrobe | `insert_look_saved` checks locked owner permissions | Enabled/disabled `test_privacy_controls.py` | Core wardrobe records remain | I12 VERIFICATION |
| Profile | Versioned controls and session mirror invalidation | `test/privacy_test.dart`, `test/user_profile_repository_test.dart` | Controls remain available | I12 VERIFICATION |
| Record transparency | Recorded metadata and explicit unknown, corrected, withdrawn states | `test/privacy_information_test.dart`, Profile landing tests | Review and correction links remain | I12 VERIFICATION |
| Username and profile photo | No editing/upload contract; settings reject identity keys, initials retained | `test_appearance_collection_gate.py`, Profile landing identity test | Editing unavailable | SAFELY GATED |
| Persistent appearance photos | Body and authenticated hairstyle image endpoints return 503; UI gates collection | `test_appearance_collection_gate.py`, `test/appearance_collection_gate_test.dart` | Manual entry and guest ephemeral analysis remain | SAFELY GATED |
| Assessment removal | Owner/version checked removal preserves confirmed values | `test_assessment_removal.py` | Assessment removal available | I12 VERIFICATION |
| Original photo deletion | No verified per-photo storage lifecycle | No live storage test | Individual physical deletion unavailable | SAFELY GATED |

Home and full cross-tab enforcement remain unverified at individual consumer boundaries. Verdict **NOT READY** pending that work. Live PostgreSQL, physical media deletion and native device checks remain I12 dependencies. No I11-B or I12 work started.

Backend consolidated `python -m pytest -p no:cacheprovider tests/test_appearance_collection_gate.py tests/test_assessment_removal.py tests/test_privacy_controls.py tests/test_outcome_learning.py tests/test_personal_data_export.py tests/test_learning_controls.py tests/test_for_you_personalization.py tests/test_my_plans.py -q` — 49 passed, 19 skipped, exit 0. After adding identity validation, `python -m pytest -p no:cacheprovider tests/test_appearance_collection_gate.py -q` — 4 passed, exit 0.

Flutter `flutter test --no-pub --reporter expanded test/appearance_collection_gate_test.dart test/privacy_information_test.dart test/privacy_test.dart test/my_plans_test.dart test/user_profile_repository_test.dart test/profile_landing_test.dart` — 50 passed, exit 0. Targeted Dart analysis of the changed gating and transparency files and tests — no issues, exit 0.

## B3 evidence, 2026-12-20

Baseline `main` at `57cfce8f362ad7767fc4bac383015a65f3e5c125`, with Recovery A/B and parallel changes already dirty. Existing changes preserved. B3 adds assessment removal, record metadata display, and a central signal write gate. No migration or Git mutation.

### Matrix A — Consumer enforcement

| Consumer | File/function | Purpose | Permission check | Direct test | Status |
|---|---|---|---|---|---|
| Home | `main.py` assistant chat; `today.py` profile projection | Current task and saved context | `recommendation_profile` | `test_privacy_controls.py` projection | PARTIAL |
| Discover | `for_you.py` `_resolve_context` | Saved preferences and wardrobe affinity | `PrivacyControls` | `test_privacy_controls.py` policy only | PARTIAL |
| AI Stylist | `outfits.py` and `analysis_rules.py` `build_feedback_context` | Feedback and plan evidence | `LearningControls`, current outcome projection | `test_outcome_learning.py` | PARTIAL |
| Wardrobe | `repositories.py` `insert_look_saved`; `learning_service.dart` mirrors | Behavioural writes | Owner row lock and learning policy; clear mirrors on session transition | Direct write gate test pending | PARTIAL |
| Profile | `preference_suggestions.py` and profile repository | Suggestions and local mirrors | Learning cutoff and session/version checks | `test_learning_controls.py`, `user_profile_repository_test.dart` | PARTIAL |

### Matrix B — Record transparency

| Record | Authoritative metadata | UI | Correction/removal | Direct test | Status |
|---|---|---|---|---|---|
| Appearance | Scalar provenance and confirmation | Privacy information | Style DNA | `privacy_information_test.dart` | PARTIAL |
| Preferences, measurements, lifestyle | Stored values and available metadata | Privacy information | Preferences / Style DNA | `privacy_information_test.dart` | PARTIAL |
| Goals | IDs, status, timestamps | Privacy information | Goal editor | `privacy_information_test.dart` | PARTIAL |
| Saved/selected looks | Source, saved time, selected IDs | Saved Look details | Delete saved look | Direct UI test pending | PARTIAL |
| Plans, executions, outcomes | IDs, recorded/corrected/withdrawn times | Privacy information and My Plans | My Plans | `my_plans_test.dart`, `test_outcome_learning.py` | PARTIAL |
| Learning | Cutoff and current authorized evidence | Learning controls | Reset or withdraw outcome | `test_learning_controls.py` | PARTIAL |

### Matrix C — Photo deletion

| Data | Owner | Capability | Dependencies | Direct test | Status |
|---|---|---|---|---|---|
| Original photo | `build_media_ref` generates user key; upload not established | R2 `delete_object` exists, no verified per-photo upload lifecycle | Separate object ownership and fencing required | None | BLOCKED WITH EVIDENCE |
| Assessment | `analysis_runs` plus `user_state` | `DELETE /v1/analysis/runs/{run_id}/assessment` with expected version | Lock owner state/run, clear matching unconfirmed scalars, retain confirmed values, removal marker | `test_assessment_removal.py` | IMPLEMENTED — RUNTIME VERIFICATION PENDING |
| Confirmed characteristics | `user_state` provenance | Existing individual correction/clear | Preserved on assessment removal | `test_assessment_removal.py` | IMPLEMENTED — RUNTIME VERIFICATION PENDING |
| Profile photo | No owned profile-photo field or lifecycle | Unavailable | Requires ownership contract and storage linkage | None | BLOCKED WITH EVIDENCE |

`backend/app/infrastructure/db/assessment_removal.py` implements removal and
`repositories.py` checks removal markers before inferred writes. Original-photo
storage requires verified upload association in `application/media.py` and
`application/analysis.py`, an owner-scoped deletion endpoint using
`infrastructure/external/storage.py`, and reliable failure handling. Profile
photo and username uniqueness remain blocked by missing ownership and uniqueness
contracts. No external processor or backup deletion verified.

Validation: backend `python -m pytest -p no:cacheprovider tests/test_assessment_removal.py tests/test_privacy_controls.py tests/test_outcome_learning.py tests/test_personal_data_export.py tests/test_learning_controls.py tests/test_my_plans.py -q` 43 passed, exit 0. Flutter `flutter test --no-pub --reporter expanded test/privacy_information_test.dart test/privacy_test.dart test/my_plans_test.dart test/user_profile_repository_test.dart` 39 passed, exit 0. Targeted Dart analysis of modified Flutter files and these tests returned no issues, exit 0.

FC01 PARTIAL (username/profile photo), FC02–FC05 retain Recovery A source status with runtime verification pending, FC06 PARTIAL. B3 consumer coverage and record transparency need further direct verification. I11-B readiness remains open. No I12 work started.

Updated 2026-12-20. Source and current working tree are authoritative.

## Recovered baseline
- Branch main; HEAD 57cfce8f362ad7767fc4bac383015a65f3e5c125.
- Existing Recovery A and parallel tracked/untracked changes preserved.
- D11–D15 authorized; no migrations, dependency changes, Git mutations,
  external network, provisioning, M3/M4 activation, I11-B or I12 authorized.
- Existing privacy UI copies cached profile only. Existing behavioral controls
  have version checks and cutoffs; plan outcomes have no learning consumer.

## Checklist
- [ ] A: per-item transparency using existing provenance; truthful unknowns.
- [ ] B: authenticated authoritative export, explicit scope, Flutter action.
- [ ] C: separate enforced permissions; reconcile current outcome evidence;
      reset and local mirror invalidation; no training authorization implied.
- [ ] D: owned photo/assessment removal where supported; exact blockers otherwise.
- [ ] E: correction/removal/withdrawal dependency review and reconciliation.
- [ ] F: ownership, failures, stale responses, version and cache verification.
- [ ] Focused tests, consolidated regression, analysis, diff review.

## Evidence and blockers
- Media and attribute-history gates require targeted inspection; no infrastructure
  or production verification claimed.
- Existing Recovery A tracker contains stale next actions and is not completion evidence.

## Next

## Checkpoint
- B2 focused Flutter regression completed: `flutter test --no-pub --reporter expanded test/privacy_test.dart test/my_plans_test.dart test/user_profile_repository_test.dart` — 38 passed, 0 failed/skipped, exit 0. Invoked installed Flutter snapshot directly with SDK cache access.
- Targeted `dart analyze lib/features/profile/data/privacy_information.dart lib/features/profile/data/user_profile_client.dart lib/features/profile/data/user_profile_repository.dart lib/features/profile/presentation/privacy_screen.dart test/privacy_test.dart` — no issues, exit 0 (before final test addition).
- Backend consolidated command below: 40 passed, 0 failed/skipped, exit 0. Subsequent `python -m pytest -p no:cacheprovider tests/test_outcome_learning.py -q` — 5 passed, exit 0 after adding a consumer and relinking test.
- B2-C remains blocked for original-photo physical deletion. `build_media_ref` in `backend/app/application/media.py` creates a key without proving upload. `CreateBodyAppearanceRun`, `CreateHairstyleImageRun` and image analysis in `backend/app/application/analysis.py` do not establish a managed original-photo lifecycle. R2 deletion exists in `backend/app/infrastructure/external/storage.py`; account erasure in `backend/app/application/auth.py` supports owned prefix deletion. A per-photo endpoint needs verified object ownership and lifecycle fencing plus reconciliation of dependent unconfirmed attributes. Profile-photo ownership and username uniqueness still lack a contract and database constraint. No fake deletion controls added.
- B2-D adds relinking authorization protection and verifies current outcome consumption with an owner-scoped saved-look lookup. Progress and achievements retain existing reconciliation; full live persistence verification remains pending.
- B2-B and E remain PARTIAL. Existing permission enforcement covers shared context, For You, assistant, Today, hairstyle/grooming and outfit feedback. Complete cross-tab consumer audit and record-level transparency remain open. Export includes explicit owner-scoped families; live PostgreSQL and media verification remain pending.
- B2 verdict PARTIAL. I11-B readiness remains open. No I12 work started.
- A: PARTIAL. Privacy screen exposes appearance provenance and stored preference
  values. Per-record provenance for all other families remains incomplete.
- B: IMPLEMENTED — RUNTIME VERIFICATION PENDING. Authenticated export uses
  owner-scoped explicit column lists and declares exclusions. PostgreSQL not verified.
- C: PARTIAL. Versioned permissions and current outcome reconciliation wired
  into supported consumers. Full consumer coverage and local mirror verification remain open.
- D: PARTIAL. Original photo and assessment deletion require verified lifecycle
  implementation. No deletion action has been exposed.
- E: PARTIAL. Existing correction/removal flows retained. Dependency coverage remains open.
- F: PARTIAL. Version checks and authentication tests covered by focused unit tests.
- Focused backend: `python -m pytest -p no:cacheprovider tests/test_personal_data_export.py tests/test_outcome_learning.py tests/test_privacy_controls.py tests/test_learning_controls.py tests/test_my_plans.py -q` — 39 passed, exit 0.
- Flutter privacy test running at checkpoint. No live database or storage verification.
- I11-A functional closure remains open. I11-B is not ready.
Implement authenticated export from explicit customer-owned table contracts,
then enforce permissions and reconcile outcomes without append-only stale copies.

## Final cross-tab verification — 2026-12-20

| Tab | File/function | Permission and enforcement | Test/status |
|---|---|---|---|
| Home | app/main.py assistant_chat | Persistent + cross-tab for saved context; explicit wardrobe task retains owner-scoped access. Saved looks gated by learning controls. | test_home_chat_reuse_obeys_privacy, test_home_stylist — unit verified |
| Discover | app/application/for_you.py PersonalizeForYou._resolve_context | Persistent + cross-tab for wardrobe and profile context; guest uses no private owner context. | test_discover_consumer_only_reads_wardrobe_with_permission — unit verified, database suite skipped |
| AI Stylist | app/application/outfits.py _preferred_occasions; app/application/today.py _derive_today_look | Shared preferences and events gated; explicit requested wardrobe remains owner-scoped. Learning controls govern favorites. | test_discovery_and_stylist_preserve_explicit_and_filter_behavioral_context; test_today_event_reuse_obeys_privacy — unit verified |
| Wardrobe | app/application/wardrobe.py GetWardrobeInsight | Own inventory remains available; saved-look coverage now requires shared context. CRUD uses owner scope. | test_wardrobe_insight_saved_look_reuse_obeys_privacy — unit verified |
| Profile | app/application/privacy_controls.py update_privacy_controls | Owner-scoped versioned permission updates; recommendation_profile removes saved context on withdrawal. | test_versioned_permissions_preserve_behavioral_choice_and_other_data; test_recommendation_projection_leaves_account_record_intact — unit verified |

Fixes include Home saved-context reads, Today event lookup and Wardrobe insight saved-look coverage. No UI changes. Skills used: existing privacy and test patterns; no new skill applied.

### Skipped tests

All 19 are in tests/test_for_you_personalization.py. Infrastructure unavailable: isolated FANSIVIBE_TEST_DATABASE_URL missing. The following are skipped, not passed. Names below omit the test_ prefix.

Infrastructure unavailable (16)
- explicit_preferences_affect_ranking_deterministically
- color_preference_matches_raw_and_canonical_forms
- approximate_bridge_color_does_not_match_preference
- fit_preference_needs_a_product_specific_exact_mapping
- missing_preferences_remain_neutral
- deterministic_tie_breaking_order
- budget_boundaries_respected
- snake_case_preferred_occasions_affects_score
- snake_case_preferred_categories_affects_score
- supported_camel_case_inputs_remain_compatible
- both_key_forms_present_follow_canonical_precedence
- missing_preferences_preserve_cold_start_behavior
- empty_preference_lists_handled_correctly
- malformed_preference_values_do_not_crash_or_create_false_matches
- wardrobe_budget_availability_and_total_score_integrity
- for_you_database_personalization

Launch-critical verification missing (3), same database blocker
- guest_cannot_access_user_data
- cross_user_isolation
- guest_behavior_isolated_from_private_preferences

### Verification

From backend, python -m pytest -p no:cacheprovider tests/test_privacy_controls.py tests/test_learning_controls.py tests/test_outcome_learning.py tests/test_my_plans.py tests/test_personal_data_export.py tests/test_home_stylist.py tests/test_for_you_personalization.py -q -rs — 58 passed, 19 skipped, exit 0.
Python compileall on app/main.py, app/application/today.py and app/domain/privacy_controls.py exited 0. Ruff and Pyflakes unavailable (exit 1 each); full static analysis remains unverified.

Verdict: NOT READY FOR I11-B. Source-level gates were added, but database-backed guest and cross-owner isolation verification and full static analysis remain outstanding. Run the skipped suite against an isolated test database and verify core journeys before founder approval. No database provisioning performed.
