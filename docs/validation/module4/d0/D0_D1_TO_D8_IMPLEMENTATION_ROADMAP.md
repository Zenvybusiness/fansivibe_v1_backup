# D0 — D1 to D8 Implementation Roadmap

**Status:** Read-only investigation output. No code changes.
**Purpose:** Prioritized implementation sequence for D1–D8 packages.
**Source:** Actual repository inspection, KP6 handoff, DECISION_ENGINE_ARCHITECTURE.md.

---

## Implementation principles

- Rules-first deterministic pipeline; AI is additive (text enrichment only)
- Preserve all existing working capabilities; no second engine; no second scoring
- Do not pre-design every production implementation detail
- Do not activate production guidance; all 7 K8–K14 gates remain None
- Do not consume unapproved staged proposals as production knowledge
- Customer eligibility disabled throughout

---

## D1 — Information resolution (first package)

### Exact scope
Define and implement a single shared typed `DecisionContext` value object covering:
- All seven User Model subjects (identity, goals, preferences, lifestyle, evidence, history, learning)
- Appearance profile (face, hair, beard, skin, body)
- Knowledge snapshot reference (version, canonical IDs)
- Guest vs authenticated context separation

### Existing reusable implementation
- `backend/app/domain/services/analysis_rules.py` — `DecisionContext`, `build_context()`, `PersonalizationContext`, `assemble_personalization_context()`, `personalization_context_to_decision_context()` (hair/beard only)
- `backend/app/domain/owner_context.py` — `OwnerContext.from_preferences()` (lifestyle + practical)
- `backend/app/domain/style_preferences.py` — `ExplicitStylePreferences.from_preferences()` (six explicit groups)
- `backend/app/domain/value_objects.py` — `AppearanceProfile`
- `backend/app/data/catalog.py` — `CatalogKnowledgeSource` (knowledge_version, look catalogs)

### Missing components
- Shared `DecisionContext` used by all tasks (currently hair/grooming only)
- Context assembly for all seven User Model subjects (currently per-task)
- Guest context isolation (no repository access)
- Context immutability and staleness/exclusion logic

### Dependencies
- Module 2 repositories (UserState, WardrobeItem, SavedLook, UserEvent, Feedback, WearEvent, LearningSignal)
- Module 3 KnowledgeSource (for knowledge_version reference only)

### Required architecture decisions
- None — D1 builds on existing OwnerContext and ExplicitStylePreferences contracts
- Exact `DecisionContext` field shape decided at implementation (per DECISION_ENGINE_ARCHITECTURE §10)

### Proposed work packages
- **D1.1:** Define shared `DecisionContext` dataclass (all seven subjects + appearance + knowledge version)
- **D1.2:** Implement context assembly from User Model repositories (owner-scoped)
- **D1.3:** Implement guest context (request/local only, no repository access)
- **D1.4:** Wire context into existing hairstyle/grooming pipelines (replace per-task context)
- **D1.5:** Unit tests for context assembly (missing/cleared/unknown handling)

### Files likely affected
- `backend/app/domain/services/analysis_rules.py` (DecisionContext, build_context)
- `backend/app/domain/owner_context.py` (no change — reuse)
- `backend/app/domain/style_preferences.py` (no change — reuse)
- `backend/app/domain/value_objects.py` (AppearanceProfile — no change — reuse)
- New tests: `backend/tests/test_decision_context.py`

### Required tests
- Missing preference group → neutral (None), not empty-tuple
- Explicitly cleared group → empty tuple, no legacy fallback
- Unknown → absent, not defaulted
- Guest context → no repository access
- Identical inputs → identical context (deterministic)

### Acceptance criteria
- Single `DecisionContext` type used by all stages
- All seven User Model subjects resolvable
- Explicit clear = empty, not fallback
- Unknown = absent, never defaulted
- Guest context request/local only

### Production restrictions
- No production trust material
- No schema changes
- No knowledge publication
- Customer eligibility disabled

---

## D2 — Appearance intelligence

### Exact scope
Face, hair, beard, skin, body compatibility and feasibility intelligence consuming corpus hair/beard payloads instead of code constants.

