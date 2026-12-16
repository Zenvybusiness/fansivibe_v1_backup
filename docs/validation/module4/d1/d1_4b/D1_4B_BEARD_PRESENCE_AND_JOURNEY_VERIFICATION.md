# D1.4B — Beard Presence and Journey Verification

## 1. Beard Presence & Atomic Clearing (`BEARD_DETAILS`)

Verified `ContextBuilder` + `grooming_consumer` across all three `beard_present` states:
- **`beard_present=False`:** `ContextBuilder` atomically clears all 7 `BEARD_DETAILS` (`current_beard_style_id`, `beard_coverage_pattern`, `beard_growth_direction`, `beard_length_cm`, `beard_density`, `beard_color`, `beard_length_category`) with `status="cleared"` and `precedence_rule="beard_present_false_atomic_clear"`. `_adapt_legacy_context` never revives cleared details from stale `legacy_appearance`. Future beard-style candidates are **not** excluded merely because `beard_present=False`.
- **`beard_present=True`:** Preserves supplied `BEARD_DETAILS` in `DecisionContext` and `GroomingIntegrationTrace.resolved_personal_fields`; recorded as `beard_profile_attributes_not_consumed_by_legacy_evaluator`.
- **`beard_present=None`:** Preserves unknown state without fabricating `False` or `True`.

## 2. Beard vs General Grooming Journeys

- **`journey="beard"` (legacy default):** Supports `requested_beard_style` mapped via `_BEARD_STYLE_LOOK_MAP` into `preferredLookIds` (`+0.03` boost when present in the grooming catalog), matching `CreateGroomingRun` / `EphemeralGroomingAnalysis`.
- **`journey="grooming"` (general grooming):** Operates without requiring beard attributes or `requested_beard_style`. If `requested_beard_style` is supplied alongside `journey="grooming"`, it is not applied and is recorded as `requested_beard_style_not_applied_for_general_grooming_journey`.
- **Mismatches recorded:** `grooming_rules.recommend_grooming` does not consume `beard_density`, `beard_color`, `beard_length_*`, `beard_coverage_pattern`, or `beard_growth_direction` even on the `"beard"` journey; `CreateGroomingRun` only uses `manual_density`/`manual_color` for the `has_manual_grooming` grounding gate.
