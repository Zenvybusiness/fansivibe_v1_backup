# D1.4C — Outfit Consumer Integration Contract

## 1. Architecture

- **Pure-Domain Consumer:** `backend/app/domain/services/outfit_consumer.py`
  - `evaluate_outfit_from_combined_input(combined_input, *, wardrobe_items, explicit_occasion, explicit_mood, explicit_fit, explicit_color_palette, preferred_item_ids, weather_context, feedback_records, saved_look_records, wear_records, required_ids) -> OutfitConsumerResult`
  - `OutfitIntegrationTrace` preserves `original_resolution_trace`, `knowledge_entries`, `knowledge_consumed_by_evaluator=False`, `scoped_wardrobe_item_ids`, `consumed_fields`, `decision_factors_affected`, `learning_signal_eligibility`, `unsupported_mappings`, and `unresolved_limitations`.
  - BA-3 compliant: zero FastAPI, SQLAlchemy, HTTP, DB/file I/O, or `app.application`/`app.infrastructure` imports.
- **Internal / Test-Only Application Composition:** `backend/app/application/outfit_consumer.py`
  - `evaluate_outfit_internal(...) -> OutfitInternalEvaluationResult`
  - Composes `resolve_domain_knowledge(..., domain="outfit", ...)` (D1.3) + `evaluate_outfit_from_combined_input(...)` (D1.4C) + `app.application.outfits._to_recommendation(...)` (legacy explanation contract).

## 2. Activation Boundary

- Internal / test-only parity integration.
- **Not wired** to `POST /v1/outfits/generate`, `POST /v1/outfits/compose`, `POST /v1/outfits/swap`, `POST /v1/outfits/saved`, `POST /v1/assistant/chat`, `GenerateOutfit`, `ComposeOutfits`, `SwapOutfitSlot`, `SaveOutfit`, or `AssembleCompleteLooks`.
- `analysis_rules.py`, `outfits.py`, `vibe_mapping.py`, and Flutter are **unchanged**.
- All 7 K8–K14 production gates remain dormant (`None`).
