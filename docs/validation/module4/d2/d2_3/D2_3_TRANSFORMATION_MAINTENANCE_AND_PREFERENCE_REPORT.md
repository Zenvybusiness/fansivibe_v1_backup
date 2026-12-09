# D2.3 Transformation, Maintenance, and Preference Report

## 1. Current vs Desired Transformation (`transformation_feasibility`)
Preserves `current_hairstyle_id` and current hair attributes separately from the candidate hairstyle. Real mode fails closed (`ineligible_knowledge` / `unsupported_knowledge`). When a synthetic length or texture constraint is active, `transformation_feasibility` returns `unknown` rather than predicting growth duration or assuming a haircut/chemical treatment.

## 2. Maintenance Feasibility (`maintenance_feasibility`)
Reuses corrected D2.1 maintenance semantics:
- `available_daily_minutes=0` without an applicable candidate demand -> `policy_blocked` (`POL-18`), never `supported_constraint`.
- `available_daily_minutes=0` with synthetic `required_daily_minutes=0` -> `supported_feasible`.
- `available_daily_minutes < required_daily_minutes` -> `supported_constraint`.
- `available_daily_minutes=None` with synthetic demand -> `unknown`.

## 3. Explicit Goals and Preference Alignment (`preference_alignment`)
Preserves `preferred_look_ids` (`supported_compatible`), `excluded_look_ids` (`supported_incompatible`), and `structured_goals` (`policy_blocked` on `POL-15`). Never treats aesthetic compatibility as user desire or preference as physical feasibility.
