# D2.3 Combined Hairstyle Evaluation Contract

Implemented in `backend/app/domain/services/hairstyle_evaluation.py`:

## 1. Core Types
- `HairFieldState`, `HairEvaluationInputBoundary` (`build_hair_evaluation_input`)
- `HairstyleIdentityMapping`
- `SyntheticHairstyleConstraintSpec` (`is_synthetic_fixture=True`)
- `HairstyleEvaluationTrace`
- `HairstyleCandidateEvaluation` (10 explicit `DimensionEvaluation` slots)
- `HairstyleIntelligenceResult` (`evaluate_hairstyle_intelligence`)

## 2. Ten Preserved Dimensions
1. `operational_face_shape_compatibility`
2. `detailed_facial_relationship`
3. `texture_feasibility`
4. `density_and_volume_feasibility`
5. `length_construction_feasibility`
6. `hairline_and_growth_feasibility`
7. `transformation_feasibility`
8. `maintenance_feasibility`
9. `preference_alignment`
10. `evidence_and_uncertainty`

## 3. Guarantees
- No aggregate numerical suitability score; `score_influence=False`, `ranking_influence=False`, `explanation_influence=False`.
- Blocked/unknown dimensions are never collapsed into a positive suitability outcome.
