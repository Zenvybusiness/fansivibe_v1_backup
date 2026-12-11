# D1.1 → D1.2 Handoff

**Prerequisite Complete:** D1.1 (`backend/app/domain/services/decision_context.py`) establishes the immutable Stage-1 `DecisionContext` contract.
**D1 Status:** D1 is **not** complete yet; D1.1 covers the shared typed contract only.

---

## Exact Recommended Scope for D1.2 (Information Resolution)

1. **Pure Context Resolution Service (`ContextBuilder`):** Build a pure-domain resolver that constructs `DecisionContext` from Module 2 repository projections and request inputs while applying existing precedence rules:
   - Manual corrections / confirmed attributes over unconfirmed estimates.
   - Staleness and conflict flagging (`is_stale`, `has_conflict`) without promoting inferred values to confirmed facts.
   - Explicit clear (`()`) vs unset (`None`) preservation without legacy fallback.
   - Guest vs authenticated isolation (zero repository queries for guest scope).
   - E7C `LearningControls` cutoff filtering for timestamped behavioral signals.
2. **Completeness & Uncertainty Summary:** Deterministic completeness calculation without fabricating confidence.
3. **Explicit Exclusions for D1.2:** Do not implement D1.3 knowledge retrieval, do not migrate scoring/filtering/ranking evaluators, and do not activate dormant K8–K14 gates or disabled attribute history.
