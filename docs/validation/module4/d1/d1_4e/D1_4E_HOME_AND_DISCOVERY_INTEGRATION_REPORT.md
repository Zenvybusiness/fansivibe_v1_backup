# D1.4E Home and Discovery Integration Report

## Home Integration (`today.py`)

- **Integrated Path:** `evaluate_home_today_look_internal` in `backend/app/application/decision_composition.py` reuses D1.4C `evaluate_outfit_internal` alongside `vibe_mapping` (`resolve_vibe_attributes`, `resolve_effective_occasions`, `resolve_effective_fit`).
- **Verified Parity:** `test_home_today_look_internal_parity` verified identical component IDs and resolved occasion between `GetTodayLook` and `evaluate_home_today_look_internal`.
- **Presentation-Only:** `_style_dna` is a read-only projection of `style_profile` and has no decision evaluator.
- **Remaining Boundaries:** Home-specific `keep_ids`/`replace_id` refinement, `rank` distinctness slicing, `variant`/`seed` indexing, and `WeatherProvider` orchestration remain in `today.py`. `trendingRepository` remains uninjected.

## Discovery Integration (`discover.py`, `for_you.py`, `complete_looks.py`)

- **Reused D1.4D Consumers:** `evaluate_product_personalization_internal` (`PersonalizeForYou`) and `evaluate_complete_looks_internal` (`AssembleCompleteLooks`).
- **Newly Integrated Path:** `GetForYouFeed` via `backend/app/domain/services/look_feed_consumer.py` and `backend/app/application/look_feed_consumer.py`.
  - Preserves `_FOR_YOU_SAVED_LOOK_BOOST = 0.03`, `(-_sortScore, id)` deterministic tie-breaking, and `discover._paginate`.
  - Enforces `OwnerIsolationError` for guest/cross-owner `saved_look_records` and E7C `LearningControls.allows(created_at)` (fail-closed on undated `saved_look_ids` under active cutoff).
- **Verified Parity:** `test_discovery_look_feed_parity_and_learning_cutoff` verified exact item, cursor, `has_more`, and `personalized` parity with `GetForYouFeed`.
- **Separate Non-Integrated Paths:** `GetLookFeed` (unpersonalized catalog), `get_discovery_trending` (`AnalyzeTrends`, `DEMAND_SIGNAL_AVAILABLE=False`), Style Battles (session-only), Dream Outfit (dormant K11–K13 guidance), and Budget Search (`RetrieveProductCandidates` explicit filters).
