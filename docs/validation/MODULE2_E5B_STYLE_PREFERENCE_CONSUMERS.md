# Module 2 E5B — explicit style preference consumers

Executed 2026-12-03 on Linux with the existing Python 3.12 virtual environment, PostgreSQL 18.6, Flutter 3.35.7 and Dart 3.9.2. Started from the uncommitted working tree that already contains the V5 fixes and E5A work. No commit, reset, stash, clean, dependency install or live AI call. E5B added no Flutter UI.

## Scope

E5A stores six explicit groups under `UserState.preferences.explicit_style_preferences` and projects them as `preferences.stylePreferences`. E5B connects those stored groups to consumers through one read view and documents where each group is used.

| Consumer | preferred aesthetics | disliked aesthetics | preferred colors | disliked colors | preferred materials | excluded materials |
|---|---|---|---|---|---|---|
| Discovery/Home | existing scoring term | context only | existing scoring term | context only | existing scoring term | context only |
| AI Stylist (authenticated) | prompt context | prompt context | prompt context | prompt context | prompt context | prompt context |
| Profile/Preferences | read/write | read/write | read/write | read/write | read/write | read/write |
| Outfit/Today | not read | not read | not read | not read | not read | not read |
| Hairstyle/Beard/Grooming/Skin-Body | not applicable | not applicable | not applicable | not applicable | not applicable | not applicable |
| Style Journey | not read | not read | not read | not read | not read | not read |

No new weights, taxonomy, ranking rule, exclusion policy or inference were introduced. The negative groups are not enforced; a product matching a disliked color or excluded material can still be returned. The AI Stylist prompt omits unknown identifiers and never echoes client-supplied values over authoritative state.

## Implementation

- `backend/app/domain/style_preferences.py`: `ExplicitStylePreferences` read view with unknown / cleared / selected states.
- `backend/app/domain/services/personalization.py`: `normalize_preferences` reads all six groups, with a present group winning over the legacy same-field alias, including when empty.
- `backend/app/application/for_you.py`: carries the negative groups into the applied context; preferred groups continue through the existing scoring terms.
- `backend/app/main.py`, `backend/app/models/schemas.py`, `backend/app/ai/engine.py`: authenticated AI Stylist projection and labelled prompt context.
- Flutter: no production change. The six groups stay on `preferences.stylePreferences`; `_syncToLocalStorage` continues to mirror only the four appearance-preference fields, so clothing preferences never enter the local appearance context.

## Deterministic tests

From `backend/`:

```bash
.venv/bin/python -m pytest -q -p no:cacheprovider tests/test_e5b_preference_consumers.py
.venv/bin/python -m pytest -q -p no:cacheprovider \
  tests/test_e5b_preference_consumers.py tests/test_style_preferences.py \
  tests/test_for_you_personalization.py tests/test_authenticated_assistant_authority.py \
  tests/test_assistant_canonical_delegation.py tests/test_update_preferences.py
.venv/bin/python -m pytest -q -p no:cacheprovider \
  tests/test_assistant_canonical_delegation.py tests/test_assistant_chat_image_api.py \
  tests/test_assistant_feedback_api.py tests/test_assistant_outfit_canonical_delegation.py \
  tests/test_assistant_response_harmonization.py tests/test_assistant_save_api.py \
  tests/test_c09_style_profile_merge.py tests/test_d2_discovery_foundation.py \
  tests/test_discovery_api.py tests/test_discovery_candidates_unit.py \
  tests/test_discovery_events.py tests/test_discovery_search.py tests/test_get_profile.py \
  tests/test_grounded_explanations.py tests/test_m12_p1_for_you.py tests/test_m14_discover_api.py \
  tests/test_m14_trending.py tests/test_p2s1_feedback_personalization.py \
  tests/test_profile_write_concurrency.py
```

Results: **10 passed**; **99 passed, 19 skipped**; **131 passed, 138 skipped**. The new file covers unknown/cleared/selected separation, all six groups, explicit-over-legacy precedence, owner isolation, guest request-local context, no mutation of stored preferences, no new ranking effect from negative groups, excluded materials remaining non-filtering, AI Stylist separation and label-only rendering, and non-applicability to appearance paths.

From `newproject/flutter_application_1/`:

```bash
flutter test --no-pub test/style_preferences_consumers_test.dart \
  test/style_preferences_repository_test.dart test/style_preferences_screen_test.dart
dart analyze lib test
```

Results: **16 passed**; analysis clean. The new file checks that unrelated preference writes preserve the six groups, that the local appearance context never receives them, and that an explicitly cleared group stays empty.

## Real PostgreSQL

Approved target: `fansivibe_module2_verify_0041`, role `fansivibe`, loopback, revision **0041**, history disabled.

```bash
.venv/bin/python -m tests.verification.run_0041 preflight
.venv/bin/python -m tests.verification.run_0041 suite
```

Preflight **1 passed**; bounded suite **17 passed**. The new case reads the persisted JSONB through `UserStateRepositorySQL`, checks all six groups and the AI Stylist projection, confirms a second owner sees only their own values, and confirms an explicit clear does not restore the legacy `preferred_colors` row. The existing owner fixture removed the run-owned synthetic accounts. Revision remains 0041, the history table is absent, and 0042 was not created.

## Unexecuted

- No new Flutter Web click-through was performed because E5B changes no Flutter UI. The E5A editor click-through remains unexecuted; its behavior is covered by widget and repository tests.
- Negative-group enforcement (penalty or hard exclusion) is not implemented and was not claimed. It needs a separate approved decision and metadata coverage.
- Appearance journeys (Hairstyle, Beard, General Grooming, Skin/Body, facial geometry) were not exercised for style-preference consumption because they intentionally do not read those groups.
