# D1.4C — Future Intelligence and Module 3 Dependencies

## 1. Module 4 Future Package Dependencies

- **D3 (Fashion Intelligence):** Garment construction (`M4-1`), color/palette member lists (`KE8`), footwear payload (`M4-3`), accessory construction (`M4-8`), silhouette/proportion/layering/material relationships remain unconsumed (`knowledge_consumed_by_evaluator=False`).
- **D4 (Personalization):** `explicit_style_preferences` (E5A preferred/disliked colors, materials, patterns, aesthetics), `structured_goals`, negative preferences, and `POL-15`/`POL-19`/`POL-20` remain unconsumed/blocked.
- **D5 (Contextual Intelligence):** `request_budget_cap` (not enforced in wardrobe outfit generation), `clothing_sizes` conversion, `POL-09`/`POL-17`/`POL-18`, and weather freshness policies remain unconsumed/deferred.
- **D6 (Recommendation Intelligence):** Reusable outfit formulas vs decision principles (`M4-7`), `ComposeOutfits` / `AssembleCompleteLooks` / `SwapOutfitSlot` integration, and multi-slot substitution.

## 2. Module 3 Knowledge Dependencies

- **KE8:** Structured palette member lists in FFO corpus.
- **KE9A / KE9B / KE9C:** Garment, footwear, and accessory construction representation (`M4-1`, `M4-3`, `M4-8`).
- **KE10 / KE11 / KE12:** Reusable outfit formulas (`M4-7`), aesthetic affinity (`K12` draft-only), and occasion/lifestyle rules (`K13` draft-only).
