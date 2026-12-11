# D1.4A — Hairstyle Consumer Integration Contract

## 1. Activation Boundary

- **Integration Tier:** Internal / test-only application composition (`backend/app/application/hairstyle_consumer.py::evaluate_hairstyle_internal`) + pure-domain consumer (`backend/app/domain/services/hairstyle_consumer.py::evaluate_hairstyle_from_combined_input`).
- **Not Activated For Customer Traffic:** `POST /v1/analysis/hairstyle`, `POST /v1/analysis/hairstyle/ephemeral`, `CreateHairstyleRun`, `CreateHairstyleImageRun`, `EphemeralHairstyleAnalysis`, and Flutter remain untouched. All 7 K8–K14 production gates remain `None`, `FANSIVIBE_ATTRIBUTE_HISTORY_ENABLED=False`, `DEMAND_SIGNAL_AVAILABLE=False`, and K7 `hairstyle_pilot.py` remains internal-only.

## 2. Architecture & Responsibilities

1. **Application Composition (`evaluate_hairstyle_internal`):**
   - Accepts `ContextBuildResult` (from `ContextBuilder.build`).
   - Calls `resolve_domain_knowledge(...)` (`app.application.knowledge_resolution`) with `CatalogKnowledgeSource` and FFO corpus documents to produce an immutable `CombinedDecisionInput`.
   - Delegates to `evaluate_hairstyle_from_combined_input(combined_input, knowledge_source=source)`.
2. **Pure-Domain Consumer (`evaluate_hairstyle_from_combined_input`):**
   - Preserves `combined_input.context_result` and `combined_input.knowledge_result` without mutation.
   - Adapts `DecisionContext` to `analysis_rules.DecisionContext` via `_adapt_legacy_context` (reusing `to_hairstyle_context()` while ensuring explicit corrections or higher-precedence `ContextBuilder` values are never shadowed by stale `legacy_appearance`).
   - Enforces guest & E7C learning controls in `_resolve_personalization_context`: rejects guest `saved_look_ids` (`OwnerIsolationError`) and suppresses `saved_look_ids` when `learning_controls.enabled is False`.
   - Invokes the actual `analysis_rules.recommend_hairstyle` evaluator.
   - Emits `HairstyleConsumerResult` containing the verbatim `HairstyleResult`, adapted `legacy_context`, and structured `HairstyleIntegrationTrace`.
