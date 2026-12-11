# D1.4B — Grooming Consumer Integration Contract

## 1. Activation Boundary

- **Integration Tier:** Internal / test-only application composition (`backend/app/application/grooming_consumer.py::evaluate_grooming_internal`) + pure-domain consumer (`backend/app/domain/services/grooming_consumer.py::evaluate_grooming_from_combined_input`).
- **Not Activated For Customer Traffic:** `POST /v1/analysis/grooming`, `POST /v1/analysis/grooming/ephemeral`, `CreateGroomingRun`, `EphemeralGroomingAnalysis`, `grooming_guidance.py`, and Flutter remain untouched. All 7 K8–K14 production gates remain `None`, `FANSIVIBE_ATTRIBUTE_HISTORY_ENABLED=False`, `DEMAND_SIGNAL_AVAILABLE=False`, and K8 `grooming_pilot.py` remains dormant/separate.

## 2. Architecture & Responsibilities

1. **Application Composition (`evaluate_grooming_internal`):**
   - Accepts `ContextBuildResult` (from `ContextBuilder.build`), `journey: Literal["beard", "grooming"] = "beard"`, optional `requested_beard_style`, and optional `saved_look_records`.
   - Calls `resolve_domain_knowledge(...)` (`app.application.knowledge_resolution`) with `domain="grooming"`, `CatalogKnowledgeSource`, and FFO corpus documents to produce an immutable `CombinedDecisionInput`.
   - Delegates to `evaluate_grooming_from_combined_input(...)`.
2. **Pure-Domain Consumer (`evaluate_grooming_from_combined_input`):**
   - Preserves `combined_input.context_result` and `combined_input.knowledge_result` without mutation.
   - Adapts `DecisionContext` to `grooming_rules.DecisionContext` via `_adapt_legacy_context` (reusing `to_grooming_context()` while ensuring explicit corrections or higher-precedence `ContextBuilder` values are never shadowed by stale `legacy_appearance`, and never reviving cleared `BEARD_DETAILS`).
   - Preserves `beard` vs `grooming` journey distinction: `"beard"` applies `requested_beard_style` via `_BEARD_STYLE_LOOK_MAP`; `"grooming"` ignores `requested_beard_style` and requires no beard inputs.
   - Enforces guest & E7C learning controls in `_resolve_saved_grooming_ids`: rejects guest `saved_look_ids`/`saved_look_records` (`OwnerIsolationError`), excludes all saved looks when `learning.enabled is False`, filters `saved_look_records` via `learning.allows(row.created_at)`, and fails closed on identifier-only `saved_look_ids` when `learning.cutoff is not None`.
   - Invokes the actual `grooming_rules.recommend_grooming` evaluator.
   - Emits `GroomingConsumerResult` with verbatim `GroomingResult`, adapted `legacy_context`, and structured `GroomingIntegrationTrace`.