### Existing reusable implementation
- `backend/app/domain/services/analysis_rules.py` — `recommend_hairstyle()`, `recommend_grooming()`, face-shape boosts (`_BOOSTS`, `_GROOMING_BOOSTS`), `derive_confidence()`
- `backend/app/data/catalog.py` — `HAIRSTYLE_LOOKS`, `GROOMING_LOOKS` (scoreSeed, reasons, stylingTips, maintenance, bestFor)
- `backend/app/data/ffo/grooming_access.py` — `grooming_profile()` (construction, regions, growth, maintenance, customer_eligible)
- `backend/app/ai/tools.py` — `recommend_hairstyle()`, `recommend_grooming()`

### Missing components
- Corpus hair payload consumption (construction_notes, construction_class, family, variation_axes) — M4-2
- Corpus grooming payload consumption (construction_notes, regions, growth) — M4-1 partial
- Skin/body decision consumption (currently display-only)

### Dependencies
- D1 (shared DecisionContext)
- Module 3 corpus access (`grooming_access`, `corpus`)

### Required architecture decisions
- None for D2 (builds on existing pipeline); hair/beard payload keys agreed with Module 3

### Proposed work packages
- **D2.1:** Consume corpus hair payload in scoring (replace _BOOSTS code constants)
- **D2.2:** Consume corpus grooming payload in scoring
- **D2.3:** Skin/body remain display-only (no decision consumption) — document as intentional gap
- **D2.4:** Unit tests for face-shape boosts from corpus

### Files likely affected
- `backend/app/domain/services/analysis_rules.py` (_BOOSTS, _GROOMING_BOOSTS, score_candidates/score_grooming_candidates)
- `backend/app/data/ffo/grooming_access.py` (no change — reuse)
- New tests: `backend/tests/test_appearance_scoring.py`

### Required tests
- Face-shape boost from corpus payload matches expected values
- Missing face shape → needs_more_data, no defaulting
- Hair/beard corpus payload consumed; code constants replaced

### Acceptance criteria
- Corpus hair/beard payload consumed instead of code constants (M4-2, M4-1 partial)
- Face shape unknown → needs_more_data
- Skin/body remain display-only (documented intentional gap)

### Production restrictions
- No skin/body diagnosis (APP-08 open)
- No unsupported facial geometry ranking (APP-01–04 open)
- Customer eligibility: published-only knowledge

---

## D3 — Fashion intelligence

### Exact scope
Color, garment, fit, footwear, accessory, outfit composition, aesthetic compatibility intelligence consuming corpus knowledge.

### Existing reusable implementation
- `backend/app/domain/services/analysis_rules.py` — `generate_outfit_candidates()`, `score_outfit_candidate()`, `rank_outfit_candidates()`, `select_best_outfit_candidate()`, `select_outfit_alternatives()`, `compute_clothing_intelligence()`, `compute_outfit_intelligence()`
- `backend/app/data/ffo/garment_access.py` — `concept_identity()`, `resolve_garment_concept()`, `resolve_operational_fit()`, `claim_reference()`, `subject_claims()`, `subject_coverage()`
- `backend/app/data/catalog.py` — `_PALETTE_COLOR_SETS`, `_NATURAL_MATERIAL_CODES`, `_CATEGORY_OCCASIONS`, `_CATEGORY_FORMALITY`, `_COMPATIBLE_PAIRINGS`, `CANDIDATE_SKELETONS`
- `backend/app/application/outfits.py` — `GenerateOutfit`, `SaveOutfit`, `SwapOutfitSlot`, `GetOutfitCandidates`, `ComposeOutfits`
- `backend/app/application/today.py` — `GetTodayLook`, `RegenerateTodayLook`

### Missing components
- Garment construction payload consumption (M4-1)
- Footwear term payload consumption (M4-3)
- Accessory construction representation (M4-8, schema decision needed)
- Formula vs decision principle representation (M4-7)

### Dependencies
- D1 (shared DecisionContext)
- Module 3 garment_access, corpus

### Required architecture decisions
- Accessory construction representation (M4-8, RG-06) — architecture decision before implementation
- Formula vs decision principle split (M4-7) — principles live as rules, not formulas[]

