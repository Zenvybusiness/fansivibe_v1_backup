# D0 — Existing Decision Architecture

**Status:** Read-only investigation output. No code changes.
**Source:** Actual repository inspection — backend `app/`, `app/domain/`, `app/application/`, `app/ai/`, `app/data/`, `app/infrastructure/`; Flutter `lib/features/`; architecture docs.

---

## 1. Actual repository baseline

- Branch: `main`, HEAD `ffc7c6b` ("jikkjhhb")
- Working tree: clean
- Remote: `origin` = github.com/Zenvybusiness/fansivibe_v1_backup
- No uncommitted modifications; no untracked files beyond prior session artifacts

## 2. Five-module architecture (actual)

| Module | Owner | Scope | Status |
|---|---|---|---|
| Module 1 — Customer Application | Founder A | Flutter frontend, features/, routes, screens | Implemented |
| Module 2 — User Model | Shared | `backend/app/domain/` (style_profile, preferences, OwnerContext, ExplicitStylePreferences, learning controls) | Implemented, dormant gates |
| Module 3 — Fashion Knowledge | Founder A | FFO corpus (489 docs), 28 schemas, 431 claims, 62 relationships, `*_access.py`, evaluators | Implemented, pilot-only |
| Module 4 — Combined Decision Intelligence | Founder B | `backend/app/ai/`, `backend/app/domain/services/` (analysis_rules, grooming_rules, personalization, candidate_filters), `backend/app/application/` use cases | Implemented (legacy pipeline) |
| Module 5 — Overall Application Quality | Joint | Quality gates, release governance, testing | Not started |

**Cross-module dependencies:**
- Module 4 → Module 2: reads `UserStateRepository`, `WardrobeItemRepository`, `SavedLookRepository`, `UserEventRepository`, `FeedbackRepository`, `WearEventRepository`, `LearningSignalRepository`, `ActivityDayRepository`
- Module 4 → Module 3: reads `KnowledgeSource` port, `CatalogKnowledgeSource`, corpus access (`*_access.py`), evaluators (`*_intelligence.py`)
- Module 4 → Module 1: invoked by application use cases (`outfits.py`, `today.py`, `discover.py`, `for_you.py`, `analysis.py`, `assistant.py` routers)
- Module 3 → Module 4: none (knowledge is read-only input)
- Module 2 → Module 4: none (personal data is read-only input)

**Ownership boundaries:**
- Module 4 owner: resolution, appearance/fashion/personalization/context/recommendation/explanation/shared decision behavior
- Shared with Founder A: schema changes, canonical identities, knowledge↔evaluator contracts, governance/release, integrated verification
- Module 3 owner: KE5–KE13 knowledge expansion (face, hair, beard, color, garment, footwear, accessory, outfit formulas, aesthetic, occasion, trends)

---

## 3. Existing implementation seeds (per KP6 handoff)

```
backend/app/application/         assistant, outfits, today, complete_looks, for_you,
                                discovery, reasoning, analysis, grooming_*, hairstyle_*,
                                knowledge_gates, style_journey, trend_*, wardrobe, users
backend/app/domain/services/    personalization, candidate_retrieval, ffo_semantic,
                                analysis_rules, grooming_rules, candidate_filters,
                                ffo_bridge, ffo_retrieval, ffo_compatibility
backend/app/domain/             User Model, OwnerContext, ExplicitStylePreferences,
                                style_preferences, learning_controls, value_objects
backend/app/data/ffo/           corpus, garment_access, grooming_access, occasion_practical_access,
                                outfit_access, color_access, aesthetic_access, trend_access,
                                approval_receipts, validation, visual_references
backend/app/ai/                 engine.py, tools.py, intent.py, llm_backend.py,
                                catalog.py (data/catalog.py), appearance_adapter.py
backend/app/domain/ports/       external.py (KnowledgeSource, WeatherProvider),
                                repositories.py (all repository ports)
backend/app/infrastructure/     knowledge.py (CatalogKnowledgeSource), repositories (db)
```

## 4. Decision pipeline stages actually implemented

The eight-stage pipeline from `DECISION_ENGINE_ARCHITECTURE.md` exists as working code but **not as a unified engine**. Stages are split across task-specific implementations:

