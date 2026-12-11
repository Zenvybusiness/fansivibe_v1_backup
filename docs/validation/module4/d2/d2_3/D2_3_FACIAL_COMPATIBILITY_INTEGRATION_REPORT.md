# D2.3 Facial Compatibility Integration Report

## 1. D2.2 Integration

`evaluate_hairstyle_intelligence` (`backend/app/domain/services/hairstyle_evaluation.py`) directly invokes D2.2 `evaluate_facial_relationships_pilot` and composes `FacialRelationshipEvaluation` into each candidate's `detailed_facial_relationship` dimension, while keeping `operational_face_shape_compatibility` (`analysis_rules._BOOSTS`) strictly separate.

## 2. Preserved Distinctions & Safeguards

1. **Legacy operational compatibility (`_BOOSTS`):** Preserved unchanged; positive boost never overrides unknown or blocked construction feasibility.
2. **Detailed facial relationship (`face_hairstyle_construction`):** Fail-closed `policy_blocked` (`APP-01`, `APP-04`) or `ineligible_knowledge` (draft `rule-hair-fringe-brow-coverage`) in real mode; `conditional_feasibility` only under isolated test-only receipt (`test_only=True`, `customer_eligible=False`).
3. **Evidence & uncertainty:** Conflicting observations (`conflicting_information`), missing attributes (`unknown`), and uncalibrated MediaPipe `facial_profile_subjects` (`APP-03`) are preserved without fabrication or attractiveness scoring.
