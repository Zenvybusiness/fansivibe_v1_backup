# D1.4E Shared Composition Contract

## Purpose

Establish the smallest coherent internal composition boundary across Home, Discovery, AI Stylist, Wardrobe, and Profile-supplied `ContextBuildResult` snapshots without creating a global mutable singleton, second User Model, or new knowledge repository.

## Implemented Components

1. **`SharedDecisionSession` (`backend/app/application/decision_composition.py`)**
   - Frozen dataclass holding:
     - `base_context_result: ContextBuildResult` (built once via `ContextBuilder.build`)
     - `operational_source: KnowledgeSource` (defaults to `CatalogKnowledgeSource()`)
   - `for_task_request(request_context: RequestContext | None = None) -> ContextBuildResult`:
     - Returns `base_context_result` unchanged when `request_context is None`.
     - Otherwise uses `dataclasses.replace(base_context_result.context, request=request_context)` while preserving the original `ResolutionTrace`.
     - Guarantees temporary `RequestContext` (occasion, weather, request budget cap) never mutates the shared personal context or leaks across tasks.
   - Task delegation methods reusing existing D1.4A–D1.4E consumers:
     - `evaluate_hairstyle(...)` → `evaluate_hairstyle_internal` (D1.4A)
     - `evaluate_grooming(...)` → `evaluate_grooming_internal` (D1.4B)
     - `evaluate_outfit(...)` → `evaluate_outfit_with_provenance` → `evaluate_outfit_internal` (D1.4C + D1.4E provenance check)
     - `evaluate_products(...)` → `evaluate_product_personalization_internal` (D1.4D)
     - `evaluate_complete_looks(...)` → `evaluate_complete_looks_internal` (D1.4D)
     - `evaluate_look_feed(...)` → `evaluate_look_feed_internal` (D1.4E)

2. **`build_shared_decision_session(...) -> SharedDecisionSession`**
   - Single-call factory invoking `ContextBuilder.build(owner=owner, **builder_kwargs)`.

3. **Provenance Hardening (`evaluate_outfit_with_provenance`)**
   - Restricts caller-provided `preferred_item_ids_source="explicit"` when `preferred_item_ids_provenance` is not in `EXPLICIT_ITEM_ID_PROVENANCES` (`{"user_request", "explicit_anchor", "explicit_garment_mention"}`) under disabled learning or active E7C cutoff.

4. **Cross-Feature Trace Consolidation (`CrossFeatureTraceRecord`, `summarize_consumer_trace`)**
   - Uniformly summarizes `HairstyleIntegrationTrace`, `GroomingIntegrationTrace`, `OutfitIntegrationTrace`, `ProductIntegrationTrace`, `CompleteLooksIntegrationTrace`, and `LookFeedIntegrationTrace` alongside `ResolutionTrace` without logging raw personal data.
