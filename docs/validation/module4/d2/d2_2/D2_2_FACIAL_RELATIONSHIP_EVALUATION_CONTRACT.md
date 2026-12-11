# D2.2 Facial Relationship Evaluation Contract

Implemented in `backend/app/domain/services/face_evaluation.py`:

## 1. Core Contracts

- `FacialFieldState`: Preserves `value`, `normalized_value`, `source`, `confirmed_by_user`, `explicit_correction`, `confidence` (`None` never defaulted), `observation_timestamp`, `is_stale`, `has_conflict`, `limitations`, `is_missing`, `status`.
- `FacialProportionSummary`: Strictly separates `explicitly_supplied_measurements` (`()`), `observed_categorical_descriptors`, `derived_supported_ratios` (`experimental_only=True`, `calibrated=False`), and `unsupported_or_missing_proportions`.
- `FacialEvaluationInputBoundary`: Read-only projection of `AppearanceResolvedInputBoundary`.
- `SyntheticFacialRelationshipSpec`: Explicitly isolated test-only fixture (`is_synthetic_fixture=True`).
- `FacialRelationshipEvaluation`: Distinguishes `facial_information_state` (`available` | `missing` | `conflicting`), `relationship_knowledge_state` (`available_eligible` | `missing` | `ineligible` | `unsupported`), `policy_state` (`authorized` | `blocked`), `overall_outcome`, `is_synthetic_evaluation`, `synthetic_classification`, and `FacialEvaluationTrace`.

## 2. Guarantees

- Missing personal attributes -> `unknown` (never `supported_incompatible`).
- Conflicting observations -> `conflicting_information` (confirmed value preserved; unrelated attributes not discarded).
- Draft/unapproved K6 rules -> `ineligible_knowledge`; missing rules -> `unsupported_knowledge`; unresolved policies -> `policy_blocked`.
- `score_influence=False`, `ranking_influence=False`, `explanation_influence=False` on every trace; no numerical facial harmony or attractiveness score.
