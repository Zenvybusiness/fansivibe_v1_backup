# AUDIT-02 — Customer and Feature Architecture

**Source Specs:** `D01_EXPECTED_PRODUCT (1).md`, `D02_R1_CUSTOMER_ARCHITECTURE (1).md`, `docs/expected_product/features/01_FEATURE_INVENTORY.md` (35 feature families, 227 exact inherited functionalities; note `01_FEATURE_INVENTORY.md` caveat: *exact master approved screen and interaction inventory is not verified*).

---

## 1. Tab & Feature Family Summary (Exact Denominators)

| Tab | Feature Families | Functionalities | Primary Flutter Dir(s) | Primary Backend Router(s) | Implementation Status | Verification Status |
|---|---|---|---|---|---|---|
| **Home** | 5 (`H01`–`H05`) | **27** | `home/` (41 files), `events/` (8), `learning/` (11) | `style_progress.py`, `events.py`, `learning.py`, `outfits.py` | **PARTIAL** | **NOT VERIFIED / BLOCKED** (Flutter SDK absent; `outfits.py` conflict) |
| **Discover** | 8 (`D01`–`D08`) | **47** | `discover/` (27), `trending/` (3), `knowledge/` (9) | `discovery.py`, `trending.py`, `trend_analysis.py`, `knowledge.py` | **PARTIAL** | **PARTIAL** (historical unit/TestClient; DB/Flutter blocked) |
| **AI Stylist** | 8 (`AS01`–`AS08`) | **58** | `assistant/` (8), `stylist/` (3), `outfit_builder/` (11), `outfit_scan/` (11), `hairstyle/` (21), `beard_advisor/` (8), `grooming_advisor/` (8), `try_on/` (10) | `assistant.py`, `analysis.py`, `outfit_guidance.py`, `outfits.py`, `scan_stylist.py`, `grooming_guidance.py`, `aesthetic_guidance.py`, `color_guidance.py`, `garment_guidance.py`, `occasion_guidance.py`, `reasoning.py`, `tryon.py`, `guest_outfit_jobs.py` | **PARTIAL** | **FAIL / BLOCKED** (`outfits.py` SyntaxError breaks canonical outfit delegation & `app.ai.tools`) |
| **My Looks** | 6 (`ML01`–`ML06`) | **44** | `wardrobe/` (30), `outfit_builder/` (11), `profile/` (saved looks) | `wardrobe.py`, `looks.py`, `style_progress.py` | **PARTIAL** | **PARTIAL** (OUT-03V historical PG18 pass; OUT-04 conditional acceptance; native unverified) |
| **Me** | 8 (`ME01`–`ME08`) | **51** | `profile/` (44), `onboarding/` (14), `auth/` (8), `feedback/` (4), `media/` (4) | `users.py`, `auth.py`, `feedback.py`, `media.py` | **PARTIAL** | **BLOCKED** (DQR-01 Batch 7/8 Flutter tests & DB persistence blocked; I11-A historical blockers) |
| **TOTAL** | **35** | **227** *(+8 `R`-shared entries in inventory)* | **370** Dart files across 21 dirs | **27** routers | **PARTIAL** (codebase present; live runtime broken at `outfits.py`) | **NOT INDEPENDENTLY VERIFIED** |

> **Completion Measurement Note:** Per Section 13, no single fake percentage is invented across unrelated feature families. Individual functionality-level verification requires live Flutter SDK, isolated PostgreSQL `0051`, live AI providers, and D05 master screen-inventory sign-off.

---

## 2. Feature Family Assessment (All 35 Families)

### Home (`H01`–`H05`, 27 functionalities)
| Family | Functionalities | Expected | Actual Evidence | Impl | Verif | Key Gaps / Blockers |
|---|---|---|---|---|---|---|
| `H01` Personalized Home | 5 (`H01.01–05`) | Context-aware Home, new/returning states | `home/` (41 dart files), `HomeFoundationScreen`, `home_foundation_binding.dart` | PARTIAL | NOT VERIFIED | Live runtime & cross-tab refresh unverified in this env |
| `H02` Today's Look | 6 | Daily appearance assistance | `decision_composition.py:494` (`evaluate_home_today_look_internal`), `today.py` schema | PARTIAL | FAIL/BLOCKED | `outfits.py` merge conflict breaks outfit evaluation |
| `H03` Intentions | 5 | Active task/occasion context | `events/` (8 dart files), `events.py` router, `UserEvent` model | PARTIAL | NOT VERIFIED | Cross-tab intention propagation unverified E2E |
| `H04` Quick Assistance | 5 | Quick routing into Stylist/Discover/Looks | `app_router.dart` (56.1 KB), `stylist_request.dart` | PARTIAL | NOT VERIFIED | Live navigation proof absent |
| `H05` Style Progress | 6 | Evidence-based progress summary | `style_progress.py` router (42.1 KB), `StyleJourneyWeeklySnapshots`, `StyleChallenge`, `StyleOutcomeRecord` | PARTIAL | NOT VERIFIED | Needs live outcome/learning loop proof |

