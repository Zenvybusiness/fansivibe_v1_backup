# D2.2 Facial Evaluation Pilot Report

## 1. Real-Mode Pilot Outcomes

- **With `APP-01..04` active (default):** All facial relationship queries return `policy_blocked` (`policy_state="blocked"`, `is_synthetic_evaluation=False`, `consumed_personal_fields=()`).
- **With `requires_app_policies=()` against authoritative FFO corpus:**
  - `rule-hair-fringe-brow-coverage` (draft, `confidence: null`) -> `ineligible_knowledge` (`draft_not_eligible`).
  - `rule-grooming-facial-visual-effects` (draft, `confidence: null`) -> `ineligible_knowledge` (`draft_not_eligible`).
  - Missing rule (`rule_id=None`) -> `unsupported_knowledge`.
- **With isolated test-only verified K6 receipt (`allow_test_only=True`, `test_only=True`):**
  - `rule-hair-fringe-brow-coverage` (published copy with aligned `conditions` and `term-navy` local source) -> `conditional_feasibility` (`is_synthetic_evaluation=False`, `classification="real"`, `score_influence=False`).

## 2. Isolated Synthetic Mechanism Pilot

- Verified across 10 counterfactual scenarios in `D2_2_CONTROLLED_FACIAL_EVALUATION_RESULTS.json` covering `forehead_height_category`, `jawline_shape`, `chin_shape`, `cheekbone_prominence`, `hairline_boundary_shape`, missing attribute (`unknown`), and conflicting observation (`conflicting_information`).
- All synthetic evaluations carry `is_synthetic_evaluation=True`, `synthetic_classification="isolated_synthetic_fixture"`, and `trace.classification="synthetic"`, and cannot authorize customer recommendations.
