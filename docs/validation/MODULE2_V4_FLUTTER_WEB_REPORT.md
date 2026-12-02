# Module 2 V4 Flutter Web verification

Executed 2026-12-02 on Linux Mint 22.3 using the owner-authorized disposable database and deterministic providers. The matrix is partial. This report records only observed outcomes.

## Environment and execution

Flutter 3.35.7, Dart 3.9.2 and Brave were used. The Flutter Web development compiler served the application in 19.2 seconds. Four cached library paths previously flagged as missing did not block this web build. No package was restored, and start and end hashes of both pubspec files matched.

Actual commands, from their relevant working directories:

```bash
# Flutter app directory
CHROME_EXECUTABLE=/usr/bin/brave-browser /home/tony/development/flutter/bin/flutter run \
  --no-pub -d web-server --web-hostname 127.0.0.1 --web-port 15173 \
  --dart-define=ASSISTANT_BASE_URL=http://127.0.0.1:18040
# backend directory, with a private V4 runtime directory
env -i PATH=/usr/bin:/bin LANG=C.UTF-8 PYTHONPATH=. PYTHONDONTWRITEBYTECODE=1 \
  .venv/bin/python /tmp/fv_v4_backend_self.py "$V4_RUNTIME_DIR"
# Browser profile isolated under the V4 runtime directory
brave-browser --headless=new --no-first-run --disable-background-networking \
  --remote-debugging-address=127.0.0.1 --remote-debugging-port=19240 \
  --user-data-dir="$V4_RUNTIME_DIR/brave" about:blank
node /tmp/fv_v4_cdp.mjs '<browser interaction sequence>'
# Flutter app directory
/home/tony/development/flutter/bin/flutter test --no-pub \
  test/profile_on_device_card_test.dart test/user_profile_repository_test.dart
/home/tony/development/flutter/bin/flutter test --no-pub --reporter expanded \
  test/user_profile_repository_test.dart
```

The temporary backend verified exact loopback database identity, owner and role `fansivibe`, revision 0041 and no history table. The same runner checked a table-content snapshot before seeding and after cleanup. The backend served on 127.0.0.1:18040 and allowed the Flutter origin at 127.0.0.1:15173. It used test mode, dotenv disabled, history off, reasoning and legacy LLM enrichment off, fake media, weather/try-on off, and disabled live vision and MediaPipe. The runner swapped in existing deterministic appearance/garment port stubs at the route constructor, adding typed Hair/Beard and Skin/Body observations in test memory. Python outbound sockets were blocked in the backend, and real authentication, routes, SQL repositories and commits were retained. The reviewed fixture bytes came from the V3B procedural drawings. The 17 unapproved JPEGs were excluded. Uvicorn startup and real application traffic succeeded. Dedicated health endpoints were not called in this V4 execution.

## Browser and HTTP matrix

| Area | Observed | Pending |
|---|---|---|
| EXT-06 real HTTP | Email sign-in three times, logout twice, session restored after reload, authenticated profile reads, nine successful PATCHes, body and face uploads, owner run polling and review writes. Real SQL audit confirmed stored fields. | Explicit attribute-actions, sanitized bearer header and complete payload capture, stale version and failure-state matrix, independent auth response projection comparison in the browser. |
| EXT-03 Initial Scan | Guest entry → style choice → gallery → preview → submit → result. `POST /v1/analysis/outfit/ephemeral` returned 200. Temporary Navy/Tops/Oval result and account gating were visible. Guest preview did not become B's profile. | Authenticated onboarding Initial Scan, complete follow-on navigation and guest selected-recommendation Save. |
| EXT-03/11 Hairstyle | Browser gallery captured three synthetic slots, consented and submitted. Three authenticated hairstyle POSTs returned 202, polls returned 200, and recommendation and review screens rendered. Facial-profile GETs returned 200. | Profile-only Hairstyle completion, stale evidence and explicit clear/correction protection in the browser. |
| EXT-03 Beard and Grooming | Beard selector and applicable saved Oval banner were visible. Chose Stubble, Medium and Black. Shared grooming endpoint returned 202, then run GET 200 and recommendation screen appeared. General Grooming selector was inspected, but an independent successful General Grooming submission was not established. | General Grooming payload and processing completion, guest Save gating and replay. A Hairstyle Save action was attempted but the access log and final counts show zero saves. |
| EXT-08 session and cache | Owner A → logout → guest Initial Scan → owner B → logout → A → full browser reload. B showed Square and empty goals, A showed Oval, Curly, Average and the completed goal. SQL audit confirmed B version 0 with zero runs, evidence writes or saved looks. | Browser delay/race, network failure, explicit retry and failed draft behavior. These boundaries were tested separately at repository level where covered. |
| EXT-10 preferences and goals | Created a Hair goal, completed it, verified it after re-login and reload, reopened and removed it after confirmation. Saved fractional budget 120.25 and preserved the seeded legacy note. | Multiple goals, optional field clear, validation/clear through UI, weather, timezone, all preferences and concurrent changes. |
| EXT-12 Hair and Beard | Set manual hair length to Short. Review showed current vs estimated values, limits and unknown confidence. Accepted Curly only. Brown hair and No beard remained unselected. SQL confirmed accepted evidence. | All remaining manual fields, correction, beard removal, stale/expired/foreign review and failed draft paths in the browser. |
| EXT-13 Skin and Body | Saved 175 cm height, 80 cm waist and 100 cm hip. Body dialog gallery and Replace photo controls worked, POST returned 202 and poll 200. UI said profile unchanged. Selectively accepted Average, kept Triangle unselected, and SQL verified original accepted evidence. Analysis history and detail displayed Body appearance and a typed run observation with unknown confidence and deterministic provenance. | Remaining manual fields and context sizes/fits, dependent ratio clear, insufficient-evidence browser state, manual correction and cross-owner detail/review rejection. |
| Cross-module usage | Home, Wardrobe, learning, events and saved-look API reads executed during navigation. Profile displayed accepted body type and Beard showed saved-face reuse. | Dedicated Discovery, AI Stylist, Wardrobe workflows and ranking/eligibility attribution. |