| Stage | Hairstyle | Grooming | Outfit | Product/Discovery | Assistant |
|---|---|---|---|---|---|
| 1 ContextBuilder | `analysis_rules.build_context()` | `grooming_rules.build_grooming_context()` | `outfits.derive_canonical_outfit_recommendation()` | `personalization.PersonalizeForYou._resolve_context()` | `engine._context_summary()` (string) |
| 2 CandidateGeneration | `analysis_rules.generate_candidates()` (KnowledgeSource) | `grooming_rules.generate_grooming_candidates()` | `analysis_rules.generate_outfit_candidates()` | `candidate_retrieval.RetrieveProductCandidates` | `tools.recommend_*()` |
| 3 Filtering | `analysis_rules.filter_candidates()` | `grooming_rules.filter_grooming_candidates()` | `candidate_filters.filter_candidate()` (products) | `candidate_filters.validate_criteria()` | Preference exclusion |
| 4 Scoring | `analysis_rules.score_candidates()` | `grooming_rules.score_grooming_candidates()` | `analysis_rules.score_outfit_candidate()` | `personalization.score_product_candidate()` | `_BOOSTS`/`_GROOMING_BOOSTS` |
| 5 Ranking | `analysis_rules.rank_candidates()` | `grooming_rules.rank_grooming_candidates()` | `analysis_rules.rank_outfit_candidates()` | `personalization.rank_personalized_candidates()` | `rank_outfit_candidates()` |
| 6 Explanation | `analysis_rules.build_explanations()` | `grooming_rules.build_grooming_explanations()` | `outfits._to_recommendation()` reasons | `personalization.PersonalizationScoreBreakdown.match_reasons` | Catalog reasons + LLM text enrichment |
| 7 Recommendation | `analysis_rules.recommend_hairstyle()` → `HairstyleResult` | `grooming_rules.recommend_grooming()` → `GroomingResult` | `outfits._to_recommendation()` → `OutfitRecommendation` | `for_you.ForYouPersonalizationResult` | `engine.AssistantReply` |
| 8 Feedback | `analysis_rules.build_feedback_context()` | Same | `analysis_rules.build_feedback_context()` | None (read-only) | None |

**Key finding:** No single `DecisionContext` value object shared across all tasks. Each task assembles its own context. `analysis_rules.DecisionContext` exists but is used only by hairstyle/grooming pipelines.

## 5. Knowledge access paths (actual)

```
KnowledgeSource port:       backend/app/domain/ports/external.py:24
CatalogKnowledgeSource:     backend/app/infrastructure/external/knowledge.py:263
  - lookup_hairstyle_look(code) -> HairstyleRecommendation
  - retrieve_hairstyle_looks() -> list (deprecated filtered)
  - lookup_grooming_look(code) -> GroomingRecommendation
  - retrieve_grooming_looks() -> list (deprecated filtered)
  - lookup_internal_hairstyle_profile(canonical_id) -> dict (corpus projection)
  - retrieve_internal_hairstyle_profiles() -> list
  - lookup_internal_grooming_profile(canonical_id) -> dict
  - retrieve_internal_grooming_profiles() -> list
  - lookup_internal_grooming_claim(doc_id, revision, claim_id) -> dict
  - retrieve_internal_general_grooming(objective, region) -> dict
  - retrieve_occasions() -> list (9 frozen codes)
  - retrieve_item_references() -> list (empty, content-gated)
  - retrieve_corpus_documents(doc_type) -> list
```

**Garment access:** `backend/app/data/ffo/garment_access.py`
- `concept_identity(index, canonical_id, entity_kind)` — exact canonical identity
- `resolve_garment_concept(index, value, entity_kind)` — label/alias/canonical ID resolution
- `resolve_operational_fit(index, value, source)` — profile/builder fit mapping
- `concept_relationships(index, canonical_id)` — relationship documents
- `concept_alternatives(index, canonical_id)` — alternative candidates with conditions
- `claim_reference(index, doc_id, claim_id, revision)` — exact claim + evidence
- `subject_claims(index, subject)` — claims for one K10.1 subject
- `subject_coverage(index)` — coverage summary for all 13 K10.1 subjects
- `concepts(index, entity_kind)` — all canonical identities for one kind
- `measurement_contract(index)` — measurement/ease ownership contract

