# D0 — Expected Decision Quality Blueprint (Module 4 Combined Decision Intelligence)

**Status:** Architecture documentation only. Read-only investigation output.
**Scope:** D0–D8 expected quality syllabus for Module 4. No code changes.
**Source:** Actual repository inspection — `DECISION_ENGINE_ARCHITECTURE.md`, `KNOWLEDGE_ARCHITECTURE.md`, `CURRENT_STATE.md`, `DECISIONS.md`, KP6 handoff docs, backend implementation, Flutter implementation.

---

## Module 4 boundary

Module 4 owns **combined decision behavior**: resolution, appearance intelligence, fashion intelligence, personalization, contextual intelligence, recommendation intelligence, explanation intelligence, shared decision quality.

Module 3 owns reusable fashion knowledge (FFO corpus, schemas, evaluators, access paths).
Module 2 owns personal attributes, preferences, goals, constraints, evidence, history.
Module 1 owns customer presentation (Flutter UI, routes, screens).
Module 5 owns overall application quality and release verification.

**Ownership rule:** Module 4 evaluates knowledge conditions for a customer; Module 3 supplies the knowledge; Module 2 supplies personal evidence; Module 1 presents. No module bypasses its boundary.

---

## D0 — Expected decision quality and architecture

### Purpose
Define the complete expected Module 4 capability baseline across D1–D8: what quality means, what architecture produces it, and how each package contributes. D0 is the syllabus — not implementation.

### Complete subject coverage
| Subject | D package | What Module 4 must do |
|---|---|---|
| Information resolution | D1 | Assemble typed `DecisionContext` from User Model + appearance + knowledge snapshot |
| Appearance intelligence | D2 | Face, hair, beard, skin, body compatibility + feasibility |
| Fashion intelligence | D3 | Color, garment, fit, footwear, accessory, outfit composition compatibility |
| Personalization | D4 | Goals, preferences, exclusions, comfort, prior choices, saved looks |
| Contextual intelligence | D5 | Occasion, activity, weather, climate, budget, lifestyle, wardrobe availability |
| Recommendation intelligence | D6 | Candidate generation, filtering, scoring, ranking, alternatives, outfit composition |
| Explanation intelligence | D7 | Grounded why/why-not, unknowns, constraints, alternatives, practical actions |
| Shared decision quality | D8 | Shared contracts, lifecycle-safe retrieval, eligibility, evidence traceability, feedback |

### Expected customer value
- Consistent, truthful recommendations across Home, Discovery, AI Stylist, Wardrobe, Profile
- Grounded explanations that cite actual evaluated factors and retrieved knowledge
- Clear distinction between known, unknown, and unsupported (never fabricate)
- Lifecycle-safe access: staged proposals never leak to customer recommendations
- No decision path activated without reviewed, published, eligible knowledge

### Required information
From Module 2 (User Model): face shape, skin tone, body type, style type, hair/beard attributes, style DNA, appearance goals, structured goals, preferences (aesthetics/colors/materials/patterns/garment categories), dislikes/exclusions, lifestyle, routine, dress requirements, comfort, maintenance, budget, occasions, events, wardrobe items, saved looks, feedback, wear history.
From Module 3 (FFO corpus): hairstyle/grooming look catalogs, garment/footwear/accessory concepts, color palettes, occasion terms, outfit formulas, aesthetic terms, construction knowledge, claim references, evidence.
From Module 1 (customer presentation): request parameters (occasion, fit, palette, mood, seed, anchor item, keep/replace ids).

### Required fashion knowledge
- Hairstyle catalog (score seed, face-shape boosts, reasons, styling tips, maintenance)
- Grooming catalog (same shape)
- Garment/footwear/accessory construction and fit knowledge
- Color coordination and palette knowledge
- Outfit composition rules and formulas
- Occasion-to-category and occasion-to-look mappings
- Claim references and evidence traces per term

### Required decision behavior
- Rules-first deterministic pipeline (context → candidates → filter → score → rank → explain → recommend → feedback)
- AI enriches text only; never structure, scores, or rank (BA-8, F-7)
- Hard constraints enforced at Filtering; soft preferences at Scoring
- Missing information → neutral, never fabricated (AI-0)
- Confidence derived deterministically from data completeness × decisiveness
- Explanations grounded in score signals and catalog reasons only
- Feedback flows back into context (next-run signals only)

### Expected output
Typed `DecisionContext`, ranked candidates with per-signal score breakdowns, grounded explanations, typed recommendation DTOs (OutfitRecommendation, HairstyleResult, GroomingResult, TodayLookRecommendation, etc.), customer-eligible status flag, knowledge version provenance.

### Dependencies
- Module 2: User Model repository ports, OwnerContext, ExplicitStylePreferences, style_profile, preferences JSONB
- Module 3: KnowledgeSource port, CatalogKnowledgeSource, corpus access (`*_access.py`), evaluators (`*_intelligence.py`), dormant guidance gates (K8–K14)
- Module 1: API routers, application use cases, Flutter screens
- Shared: `backend/app/domain/ports/`, `backend/app/domain/value_objects.py`, `backend/app/domain/services/`

### Acceptance criteria
- All eight stages implemented per `DECISION_ENGINE_ARCHITECTURE.md` stage definitions
- Rules-only path works with no AI provider configured (degrades gracefully)
- Published-only knowledge consumed (DEC-032); no synthetic trend evidence; no workbook authority
- Lifecycle isolation preserved (KP3.1R): staged proposals not customer-eligible
- All seven K8–K14 production gates remain dormant (`None`)
- No production trust material configured
- Deterministic: identical inputs → identical outputs