### Discover (`D01`–`D08`, 47 functionalities)
| Family | Functionalities | Expected | Actual Evidence | Impl | Verif | Key Gaps / Blockers |
|---|---|---|---|---|---|---|
| `D01` For You | 6 | Personalized discovery honoring exclusions | `for_you.py` (420 lines), `adaptive_for_you_view.dart`, `aeda80b9` (`override_disliked_aesthetics`, `profileEpoch`) | PARTIAL | BLOCKED | Flutter SDK & DB absent; `outfits.py` conflict breaks `test_dqr01_benchmark.py` |
| `D02` Trending | 6 | Grounded trend discovery | `trending.py`, `trend_analysis.py`, `ProductObservation`, `SearchInterestObservation`, `MediaAttentionObservation` | PARTIAL | NOT VERIFIED | R9Q-D noted *no current trend observation records found*; trend methods remain draft/non-rankable |
| `D03` Explore by Category | 6 | Category browsing | `discover/`, `discovery.py` (34 KB) | PARTIAL | NOT VERIFIED | Live catalogue sourcing/publication gates pending |
| `D04` Collections & Complete Looks | 6 | Coordinated look discovery | `complete_looks.py`, `adaptive_complete_looks_view.dart` | PARTIAL | BLOCKED | Flutter/DB verification blocked |
| `D05` Search | 6 | Search across catalogue & knowledge | `discovery.py`, `knowledge.py`, FTS index in `dev_knowledge_view.py` | PARTIAL | NOT VERIFIED | R9Q-D noted token-overlap quirk in dev view search |
| `D06` Filters | 6 | Attribute/context filtering | `discover/` filters, `discovery.py` | PARTIAL | NOT VERIFIED | Mounted E2E unverified |
| `D07` Visual Reference Details | 6 | Reference metadata & attribution | `D06_D_ASSET_CLEARANCE_MANIFEST.json`, `looks.py` | PARTIAL | NOT VERIFIED | Real catalogue image clearance/licensing incomplete |
| `D08` Professional Knowledge | 5 | Eligible grounded knowledge cards | `knowledge/` (9 dart files), `knowledge.py`, archive-only `dev_knowledge/` (1,002 docs) | PARTIAL | PARTIAL | Active overlay records remain **draft / non-rankable** for customer boundary |

### AI Stylist (`AS01`–`AS08`, 58 functionalities)
| Family | Functionalities | Expected | Actual Evidence | Impl | Verif | Key Gaps / Blockers |
|---|---|---|---|---|---|---|
| `AS01` Conversational Assistance | 8 | Grounded conversational stylist | `assistant.py`, `assistant/` (8 dart), `app/ai/engine.py`, `ollama_reasoner.py` | PARTIAL | FAIL/BLOCKED | `app/ai/tools.py` fails to import due to `outfits.py` merge conflict |
| `AS02` Build Outfit | 8 | Owned-item + context outfit creation | `outfit_builder/` (11 dart), `outfits.py` (1,742 lines) | **INCORRECT (broken)** | **FAIL** | **Committed merge conflict (`outfits.py:260-266,276-286`)** + undefined `col` |
| `AS03` Scan My Outfit | 8 | Photo/garment scan & analysis | `outfit_scan/` (11 dart), `scan_stylist.py`, `guest_outfit_jobs.py`, `ScanStylistContext` | PARTIAL | PARTIAL | Historical PG16 pass; real Android/iOS camera & live AI unverified |
| `AS04` Hairstyle Assistance | 8 | Face/hair-aware hairstyle guidance | `hairstyle/` (21 dart), `hairstyle_evaluation.py`, `hairstyle_pilot.py` | PARTIAL | NOT VERIFIED | R9Q-D: face FFO retrieval closed; KE5 proportions collection-only |
| `AS05` Beard & Grooming Assistance | 7 | Grooming & beard guidance | `beard_advisor/` (8), `grooming_advisor/` (8), `grooming_guidance.py` | PARTIAL | NOT VERIFIED | Beard-suitability rules remain draft/non-rankable |
| `AS06` Appearance Comparison | 6 | Structured comparison & trade-offs | `combined_appearance_evaluation.py`, `try_on/` (10 dart), `genlook_tryon.py` | PARTIAL | NOT VERIFIED | Live VTON provider scope/credentials unverified |
| `AS07` Personalized Recommendations | 7 | Shared M2–M5 recommendation delivery | `decision_composition.py`, `personalization.py` | PARTIAL | FAIL/BLOCKED | Cascading `outfits.py` failure; DQR-01 Flutter/DB unverified |
| `AS08` Result & Action Continuity | 6 | Handoff to My Looks / Actions / Home | `saved_looks.py`, `outfit_recommendation_screen.dart` | PARTIAL | NOT VERIFIED | Cross-tab live E2E unverified |

