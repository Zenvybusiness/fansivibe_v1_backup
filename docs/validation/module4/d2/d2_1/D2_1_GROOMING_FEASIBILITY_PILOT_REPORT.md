# D2.1 Beard & Grooming Feasibility Pilot Report

- **Implementation:** `evaluate_grooming_feasibility_pilot` (`backend/app/domain/services/appearance_evaluation.py`) + `evaluate_grooming_pilot_internal` (`backend/app/application/appearance_evaluation.py`).
- **Legacy Reuse & Parity:** Delegates to D1.4B `evaluate_grooming_from_combined_input` (`grooming_rules.recommend_grooming`). Preserves `beard` vs `grooming` journeys, `requested_beard_style`, E7C learning controls, and exact recommendation parity.
- **Beard Presence & Atomic Clear:**
  - `beard_present=True`: Evaluates `beard_coverage_pattern` and `beard_length_cm` under isolated `SyntheticConstraintSpec` fixtures; real FFO mode returns `ineligible_knowledge` / `unsupported_knowledge` because K8 is dormant and all `grooming-*` terms are `draft`.
  - `beard_present=False`: Preserves D1.2 7-field atomic clear (`beard_coverage_pattern=None`, `beard_length_cm=None`, etc.) and returns `conditional_feasibility` / `unknown` (never equates clean-shaven / absent beard with inability to grow a beard).
  - `beard_present=None`: Returns `unknown`.
  - `journey="grooming"`: Returns `not_evaluated` for beard-specific physical/transformation dimensions.