**HTTP totals:** 158 backend access-log entries, including 27 CORS preflights and 131 application requests. Repeated hydration requests were included as traffic counts only. Main statuses were three login POST 200s, two logout POST 204s, 18 profile GET 200s, nine profile PATCH 200s, six facial-profile GET 200s, six run-detail GET 200s, two run-list GET 200s, one guest scan POST 200, three Hairstyle POST 202s, one Beard POST 202 and one Body POST 202. Home's Today Look returned 404 eleven times and 401 once around logout. Wardrobe Insight returned 204 seventeen times. These observations alone do not establish defects. No browser-driven attribute-action POST, saved-look POST, or 409 was captured.

Before cleanup, owner A was at version 16 with five owner runs and zero saved looks. The two seeded legacy notes remained intact. SQL verified A's accepted evidence markers, Short hair length, three measurements, budget 120.25 and unset body shape. B remained at version zero, with Square, budget zero and no accepted evidence or owner runs.

## Layout and independent tests

Profile rendered in Brave at 800 × 600, 390 × 844 and 1200 × 850. Screenshots captured the top Profile area with synthetic display information only. Local filenames are `/tmp/fv-v4-profile-800.png`, `/tmp/fv-v4-profile-390.png` and `/tmp/fv-v4-profile-1200.png`. The browser evidence is limited to the captured state. CURRENT STATE versus 30-DAY OVERVIEW, increased text scale and exhaustive overflow, scrolling, focus and accessibility coverage remain pending. The native camera was unavailable in the headless browser, and gallery upload was used.

- Repository suite **14 passed**, counted once from the standalone completed run. Covered stale and late response protection, cache fallback, account isolation, and zero/explicit-clear budget semantics with deterministic dependencies.
- On-device layout suite **2 failures observed**. At 800 × 600 the finder threw `Bad state: No element` at the size read. At 390 × 844 the harness hit its unhandled Flutter error-hook assertion. The combined invocation stalled after recording both failures and was interrupted. Its shutdown emitted a temporary-file finalization error. These are widget-test reproductions. They do not establish that the authenticated browser Profile overflows.

## Register, cleanup and V5

EXT-06 and EXT-08 are partially verified. Browser portions of EXT-03, EXT-10, EXT-11, EXT-12 and EXT-13 gained the coverage stated above. EXT-07 remains partially verified from V3B and EXT-04/05/09 remain gated. POL-01–20, APP-01–08 and QA-01 retain their dispositions.

Preserve DEF-01, DEF-02 and DEF-03. They were not reproduced in this V4 cycle. Prioritize verification of the missing widget target and Flutter error-hook teardown, then reproduce actual guest Save and General Grooming behavior before filing a new production defect. No new production defect was confirmed. Representative live appearance quality remains pending for V3C.

The temporary Brave, Flutter and backend processes stopped. Both owned accounts and their dependents were removed. Before/after table counts and content checksums matched. Final revision was 0041, history stayed disabled and the 0042 table remained absent. No residual synthetic records, migration, external AI call or production change. V3C, V5 and E5 were not started.
