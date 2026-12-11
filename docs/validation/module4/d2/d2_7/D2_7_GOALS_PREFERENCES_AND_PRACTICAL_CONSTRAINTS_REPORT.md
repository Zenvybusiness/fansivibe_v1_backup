# D2.7 — Goals, Preferences, and Practical Constraints Report

## 1. Preserved Preferences and Goals (`CombinedPracticalAndPreferenceSummary`)

- **Explicit Preferences:** Preserves `preferred_look_ids`, `excluded_look_ids`, `requested_beard_style` (only when `grooming_journey == "beard"`), `preferred_colors`, `disliked_colors`, and `preferred_fits`.
- **Structured Goals (`POL-15`):** When `ctx.goals.structured_goals` is present, `structured_goals_status` is `policy_blocked` with `structured_goals_policy_blockers=("POL-15",)` (never overrides explicit preferences or invents goal precedence).
- **Learning Controls:** Preserves E7C `LearningControls` across reused D1.4A/D1.4B/D2.3/D2.4 consumers.

## 2. Non-Additive Maintenance Feasibility (`POL-18`)

- Preserves `hairstyle_maintenance_status` and `grooming_maintenance_status` independently.
- When both hairstyle and grooming are evaluated, `combined_maintenance_composition_status` is `unsupported_knowledge` with note `hairstyle_and_beard_maintenance_minutes_never_summed_without_supported_overlap_semantics`.
- Never sums hairstyle and beard maintenance durations into a combined requirement.
