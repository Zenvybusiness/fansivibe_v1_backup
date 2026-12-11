# D1.4E Wardrobe and Profile Propagation Report

## Remaining Wardrobe Paths (`backend/app/application/outfits.py`)

| Path | Responsibility | Status | Reason |
| --- | --- | --- | --- |
| `GenerateOutfit` | Single canonical outfit generation | Integrated (D1.4C) | `outfit_consumer.py` |
| `ComposeOutfits` | NL query parsing (`intent`) + multi-candidate diversity selection + AI reasoning | Deferred (D6) | Material NL parsing and multi-candidate diversity selection remain separate from single-winner `GenerateOutfit` |
| `SwapOutfitSlot` | Single-slot swap with pinned-slot `409 PINNED_SLOT_CONFLICT` protection & `score_outfit_candidate` | Deferred (D6) | Slot-level substitution and pin-conflict validation are structurally distinct |
| `GetOutfitCandidates` | Category-filtered `WardrobeItemRepository.get_for_user` excluding current IDs | Retrieval-only | No recommendation scoring |
| `SaveOutfit` | `OutfitRepository.create` with ownership & component validation | Persistence-only | No recommendation scoring |

## Profile Information Propagation

- Profile (`backend/app/api/routers/users.py`, `users.py`) is an authoritative information source and management boundary, not a recommendation evaluator.
- Verified via synthetic before/after `SharedDecisionSession` snapshots (`test_scenario_1_and_2`, `test_scenario_3_and_4`):
  - Confirmed `face_shape` overrides contradictory unconfirmed AI observations across both Hairstyle and Grooming.
  - Explicit corrections update subsequent `DecisionContext` snapshots while old immutable snapshots remain unchanged.
  - Explicitly cleared structured preferences (`cleared_fields`) are not revived by stale legacy fields in consumers or AI Stylist context summary.
  - Unknown fields remain unknown.
- **Limitation:** Profile propagation was verified via synthetic domain inputs; Profile endpoints and DB persistence were not modified.
