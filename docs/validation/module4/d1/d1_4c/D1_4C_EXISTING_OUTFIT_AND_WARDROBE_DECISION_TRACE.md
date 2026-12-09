# D1.4C — Existing Outfit and Wardrobe Decision Trace

## 1. Existing Outfit and Wardrobe Pipelines Traced

1. **Wardrobe-Based Deterministic Outfit Recommendation (Selected Target):**
   - Application: `backend/app/application/outfits.py` (`GenerateOutfit`, `_derive_outfit`, `_to_recommendation`, `_load_owner_wardrobe`, `_preferred_occasions`).
   - Domain: `backend/app/domain/services/analysis_rules.py` (`generate_outfit_candidates`, `score_outfit_candidate`, `compose_candidate_score`, `rank_outfit_candidates`, `select_best_outfit_candidate`, `select_outfit_alternatives`, `build_feedback_context`, `candidate_preference_points`, `candidate_favorite_points`, `candidate_feedback_points`, `candidate_wear_points`, `_weather_points`).
   - Occasion/Fit/Vibe Resolution: `backend/app/domain/services/vibe_mapping.py` (`resolve_vibe_attributes`, `resolve_effective_occasions`, `resolve_effective_fit`).
   - **Why selected:** Smallest, synchronous, pure-deterministic wardrobe-to-outfit evaluation pipeline; directly reused by `POST /v1/outfits/generate` and AI Stylist `derive_canonical_outfit_recommendation`.

2. **Outfit Composition (Deferred):**
   - `backend/app/application/outfits.py::ComposeOutfits` — async Phase 3 multi-candidate engine with NL query parsing (`intent.detect_occasion`, `detect_formality_change`) and `OutfitCompositionResponse`. Deferred due to materially different async NL/multi-look contract.

3. **Outfit Alternatives and Slot Substitution (Deferred):**
   - `backend/app/application/outfits.py::GetOutfitCandidates` (retrieves eligible replacement `WardrobeItemRecord`s for a slot) and `SwapOutfitSlot` (replaces one slot in an existing `OutfitRecommendation` and re-scores with `score_outfit_candidate`). Deferred as slot-mutation workflows.

4. **Catalog-Based Complete Looks (Deferred):**
   - `backend/app/application/complete_looks.py::AssembleCompleteLooks` + `backend/app/domain/services/outfit_compatibility.py` (`LookSlotDefinition`, `LookItem`, `DEFAULT_OUTFIT_SLOTS`, `max_budget`, `ProductFfoBridgeResult`). Deferred to D1.4D / D6.

5. **AI Stylist Outfit Behavior (Mapped):**
   - `backend/app/ai/engine.py` → `backend/app/ai/tools.py::derive_canonical_outfit_recommendation` — resolves `resolve_effective_occasions` (`event > explicit > preferred > vibe`), `resolve_effective_fit`, `resolve_vibe_attributes`, and delegates to `GenerateOutfit.derive_with_reason`.

6. **Dormant K11 FFO Outfit Guidance (Preserved Dormant):**
   - `backend/app/application/knowledge_gates.py::inspect_guidance_gate_dormancy()` — all 7 K8–K14 production gates remain `None` (`dormant_fail_closed`).

## 2. Preserved Scoring & Generation Constants

- `CANDIDATE_SKELETONS` (5 skeletons; `tops` + `bottoms` mandatory), `_MAX_REPRESENTATIVES_PER_CATEGORY = 3`, `_MAX_CANDIDATES = 25`, `_MAX_ALTERNATIVES = 2`.
- Score budget (0–100): compatibility `0–70`, preference `0–15`, favorite `0–15`, feedback `-6..+6`, wear `0..2`, weather `-10..+10`.
- Ranking tie-break: `(-score, -len(candidate_item_ids), candidate_item_ids)`.
