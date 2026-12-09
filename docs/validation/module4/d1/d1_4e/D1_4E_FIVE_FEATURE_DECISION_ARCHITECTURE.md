# D1.4E Five-Feature Decision Architecture

## Overview

This document records the actual context assembly and decision invocation paths across Home, Discovery, AI Stylist, Wardrobe, and Profile as inspected in the repository.

## 1. Home (`backend/app/application/today.py`)

- **Today's Look (`GetTodayLook` / `RegenerateTodayLook` → `_derive_today_look`):**
  - Application service: `backend/app/application/today.py` (`GET /v1/looks/today`, `POST /v1/looks/today`).
  - Source information: owner wardrobe (`WardrobeItemRepository`), nearest upcoming event (`UserEventRepository`), `UserProfileRecord` (`style_profile`, `preferences`), `LearningControls` (`allows_undated`), optional `WeatherProvider`, request parameters (`city`, `latitude`, `longitude`, `vibe`, `occasion`, `keep_ids`, `replace_id`, `rank`, `seed`/`variant`).
  - Context assembly: resolves `vibe_attrs` (`vibe_mapping.resolve_vibe_attributes`), `primary_occasion`/`occasions` (`resolve_effective_occasions`), `effective_fit` (`resolve_effective_fit`), `weather_context`, and `is_favorite` gated by `learning.allows_undated`.
  - Domain evaluator: `analysis_rules.generate_outfit_candidates` → `score_outfit_candidate` → `rank_outfit_candidates` → `select_best_outfit_candidate` (plus Home-specific `_matches_refinement`, `rank`, and `_select_index`).
  - Shared-context status: **Internal compatibility adapter implemented** (`evaluate_home_today_look_internal` in `decision_composition.py` reusing D1.4C `evaluate_outfit_internal`); production `today.py` unchanged.
- **Style DNA (`_style_dna`):**
  - Presentation-only projection of `style_profile` fields (`faceShape`, `skinTone`, `bodyType`, `styleType`); not a recommendation evaluator.
- **Home Trending:**
  - `trendingRepository` remains uninjected (`None`).

## 2. Discovery (`backend/app/application/discover.py`, `for_you.py`, `complete_looks.py`, `backend/app/api/routers/discovery.py`)

- **For You Products (`PersonalizeForYou`):**
  - Integrated in D1.4D (`product_consumer.py`).
- **Personalized Look Feed (`GetForYouFeed`):**
  - Application service: `backend/app/application/discover.py` (`GET /v1/looks/for-you`).
  - Source information: `KnowledgeSource` (`retrieve_hairstyle_looks`, `retrieve_grooming_looks`), `SavedLookRepository`, `LearningControls` (`enabled`, `allows(row.created_at)`).
  - Domain behavior: `_ranked_catalog` reordered with `+0.03` (`_FOR_YOU_SAVED_LOOK_BOOST`) for eligible saved look IDs, ties broken by `(-_sortScore, id)`.
  - Shared-context status: **Internal compatibility seam implemented** (`look_feed_consumer.py` domain + application); production `discover.py` unchanged.
- **Complete Looks (`AssembleCompleteLooks`):**
  - Integrated in D1.4D (`complete_looks_consumer.py`).
- **Catalog Look Feed (`GetLookFeed`):**
  - Unpersonalized catalog order (`_ranked_catalog`), rejects `occasion`/`style`/`fit` filters with 422. Separate from `GetForYouFeed`.
- **Trending (`get_discovery_trending` → `AnalyzeTrends`):**
  - System-wide catalog observation analysis; `DEMAND_SIGNAL_AVAILABLE = False`. Separate from personal context.
- **Style Battles / Dream Outfit / Budget Search:**
  - Style Battles: session-only (`style_battles_session_only = True`). Dream Outfit: dormant K11–K13 guidance (`evaluate_dream_outfit`), not active customer path. Budget search: explicit filter criteria (`RetrieveProductCandidates`).

## 3. AI Stylist (`backend/app/ai/engine.py`, `backend/app/ai/tools.py`)

- **Context Summary (`engine._context_summary`):**
  - Formats `UserContext` (`FaceData`, `ProfilePreferences`, `WardrobeItem` names, `savedLooks`, `OwnerContext` lifestyle/budget/minutes) into prompt summary text.
  - Shared-context status: **Internal adapter implemented** (`build_ai_stylist_context_summary` in `decision_composition.py`); live `engine.py` prompts unchanged.
- **Deterministic Tool Delegation (`tools.py`):**
  - `recommend_hairstyle` → `analysis_rules.recommend_hairstyle` → `SuggestionCard` list.
  - `recommend_grooming` → `grooming_rules.recommend_grooming` → `SuggestionCard` list.
  - `recommend_outfit` / `derive_canonical_outfit_recommendation` → `GenerateOutfit` / `analysis_rules` → `SuggestionCard` + `OutfitIntelligence`.
  - Shared-context status: **Internal adapters implemented** (`recommend_hairstyle_cards_internal`, `recommend_grooming_cards_internal`, `recommend_outfit_cards_internal`); live tool registration unchanged.

## 4. Wardrobe (`backend/app/application/outfits.py`)

- **`GenerateOutfit`:** Integrated in D1.4C (`outfit_consumer.py`).
- **`ComposeOutfits`:** Uses `analysis_rules` scoring plus NL query parsing (`intent`) and diverse multi-candidate selection. Deferred to D6 for material algorithm changes.
- **`SwapOutfitSlot`:** Single-slot replacement with pinned-slot conflict (`409 PINNED_SLOT_CONFLICT`), category/duplicate checks, and `score_outfit_candidate` recalculation. Deferred.
- **`GetOutfitCandidates`:** Pure repository query (`get_for_user` by category excluding current IDs). Retrieval-only.
- **`SaveOutfit`:** Pure persistence (`OutfitRepository.create`) with ownership/component validation. Persistence-only.

## 5. Profile (`backend/app/api/routers/users.py`, `backend/app/application/users.py`)

- Information source and management boundary for all 7 User Model subjects (`style_profile`, `facial_profile`, `explicit_style_preferences`, `structured_goals`, `OwnerContext`, `LearningControls`, `evidence`).
- No recommendation evaluator in Profile; propagates into `ContextBuilder.build` and all downstream internal consumers.
