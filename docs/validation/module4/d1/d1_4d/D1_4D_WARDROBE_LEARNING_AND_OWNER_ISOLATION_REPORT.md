# D1.4D — Wardrobe Compatibility, Learning, Provenance, and Owner Isolation Report

## 1. Wardrobe Compatibility (`WardrobeAffinityContext`, 0–20 pts)

- `build_wardrobe_affinity_context(wardrobe_items, include_inferred=learning.allows_undated)` aggregates:
  - `has_wardrobe`, `owned_categories`, `category_counts` (always populated when wardrobe has items)
  - `frequent_colors` (top 5), `favorite_colors` (top 3), `frequent_materials` (top 5, unconsumed by `score_product_candidate`) — suppressed (`()`) when `include_inferred=False`.
- `score_product_candidate` reads:
  - Palette synergy (+10.0 pts): `_is_neutral_color(product.color)` OR `product.color in (favorite_colors | frequent_colors)`.
  - Category gap (+5.0 pts): `category_counts.get(product.category, 0) < 2`.
  - Material synergy (+5.0 pts): `_is_natural_material(product.material)` (independent of `wardrobe_items` attributes once `has_wardrobe=True`).
- Wardrobe items are never mixed with catalog candidates in `PersonalizeForYou`; in `AssembleCompleteLooks` they are explicitly tagged `source="wardrobe"` with `price=0.0`.

## 2. Learning, Provenance, and Cutoff Safeguards

- **Product Personalization:** `PersonalizeForYou` does not consume `SavedLookRecord`, `FeedbackEventRecord`, or `WearEventRecord`; it gates `WardrobeAffinityContext` inferred colors via `LearningControls.from_preferences(stored_prefs).allows_undated`. Explicit E5A preferences remain unaffected.
- **D1.4C Verification (Task K):**
  - **Preferred-Item Provenance:** Added `preferred_item_ids_source` (`"explicit"` | `"saved_outfits"`) to `outfit_consumer.py`. When `"saved_outfits"`, `LearningControls.enabled` and `LearningControls.cutoff` are enforced via `learning.allows(rec.created_at)` + `resolve_preferred_item_ids`, failing closed when undated IDs are supplied under an active cutoff.
  - **Weather Freshness:** `outfit_consumer.py` records `weather_is_stale` from `ContextBuilder` trace (`request.weather.is_stale`) and logs `weather_context_marked_stale_no_outfit_freshness_rule` without inventing a new weather exclusion policy in `analysis_rules`.

## 3. Owner & Guest Isolation

- Pure-domain `_validate_owner_scope` rejects any owner-bound `wardrobe_items` for guests and any cross-owner `wardrobe_items` (`item.user_id != owner_id`) for authenticated users (`OwnerIsolationError`).
- Public `CatalogProductRecord` candidates are not owner-bound and are permitted for guests and authenticated users.
- Zero profile writes, zero behavioral event writes, and zero attribute-history activation (`FANSIVIBE_ATTRIBUTE_HISTORY_ENABLED=False`). Upstream FastAPI auth/JWT remains responsible for verifying caller identity.
