# D2.7 — Combined Evaluation Outcome Contract

## 1. Non-Scored Outcome Semantics (`CombinedAppearanceOutcomeSummary`)

- Reuses all 12 `VALID_DIMENSION_STATUSES`, preserving `information_available` separately from `supported_feasible` and `supported_compatible`.
- Never converts `unknown` to `supported_incompatible`, `not_evaluated` to success, or `policy_blocked` to a negative personal judgment.
- Reports explicit non-scored collections:
  - `supported_findings`
  - `current_constraints`
  - `missing_information`
  - `unsupported_relationships`
  - `ineligible_knowledge`
  - `policy_restrictions`
  - `unrequested_dimensions`
  - `evaluation_classifications`
- Distinguishes `has_relevant_conflict` (a conflict in an evaluated dimension) from `has_unrelated_conflict` (a conflict elsewhere in `ResolutionTrace` that does not invalidate unrelated domains).
- No global pass/fail rule, no aggregate numerical harmony score, and no combined suitability percentage.
