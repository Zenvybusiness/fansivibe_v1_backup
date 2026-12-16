# H07 — Home Closure, Integration Contracts, and Development Freeze

**Status:** Approved & Frozen (17 December 2026)  
**Production Activation:** Disabled (`AppConfig.adaptiveHomeEnabled` defaults `false` and is forced `false` in production / `dart.vm.product` builds; legacy `HomeScreen` remains the active default).

---

## 1. Entry Points & Activation Gate

| Entry Point | File / Symbol | Behavior |
|---|---|---|
| Shell Home Route (`/home`) | [app_router.dart](newproject/flutter_application_1/lib/app/router/app_router.dart#L261-L270) | Checks `AppConfig.adaptiveHomeEnabled` (`FANSIVIBE_HOME_2=true` in non-production, non-`dart.vm.product` builds). When `false` (default), mounts legacy `HomeScreen`; when `true`, mounts `buildHomeFoundation(isolatedWardrobeRepository)`. |
| Adaptive Home Composition | [home_foundation_binding.dart](newproject/flutter_application_1/lib/app/router/home_foundation_binding.dart) | Composes `HomeFoundationScreen` with `HomeExperienceController`, `HomeDailyController`, `AdaptiveHomeContextPort`, `AdaptiveHomeKnowledgePort`, `AdaptiveHomeBehaviouralPort`, `AdaptiveHomeStyleProgressPort`, `AdaptiveHomeRoutinesPort`, `AdaptiveHomeChallengesAndOutcomesPort`, and `TodayLookRepository`. |
| Adaptive Home UI | [home_foundation_screen.dart](newproject/flutter_application_1/lib/features/home/presentation/home_foundation_screen.dart) | 5-zone adaptive Home (`CURRENT INTENTION` / Hero, Today's Look & Daily Value, Quick Assistance + `Build with Your Wardrobe`, Personal Style Space, Style Inspiration + Style Progress Workspace). |
| Today's Look Detail Sheet | [look_details.dart](newproject/flutter_application_1/lib/features/home/presentation/widgets/look_details.dart), [home_daily_value.dart](newproject/flutter_application_1/lib/features/home/presentation/widgets/home_daily_value.dart) | Displays authoritative `TodayLook.imageUrl` or multi-piece wardrobe composition (`TodayLookComponent.imageUrl`), wardrobe item metadata, backend-sourced weather/location, and sticky actions (`Try This Look`, `Save Look` / `Remove from Saved Looks`, `Build around one piece`, `Open wardrobe`). |
| Daily Outfit Screen (`/home/daily-outfit`) | [daily_outfit_screen.dart](newproject/flutter_application_1/lib/features/home/presentation/daily_outfit_screen.dart) | Legacy / shared daily outfit handoff screen (`DailyLookHandoff`). |
| Style Progress Workspace | [home_progress_workspace.dart](newproject/flutter_application_1/lib/features/home/presentation/style_progress/home_progress_workspace.dart) | Modular Digital Atelier workspace (`Overview`, `Goals`, `Habits`, `Journey`) with shared widgets and theme in `lib/features/home/presentation/style_progress/`. |

---

## 2. Functional Capabilities (Approved Baseline)

1. **Adaptive Home & Intention State (`H06-R1`)**:
   - Separates `_draftIntention`, explicit `StylistRequest` / `_submittedIntention`, and `HomeValidatedIntention` (resolved from live `AssistantReply` via `StylistOutcome`).
   - Meaningless, conversational, navigation, generic tip, and ambiguous clarification replies never replace the active Home focus.
   - Enforces `authEpoch` isolation, monotonic `StylistRequest.sequence` / `StylistOutcome.sequence` rejection, 24-hour `intentionFreshnessWindow` expiration (without mutating persistent goals/events/preferences), and explicit `completeValidatedIntention()` / `cancelValidatedIntention()`.
2. **Today's Look & Daily Value (`H05.6-R`, `H06-R4`)**:
   - Owner-scoped `TodayLook`, `TodayLookComponent`s, backend weather/location context, `SavedLooks` save/unsave persistence, and `DailyLookHandoff` / `HomeDailyController` continuity.
3. **Quick Assistance & Wardrobe Continuity (`H05.6-R1`, `H05.6-R2`, `H06-R2`)**:
   - Single `Build with Your Wardrobe` entry directly below Quick Assistance (`H06-R2` removed the duplicate row under `Personal Style Space`), plus `Wardrobe` row in `Personal Style Space`.
   - `HomeSufficiencyEvaluator.quickMode` + `POST /v1/assistant/chat` (`homeTask`: `ask`, `hair`, `outfit`, `wardrobe`; `homeOccasion`) with session-local occasion retention and fail-closed budget/exclusion checks.
4. **Adaptive Intelligence & Authority (`H05.2-R`, `H05.3`, `H05.4`)**:
   - `HomeAuthorityResolver` (hard-constraint eligibility vs. soft prioritization, attribute-specific freshness, constraint conflict detection).
   - `HomeKnowledgeQualifier` (rejects draft, reviewed-only, fixture-only, withdrawn/superseded, conflicting, and unverified-media records).
   - `HomeOpportunityResolver` (6-tier deterministic priority with duplicate suppression and soft Tier-6 behavioural emerging interests gated by `ProfileLearningControls`).
   - `HomeDecisionIntelligence` (5-level evidence hierarchy; levels 1–2 connected, levels 3–5 and K8–K14 / `SharedDecisionSession` explicitly dormant).
5. **Style Progress (`H05.5-A..F`, `H06-R3`, `H06-R3.1`)**:
   - **Overview**: Unified roadmap summary, next useful action (with dismiss), milestone progress, scheduled routine activity summary, and explicit loading/unavailable/partial retry states.
   - **Goals**: Structured goal CRUD (`UserState.preferences["structured_goals"]`), preparation tasks (`style_preparation_tasks`), inline validation, priority/lifecycle transitions, and idempotency keys.
   - **Habits**: Persistent routines & check-ins (`style_routines`, `style_routine_check_ins`), Mon–Sun weekly strip, today & historical check-in corrections, IANA timezone & UTC fallback notice, and owner-scoped maintenance linking (`wardrobe_item`, `goal`, `grooming_guide`, `grooming_activity`, `reported_action`).
   - **Journey**: Style challenges (`style_challenges`), real-world actions (`style_real_world_actions`), voluntary outcomes (`style_outcome_records`), action edit/withdraw, weekly review offset switching, and deterministic 6-milestone tracking.

---

## 3. Cross-Feature Dependencies & Integration Contracts

| Dependency / Feature | Contract / Port | Direction & Semantics |
|---|---|---|
| **Auth / Session** | `AuthSession` (`authEpoch`, `isAuthenticated`) | Home resets drafts, validated intentions, task-local occasions, and in-flight read/mutation state on `authEpoch` change, account switch, or logout. |
| **AI Stylist (`assistant`)** | [stylist_request.dart](newproject/flutter_application_1/lib/shared/stylist_request.dart) (`StylistRequest`, `StylistOutcome`), `HomeStylistHandoff` | Editable handoff (`initialDraft`, `authEpoch`, `referenceId`, `domain`, `occasion`, `goal`) with **no auto-submit**; explicit Ask Stylist creates one-shot `StylistRequest` claimed by matching `authEpoch`. |
| **Backend Style Progress API** | [style_progress.py](backend/app/api/routers/style_progress.py) (`/v1/style-progress/*`) & [style_progress_client.dart](newproject/flutter_application_1/lib/features/home/data/style_progress_client.dart) | REST + PostgreSQL (`0043`–`0045`): `GET ""`, `POST/PATCH /goals`, `POST /goals/{id}/tasks`, `PATCH /tasks/{id}`, `GET/POST/PATCH /routines`, `POST /routines/{id}/check-ins`, `GET /routines/{id}/history`, `GET/POST/PATCH /challenges`, `GET/POST/PATCH /actions`, `POST /actions/{id}/outcome`, `PATCH /outcomes/{id}`, `GET /journey`, `GET /unified`, `GET /weekly-review`. |
| **User Profile & Preferences** | `PATCH /v1/users/me` (`UpdatePreferences`), `ProfileLearningControls` | Shared `validate_goal_transition`; goal removal rejects (`409`) if linked tasks, routines, challenges, or actions exist; learning disable/reset invalidates inferred Tier-6 interests without deleting explicit preferences. |
| **Wardrobe, Saved Looks, Events, Discover, Hairstyle, Grooming, Analysis** | `HomeDestination` in [home_foundation_binding.dart](newproject/flutter_application_1/lib/app/router/home_foundation_binding.dart#L648-L664) | Public route navigation (`RouteNames.*`) with auth gates for `savedLooks`, `wardrobe`, and `history`; `loadWardrobeOptions` supplies owner-scoped wardrobe items for routine maintenance linking. |

---

## 4. Deferred Capabilities, Preserved Regressions & Release Gates

### Deferred Capabilities (Explicitly Out of Freeze Scope)
- **Weekly reflection persistence**: `reflectionPersistenceAvailable: false` in [style_unified_intelligence.py](backend/app/domain/style_unified_intelligence.py) (no authorized schema/table in `0045`).
- **`selected_appearance` maintenance linking**: Rejected (`422`) in [style_challenges.py](backend/app/application/style_challenges.py) and [style_actions_outcomes.py](backend/app/application/style_actions_outcomes.py) pending an authoritative contract.
- **Notifications & standalone consolidated resource page**: `HomeDestination.notifications` / `HomeDestination.progress` remain `null`/in-workspace.
- **Decision Intelligence levels 3–5 & K8–K14 / `SharedDecisionSession`**: Explicitly dormant.

### Preserved Product-Level Regressions (32)
All **32** registered product-level regressions (`REG-01` – `REG-32`) in [PRODUCT_REGRESSION_REGISTER.md](docs/validation/PRODUCT_REGRESSION_REGISTER.md) remain **open and unresolved** across Discover (`12`), Saved Looks (`1`), Analysis & Auth Routing (`4`), AI Stylist / Extraction / Virtual Try-On (`4`), Digital Wardrobe (`4`), Profile & Accessibility (`5`), and Legacy Non-Adaptive Home (`2`). None are marked resolved by Home closure.

### Mandatory Release Gates (Before Production Activation)
1. **Native Android runtime verification** on a physical or emulator `adb` device (debug APK built, runtime unverified).
2. **Independent native iOS build & runtime verification** on macOS/Xcode (blocked on Linux host).
3. **Production cloud AI provider configuration & verification** (only local Ollama `qwen3-vl:4b-instruct` verified).
4. **Production catalogue population & verification** (isolated `fansivibe_test` has `0` live `products` unless seeded).
5. **Resolution of product-level regressions** (`REG-01` – `REG-32`) and explicit founder approval to flip `FANSIVIBE_HOME_2`.

---

## 5. Development Freeze Policy

Home architecture, UI/UX, functionality, and adaptive intelligence are **frozen** as of **17 December 2026**.  
No additional Home features, copy changes, or UI redesigns may be introduced. Home may only be reopened for:
- Confirmed defects
- Security or privacy issues
- Essential cross-feature integration
- Release-blocking problems