**Grooming access:** `backend/app/data/ffo/grooming_access.py`
- `grooming_profile(index, canonical_id)` — full profile projection with `customer_eligible` flag
- `general_grooming(index, objective, region)` — objective/region scope claims
- `lookup_claim(index, doc_id, revision, claim_id)` — exact claim inspection

**Corpus:** `backend/app/data/ffo/corpus.py`
- `load_documents()`, `build_index()`, `validate_document()`, `resolve_concept()`
- `is_customer_evidence(doc, index)`, `is_rankable(doc, by_id, approvals)`
- `content_digest(documents)`, `FFO_VERSION`

**Approval receipts:** `backend/app/data/ffo/approval_receipts.py`
- `ApprovalReceipt`, `ReceiptBundleResult`, `TrustAnchor(test_only=True)`
- `load_receipt_bundle()`, `verify_receipt_bundle_data()`, `sign_bundle_for_tests()`

**Knowledge gates:** `backend/app/application/knowledge_gates.py`
- `resolve_verified_domain_gate()` — fail-closed, returns None without trusted bundle
- `inspect_guidance_gate_dormancy()` — all 7 K8–K14 gates return None

## 6. User Model architecture (actual)

**Style profile scalars** (`backend/app/domain/style_scalars.py`, `backend/app/domain/value_objects.py`):
- faceShape, hairType, hairDensity, skinTone, bodyType, styleType (M1 baseline)
- foreheadHeightCategory, jawlineShape, chinShape, cheekboneProminence, hairlineBoundaryShape (G1 manual)
- hairCoveragePattern, hairGrowthDirection, cowlickPresent, hairLengthCm (G2 manual)
- beardCoveragePattern, beardGrowthDirection, beardLengthCm (G2 manual)
- skinSurfaceAppearance, skinVisibleTexture, skinToneEvenness (G3 manual)
- neckCircumferenceCm, upperArmCircumferenceCm, thighCircumferenceCm, inseamCm, armLengthCm, torsoLengthCm, torsoLegProportion, shoulderSlope, usualPostureAppearance (G3 manual)
- bodyShape, heightCm, shoulderWidthCm, chestCircumferenceCm, waistCircumferenceCm, hipCircumferenceCm (E3A)

**Preferences** (`backend/app/domain/style_preferences.py`):
- E5A: preferredAesthetics, dislikedAesthetics, preferredColors, dislikedColors, preferredMaterials, excludedMaterials
- G4: preferredPatterns, dislikedPatterns, preferredGarmentCategories, excludedGarmentCategories
- Stored as `explicit_style_preferences` in preferences JSONB

**Lifestyle + practical** (`backend/app/domain/lifestyle.py`, `backend/app/domain/practical_constraints.py`, `backend/app/domain/owner_context.py`):
- E6A: dailyRoutine, workEnvironment, regularActivities, comfortRequirements, dressRequirements, lifestyleNote
- E6B: minBudget, maxBudget, budgetCurrency, dailyStylingMinutes, weeklyMaintenanceMinutes, maintenancePreference
- G4: appearanceBoundaries, practicalRestrictions

**Goals** (`backend/app/domain/structured_goals.py`):
- appearanceGoals (text, max 500 code points)
- structuredGoals (category, subject, outcome, priority, date, criteria, status; up to 20)
- G4: desiredChanges, preserveCharacteristics, acceptableTradeoffs

**Learning** (`backend/app/domain/learning_controls.py`, `backend/app/domain/behavioral_evidence.py`):
- LearningControls (enabled, cutoff, allows())
- E7A/E7B/E7C behavioral evidence (saved looks, feedback, wear, activity)

## 7. Application use cases (actual decision surfaces)

