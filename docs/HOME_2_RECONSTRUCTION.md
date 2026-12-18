# Unified Home · H05.6-R founder review · 16 December 2026

[H05.6-R1 corrections and evidence](#h056-r1-founder-review) supersede the earlier draft-only arrow and wardrobe routing below.

**Development candidate implemented. Hold activation.** [Original audit](HOME_2_FEATURE_PRESERVATION_AUDIT.md) records the pre-change comparison. This review covers the working tree, including previously uncommitted Home work. No migration, new API, weekly reflection store, learning purpose, dormant engine activation or other tab redesign.

## What the customer gets

| Zone | Legacy value and disposition | Unified experience |
|---|---|---|
| 1 Welcome | Recognition and Ask Stylist preserved | Scoped name or guest greeting, Profile and one editable intention. The assistant receives a draft with no automatic send. |
| 2 Daily value | Today's Look, View Look, Try, save and remove restored | One primary opportunity. An eligible wardrobe combination shows its real components and rationale. A higher priority leaves a compact View Look. Build, retry or review preferences if evidence is missing. |
| 2 Occasions | Upcoming occasion and Create an Event improved | Nearest available validated date, time and ID, direct event-specific builder, optional create on confirmed empty. Full list via Style an Event. |
| 3 Assistance | Build an Outfit, Scan My Outfit, Style an Event retained. What would you improve? consolidated into Scan | Find Hairstyle, Grooming and Explore Style use existing screens. No second Stylist or Discover workflow. |
| 3 Planning | Where are you heading? and Plan tomorrow restored | Occasion assistance, wardrobe search, example styling tips and dated event creation. Only the dated action carries tomorrow. No automatic calendar booking. |
| 4 Personal style | Build with your Wardrobe, add garment, Saved Looks, history, wardrobe insights restored | Presence and server totals where available, signed-in analysis route, recorded wardrobe insight with speculative missing-item tail omitted. Optional progressive question. |
| 4 Inspiration | Find outfit inspiration, Curated Looks, Trending Now and seasonal content restored as previews | Catalogue code opens that look. Regional signal-backed or cached trends lead to Discover. City layers and Fluid Wool are general bundled fallbacks. No personal claim. |
| 4 Saves | Transient curated hearts intentionally withheld | Daily snapshots and catalogue bookmarks have different identities. A verified catalogue-reference write, reread and delete contract is required before adding a Home heart. |
| 5 Progress | Style Journey, weekly recap and Style Streak reconciled | Expand Activity history for up to 12 weeks of styled days and signals by period/timezone, separate LearningSummary streak and Wardrobe wear recap. Scheduled check-ins keep their own streak. |
| 5 Progress | Style Score superseded | No appearance grade. Preserve goals, preparation and undo, routines, challenges, maintenance, actions, voluntary outcomes, milestones, weekly review, roadmap and next actions. |

## Reuse and boundaries

The existing five-tab /home branch selects HomeScreen by default. AppConfig.adaptiveHomeEnabled requires FANSIVIBE_HOME_2=true, a non-production configuration and a non-release VM. The developer prototype stays separate. HomeFoundationScreen composes existing context, questions, knowledge, learning and progress ports. The router binds TodayLookRepository, Saved Looks, Wardrobe, Events, Discover, trends, Style Journey and Learning Summary. No provider calls in widgets.

Daily eligibility requires current profile evidence, wardrobe-derived provenance, unique exact selected/component IDs, sufficient matching/total counts and compatible constraints. Unverifiable exclusions suppress the claim. Ownership relies on the authenticated server response. The exact typed handoff carries the auth epoch and known save identity. Saved status checks daily snapshots by selected set plus recommendation reference or title fallback, bounded at 50 pages of 100. Incomplete coverage leaves status unknown. In-flight guards, idempotent retries, reread, deletion by saved row ID and refresh on return protect continuity. Auth changes invalidate prior generations.

Explicit intention and session choices precede urgent events (through local tomorrow), ranked active goals and daily dressing. Softer interests and editorial material fill remaining space. A later event can lead without a stronger priority. Events use up to three pages of 20, flag incomplete coverage and preserve raw event identity. Builder chips support a limited vocabulary. Verify unusual types separately before promising preselection. Historical windows and bounded backend reads cannot establish unlimited completeness. Existing SQL list defaults include 500 for several progress resources and 1,000 check-ins. High-volume reconciliation remains a release check.

## Acceptance evidence

W = Flutter widget/router test with controlled data. C = controller/domain tests. H = external loopback HTTP with isolated PostgreSQL. B = backend tests. I = code inspection. These layers do not establish native acceptance. Route checks prove navigation, with downstream execution only where stated.

| ID | Result and evidence |
|---|---|
| A01 | H J01/J15 and W — flagged shell mounts foundation at /home. |
| A02 | W home_foundation and first-time route suites — default builder and legacy flows retained. |
| A03 | H home_daily_http and B M9 — seeded wardrobe produces a daily combination. |
| A04 | W reconstruction — View Look pieces and Try This Look retain exact object and save ID. |
| A05 | H daily — persist, fresh read and remove. W sheet and duplicate controls. |
| A06 | W S02 and B M9 — no invented owned outfit when empty. |
| A07 | W — /stylist/build-outfit. |
| A08 | W — /stylist/scan-outfit. Camera permission still needs device testing. |
| A09 | W — /stylist/hairstyle. |
| A10 | W — /stylist/grooming. |
| A11 | W foundation and I assistant binding — editable draft, no auto-send. |
| A12 | W — /stylist/events and /stylist/events/add. |
| A13 | W S06 and C context — recorded event ID/title into builder, secondary daily access. |
| A14 | W S02 — tomorrow reaches dated creation. Wardrobe assistance remains occasion-only. |
| A15 | W/C — owner reset, presence and builder access. H J12 checks isolation of progress. |
| A16 | W saved destination and I server total. H daily proves snapshot lifecycle. |
| A17 | W — /stylist/analysis-history. |
| A18 | W wardrobe fixtures and wardrobe_insight tests, I getInsight binding. Live insight copy remains unverified. |
| A19 | W S04 — exact catalogue ID reaches detail. Live catalogue population unverified. |
| A20 | W S16 and I — public seasonal fallback and signal/region/cache checks. Live trend inventory unverified. |
| A21 | I — no unsupported save affordance on previews. |
| A22 | C context and H J10 — explicit intention wins. |
| A23 | C behavioural and H J13 — opt-out keeps explicit goals. |
| A24 | H J02/J10/J11 — persistent goals, ordering and replay. |
| A25 | H J03 — task completion and undo. |
| A26 | H J05 and C routines — schedule, check-in, correction, pause/resume and streak rules. |
| A27 | H J04/J06 — wardrobe challenge and linked maintenance lifecycle. |
| A28 | H J03/J07 — execution and optional adjusted outcome separate. |
| A29 | H J08/J09 and B unified — weekly metrics, UTC fallback and milestones. Bounded coverage applies. |
| A30 | W expansion, B SJ1/M10b and I — recent weekly activity separate from routine streak. |
| A31 | W/C S15 and H J12 — owner replacement and cross-owner denial. |
| A32 | C delayed response, W auth expiry and H J14 deletion — stale results rejected. |
| A33 | W S13/S16 — independent assistance, seasonal fallback and recovery. |
| A34 | W — 320, 360, 390 and 430 logical pixels with long name, scrolling and history. |
| A35 | W — same widths at 165%, guest keyboard test separately. Native assistive technology pending. |
| A36 | W default, H flagged development, I production/release guard. No release binary exercised. |

## Scenario results

| Customer | Observed layer and result |
|---|---|
| S01 Guest | W general edit, keyboard and public exploration, private data withheld. |
| S02 New | W empty look and dated creation, H J01 empty progress. |
| S03 Partial | C context, sufficiency and optional question guards. |
| S04 Explorer | W exact catalogue handoff, C qualified interest and dismissal. |
| S05 Wardrobe | W daily sheet and history, H real daily persistence. |
| S06 Occasion | W event leads while look stays accessible. |
| S07 Multiple goals | C ranked priority and H J10 remaining goals. |
| S08 Hairstyle | C unfinished preparation wins, H J03 complete and undo. |
| S09 Habit | H J05 scheduled check-in correction. |
| S10 Maintenance | H J06 linked activity and withdrawal. |
| S11 Returned | H J02/J03/J07 remount, optional outcome and next action. No forced reflection. |
| S12 Learning off | C behavioural and H J13 explicit work retained. |
| S13 Dependency failure | W unavailable profile leaves assistance usable. |
| S14 Stale evidence | C freshness and revision guards, I preference review path. |
| S15 Switch | C late reads and duplicate mutation protection, H J12 isolation. |
| S16 Offline | W injected failure, fallback and retry. Physical airplane mode pending. |

## Regression reconciliation and commands

The initial focused run reproduced 112 passes and 16 failures. All 16 were obsolete expectations after tracing the rendered controls. No one of these failures established a persistence outage.

- first_time_home_route_decision — newly registered, guest and subsequent visits expected obsolete profile/score presentation. Check the actual first-time shell and absence of fabricated scores. Returning login expected the old Quick Actions heading. Check usable actions.
- home_save_persistence — save/remove, navigation return, reload, restart, rapid taps, failed mutation, expiry, account switch and Profile consistency each selected retired inline heart/bookmark controls. Open View Look and exercise its real action, retaining repository state, failure and isolation assertions.
- home_vibe_recommendation — badge, empty state and changed vibe used obsolete copy or selectors. Verify supported provenance, empty fallback and changed returned look.
- Wider run initially had 26 failures. Reconciled collapsed Profile activity and Stylist tools, duplicate selectors, current greeting/wardrobe labels, tablet cap, sheet details and no-result versus retry behavior. The initial live runs also exposed fixture errors (missing define and invalid shoes category). Corrected invocation and footwear fixture. No known failures or reported skips in the final selected suites. Flutter widget HTTP 400 diagnostics come from test networking and provide no service evidence. Two pre-existing backend EOF whitespace warnings remain outside this change.

From newproject/flutter_application_1 in Bash, the combined run passed 776, including the 27 reconstruction tests. Capture rerun is a subset. External HTTP passed two additional tests including J01–J15. Scoped analysis was clean. Backend passed 261 with 43 warnings. These are selected suites only.

```bash
flutter test --no-pub -r expanded $(ls test/{first_time_home*,home*,daily_outfit*,today_look*,sj2_style_journey_history*,*profile*,learning*,event*,wardrobe*,saved*,router*,auth*}test.dart | grep -v 'http_test' | sort -u)
flutter test --no-pub --dart-define=HOME_CAPTURE=true -r expanded test/home_reconstruction_test.dart
dart analyze lib/features/home lib/app/router/{app_router,home_foundation_binding}.dart lib/features/home/presentation/{home_daily_controller,widgets/home_daily_value,widgets/look_details}.dart test/{home_daily_http,home_reconstruction,home_save_persistence,home_vibe_recommendation,first_time_home_route_decision}_test.dart test/{wardrobe_insight,wardrobe_wear_summary,learning_summary,profile_on_device_card,profile_established_user,auth_data_boundary,auth_identity_consistency,auth_pipeline,today_look_screens}_test.dart test/home_destination_helpers.dart test/home_style_progress_h05_5_test.dart
flutter test --no-pub --dart-define=FANSIVIBE_HOME_2=true --dart-define=H05_5F_LIVE_HTTP=true --dart-define=ASSISTANT_BASE_URL=http://127.0.0.1:18080 -r expanded --concurrency=1 test/home_style_progress_e2e_http_test.dart test/home_daily_http_test.dart
flutter build apk --debug --no-pub --dart-define=FANSIVIBE_HOME_2=true
# From backend with guarded local test configuration
.venv/bin/python -m pytest -q tests/test_{style_progress_api,style_progress_postgresql,style_routines_api,style_routines_postgresql,style_challenges_actions_outcomes,style_challenges_actions_outcomes_postgresql,style_unified_progress,structured_goals,update_preferences,users_api,db_safety,learning_controls,auth_api,auth_unit,profile_write_concurrency,m9_today_look_api,m10b_learning_summary,sj1_style_journey_history}.py
```

External runs used a loopback Uvicorn service, protected isolated configuration and verified fansivibe_test on 127.0.0.1 port 55432. Revision 0045 and zero users before and after. Restored the originally stopped container. No shared service testing.

## Changed files for this package

Relative to newproject/flutter_application_1. Brace groups enumerate individual files.

- lib/app/router/{app_router,home_foundation_binding}.dart — buildAppRoutes, buildHomeFoundation and navigateFromHome.
- lib/features/home/data/today_look_models.dart and domain/{home_customer_context,home_experience}.dart under the same feature — DailyLookHandoff, event sorting, HomeAction and dailyPrimary.
- lib/features/home/presentation/{daily_outfit_screen,home_screen,home_foundation_screen,home_experience_controller,home_daily_controller}.dart — exact continuation, shared sheet, HomeFoundationScreen, HomeExperienceController and HomeDailyController with HomeDailySources.
- lib/features/home/presentation/widgets/{daily_planning_actions,home_daily_value,look_details}.dart — DailyPlanningActions, DailyValue, HomeInspiration, HomeActivity and LookDetails.
- test/{home_daily_http,home_reconstruction,home_style_progress_h05_5,first_time_home_route_decision,home_save_persistence,home_vibe_recommendation,today_look_screens,auth_data_boundary,auth_identity_consistency,auth_pipeline,learning_summary,profile_established_user,profile_on_device_card,wardrobe_insight,wardrobe_wear_summary}_test.dart and test/home_destination_helpers.dart.
- lib/features/home/README.md, root CURRENT_STATE.md and DECISIONS.md, this review and the four captures below.

## Visual and activation review

Flutter widget renders of the mounted shell with controlled fixtures, bundled fonts and test imagery. These are independent of the HTTP tests. [Guest](validation/H05_6_R/home-guest.png) · [Wardrobe](validation/H05_6_R/home-wardrobe.png) · [Look details](validation/H05_6_R/home-details.png) · [Occasion](validation/H05_6_R/home-event.png).

Android debug APK compiled. adb devices listed no target, so installation, runtime, system back and camera remain open. iOS independently requires macOS/Xcode, signing as needed, simulator and authorized device checks including swipe-back. Verify both platforms with safe areas, keyboards, long translations, touch targets, TalkBack/VoiceOver, failed images, actual network loss, live catalogue and trend links, save across restart, unusual occasion types and owner changes. Widget coverage is partial for these checks.

**Hold default activation.** Require founder visual and functional acceptance, both native results, release configuration review and explicit activation authority. Then replace the development-only AppConfig.adaptiveHomeEnabled expression with a default-true compile-time FANSIVIBE_HOME_2 switch for approved builds. Keep the existing router branch, HomeScreen fallback, tab state, auth rules and route names. Reverse the default-route test and explicitly test false, production and release configurations before shipping. Ordinary customers would need no flag. Today omit the define or rebuild false. After any approved flip rebuild false or redistribute the prior approved binary. There is no remote switch or database rollback.

## H05.6-R1 founder review

**Hold activation.** The original mounted test reproduced the defect. Home sent intentionAction → HomeStylistHandoff → initialDraft. AssistantScreen only submitted initialQuery, leaving the arrow with no HTTP request. The focused pre-change run passed 42 tests including that obsolete expectation.

The corrected arrow and keyboard Send create an explicit, single-use StylistRequest, open /assistant and submit after initialization for the matching authenticated epoch. Home guards double taps. Rebuilds cannot claim the same request twice. There is no persisted command to replay. Drafts still wait for Send. Empty input opens Assistant. Typed guest requests require sign-in and are never replayed across sessions. A network failure offers Retry request and Edit request. Retry is explicit and can create another HTTP attempt. No guarantee of server deduplication after a lost response.

AssistantClient sends the exact text, task and optional session occasion with the session bearer. The existing FastAPI chat handler requires valid auth for this path and discards any client profile. It uses authoritative profile, learning controls and relevant repositories. The client parses AssistantReply, cards and OutfitIntelligence into the existing conversation. Upgrade the backend before distributing a flagged build. An older backend may ignore optional task fields.

**Evidence limits.** Real rules ran for chat, hairstyle and owned outfits. No external provider inference was exercised. Existing ContextBuilder and Module 04 evaluation contracts were inspected. Internal evaluation consumers, K8–K14 and SharedDecisionSession remain dormant. No claim of cutting feasibility, body fit, exact aesthetic match, maintenance feasibility or full practical assessment. The catalogue result in the isolated database was empty. Successful general assembly used the actual compatibility algorithm over controlled repository products. The catalogue path accepts an INR ceiling. Unsupported spending bounds and unverified exclusions suppress automatic selection. A preference or future event alone does not select today's occasion.

[Quick Assistance render](validation/H05_6_R/home-assistance.png) uses a 390 logical pixel Flutter shell with controlled fixtures. The six existing buttons precede the new full-width action and planning shortcuts. Android debug compilation and widget renders do not verify device behavior.

| ID | Evidence and result |
|---|---|
| A01 | Widget and live HTTP retained the original string, including outer spaces. |
| A02 | Mounted Home arrow opened AssistantScreen. |
| A03 | Live authenticated POST reached /v1/assistant/chat. Endpoint test rejected a guest downgrade. |
| A04 | Live reply rendered in the conversation. Mock 503 exposed recovery controls. |
| A05 | Widget opened empty entry with no command or initial query. |
| A06 | Two taps produced one serialized HTTP request. Reclaiming the command failed. |
| A07 | Mock 503 then 200 verified identical retry payload and two conversation messages. |
| A08 | Mounted missing-context hairstyle opened /stylist/hairstyle. |
| A09 | Face-only widget offered a limited suggestion or guided path. Missing shape uses guided capture. |
| A10 | Direct handoff widget and live server hairstyle cards. Only face-shape ideas and supported style inputs. |
| A11 | Unconfirmed face withheld in backend test. No numeric hair score or cut feasibility claim. |
| A12 | No style direction opened /stylist/build-outfit. |
| A13 | Widget asked only occasion and sent office without persisting a profile answer. |
| A14 | Session occasion plus style opened direct assistance. Real catalogue assembler with controlled products preserved look and component IDs. Live catalogue returned the availability message. |
| A15 | Widget and backend guards withheld unverifiable exclusions. Budget tests covered INR ceilings and unsupported currency. |
| A16 | Hair and outfit use separate HomeTaskSufficiency signals. A wardrobe is optional for general assembly. |
| A17 | Widget render shows Build with Your Wardrobe beneath the six buttons. |
| A18 | Both wardrobe actions open Assistant. Typed wardrobe intent uses GenerateOutfit through the canonical tool. |
| A19 | Live selected IDs and card component IDs matched seeded owner records. |
| A20 | Empty widget opened garment entry. Empty API returned the empty card. |
| A21 | One recorded top returned incomplete wardrobe, with no invented combination. |
| A22 | Mounted regression exercised Scan, Events, Grooming and Discover destinations. |
| A23 | Delayed HTTP response discarded after session replacement. Existing auth regressions retained. |
| A24 | Live learning disable acknowledged before explicit hairstyle, general and owned outfit requests. |
| A25 | Mounted 320, 360, 390 and 430 logical pixel cases passed. |
| A26 | Widget 165% text with simulated top and bottom insets passed. Native checks pending. |
| A27 | Source inspection confirmed one Assistant screen, service, endpoint and existing recommendation tools. |
| A28 | Combined Flutter regressions, backend progress tests and live J01–J15 retained. |

### R1 file map

Under newproject/flutter_application_1/lib, shared/stylist_request.dart defines StylistRequest and StylistTask. app/router/{app_router,home_foundation_binding}.dart bind the command via buildAppRoutes and navigateFromHome. features/home/domain/{home_experience,home_task_sufficiency}.dart add HomeAction.request and HomeSufficiencyEvaluator.quickMode. features/home/presentation/home_foundation_screen.dart wires _assist and _Assistance. features/assistant/{presentation/assistant_screen,domain/assistant_service,data/assistant_client,data/models}.dart implement the one-shot handoff, sendRequested, retry, transport and typed IDs.

Backend changes are app/main.py (assistant_chat), app/application/assistant.py (home_outfit_guard, hairstyle_ideas, general_outfit) and app/models/schemas.py (AssistantRequest, SuggestionCard). Tests are backend/tests/{test_home_stylist,test_assistant_outfit_canonical_delegation}.py and Flutter test/{home_foundation,home_reconstruction,home_daily_http,assistant_screen,guest_assistant,outfit_generation_e2e,outfit_guidance}_test.dart. Documentation includes this review and render, Home README, backend README and CURRENT_STATE.md.

The initial wider run exposed retired floating buttons, candidate tabs, collapsed component details, renamed save and Dream Outfit controls. Tests now exercise the mounted controls and retain the underlying navigation, score, role, swap and persistence assertions. Backend reason wording now checks the existing “Requested occasion” statement. No production changes to these destinations.

### R1 verification commands

From newproject/flutter_application_1, with the HTTP server on loopback for the opt-in run only. The final selected regression run passed 1,226 tests. The 48 capture-run tests are a subset. The backend run passed 418 with 43 warnings. The opt-in suite separately exercises two Flutter tests against local Uvicorn and isolated PostgreSQL, with LLM disabled. An intermediate run reported pending socket timers after successful assertions. Mounted test clients now close explicitly.

```bash
flutter test --no-pub -r expanded $(ls test/{first_time_home*,home*,daily_outfit*,today_look*,sj2_style_journey_history*,*profile*,learning*,event*,wardrobe*,saved*,router*,auth*,*assistant*,hairstyle*,outfit*}test.dart | grep -v 'http_test' | sort -u)
flutter test --no-pub -r expanded --dart-define=HOME_CAPTURE=true test/home_{reconstruction,foundation}_test.dart
dart analyze lib/features/home lib/features/assistant lib/shared/stylist_request.dart lib/app/router/{app_router,home_foundation_binding}.dart test/{assistant_screen,guest_assistant,outfit_generation_e2e,outfit_guidance,home_daily_http,home_reconstruction,home_foundation}_test.dart
flutter test --no-pub --dart-define=FANSIVIBE_HOME_2=true --dart-define=H05_5F_LIVE_HTTP=true --dart-define=ASSISTANT_BASE_URL=http://127.0.0.1:18080 -r expanded --concurrency=1 test/home_style_progress_e2e_http_test.dart test/home_daily_http_test.dart
adb devices
flutter build apk --debug --no-pub --dart-define=FANSIVIBE_HOME_2=true
# From backend after isolated target and revision checks
FANSIVIBE_DISABLE_LLM=1 .venv/bin/python -m pytest -q tests/test_home_stylist.py tests/test_assistant*.py tests/test_authenticated_assistant_authority.py tests/test_complete_looks.py tests/test_m13_outfits_api.py tests/test_{style_progress_api,style_progress_postgresql,style_routines_api,style_routines_postgresql,style_challenges_actions_outcomes,style_challenges_actions_outcomes_postgresql,style_unified_progress,structured_goals,update_preferences,users_api,db_safety,learning_controls,auth_api,auth_unit,profile_write_concurrency,m9_today_look_api,m10b_learning_summary,sj1_style_journey_history}.py
```

Final external rerun passed both tests, including the mounted send and response, with no pending timer failure. Scoped Dart analysis was clean. No reported skips or failures in the final selected runs. The isolated database remained at revision 0045, with zero users after cleanup. The container returned to its original stopped state. No Android target was listed. The debug APK compiled. Independent iOS verification needs macOS and Xcode.