### Failure and uncertainty behavior
- Knowledge missing → `KnowledgeError`, degrade to neutral/empty, never fabricate
- Face attributes absent → `needs_more_data`, `INSUFFICIENT_USER_DATA` rather than invented profile
- Weather unavailable → advisory hint omitted, scoring continues without adjustment
- No legal candidate → honest empty result (`empty_wardrobe`, `missing_required_category`, `no_legal_candidate`)
- Conflicting observations → recorded as conflicts, no silent reconciliation
- Stale evidence → clear lifecycle, no read-time promotion

---

## D1 — Information resolution

### Purpose
Resolve all information entering decisions from Module 2 (User Model), appearance observations, and Module 3 (knowledge snapshot) into a single typed `DecisionContext`.

### Subject coverage
All seven User Model subjects:
1. Understanding the person (identity, name, style DNA)
2. Goals and desired change (appearanceGoals, structuredGoals, G4 desiredChanges/preserveCharacteristics/acceptableTradeoffs)
3. Preferences and style identity (E5A six groups, G4 four groups, preferred occasions)
4. Lifestyle, context and constraints (E6A dailyRoutine/workEnvironment/regularActivities/comfortRequirements/dressRequirements/lifestyleNote)
5. Evidence, confidence and uncertainty (attributeEvidence, facial subjects, image observations, provenance)
6. History, corrections and updates (versioned edits, clears, stale checks, saved recommendations)
7. Behavioral learning and evolution (E7A/E7B/E7C signals, learning controls, cutoff, suppression keys)

### Expected customer value
Decisions grounded in actual stored user information, not guesses. Explicit manual corrections take precedence. Missing info is honest, never inferred.

### Required information
From `backend/app/domain/owner_context.py` (OwnerContext): dailyRoutine, workEnvironment, regularActivities, comfortRequirements, dressRequirements, lifestyleNote, minBudget, maxBudget, budgetCurrency, dailyStylingMinutes, weeklyMaintenanceMinutes.
From `backend/app/domain/style_preferences.py` (ExplicitStylePreferences): preferredAesthetics, dislikedAesthetics, preferredColors, dislikedColors, preferredMaterials, excludedMaterials, preferredPatterns, dislikedPatterns, preferredGarmentCategories, excludedGarmentCategories.
From `backend/app/domain/value_objects.py` (AppearanceProfile): faceShape, skinTone, bodyType, styleType, sourceRunId, face_shape_evidence, hair_beard_observations, skin_body_observations.
From `backend/app/data/catalog.py` (CatalogKnowledgeSource): knowledge_version, look catalogs.

### Required fashion knowledge
None directly — D1 resolves knowledge *references* (version, canonical IDs) that D2/D3 consume.

### Required decision behavior
- Assemble immutable typed context; no decision logic in Context Builder (DECISION_ENGINE_ARCHITECTURE §5.1)
- Only stage that touches repositories via ports
- Decides what is relevant and what is stale/excluded
- Output: single `DecisionContext` value object read by all later stages

