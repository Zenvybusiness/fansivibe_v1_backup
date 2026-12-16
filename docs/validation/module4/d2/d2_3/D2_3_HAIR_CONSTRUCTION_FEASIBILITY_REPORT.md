# D2.3 Hair Construction Feasibility Report

## 1. Texture Feasibility
Evaluated only when an authorized rule or isolated `SyntheticHairstyleConstraintSpec.allowed_textures` is provided. Real mode fails closed (`ineligible_knowledge` / `unsupported_knowledge`). Missing `hair_texture` -> `unknown`. Conflicting `hair_texture` -> `conflicting_information`. Never inferred from `hair_color`.

## 2. Density and Volume Feasibility
Distinguishes natural `hair_density` (`sparse` / `medium` / `dense`) from candidate visual volume (`required_volume`). Real mode fails closed. In synthetic mode, `required_volume` without supported styling-volume mapping returns `unsupported_knowledge` (`missing_candidate_fields=("achievable_volume_mapping",)`). No hair-loss diagnosis or arbitrary density thresholds.

## 3. Length and Regional Construction Feasibility
Distinguishes `hair_length_category` from `hair_length_cm` (never converts categorical length to cm). When `hair_length_cm < min_length_cm`, returns `supported_constraint` (immediate constraint only, never permanent impossibility). When `regional_length_requirements` is present, a single general `hair_length_cm` returns `unknown` with `missing_personal_fields=("appearance.hair.regional_lengths",)`.

## 4. Hairline, Growth Direction, and Cowlick Feasibility
Preserves `cowlick_present=True`, `False`, and `None` distinctly. Real mode fails closed (`policy_blocked` on `APP-05`, `APP-07`). Synthetic mode evaluates `incompatible_cowlick`, `allowed_growth_directions`, and `allowed_hairlines` without inventing universal hairline or growth rules.
