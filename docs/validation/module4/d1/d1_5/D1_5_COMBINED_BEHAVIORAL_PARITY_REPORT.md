# D1.5 Combined Behavioral Parity Report

## 1. Parity Summary Across All Six Consumers and Feature Adapters

All legacy-versus-integrated comparisons were re-executed in D1.5 (`test_hairstyle_consumer.py`, `test_grooming_consumer.py`, `test_outfit_consumer.py`, `test_product_consumer.py`, `test_cross_feature_consolidation.py`):

- **Hairstyle (D1.4A):** Exact match on `top.id`, `matchScore`, `alternatives`, `confidence`, `completeness`, and `reasons` across guest/authenticated/face-shape (`oval`, `round`, `square`, `rectangular`, `rectangle`, `""`)/preference/saved-look/all-excluded cases.
- **Grooming (D1.4B):** Exact match on `top.id`, `matchScore`, `alternatives`, `confidence`, `completeness`, and `reasons` across `beard` and `grooming` journeys, `requested_beard_style`, saved looks, and all-excluded `KnowledgeError`.
- **Wardrobe Outfit (D1.4C):** Exact `OutfitRecommendation` parity across complete, minimal, empty, and missing-category wardrobes, plus tie-breaking and alternatives.
- **Product Personalization & Complete Looks (D1.4D):** Exact match on `items`, `total_count`, `page`, `has_next`, `excluded_candidate_ids`, and `CompleteLooks` combinations/missing-category behavior.
- **Home Today's Look & Discovery Look Feed (D1.4E):** Exact match on selected component IDs, `resolved_occasion`, `ranked_rows`, `next_cursor`, `has_more`, and `preferred_codes`.
- **AI Stylist Deterministic Tools (D1.4E + D1.5):** Exact match on `(title, score)` for hairstyle and grooming `SuggestionCard`s, and **verified in D1.5** against `derive_canonical_outfit_recommendation` for outfit `SuggestionCard` (`title`, `score`, `items`) and `OutfitIntelligence` (`selectedItemIds`, `matchScore`, `occasion`, `status`).

## 2. Classification of Observed Differences

1. **Deliberate Fail-Closed Restrictions:**
   - Directly constructed `TrustedKnowledgeAuthorization` fails closed (`unverified_direct_authorization`).
   - Missing snapshot digest fails closed (`missing_snapshot_binding`).
   - Identifier-only `saved_look_ids` and unverified `preferred_item_ids_source="explicit"` (without `EXPLICIT_ITEM_ID_PROVENANCES`) are excluded fail-closed under active E7C cutoff or disabled learning.
   - Cross-owner or guest persisted records raise `OwnerIsolationError`.
2. **Existing Normalization Differences:**
   - Canonical `rectangle` → `rectangular` face shape normalization (`normalize_facial_shape`).
   - `ContextBuilder` enforces `_STYLE_SCALARS` for `skin_tone` and `body_type`; unvalidated legacy strings (`"warm"`, `"athletic"`) in `AppearanceProfile` / `UserContext.face` normalize to `None` (legacy source contract difference).
3. **Confirmed & Fixed D1-Local Defect (Task D):**
   - `SharedDecisionSession.for_task_request` previously reused `base_context_result.trace` verbatim when attaching a new `RequestContext`, leaving stale `request.*` trace entries. Fixed in D1.5 via `ContextBuilder.resolve_request_context` + `for_task_request` trace re-isolation.
4. **Non-Deterministic / Presentation Boundaries (Out of Parity Scope):**
   - Home `_derive_today_look` `seed`/`variant` randomization and `_style_dna` presentation projection; AI Stylist LLM wording enrichment.
