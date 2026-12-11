# D2.1 Appearance Evaluation Contract

Implemented in `backend/app/domain/services/appearance_evaluation.py`:

## 1. Core Contracts

- `AppearanceResolvedInputBoundary`: Read-only projection of `DecisionContext` (`face` + G1, `hair`, `beard`, `skin`, `body`, `preferences`, `maintenance`, `attribute_evidence`, `explicit_corrections`).
- `DimensionEvaluation`: Immutable per-dimension evaluation (`aesthetic_compatibility`, `physical_feasibility`, `maintenance_feasibility`, `preference_alignment`, `transformation_feasibility`, `facial_attribute_boundary`).
- `AppearanceCandidateEvaluation`: Immutable candidate-level evaluation combining all dimensions, `applicable_evidence`, categorized `unknown_or_missing_information`, `knowledge_eligibility`, `evaluation_limitations`, `unresolved_policy_dependencies`, `overall_outcome`, `structured_reasons`, `is_synthetic_evaluation`, and `AppearanceEvaluationTrace`.
- `SyntheticConstraintSpec`: Explicitly isolated test-only fixture (`is_synthetic_fixture=True`).

## 2. Dimension Status & Gap Semantics

- **Statuses:** `supported_compatible`, `supported_incompatible`, `supported_feasible`, `supported_constraint`, `conditional_feasibility`, `unknown`, `not_evaluated`, `unsupported_knowledge`, `ineligible_knowledge`, `conflicting_information`, `policy_blocked`.
- **Gap Categories:** `missing_personal_information`, `missing_candidate_construction`, `missing_applicable_principle`, `ineligible_supporting_evidence`, `unresolved_policy`.
- **Guarantees:** No numerical suitability score; no arbitrary weights; no fabricated confidence; compatibility and feasibility remain strictly separated.