### Proposed work packages
- **D3.1:** Consume garment construction knowledge in fit scoring (M4-1)
- **D3.2:** Consume footwear term payload in scoring (M4-3)
- **D3.3:** Document accessory construction gap; do not implement schema extension (M4-8)
- **D3.4:** Document formula vs decision principle split; principles as rules (M4-7)
- **D3.5:** Unit tests for outfit scoring with knowledge consumption

### Files likely affected
- `backend/app/domain/services/analysis_rules.py` (_fit_points, _material_points, _season_points, _formality_points, _occasion_points, _palette_points)
- `backend/app/data/ffo/garment_access.py` (no change — reuse)
- New tests: `backend/tests/test_fashion_scoring.py`

### Required tests
- Garment construction affects fit scoring
- Footwear category in skeletons; no term payload consumption (documented)
- Accessory construction unrepresentable (documented gap)
- Formula vs decision principle separate (documented)

### Acceptance criteria
- Garment construction consumed in scoring (M4-1)
- Footwear category in skeletons (M4-3 category-level; term payload documented gap)
- Accessory construction gap documented (M4-8)
- Formula vs decision principle separate (M4-7)

### Production restrictions
- No schema extension for accessory construction (M4-8)
- No formula consumption (M4-7)
- Published-only knowledge

---

## D4 — Personalization

### Exact scope
Apply user goals, preferences, exclusions, comfort, prior choices, saved looks, feedback, learning controls to decisions.

### Existing reusable implementation
- `backend/app/domain/services/personalization.py` — `normalize_preferences()`, `build_wardrobe_affinity_context()`, `score_product_candidate()`, `rank_personalized_candidates()`
- `backend/app/application/for_you.py` — `PersonalizeForYou`
- `backend/app/application/discover.py` — `GetForYouFeed` (+0.03 saved look boost)
- `backend/app/domain/services/analysis_rules.py` — `build_feedback_context()`, `preference_contribution()`, `candidate_preference_points()`, `candidate_feedback_points()`, `candidate_wear_points()`, `resolve_preferred_item_ids()`
- `backend/app/domain/learning_controls.py` — `owner_learning_controls()`, `LearningControls`
- `backend/app/domain/style_preferences.py` — `ExplicitStylePreferences`

### Missing components
- Disliked/excluded preference enforcement (context-only; POL-17/18 open)
- Structured goals consumption (POL-15 open)
- Lifestyle (E6A) in decisions (consumer wiring deferred)

### Dependencies
- D1 (shared DecisionContext)
- Module 2 repositories (preferences, saved_looks, feedback, wear, learning_controls)

### Required architecture decisions
- None (POL-15/17/18 remain open; do not pre-decide)

### Proposed work packages
- **D4.1:** Document disliked/excluded as context-only (no enforcement)
- **D4.2:** Document structured goals gap (POL-15 open)
- **D4.3:** Document lifestyle gap (E6A consumer wiring deferred)
- **D4.4:** Unit tests for personalization scoring (preference/style/wardrobe/budget dimensions)

### Files likely affected
- `backend/app/domain/services/personalization.py` (no change — reuse)
- `backend/app/application/for_you.py` (no change — reuse)
- New tests: `backend/tests/test_personalization.py`

### Required tests
- Missing preferences → neutral (0 points), never penalized/rewarded
- Disliked/excluded context-only (no filter/penalty)
- Deterministic tie-breaking: score desc → created_at desc → product_id asc
- Guest cannot access repositories

### Acceptance criteria
- Hard filters before scoring
- Missing preferences neutral
- Deterministic ordering
- No fabricated popularity/trend/interaction signals

### Production restrictions
- POL-15/17/18 open (do not pre-decide)
- No learning signal persistence by engine
- Customer eligibility: published-only knowledge

---

## D5 — Contextual intelligence

### Exact scope
Occasion, activity, weather, climate, location, budget, lifestyle, comfort, maintenance, dress requirements, wardrobe availability, product availability, temporary constraints.

