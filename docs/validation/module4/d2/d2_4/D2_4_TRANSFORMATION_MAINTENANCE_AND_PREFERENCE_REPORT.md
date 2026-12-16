# D2.4 Transformation, Maintenance, and Preference Report

## 1. Transformation Feasibility

Distinguishes current beard state (`beard_present`, `beard_length_cm`, `beard_density`, `beard_coverage_pattern`) from unknown future growth capability. `beard_present=False` yields `unknown` transformation feasibility rather than permanent impossibility; current construction constraints yield `conditional_feasibility` under synthetic fixtures without predicting growth timelines.

## 2. Maintenance Feasibility

Reuses D2.1/D2.3 maintenance semantics:
- `available_daily_minutes=0` without an applicable candidate demand -> `policy_blocked` (`POL-18`), never `supported_constraint`.
- `0` available vs `0` synthetic demand -> `supported_feasible`.
- `0` available vs positive synthetic demand -> `supported_constraint`.
- `available_daily_minutes=None` under synthetic demand -> `unknown`.

## 3. Explicit Preference Alignment

Preserves `preferred_look_ids` (`supported_compatible`), `excluded_look_ids` (`supported_incompatible`), `requested_beard_style` on `"beard"` journey (`supported_compatible`), and `structured_goals` (`policy_blocked` under `POL-15`). Never treats preference alignment as physical feasibility or overrides exclusions with aesthetic boosts.
