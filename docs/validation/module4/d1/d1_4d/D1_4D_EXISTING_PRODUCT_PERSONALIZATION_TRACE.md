# D1.4D — Existing Product Personalization, Home, Discovery, and Complete Looks Trace

## 1. Decision Paths Distinguished

1. **Personalized For You (`GET /v1/discovery/for-you` → `PersonalizeForYou`)**
   - Router: `backend/app/api/routers/discovery.py:get_for_you_recommendations`
   - Application: `backend/app/application/for_you.py:PersonalizeForYou`
   - Domain: `backend/app/domain/services/candidate_filters.py:filter_candidate`, `backend/app/domain/services/personalization.py:score_product_candidate`, `rank_personalized_candidates`, `build_wardrobe_affinity_context`, `normalize_preferences`, `backend/app/domain/services/grounded_explanations.py:format_product_recommendation_explanation`
   - Retrieval: `backend/app/application/candidate_retrieval.py:RetrieveProductCandidates` (bounded up to 500 candidates: 5 pages × 100)
2. **Personalized Look Feed (`GET /v1/looks/for-you` → `GetForYouFeed`)**
   - Router: `backend/app/api/routers/looks.py:get_for_you_feed`
   - Application: `backend/app/application/discover.py:GetForYouFeed`
   - Reorders catalog hairstyle/grooming looks using owner's `SavedLookRecord` (+0.03 boost), gated by `LearningControls`. Distinct from product personalization.
3. **Home ("Today's Look")**
   - Dormant/fixture seams in `backend/app/application/color_guidance.py` and `backend/app/application/aesthetic_guidance.py` (`Today's Look` adapter).
   - `Home` `trendingRepository` remains uninjected.
4. **Explicit Catalog Search & Filtering (`RetrieveProductCandidates`)**
   - `backend/app/application/candidate_retrieval.py` + `backend/app/domain/services/candidate_filters.py` (`categories`, `exclude_categories`, `brands`, `exclude_brands`, `min_price`, `max_price`, `currency`, `materials`, `colors`, `fits`, `silhouettes`, `in_stock_only`, `include_synthetic`, `has_price`, `has_images`, `ffo_concepts`, `q`).
5. **WP4 Budget Discovery**
   - `AssembleCompleteLooks` (`max_budget` subtotal across catalog slots; wardrobe items cost ₹0; `currency="INR"` during catalog retrieval when `max_budget is not None`).
6. **Complete Looks Assembly (`GET /v1/discovery/looks/complete` → `AssembleCompleteLooks`)**
   - Router: `backend/app/api/routers/discovery.py:get_complete_looks`
   - Application: `backend/app/application/complete_looks.py:AssembleCompleteLooks`
   - Domain: `backend/app/domain/services/outfit_compatibility.py:assemble_look_combinations`, `evaluate_look_compatibility`, `rerank_looks_for_diversity`
7. **Trending & Popularity Feeds (`GET /v1/trending`, `GET /v1/discovery/trending`)**
   - `AnalyzeTrends` (`DEMAND_SIGNAL_AVAILABLE = False`; catalog observation activity only, never personal suitability).
8. **AI Stylist Product Tools**
   - `POST /v1/assistant/chat` (`backend/app/main.py`) uses `resolve_preferred_item_ids` for wardrobe outfits, not product personalization.
9. **Dormant FFO Domain Guidance**
   - All 7 K8–K14 production gates remain `None`.

## 2. Shared Implementations vs Duplicated Context Assembly

- `PersonalizeForYou._resolve_context` assembles `UserPersonalizationContext` directly from `UserStateRepository` + `WardrobeItemRepository` + `ExplicitStylePreferences` + `LearningControls`, duplicating context assembly relative to `ContextBuilder`.
- `AssembleCompleteLooks` does not consult `UserStateRepository`, `ExplicitStylePreferences`, or `OwnerContext` at all; it uses only `user_id` (for wardrobe scoping) and request-level parameters (`target_occasion`, `target_aesthetic`, `max_budget`, `budget_currency`).
