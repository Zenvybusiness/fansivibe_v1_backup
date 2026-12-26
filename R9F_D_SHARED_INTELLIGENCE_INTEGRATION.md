# R9F-D — Shared Intelligence Integration

**Date:** 2026-12-27  
**Scope:** Actual customer-facing feature paths and one supported Home-boundary correction. No knowledge or eligibility changes.

## Findings by feature

| Feature | Actual path | Customer intelligence / knowledge use | R9F-D status |
|---|---|---|---|
| Home | Flutter `HomeScreen` calls `TodayLookRepository`; backend `GET/POST /v1/looks/today` uses `GetTodayLook` and the existing wardrobe candidate/scoring pipeline. Home also requests a For You product slice. | Today Look reads owner profile, privacy controls, style/vibe, occasion/event, confirmed fit and weather. It did not enforce the stored explicit exclusions or use `explicit_style_preferences.preferredColors` at selection. | Fixed exclusions and added exact preferred-color tie-break below. The candidate scorer remains primary. |
| Discover | Flutter `DiscoverScreen` calls `getForYouFeed`; backend `/v1/discovery/for-you` uses `PersonalizeForYou` and `rank_personalized_candidates`. | Stored and request context merge; product ranking consumes supported category, brand, color, material, occasion and price preferences. Excluded categories and brands filter candidates. Live trend relevance is not supplied by the dormant K14 path. | Connected For You path verified. Trend personalization is blocked by absent released observations and provider authorization. |
| AI Stylist | Assistant routes delegate to `assistant.py`; outfit paths use `AssembleCompleteLooks` or owned-outfit services. Hairstyle path checks confirmed face provenance and strips suitability scores. | `home_outfit_guard` fails closed when saved exclusions cannot be verified. General catalogue outfit assembly uses style, occasion and budget, but does not apply all explicit style preferences. Hair response requires confirmed face shape and tells the user to verify length, texture, density and upkeep. | Partial. Existing guided/owned outfit path works; the general outfit path does not consume all customer preferences. No draft K8–K14 activation. |
| Wardrobe | Flutter wardrobe and outfit flows call owner-scoped wardrobe/outfit repositories and application services (`GenerateOutfit`, `ComposeOutfits`, `AssembleCompleteLooks`). | Candidate generation reads owned items and supported exclusions; missing slots are returned by the R9F internal D6 path. Some complete-look and compatibility services are internal/dormant and are not all wired to the production UI routes. | Owned-item path exists. Full SharedDecisionSession/D6 generation is not the customer route. |
| Profile | Profile/preferences screens persist UserState/profile values through existing repositories and APIs. | Explicit values and corrections remain distinguishable from AI observations; a fresh request rebuilds context from current state. | Connected as the source of truth; no separate profile-to-all-tabs invalidation contract was found. |

The verified `SharedDecisionSession` / R9F-A/B/C development path is an internal, isolated integration seam. Tests verify shared context and evaluator parity, but that does not make the seam the production customer route. K8–K14 remain dormant for customer use. No feature was switched to draft knowledge.

## R9F-D implementation

`backend/app/application/today.py` now:

- Filters items matching the owner’s explicit excluded garment categories, excluded materials, or disliked colors before generating Today Look candidates. If a requested kept item is excluded, the request returns no candidate.
- Applies an exact preferred-color match only after the existing candidate score and completeness ordering, as a deterministic tie-break. It does not override score, completeness, or hard constraints.

`backend/tests/test_cross_feature_consolidation.py` adds a matched Home test: navy preference selects the navy shirt, white preference selects the white shirt, and an excluded outerwear item is absent in both outputs. This exercises the application use case with owner-scoped repositories. The focused test passed.

## Cross-feature scenarios

| Scenario | Actual result | Boundary |
|---|---|---|
| 1. Profile color change → Home, Discover, Stylist | Home now changes its selected shirt for navy versus white preference under otherwise matched wardrobe data. Discover For You consumes preferred colors in product ranking (existing test asserts color contributes 8 preference points). Stylist context summary retains the preference, but general catalogue outfit assembly does not use all explicit color preferences to select. | Home and Discover connected; Stylist general-outfit preference connection partial. |
| 2. Explicit garment exclusion | Home now filters excluded categories before candidate generation. Owned outfit generation already filters category/material/disliked color. Discover For You applies excluded categories/brands. AI Stylist with saved exclusions fails closed with a review message when it cannot verify them. | Category exclusion is exercised. Product-level and free-text exclusion granularity is not supported uniformly. |
| 3. Wardrobe availability | Home Today Look and owned outfit flows load only owner items. R9F internal D6 construction reports incomplete required slots; it is not the live general catalogue outfit flow. | Owned outfit generation works; D6 completeness contract remains internal. |
| 4. Hairstyle with available appearance | Actual assistant hairstyle path requires explicit, timestamped face-shape provenance, returns unscored idea cards and states missing length/texture/density/upkeep checks. | Guarded legacy path; no R4B development knowledge in customer route. Missing appearance remains unknown. |
| 5. Correction / feedback | Profile corrections are stored as explicit/manual provenance and new request context reflects the correction. Feedback endpoint appends a scoped reaction; it does not rewrite explicit profile preference. Behavioral signals only affect permitted consumers when learning is enabled and within cutoff. | Correction propagation works at fresh reads; feedback does not automatically become a permanent preference. |

## Learning and quality safeguards

- Profile preference values are explicit; AI observations do not supersede confirmed user corrections in the shared context tests.
- Feedback is append-only and idempotent at the feedback boundary. It is not copied into explicit preferences. Learning consumers are owner-scoped and respect opt-in/cutoff controls.
- Wardrobe reads and candidate IDs remain owner-scoped. Draft knowledge stays in isolated development evaluators; the customer feature routes remain authoritative/legacy paths.
- Explanations are only as grounded as their route: the Home addition changes selection but does not add a new prose reason. The output does not claim that the preference was the only reason.

## Verification and remaining readiness

- Focused Home integration test: **1 passed**.
- Final combined suite across cross-feature, For You, assistant outfit delegation, recommendation/explanation quality, shared decision quality and R9E-3 outfit coverage: **51 passed, 20 skipped** in 749.81 seconds. Skips are the existing database-dependent cases in this environment.
- Actual archive registry contained **33 batches** at verification; all 33 archive digests and declared entry counts matched. This differs from the inherited 34-archive baseline and is recorded as a state discrepancy, not silently reconciled.
- No knowledge records, customer eligibility, storage, UI, production/staging gates, or activation settings changed.

**Readiness:** Discover For You and the corrected Home route have supported, bounded customer-context consumption. Wardrobe and AI Stylist have real but split legacy paths. Shared R9F D6–D7 and K8–K14 remain development/internal, so full Modules 1–5 customer-cycle closure is not established.
