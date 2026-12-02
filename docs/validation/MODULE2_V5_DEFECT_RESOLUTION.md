# Module 2 V5 defect resolution

Executed 2026-12-02 on Linux Mint 22.3 with the existing Python 3.12.3 virtual environment, PostgreSQL 18.6, Flutter 3.35.7, Dart 3.9.2 and Brave. Started on main at df2b855 with prior CURRENT_STATE edits and untracked V2B, V3B and V4 verification artifacts. Owner explicitly authorized the listed source and test changes, V5-owned transactions on the disposable database, and loopback browser processes. Ponytail was unavailable. The Flutter widget-test, layout-fix and Dart static-analysis skills informed the test investigation.

## Defects

| ID | Reproduction and root cause | Correction and verification |
|---|---|---|
| DEF-01 | The pre-fix 0041 suite reproduced the existing expected failure. Ordinary scalar PATCH rebuilt provenance with a fresh observation timestamp. The SQL changed-value check saw new JSON, incremented version, and could discard nested face-shape evidence even when the scalar was unchanged. | The ordinary scalar write now compares normalized incoming values to the locked UserState before merging. It discards only identical non-null ordinary scalar writes and their generated provenance. Explicit operations and clears keep their own paths. The former expected failure is now an ordinary regression. PostgreSQL checks cover six fields together and individually, alias normalization, mixed updates, exact evidence and row timestamp stability, AI and confirmed evidence, stale version, repeated clear and concurrent independent writes. Existing confirmation, manual correction, rollback and restart tests still pass. |
| DEF-03 | Reproduced 500 on the real guest whole-run Save request through the 0041 suite. Guest result IDs are ephemeral UUIDs. The Save path interpreted the nested ID as a persistent run link, sent it into a foreign key, and translated the persistence failure to a generic 500. The foreign key alone did not ensure the referenced run belonged to the current owner. | Saved-look insertion checks and locks an owner-scoped persistent source run before inserting. Missing, ephemeral and foreign links return the same 404. A malformed supplied UUID returns 422. The typed failure survives rollback. PostgreSQL verified no partial saved look, 401 for unauthenticated Save, 201 for a selected recommendation without a persistent link, and 201 for a valid owned persistent link. No guest ID promotion or mapping was introduced. |
| DEF-02 | The exact-wire test failed on 17 additional documented E2/E3 keys while all seven legacy values matched. The previous failure stopped the later projection checks. | The regression now checks the exact approved 24-field shape, including nullable values, false, a numeric field, and exclusion of injected private and unrelated keys. Full ProfileView equality and both completeness calculations now execute. The 0041 restart test separately compares the auth-embedded and GET ProfileView. No serialization changes. |
| QA-02 | Independent desktop repro failed locating retired 30-DAY OVERVIEW text. Independent mobile repro hit the test's custom Flutter error-hook assertion. Using the standard error hook exposed Ahem-layout overflows in surrounding Profile rows. The exact same width and alignment assertions passed at all three sizes after using bundled Inter and Noto Serif and targeting CURRENT STATE. | Corrected the stale finder, used the app fonts, removed the custom error suppression and bounded settlement at three seconds. Tested the real Profile widget at 800 × 600, 390 × 844 and 360 × 640 with its standard error handler. All three passed. No production layout, labels or design tokens changed. Large text-scale browser verification remains open. |

## Commands and results

From `backend/`:

```bash
.venv/bin/python -m tests.verification.run_0041 preflight
.venv/bin/python -m tests.verification.run_0041 suite
.venv/bin/python -m pytest -q -p no:cacheprovider \
  tests/test_c09_style_profile_merge.py::test_g_readers_receive_same_style_profile_wire_shape \
  tests/test_saved_looks_use_case.py
```

Final PostgreSQL preflight **1 passed** and bounded suite **15 passed**, zero failures, skips or expected failures. Deterministic wire and Saved Look selection **29 passed**. The pre-fix PostgreSQL repro was 13 passed, 1 failed and 1 expected failure. Pre-fix and intermediate runs are excluded from final pass totals. An optional broader update-preferences and Hair/Beard pytest invocation stalled and was stopped. Its partial results are excluded. The real PostgreSQL review cases passed in the bounded suite.

From the Flutter app directory:

```bash
flutter test --no-pub --reporter expanded \
  test/profile_on_device_card_test.dart test/profile_attribute_actions_test.dart \
  test/user_profile_repository_test.dart test/hairstyle_client_test.dart \
  test/grooming_client_test.dart
dart format --output=none --set-exit-if-changed test/profile_on_device_card_test.dart
dart analyze test/profile_on_device_card_test.dart
```

Final Flutter selection **69 passed**, zero failures or skips. This includes three layout cases and the repository cases for cache ownership, late responses, stale versions, accepted response hydration and clears. No independently reproduced repository defect or cache source change. Scoped formatting, analysis, Python compilation and `git diff --check` passed.

## Targeted Brave verification

The actual Flutter Web app was launched using `flutter run --no-pub -d web-server --web-hostname 127.0.0.1 --web-port 15173 --dart-define=ASSISTANT_BASE_URL=http://127.0.0.1:18040` and rendered in an isolated Brave profile. The V4 deterministic backend setup was reused in `/tmp/fv_v5_backend.py` with V5 synthetic identities. Flutter UI login and Profile hydration succeeded.

Targeted follow-up used `node /tmp/fv_v5_cdp.mjs "$(cat /tmp/fv_v5_browser_checks.js)"` to issue real HTTP requests from the Brave app origin. The identical PATCH returned 200 and preserved version 0 and evidence. Explicit confirmation returned 200 and persisted the explicit marker. Guest analysis returned 200, whole-run Save returned 404 NOT_FOUND, and selected-recommendation Save returned 201 without a persistent run link. These were browser-origin API checks, not Flutter click-through confirmation or Save workflows. No full V4 rerun.

## Register, scope and cleanup

DEF-01, DEF-02, DEF-03 and QA-02 resolved within their reproduced scope. EXT-01/02 and EXT-03 gain targeted regression coverage. EXT-06/08 remain partial. General Grooming, profile-only Hairstyle, end-to-end guest recommendation Save, UI attribute-action clicks, browser 409 handling, full editor validation, browser response races, text scaling and cross-module attribution remain open. EXT-07 stays partial with the V3B beard/body coverage misses, obscured-face suitability, forehead evidence, skin-reference, geometry tolerance and live review gaps preserved. EXT-04/05/09 remain separately gated. Other EXT/POL/APP/QA dispositions were preserved.

The runners verified loopback database identity and ownership as fansivibe, exact revision 0041 and absent 0042 history table. Table checksums and counts matched baseline after cleanup of V5-owned rows. No residual synthetic records. Brave, Flutter and the temporary backend stopped. No migrations, history activation, live Ollama, external AI or unauthorized fixtures. The database and prior verification artifacts were preserved. V3C and E5–E7 remain unstarted.
