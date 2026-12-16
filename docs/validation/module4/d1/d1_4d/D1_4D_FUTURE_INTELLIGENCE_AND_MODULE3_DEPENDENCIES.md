# D1.4D — Future Intelligence and Module 3 Dependencies

## 1. Module 4 Future Package Dependencies

- **D3 (Fashion Intelligence):** Color harmony, palette membership, garment construction (`M4-1`), fit/silhouette, footwear (`M4-3`), accessory construction (`M4-8`), material characteristics, and outfit compatibility formulas (`M4-7`) remain unconsumed (`knowledge_consumed_by_evaluator=False`).
- **D4 (Personalization):** `disliked_colors`, `excluded_materials`, G4 `preferred_patterns`/`disliked_patterns`/`preferred_garment_categories`/`excluded_garment_categories`, `structured_goals`, and `POL-15`/`POL-19`/`POL-20` remain unconsumed/blocked.
- **D5 (Contextual Intelligence):** `OwnerContext.max_budget` vs `PersonalizationPreferences.max_price` precedence (`POL-09`/`POL-17`), currency conversion, `request_budget_cap` in product personalization, `clothing_sizes`, and weather freshness policies remain deferred.
- **D6 (Recommendation Intelligence):** Complete Looks personalization with user style preferences, outfit substitution, and wardrobe-catalog coordination.
- **D7 (Explanation Intelligence):** Evidence-backed why-not explanations, trade-offs, and uncertainty disclosures.
- **D8 (Shared Decision Quality):** Cross-feature consistency across Home, Discovery, AI Stylist, and Wardrobe.

## 2. Module 3 Knowledge Dependencies (KE8–KE13)

- **KE8:** Structured palette member lists.
- **KE9A / KE9B / KE9C:** Garment, footwear, and accessory construction representation.
- **KE10 / KE11 / KE12 / KE13:** Reusable outfit formulas, aesthetic affinity (`K12` draft-only), occasion/lifestyle rules (`K13` draft-only), and trend intelligence (`K14` draft-only).
