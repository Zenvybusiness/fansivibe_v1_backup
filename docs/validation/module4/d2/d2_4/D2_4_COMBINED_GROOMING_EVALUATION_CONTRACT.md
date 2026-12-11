# D2.4 Combined Grooming Evaluation Contract

Implemented in `backend/app/domain/services/grooming_evaluation.py`:

## 1. Core Types

- `BeardFieldState`, `BeardGroomingInputBoundary` (`build_beard_grooming_input`)
- `GroomingIdentityMapping`
- `SyntheticGroomingConstraintSpec` (`is_synthetic_fixture=True`, `domain="grooming"`)
- `GroomingEvaluationTrace`
- `GroomingCandidateEvaluation` (12 explicit `DimensionEvaluation` slots)
- `GroomingIntelligenceResult` (`evaluate_grooming_intelligence`)

## 2. Twelve Preserved Dimensions

1. `operational_face_shape_compatibility`
2. `detailed_facial_relationship`
3. `current_beard_state`
4. `density_feasibility`
5. `coverage_and_connectedness_feasibility`
6. `length_and_construction_feasibility`
7. `growth_related_feasibility`
8. `transformation_feasibility`
9. `maintenance_feasibility`
10. `explicit_preference_alignment`
11. `general_grooming_applicability`
12. `evidence_and_uncertainty`

## 3. Guarantees

- No aggregate numerical beard suitability score; `score_influence=False`, `ranking_influence=False`, `explanation_influence=False`.
- Blocked, ineligible, and unknown dimensions are never collapsed into a positive suitability outcome.