| Use case | File | Class | Endpoint | Decision behavior |
|---|---|---|---|---|
| Assistant chat | `backend/app/ai/engine.py` | `handle()` | POST /v1/assistant/chat | Intent classify → tools → dialogue → LLM text enrichment |
| Outfit generate | `backend/app/application/outfits.py` | `GenerateOutfit` | POST /v1/outfits/generate | Generate→score→rank→select (outfit pipeline) |
| Outfit save | `backend/app/application/outfits.py` | `SaveOutfit` | POST /v1/outfits/saved | Freeze derived outfit (source_context="outfit") |
| Outfit slot swap | `backend/app/application/outfits.py` | `SwapOutfitSlot` | — | Replace slot, recalculate compatibility |
| Outfit candidates | `backend/app/application/outfits.py` | `GetOutfitCandidates` | — | Eligible replacement items per slot |
| Compose outfits | `backend/app/application/outfits.py` | `ComposeOutfits` | — | Multi-candidate composition (async) |
| Today's look | `backend/app/application/today.py` | `GetTodayLook` | GET /v1/looks/today | Outfit pipeline + event + weather |
| Regenerate today | `backend/app/application/today.py` | `RegenerateTodayLook` | POST /v1/looks/today | Same with seed selector |
| Look feed | `backend/app/application/discover.py` | `GetLookFeed` | GET /v1/looks | Ranked hairstyle+grooming catalog |
| Look detail | `backend/app/application/discover.py` | `GetLookDetail` | GET /v1/looks/{id} | Single catalog row |
| For You feed | `backend/app/application/discover.py` | `GetForYouFeed` | GET /v1/looks/for-you | Catalog + saved look boost +0.03 |
| Personalize For You | `backend/app/application/for_you.py` | `PersonalizeForYou` | — | Product personalization 0–100 scoring |
| Complete looks | `backend/app/application/complete_looks.py` | `AssembleCompleteLooks` | — | Multi-category outfit assembly |
| Hairstyle run | `backend/app/application/analysis.py` | `CreateHairstyleRun` | — | Profile-only hairstyle analysis run |
| Grooming run | `backend/app/application/analysis.py` | `CreateGroomingRun` | — | Profile-only grooming analysis run |
| Body appearance | `backend/app/application/analysis.py` | `CreateBodyAppearanceRun` | — | Image-based body observation |
| Outfit run | `backend/app/application/analysis.py` | `CreateOutfitRun` | — | Image-based outfit analysis |
| Hairstyle image | `backend/app/application/analysis.py` | `CreateHairstyleImageRun` | — | Image-based hairstyle analysis |
| Hair/beard review | `backend/app/application/hair_beard_review.py` | `apply_hair_beard_review()` | — | Owner review of image observations |
| Grooming pilot eval | `backend/app/application/grooming_pilot.py` | `evaluate_grooming()` | — | Offline draft grooming evaluation |
| Grooming eligible | `backend/app/application/grooming_eligible.py` | `evaluate_eligible_eyebrow()` | — | Fixture-only eligible eyebrow decision |
| Grooming customer | `backend/app/application/grooming_customer.py` | `serialize_eligible_result()` | — | Customer-response contract (synthetic_only) |

## 8. Domain services (actual decision logic)

