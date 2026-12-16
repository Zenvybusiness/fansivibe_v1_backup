# D2.8 — Context, Candidate, and Precomputed Result Binding Report

## 1. Shared Context & Snapshot Consistency (Task K)

- `verify_shared_context_consistency` (`backend/app/domain/services/combined_appearance_evaluation.py`) enforces:
  1. Exact `OwnerScope` equality (`OwnerIsolationError` on cross-owner or guest-vs-authenticated mismatch).
  2. Exact `DecisionContext` equality (`CombinedAppearanceContextError` on same-owner incompatible personal or request snapshots).
  3. Exact `ResolutionTrace` equality (`CombinedAppearanceContextError` on mismatched explicit corrections, evidence, or request traces).
- `SharedDecisionSession.for_task_request` (`backend/app/application/decision_composition.py`) strips prior `request.*` trace entries and recomputes request traces and weather freshness per call while keeping `base_context_result` immutable.

## 2. Confirmed D2-Local Defect Found & Corrected (Task L)

- **Original Defect:** `evaluate_combined_appearance_harmony` previously reused caller-supplied `precomputed_face_result` whenever `precomputed_face_result.facial_input == expected_facial` and `_matching_facial_evals_for_queries` matched `(relationship_category, rule_id, candidate_id, target_facial_attribute)`. It did **not** verify `decision_task`, `allow_authorized_k6_test_eval`, `synthetic_facial_specs`, `query.requires_app_policies`, `knowledge_doc_refs`, `eligibility_result`, `applicable_version`, or exact query-set equivalence. A synthetic or isolated test-only `FacialEvaluationPilotResult` could be reused in a real-mode or unauthorized call.
- **Minimal D2-Local Correction (`combined_appearance_evaluation.py`):**
  - Added `_precomputed_face_matches_trusted(precomputed, trusted, queries)` and recomputed `trusted_face_result` via `evaluate_facial_relationships_pilot` whenever `precomputed_face_result is not None`.
  - Reuse now occurs **only** when `decision_task`, `facial_input`, `is_synthetic_evaluation`, `policy_blockers`, exact query count/keys, all `DimensionEvaluation` and authorization fields, `knowledge_doc_refs`, and matching `KnowledgeResolutionTraceEntry` `(resolved_identity, applicable_version, eligibility_result, rejection_or_unresolved_reason)` match `trusted_face_result`.
  - Any mismatch rejects reuse (`eval_refs["face"] = "newly_executed"`), uses `trusted_face_result`, and records `"precomputed_face_result_rejected_due_to_material_binding_mismatch"` in `limitations`.
- **Regression Test Added:** `test_precomputed_face_result_binding_rejects_material_mismatches` in `backend/tests/test_combined_appearance_evaluation.py` (verifies synthetic-to-real, test-auth-to-real, and `decision_task` mismatches all reject reuse).
