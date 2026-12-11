# D2.1 Hairstyle Feasibility Pilot Report

- **Implementation:** `evaluate_hairstyle_feasibility_pilot` (`backend/app/domain/services/appearance_evaluation.py`) + `evaluate_hairstyle_pilot_internal` (`backend/app/application/appearance_evaluation.py`).
- **Legacy Reuse & Parity:** Delegates to D1.4A `evaluate_hairstyle_from_combined_input` (`analysis_rules.recommend_hairstyle`). Top pick, alternatives, scores, ranking, confidence, and reasons are 100% unchanged.
- **Dimension Separation:**
  - `aesthetic_compatibility`: Reuses `analysis_rules._BOOSTS` (`supported_compatible` when boost exists, `not_evaluated` when no boost exists, `unknown` when `face_shape` is missing).
  - `physical_feasibility`: Fails closed (`ineligible_knowledge` for draft FFO `hair-*` profiles like `textured_quiff`/`classic_pompadour`; `unsupported_knowledge` for unmapped catalog entries like `side_part`/`brushed_up_undercut`).
  - `maintenance_feasibility`: `policy_blocked` (`POL-18`) in real mode; verifies `0` vs `None` (unknown) when `SyntheticConstraintSpec.max_daily_minutes` is supplied.
  - `transformation_feasibility`: Currently short hair (`hair_length_cm < min`) produces `unknown` growth capability rather than permanent impossibility or fabricated growth duration.
- **Synthetic Isolation:** `SyntheticConstraintSpec` (`is_synthetic_fixture=True`) is used strictly in isolated tests (`is_synthetic_evaluation=True`).