### Existing reusable implementation
- `backend/app/application/today.py` — `resolve_weather_location()`, `_derive_today_look()` (event + occasion + weather)
- `backend/app/application/outfits.py` — `GenerateOutfit` (occasion + fit + palette + weather_context)
- `backend/app/domain/services/analysis_rules.py` — `_occasion_points()`, `_weather_points()`, palette/fit scoring
- `backend/app/domain/ports/external.py` — `WeatherProvider` port + `WeatherError` types
- `backend/app/data/catalog.py` — `KNOWLEDGE_OCCASIONS` (9 frozen codes)

### Missing components
- Climate terms (6 climate terms unmapped — KE0 finding)
- Lifestyle (E6A) in decisions (consumer wiring deferred)
- Mobility not represented

### Dependencies
- D1 (shared DecisionContext)
- WeatherProvider port (infrastructure implements; no provider in domain)

### Required architecture decisions
- None (weather is advisory only; POL-09 affordability pending for budget)

### Proposed work packages
- **D5.1:** Document climate terms gap (6 unmapped)
- **D5.2:** Document lifestyle gap (E6A consumer wiring deferred)
- **D5.3:** Unit tests for weather advisory (degradation on provider failure)
- **D5.4:** Unit tests for occasion scoring

### Files likely affected
- `backend/app/application/today.py` (no change — reuse)
- `backend/app/domain/services/analysis_rules.py` (no change — reuse)
- New tests: `backend/tests/test_contextual_scoring.py`

### Required tests
- Weather provider failure → graceful fallback to baseline
- Missing weather → absent, not defaulted
- Weather never filters/rejects/vetoes
- Occasion is scoring signal, not filter

### Acceptance criteria
- Weather failure degrades gracefully
- Missing weather omitted cleanly
- Weather never overrides user intent/occasion/pinned items

### Production restrictions
- POL-09 affordability policy pending
- No climate term consumption (6 unmapped)
- No lifestyle decision consumption (E6A deferred)

---

## D6 — Recommendation intelligence

### Exact scope
Candidate generation, filtering, scoring, ranking, alternatives, outfit composition, recommendation persistence, failure handling, no-result handling.

### Existing reusable implementation
- `backend/app/application/outfits.py` — `GenerateOutfit`, `SaveOutfit`, `SwapOutfitSlot`, `GetOutfitCandidates`, `ComposeOutfits`
- `backend/app/application/today.py` — `GetTodayLook`, `RegenerateTodayLook`
- `backend/app/application/discover.py` — `GetLookFeed`, `GetLookDetail`, `GetForYouFeed`
- `backend/app/application/complete_looks.py` — `AssembleCompleteLooks`
- `backend/app/domain/services/analysis_rules.py` — full scoring/ranking/generation pipeline

### Missing components
- None — D6 is fully implemented across all surfaces

### Dependencies
- D1–D5 outputs

### Required architecture decisions
- None

### Proposed work packages
- **D6.1:** Document existing implementation; no new code
- **D6.2:** Unit tests for no-result handling (empty_wardrobe, missing_required_category, no_legal_candidate)

### Files likely affected
- No changes needed
- New tests: `backend/tests/test_recommendation_failure.py`

### Required tests
- Empty wardrobe → empty_wardrobe reason
- Missing tops/bottoms → missing_required_category reason
- No legal candidate → no_legal_candidate reason
- Fail-closed component validation (DEC-010)

### Acceptance criteria
- Byte-identical repeated calls over unchanged inputs
- No writes anywhere (READ/DERIVE only)
- Typed empty reasons
- Owner-scoped lookups (OW-1)

### Production restrictions
- No production trust material
- No schema changes
- Customer eligibility disabled

---

## D7 — Explanation intelligence

### Exact scope
Grounded why/why-not explanations from actual evaluated factors and retrieved knowledge.

### Existing reusable implementation
- `backend/app/domain/services/analysis_rules.py` — `build_explanations()`, `build_grooming_explanations()`, `_face_match_reason()`
- `backend/app/application/outfits.py` — `_to_recommendation()` reasons (palette/fit/occasion/preference/favorite/feedback/wear)
- `backend/app/application/today.py` — `_to_recommendation()` reasons (occasion/vibe/coverage/favorite)
- `backend/app/application/discover.py` — `_ranked_catalog()` reasons from catalog
- `backend/app/ai/tools.py` — `_safe_subtitle()` (face-aware subtitle selection)
- `backend/app/ai/engine.py` — `llm_backend.enrich_stylist_recommendation()`, `enrich_reply()` (text-only)

