# D1.4E Learning, Owner, and Session Isolation Report

## Learning, Cutoff, and Provenance Safeguards

- **Learning Disabled (`LearningControls(enabled=False)`):**
  - `look_feed_consumer.py` excludes `saved_look_records` and `saved_look_ids` (`saved_looks_excluded_learning_disabled`) while preserving genuine explicit preferences (`preferred_colors`, etc.).
- **Active E7C Cutoff (`LearningControls.cutoff`):**
  - `look_feed_consumer.py` filters `saved_look_records` via `learning.allows(rec.created_at)` and excludes undated `saved_look_ids` fail-closed (`saved_look_ids_excluded_under_active_e7c_cutoff_without_timestamps`).
- **D1.4D `preferred_item_ids_source` Hardening (`evaluate_outfit_with_provenance`):**
  - Caller-supplied `preferred_item_ids_source="explicit"` without verified `preferred_item_ids_provenance` in `EXPLICIT_ITEM_ID_PROVENANCES` (`{"user_request", "explicit_anchor", "explicit_garment_mention"}`) is restricted fail-closed under disabled learning or active E7C cutoff (`test_scenario_6_preferred_item_ids_provenance_safeguard`).

## Owner and Guest Isolation

- `look_feed_consumer.py` enforces `OwnerIsolationError` when `saved_look_records` are supplied for a guest context or when a record's `user_id` mismatches `OwnerScope.owner_id`.
- `ContextBuilder` enforces `OwnerIsolationError` on cross-owner or guest persisted inputs.
- **Boundary Note:** Pure-domain and internal-application checks are verified with synthetic fixtures; end-to-end HTTP authentication/authorization requires database-backed API tests.

## Temporary Context Isolation

- `SharedDecisionSession.for_task_request(request_context)` uses `dataclasses.replace` to attach task-scoped `RequestContext` without mutating `base_context_result`.
- Verified in `test_scenario_7_and_8`: `RequestContext(occasion="date", request_budget_cap=2000.0)` and `RequestContext(occasion="casual")` produce task-specific outfit occasions without altering `preferences.preferred_occasions` (`("office",)`) or `lifestyle.owner_context.max_budget` (`5000.0`).