### My Looks (`ML01`–`ML06`, 44 functionalities)
| Family | Functionalities | Expected | Actual Evidence | Impl | Verif | Key Gaps / Blockers |
|---|---|---|---|---|---|---|
| `ML01` Saved Looks | 8 | Saved inspiration & outfits | `SavedLooks` model, `looks.py` (24.4 KB), `saved_look_details_screen.dart` | COMPLETE (code) / PARTIAL (E2E) | PARTIAL | OUT-04 conditional acceptance; account-switch & live media pending |
| `ML02` Selected Looks | 6 | Selected vs saved distinction | `SavedLooks.source_context`, `outfits_tab.dart` | PARTIAL | PARTIAL | Needs live E2E check |
| `ML03` Wardrobe | 10 | Owned items CRUD, extraction, availability | `wardrobe/` (30 dart), `wardrobe.py`, `WardrobeItems`, `garment_extraction.py` | PARTIAL | PARTIAL | WD-CLOSE-04: extraction-save e2e, NL fallback, 0046 downgrade caveat |
| `ML04` Action Plans | 7 | Practical execution tasks | `StylePreparationTask`, `style_actions_outcomes.py` | PARTIAL | NOT VERIFIED | Live customer E2E unverified |
| `ML05` Tried Looks | 7 | Wear/try tracking distinct from save | `WardrobeWearGroups.saved_look_id` (`0049`), `WardrobeWearEvents` | COMPLETE (backend schema) | PARTIAL | Historical OUT-03V PG18 pass; **no supported outfit-wear user-model consumer** |
| `ML06` Maintenance | 6 | Routines & upkeep | `StyleRoutine`, `StyleRoutineCheckIn`, `style_routines.py` | PARTIAL | NOT VERIFIED | Live customer E2E unverified |

### Me (`ME01`–`ME08`, 51 functionalities)
| Family | Functionalities | Expected | Actual Evidence | Impl | Verif | Key Gaps / Blockers |
|---|---|---|---|---|---|---|
| `ME01` Profile | 6 | Explicit profile management | `profile/` (44 dart), `users.py` (23.5 KB), `Users` / `UserState` | PARTIAL | BLOCKED | Historical I11-A verification blockers; Flutter/DB absent |
| `ME02` Style DNA | 6 | Presentation of M2 understanding (not competing model) | `profile/` Style DNA views, `UserState` | PARTIAL | NOT VERIFIED | Must verify live sync against M2 derived understanding |
| `ME03` Preferences | 7 | Hard exclusions vs ordinary dislikes | `style_preferences.py`, `preferences_screen.dart`, `aeda80b9` | **INCORRECT (conflict)** | **FAIL/BLOCKED** | `outfits.py` incoming conflict treats `disliked_colors` as hard exclusion + undefined `col` |
| `ME04` Appearance Information | 7 | Hair/beard/face/body attributes & history | `UserAttributeHistory`, `facial_profile.py`, `mediapipe_face_adapter.py` | PARTIAL | NOT VERIFIED | Appearance-inference restrictions & physical camera unverified |
| `ME05` Style Progress | 6 | Progress overview synced with Home | `style_progress.py`, `StyleJourneyWeeklySnapshots` | PARTIAL | NOT VERIFIED | Needs live cross-tab proof |
| `ME06` Goals & Lifestyle | 6 | Goals & lifestyle context | `domain/lifestyle.py`, `goal_evaluation.py` | PARTIAL | NOT VERIFIED | Live persistence & M2 consumption unverified |
| `ME07` Account & Settings | 7 | Auth, sessions, settings | `auth.py`, `UserSession` (`0020`), `auth/` (8 dart) | PARTIAL | NOT VERIFIED | Physical-device token/session lifecycle unverified |
| `ME08` Privacy & Customer Control | 6 | Export, erasure, consent, learning controls | `privacy_controls.py`, `personal_data_export.py`, `assessment_removal.py`, `learning_controls.py` | PARTIAL | PARTIAL | `scan_stylist_context` now present in `personal_data_export.py:21` (fixes historical 0047 gap in source; DB test not rerun here) |

---

## 3. D02 Customer Architecture Audit

- **Identity & account scope:** Implemented via `Users`, `UserSession`, and owner-scoped FKs across domain tables (`PARTIAL` verification — DB isolation tests blocked here).
- **Saving vs selecting vs trying vs wearing vs satisfaction:** Backend schema distinguishes `SavedLooks`, `StylePreparationTask`, `TryOnJobModel`, `WardrobeWearGroups`/`WardrobeWearEvents`, and `StyleOutcomeRecord`/`FeedbackEvents`. **Gap:** `OUT-03R` confirmed there is **no supported outfit-wear consumer** feeding `LearningService` / `UserModel`.
- **Style DNA:** Not audited as a separate competing DB table in `models.py` (44 classes inspected) — positive alignment with D02; runtime view parity unverified.
- **Attribute history & corrections:** `UserAttributeHistory` (`0042`) exists; propagation across stale recommendation caches relies on Flutter `UserSession.profileVersion` / `profileEpoch` guards (source-wired in `aeda80b9`, **runtime-unverified**).