### Existing implementation
- `backend/app/ai/engine.py` `_context_summary()` — string-based context summary (not typed, not the Decision Engine's DecisionContext)
- `backend/app/domain/services/analysis_rules.py` `build_context()` — typed `DecisionContext` for hairstyle/grooming only (appearance + preferences + completeness + knowledge_version)
- `backend/app/domain/services/analysis_rules.py` `PersonalizationContext` + `assemble_personalization_context()` / `personalization_context_to_decision_context()` — maps user_state + saved_looks to DecisionContext (hair/beard only)
- `backend/app/application/outfits.py` `derive_canonical_outfit_recommendation()` — resolves occasion, vibe, fit, palette, profile, events into GenerateOutfit input
- `backend/app/application/today.py` `_derive_today_look()` — resolves event, occasion, vibe, fit, palette, weather into scoring input
- `backend/app/domain/owner_context.py` `OwnerContext.from_preferences()` — projects lifestyle + practical constraints
- `backend/app/domain/style_preferences.py` `ExplicitStylePreferences.from_preferences()` — projects six explicit groups
- `backend/app/application/candidate_retrieval.py` — product candidate retrieval
- `backend/app/domain/services/personalization.py` — `UserPersonalizationContext`, `normalize_preferences()`, `build_wardrobe_affinity_context()`

### Dependencies
Module 2 repositories (UserState, WardrobeItem, SavedLook, UserEvent), Module 3 KnowledgeSource, Module 1 application use cases.

### Acceptance criteria
- Typed `DecisionContext` exists as single shared input to all stages
- All seven User Model subjects resolvable
- Explicit clear = empty, not fallback to legacy
- Unknown = absent, never defaulted
- Guest context request/local only, no repository access

### Failure and uncertainty behavior
- Missing preference group → neutral (None), not empty-tuple fallback
- Corrupted preference value → validation error, not silent coercion
- Repository failure → degrade to empty context, never crash pipeline

---

## D2 — Appearance intelligence

### Purpose
Face, hair, beard, skin, body compatibility and feasibility intelligence. Distinguishes observation capability from decision intelligence.

### Face
- **Collected:** faceShape (manual or vision estimate), foreheadHeightCategory, jawlineShape, chinShape, cheekboneProminence, hairlineBoundaryShape (G1–G3 manual self-reports)
- **Stored:** `style_profile` (durable), `facial_profile` (shared MediaPipe proxies, capture status/quality)
- **Resolved:** `AppearanceProfile.faceShape` canonical via `normalize_facial_shape()`; shared face-shape resolution applies scalar precedence
- **Reusable knowledge:** Face-fit maps govern current guidance and scoring (KNOWLEDGE_ARCHITECTURE K6 subject authority)
- **Evaluator input:** `AppearanceProfile` → `recommend_hairstyle()` / `recommend_grooming()` face-shape boosts (`_BOOSTS`, `_GROOMING_BOOSTS`)
- **Decision behavior:** Face-shape boost +0.02 to +0.12 per look; completeness from 4 signals; confidence = 50% completeness + 50% decisiveness
- **Customer output:** HairstyleResult / GroomingResult with top + alternatives, confidence, needs_more_data
- **Missing:** Detailed geometry ranking (forehead, jaw/chin, cheekbones unsupported); G1–G4 descriptors stored only, no scoring/filtering/prompt use; APP-01–04 open

### Hair
- **Collected:** hairType, hairDensity (M1 manual scalars), hairCoveragePattern, hairGrowthDirection, cowlickPresent, hairLengthCm (G2 manual), hairTexture, hairLengthCategory, hairColor, hairlineBoundaryShape, currentHairstyleId (E2A)
- **Stored:** `style_profile` durable; run observations separate until E2C review
- **Resolved:** Via `_appearance_inputs()` in `hairstyle_pilot.py` — stored + observed + conflict detection
- **Reusable knowledge:** Corpus hair payload (`construction_notes`, `construction_class`, `family`, `variation_axes`, `claim_references`) — **NOT consumed** by pilot (M4-2)
- **Evaluator input:** Face shape + preferences only; hair payload unused (code constants in `_BOOSTS`)
- **Decision behavior:** Code-defined constants, not corpus-driven; `recommend_hairstyle()` face-shape switch
- **Customer output:** Hairstyle cards with score, subtitle, styling tips
- **Missing:** Hair corpus payload consumption; K7 internal-only; achievability/styling/maintenance not decision-consumed

### Beard and grooming
- **Collected:** beardPresent, currentBeardStyleId, beardDensity, beardColor, beardLengthCategory, beardCoveragePattern, beardGrowthDirection, beardLengthCm (G2 manual); desired style/density/color (journey request)
- **Stored:** `style_profile` durable; false atomically clears seven dependent fields + evidence
- **Resolved:** Via `grooming_pilot_context.py` `_appearance()` + `OwnerContext`
- **Reusable knowledge:** Grooming corpus (`construction_notes`, `construction_class`, `regions`, `growth`, `maintenance`) — access-read only (`grooming_access` reads `construction_notes`), no customer-facing finding influence (M4-3 partially, M4-1 for grooming)
- **Evaluator input:** Face shape + preferences; `_GROOMING_BOOSTS` code constants
- **Decision behavior:** Same pipeline as hairstyle; `recommend_grooming()` face-shape boosts
- **Customer output:** GroomingResult with top + alternatives
- **Missing:** Beard corpus payload not consumed; beard-independent grooming content separate; APP-05/06/07 open

### Skin
- **Collected:** skinTone (M1 scalar), skinUndertone, skinSurfaceAppearance, skinVisibleTexture, skinToneEvenness (G3 manual)
- **Stored:** `style_profile` durable, separate from observed baseline skinTone
- **Resolved:** Stored only; no extraction
- **Reusable knowledge:** None consumed by decision paths
- **Evaluator input:** None — no current decision path reads skin attributes
- **Decision behavior:** None; profile/display only
- **Customer output:** ProfileView / Skin and Body editor
- **Missing:** No scoring, filtering, prompt, or fit use; APP-08 open; restrictions against unsupported diagnosis preserved

### Body
- **Collected:** bodyShape, heightCm, shoulderWidthCm, chestCircumferenceCm, waistCircumferenceCm, hipCircumferenceCm, neckCircumferenceCm, upperArmCircumferenceCm, thighCircumferenceCm, inseamCm, armLengthCm, torsoLengthCm, torsoLegProportion, shoulderSlope, usualPostureAppearance, bodyProportions (G3 manual)
- **Stored:** `style_profile` durable; ratios derived on read
- **Resolved:** Stored only; no conversion or fit rule
- **Reusable knowledge:** None consumed
- **Evaluator input:** `AppearanceProfile.bodyType` only (passed through, not used in scoring)
- **Decision behavior:** None; display only
- **Customer output:** ProfileView / Skin and Body editor
- **Missing:** No size conversion, automatic shape inference, new fit rule; POL-13/14 open

### Combined appearance
- **Collected:** Face, hair, beard, skin, body attributes + appearance goals + structured goals
- **Stored:** `style_profile` + `structured_goals` + preferences
- **Resolved:** Via `AppearanceProfile` aggregation; `_context_summary()` in engine.py
- **Reusable knowledge:** Face/hair/beard catalog boosts; no cross-domain combined appearance rule
- **Evaluator input:** `AppearanceProfile` → hairstyle/grooming scoring
- **Decision behavior:** Face-shape boosts only; no combined appearance harmony scoring
- **Customer output:** Hairstyle/grooming recommendation cards; wardrobe health cards
- **Missing:** Face-hair-beard relationship scoring; appearance goal → decision influence; current vs desired comparison

---

## D3 — Fashion intelligence

### Purpose
Color, garment, fit, footwear, accessory, outfit composition, aesthetic compatibility intelligence.

### Color intelligence
- **Collected:** preferredColors, dislikedColors (E5A explicit groups)
- **Stored:** `explicit_style_preferences` in preferences JSONB
- **Resolved:** `ExplicitStylePreferences.from_preferences()`; `PersonalizationPreferences.normalize_preferences()`
- **Reusable knowledge:** FFO color schema, canonical color codes, `_NEUTRAL_COLOR_CODES`, `_PALETTE_COLOR_SETS` (monochrome/warm/cool)
- **Evaluator input:** `score_outfit_candidate()` `_palette_points()` (+5 if all known colors in palette); `personalization.py` `score_product_candidate()` color match (+8)
- **Decision behavior:** Soft scoring signal only, never a filter; neutral if unknown/absent
- **Customer output:** Color harmony reasons in outfit recommendations; For You color preference match
- **Missing:** Disliked colors context-only (no filter/penalty); no contextual lighting/finish conditions (K9 open)

### Garment and fit intelligence
- **Collected:** preferredFitsByCategory, clothingSizes, legacy fit (preferences); wardrobe item fit/fit_confidence (per-item)
- **Stored:** preferences JSONB + wardrobe item rows
- **Resolved:** `resolve_operational_fit()` in `garment_access.py`; `_usable_fit_evidence()` in `analysis_rules.py` (confidence >= 0.6 gate)
- **Reusable knowledge:** FFO garment/fit/textile/pattern/silhouette schemas (27 registered schemas); `SUBJECT_RULES` in garment_access.py
- **Evaluator input:** `score_outfit_candidate()` `_fit_points()` (+5 if all members with usable evidence match requested class); `candidate_favorite_points()` (+5 per favorite)
- **Decision behavior:** Soft signal only; `tailored` unmapped (unsupported → neutral); generation untouched
- **Customer output:** Fit reasons in outfit recommendations; wardrobe item fit display
- **Missing:** Physical fit prerequisites incomplete (K10 open); no size conversion; garment construction payload unused (M4-1)

### Footwear intelligence
- **Collected:** Wardrobe footwear items; occasion codes
- **Stored:** Wardrobe item rows
- **Resolved:** Via wardrobe item iteration; category filtering ("footwear")
- **Reusable knowledge:** FFO footwear schema; K11 subtype rules
- **Evaluator input:** Footwear category in outfit generation skeletons; `_CATEGORY_OCCASIONS` includes footwear for casual/office/travel
- **Decision behavior:** Footwear part of candidate skeletons; no structured attribute consumption (M4-3)
- **Customer output:** Footwear in outfit composition cards
- **Missing:** Footwear term payload ignored by K11 subtype resolution (R4/R5)

### Accessory intelligence
- **Collected:** Wardrobe accessory items; preferred/excluded garment categories (G4)
- **Stored:** Wardrobe item rows + preferences
- **Resolved:** Via wardrobe item iteration; category filtering ("accessories")
- **Reusable knowledge:** FFO accessory schema; accessory terms and pairings
- **Evaluator input:** Accessory category in candidate skeletons; `_COMPATIBLE_PAIRINGS` includes accessories
- **Decision behavior:** Accessory part of candidate generation/skeletons
- **Customer output:** Accessory in outfit composition
- **Missing:** No structured construction representation (belt width/formality, tie folds) — M4-8; unrepresentable even if collected

### Complete outfit intelligence
- **Collected:** Wardrobe items, occasion, fit, palette, mood, seed, preferred item ids, weather
- **Stored:** Wardrobe, preferences, saved looks (outfit source_context)
- **Resolved:** `derive_canonical_outfit_recommendation()` / `GenerateOutfit.derive_with_reason()` → `generate_outfit_candidates` → `score_outfit_candidate` → `rank_outfit_candidates` → `select_best_outfit_candidate`
- **Reusable knowledge:** `_PALETTE_MAP_VERSION`, `_FIT_MAP_VERSION`, `_CATEGORY_OCCASIONS`, `_CATEGORY_FORMALITY`, `_COMPATIBLE_PAIRINGS`, `CANDIDATE_SKELETONS`
- **Evaluator input:** Full scoring pipeline (compatibility 0–70 + preference 0–15 + favorite 0–15 + feedback -6/+6 + wear 0–2 + weather -10/+10 = 0–100)
- **Decision behavior:** Deterministic generate→score→rank→select; seed selects index; no LLM ranking
- **Customer output:** OutfitRecommendation with components, reasons, color_harmony, body_fit, occasion_match, style_score_impact, improvement_suggestion
- **Missing:** Formula vs decision principle split not represented (M4-7); no cross-domain outfit knowledge consumption

### Aesthetic intelligence
- **Collected:** preferredAesthetics, dislikedAesthetics (E5A); styleType archetype
- **Stored:** `explicit_style_preferences` + style_profile
- **Resolved:** `normalize_preferences()` → `PersonalizationPreferences`; `resolve_vibe_attributes()` in vibe_mapping.py
- **Reusable knowledge:** FFO aesthetic/culture terms; vibe labels
- **Evaluator input:** `personalization.py` style profile match (+15 aesthetic, +10 occasion); vibe attributes for outfit palette/fit resolution
- **Decision behavior:** Soft match only; disliked aesthetics context-only (no penalty)
- **Customer output:** For You aesthetic scoring; Today vibe styling
- **Missing:** Exact equivalence vs affinity open (K12); no aesthetic ranking in Outfit/Today

### Materials and construction knowledge
- **Collected:** preferredMaterials, excludedMaterials (E5A); wardrobe item material
- **Stored:** preferences + wardrobe rows
- **Resolved:** `ExplicitStylePreferences`; `garment_access.py` concept_identity
- **Reusable knowledge:** FFO material/textile schemas; `_NATURAL_MATERIAL_CODES`, `_WARM_INSULATING_MATERIALS`, `_BREATHABLE_LIGHT_MATERIALS`, `_WATER_VULNERABLE_MATERIALS`, `_WATER_RESISTANT_MATERIALS`, `_WIND_RESISTANT_MATERIALS`
- **Evaluator input:** `_material_points()` (+5 if all known materials natural); `_weather_points()` material-based adjustments
- **Decision behavior:** Soft signal only; unknown never a material
- **Customer output:** Material consistency in scoring; weather advisory
- **Missing:** Construction depth, measures, ease, physical fit evidence (K10 open); garment construction payload unused (M4-1)

### Cross-domain fashion relationships
- **Collected:** None directly
- **Stored:** FFO relationship documents (62 relationships)
- **Resolved:** `concept_relationships()` in garment_access.py; `ffo_bridge.py` ProductFfoBridgeResult
- **Reusable knowledge:** FFO relationship types; alias configuration (canonical_aliases.json)
- **Evaluator input:** FFO concept bridge for product→FFO concept mapping (personalization.py `_exact_bridge_ids`)
- **Decision behavior:** Exact/equivalent concepts only; approximate heuristic matches excluded
- **Customer output:** FFO concept grounding in personalization scoring
- **Missing:** Thin cross-domain graph (62 relationships); no semantic fashion relationship scoring

---

## D4 — Personalization

### Purpose
Apply user goals, preferences, exclusions, comfort, prior choices, saved looks, feedback, learning controls to decisions.

### Subject coverage
- User goals: appearanceGoals (text), structuredGoals (category/subject/outcome/priority/date/criteria/status), G4 desiredChanges/preserveCharacteristics/acceptableTradeoffs
- Desired appearance: styleType, styleDNA
- Style identity: preferredAesthetics, style archetype
- Positive preferences: E5A six groups + G4 four groups
- Negative preferences: dislikedAesthetics, dislikedColors, excludedMaterials, dislikedPatterns, excludedGarmentCategories
- Explicit exclusions: same as negative preferences (context only, no enforcement)
- Comfort: comfortRequirements, maintenancePreference, dailyStylingMinutes, weeklyMaintenanceMinutes
- Previous choices: saved looks (outfit source_context)
- Favorite items: wardrobe isFavorite flags
- Saved looks: saved_looks table with source_context
- Discovery interactions: saved looks, feedback events, wear events
- Feedback: like/dislike ratings, feedback_context
- Learning controls: learningControls JSONB, cutoff, suppression keys

### Expected customer value
Same user context → same recommendations; different users → different results based on explicit stored preferences.

### Required information
From Module 2: preferences JSONB, style_profile, saved_looks, feedback_events, wear_events, activity_days, learning_controls.
From Module 3: KnowledgeSource for catalog validation of saved look IDs.

### Required fashion knowledge
Catalog look codes (hairstyle/grooming) for saved look validation; FFO concepts for product personalization.

### Required decision behavior
- Hard constraints at Filtering; soft preferences at Scoring
- Explicit group present wins over legacy representation; cleared = empty, no fallback
- Disliked/excluded groups context-only (no hard exclusion, no negative scoring) — POL-17/18 open
- Inferred signals never promoted into explicit preferences
- Feedback bounded: like +4 exact/+2 similar (cap +6), dislike -4 exact/-2 similar (floor -6), wear +2 exact/+1 similar (cap +2)
- Preference contribution +0.05 per distinct preferred item, cap +0.15
- Favorite +5 per item, cap +15

### Existing implementation
- `backend/app/application/for_you.py` `PersonalizeForYou` — full personalization pipeline: context resolution → hard criteria → candidate retrieval → `rank_personalized_candidates()` → pagination
- `backend/app/domain/services/personalization.py` — `score_product_candidate()` (0–100: preference 40 + style 25 + wardrobe 20 + budget 15), `rank_personalized_candidates()`
- `backend/app/application/discover.py` `GetForYouFeed` — +0.03 saved look boost on catalog ranking
- `backend/app/application/outfits.py` `GenerateOutfit` — preferred_item_ids from request (not from saved_looks)
- `backend/app/domain/services/analysis_rules.py` `resolve_preferred_item_ids()`, `preference_contribution()`, `build_feedback_context()`, `candidate_preference_points()`, `candidate_feedback_points()`, `candidate_wear_points()`
- `backend/app/domain/learning_controls.py` — `owner_learning_controls()`, `LearningControls`
- `backend/app/domain/behavioral_evidence.py` — E7A/E7B/E7C behavioral evidence

### Dependencies
Module 2 repositories (UserState, WardrobeItem, SavedLook, Feedback, WearEvent, LearningSignal), Module 3 KnowledgeSource, candidate_retrieval.

### Acceptance criteria
- Authenticated only; guest never queries repositories
- Hard filters before scoring
- Missing preferences neutral (0 points), never penalized/rewarded
- Deterministic tie-breaking: score desc → created_at desc → product_id asc
- No fabricated popularity/trend/interaction signals

### Failure and uncertainty behavior
- Repository failure → degrade to guest context (empty wardrobe, no preferences)
- Learning disabled → no feedback/wear signals
- Contradictory preferences → rejected at write time, no read-time reconciliation

---

## D5 — Contextual intelligence

### Purpose
Consume occasion, activity, weather, climate, location, budget, lifestyle, mobility, comfort, maintenance, dress requirements, wardrobe availability, product availability, temporary constraints.

### Subject coverage
- Occasion: preferredOccasions (durable), current occasion (request temporary), dated events (owner event rows)
- Activity: regularActivities (E6A), requested_activity (grooming context)
- Weather: WeatherContext from WeatherProvider (coarse location, condition, temperature, precipitation, wind)
- Climate: climate terms in FFO (6 climate terms unmapped — KE0 finding)
- Location: weather_location in user settings; MAJOR_CITIES centroids
- Budget: minBudget, maxBudget, budgetCurrency (E6B); Discovery INR request cap (separate)
- Lifestyle: dailyRoutine, workEnvironment, regularActivities, comfortRequirements, dressRequirements, lifestyleNote (E6A)
- Mobility: not represented
- Comfort: comfortRequirements (E6A), maintenancePreference
- Maintenance effort: dailyStylingMinutes, weeklyMaintenanceMinutes (E6B)
- Dress requirements: dressRequirements (E6A)
- Wardrobe availability: owned wardrobe items
- Product availability: CatalogProductRecord.availability
- Temporary constraints: request occasion/fit/palette/mood/seed/weather_context

### Expected customer value
Occasion-appropriate, weather-aware, budget-conscious recommendations that reflect the customer's current situation.

### Required information
From Module 2: preferences (occasions, lifestyle, budget, maintenance), user events, wardrobe, settings (weather location).
From Module 3: occasion terms (KNOWLEDGE_OCCASIONS), climate terms.
From external: WeatherProvider (port only, no provider code in domain).
From Module 1: request parameters (occasion, city, lat/lon, vibe, keep_ids, replace_id, rank).

### Required fashion knowledge
Occasion-to-category mappings (`_CATEGORY_OCCASIONS`), season maps, weather-appropriate materials.

### Required decision behavior
- Occasion as scoring signal (`_occasion_points()` +5 if one requested occasion suits every member)
- Weather as advisory soft adjustment only (`_weather_points()` clamped [-10,+10]); never filters/rejects/vetoes
- Budget as hard filter (ProductFilterCriteria max_price/min_price/currency) + soft adherence score
- Event type code consumed only (not event details)
- Temporary occasion/event/weather context enters through existing consumer seams; retains prior precedence

### Existing implementation
- `backend/app/application/today.py` — event resolution, occasion resolution (`resolve_effective_occasions`), weather location resolution (`resolve_weather_location`), WeatherProvider integration
- `backend/app/application/outfits.py` — occasion, fit, palette, weather_context in GenerateOutfit
- `backend/app/domain/services/analysis_rules.py` — `_occasion_points()`, `_weather_points()`, palette/fit scoring
- `backend/app/domain/ports/external.py` — WeatherProvider port + WeatherError types
- `backend/app/domain/lifestyle.py` — E6A lifestyle choices
- `backend/app/domain/owner_context.py` — OwnerContext (lifestyle + budget + maintenance)
- `backend/app/data/catalog.py` — KNOWLEDGE_OCCASIONS (9 codes), OCCASION_TO_LOOK

### Dependencies
WeatherProvider port (infrastructure implements), UserState repository, UserEvent repository, WardrobeItem repository.

### Acceptance criteria
- Weather failure → graceful fallback to baseline (no crash)
- Missing weather → absent, not defaulted
- Weather never overrides user intent, occasion, or pinned items
- Event type code only consumed; no event detail influence

### Failure and uncertainty behavior
- Weather provider unavailable → weather_context = None, scoring continues
- Unknown condition → neutral 0.0 adjustment
- Missing location → None, weather omitted cleanly

---

## D6 — Recommendation intelligence

### Purpose
Candidate generation, filtering, scoring, ranking, alternatives, outfit composition, recommendation persistence, failure handling, no-result handling.

### Subject coverage
- Candidate sources: wardrobe items (owned), catalog products, hairstyle/grooming look catalogs
- Candidate construction: `generate_outfit_candidates()` (skeletons: tops+bottoms mandatory, up to 5 categories, max 3 reps per category, cap 25); `retrieve_hairstyle_looks()` / `retrieve_grooming_looks()`
- Retrieval: KnowledgeSource port, wardrobe repository pagination, candidate_retrieval
- Filtering: `filter_candidates()` (excluded look IDs), `candidate_filters.py` `filter_candidate()` (category/subcategory/brand/price/currency/availability/images/materials/colors/fits/silhouettes/FFO concepts/text search)
- Compatibility: `_COMPATIBLE_PAIRINGS`, category-level gate (`_skeleton_compatible`)
- Scoring: `score_outfit_candidate()` (0–100 bounded), `score_product_candidate()` (0–100 personalization), hairstyle/grooming scoring (0–1 capped)
- Ranking: `rank_outfit_candidates()` (score desc → item count desc → canonical IDs asc), `rank_personalized_candidates()` (score desc → created_at desc → product_id asc), `rank_candidates()` (hairstyle/grooming score desc)
- Alternatives: `select_outfit_alternatives()` (ranked[1:3]), hairstyle/grooming alternatives[0]
- Outfit composition: `_OUTFIT_SLOT_ORDER` (tops/bottoms/outerwear/footwear/accessories), `OutfitCandidate` buckets
- Recommendation persistence: `SaveOutfit` (UC-30, source_context="outfit"), DEC-010 fail-closed validation
- Failure handling: `empty_wardrobe`, `missing_required_category`, `no_legal_candidate` typed empty reasons; `ai_failure()` 503 on engine failure
- No-result handling: 204 with X-Outfit-Empty-Reason header; 404 for today's look

### Expected customer value
Reliable, deterministic recommendations with honest failure modes and clear alternatives.

### Required information
From Module 2: wardrobe items, saved looks, preferences, feedback, wear history.
From Module 3: look catalogs, FFO concepts.
From Module 1: request parameters (occasion, fit, palette, mood, seed, preferred_item_ids, weather).

### Required fashion knowledge
Look catalogs (scoreSeed, reasons, stylingTips, maintenance, bestFor), FFO concepts, outfit skeletons.

### Required decision behavior
- Deterministic generate→score→rank→select pipeline
- No second engine, no second scoring (reused verbatim across UC-16/28/29/30)
- Seed selects stable index into ranked list; absent → winner
- Feedback/wear signals bounded and deterministic
- Weather advisory only
- Saved look boost +0.03 (For You) / +0.03 per saved look (hairstyle/grooming)

### Existing implementation
- `backend/app/application/outfits.py` — `GenerateOutfit`, `SaveOutfit`, `SwapOutfitSlot`, `GetOutfitCandidates`, `ComposeOutfits`
- `backend/app/application/today.py` — `GetTodayLook`, `RegenerateTodayLook`
- `backend/app/application/discover.py` — `GetLookFeed`, `GetLookDetail`, `GetForYouFeed`
- `backend/app/application/complete_looks.py` — `AssembleCompleteLooks`
- `backend/app/ai/tools.py` — `derive_canonical_outfit_recommendation()`, `recommend_outfit()`, `recommend_hairstyle()`, `recommend_grooming()`, `wardrobe_summary()`, `daily_tip()`
- `backend/app/ai/engine.py` — `handle()` (assistant orchestration), `_cards_from()`
- `backend/app/domain/services/analysis_rules.py` — full scoring/ranking/generation pipeline
- `backend/app/domain/services/grooming_rules.py` — grooming pipeline (shadow copy, zero production callers)
- `backend/app/domain/services/candidate_filters.py` — product filtering
- `backend/app/domain/services/personalization.py` — product personalization scoring/ranking

### Dependencies
All Module 2 repositories, Module 3 KnowledgeSource, candidate_retrieval, object storage (for image URLs).

### Acceptance criteria
- Byte-identical repeated calls over unchanged inputs (TRX-2)
- No writes anywhere (READ/DERIVE only)
- Typed empty reasons, never 404 for missing event alone
- Fail-closed component validation (DEC-010)
- Owner-scoped lookups (OW-1, 404-not-403)

### Failure and uncertainty behavior
- Engine failure → 503 `ai_failure()` (no internals leaked)
- No legal candidate → typed empty reason, 204/404 per surface
- Repository failure → degrade gracefully (empty context, no crash)

---

## D7 — Explanation intelligence

### Purpose
Grounded why/why-not explanations from actual evaluated factors and retrieved knowledge.

### Subject coverage
- Why a candidate was recommended: score signal breakdown, palette/fit/occasion/preference/favorite/feedback/wear/weather hits
- Why another was excluded: filtering criteria (excluded look IDs, hard filters)
- Which constraints mattered: occasion, fit, palette, budget, availability
- What information remains unknown: needs_more_data, confidence < 0.5 disclaimers, sparse/partial data availability
- What alternatives are available: ranked alternatives, outfit composition alternatives
- What practical actions are required: improvement_suggestion, missing categories, maintenance tips

### Expected customer value
Truthful explanations that users can trust; no fabricated reasons; clear uncertainty signaling.

### Required information
Score breakdown from each candidate, filtering criteria applied, knowledge catalog reasons, confidence level, data availability.

### Required fashion knowledge
Catalog reasons (hairstyle/grooming `reasons` arrays), styling tips, maintenance, bestFor.

### Required decision behavior
- Explanations grounded in score signals only (never invented, never LLM-authored structure)
- LLM may enrich wording only (text enrichment, BA-8)
- Reason strings emitted only when score term actually contributed (> 0)
- Uncomputable degrades to "no reason" — never fabricated
- Confidence disclaimers when < 0.5

### Existing implementation
- `backend/app/domain/services/analysis_rules.py` `build_explanations()` (hairstyle), `build_grooming_explanations()` (grooming) — reasons from catalog + face_match_reason
- `backend/app/application/outfits.py` `_to_recommendation()` — reasons: occasion, coverage, palette, fit, preferred item, favorite, occasion match, feedback, wear
- `backend/app/application/today.py` `_to_recommendation()` — reasons: occasion label, vibe, coverage, favorite
- `backend/app/application/discover.py` `_ranked_catalog()` — reasons from catalog look entries
- `backend/app/ai/tools.py` `_safe_subtitle()` — face-aware subtitle selection
- `backend/app/ai/engine.py` — `llm_backend.enrich_stylist_recommendation()` / `enrich_reply()` (text-only enrichment)

### Dependencies
Catalog knowledge (reasons), score breakdowns, context.

### Acceptance criteria
- Every reason traceable to a score signal or catalog reason
- LLM never changes structure, scores, rank, or DTO shape
- Missing info → honest disclaimer, not invention

### Failure and uncertainty behavior
- No catalog reason → use description fallback
- Confidence low → append disclaimer text
- LLM unavailable → base text unchanged, provenance marked unavailable

---

## D8 — Shared decision quality

### Purpose
Shared decision contracts, feature-specific deduplication, cross-feature consistency, knowledge version handling, lifecycle-safe retrieval, eligibility enforcement, evidence traceability, failure behavior, deterministic testing, feedback integration, regression protection.

### Subject coverage
- Shared contracts: DecisionContext, ScoredCandidate, Explanation, OutfitRecommendation, HairstyleResult, GroomingResult, TodayLookRecommendation
- Feature-specific duplication: outfit scoring duplicated across engine.py/tools.py/outfits.py/today.py (same functions, different call sites)
- Cross-feature consistency: same `score_outfit_candidate()`/`rank_outfit_candidates()` used by UC-16/28/29/30
- Knowledge version handling: `knowledge_version` (KNOWLEDGE_VERSION="1.1") + `OI_KNOWLEDGE_VERSION="1.0"` combined via `knowledge_provenance()`
- Lifecycle-safe retrieval: published-only (View A), staged proposals isolated (View B), customer eligibility disabled
- Eligibility enforcement: `corpus.is_customer_evidence()`, `corpus.is_rankable()`, `customer_eligible` flag on all projections
- Evidence traceability: `claim_reference()` in garment_access.py, `lookup_claim()` in grooming_access.py, receipt snapshots in ffo_semantic.py
- Failure behavior: KnowledgeError, fail-closed gates, graceful degradation
- Deterministic testing: pure functions, no I/O, no randomness, no timestamps as tie-breaks
- Feedback integration: `build_feedback_context()`, `candidate_feedback_points()`, `candidate_wear_points()` — read-only, never persists
- Regression protection: existing test suites (importer 52 passed, lifecycle 4 passed, 181 regressions)

### Expected customer value
Consistent recommendations across all customer features; trustworthy knowledge sourcing; safe handling of unreviewed knowledge.

### Required information
Knowledge version, corpus digest, claim references, evidence, eligibility flags, receipt bundles.

### Required fashion knowledge
FFO corpus with status (draft/reviewed/published/deprecated), provenance, confidence, claim references.

### Required decision behavior
- No unapproved staged proposals as production knowledge
- All seven K8–K14 gates dormant (None)
- No production TrustAnchor or receipt bundle
- Published digest `88bbc3ea…8083`, full digest `6836d8e7…9b98`
- 489 corpus docs: 66 published / 9 reviewed / 414 draft
- 431 claims: 0 reviewed

### Existing implementation
- `backend/app/data/ffo/corpus.py` — `is_customer_evidence()`, `is_rankable()`, `validate_document()`, `build_index()`, `content_digest()`
- `backend/app/data/ffo/approval_receipts.py` — `ApprovalReceipt`, `ReceiptBundleResult`, `load_receipt_bundle()`, `verify_receipt_bundle_data()` (test-only TrustAnchor)
- `backend/app/application/knowledge_gates.py` — `resolve_verified_domain_gate()`, `inspect_guidance_gate_dormancy()` (all 7 gates dormant)
- `backend/app/domain/services/ffo_semantic.py` — `SemanticIndex` with `receipt_snapshot_digest`, stale rejection
- `backend/app/data/ffo/grooming_access.py` — `grooming_profile()` with `customer_eligible` flag
- `backend/app/data/ffo/garment_access.py` — `concept_identity()` with `customer_eligible` flag
- `backend/app/domain/services/ffo_bridge.py` — `ProductFfoBridgeResult` with `canonical_ids`, `mapping_kind`, `exact_canonical_ids`

### Dependencies
Corpus, approval receipts, knowledge gates, all `*_access.py` modules.

### Acceptance criteria
- Staged proposals never customer-eligible
- All 7 gates remain None (HTTP 503 knowledge_unavailable)
- No production trust material
- Deterministic: identical inputs → identical outputs
- Evidence traceable to claim references

### Failure and uncertainty behavior
- Unreviewed knowledge → excluded (not customer-eligible)
- Missing receipt bundle → fail-closed (None)
- Stale snapshot → ValueError rejection
- Knowledge unavailable → honest status, never fabricated

---

## D0–D8 package summary

| Package | Core files | Status | Primary consumers |
|---|---|---|---|
| D0 | `DECISION_ENGINE_ARCHITECTURE.md` | Architecture doc | All |
| D1 | `analysis_rules.py` (build_context), `owner_context.py`, `style_preferences.py`, `engine.py` (_context_summary) | Partial (typed context exists for hair/grooming only) | All stages |
| D2 | `analysis_rules.py` (recommend_hairstyle/grooming), `tools.py` (recommend_hairstyle/grooming), `value_objects.py` (AppearanceProfile) | Implemented (hair/beard only; skin/body display-only) | Hairstyle, Grooming, Stylist |
| D3 | `analysis_rules.py` (outfit scoring), `garment_access.py`, `grooming_access.py`, `catalog.py` | Implemented (outfit scoring); construction knowledge unused | Outfit, Today, Discovery, Wardrobe |
| D4 | `personalization.py`, `for_you.py`, `discover.py` (GetForYouFeed), `learning_controls.py` | Implemented (product personalization + saved look boost) | Discovery, For You |
| D5 | `today.py` (weather/occasion), `outfits.py` (occasion/fit/palette), `analysis_rules.py` (_occasion_points/_weather_points) | Implemented (advisory only) | Today, Outfit, Discovery |
| D6 | `outfits.py` (GenerateOutfit/SaveOutfit), `today.py` (GetTodayLook), `discover.py` (feeds), `tools.py` (assistant tools), `engine.py` (handle) | Implemented (all surfaces) | All customer features |
| D7 | `analysis_rules.py` (build_explanations), `outfits.py` (_to_recommendation reasons), `tools.py` (_safe_subtitle), `engine.py` (llm enrichment) | Implemented (grounded reasons + text enrichment) | All customer features |
| D8 | `corpus.py`, `approval_receipts.py`, `knowledge_gates.py`, `ffo_semantic.py`, `garment_access.py`, `grooming_access.py` | Implemented (dormant gates, customer eligibility flags) | All |
