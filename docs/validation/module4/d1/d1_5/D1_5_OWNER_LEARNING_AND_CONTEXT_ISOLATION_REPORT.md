# D1.5 Owner, Learning, Provenance, and Context Isolation Report

## 1. Ownership and Guest Isolation

- `OwnerScope` (`decision_context.py`) enforces `is_authenticated=True` requires non-empty `owner_id` and `is_authenticated=False` forbids `owner_id`.
- `ContextBuilder` (`context_builder.py`) and all owner-scoped consumers (`outfit_consumer.py`, `product_consumer.py`, `complete_looks_consumer.py`, `look_feed_consumer.py`) raise `OwnerIsolationError` when guest contexts receive persisted owner-bound records or when record `user_id` mismatches `OwnerScope.owner_id`.
- Public catalog candidates remain accessible to both guest and authenticated scopes without weakening owner checks on wardrobe/saved/feedback/wear records.
- **Boundary Note:** Domain/application `OwnerIsolationError` checks are verified with synthetic fixtures; end-to-end HTTP auth and DB RLS/query scoping require DB-backed API tests.

## 2. Learning Controls and Provenance Boundaries

- `LearningControls.enabled=False` suppresses behavioral boosts (`saved_looks`, `FeedbackEventRecord`, `WearEventRecord`, `is_favorite`, `wardrobe_inferred_colors`) while preserving genuine explicit preferences (`preferred_colors`, `preferred_fits`, `preferred_occasions`).
- `LearningControls.cutoff` excludes before/at-cutoff timestamped records via `learning.allows(ts)` and excludes undated `saved_look_ids` fail-closed in `hairstyle_consumer.py`, `grooming_consumer.py`, `outfit_consumer.py`, and `look_feed_consumer.py`.
- `evaluate_outfit_with_provenance` (`decision_composition.py`) enforces `EXPLICIT_ITEM_ID_PROVENANCES = {"user_request", "explicit_anchor", "explicit_garment_mention"}` so caller-supplied `preferred_item_ids_source="explicit"` without verified provenance cannot bypass disabled learning or active E7C cutoff.
- **Upstream Responsibility:** Because `preferred_item_ids_provenance` is a boundary string parameter, production application callers must bind it only from trusted request/UI sources, never from raw client metadata.

## 3. Contextual Policy Boundaries (Budget & Weather)

- Separate budget contracts preserved without unification (`OwnerContext.min_budget/max_budget/budget_currency`, `PersonalizationPreferences.min_price/max_price`, `RequestContext.request_budget_cap`, `Complete Looks max_budget`); valid `0.0`, unknown prices, and currency mismatches preserved (POL-09/POL-17 deferred to D5).
- Weather freshness is traced in `ResolutionTrace.fields["request.weather"]` (`is_stale`) and `weather_is_stale` on `OutfitIntegrationTrace` without introducing a weather veto (advisory scoring `[-10, +10]` preserved).

## 4. Task-Request Isolation (D1.5 Fix)

- `SharedDecisionSession.for_task_request` now strips prior `request.*` trace entries and recomputes `ContextBuilder.resolve_request_context` (including `request.weather` freshness and `request.occasion`/`activity`/`request_budget_cap`/`dated_event_*`/`request_timestamp`), ensuring no stale request trace leaks across task requests and `base_context_result` remains immutable.