### Missing components
- Claim and evidence consumption in explanations (M4-4)
- Grounded why-not explanations for excluded candidates

### Dependencies
- D1–D6 outputs (score breakdowns, filtering criteria)

### Required architecture decisions
- None

### Proposed work packages
- **D7.1:** Document claim/evidence gap (M4-4)
- **D7.2:** Unit tests for explanation grounding (reasons traceable to score signals)

### Files likely affected
- No changes needed
- New tests: `backend/tests/test_explanations.py`

### Required tests
- Every reason traceable to score signal or catalog reason
- LLM never changes structure/score/rank/DTO shape
- Missing info → honest disclaimer

### Acceptance criteria
- Reasons never fabricated
- Uncomputable → no reason (not fabricated)
- Confidence disclaimers when < 0.5

### Production restrictions
- No claim schema changes (M4-4 documented gap)
- Published-only knowledge for explanations

---

## D8 — Shared decision quality

### Exact scope
Shared decision contracts, feature-specific deduplication, cross-feature consistency, knowledge version handling, lifecycle-safe retrieval, eligibility enforcement, evidence traceability, failure behavior, deterministic testing, feedback integration, regression protection.

### Existing reusable implementation
- `backend/app/data/ffo/corpus.py` — `is_customer_evidence()`, `is_rankable()`, `validate_document()`, `content_digest()`
- `backend/app/data/ffo/approval_receipts.py` — `ApprovalReceipt`, `ReceiptBundleResult`, `TrustAnchor(test_only=True)`
- `backend/app/application/knowledge_gates.py` — `resolve_verified_domain_gate()`, `inspect_guidance_gate_dormancy()` (all 7 dormant)
- `backend/app/domain/services/ffo_semantic.py` — `SemanticIndex` with `receipt_snapshot_digest`, stale rejection
- `backend/app/data/ffo/garment_access.py` — `concept_identity()` with `customer_eligible` flag
- `backend/app/data/ffo/grooming_access.py` — `grooming_profile()` with `customer_eligible` flag

### Missing components
- Shared DecisionContext (D1 dependency)
- Production trust material (not configured; do not configure)

### Dependencies
- D1–D7 outputs

### Required architecture decisions
- None (do not activate production gates; do not configure production trust)

### Proposed work packages
- **D8.1:** Document lifecycle-safe retrieval (published-only; staged isolated)
- **D8.2:** Document all 7 gates dormant (None)
- **D8.3:** Unit tests for eligibility enforcement (customer_eligible flag)
- **D8.4:** Regression test suite for deterministic behavior

### Files likely affected
- No changes needed
- New tests: `backend/tests/test_decision_quality.py`

### Required tests
- Staged proposals never customer-eligible
- All 7 gates return None (HTTP 503 knowledge_unavailable)
- No production TrustAnchor
- Deterministic: identical inputs → identical outputs

### Acceptance criteria
- No unapproved staged proposals as production knowledge
- All 7 gates dormant
- No production trust material
- Deterministic behavior

### Production restrictions
- Do not activate production gates
- Do not configure production trust
- Customer eligibility disabled throughout

---

## Package priority order

| Priority | Package | Rationale |
|---|---|---|
| 1 | D1 | Foundation — shared DecisionContext enables all other stages |
| 2 | D2 | Builds on D1; appearance feasibility is first customer-facing decision |
| 3 | D3 | Builds on D1/D2; fashion intelligence consumes corpus knowledge |
| 4 | D4 | Builds on D1; personalization uses existing scoring |
| 5 | D5 | Builds on D1; contextual intelligence is advisory only |
| 6 | D6 | Builds on D1–D5; already implemented; document and test |
| 7 | D7 | Builds on D1–D6; explanation grounding |
| 8 | D8 | Builds on D1–D7; shared contracts and quality gates |

**First execution package: D1 (Information resolution).** See `D0_D1_EXECUTION_HANDOFF.md` for exact scope.
