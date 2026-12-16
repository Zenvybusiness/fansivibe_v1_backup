# D1.4E Behavioral Parity and Consistency Report

## Verified Parity (Newly Connected Internal Paths)

1. **Home Today's Look (`GetTodayLook` vs `evaluate_home_today_look_internal`):**
   - Exact parity verified for component IDs and resolved occasion (`office`) over identical wardrobe, profile, and occasion inputs.
2. **Discovery Personalized Look Feed (`GetForYouFeed` vs `evaluate_look_feed_internal`):**
   - Exact parity verified for `items`, `next_cursor`, `has_more`, `personalized=True`, `+0.03` boost, `(-_sortScore, id)` tie-break, and E7C timestamped cutoff filtering.
3. **AI Stylist Context Summary (`engine._context_summary` vs `build_ai_stylist_context_summary`):**
   - Verified parity for `Face/analysis`, `Preferred aesthetics`/`Preferred colors`, `Wardrobe`, `Saved looks`, `General shopping budget`, and `Daily styling` lines.
4. **AI Stylist Deterministic Tools (`tools.recommend_hairstyle` / `recommend_grooming` / `recommend_outfit` vs `decision_composition.py` adapters):**
   - Exact `(title, score)` card parity verified for hairstyle and grooming tools; valid `OutfitIntelligence` (`status="success"`) verified for outfit tool delegation.

## Classified Discrepancies & Source Boundaries

- **Discrepancy 1 (Legitimate task-specific difference):** Hairstyle and Grooming consume `face_shape`; Outfit and Product do not. Look Feed consumes `saved_look_records` + `LearningControls`; Complete Looks does not consume `saved_look_records`.
- **Discrepancy 2 (Source-resolution boundary):** `ContextBuilder.build` reads `skin_tone` and `body_type` from `SkinBodyObservations` rather than `style_profile` scalar keys or `legacy_appearance` alone when constructing `SkinProfileSnapshot`/`BodyProfileSnapshot`, whereas `engine._context_summary` reads `UserContext.face.skinTone`/`bodyType`. Classified as **Legacy contract mismatch** (documented; no new scoring or policy invented).
- **Discrepancy 3 (Unresolved policy — budget & weather):** `OwnerContext.min_budget`/`max_budget`/`budget_currency`, `PersonalizationPreferences.min_price`/`max_price`/`currency`, `RequestContext.request_budget_cap`, and Complete Looks `max_budget` remain distinct unresolved contracts (`POL-09`, `POL-17`). Stale weather is recorded in `OutfitIntegrationTrace` without a universal weather veto (D5).
- **Discrepancy 4 (Learning provenance safeguard):** `evaluate_outfit_with_provenance` restricts unverified `preferred_item_ids_source="explicit"` under active E7C cutoff or disabled learning (deliberate safety restriction, not a parity defect).
