# D2.4 Beard Presence and General Grooming Report

## 1. Beard Presence Tri-State & Atomic Clearing

- `beard_present=True`: Preserves all 7 `BEARD_DETAILS` (`current_beard_style_id`, `beard_coverage_pattern`, `beard_growth_direction`, `beard_length_cm`, `beard_density`, `beard_color`, `beard_length_category`) with `status="available"` (or `missing`/`stale`/`conflicting`).
- `beard_present=False`: Reuses `ContextBuilder` 7-field atomic clear (`beard_details_cleared=True`, all 7 fields `status="cleared"` and `normalized_value=None`), never revives stale legacy details, never equates clean-shaven state with permanent inability to grow a beard, and never excludes future beard candidates.
- `beard_present=None`: Preserves unknown state (`status="missing"`) without defaulting to `False`.

## 2. Beard vs General Grooming Journeys

- `journey="beard"` (default): Evaluates all beard-specific dimensions and applies `requested_beard_style` via `_BEARD_STYLE_LOOK_MAP`.
- `journey="grooming"`: Sets beard-specific dimensions (`current_beard_state`, `density_feasibility`, `coverage_and_connectedness_feasibility`, `length_and_construction_feasibility`, `growth_related_feasibility`, `transformation_feasibility`) to `not_evaluated`, does not require beard attributes, and ignores `requested_beard_style`.