| File | Class/Function | Role |
|---|---|---|
| `analysis_rules.py` | `build_context()` | Stage 1: DecisionContext (hairstyle/grooming) |
| `analysis_rules.py` | `generate_candidates()` | Stage 2: hairstyle candidates from KnowledgeSource |
| `analysis_rules.py` | `filter_candidates()` | Stage 3: exclude look IDs |
| `analysis_rules.py` | `score_candidates()` | Stage 4: seed + face_shape + preference + saved_look (0–1) |
| `analysis_rules.py` | `rank_candidates()` | Stage 5: score desc, stable |
| `analysis_rules.py` | `build_explanations()` | Stage 6: catalog reasons + face match |
| `analysis_rules.py` | `recommend_hairstyle()` | Stage 7: HairstyleResult orchestrator |
| `analysis_rules.py` | `derive_confidence()` | Confidence = 50% completeness + 50% decisiveness |
| `analysis_rules.py` | `generate_outfit_candidates()` | Stage 2: outfit skeletons (max 25 candidates) |
| `analysis_rules.py` | `score_outfit_candidate()` | Stage 4: 0–100 bounded (compatibility+pref+fav+feedback+wear+weather) |
| `analysis_rules.py` | `rank_outfit_candidates()` | Stage 5: score desc → count desc → canonical IDs |
| `analysis_rules.py` | `select_best_outfit_candidate()` | Stage 7: first of ranked |
| `analysis_rules.py` | `select_outfit_alternatives()` | Alternatives: ranked[1:3] |
| `analysis_rules.py` | `compute_clothing_intelligence()` | Clothing intelligence per item |
| `analysis_rules.py` | `compute_outfit_intelligence()` | Outfit intelligence (STEP 7A confidence) |
| `analysis_rules.py` | `build_feedback_context()` | Feedback/wear context for scoring |
| `analysis_rules.py` | `resolve_preferred_item_ids()` | Preferred items from saved outfits |
| `analysis_rules.py` | `preference_contribution()` | +0.05/preferred item, cap +0.15 |
| `analysis_rules.py` | `knowledge_provenance()` | KNOWLEDGE_VERSION + OI_KNOWLEDGE_VERSION |
| `grooming_rules.py` | `build_grooming_context()` | Stage 1: DecisionContext (grooming) |
| `grooming_rules.py` | `generate_grooming_candidates()` | Stage 2: grooming candidates |
| `grooming_rules.py` | `filter_grooming_candidates()` | Stage 3: exclude look IDs |
| `grooming_rules.py` | `score_grooming_candidates()` | Stage 4: seed + face_shape + preference |
| `grooming_rules.py` | `rank_grooming_candidates()` | Stage 5: score desc |
| `grooming_rules.py` | `build_grooming_explanations()` | Stage 6: catalog reasons |
| `grooming_rules.py` | `recommend_grooming()` | Stage 7: GroomingResult orchestrator |
| `personalization.py` | `normalize_preferences()` | Normalize raw preferences |
| `personalization.py` | `build_wardrobe_affinity_context()` | Wardrobe affinity summary |
| `personalization.py` | `score_product_candidate()` | 0–100 product personalization |
| `personalization.py` | `rank_personalized_candidates()` | Deterministic product ranking |
| `candidate_filters.py` | `filter_candidate()` | Hard product filters |
| `candidate_filters.py` | `validate_criteria()` | Filter criteria validation |
| `ffo_bridge.py` | `map_product_attributes_to_ffo()` | Product→FFO concept bridge |
| `ffo_semantic.py` | `build_semantic_index()` | Semantic + hybrid retrieval |
| `ffo_semantic.py` | `hybrid_retrieve()` | Ranked retrieval |
| `vibe_mapping.py` | `resolve_vibe_attributes()` | Style type → vibe attributes |
| `vibe_mapping.py` | `resolve_effective_fit()` | Fit resolution |
| `vibe_mapping.py` | `resolve_effective_occasions()` | Occasion resolution |

## 9. Value objects (actual decision types)

`backend/app/domain/value_objects.py`:
- `AppearanceProfile` — faceShape, skinTone, bodyType, styleType, sourceRunId, evidence/observations
- `HairstylePreferences` — excludedLookIds, preferredLookIds
- `HairstyleRecommendation` — id, name, description, matchScore, reasons, stylingTips, maintenance, bestFor
- `GroomingRecommendation` — same + icon
- `HairstyleResult` — appearance, top, alternatives, confidence, needs_more_data
- `GroomingResult` — same shape
- `DecisionContext` (in analysis_rules.py) — appearance, preferences, completeness, knowledge_version
- `ScoredCandidate` — id, score, signals, look
- `Explanation` — id, title, summary, reasons
- `OutfitCandidate` — top_ids, bottom_ids, outerwear_ids, footwear_ids, accessory_ids, compatibility, preference, favorite, feedback, wear, weather, score
- `OutfitRecommendation` — title, match_score, components, reasons, color_harmony, body_fit, occasion_match, style_score_impact, improvement_suggestion
- `OutfitIntelligence` — item info, wardrobe_context, compatible_categories, suitable_occasions, color_harmony, formality_balance, outfit_coverage, conflicts, confidence, data_availability
- `ClothingIntelligence` — item info, color/material/season/formality characteristics, compatible categories, suitable occasions
- `WardrobeContext` — total_items, favorite_count, items_per_category, style_score
- `WeatherContext` — temperature, condition, precipitation, wind, location
- `WeatherLocation` — coarse lat/lon/city/country
- `FeedbackContext` — liked_outfits, disliked_outfits, worn_combinations

