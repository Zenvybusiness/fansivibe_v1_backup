# D2.4 Facial Compatibility Integration Report

## 1. Reuse of D2.2 Facial Evaluation

`evaluate_grooming_intelligence` delegates detailed facial relationship evaluation to `evaluate_facial_relationships_pilot` (`backend/app/domain/services/face_evaluation.py`), defaulting to `FacialRelationshipQuery(relationship_category="face_beard_construction", target_facial_attribute="jawline_shape", candidate_id=look.id)`.

## 2. Separation of Mechanisms

- **Operational Face-Shape Compatibility:** Evaluates `grooming_rules._GROOMING_BOOSTS[candidate_id][face_shape]` (`supported_compatible`, `unknown`, or `not_evaluated`). Never treated as proof of beard construction feasibility.
- **Detailed Facial Relationship:** Evaluates D2.2 `face_beard_construction` under `APP-01..04` and FFO `rule-grooming-facial-visual-effects`. In real mode, fails closed (`policy_blocked` / `ineligible_knowledge`).
- **Experimental Proportions:** `FacialProportionSummary` remains marked `experimental_only=True`, `calibrated=False`.
- **No Attractiveness Scoring:** Zero numerical facial harmony or attractiveness scores introduced.
