# Home 2.0 feature preservation audit

16 December 2026 · Founder review · H05.6 paused

**Recommendation — retain Adaptive Home and restore daily dressing as a first-class task before rollout.** A returning customer can currently go from Home to a specific wardrobe outfit, inspect the pieces and save it. On the flagged screen the customer may instead have to discover that a Trending spotlight opens Daily Outfit. The new progress workspace does not solve that problem.

## 1. What is mounted today

This review follows the working tree, including existing uncommitted work. Paths below are relative to [Flutter lib](../newproject/flutter_application_1/lib/) unless marked backend. Accessibility here means a rendered control, callback, registered route and destination implementation were traced in source. No device or live-service acceptance is implied.

[AppConfig](../newproject/flutter_application_1/lib/core/config/app_config.dart#L36) and [the router](../newproject/flutter_application_1/lib/app/router/app_router.dart#L244) select one builder for the same /home shell branch. Default, production-configured and release builds use HomeScreen. Only a non-production, non-release build with FANSIVIBE_HOME_2=true selects buildHomeFoundation. The standalone prototype, injection-only widgets and unused mock cards are excluded. Explicit guests can browse the shell under auth_guard.dart. A route being browsable does not authorize account operations.

### Legacy inventory

- [HomeScreen](../newproject/flutter_application_1/lib/features/home/presentation/home_screen.dart#L850) resolves guest, onboarding handoff and local history fast paths, then ambiguous sessions through account learning evidence. It has neutral loading, blocked/retry and a summary-failure shell when there is no local history. A base score alone is not proof of activity.
- [FirstTimeHomeScreen](../newproject/flutter_application_1/lib/features/home/presentation/first_time_home_screen.dart#L154) shows the first-time header, editorial Today's Look opening a sheet with pieces, rationale, styling and another example, four quick actions, garment add or guest wardrobe, inspiration, signed-in preferences, and daily planning. Guests get daily-look sign-in information, style ideas and Analyze My Style. A second vibe-oriented look with Try/Change appears for signed-in users or guests with a vibe. Discovery tiles repeat scan, hairstyle and wardrobe. Routes include dailyOutfit, vibeSelect, cameraPermission, wardrobeAddItem, profilePreferences and the destinations below. The example is bundled content.
- [Established body](../newproject/flutter_application_1/lib/features/home/presentation/home_screen.dart#L973) has pull-to-refresh, brand, Profile, greeting, daily hero and details, four shortcuts, upcoming occasion, wardrobe action, inspiration, planner, recap link, score, insight, curated grid, trends, weekly history and streak. It listens for session, saved-look, event, wardrobe, vibe and weather-location changes. Loading, retry, empty and hidden states vary by source. The trend-guidance sheet requires injected service **and** repository. The normal router does not supply both.
- [Daily Outfit](../newproject/flutter_application_1/lib/features/home/presentation/daily_outfit_screen.dart#L250) is a separate child route. It can fetch, refine by occasion, swap a selected piece, regenerate, log wear, save, collect post-save feedback and open a labelled test try-on. Guest, unavailable and failure states differ. The legacy Try action passes only occasion and can rederive a different look. No exact snapshot continuity is proven.

## 2. What flagged Home actually provides

[Screen](../newproject/flutter_application_1/lib/features/home/presentation/home_foundation_screen.dart#L107) · [controller](../newproject/flutter_application_1/lib/features/home/presentation/home_experience_controller.dart#L1187) · [composition](../newproject/flutter_application_1/lib/app/router/home_foundation_binding.dart#L27)

1. Brand/Profile, greeting, progress shortcut, context tags and editable intention. Submit opens Assistant with an epoch-checked draft. Pull-to-refresh, return-to-Home refresh and session reset are wired.
2. One asset-backed hero with reason and destination. Selection checks intention, upcoming occasion, session occasion, goal, unfinished journey if supplied, confirmed style, saved resources, qualified opportunities/interests and fallback. The context adapter does not populate the unfinished-journey field. A generic asset cannot establish ownership or compatibility.
3. Reordered Quick Assistance for hairstyle, outfit, look check, occasion, grooming and discovery. The [navigation adapter](../newproject/flutter_application_1/lib/app/router/home_foundation_binding.dart#L519) switches branches for Profile, Discover and Wardrobe, pushes other named routes and sends extra context only to Assistant. Notifications have no route.
4. Personal Style Space has signed-in Saved Looks total, Wardrobe presence and Analysis history access without a unified history count. It supports resource retries. One optional question at a time covers style direction, maintenance effort or session occasion, with dismiss, applicable clear and save/error states. Profile writes require authorization and revision checks. Style Insights show qualified claim scope, explanation, optional destination and knowledge retry. Suggestion dismissal exists in the controller, but the mounted hero has no dismissal button.
5. Compact Style Progress and conditional follow-up links open a local [workspace](../newproject/flutter_application_1/lib/features/home/presentation/home_foundation_screen.dart#L521) sharing the controller. Preserve **Overview** roadmap, next action/dismissal, challenge opportunities and milestones, **Goals** creation, editing, prioritization, lifecycle and preparation completion/undo, **Habits** scheduled routines, maintenance links, time zones, check-ins/undo and streaks, and **Journey** challenges/actions history, date precision, optional outcomes, corrections/withdrawals, milestone history and this/last week review. Keep challenge acceptance, dismissal, steps and lifecycle controls wherever surfaced. Retain partial failures, retry safety, account isolation, unknown dates and UTC fallback notices. Weekly reflection persistence is unavailable.

## 3. Preservation matrix

Status describes the customer task from flagged Home. Relocated means a reachable equivalent under the stated conditions. Partial means a meaningful step, context or outcome is missing. No intentional retirement was assumed.

| Capability | Status | Evidence and decision |
|---|---|---|
| Today's Look and wardrobe personalization | Partial | Daily Outfit survives through path A below. Home has no TodayLook read, owned-piece hero, or daily empty/retry state. Restore direct access even when another hero wins. |
| View Look | Missing | Legacy hero or text opens the same look's detail sheet with components, reasons, Try, Save/Remove and Change Style. A generic destination or new fetch cannot replace it. |
| Build an Outfit | Preserved | Create Outfit → buildOutfit → BuildOutfitScreen. Direct entry is manual. |
| Scan My Outfit | Preserved | Look Check → scanOutfit. Keep an explicit scan label and existing permission flow. |
| Style an Event | Preserved | Occasion → events → EventListScreen. Event details can generate an outfit. |
| Ask Stylist | Improved | Intention arrow or keyboard submit → assistant → AssistantScreen.initialDraft. Editable, no automatic submission. Keep a visible Ask Stylist cue. |
| Upcoming occasions | Partial | Better filtering and bounded sorting, but the event hero can be displaced and Prepare occasion opens the list without ID. Legacy shows time/location when supplied and passes ID, title and type to the builder. |
| Create an Event | Relocated | Path B reaches AddEventScreen. Legacy empty-state shortcut disappears. |
| Build with your Wardrobe | Partial | Path C retains build and item actions. Home loses the owned → build, empty → add, unknown → browse decision and the guest shortcut. |
| Find outfit inspiration | Preserved | Explore Style → discover. Search, filters, For You, Trending and Complete Looks remain available. |
| Where are you heading? | Partial | Optional session question can be preempted. Its outfit CTA drops the occasion. Path A permits actual refinement for an available look. Restore a deliberate planner entry. |
| Plan tomorrow | Partial | Path A can expose the planner after a successful look. No independent Home entry. Generic event creation loses tomorrow's local date. |
| What would you improve? | Preserved | Legacy button simply opens scanOutfit. Look Check has the same destination. One clearly labelled scan action suffices. |
| Weekly style recap | Relocated | Path C → expand Weekly style recap. Confirmed wear over seven calendar days differs from Style Progress weekly review. |
| Style Score | Relocated | Path D shows the learning value where summary is available. Explain the inputs. Do not promote it as an appearance rating. |
| AI Wardrobe Insights | Relocated | Path C shows the same derived title and insight when available. Home loses the Explore link. General knowledge insights have different evidence. |
| Curated Looks | Partial | Discover → For You retains browsing, but the four-item Home preview, editorial fallback and selection context disappear. Legacy taps passed no item ID to Discover. |
| Save actions | Partial | Saved Looks management survives and Daily Outfit can save. Home loses daily snapshot save/remove. Legacy curated hearts only toggle widget state. Durable curated saving was never established. |
| Trending Now and seasonal curations | Partial | Discover → Trending is reachable. Its editorial spotlight and discovery feed do not guarantee the two regional Home trends, cache label or seasonal fallback. |
| Style Journey | Partial | New Journey improves action/outcome history. No equivalent weekly learning chart, week delta, personal comparison, styled days and signals with refresh was found there. |
| Style Streak | Relocated | Path D retains the account styled-day streak. Habit streaks use scheduled check-ins and cannot substitute. |

### Destination checks

- **A — indirect daily route.** [Discover](../newproject/flutter_application_1/lib/features/discover/presentation/discover_screen.dart#L600) → Trending → non-guest Trending Now spotlight → dailyOutfit (/home/daily-outfit). Guests see an editorial sheet instead. [Refinement](../newproject/flutter_application_1/lib/features/home/presentation/daily_outfit_screen.dart#L1964) requires a compatible repository and rendered look. [DailyPlanningActions](../newproject/flutter_application_1/lib/features/home/presentation/widgets/daily_planning_actions.dart#L48) includes occasion choices, quick/casual or polished examples, tip and one-item-three-looks. Tomorrow uses local calendar arithmetic and passes a DateTime to eventAdd for signed-in users. Only the day is handed off. A style example is not a saved plan.
- **B — Events.** [Add controls](../newproject/flutter_application_1/lib/features/events/presentation/event_list_screen.dart#L104) open eventAdd. The created selection can pass ID/title/type to buildOutfit. Existing rows open eventDetails with edit and Generate Outfit. These are distinct from preselecting the Home event. The router consumes the builder map and eventAdd date.
- **C — Wardrobe.** Signed-in Personal Style Space → wardrobe or existing bottom tab → [item grid and actions](../newproject/flutter_application_1/lib/features/wardrobe/presentation/wardrobe_screen.dart#L623), Build an Outfit, photo import, first-piece details when populated, [weekly panel](../newproject/flutter_application_1/lib/features/wardrobe/presentation/wardrobe_week_panel.dart#L37), insight and wear summary. Recap loads on expansion, with retry and empty states. Null insight hides. Guest tab access remains separate from disabled Home resource rows.
- **D — Profile.** Header → profile → [summary-dependent branch](../newproject/flutter_application_1/lib/features/profile/presentation/profile_screen.dart#L539). Established profile uses Style Intelligence and milestones/streak, other layouts have score and conditional summary breakdown. Profile preferences are reachable there. Signed-in Personal Style Space → profileSavedLooks or analysisHistory opens the respective screen. Analysis history does not contain the legacy weekly chart.

## 4. Risks and priorities

The UX heuristics source review estimates **5/10 for preservation**. Two major failures cost two points each (primary daily task visibility and navigation continuity), and ambiguous save meaning costs one. This is a design judgement, not a customer metric or measured usability result.

- **Major (3)** Restore direct daily details and planner access independent of feed, look availability or question eligibility. Preserve event identity, occasion and date across navigation. Verify the chosen outfit before claiming continuity.
- **Major (3)** Resolve save identity and persistence before promising a saved look. A [curated heart](../newproject/flutter_application_1/lib/features/home/presentation/widgets/existing_user_home_widgets.dart#L1607) is ephemeral. Discover product bookmarks can use local IDs and telemetry. Neither proves an account Saved Look. Do not convert old likes into confirmed preferences.
- **Moderate (2)** Restore discoverability of wardrobe add/build, guest orientation, optional preference setup and weekly history. Preserve labelled editorial alternatives and stale indicators. Expose dismissal for inferred suggestions and verify it survives refresh as intended. Do not silently equate missing data with inactivity.
- **Decision required** Retain historical learning evidence in a clearly explained secondary view or explicitly approve retirement of the score chart. No new rating or aggregate progress percentage is proposed.

## 5. Reuse map

Keep feature contracts and router composition. Endpoint paths below share /v1. No new persistence is assumed.

| Source | Existing integration to reuse |
|---|---|
| Daily dressing | TodayLookRepositoryImpl and TodayLookRefinementRepository, TodayLookClient, FansiEditorialHero, details content and DailyOutfitScreen. GET/POST looks/today, POST looks/today/save. [Backend derivation](../backend/app/application/today.py#L410) loads owner wardrobe, event/type, profile and optional weather/storage context. No eligible combination can return no look. Client accepts more source labels than this wardrobe derivation proves. |
| Saves | SavedLooksRepository list/delete at looks/saved and looks/saved/{id}, snapshot matching, in-flight guard, idempotency key and saved-change notifications. Verify failure, pagination and retries before reuse. |
| Wardrobe and events | WardrobeRepository items/insight, WardrobeClient wardrobe/wears and wear-summary, WardrobeWeekPanel. EventsRepository events, event CRUD and events/{id}/outfit. Legacy checks five events, flagged context reads up to three pages of 20 with partial coverage. Reuse one event source. |
| Inspiration | DiscoverRepository looks/for-you, HomeVibeMapping editorial presets, ExistingUserCuratedForYou, TrendingRepository trending, ExistingUserTrending and Discover's distinct discovery/trending. TrendIntelligenceService is optional. Do not activate it. |
| Historical evidence | LearningSummaryRepository learning/summary, StyleJourneyRepository learning/journey/history, BackendStyleScoreCard, BackendStyleStreakCard and ExistingUserStyleJourney. [Learning calculation](../backend/app/application/learning.py#L89) starts at 60 plus up to 20 wardrobe points and 20 saved points (two per save). Empty accounts can score 60. Streak uses recorded styled days. Neither measures attractiveness. |
| Adaptive context | AuthSession, scoped LocalStorage, ReadOnlyHomeRepository, UserProfileRepository users/me, PreferenceSuggestionRepository users/me/preference-suggestions and learning controls, KnowledgeRepository knowledge/looks. Preserve authority, freshness, hard constraints, sufficiency, evidence qualification, explicit intent priority, dismissal and reset cutoffs. No raw interaction read or verified personal compatibility is assumed. |
| Progress | StyleProgressClient, AdaptiveHomeStyleProgressPort, AdaptiveHomeChallengesAndOutcomesPort and [style-progress router](../backend/app/api/routers/style_progress.py). Keep goals/tasks, routines/check-ins, challenges, actions/outcomes, journey, unified and weekly-review contracts with version checks, ownership, idempotency and stale-response rejection. |

## 6. Proposed five-zone light Home

| Zone | Customer experience |
|---|---|
| 1 · Welcome and intention | Brand, Profile, greeting, compact progress entry, relevant context and one Ask Stylist field. Forward only an editable authorized draft. Keep chat, answers and follow-up in Assistant. |
| 2 · Adaptive hero | One primary action. Explicit task first, then relevant occasion or goal. Otherwise prefer a verified daily look when available. Keep Today's Look / View Look directly accessible when displaced. Show owned components, source and reasons in details with Try, Change and confirmed Save/Remove. On failure offer retry. On no match offer build/add and labelled editorial inspiration. |
| 3 · Quick Assistance | Keep six destinations with clear Build, Scan, Events, Hair, Grooming and Explore labels. Add one compact planning entry for today/tomorrow, not a second scan or conversation. Surface Create or Plan for the selected event only once. |
| 4 · Personal Style Space | Saved Looks, adaptive wardrobe action, Analysis history, one optional question and a grounded insight when available. Rotate one small curated or seasonal/trend preview into the existing Explore path. Keep feeds, filtering and full browsing in Discover. Show an exact-item action only if the destination can resolve it. |
| 5 · Style Progress | One verified next action and compact summary open the full four-section workspace. Link confirmed wear to Wardrobe and distinguish weekly activity history from the new review. Keep explained collection points and styled-day streak secondary. |

**Adaptation examples.** New or guest customers see editorial examples, easy add/browse and optional session guidance without account claims. Returning customers see a verified daily outfit or an available saved reference and a clear resume action. Exploring customers get general discovery or authorized, dismissible interests below explicit choices. Goal-oriented customers see the active target, dated preparation or next task with direct progress access. Established customers see owned pieces, relevant events, confirmed wear and milestones when supported. These are overlapping situations. A current request takes precedence, hard constraints still apply, and opt-out removes inferred ranking. Never infer a goal from a view.

## 7. Android and iOS acceptance implications

Keep the existing five-tab shell, Digital Atelier light tokens, responsive wraps, safe areas and approximately 65% visual / 35% content on recommendation cards. Put details in scrollable sheets. Test narrow phones, tablets, large text, long names, missing images, contrast, keyboard avoidance and focus restoration. Label image actions, source, save state and retry for screen readers.

- Android — check system and predictive Back through keyboard, sheet, pushed screen and shell, TalkBack order, 48 dp targets, permission denial and activity restoration.
- iOS — independently check edge swipe, sheet dismissal, home indicator, Dynamic Type, VoiceOver order, 44 pt targets and camera/photo permission recovery. Confirm local tomorrow across midnight and clock changes on both platforms.

## 8. Approval and acceptance plan

1. **Founder gate now.** Approve the five-zone mapping, direct daily/planning priority, treatment of historical points/chart and whether curated items need durable account saves. If no supported item identity exists, omit the save promise pending a separate contract decision.
2. **After approval only**, establish passing behavior-based tests against both builders. Exercise actual visible labels and sheets, inspect failures before changing assertions, and preserve production-off flag tests. Verify onboarding, guest, new, returning, exploring, goal and established states.
3. Restore the smallest Home-only entry points using existing contracts. Assert same look or explicit rederivation, save/remove across reload, offline retry, duplicate taps, no cross-account data, empty/unknown wardrobe, tomorrow prefill, event identity, partial event coverage and return navigation. No duplicate feeds or Stylist sessions.
4. Exercise consent disable/reset, recommendation provenance, hard constraints, stale responses, optional question dismissal and profile revisions. Re-run all Style Progress journeys including correction, undo, withdrawal, dates, week boundaries and unavailable counts. Compare wear, activity and routine records independently.
5. Require scoped format/analyze, green relevant widget and integration tests, isolated authorized service checks and separate Android/iOS walkthroughs before any rollout decision. Keep legacy default and rollback switch. Any new storage or activation requires separate approval.

**Validation on this checkout.** Ran Flutter test --no-pub with expanded reporting over first_time_home*test.dart and home_*test.dart excluding live E2E. **112 passed, 16 failed**. Failures were first_time_home_route_decision_test.dart (4, onboarding/Quick Actions text), home_save_persistence_test.dart (9, missing heart/tap targets), home_vibe_recommendation_test.dart (3, personalization and empty-state copy). These tests do not establish that the current sheet persists saves correctly or that persistence is broken. No flagged suite failures appeared in this run. No test expectations, Flutter code, services, schemas, flags or other tabs were changed. No live HTTP, migrations or native runs. Approval remains pending.