## 10. Ports (actual seams)

`backend/app/domain/ports/external.py`:
- `KnowledgeSource` protocol — lookup_hairstyle_look, retrieve_hairstyle_looks, knowledge_version
- `KnowledgeError` — knowledge read failure
- `WeatherProvider` protocol — async get_weather(), close()
- `WeatherError`, `WeatherTransientError`, `WeatherLocationError`, `WeatherResponseError`

`backend/app/domain/ports/repositories.py`:
- `UserStateRepository`, `WardrobeItemRepository`, `SavedLookRepository`, `UserEventRepository`
- `EventTypeRepository`, `FeedbackRepository`, `LearningSignalRepository`, `WearEventRepository`
- `ActivityDayRepository`, `AnalysisRunRepository`
- `CatalogProductRecord`, `ProductFilterCriteria`, `WardrobeItemRecord`, `UserProfileRecord`
- `TodayLookRecommendation`, `TodayLookComponent`, `TodayLookAlternative`
- `OutfitComponent`, `OutfitRecommendation`, `SavedLookRecord`, `AnalysisRunRecord`

## 11. Infrastructure (actual adapters)

`backend/app/infrastructure/external/knowledge.py` — `CatalogKnowledgeSource` (in-code catalog, offline-safe)
`backend/app/infrastructure/db/repositories.py` — PostgreSQL repository implementations (not inspected in detail)

## 12. Knowledge corpus (actual)

- 489 documents: 66 published / 9 reviewed / 414 draft / 0 deprecated
- 222 term / 194 rule / 62 relationship / 11 alias
- 28 schemas
- 431 claims: 0 reviewed
- Published digest: `88bbc3eaf39acd884c823d75912418d4fed3846ae1b9eb6054661c2bee3e8083`
- Full digest: `6836d8e7ac7ea78615930631030bc3f533e770b1a2afcc81993f45ec21fc9b98`
- 5 isolated staged batches: 28 unique staged documents (all draft)
- 62 collected claims: 40 attached provisional + 22 held

## 13. Dormant / not activated

- All 7 K8–K14 production guidance gates: `None` (HTTP 503 `knowledge_unavailable`)
- `DEMAND_SIGNAL_AVAILABLE=False`
- `FANSIVIBE_ATTRIBUTE_HISTORY_ENABLED=False`
- No production `TrustAnchor` instantiation
- No CODEOWNERS, hosted review register, CI artifact provenance
- Migration head 0042 (`0042_user_attribute_history.py`)
- Knowledge gates fail-closed without trusted receipt bundle

## 14. Flutter frontend (actual decision surfaces)

`newproject/flutter_application_1/lib/features/`:
- `assistant/` — assistant chat UI
- `discover/` — look feed, for-you feed
- `grooming/` — grooming studio
- `hairstyle/` — hairstyle studio
- `home/` — home screen
- `knowledge/` — knowledge display
- `learning/` — learning signals
- `outfit_builder/` — outfit construction
- `outfit_scan/` — image-based outfit analysis
- `profile/` — profile, preferences, style DNA
- `stylist/` — AI Stylist
- `wardrobe/` — wardrobe management
- `trending/` — trend display
- `try_on/` — try-on
- `media/` — media handling
- `feedback/` — feedback capture
- `events/` — event management
- `auth/` — authentication
- `onboarding/` — onboarding

## 15. Test coverage (actual)

- Backend importer + lifecycle tests: 52 passed (KP5 baseline)
- Existing `test_corpus_digest.py`: 7 passed
- Regression suite (corpus/retrieval/semantic/bridge/visual/evidence): 181 passed
- K15.3 backend regression: 373 passed, 0 failed
- DB-backed consumer + User Model regression: 199 passed, 0 failed
- Flutter VM tests: 120 passed (49 K15.1/K14/K13 + 71 K8–K12)
- Targeted flutter analyze: 0 issues
