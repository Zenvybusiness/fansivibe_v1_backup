# D1.4E Remaining Consumers and Policy Dependencies

## Remaining Non-Integrated / Deferred Paths

- **Wardrobe `ComposeOutfits` & `SwapOutfitSlot`:** Deferred to D6 (NL query parsing, multi-candidate diversity selection, and pinned-slot `409 PINNED_SLOT_CONFLICT` substitution).
- **Home `today.py` Refinement & Variant Controls:** `keep_ids`, `replace_id`, `rank`, `variant`/`seed` indexing, and `WeatherProvider` orchestration remain in `today.py`.
- **Discovery `GetLookFeed` & `get_discovery_trending`:** Unpersonalized catalog feed and system-wide trend observation (`DEMAND_SIGNAL_AVAILABLE=False`) remain separate.
- **Discovery Style Battles & Dream Outfit:** Session-only reactions and dormant K11–K13 guidance respectively.
- **Wardrobe `GetOutfitCandidates` & `SaveOutfit` / Profile:** Pure retrieval, persistence, and source management boundaries without recommendation evaluators.

## Unresolved Policies & Module 3 Dependencies

- **`POL-09` / `POL-17` (Budget Precedence & Currency):** `OwnerContext.min_budget`/`max_budget`, `PersonalizationPreferences.min_price`/`max_price`, `RequestContext.request_budget_cap`, and Complete Looks `max_budget` remain separate.
- **`POL-15` (Structured Goals):** Stored and summarized, not consumed by scoring evaluators.
- **`POL-19` (E5A/G4 Dislikes & Patterns):** `disliked_colors`, `excluded_materials`, and G4 patterns/garment categories remain unconsumed by scoring evaluators.
- **`POL-20` (Learning & Provenance):** Timestamped E7C cutoff and `preferred_item_ids_provenance` safeguards active; no persistent provenance schema added.
- **D5 Weather Policy:** `weather_is_stale` is recorded in `OutfitIntegrationTrace`; no universal weather veto.
- **Module 3 / K8–K14:** All 7 production guidance gates remain `None`; FFO knowledge remains unconsumed by evaluators (`knowledge_consumed_by_evaluator=False`).
